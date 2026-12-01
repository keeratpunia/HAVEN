# Project Consideration: Environment, Sustainability, Safety, Ethics, Cost, Industry Standards

Each consideration below shaped a concrete part of the design; [[tab:factors]] at the end summarises them.

## Environment

HAVEN replaces the paper register and paper charge records with database records, and adds **no new hardware**: guests and residents use their own phones, the gate display is the reception's existing laptop or a tablet, and the servers are shared cloud machines that already run thousands of other services. No scanner, kiosk or turnstile has to be made, powered or thrown away, and photos are resized and deleted on a schedule, which keeps stored data small.

## Sustainability

HAVEN is designed to keep running after its authors graduate. It runs on **free or low-cost hosting** (Section 3.5); its code is **maintainable**, with one language, one repository, typed queries and numbered database migrations; and its knowledge is **written down** in setup and deployment guides, a decision log and a requirement-to-code record. Because the rules are settings, the warden can change times, limits and charges without a programmer.

## Safety

- **Knowing who is inside.** Every entry and exit is recorded by the server at the moment it happens. The warden's dashboard and the **Live hostel status** page list every guest inside, by room, at any moment, and the list can be printed or exported in an emergency.
- **Rotating QR codes.** The gate code changes every 10 seconds, is accepted for at most 30 seconds and carries a cryptographic signature (Section 6.4.1), so a photograph of it sent to someone else soon stops working.
- **GPS check at the gate.** The phone's recent, accurate GPS position must be inside a circle around the gate (Section 6.4.2), so a code sent to someone far away is useless.
- **The host sees a live photo** taken by the camera at every entry (no saved pictures), beside the guest's profile photo, so a borrowed account is noticed.
- **Overstay alerts and escalation.** Fifteen minutes after a visit's end time, the host is told the guest is still inside; thirty minutes after that, the warden is alerted with the guest's name, host and room. At 10 pm every day guest still inside is listed for the warden (the night check), and the warden can check a guest out with a recorded reason.
- **Bans.** The warden can ban a guest. The guest is refused at the gate with the reason and the end date, and the host is told that the visit is off.

Check-out is never refused, so no guest is trapped inside by a rule or a weak GPS signal; a failed GPS check on exit is only flagged.

## Ethics

HAVEN handles phone numbers, photos and locations, which are personal data under India's DPDP Act, 2023 [@dpdp]. The team followed one principle: **collect the least, show it to the fewest, keep it the shortest, and record who looked.**

