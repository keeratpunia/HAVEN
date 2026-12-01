#!/usr/bin/env node
/**
 * Captures the final report's screenshots from the real app: starts the local `pnpm demo`
 * (seeded, fictitious demo data only), drives it with Playwright (fake camera, fake GPS)
 * and saves PNGs to docs/report/final/screenshots/.
 *
 * - Every role on a phone (360 × 740 CSS px, 3× pixels); the gate display on a laptop.
 * - The gate location is forced to a placeholder (DEMO_GATE_LAT/LNG below), so no real
 *   coordinates from demo.config.json can appear.
 * - Guests use the demo numbers (+91 99999 000xx) and the fixed demo code. Before every
 *   screenshot, phone numbers and map coordinates on screen are masked (•).
 * - Each guest's browser gets its own illustrated face (../../scripts/fake_faces.py) as the
 *   fake camera: flat drawn shapes, not a photo of anyone.
 * - Last, one view of the database tables (names, row counts and non-personal columns),
 *   read straight from the demo database.
 *
 * Usage: node docs/report/final/scripts/capture.mjs
 */
import { spawn, spawnSync } from 'node:child_process';
import { createHmac } from 'node:crypto';
import { mkdirSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { chromium } from '@playwright/test';

const here = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(here, '..', '..', '..', '..');
const OUT = path.join(here, '..', 'screenshots');
const BUILD = path.join(here, '..', '.build');
mkdirSync(OUT, { recursive: true });
mkdirSync(BUILD, { recursive: true });
const WEB = 'http://localhost:8081';
const API = 'http://127.0.0.1:8080';
const LAT = 12.9716;
const LNG = 77.5946;
const PHONE = { width: 360, height: 740 };
const DESKTOP = { width: 1280, height: 800 };
const only = process.argv[2] ? new RegExp(process.argv[2]) : null;

// ---- demo stack ----
const MIDDAY = new Date();
MIDDAY.setUTCHours(7, 30, 0, 0); // 13:00 IST today: every visiting rule allows the happy path
spawnSync('pnpm demo:reset', { cwd: ROOT, shell: true, stdio: 'inherit' });
const demo = spawn('pnpm demo', {
  cwd: ROOT,
  shell: true,
  stdio: ['ignore', 'pipe', 'pipe'],
  env: {
    ...process.env,
    DEMO_GATE_LAT: String(LAT),
    DEMO_GATE_LNG: String(LNG),
    DEMO_GATE_RADIUS_M: '150',
    DEMO_SEED_AT: MIDDAY.toISOString(),
  },
});
let log = '';
demo.stdout.on('data', (b) => (log += b.toString()));
demo.stderr.on('data', (b) => (log += b.toString()));
function stopDemo() {
  if (process.platform === 'win32')
    spawnSync('taskkill', ['/pid', String(demo.pid), '/T', '/F'], { stdio: 'ignore' });
  else demo.kill();
  spawnSync('pnpm demo:reset', { cwd: ROOT, shell: true, stdio: 'ignore' });
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
for (let i = 0; i < 400 && !log.includes('HAVEN demo is up'); i++) await sleep(1_500);
if (!log.includes('HAVEN demo is up')) {
  console.error(log.slice(-3000));
  stopDemo();
  throw new Error('demo did not start');
}
const pairing = /pairing code ([0-9A-Z]{4}-[0-9A-Z]{4})/.exec(log)?.[1];

async function demoNow() {
  const r = await fetch(`${API}/__demo/clock`);
  return new Date((await r.json()).now);
}
async function setClock(at) {
  await fetch(`${API}/__demo/clock`, {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ at }),
  });
}
/** The demo gate's current QR token, as the gate display computes it (gate/token.ts). */
async function gateToken(stepsAgo = 0) {
  const step = BigInt(Math.floor((await demoNow()).getTime() / 10_000) - stepsAgo);
  const mac = createHmac('sha256', Buffer.alloc(32, 19))
    .update(`HVG1|GH8DEM|${step}`)
    .digest()
    .subarray(0, 10);
  const A = '0123456789ABCDEFGHJKMNPQRSTVWXYZ';
  let bits = 0;
  let value = 0;
  let out = '';
  for (const b of mac) {
    value = (value << 8) | b;
    bits += 8;
    while (bits >= 5) {
      out += A[(value >>> (bits - 5)) & 31];
      bits -= 5;
    }
  }
  if (bits > 0) out += A[(value << (5 - bits)) & 31];
  return `GH8DEM.${step}.${out}`;
}

