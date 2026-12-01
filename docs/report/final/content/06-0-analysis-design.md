# Software / System Analysis and Design

## Requirement Gathering

### Sources of Requirements

The requirements came from three sources.

- **Our own experience of living in GH-8** and of receiving guests there: how a guest is announced, what happens when a guest stays late, and how overnight stays are requested and paid for.
- **Observing the reception process**: what the paper register records and what it leaves out, who writes in it, and what the reception staff are, and are not, in a position to check.
- **The written rules**: Panjab University's hostel rules on guests (rules 26.1 to 26.8) and the GH-8 warden's notices on visiting hours, overnight guests and fines. These became the twenty business rules that HAVEN stores as settings, such as "day guests must check in before 8 pm" and "at most three nights per resident per month".

[TO FILL: any other method the team used, for example conversations with the warden, the office or the reception staff, with dates.]

### Stakeholders

[[tab:stakeholders]] lists the people affected by HAVEN and what each needs from it.

:::table Stakeholders and their needs {#tab:stakeholders} | widths=22,78
| Stakeholder | Needs |
| Residents | Invite guests easily; approve unexpected guests from their phone; not be blamed for guests they did not invite |
| Guests | Enter quickly without installing an app; know clearly why entry is refused |
| Warden | Know who is inside at any moment; enforce the hostel's rules fairly; be alerted to overstays; records for disputes and fines |
| Office staff | A clean list of charges to confirm and mark paid |
| Reception staff | No new duties or responsibilities; nothing to check by hand |
| University administration | Data protection compliance; low cost; a system other hostels can adopt |
:::

### Functional Requirements

A **functional requirement** describes something the system must do. [[tab:fr]] groups the main ones by user.

:::table Functional requirements by user {#tab:fr} | widths=18,82 | size=10 | split=yes
| User | The system must let this user… |
| Guest | sign in with a phone number and a six-digit one-time code (OTP); give a name, gender, consent and a live profile photo once; open an invite link; scan the gate QR code and check in or out with a live photo; ask for entry without an invite (walk-in) by choosing the host's room; see their own visits and any ban, with its reason; delete their account |
| Resident | sign up with room number, ID-card photo and selfie, and wait for the warden's verification; invite a guest for a time window (up to 7 days ahead) and share the link; approve or reject a walk-in within 10 minutes, seeing the guest's live photo beside the profile photo; see each invited guest's arrival with the live photo; confirm a guest whose GPS check failed; register a guest who has no smartphone; request an overnight stay (up to 30 days ahead); mark a guest as left; see their charges |
| Warden | verify or reject residents; approve or reject overnight requests, seeing the host's history and the charge; see everyone inside, live; print or export the Live hostel status; check a guest out with a reason; ban a guest or suspend a host; edit the hostel's rules; pair the gate display and set its location; invite office staff; waive charges and fine hosts; download reports; read the audit log |
| Office staff | see the hostel's charges; confirm a charge; mark it paid with a receipt number |
| Super admin | create hostels and invite wardens; verify residents, manage bans, rules and gates, and read the audit log across hostels |
| Gate display | pair once with a one-time code; show a new signed QR code every 10 seconds, even when offline; report that it is alive every minute |
| System (automatic) | expire unanswered walk-ins after 10 minutes; flag overstays 15 minutes after the end time and escalate to the warden 30 minutes later; list day guests still inside at 10 pm; delete old data on schedule; send each notification reliably, once |
:::

### Non-functional Requirements

A **non-functional requirement** describes how well the system must do its job. [[tab:nfr]] lists the main ones. The performance figures are design goals for the pilot; they are not measurements.

:::table Non-functional requirements {#tab:nfr} | widths=20,80 | size=10
| Quality | Requirement |
| Security | Every request passes one central permission check; every input is validated; secrets are stored only as hashes or encrypted; sign-in passes last 15 minutes; all traffic uses HTTPS; security headers block common web attacks |
| Privacy | Collect only what is needed; show each role only what it may see; delete data automatically on schedule; record consent; record who viewed sensitive data |
| Performance (goals) | Scan to check-in: under 800 ms on the server and under 2 s end to end on a 4G phone; host notified within 10 s; warden's dashboard updated within 5 s; 50 scans a minute at one gate; 1,000 visits a day per hostel |
| Usability on phones | Works in Chrome on Android and Safari on iPhone; touch targets at least 48 px; a returning guest checks in within 30 s and 4 taps; a first-time guest within 3 minutes |
| Availability | Server available 99.5% of the time between 7 am and 11 pm during a pilot; gate display keeps working through short internet cuts |
| Maintainability | Typed code throughout; rules as data, not code; every database change as a recorded migration |
| Cost | Pilot running cost at most ₹1,500 a month |
:::

## Feasibility Study

### Technical Feasibility

Every technical piece HAVEN needs is available in ordinary phones and in standard, well-documented software. Phone browsers can open the camera without a file picker, read QR codes and report GPS position with its accuracy [@mdn-geo]; servers can push live updates to a browser over a connection that stays open (Server-Sent Events [@mdn-sse]); PostgreSQL can run scheduled jobs and enforce rules inside the database [@postgres]. The riskiest part, GPS indoors, was handled in the design: the circle around the gate is configurable, the accuracy of each reading is checked, and if GPS fails three times the host can confirm the guest instead, so a weak signal never blocks entry.

### Economic Feasibility

Development used free and open-source software and the team's own laptops, and the demonstration version runs on free plans, so the project has cost nothing so far. A pilot would cost about ₹1,000 to ₹3,200 a month, plus up to about ₹5,900 once for SMS sender registration ([[tab:cost]]), which is within reach of a hostel's budget.


### Operational Feasibility

HAVEN fits the way the hostel already works. Guests open a link and scan a QR code; residents tap Approve; the reception staff have nothing new to do; and the warden gets information that is not available today. The gate display must stay powered, but a short internet cut does not stop it, because it computes its codes locally.

### Legal and Ethical Feasibility

The DPDP Act, 2023 [@dpdp] allows personal data to be processed for a stated, lawful purpose with the person's consent. HAVEN's purpose, hostel entry security, is narrow and stated in the privacy notice; consent is recorded with its version; data is deleted on a fixed schedule; and users can delete their accounts. The ethical choice to run only on demonstration data until the warden approves a pilot (Section 3.4) means no personal data is processed before the institution has agreed. Sending SMS in India requires registration under TRAI's regulations [@trai], which is planned for the pilot.

### Schedule Feasibility

[[tab:schedule]] shows the timeline. The build was planned in small, separately usable modules, so a working system existed early.

:::table Project schedule {#tab:schedule} | widths=25,75 | size=10
| Period | Work |
| [TO FILL: months] | Study of the GH-8 process and the hostel rules; written design: rules, user flows, data model, security |
| 1 to 4 October 2026 | Foundation: database, server, rules engine, sign-in, visit lifecycle, guest web pages and the gate module |
| 17 to 21 October 2026 | Resident, warden and office screens; notifications, scheduled jobs, data retention and account deletion; progress report |
| 27 to 29 November 2026 | Phone-first screens, installable web app, deployment of the demonstration version, refinements after the team's walkthrough |
| 1 to 2 December 2026 | Final presentation |
:::

## Design: Use Case Diagrams and Flowcharts

This section presents the design as a set of diagrams. The same colours are used in every diagram: amber for the guest, teal for the resident, indigo for the warden, grey for the gate display, blue for the server and green for stored data.

### System Architecture

HAVEN is a **modular monolith**: one server program divided into modules, rather than many small services. This is simpler to run and to understand, and suits the scale of a hostel. [[fig:arch]] shows its parts. All screens are built from one Expo code base and run in the browser. Every request goes to one Fastify API, where it passes the same checks (sign-in pass, input validation and the permission check) before any module acts. The modules use a shared **rules engine**, which has no clock and no database access of its own: it is given the visit, the rules and the time, and returns a decision. Changes are saved in the PostgreSQL database in one transaction together with an audit record and any notification. A notification sender delivers queued messages, a job runner handles time-based work, and a live-update hub pushes changes to the warden's open screens. Apps never touch the database directly.

@figure diagrams/architecture.png | System architecture of HAVEN {#fig:arch} | h=315

### Deployment

[[fig:deploy]] shows where each part runs in the demonstration version. The browser only ever talks to one web address on Vercel. Vercel serves the app's files and forwards every request whose path starts with `/v1/` to the API on Render. Keeping a single address means the sign-in renewal cookie stays a first-party cookie, which iPhone Safari would otherwise block, and the browser needs no permission to call another site. The API connects to the database through Supabase's connection pooler over TLS, verifying the database's certificate. Photos are served directly from private storage through links signed for 120 seconds.

@figure diagrams/deployment.png | Deployment of the demonstration version {#fig:deploy}

### Use Case Diagrams

A **use case diagram** shows who uses a system and for what. [[fig:uc-people]] shows the guest's and the resident's use cases; one case, confirming a guest whose GPS check failed, involves both. [[fig:uc-staff]] shows the staff roles and the gate display. The super admin shares several cases with the warden but across all hostels, while the office staff touch only charges.

@figure diagrams/usecase-people.png | Use cases of the guest and the resident {#fig:uc-people} | h=290

@figure diagrams/usecase-staff.png | Use cases of the warden, office staff, super admin and gate display {#fig:uc-staff} | h=290

### Visit Lifecycle

@figure diagrams/state.png | Visit lifecycle: states and the allowed moves between them {#fig:state} | rotate=yes | h=560

A visit has eight states and exactly nineteen allowed moves ([[fig:state]]): four that create a visit and fifteen between states. All are listed in one table in the server's code, which every action consults first; any other move is refused, so a visit can never be, for example, checked out before it was approved.

### Entity-Relationship Diagram

@figure diagrams/er.png | Entity-relationship diagram of the main tables {#fig:er} | h=560

The database has 25 tables. [[fig:er]] shows the 17 main ones with their key columns, where PK marks a table's primary key and FK a reference to another table; a crow's foot marks the "many" end of a link. A hostel has rooms, rules versions and gates; a gate has paired display devices and scan sessions; a resident is a user with a room; a visit links a resident (the host) and a guest, and owns its gate events, approvals, charges and notifications. Records are never deleted in normal use: a resident who moves out is marked as left, a ban is lifted rather than erased, and the tables of gate events, approvals, rule versions and the audit log can only be added to, never edited, which the database itself enforces.

### Sequence Diagrams

A **sequence diagram** shows the messages exchanged between participants over time, from top to bottom. [[fig:seq-invite]] follows an invited guest from the invite to check-in. The slow steps (sign-in, profile, photo) happen once, before the guest reaches the gate. At the gate, the code is checked for age, signature and distance, and a ten-minute **scan session** is opened for that phone, so the check-in itself is quick. Because the host invited this guest, the arrival is a notice with the live photo, not a question.

@figure diagrams/seq-invite.png | Sequence: invite to gate check-in {#fig:seq-invite} | h=470

[[fig:seq-walkin]] shows a guest who arrives without an invite. The hostel's time rules are judged at the moment of the scan, so a guest who scans at 7:58 pm and is approved at 8:03 pm is still admitted. The host has ten minutes to answer; a job that runs every minute expires requests that are not answered.

@figure diagrams/seq-walkin.png | Sequence: walk-in guest approved by the host {#fig:seq-walkin} | h=420

[[fig:seq-checkout]] shows check-out. The guest scans the same QR code; the server sees that this guest is inside and offers check-out. Check-out is never refused by a rule, and a failed GPS check on exit is recorded but allowed. [[fig:seq-overstay]] shows the overstay alert: a scheduled job inside the database finds guests past their end time and queues notices, first to the host and then, thirty minutes later, to the warden.

@figure diagrams/seq-checkout.png | Sequence: check-out at the gate {#fig:seq-checkout} | h=360

@figure diagrams/seq-overstay.png | Sequence: overstay alert and escalation {#fig:seq-overstay} | h=250

### Flowchart of the Gate Check

@figure diagrams/flow-gate.png | Flowchart: QR validation and GPS check at the gate {#fig:flow-gate} | h=540

[[fig:flow-gate]] is the flowchart of what happens when a guest scans the gate code: the code's format, age and signature are checked first, and then the GPS reading. Three failed GPS attempts, or a refused location permission, send the guest to their host, who can confirm them; such an entry is marked "location not verified" for the warden to review.

### Data-Flow Diagrams

A **data-flow diagram** (DFD) shows how data moves between people, processes and stores. The level-0 diagram ([[fig:dfd0]]) treats HAVEN as a single process and shows what each user sends to it and receives from it. The level-1 diagram ([[fig:dfd1]]) opens that process into its seven main processes and six data stores; the resident appears twice to keep lines from crossing, a usual DFD convention.

@figure diagrams/dfd0.png | Data-flow diagram, level 0 (context diagram) {#fig:dfd0} | h=360

@figure diagrams/dfd1.png | Data-flow diagram, level 1 {#fig:dfd1}

## Implementation

The implementation is organised by module, following the ownership in [[tab:team]]. This section explains the key algorithms, with short excerpts from the code [@repo].

### Rotating QR Code (Gate Access and Security, Keerat Punia)

When the warden pairs a gate display, the server generates a random 32-byte secret for that gate, stores it encrypted with AES-256-GCM, and sends it once to the display. The display then computes a new code every 10 seconds on its own, from the current **time step**, [[eq:step]], where *t* is the time in milliseconds since 1 January 1970 (UTC):

@eq step {#eq:step}

The code is the gate's short identifier, the time step and a signature. The signature is the first 80 bits of an HMAC-SHA256 [@rfc2104] of a fixed prefix, the gate identifier and the time step, keyed with the gate's secret *K*, [[eq:mac]]:

@eq mac {#eq:mac}

When a guest scans, the server recomputes the time step from its own clock and accepts the code only if [[eq:age]] holds, that is, if the code is at most two steps (up to 30 seconds) old, or one step ahead to allow for a display whose clock runs slightly fast:

@eq age {#eq:age}

The server then recomputes the signature with the gate's secret and compares it using a **timing-safe comparison**, which takes the same time wherever the bytes differ, so response times reveal nothing about the correct signature. Nothing about the codes is stored: the server recomputes them. With 80 bits, guessing a valid signature with *n* attempts succeeds with probability given by [[eq:guess]], which is negligible even for billions of attempts.

@eq guess {#eq:guess}

```ts — apps/api/src/gate/token.ts (shortened)
export const STEP_MS = 10_000;
function macFor(secret: Buffer, gateCode: string, step: bigint): Buffer {
  const msg = `HVG1|${gateCode}|${step.toString()}`;
  return createHmac('sha256', secret).update(msg).digest().subarray(0, 10);
}
// in verifyGateToken():
const serverStep = BigInt(Math.floor(now.getTime() / STEP_MS));
const ageSteps = serverStep - tokenStep;
if (ageSteps < -1n || ageSteps > 2n) {
  throw new AppError('GATE_TOKEN_EXPIRED', 410, 'That code has changed.');
}
const matches = candidates.some((secret) => {
  const expected = macFor(secret, gateCode, tokenStep);
  return expected.length === provided.length && timingSafeEqual(expected, provided);
});
```

A code is deliberately not single-use, so a family arriving together can all scan the same code. Replay is limited instead by the 30-second age and the GPS check. When a gate's secret is replaced, the old secret is still accepted for 120 seconds, so a display that has not yet picked up the new one keeps working.

### GPS Entry Verification (Gate Access and Security, Keerat Punia)

The phone sends its latitude φ, longitude λ, the reading's accuracy and its age. The server computes the distance *d* to the gate with the **haversine formula** [@sinnott], which gives the great-circle distance between two points on a sphere, [[eq:hav]] and [[eq:dist]], where Δφ and Δλ are the differences in latitude and longitude in radians and *R* is the Earth's mean radius:

@eq hav {#eq:hav}

@eq dist {#eq:dist}

Distance alone is not enough, because a phone indoors may report an inaccurate or old cached position. The check therefore also requires a recent and accurate reading, [[eq:gpsok]], where *r* is the gate's radius (50 m by default, set by the warden) and 75 m is the default accuracy limit:

@eq gpsok {#eq:gpsok}

```ts — apps/api/src/gate/geofence.ts
const distanceM = haversineDistanceMeters({ lat: gate.lat, lng: gate.lng }, location);
if (location.fixAgeMs > MAX_FIX_AGE_MS) {          // 60 000 ms
  return { gpsOk: false, gpsFailure: 'stale_fix', distanceM };
}
if (location.accuracy > gate.maxAccuracyM) {        // 75 m by default
  return { gpsOk: false, gpsFailure: 'low_accuracy', distanceM };
}
if (distanceM > gate.radiusM) {                     // 50 m by default
  return { gpsOk: false, gpsFailure: 'outside_geofence', distanceM };
}
return { gpsOk: true, gpsFailure: null, distanceM };
```

The reading's age is computed on the phone, as the difference between the phone's clock and the GPS fix's own time stamp, so a phone whose clock is set wrongly is not penalised. Every other time decision uses the server's clock. The exact coordinates are kept only for one day after the scan session ends.

### Phone Sign-in with One-Time Codes (Guest and Resident Features, Pankhuri Bhatia)

A guest signs in by proving they hold a phone number. The server generates a six-digit code with a cryptographically secure random number generator and stores only its HMAC, keyed with a server secret (a "pepper") and bound to the phone number, [[eq:otp]]:

@eq otp {#eq:otp}

The rules around the code are designed against guessing and abuse: a code expires after 5 minutes; a new code can be requested only after 30 seconds; at most 3 codes per phone in 10 minutes and 10 per internet address in an hour; after 5 wrong attempts the code is locked; and from the fourth request from one address, the "are you human?" check (Cloudflare Turnstile) is required. Only Indian mobile numbers are accepted. In the demonstration version, no SMS is sent at all: only the fixed demonstration numbers are accepted, with a fixed code, and any other number is refused.

### Sign-in Passes and Refresh Rotation (Gate Access and Security, Keerat Punia)

After sign-in, the app holds two tokens. The **access token** is a JSON Web Token [@rfc7519] signed with HMAC-SHA256 that lasts 15 minutes; the server accepts only that one signing algorithm. The **refresh token** is 32 random bytes, valid for 30 days, kept in the browser in a cookie that page scripts cannot read (`httpOnly`, `Secure`, `SameSite=Lax`, limited to the sign-in path). The database stores only its SHA-256 fingerprint.

Each time the app renews its access token, the refresh token is **rotated**: the old one is replaced by a new one, and the old fingerprint is remembered. If a refresh token that has already been replaced is ever presented again, someone must have copied it, so the server ends the whole session, signing out both the thief and the real user [@rotation].


### Notifications and Live Updates (Visit Management and Administration, Naeva Setia)

A notification must never be sent for a change that did not happen, and must not be lost if the server restarts. HAVEN uses the **transactional outbox** pattern [@outbox]: the code that changes a visit does not send anything; it inserts a row into the `notifications` table in the same database transaction as the change. If the transaction fails, the notification disappears with it. A separate sender runs every 2 seconds, claims up to 50 queued rows with a query that skips rows another sender has locked (so no message is claimed twice), delivers them, and retries failures after 10 seconds, 30 seconds, 2 minutes and 10 minutes before marking them failed. Each notification has a unique key, so the same event cannot queue it twice.

```sql — apps/api/src/notify/worker.ts (claim query)
update haven.notifications
   set status = 'sending', attempts = attempts + 1, next_attempt_at = now
 where id in (select id from haven.notifications
               where status = 'queued' and next_attempt_at <= now
               order by created_at limit 50
               for update skip locked)
```

In the demonstration version, notifications appear in the app's notification list and on the live screens. For the pilot, the same rows are delivered as phone push notifications, with an SMS fallback for a few urgent kinds. The warden's screens update live: when a visit changes, the database signals the server (PostgreSQL's LISTEN/NOTIFY [@pg-notify]), and the server forwards the change over an open Server-Sent Events connection [@mdn-sse]. If that channel is not available, the screens fall back to refreshing every 15 seconds.

### Scheduled Jobs and Data Retention (Visit Management and Administration, Naeva Setia)

Time-based rules run as scheduled jobs. Eight run inside the database (with the pg_cron scheduler [@pg-cron] on Supabase) and three in the server; [[tab:jobs]] lists them. Each job is given the current time as a parameter instead of reading a clock, so it can be run for any chosen moment. The overstay rule, for example, is [[eq:overstay]]:

@eq overstay {#eq:overstay}

:::table Scheduled jobs {#tab:jobs} | widths=34,22,44 | size=10
| Job | When | What it does |
| Expire walk-ins | every minute | Expires walk-in requests the host has not answered in 10 minutes |
| Expire approved visits | every 5 minutes | Closes visits whose window ended (never came, or left after stepping out) |
| Flag overstays | every 5 minutes | Flags guests 15 minutes past their end time; escalates to the warden 30 minutes later |
| Gate offline | every 5 minutes | Alerts the warden when a gate display stops reporting |
| Night check | 10:00 pm daily | Lists every day guest still inside for the warden |
| Data retention | 3:00 am daily | Deletes or anonymises old data ([[tab:retention]]) |
| Daily summary | 8:00 am daily | Sends the warden yesterday's numbers |
| Expire sessions and codes | hourly | Removes expired scan sessions and one-time codes |
| Photo purge | hourly | Deletes photo files whose time has come |
| Push receipts | every 5 minutes | Checks delivery of sent push notifications (pilot) |
| Account deletion | every 15 minutes | Carries out requested account deletions |
:::

:::table Retention schedule {#tab:retention} | widths=50,50 | size=10
| Data | Kept for |
| Scan sessions with exact GPS position | 1 day after they expire |
| One-time codes | 1 day |
| Photos taken at the gate | 180 days |
| Guest profile photo, name and phone | 365 days after the guest's last visit, then anonymised |
| Resident's ID-card photo | Deleted as soon as the warden decides |
| Notification texts | 90 days |
| Visit records and the audit log | 2 years; the visit is then cleared of the invited name and phone |
:::

### Photo Storage with Signed Links (Guest and Resident Features, Pankhuri Bhatia)

Every photo goes through the same steps on the server. The upload is limited to 3 MB; the file type is checked from its first bytes (its "magic number"), not from its name; the image is turned upright, resized to at most 720 pixels and re-encoded, which also removes hidden metadata such as the camera's GPS position; and its SHA-256 fingerprint is recorded, so the same picture cannot be submitted twice by a guest as a "live" photo. Files are stored in three private buckets. No photo has a public address: when a permitted user opens one, the server checks their right to see it, records the view for sensitive cases, and redirects the browser to a link that Supabase signs for 120 seconds only.

The app side reinforces this. Live photos come only from the camera (`getUserMedia` in the browser); the app never offers a file picker or the photo gallery, so a guest cannot submit a saved picture of someone else.

### Deployment

The demonstration version runs on three free services ([[fig:deploy]]). The database schema is created by applying the numbered migration files in order. The server is bundled into a single JavaScript file and runs on Render; the web app is exported as static files and served by Vercel, which also adds the security headers (Content Security Policy, HSTS, no framing) and forwards `/v1/` requests to the API. Putting the API behind the web address keeps the sign-in cookie first-party (Section 6.3.2). Secrets such as the token-signing key and the encryption key are set only in the providers' dashboards, never in the code. The free server sleeps after 15 minutes without requests; the timed jobs still run on time because they run inside the database, and the server catches up on queued notifications when it wakes.
