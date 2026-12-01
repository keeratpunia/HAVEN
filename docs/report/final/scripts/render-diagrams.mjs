#!/usr/bin/env node
/**
 * Renders every docs/report/final/diagrams/ source to a PNG beside it, at 4× device scale
 * (well over 300 dpi at the printed size):
 *   *.mmd     Mermaid (in Playwright's Chromium)
 *   *.dot     Graphviz (WASM build)
 *   *.uc.json use-case diagrams, drawn here as SVG (stick-figure actors, ellipses, system box)
 * Both libraries are pinned in docs/report/package.json; no global tools.
 *
 * Usage: node scripts/render-diagrams.mjs [name-prefix ...]
 */
import { readdirSync, readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { chromium } from '@playwright/test';

const here = path.dirname(fileURLToPath(import.meta.url));
const dir = path.join(here, '..', 'diagrams');
const require = createRequire(import.meta.url);
const mermaidJs = readFileSync(require.resolve('mermaid/dist/mermaid.min.js'), 'utf-8');
const FONT = '"Times New Roman", Times, serif';

const only = process.argv.slice(2);
const all = readdirSync(dir).filter((f) => only.length === 0 || only.some((o) => f.startsWith(o)));
const mmd = all.filter((f) => f.endsWith('.mmd'));
const dot = all.filter((f) => f.endsWith('.dot'));
const uc = all.filter((f) => f.endsWith('.uc.json'));

// ---- use-case diagrams ----------------------------------------------------------------
const esc = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;');

function useCaseSvg(spec) {
  const caseH = 44;
  const ellW = 360;
  const ellH = 38;
  const top = 64;
  const boxX = 185;
  const boxW = ellW + 80;
  const width = boxX * 2 + boxW;
  const height = top + spec.cases.length * caseH + 30;
  const cx = boxX + boxW / 2;
  const yOf = Object.fromEntries(spec.cases.map((c, i) => [c.id, top + i * caseH + caseH / 2]));
  const parts = [];
  parts.push(
    `<rect x="${boxX}" y="20" width="${boxW}" height="${height - 30}" rx="14" fill="#F8FAFC" stroke="#1D4ED8" stroke-width="2"/>`,
    `<text x="${cx}" y="46" text-anchor="middle" font-size="20" font-weight="bold" fill="#1D4ED8">${esc(spec.system)}</text>`,
  );
  const actor = (a, x, y, side) => {
    const ys = a.uses.map((u) => yOf[u]);
    const lines = a.uses.map((u) => {
      const ex = side === 'left' ? cx - ellW / 2 : cx + ellW / 2;
      return `<line x1="${x + (side === 'left' ? 26 : -26)}" y1="${y}" x2="${ex}" y2="${yOf[u]}" stroke="${a.stroke}" stroke-width="1.4" opacity="0.85"/>`;
    });
    void ys;
    const fig = [
      `<circle cx="${x}" cy="${y - 30}" r="11" fill="${a.fill}" stroke="${a.stroke}" stroke-width="2.2"/>`,
      `<line x1="${x}" y1="${y - 19}" x2="${x}" y2="${y + 8}" stroke="${a.stroke}" stroke-width="2.2"/>`,
      `<line x1="${x - 16}" y1="${y - 10}" x2="${x + 16}" y2="${y - 10}" stroke="${a.stroke}" stroke-width="2.2"/>`,
      `<line x1="${x}" y1="${y + 8}" x2="${x - 13}" y2="${y + 28}" stroke="${a.stroke}" stroke-width="2.2"/>`,
      `<line x1="${x}" y1="${y + 8}" x2="${x + 13}" y2="${y + 28}" stroke="${a.stroke}" stroke-width="2.2"/>`,
      `<rect x="${x - 80}" y="${y + 34}" width="160" height="26" rx="6" fill="${a.fill}" stroke="${a.stroke}" stroke-width="1.5"/>`,
      `<text x="${x}" y="${y + 52}" text-anchor="middle" font-size="19" font-weight="bold" fill="#111">${esc(a.name)}</text>`,
    ];
    return { lines, fig };
  };
  const placed = [];
  for (const [side, list] of [
    ['left', spec.left],
    ['right', spec.right],
  ]) {
    const x = side === 'left' ? 88 : width - 88;
    let lastY = -Infinity;
    for (const a of list) {
      const ys = a.uses.map((u) => yOf[u]);
      let y = (Math.min(...ys) + Math.max(...ys)) / 2 - 10;
      y = Math.max(y, lastY + 110, top + 30);
      lastY = y;
      placed.push(actor(a, x, y, side));
    }
  }
  for (const p of placed) parts.push(...p.lines);
  for (const c of spec.cases) {
    parts.push(
      `<ellipse cx="${cx}" cy="${yOf[c.id]}" rx="${ellW / 2}" ry="${ellH / 2}" fill="#DBEAFE" stroke="#1D4ED8" stroke-width="1.6"/>`,
      `<text x="${cx}" y="${yOf[c.id] + 6}" text-anchor="middle" font-size="21" fill="#111">${esc(c.label)}</text>`,
    );
  }
  for (const p of placed) parts.push(...p.fig);
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${width}" height="${height}" viewBox="0 0 ${width} ${height}" font-family='${FONT}'><rect width="100%" height="100%" fill="#fff"/>${parts.join('')}</svg>`;
}

// ---- render ----------------------------------------------------------------------------
const viz = await (await import('@viz-js/viz')).instance();
const browser = await chromium.launch();
const page = await browser.newPage({
  deviceScaleFactor: 4,
  viewport: { width: 1600, height: 1200 },
});
await page.setContent(
  '<!doctype html><html><body style="margin:0;background:#fff"><div id="out" style="display:inline-block;background:#fff"></div></body></html>',
);
await page.addScriptTag({ content: mermaidJs });
await page.evaluate((font) => {
  // eslint-disable-next-line no-undef
  mermaid.initialize({
    startOnLoad: false,
    theme: 'base',
    fontFamily: font,
    themeVariables: {
      fontFamily: font,
      fontSize: '20px',
      primaryColor: '#DBEAFE',
      primaryBorderColor: '#1D4ED8',
      primaryTextColor: '#111111',
      lineColor: '#334155',
      secondaryColor: '#CCFBF1',
      tertiaryColor: '#F8FAFC',
      actorBkg: '#FFFFFF',
      actorBorder: '#334155',
      actorTextColor: '#111111',
      signalColor: '#1F2937',
      signalTextColor: '#111111',
      noteBkgColor: '#FFF7ED',
      noteBorderColor: '#C2410C',
      noteTextColor: '#111111',
      labelBoxBkgColor: '#F1F5F9',
      labelBoxBorderColor: '#334155',
      loopTextColor: '#111111',
      edgeLabelBackground: '#FFFFFF',
    },
    flowchart: {
      htmlLabels: true,
      curve: 'basis',
      padding: 10,
      nodeSpacing: 30,
      rankSpacing: 36,
      useMaxWidth: false,
    },
    sequence: {
      useMaxWidth: false,
      wrap: false,
      width: 96,
      actorMargin: 18,
      messageMargin: 30,
      boxMargin: 6,
      messageFontSize: 21,
      noteFontSize: 20,
      actorFontSize: 21,
      messageFontFamily: font,
      noteFontFamily: font,
      actorFontFamily: font,
    },
    state: { useMaxWidth: false },
  });
}, FONT);

async function snap(svg, file) {
  await page.evaluate((s) => {
    const out = document.getElementById('out');
    out.innerHTML = s;
    const el = out.querySelector('svg');
    el.style.maxWidth = 'none';
    el.style.background = '#fff';
  }, svg);
  const png = path.join(dir, file);
  await page.locator('#out svg').screenshot({ path: png, omitBackground: false });
  console.log(`rendered ${file}`);
}

for (const file of mmd) {
  const source = readFileSync(path.join(dir, file), 'utf-8');
  const svg = await page.evaluate(async (src) => {
    try {
      // eslint-disable-next-line no-undef
      return (await mermaid.render('d' + Math.random().toString(36).slice(2), src)).svg;
    } catch (err) {
      return 'ERR ' + String(err?.message ?? err);
    }
  }, source);
  if (svg.startsWith('ERR ')) {
    console.error(`${file}: ${svg}`);
    process.exitCode = 1;
    continue;
  }
  await snap(svg, file.replace(/\.mmd$/, '.png'));
}
for (const file of dot) {
  await snap(
    viz.renderString(readFileSync(path.join(dir, file), 'utf-8'), { format: 'svg' }),
    file.replace(/\.dot$/, '.png'),
  );
}
for (const file of uc) {
  await snap(
    useCaseSvg(JSON.parse(readFileSync(path.join(dir, file), 'utf-8'))),
    file.replace(/\.uc\.json$/, '.png'),
  );
}
await browser.close();