// ---- browsers: one per fake-camera face ----
const FACES = path.join(BUILD, 'faces');
const made = spawnSync(
  process.env.PYTHON ?? 'python',
  [path.join(here, '..', '..', 'scripts', 'fake_faces.py'), FACES],
  { stdio: 'inherit' },
);
if (made.status !== 0) throw new Error('fake_faces.py failed');
const browsers = {};
async function browserFor(face) {
  browsers[face] ??= await chromium.launch({
    args: [
      '--use-fake-ui-for-media-stream',
      '--use-fake-device-for-media-stream',
      `--use-file-for-fake-video-capture=${path.join(FACES, `face-${face}.y4m`)}`,
    ],
  });
  return browsers[face];
}
async function context(viewport, extra = {}, face = 'c') {
  const ctx = await (
    await browserFor(face)
  ).newContext({
    viewport,
    deviceScaleFactor: viewport === PHONE ? 3 : 2,
    permissions: ['camera', 'geolocation'],
    geolocation: { latitude: LAT, longitude: LNG, accuracy: 10 },
    ...extra,
  });
  ctx.setDefaultTimeout(60_000);
  ctx.__geo = extra.geolocation ?? { latitude: LAT, longitude: LNG, accuracy: 10 };
  return ctx;
}
/** Chromium stamps an emulated GPS fix when it is set; the server refuses fixes over 60 s old. */
async function gotoGate(page, stepsAgo = 0) {
  await page.context().setGeolocation(page.context().__geo);
  await page.goto(`${WEB}/g/${await gateToken(stepsAgo)}`);
}

