# Future Scope

Turning the demonstration version into a service that real residents rely on, and then one the whole university can use, needs the work below, summarised in [[tab:roadmap]].

:::table Roadmap of future work {#tab:roadmap} | widths=12,40,48 | size=10
| Stage | Work | Depends on |
| 1 | Written approval from the warden; privacy notice and message wording approved | The warden's review of the demonstration version |
| 2 | Pilot deployment in Mumbai; SMS sender and templates registered; Google sign-in; gate radius measured on site | Stage 1; SMS registration time and fee |
| 3 | Pilot in GH-8 for a few weeks; adjust rules and screens from experience | Stage 2 |
| 4 | Android app with push notifications; kiosk-mode gate tablet; offline entries | Stage 3 |
| 5 | UPI payments; Hindi and Punjabi; warden analytics (counts only) | Stage 3; payment gateway account |
| 6 | Formal DPDP review; ERP integration; multi-hostel rollout | University approval and agreements |
:::

## A Real Pilot in GH-8

The first step is a pilot with real residents of GH-8, only after the warden's **written approval** of the system, its privacy notice and its messages, on a separate deployment with its own database in India (Mumbai region) and an always-on server. It also needs **real SMS one-time codes**: in India every business SMS must come from a sender registered with pre-approved templates on the regulator's Distributed Ledger Technology (DLT) platform [@trai]; HAVEN's messages are already fixed templates. Residents and staff will sign in with Google, as designed, and the gate's radius will be tuned on site from real scans.

## An Android App and Push Notifications

Because the app is built with Expo and React Native, the same code can be built as an Android app with little change. It would receive **push notifications** even when closed, so a resident hears about a walk-in guest at once. iPhone users would keep the installable web app, with browser push notifications.

## A Kiosk-Mode Gate and Offline Handling

A **kiosk mode** would lock a spare tablet to the gate page, restart it after a power cut, keep the screen awake and stop anyone closing it. The display already works offline, but the guest's phone needs the internet to check in; a future version could let the host's phone or the display record an entry and send it when the connection returns, keeping the same protections against shared codes.

## UPI Payment of Guest Charges

A **UPI** payment link or QR code on the charges screen would let a resident pay an overnight charge and have it confirmed automatically, given a payment gateway account and a refund process.

## Multi-Hostel Support, University-Wide Rollout and ERP Integration

HAVEN's database already separates hostels: rules, gates, residents, wardens and data are per hostel. A university-wide rollout would add a hostel picker for guests, each hostel's own timings and charges, and a central view for the Dean of Student Welfare with numbers only. Linking HAVEN to the university's student records (its ERP system) would confirm a resident's enrolment and allotment automatically, given a secure interface and a data-sharing agreement.

## Warden Analytics and Hindi and Punjabi Support

A small **analytics dashboard** could show the warden trends such as visits per hour, overnight stays per month and overstays, as counts only, never profiles of individual guests. Because all user-facing text is kept in one place, **Hindi and Punjabi** versions can be added for guests more comfortable in those languages.

## A Formal DPDP Review

HAVEN was designed with reference to the DPDP Act, 2023 [@dpdp], but before a university-wide rollout a data-protection professional should review its privacy notice, consent records, retention and cloud contracts.
