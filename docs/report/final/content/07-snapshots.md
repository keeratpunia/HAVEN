# Project Snapshots and Results/Outcome

## The Demonstration Version

The demonstration version of HAVEN is live at **https://haven-gh8-test-bay.vercel.app** and can be opened on any phone or laptop. It contains only made-up demonstration data, accepts only the demonstration phone numbers in [[tab:demo]], and sends no SMS: the code is always 123456. To sign in as a resident or staff member, open the address, choose **Resident or staff sign-in**, enter the number, tap **Send code**, enter 123456 and tap **Verify**. A guest opens an invite link or chooses **Guest sign-in** and does the same. The first request of the day can take about a minute while the free server wakes up.

:::table Demonstration accounts {#tab:demo} | widths=40,60
| Account | Demonstration number |
| Guests | +91 99999 00001, 00002 or 00003 |
| Resident Priya (room 101), verified | +91 99999 00005 |
| Warden | +91 99999 00007 |
| Office staff | +91 99999 00008 |
| Super admin | +91 99999 00009 |
:::

The screenshots in this chapter were captured automatically from the running app with the same demonstration data, on a phone-sized screen of 360 × 740 pixels, with the demonstration clock set to 1 pm. Every name is fictitious; the faces are simple drawings fed to the camera, not photos of real people; and phone numbers and map coordinates on screen are hidden with dots.

## Guest

A guest needs no app. Simran opens the invite link her host shared ([[fig:g01]]); it names the host and the hostel but no personal details. She confirms her phone number with the six-digit code ([[fig:g02]]) and, on her first visit, gives her name and gender, confirms she is 18 or older and agrees to the privacy notice ([[fig:g03]]).

@phones screenshots/g01-invite-landing.png | Guest: invite link {#fig:g01} || screenshots/g02-otp.png | Guest: one-time code {#fig:g02} || screenshots/g03-profile-consent.png | Guest: profile and consent {#fig:g03}

The profile photo comes from the live camera, with no option to choose a saved picture ([[fig:g04]]). At the gate she scans the QR code with her phone's camera; the server checks the code and her position and offers **Check in** ([[fig:g06]]). After one more live photo she is checked in ([[fig:g07]]).

@phones screenshots/g04-live-camera.png | Guest: live camera, no gallery {#fig:g04} || screenshots/g06-scan-check-in.png | Guest: check-in offered after the scan {#fig:g06} || screenshots/g07-checked-in.png | Guest: checked in {#fig:g07}

A guest without an invite, Kavya, finds her host by room number ([[fig:g08]]), takes a live photo and waits while the request goes to the host ([[fig:g09]]); the screen turns green by itself when the host approves. Leaving, a guest scans the same code and is offered **Check out** ([[fig:g10]]).

@phones screenshots/g08-find-host.png | Walk-in guest: finding the host {#fig:g08} || screenshots/g09-walk-in-waiting.png | Walk-in guest: waiting for the host {#fig:g09} || screenshots/g10-check-out.png | Guest: check-out offered {#fig:g10}

## Rules and Security in Action

HAVEN tells the guest clearly why entry is refused. A code two minutes old, as in a screenshot of the gate passed to someone else, is refused ([[fig:s02]]). A phone about 1 km from the gate fails the GPS check three times and is offered to ask the host instead ([[fig:s03]]). A guest banned by the warden is told who stopped the visits and why ([[fig:s04]]). A walk-in after 8 pm is told that entry has closed for the day.

@phones screenshots/s02-code-changed.png | Guest: an old QR code is refused {#fig:s02} || screenshots/s03-ask-host.png | Guest: not at the gate, ask the host {#fig:s03} || screenshots/s04-banned.png | Guest: refused, with the ban's reason {#fig:s04}

## Resident

The resident's home screen ([[fig:r01]]) shows guests inside now and upcoming visits. The invite form ([[fig:r02]]) takes the guest's name, phone and time window, checked against the hostel's rules, and produces a link to share ([[fig:r03]]).

@phones screenshots/r01-resident-home.png | Resident: home {#fig:r01} || screenshots/r02-create-invite.png | Resident: creating an invite {#fig:r02} || screenshots/r03-share-invite.png | Resident: sharing the invite {#fig:r03}

A walk-in request shows the live photo taken at the gate beside the guest's profile photo ([[fig:r05]]), so the resident can check the person before tapping **Approve**. After an invited guest checks in, the visit shows the photo taken at the gate ([[fig:r04]]). An overnight request in the guest room shows the nights and the charge before it goes to the warden ([[fig:r06]]).

@phones screenshots/r05-walk-in-approval.png | Resident: walk-in request with live photo {#fig:r05} || screenshots/r04-arrival-notice.png | Resident: visit after check-in, with photo {#fig:r04} || screenshots/r06-overnight-request.png | Resident: overnight request and charge {#fig:r06}

## Warden

The dashboard ([[fig:w01]]) shows guests inside, expected, overstaying and waiting for approval, the state of each gate display and the latest events, and updates live. **Inside now** ([[fig:w02]]) lists every guest in the building with host, room and warnings. Opening a visit ([[fig:w03]]) shows the photo taken at the gate beside the profile photo, and a timeline with the distance from the gate at each scan.

@phones screenshots/w01-warden-dashboard.png | Warden: dashboard (live) {#fig:w01} || screenshots/w02-inside-now.png | Warden: guests inside now {#fig:w02} || screenshots/w03-visit-detail.png | Warden: one visit, with photos {#fig:w03}

Overnight requests ([[fig:w04]]) show the host's history and the charge. **Live hostel status** ([[fig:w05]]) lists every guest inside by room, ready to print or export in an emergency; opening it is recorded in the audit log. The rules editor ([[fig:w07]]) changes visiting hours, limits and charges, each change saved as a new version.

@phones screenshots/w04-approvals.png | Warden: overnight approvals {#fig:w04} || screenshots/w05-live-status.png | Warden: Live hostel status {#fig:w05} || screenshots/w07-rules.png | Warden: hostel rules editor {#fig:w07}

## Office Staff and Super Admin

Office staff see only charges ([[fig:o01]]): pending ones to confirm and confirmed ones to mark paid with a receipt number; never a guest's phone or photo. The super admin reads the audit log ([[fig:a01]]), where every change and every view of sensitive data appears with who did it and when, and creates hostels ([[fig:a02]]).

@phones screenshots/o01-office-charges.png | Office: charges {#fig:o01} || screenshots/a01-audit-log.png | Super admin: audit log {#fig:a01} || screenshots/a02-hostels.png | Super admin: hostels {#fig:a02}

## Gate Display and Stored Data

The gate display ([[fig:d01]]) runs on the reception's laptop in landscape. It shows only the rotating QR code, a bar counting down to the next code, and a one-line instruction; no names, photos or numbers.

@figure screenshots/d01-gate-display.png | Gate display on the reception laptop {#fig:d01} | h=200

All records live in one PostgreSQL database. [[fig:x01]] is a view of the demonstration database: the 25 tables of the `haven` schema with their row counts, and the latest rows of the visits and gate-events tables, showing only columns that hold no personal data.

@figure screenshots/x01-database.png | The demonstration database: tables and sample rows {#fig:x01} | h=220

## Results and Outcome

[[tab:before-after]] compares the paper register with HAVEN.

:::table The paper register compared with HAVEN {#tab:before-after} | widths=22,36,42 | size=10
| Aspect | Paper register | HAVEN |
| Who is inside now | Unknown without reading the pages | Live list, by room, at any moment |
| Exit time | Rarely written | Recorded at check-out by the server's clock |
| Host's consent | Not recorded | Invite or approval recorded for every visit |
| Identity | A handwritten name | Verified phone number and a live photo at every entry |
| Overstays | Found on the night round, if at all | Host told after 15 minutes, warden after 30 more; 10 pm night check |
| Shared or copied passes | Not applicable | QR changes every 10 s, accepted for 30 s, only at the gate |
| Overnight charges | Paper slips and manual matching | Charge created on approval; confirmed and marked paid by the office |
| Banned guests | Depends on staff remembering | Refused at the gate with the reason; host told |
| Privacy | Open book at the reception | Each role sees only its data; photos private; old data deleted automatically |
| Records for disputes | Incomplete | Every change and every view of sensitive data in the audit log |
| Cost | Paper | ₹0 for the demonstration; about ₹1,000 a month for a pilot |
:::

The finished prototype does the following from end to end:

- a resident invites a guest, and the guest signs in, gives consent and a live photo, and checks in at the gate with a rotating QR code and a GPS check;
- a guest without an invite asks for entry at the gate and the host approves after seeing the live photo; a guest whose GPS fails is confirmed by the host instead;
- a guest checks out with the same code; overstays are flagged and escalated automatically, and day guests still inside at 10 pm are listed;
- a resident requests an overnight stay, the warden approves it, a charge is created, and the office confirms and records the payment;
- the warden verifies residents, edits rules, pairs the gate display, bans guests (who are told why), sees everyone inside live and reads the audit log;
- personal data is deleted on schedule, any user can delete their account, and all of it runs on free cloud services and people's own devices.