/** Hides phone numbers and coordinates on screen (text and inputs); returns an undo. */
async function mask(page) {
  await page.evaluate(() => {
    const phone = /\+91[\s-]?[6-9]\d{4}[\s-]?\d{5}(?!\d)|(?<![\d+])[6-9]\d{4}[\s-]?\d{5}(?!\d)/g;
    const coord = /-?\b\d{1,3}\.\d{4,}\b/g;
    const hide = (t) =>
      t
        .replace(phone, (m) => (m.startsWith('+91') ? '+91 ••••• •••••' : '••••• •••••'))
        .replace(coord, '••.••••');
    const undo = [];
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    for (let n = walker.nextNode(); n; n = walker.nextNode()) {
      const next = hide(n.nodeValue);
      if (next !== n.nodeValue) {
        undo.push([n, n.nodeValue]);
        n.nodeValue = next;
      }
    }
    for (const el of document.querySelectorAll('input, textarea')) {
      const next = hide(el.value.replace(/^(\d{5})(\d{5})$/, '$1 $2'));
      if (next !== el.value && /•/.test(next)) {
        undo.push([el, el.value, 'value']);
        el.value = next;
      }
    }
    window.__unmask = () => {
      for (const [node, value, prop] of undo) {
        if (prop) node[prop] = value;
        else node.nodeValue = value;
      }
    };
  });
}
async function shot(page, name, opts = {}) {
  if (only && !only.test(name)) return;
  await page.evaluate(
    () => document.activeElement instanceof HTMLElement && document.activeElement.blur(),
  );
  await sleep(opts.settle ?? 900);
  await mask(page);
  await page.screenshot({
    path: path.join(OUT, `${name}.png`),
    fullPage: opts.fullPage ?? false,
    clip: opts.clip,
  });
  await page.evaluate(() => window.__unmask?.());
  console.log(`captured ${name}`);
}
async function staffSignIn(page, email) {
  await page.goto(`${WEB}/sign-in`);
  await page.getByLabel('Email').fill(email);
  await page.getByRole('button', { name: 'Sign in' }).click();
}
async function guestOtp(page, phone) {
  await page.getByLabel('Phone number').fill(phone);
  await page.getByRole('button', { name: 'Send code' }).click();
  await page.getByText('Enter the code').waitFor();
  for (let i = 0; i < 6; i++) await page.getByLabel(`Digit ${i + 1} of 6`).fill('123456'[i]);
}
// Chromium restarts the fake video at its first frame each time the camera opens, so a
// fixed delay would give a guest two identical photos (the API refuses the second as
// PHOTO_REUSED). Each photo waits a little longer than the one before.
let photoCount = 0;
async function livePhoto(page, settleMs = 1_500, shotName) {
  await page.getByRole('button', { name: 'Take photo' }).waitFor({ state: 'visible' });
  await sleep(settleMs + (photoCount++ % 12) * 300);
  if (shotName) await shot(page, shotName, { settle: 300 });
  await page.getByRole('button', { name: 'Take photo' }).click();
  await page.getByRole('button', { name: 'Use photo' }).click();
}
async function profile(page, name, shotName, photoShot) {
  await page.getByText('About you').waitFor();
  await page.getByLabel('Full name').fill(name);
  await page.getByRole('radio', { name: 'Female' }).click();
  await page.getByRole('checkbox', { name: 'I am 18 years or older' }).click();
  await page.getByRole('checkbox', { name: 'I agree to the privacy notice' }).click();
  if (shotName) {
    await page
      .getByRole('checkbox', { name: 'I agree to the privacy notice' })
      .scrollIntoViewIfNeeded();
    await shot(page, shotName);
  }
  await page.getByRole('button', { name: 'Continue' }).click();
  await livePhoto(page, 1_500, photoShot);
}
async function allowLocation(page) {
  await page
    .getByRole('button', { name: 'Allow location' })
    .click({ timeout: 8_000 })
    .catch(() => {});
}
async function scene(name, fn) {
  try {
    await fn();
  } catch (err) {
    console.error(`scene ${name} failed: ${err.message.split('\n')[0]}`);
    const apiErrors = log
      .split('\n')
      .filter((l) => /"statusCode":[45]\d\d|"code":"[A-Z_]+"/.test(l));
    console.error(apiErrors.slice(-8).join('\n'));
    for (const ctx of Object.values(browsers).flatMap((br) => br.contexts()))
      for (const pg of ctx.pages())
        await pg
          .screenshot({
            path: path.join(BUILD, `fail-${name}-${Math.random().toString(36).slice(2, 6)}.png`),
          })
          .catch(() => {});
    process.exitCode = 1;
  }
}

