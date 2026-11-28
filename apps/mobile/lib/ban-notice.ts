import { formatDateWithYear, type BanNoticeDTO } from '@haven/shared';

/**
 * DEC-034: what a banned guest reads — who stopped their visits, until when, and why.
 * The API sends `details.ban` with VISITOR_BANNED only to the guest themself.
 */
export function banFromError(err: unknown): BanNoticeDTO | null {
  if (typeof err !== 'object' || err === null || !('details' in err)) return null;
  const details = (err as { details?: unknown }).details;
  if (typeof details !== 'object' || details === null || !('ban' in details)) return null;
  const ban = (details as { ban?: unknown }).ban;
  if (typeof ban !== 'object' || ban === null || !('hostelName' in ban)) return null;
  return ban as BanNoticeDTO;
}

export function banLines(ban: BanNoticeDTO): string[] {
  const who = ban.by === 'admin' ? 'The hostel admin' : 'The warden';
  const until = ban.until ? ` until ${formatDateWithYear(ban.until)}` : '';
  return [`${who} has stopped your visits to ${ban.hostelName}${until}.`, `Reason: ${ban.reason}`];
}
