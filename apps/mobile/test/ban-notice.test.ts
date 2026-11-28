import { ApiError } from '../services/api-client';
import { banFromError, banLines } from '../lib/ban-notice';

/** DEC-034: a banned guest reads who stopped their visits, until when and why. */
describe('ban notice', () => {
  const ban = {
    hostelName: 'Florence Nightingale Hostel',
    by: 'warden' as const,
    until: '2026-12-05T12:00:00.000Z',
    reason: 'Shouted at the gate staff',
  };

  it('reads the ban from a VISITOR_BANNED refusal, and nothing from other errors', () => {
    expect(banFromError(new ApiError('VISITOR_BANNED', 422, 'x', { codes: [], ban }))).toEqual(ban);
    expect(banFromError(new ApiError('VISITOR_BANNED', 422, 'x', { codes: [] }))).toBeNull();
    expect(banFromError(new Error('offline'))).toBeNull();
  });

  it('says who, until when (in Indian time) and why', () => {
    expect(banLines(ban)).toEqual([
      'The warden has stopped your visits to Florence Nightingale Hostel until 5 Dec 2026.',
      'Reason: Shouted at the gate staff',
    ]);
    expect(banLines({ ...ban, by: 'admin', until: null })[0]).toBe(
      'The hostel admin has stopped your visits to Florence Nightingale Hostel.',
    );
  });
});