- **Data minimisation.** A guest gives only a phone number, a name, a gender (needed by the hostel's rules on where a guest may meet the host) and a photo. The location is read only at the moment of a scan, never tracked. Residents' own movements are not recorded at all. There are no analytics or advertising tools.
- **Privacy of photos and identity documents.** Photos are kept in private storage and shown only through links that expire after 120 seconds. Office staff never see a guest's phone number or photo; this is enforced in the server's responses, not just hidden on screen. A resident's ID-card photo, used once by the warden to verify them, is deleted as soon as the warden decides.
- **Retention schedule.** Old data is deleted or anonymised automatically every night (Section 6.4.6). For example, gate photos are deleted after 180 days, and a guest who has not visited for a year is anonymised.
- **Consent.** Before giving anything beyond a phone number, guests and residents read a short privacy notice and tick a consent box; the version they agreed to and the time are stored. Guests confirm they are 18 or older.
- **Accountability and deletion.** Every change, and every view of sensitive data such as photos or exports, is written to an audit log without personal data. Any user can delete their account; photos and personal details are removed and only the anonymous visit record is kept.
- **Demonstration data first.** The team decided that the deployed version would hold only made-up demonstration data, and would accept only a fixed set of demonstration phone numbers, until the warden has seen the system and given written approval for a pilot. No real person's data has been collected.

## Cost

[[tab:cost]] compares what HAVEN costs to run. The pilot figures are estimates from the providers' price lists in November 2026 (₹88 to the US dollar, before GST), to be confirmed before a pilot.

:::table Running cost of HAVEN (₹ per month) {#tab:cost} | widths=34,22,44 | size=10
| Item | Demonstration version | Real pilot, about 200 residents (estimate) |
| Web hosting (Vercel) | 0 | 0 (free plan) |
| API server (Render) | 0 (sleeps when idle) | about 620 (always-on plan) |
| Database and storage (Supabase) | 0 | 0, or about 2,200 for the paid plan with daily backups |
| SMS for one-time codes | 0 (no SMS sent) | about 300 for about 1,000 SMS |
| Domain name | 0 | about 50–85 |
| Gate display | 0 (existing laptop) | 0 (existing laptop or tablet) |
| **Total** | **0** | **about 1,000 (minimum) to 3,200 (with paid database)** |
:::

The main recurring cost is SMS: each guest sign-in sends one one-time code at about ₹0.15 to ₹0.25 per message, plus a one-time sender registration (Section 3.6) reported at ₹0 to ₹5,900. Residents and staff stay signed in for up to 30 days, so most sign-ins are guests'.

## Industry Standards

HAVEN was **designed with reference to** the following standards and regulations. It has not been certified against any of them; they guided specific design choices.

- **India's DPDP Act, 2023** [@dpdp]: notice and consent before collecting data, purpose limitation, deletion on request and retention limits (Section 3.4).
- **OWASP Top 10 and the OWASP Application Security Verification Standard (ASVS)** [@owasp-top10], [@asvs]: one central permission check on every request, input validation on every request, parameterised database queries, no error details in replies, rate limits, short-lived sign-in passes and security headers on the website.
- **WCAG 2.1 level AA** [@wcag] (web accessibility guidelines): touch targets of at least 48 × 48 pixels, text labels on every control for screen readers, and every status shown in words, not by colour alone.
- **RFC 2104 (HMAC)** [@rfc2104] for the gate code signatures and the stored one-time codes.
- **RFC 6238-style time steps** [@rfc6238]: like the time-based codes of authenticator apps, the gate code is computed from a secret and the current 10-second time step, so the display works even without an internet connection.
- **RFC 7519 (JSON Web Token)** [@rfc7519] for sign-in passes, with the signing algorithm fixed so that a forged "unsigned" pass is refused.
- **TLS 1.2 or later** [@rfc5246] for every connection: browser to website, website to server and server to database, where the database's certificate is verified.
- **NIST SP 800-38D (AES-GCM)** [@gcm] for encrypting the gate secrets.
- **TRAI's commercial communication (DLT) regulations** [@trai]: SMS sent in India must use a registered sender and pre-approved templates. HAVEN's SMS texts are written as fixed templates with variables so that they can be registered before the pilot.

:::table Summary: each factor, the design decision and its benefit {#tab:factors} | widths=17,47,36 | size=10
| Factor | Design decision | Benefit |
| Environment | Paperless records; phones and laptops people already own; small, auto-deleted photos | No paper register, no new hardware to make or discard |
| Sustainability | Free or low-cost hosting; one language and repository; rules as settings; written decisions and guides | Affordable to run; can be maintained and handed over |
| Safety | Live list of who is inside; 10-second rotating signed QR; GPS check; live photo to the host; overstay alerts, escalation and the 10 pm night check; bans | The warden knows who is inside; shared codes and borrowed accounts are caught |
| Ethics | Minimal data; private photos with 120-second links; office sees no phones or photos; consent recorded; automatic retention; audit of reads; account deletion; demonstration data only until approval | Respects guests' and residents' privacy; follows the DPDP Act |
| Cost | Free plans for the demonstration; about ₹1,000 a month for a pilot; SMS only for sign-in codes | Affordable for a hostel budget |
| Industry standards | DPDP Act, OWASP Top 10 and ASVS, WCAG 2.1 AA, HMAC, time-step codes, JWT, TLS 1.2+, AES-GCM, TRAI DLT | Uses established, widely reviewed methods instead of home-made ones |
:::
