# Team Members' Roles

## Roles and Responsibilities

The system was divided into modules along the lines of its users, and each module had one owner who designed, built and answered for it ([[tab:team]]). Shared parts, such as the database design, the visit lifecycle and the hostel rules, were agreed by the whole team.

:::table Team members, roles and main deliverables {#tab:team} | widths=20,15,20,45 | size=10
| Name | Roll No. | Role | Main modules and deliverables |
| Naeva Setia | UE238059 | Visit management and administration | Visit lifecycle and its eight states; invites, walk-in requests and overnight stays on the server; overnight approvals; charges, fines and payments; bans and host suspensions; reports and data export; audit log |
| Pankhuri Bhatia | UE238068 | Guest and resident features | Guest journey: invite link, phone sign-in, profile, consent and live photo, My visits; resident journey: sign-up and verification, home screen, inviting guests, approving walk-ins, arrival notices, overnight requests; privacy notice and account deletion |
| Keerat Punia | UE238044 | Gate access and security | Rotating QR code generation on the gate display; gate pairing and gate location; QR validation (time step, signature); GPS entry verification (geofence); scan sessions; check-in and check-out; sign-in passes and their renewal |
| Aarush Bhandari | UE238001 | Warden features | Warden dashboard with live updates; who is inside; Live hostel status; resident verification; rules editor; gate management screens; staff invitations; office charges screen |
:::

[TO FILL: confirm or adjust the module list for each member, and add any other contribution, such as diagrams or this report, that each member wants recorded.]

## How We Worked Together

**Git workflow.** All code lives in one GitHub repository [@repo]. Work was done in small, self-contained changes, each describing what it does and which requirement it serves. The main branch deploys itself to the demonstration version, so everyone could try the latest change on their own phone.

**A shared decision log.** Every choice between alternatives, and every change from the original plan, was written into a shared decision log in the repository, with the date, the context, the alternatives considered and the reason. By the end of the semester the log held 34 decisions.

**Meetings.** [TO FILL: how often and where the team met, and how work was assigned and reviewed; optionally, one disagreement within the team and how it was resolved.]

## Decisions We Settled as a Team

1. **Receptionists do not check guests.** An early design had the reception staff check each guest's identity. Observing the GH-8 reception showed this would not work: the reception is busy, staff change shifts, and they would answer for decisions they could not verify. The team removed the role. The gate display now shows only a QR code and no personal data, and the human check is done by the person who knows the guest: the host, who sees the guest's live photo beside their profile photo.
2. **A first-time walk-in guest scans twice.** The design intended a walk-in guest who signs up at the gate to continue on the same scan. In the built system, after signing up, the guest is asked to scan the gate code once more. Rather than change a security-sensitive part late in the build, the team accepted the extra scan: it affects only a guest's first visit, nothing entered is lost, and every gate action is still backed by a fresh code. The screen was reworded as a next step ("Scan the QR on the gate screen once more to continue. Your details are saved.").
3. **Demonstration data before any real data.** The team could have gone straight to a pilot with real residents. Instead it deployed a demonstration version first, with made-up data, fixed demonstration numbers and no SMS. No one's personal data should be collected before the warden has approved the system in writing, and SMS registration should not be paid for before that approval.
