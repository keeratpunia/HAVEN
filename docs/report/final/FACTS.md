# Facts behind the final report

Every number and claim in `HAVEN-Final-Report.pdf`, with its source in this repository.
Counts were taken on 1 December 2026 at commit `e9fb164` with
`python docs/report/scripts/facts.py`.

| In the report | Value | Source |
|---|---|---|
| API endpoints, app screens | 88; 45 | `facts.py` (route registrations; `apps/mobile/app/**/*.tsx` without layouts) |
| Tables, migrations | 25 tables in schema `haven`; 21 migrations | `supabase/migrations`, `facts.py` |
| Scheduled jobs | 11 (8 SQL + media purge, push receipts, account deletion) | `apps/api/src/jobs/runner.ts`; schedules in `supabase/migrations/20261001000001_init.sql` and `20261020000002_daily_digest.sql` (UTC 16:30 = 22:00 IST, 21:30 = 03:00 IST, 02:30 = 08:00 IST) |
| Notification kinds | 21 | `facts.py` |
| Lines of application code | about 34,000 (API src 17,415 + app 12,972 + shared 3,640 + ui 57) | `facts.py`; tests and SQL not counted |
| Decisions in the log | 34 | `docs/DECISIONS.md` (DEC-001..DEC-034) |
| Commits and dates (schedule table) | first 1 Oct 2026; build 1–4 Oct, 17–21 Oct; deployment 27–29 Nov | `git log --date=short` |
| Visit states / allowed moves | 8 / 19 | `VISIT_TRANSITIONS`, `apps/api/src/visits/stateMachine.ts` |
| Gate code | 10 s step; accepted −1…+2 steps; 80-bit HMAC-SHA256; prefix `HVG1`; timing-safe compare; previous secret 120 s | `apps/api/src/gate/token.ts`, `gate/secret.ts` |
| Gate secret | 32 random bytes, AES-256-GCM | `gate/secret.ts`, `lib/crypto.ts` |
| Geofence | haversine, R = 6,371,000 m; fix ≤ 60 s; accuracy ≤ 75 m default; radius 50 m default; 3 attempts | `visits/geo.ts`, `gate/geofence.ts`, `gates.max_accuracy_m default 75` and `radius_m default 50` (init migration), `gate/scanSessions.ts` |
| Scan session | 10 minutes | `gate/scanSessions.ts` |
| OTP | 6 digits; HMAC-SHA256(pepper, phone‖"|"‖code); 5 min; resend 30 s; 3 per phone per 10 min; 10 per IP per hour; 5 attempts; CAPTCHA from the 4th request per IP | `auth/otp.ts`, `auth/otp-service.ts` |
| Sign-in passes | access 15 min HS256; refresh 32 bytes, 30 days, SHA-256 stored, rotated, reuse ends session; cookie httpOnly, Secure, SameSite=Lax, path /v1/auth | `auth/jwt.ts`, `auth/sessions.ts`, DEC-028 |
| Outbox | every 2 s, 50 rows, `for update skip locked`, retries 10 s / 30 s / 2 min / 10 min | `notify/worker.ts` |
| Live updates | LISTEN/NOTIFY + SSE; 15 s polling fallback | `stream/hub.ts`, DEC-028 |
| Photos | ≤ 3 MB, magic bytes, EXIF stripped, ≤ 720 px, SHA-256 de-duplication, 3 private buckets, 120 s signed links | `gate/media.ts`, `media/routes.ts`, `media/signing.ts` |
| Retention | 1 day (scan sessions, OTP), 180 days (gate photos), 365 days after last visit (profile photo, name, phone), on decision (ID card), 90 days (notification text), 2 years (visits' invited name/phone, audit log) | `supabase/migrations/20261020000003_retention_redact_sms_phone.sql`; privacy copy in `packages/shared/src/copy/en.ts` |
| Overstay | 15 min grace, warden after 30 min; night check 22:00 | `job_flag_overstays`, `job_night_sweep` (latest migrations), GH-8 rules config |
| Business rules (20:00, 22:00, 3 nights, ₹50, ₹150, 3 guests, 10 min, 7 / 30 days, ₹400) | GH-8 rules version 1 | `GH8_RULES_CONFIG_V1`, `packages/shared/src/rules` |
| Permissions by role | as in Fig. 6.4 and Table 6.3 | `apps/api/src/admin/policy.ts`, `apps/api/src/visits/policy.ts` |
| Demonstration version | address, demo numbers 01–09, code 123456, no SMS, free plans, Singapore | DEC-026, DEC-028, DEC-030, DEC-032; `docs/PHONE-TEST-CHECKLIST.md` |
| Costs | pilot ≈ ₹1,000 (minimum) to ≈ ₹3,200 a month; SMS ≈ ₹0.15–0.25 each, ≈ ₹300 for ~1,000; DLT fee ₹0–5,900; Render ≈ ₹620; Supabase Pro ≈ ₹2,200; domain ≈ ₹50–85 a month | `docs/RELEASE-PLAN.md` §4 and §6 (₹88 = US$1, before GST, marked "verify" there) |
| Non-functional goals | 800 ms / 2 s; 10 s; 5 s; 50 scans/min; 1,000 visits/day; 99.5 %; 30 s / 4 taps; 3 min; ₹1,500 | NFR-01..NFR-06, NFR-09, NFR-14 in `docs/TRACEABILITY.md` |
| Team decisions in Chapter 5 | receptionists not checkers; second scan for first-time walk-ins; demonstration data first | SDD v3 "What changed from v2"; DEC-013; DEC-026 |
| SDG target wording | 4.a, 5.b, 9.5, 11.7, 16.6 | sdgs.un.org goal pages, checked 1 Dec 2026 |
| Screenshots | `scripts/capture.mjs`, local `pnpm demo`, clock 13:00 IST, gate at a placeholder position, illustrated faces, phone numbers and coordinates masked | this folder |