try {
  // ---- gate display (laptop, landscape) ----
  const gateCtx = await context(DESKTOP);
  const gate = await gateCtx.newPage();
  for (let i = 0; ; i++) {
    try {
      await gate.goto(`${WEB}/gate`);
      break;
    } catch (err) {
      if (i >= 20) throw err;
      await sleep(3_000);
    }
  }
  await gate.waitForURL(/\/gate\/pair/);
  await gate.getByLabel('Pairing code').fill(pairing.replace('-', ''));
  await gate.getByRole('button', { name: 'Pair' }).click();
  await gate.getByText('Guests: scan with your phone camera to enter or leave').waitFor();
  // Only now move the demo clock: the pairing code was issued at the real time.
  await setClock('13:00');
  // Only the QR code, the countdown bar and the instruction (the rest of the laptop screen is white).
  await shot(gate, 'd01-gate-display', {
    settle: 1_500,
    clip: { x: 330, y: 30, width: 620, height: 700 },
  });

  // ---- resident Priya ----
  const priyaCtx = await context(PHONE);
  const priya = await priyaCtx.newPage();
  await staffSignIn(priya, 'priya@haven.demo');
  await priya.waitForURL(/\/home$/);
  await priya.getByText('Inside now').first().waitFor();
  await shot(priya, 'r01-resident-home', { settle: 1_500 });

  await priya.getByRole('tab', { name: 'Invite' }).click();
  await priya.getByLabel('Guest name').fill('Simran Kaur');
  await priya.getByLabel('Phone number').fill('9999900001');
  await priya.getByLabel('Start').fill('13:15');
  await priya.getByLabel('End').fill('16:15');
  const create = priya.getByRole('button', { name: 'Create invite' });
  await priya.waitForFunction(() => {
    const b = [...document.querySelectorAll('[role=button]')].find((e) =>
      e.textContent?.includes('Create invite'),
    );
    return b && b.getAttribute('aria-disabled') !== 'true';
  });
  await shot(priya, 'r02-create-invite');
  await create.click();
  await priya.getByText('Share invite').first().waitFor();
  await shot(priya, 'r03-share-invite', { settle: 1_200 });
  const linkLabel = await priya.getByLabel(/^Invite link /).getAttribute('aria-label');
  const inviteUrl = linkLabel.replace(/^Invite link /, '').trim();

  // ---- guest A (Simran): invite → OTP → profile → photo → check in ----
  const aCtx = await context(PHONE, {}, 'a');
  const a = await aCtx.newPage();
  await a.goto(inviteUrl.replace(/^https?:\/\/[^/]+/, WEB));
  await a.getByText('invited you to', { exact: false }).waitFor();
  await shot(a, 'g01-invite-landing');
  await a.getByRole('button', { name: 'Continue' }).click();
  await guestOtp(a, '9999900001');
  await shot(a, 'g02-otp');
  await a.getByRole('button', { name: 'Verify' }).click();
  await profile(a, 'Simran Kaur', 'g03-profile-consent', 'g04-live-camera');
  await a.waitForURL(/\/visits/);
  await a
    .getByText('Simran', { exact: false })
    .first()
    .waitFor()
    .catch(() => {});
  await shot(a, 'g05-my-visits', { settle: 1_500 });
  await gotoGate(a);
  await a.getByRole('button', { name: 'Allow location' }).click();
  await a.getByRole('button', { name: 'Check in' }).waitFor();
  await shot(a, 'g06-scan-check-in');
  await a.getByRole('button', { name: 'Check in' }).click();
  await livePhoto(a, 2_000);
  await a.getByText("You're checked in").waitFor();
  await shot(a, 'g07-checked-in');

  // ---- Priya: the arrival notice with the live photo ----
  await priya.goto(`${WEB}/home`);
  const arrived = priya.getByRole('button', { name: /^Simran Kaur, / }).first();
  await arrived.waitFor({ timeout: 60_000 });
  await arrived.click();
  await priya.waitForURL(/\/(arrival|visit)\//);
  await priya
    .getByText('At the gate')
    .first()
    .waitFor({ timeout: 30_000 })
    .catch(() => {});
  await shot(priya, 'r04-arrival-notice', { settle: 2_500 });

  // ---- guest B (Kavya): walk-in → waiting → approved ----
  const bCtx = await context(PHONE, {}, 'b');
  const b = await bCtx.newPage();
  await b.goto(`${WEB}/login`);
  await guestOtp(b, '9999900002');
  await b.getByRole('button', { name: 'Verify' }).click();
  await profile(b, 'Kavya Nair');
  await b.waitForURL(/\/visits/);
  await gotoGate(b);
  await b.getByRole('button', { name: 'Allow location' }).click();
  await b.getByText('Find your host').waitFor();
  await b.getByLabel('Room number').fill('101');
  await b.getByRole('button', { name: 'Search' }).click();
  await b.getByRole('button', { name: 'Select Priya S.' }).waitFor();
  await shot(b, 'g08-find-host');
  await b.getByRole('button', { name: 'Select Priya S.' }).click();
  await b.getByText('Visit type').waitFor();
  await b.getByRole('button', { name: 'Continue' }).click();
  await livePhoto(b, 2_500);
  await b.getByText('Waiting for host').waitFor();
  await shot(b, 'g09-walk-in-waiting');

  await priya.goto(`${WEB}/home`);
  const walkIn = priya.getByRole('button', { name: /^Kavya Nair, / }).first();
  await walkIn.waitFor({ timeout: 60_000 });
  await walkIn.click();
  await priya.waitForURL(/\/walk-in\//);
  await priya.getByRole('button', { name: 'Approve' }).waitFor();
  await shot(priya, 'r05-walk-in-approval', { settle: 2_500 });
  await priya.getByRole('button', { name: 'Approve' }).click();
  await b.getByText("You're checked in").waitFor({ timeout: 30_000 });

  // ---- Priya: overnight request ----
  await priya.goto(`${WEB}/home`);
  await priya.getByRole('button', { name: 'Overnight' }).click();
  await priya.getByLabel('Guest name').fill('Meera Joshi');
  await priya.getByLabel('Phone number').fill('9999900003');
  await priya.getByRole('tab', { name: 'Female' }).click();
  await priya.getByRole('tab', { name: 'Hostel guest room' }).click();
  const d = await demoNow();
  const day = (n) => new Date(d.getTime() + n * 86_400_000).toISOString().slice(0, 10);
  await priya.getByRole('textbox', { name: 'Arrival', exact: true }).fill(day(1));
  await priya.getByRole('textbox', { name: 'Departure', exact: true }).fill(day(2));
  await priya.getByText(/night · ₹/).waitFor();
  await priya.getByRole('button', { name: 'Send to warden' }).scrollIntoViewIfNeeded();
  await shot(priya, 'r06-overnight-request');
  await priya.getByRole('button', { name: 'Send to warden' }).click();
  await priya.getByText('Sent to the warden').waitFor();

  // ---- warden Meera (phone) ----
  const wCtx = await context(PHONE);
  const w = await wCtx.newPage();
  await staffSignIn(w, 'warden@haven.demo');
  await w.waitForURL(/\/warden$/);
  await w.getByText('Inside now').first().waitFor();
  await shot(w, 'w01-warden-dashboard', { settle: 2_500 });
  await w.goto(`${WEB}/warden/inside`);
  await w.getByRole('button', { name: /^Kavya Nair, guest of Priya S\./ }).waitFor();
  await shot(w, 'w02-inside-now', { settle: 1_500 });
  await w.getByRole('button', { name: /^Kavya Nair, guest of Priya S\./ }).click();
  await w.waitForURL(/\/warden\/visits\//);
  await w.getByText('Timeline').waitFor();
  await shot(w, 'w03-visit-detail', { settle: 2_500 });
  await w.goto(`${WEB}/warden/approvals`);
  await w
    .getByText(/Meera Joshi/)
    .first()
    .waitFor();
  await shot(w, 'w04-approvals', { settle: 1_500 });
  await w.getByRole('button', { name: 'Approve request for Meera Joshi' }).click();
  await w.getByText(/Approved Meera Joshi/).waitFor();
  await w.goto(`${WEB}/warden/emergency`);
  await w.getByText('Live hostel status').first().waitFor();
  await shot(w, 'w05-live-status', { settle: 2_000 });
  await w.goto(`${WEB}/warden/residents`);
  await w.getByText(/Priya/).first().waitFor();
  await shot(w, 'w06-residents', { settle: 1_500 });
  await w.goto(`${WEB}/warden/rules`);
  await sleep(2_500);
  await shot(w, 'w07-rules');
  await w.goto(`${WEB}/warden/gates`);
  await w.getByRole('button', { name: 'Add device' }).first().waitFor();
  await shot(w, 'w08-gates', { settle: 1_500 });

  // ---- office (phone) ----
  const oCtx = await context(PHONE);
  const o = await oCtx.newPage();
  await staffSignIn(o, 'office@haven.demo');
  await o.waitForURL(/\/office\/charges$/);
  await o.getByText(/₹150/).first().waitFor();
  await shot(o, 'o01-office-charges', { settle: 1_500 });

  // ---- guest A checks out ----
  await scene('check-out', async () => {
    await gotoGate(a);
    await allowLocation(a);
    await a.getByRole('button', { name: 'Check out' }).waitFor();
    await shot(a, 'g10-check-out');
    await a.getByRole('button', { name: 'Check out' }).click();
    await livePhoto(a, 2_000);
    await a.getByText(/You've checked out/).waitFor();
  });

  // ---- refusals ----
  async function requestWalkIn(page, room, host) {
    await gotoGate(page);
    await allowLocation(page);
    await page.getByText('Find your host').waitFor();
    await page.getByLabel('Room number').fill(room);
    await page.getByRole('button', { name: 'Search' }).click();
    await page.getByRole('button', { name: host }).click();
    await page.getByText('Visit type').waitFor();
    await page.getByRole('button', { name: 'Continue' }).click();
    await livePhoto(page, 2_500);
  }
  async function newGuest(phone, name, face) {
    const ctx = await context(PHONE, {}, face);
    const page = await ctx.newPage();
    await page.goto(`${WEB}/login`);
    await guestOtp(page, phone);
    await page.getByRole('button', { name: 'Verify' }).click();
    await profile(page, name);
    await page.waitForURL(/\/visits/);
    return page;
  }
  await scene('code-changed', async () => {
    // A screenshot of the gate QR passed on two minutes later.
    await gotoGate(b, 12);
    await allowLocation(b);
    await b.getByText('That code has changed').waitFor();
    await shot(b, 's02-code-changed');
  });
  await scene('ask-host', async () => {
    // GPS says the phone is about 1 km from the gate, three times.
    const fCtx = await context(
      PHONE,
      { geolocation: { latitude: LAT + 0.009, longitude: LNG, accuracy: 10 } },
      'c',
    );
    const f = await fCtx.newPage();
    await gotoGate(f);
    await allowLocation(f);
    for (let i = 0; i < 2; i++) {
      await f.getByRole('button', { name: 'Try again' }).click();
      await sleep(1_500);
    }
    await f.getByRole('button', { name: 'Ask host to confirm' }).waitFor();
    await shot(f, 's03-ask-host');
  });
  await scene('banned', async () => {
    // A guest the warden bans (after an earlier, cancelled walk-in), then refused with the reason.
    const dPage = await newGuest('9999900004', 'Tanvi Gupta', 'c');
    await requestWalkIn(dPage, '102', /^Select Fatima/);
    await dPage.getByRole('button', { name: 'Cancel request' }).click();
    await sleep(1_500);
    await w.goto(`${WEB}/warden/bans`);
    await w.getByLabel('Find the guest: name, phone or visit code').fill('Tanvi');
    await w.getByRole('button', { name: 'Find guest' }).click();
    await w
      .getByRole('button', { name: /^Tanvi Gupta · / })
      .first()
      .click();
    await w.getByRole('button', { name: 'Ban guest' }).click();
    await w
      .getByRole('textbox', { name: 'Reason', exact: true })
      .fill('Entered without registering');
    await shot(w, 'w09-ban-guest', { settle: 800 });
    await w.getByRole('button', { name: 'Confirm ban' }).click();
    await w.getByText('Guest banned.').waitFor();
    const banned = dPage.getByText("You can't enter this hostel");
    await gotoGate(dPage);
    await allowLocation(dPage);
    await dPage.getByText('Find your host').or(banned).first().waitFor();
    if (!(await banned.isVisible())) {
      await dPage.getByLabel('Room number').fill('102');
      await dPage.getByRole('button', { name: 'Search' }).click();
      await dPage.getByRole('button', { name: /^Select Fatima/ }).click();
      await dPage.getByText('Visit type').waitFor();
      await dPage.getByRole('button', { name: 'Continue' }).click();
      await livePhoto(dPage, 2_500);
    }
    await banned.waitFor();
    await shot(dPage, 's04-banned');
  });

  // ---- super admin (phone) ----
  await scene('admin', async () => {
    const adCtx = await context(PHONE);
    const ad = await adCtx.newPage();
    await staffSignIn(ad, 'admin@haven.demo');
    await ad.waitForURL(/\/warden/);
    await ad.goto(`${WEB}/warden/audit`);
    await sleep(3_000);
    await shot(ad, 'a01-audit-log', { settle: 1_500 });
    await ad.goto(`${WEB}/warden/hostels`);
    await sleep(2_500);
    await shot(ad, 'a02-hostels', { settle: 1_000 });
  });

  await scene('entry-closed', async () => {
    // A walk-in at 20:05: entry for day guests closed at 20:00.
    const ePage = await newGuest('9999900006', 'Ishita Verma', 'a');
    await setClock('20:05');
    await requestWalkIn(ePage, '102', /^Select Fatima/);
    await ePage.getByText('Entry has closed for today').waitFor();
    await shot(ePage, 's01-entry-closed');
  });

  // ---- where the data is stored: the database tables ----
  await scene('database', async () => {
    const require = createRequire(path.join(ROOT, 'apps', 'api', 'package.json'));
    const { Client } = require('pg');
    const db = new Client({
      connectionString: 'postgres://postgres:postgres@127.0.0.1:54625/haven_demo',
    });
    await db.connect();
    const tables = (
      await db.query(
        `select c.relname as name, c.reltuples::bigint as est,
                (xpath('/row/n/text()', query_to_xml(format('select count(*) as n from haven.%I', c.relname), false, true, '')))[1]::text::int as n
           from pg_class c join pg_namespace s on s.oid = c.relnamespace
          where s.nspname = 'haven' and c.relkind = 'r' order by c.relname`,
      )
    ).rows;
    const visits = (
      await db.query(
        `select code, type, status, zone, to_char(window_start at time zone 'Asia/Kolkata', 'DD Mon HH24:MI') as starts,
                to_char(window_end at time zone 'Asia/Kolkata', 'DD Mon HH24:MI') as ends, location_unverified
           from haven.visits order by created_at desc limit 9`,
      )
    ).rows;
    const events = (
      await db.query(
        `select kind, to_char(at at time zone 'Asia/Kolkata', 'DD Mon HH24:MI') as at, location_verified,
                round(distance_m) as distance_m, photo_media_id is not null as has_photo
           from haven.gate_events order by at desc limit 6`,
      )
    ).rows;
    await db.end();
    const cell = (v) => (v === null ? '<i>null</i>' : String(v));
    const grid = (rows) =>
      `<table><tr>${Object.keys(rows[0] ?? {})
        .map((k) => `<th>${k}</th>`)
        .join('')}</tr>${rows
        .map(
          (r) =>
            `<tr>${Object.values(r)
              .map((v) => `<td>${cell(v)}</td>`)
              .join('')}</tr>`,
        )
        .join('')}</table>`;
    const html = `<!doctype html><html><head><style>
      body{margin:0;font:14px/1.35 "Segoe UI",Arial,sans-serif;color:#0f172a;background:#fff;display:flex}
      nav{width:250px;background:#f1f5f9;border-right:1px solid #cbd5e1;padding:14px 12px;min-height:800px}
      nav h2{font-size:13px;margin:0 0 8px;color:#475569;text-transform:uppercase;letter-spacing:.05em}
      nav div{display:flex;justify-content:space-between;padding:3px 6px;border-radius:4px}
      nav div:nth-child(odd){background:#e2e8f0} nav span{color:#64748b}
      main{flex:1;padding:16px 22px} h1{font-size:18px;margin:0 0 4px} p{margin:0 0 12px;color:#475569}
      h3{font-size:15px;margin:16px 0 6px;color:#1d4ed8}
      table{border-collapse:collapse;width:100%} th,td{border:1px solid #cbd5e1;padding:4px 7px;text-align:left;font-size:13px}
      th{background:#dbeafe} i{color:#94a3b8}</style></head><body>
      <nav><h2>Schema haven · ${tables.length} tables</h2>${tables
        .map((t) => `<div>${t.name}<span>${t.n}</span></div>`)
        .join('')}</nav>
      <main><h1>HAVEN demonstration database</h1><p>PostgreSQL · table name and row count on the left; two tables below, non-personal columns only.</p>
      <h3>haven.visits (latest 9 rows)</h3>${grid(visits)}
      <h3>haven.gate_events (latest 6 rows)</h3>${grid(events)}</main></body></html>`;
    const dbCtx = await context(DESKTOP);
    const pg = await dbCtx.newPage();
    await pg.setContent(html);
    await shot(pg, 'x01-database', { settle: 300 });
  });
} catch (err) {
  console.error(err);
  for (const ctx of Object.values(browsers).flatMap((br) => br.contexts()))
    for (const pg of ctx.pages())
      await pg
        .screenshot({
          path: path.join(BUILD, `fail-main-${Math.random().toString(36).slice(2, 6)}.png`),
        })
        .catch(() => {});
  process.exitCode = 1;
} finally {
  writeFileSync(path.join(BUILD, 'demo.log'), log);
  for (const br of Object.values(browsers)) await br.close();
  stopDemo();
}
console.log('screenshots done');
