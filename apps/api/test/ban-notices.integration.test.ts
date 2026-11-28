import type { FastifyInstance } from 'fastify';
import supertest from 'supertest';
import { afterAll, beforeAll, describe, expect, it } from 'vitest';
import { FakeClock } from '../src/lib/clock.js';
import { resetAllHavenTables } from './db-test-helper.js';
import { buildTestApp, db, issueToken } from './app-test-helpers.js';
import { hostelWorld, makeUser, seedVisit, type HostelWorld } from './staff-fixtures.js';
import { makeVerifiedHost } from './visits-fixtures.js';

/**
 * DEC-034: a ban tells people. Every host it touches gets N-GUEST-BANNED (without the
 * warden's reason), and the guest sees who stopped their visits, until when and why.
 */

const NOW = new Date('2026-10-12T06:30:00.000Z'); // 12:00 IST, Monday
const HOUR = 3_600_000;
let app: FastifyInstance;
let clock: FakeClock;
let w: HostelWorld;
let otherHost: string;
let upcoming: string;
let inside: string;

beforeAll(async () => {
  await resetAllHavenTables();
  clock = new FakeClock(NOW);
  app = await buildTestApp(clock);
  w = await hostelWorld();
  await db
    .updateTable('haven.visitors')
    .set({ full_name: 'Kavya Menon' })
    .where('id', '=', w.visitorId)
    .execute();
  otherHost = await makeVerifiedHost(db, w.hostelId);
  inside = await seedVisit({
    hostelId: w.hostelId,
    hostId: w.residentId,
    visitorId: w.visitorId,
    status: 'inside',
    windowStart: new Date(NOW.getTime() - HOUR),
    windowEnd: new Date(NOW.getTime() + HOUR),
  });
  upcoming = await seedVisit({
    hostelId: w.hostelId,
    hostId: otherHost,
    visitorId: w.visitorId,
    status: 'approved',
    windowStart: new Date(NOW.getTime() + 24 * HOUR),
    windowEnd: new Date(NOW.getTime() + 26 * HOUR),
  });
});
afterAll(async () => {
  await app.close();
});

describe('placing a ban (DEC-034)', () => {
  it('tells each host whose visit it touched, without the reason', async () => {
    const warden = `Bearer ${await issueToken(clock, { type: 'user', id: w.wardenId })}`;
    const res = await supertest(app.server)
      .post('/v1/admin/bans')
      .set('Authorization', warden)
      .set('X-Hostel-Id', w.hostelId)
      .send({
        visitorId: w.visitorId,
        allHostels: false,
        endsAt: '2026-12-05T12:00:00.000Z',
        reason: 'Shouted at the gate staff',
      });
    expect(res.status).toBe(201);

    const rows = await db
      .selectFrom('haven.notifications')
      .select(['recipient_id', 'visit_id', 'title', 'body', 'data'])
      .where('kind', '=', 'N-GUEST-BANNED')
      .execute();
    expect(rows).toHaveLength(2);
    const cancelled = rows.find((r) => r.visit_id === upcoming);
    expect(cancelled).toMatchObject({
      recipient_id: otherHost,
      title: expect.stringMatching(/^Kavya Menon can't visit .+ until Sat, 5 Dec$/),
      body: 'The warden has stopped their visits, so your visit on Tue, 13 Oct was cancelled.',
      data: { screen: `/visit/${upcoming}` },
    });
    expect(rows.find((r) => r.visit_id === inside)).toMatchObject({
      recipient_id: w.residentId,
      body: "The warden has stopped their visits. They're inside now; the warden decides when they leave.",
    });
    expect(rows.map((r) => r.body).join(' ')).not.toMatch(/Shouted/);
    const status = await db
      .selectFrom('haven.visits')
      .select(['id', 'status'])
      .where('id', 'in', [upcoming, inside])
      .execute();
    expect(Object.fromEntries(status.map((s) => [s.id, s.status]))).toEqual({
      [upcoming]: 'cancelled',
      [inside]: 'inside',
    });
  });

  it('shows the guest who, until when and why on "My visits"', async () => {
    const guest = `Bearer ${await issueToken(clock, { type: 'visitor', id: w.visitorId })}`;
    const res = await supertest(app.server).get('/v1/me/visits').set('Authorization', guest);
    expect(res.status).toBe(200);
    const hostel = await db
      .selectFrom('haven.hostels')
      .select('name')
      .where('id', '=', w.hostelId)
      .executeTakeFirstOrThrow();
    for (const v of res.body as { banNotice: unknown }[]) {
      expect(v.banNotice).toEqual({
        hostelName: hostel.name,
        by: 'warden',
        until: '2026-12-05T12:00:00.000Z',
        reason: 'Shouted at the gate staff',
      });
    }
  });

  it('names the admin when a super admin placed it, and clears once lifted', async () => {
    const admin = await makeUser('Dean Admin');
    await db
      .insertInto('haven.role_assignments')
      .values({ user_id: admin, role: 'super_admin', hostel_id: null })
      .execute();
    const adminAuth = `Bearer ${await issueToken(clock, { type: 'user', id: admin })}`;
    const warden = `Bearer ${await issueToken(clock, { type: 'user', id: w.wardenId })}`;
    const bans = await supertest(app.server)
      .get('/v1/admin/bans')
      .set('Authorization', warden)
      .set('X-Hostel-Id', w.hostelId);
    for (const b of bans.body.items as { id: string }[]) {
      await supertest(app.server)
        .post(`/v1/admin/bans/${b.id}/lift`)
        .set('Authorization', warden)
        .set('X-Hostel-Id', w.hostelId)
        .send({ reason: 'Apologised' });
    }
    const guest = `Bearer ${await issueToken(clock, { type: 'visitor', id: w.visitorId })}`;
    const cleared = await supertest(app.server).get('/v1/me/visits').set('Authorization', guest);
    expect((cleared.body as { banNotice: unknown }[]).every((v) => v.banNotice === null)).toBe(
      true,
    );

    const placed = await supertest(app.server)
      .post('/v1/admin/bans')
      .set('Authorization', adminAuth)
      .set('X-Hostel-Id', w.hostelId)
      .send({ visitorId: w.visitorId, allHostels: true, reason: 'Repeated trouble' });
    expect(placed.status).toBe(201);
    // BR-09: the banned guest's phone can't be invited (the guest is known by phone).
    const { phone } = await db
      .selectFrom('haven.visitors')
      .select('phone')
      .where('id', '=', w.visitorId)
      .executeTakeFirstOrThrow();
    const host = `Bearer ${await issueToken(clock, { type: 'user', id: otherHost })}`;
    const invite = await supertest(app.server)
      .post('/v1/visits')
      .set('Authorization', host)
      .send({
        kind: 'invite',
        guest: { name: 'Kavya Menon', phone },
        type: 'day',
        windowStart: new Date(NOW.getTime() + 2 * HOUR).toISOString(),
        windowEnd: new Date(NOW.getTime() + 4 * HOUR).toISOString(),
      });
    expect(invite.status).toBe(422);
    expect(invite.body.error.code).toBe('VISITOR_BANNED');
    // The host gets the plain refusal, never the guest's reason.
    expect(JSON.stringify(invite.body)).not.toMatch(/Repeated trouble/);

    const after = await supertest(app.server).get('/v1/me/visits').set('Authorization', guest);
    expect((after.body as { banNotice: unknown }[])[0]).toMatchObject({
      banNotice: { by: 'admin', until: null, reason: 'Repeated trouble' },
    });
  });
});
