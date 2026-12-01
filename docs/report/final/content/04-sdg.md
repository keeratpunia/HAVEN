# Mapping with Sustainable Development Goals and Complexity Level

## Mapping with the Sustainable Development Goals

The United Nations' 17 Sustainable Development Goals (SDGs) are divided into specific targets. [[tab:sdg]] lists the targets HAVEN contributes to, quoting each target's wording from the United Nations' official SDG pages, and explains the link. SDGs 4, 5 and 16 are the primary goals; SDGs 11 and 9 are secondary.

:::table Mapping of HAVEN to SDG targets {#tab:sdg} | widths=17,38,45 | size=10
| Goal | Target (official wording) | How HAVEN contributes |
| SDG 4 Quality Education | **4.a** "Build and upgrade education facilities that are child, disability and gender sensitive and provide safe, non-violent, inclusive and effective learning environments for all" [@sdg4] | A university hostel is part of the learning environment. HAVEN makes it safer by recording every outsider who enters, linking each guest to a responsible resident and alerting the warden to overstays. |
| SDG 5 Gender Equality | **5.b** "Enhance the use of enabling technology, in particular information and communications technology, to promote the empowerment of women" [@sdg5] | GH-8 is a girls' hostel. HAVEN gives its residents and its warden a technology that lets residents receive guests freely and safely, with control in their own hands (they invite, approve and see each guest's live photo), instead of restrictions enforced only on paper. |
| SDG 16 Peace, Justice and Strong Institutions | **16.6** "Develop effective, accountable and transparent institutions at all levels" [@sdg16] | Every entry, approval, ban, charge and payment is recorded with who did it and when, in an audit log that cannot be altered. Fines and charges can be applied fairly, based on records rather than memory. |
| SDG 11 Sustainable Cities and Communities | **11.7** "By 2030, provide universal access to safe, inclusive and accessible, green and public spaces, in particular for women and children, older persons and persons with disabilities" [@sdg11] | The hostel's common spaces, such as the Visitors' Room where guests meet residents, become safer through knowing who is present; the web app follows accessibility guidelines. |
| SDG 9 Industry, Innovation and Infrastructure | **9.5** "Enhance scientific research, upgrade the technological capabilities of industrial sectors in all countries, in particular developing countries, including, by 2030, encouraging innovation …" [@sdg9] | A low-cost, locally built digital system that replaces a paper process with phones people already own; its design is openly available for other hostels and institutions. |
:::

## Complexity Level: High

We classify HAVEN's complexity as **High**, because it combines several kinds of difficulty, each needing its own design work:

- **Multiple roles with different rights.** Five kinds of users and a gate device, each allowed different actions on different data. One central permission function decides every request, and each role receives a differently filtered reply (office staff, for example, never receive phone numbers or photos).
- **A strict visit lifecycle.** A visit moves through eight states with exactly nineteen allowed moves (Section 6.3.4). Any other move is refused, so a visit can never end up in an impossible situation.
- **Cryptographic rotating QR codes.** The gate display computes a new signed code every 10 seconds from a secret it received once at pairing, and the server verifies the code's age and signature with a timing-safe comparison (Section 6.4.1).
- **Geofencing.** The server computes the distance between the phone and the gate with the haversine formula, and also judges the GPS reading's accuracy and age (Section 6.4.2).
- **Real-time updates, background jobs and reliable notifications.** The warden's screens update live; eleven scheduled jobs expire requests, flag overstays, run the night check and delete old data; and messages are queued in the same transaction as the change they describe (Section 6.4.5).
- **Privacy and retention engineering.** Consent records, automatic deletion schedules, photo handling, masked logs and audited reads were designed in from the start, following the DPDP Act.
- **Cloud deployment** across three providers with a verified encrypted database connection.

In numbers, the prototype has 88 API endpoints, 45 app screens, 25 database tables built through 21 recorded migrations, 11 scheduled jobs and 21 kinds of notification, in about 34,000 lines of application code.
