import type { Kysely, Transaction } from 'kysely';
import type { Database } from '../db/index.js';
import type { BanNoticeDTO, HostState } from '@haven/shared';

/** Loads the host's current status/suspension for the rules engine's `HostState` shape. */
export async function loadHostState(
  trx: Transaction<Database>,
  hostUserId: string,
): Promise<HostState> {
  const row = await trx
    .selectFrom('haven.residents')
    .select(['status', 'hosting_suspended_until'])
    .where('user_id', '=', hostUserId)
    .executeTakeFirst();
  if (!row) {
    // No resident row at all behaves like "not verified" — the rules engine denies
    // with HOST_NOT_VERIFIED either way, which is the correct outward behaviour.
    return { status: 'pending', suspendedUntil: null };
  }
  return { status: row.status, suspendedUntil: row.hosting_suspended_until };
}

/** The guest's name as hosts see it: the registered visitor's, else the name invited. */
export async function loadGuestName(
  trx: Transaction<Database>,
  visit: { visitor_id: string | null; invited_name: string | null },
): Promise<string> {
  if (visit.visitor_id) {
    const visitor = await trx
      .selectFrom('haven.visitors')
      .select('full_name')
      .where('id', '=', visit.visitor_id)
      .executeTakeFirst();
    if (visitor) return visitor.full_name;
  }
  return visit.invited_name ?? 'Your guest';
}

/** Host full name and room number — the `{hostName}`/`{room}` placeholders of SDD §15. */
export async function loadHostIdentity(
  trx: Transaction<Database>,
  hostUserId: string,
): Promise<{ fullName: string; room: string }> {
  const row = await trx
    .selectFrom('haven.users')
    .innerJoin('haven.residents', 'haven.residents.user_id', 'haven.users.id')
    .leftJoin('haven.rooms', 'haven.rooms.id', 'haven.residents.room_id')
    .select(['haven.users.full_name', 'haven.rooms.number', 'haven.residents.claimed_room'])
    .where('haven.users.id', '=', hostUserId)
    .executeTakeFirst();
  return {
    fullName: row?.full_name ?? 'A resident',
    room: row?.number ?? row?.claimed_room ?? '—',
  };
}

/** BR: is this visitor currently banned, hostel-wide or at this specific hostel? */
export async function isVisitorBanned(
  trx: Transaction<Database>,
  visitorId: string | null,
  hostelId: string,
  now: Date,
): Promise<boolean> {
  if (!visitorId) return false;
  const row = await trx
    .selectFrom('haven.bans')
    .select('id')
    .where('visitor_id', '=', visitorId)
    .where('lifted_at', 'is', null)
    .where((eb) => eb.or([eb('ends_at', 'is', null), eb('ends_at', '>', now)]))
    .where((eb) => eb.or([eb('hostel_id', 'is', null), eb('hostel_id', '=', hostelId)]))
    .executeTakeFirst();
  return row !== undefined;
}

/**
 * BR-09 "Banned guests cannot be invited": SDD §4.4 checks the ban "if known" — at
 * invite time the guest is known only by phone, so a phone that already belongs to a
 * banned guest is refused (DEC-034).
 */
export async function isPhoneBanned(
  trx: Transaction<Database>,
  phone: string,
  hostelId: string,
  now: Date,
): Promise<boolean> {
  const visitor = await trx
    .selectFrom('haven.visitors')
    .select('id')
    .where('phone', '=', phone)
    .executeTakeFirst();
  return visitor ? isVisitorBanned(trx, visitor.id, hostelId, now) : false;
}

/**
 * DEC-034: the active ban this guest is told about at this hostel — the one that lasts
 * longest (no end date first). Null when the guest isn't banned here.
 */
export async function findBanNotice(
  db: Kysely<Database> | Transaction<Database>,
  visitorId: string,
  hostelId: string,
  now: Date,
): Promise<BanNoticeDTO | null> {
  const bans = await db
    .selectFrom('haven.bans')
    .select(['reason', 'ends_at', 'created_by'])
    .where('visitor_id', '=', visitorId)
    .where('lifted_at', 'is', null)
    .where((eb) => eb.or([eb('ends_at', 'is', null), eb('ends_at', '>', now)]))
    .where((eb) => eb.or([eb('hostel_id', 'is', null), eb('hostel_id', '=', hostelId)]))
    .execute();
  const ban = bans.sort(
    (a, b) =>
      (b.ends_at?.getTime() ?? Number.POSITIVE_INFINITY) -
      (a.ends_at?.getTime() ?? Number.POSITIVE_INFINITY),
  )[0];
  if (!ban) return null;
  const [hostel, admin] = await Promise.all([
    db
      .selectFrom('haven.hostels')
      .select('name')
      .where('id', '=', hostelId)
      .executeTakeFirstOrThrow(),
    ban.created_by
      ? db
          .selectFrom('haven.role_assignments')
          .select('user_id')
          .where('user_id', '=', ban.created_by)
          .where('role', '=', 'super_admin')
          .where('revoked_at', 'is', null)
          .executeTakeFirst()
      : undefined,
  ]);
  return {
    hostelName: hostel.name,
    by: admin ? 'admin' : 'warden',
    until: ban.ends_at?.toISOString() ?? null,
    reason: ban.reason,
  };
}
