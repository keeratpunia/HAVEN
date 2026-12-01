# Introduction

## The Problem at GH-8

Girls Hostel 8 (Florence Nightingale) at Panjab University, Chandigarh, records its guests in a paper register kept at the reception. A guest writes a name, the name of the resident being visited and a time of arrival. The register was designed for a simpler time, and it leaves four practical problems unsolved.

- **No one knows who is inside right now.** The register records arrivals but rarely departures. To find out whether a guest is still in the building, someone has to read through the pages and guess. In an emergency the warden cannot get a reliable list of the outsiders present.
- **No one knows for how long.** A day guest who quietly stays past the visiting hours, or into the night, leaves no trace in the register. Overstays are found, if at all, by the warden's night round.
- **Responsibility is not recorded.** The register does not prove that the resident agreed to the visit, and it is easy to write a false name. After an unauthorised outsider entered the hostel, the warden announced fines for residents who host unregistered guests, but without reliable records such a rule cannot be applied fairly.
- **Overnight charges are handled by hand.** The hostel charges ₹50 a night for a guest staying in a resident's room and ₹150 a night for the hostel guest room. Requests, approvals and payments are tracked on paper, so the office has to match them manually.

## Objectives

The project set out to build a working replacement for the register that is simple enough for daily use at a busy reception. Its objectives are to:

1. record every guest's entry and exit at the moment they happen, with the server's clock and not a handwritten time;
2. make the resident being visited (the **host**) approve or confirm the guest, so that responsibility is clear;
3. stop a QR code from being photographed and reused elsewhere, and check that the guest's phone is really at the gate;
4. give the warden a live list of everyone inside, with warnings for overstays and a night check at 10 pm;
5. handle overnight requests and their charges from request to payment;
6. protect personal data by design, following India's Digital Personal Data Protection (DPDP) Act, 2023 [@dpdp]; and
7. run on phones and laptops that people already own, with no new hardware.

## Scope and Users

HAVEN, short for **Hostel Access and Visitor Entry Network**, is a web application that works in any phone or laptop browser and can be installed on a phone's home screen. It is built for one hostel, GH-8, but its rules are stored as settings, so the same system can serve other hostels later. It has five kinds of users, plus one device, listed in [[tab:roles]].

:::table Users of HAVEN and what each one does {#tab:roles} | widths=22,78
| User | Role in HAVEN |
| Guest | A visitor. Needs no app: signs in with a one-time code sent to the phone, gives a profile and a live photo once, and scans the QR code at the gate to check in and out. |
| Resident (host) | A student living in the hostel. Invites guests, approves guests who arrive without an invite, sees each guest's live photo on arrival, and requests overnight stays. |
| Warden | Runs the hostel. Verifies residents, approves overnight stays, sees who is inside, checks guests out, bans guests and sets the hostel's rules. |
| Office staff | Handle money only: confirm charges and mark them paid. They never see guests' phone numbers or photos. |
| Super admin | Sets up hostels and wardens for the university. |
| Gate display | A laptop or tablet at the reception that shows a QR code which changes every 10 seconds. It shows no personal data. |
:::

The prototype covers the complete guest journey: invitations, walk-in requests, check-in and check-out at the gate, overnight stays and their charges, and the warden's and office's screens. It is deployed as a **demonstration version** on free cloud services and holds only made-up demonstration data; it is not yet used with real residents. Hardware such as turnstiles or door locks is outside the scope: HAVEN records and alerts, it does not lock a door.

## HAVEN in One Story

Priya, a resident, expects her cousin Simran at 1 pm. In the HAVEN app she enters Simran's name and phone number and the time window, and shares the invite link on WhatsApp. Simran opens the link, confirms her phone number with a six-digit code, fills a short profile, agrees to the privacy notice and takes a live photo with her phone's camera.

At the hostel gate a tablet shows a QR code that changes every ten seconds. Simran scans it with her phone's camera. The server checks that the code is fresh and that her phone's GPS position is inside a small circle around the gate. She takes one more live photo and taps **Check in**. The server records her entry, and Priya's phone shows "Simran Kaur has arrived" with the photo just taken, so Priya can see that it really is her cousin. The warden's dashboard updates at the same moment.

When Simran leaves she scans the same code again and checks out. Had she stayed more than fifteen minutes past her time, Priya would have been reminded; thirty minutes later the warden would have been alerted, and at 10 pm every day guest still inside is listed for the warden. Nothing in this story needs paper, a receptionist's judgement or any new hardware.

## Organisation of the Report

Chapter 2 describes the hardware and software used and why each was chosen. Chapter 3 explains how the design responds to environmental, safety, ethical, cost and standards considerations. Chapter 4 maps the project to the United Nations Sustainable Development Goals and explains its complexity. Chapter 5 describes the team's roles and how we worked together. Chapter 6, the core of the report, covers requirement gathering, feasibility, the design diagrams, the implementation and maintenance. Chapter 7 presents screenshots of every role and the outcome of the project, Chapter 8 the future scope, and Chapter 9 the bibliography, including the project's GitHub repository [@repo].
