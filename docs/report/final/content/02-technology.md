# Technology Used (Hardware & Software)

HAVEN was designed so that a hostel can start using it without buying anything. A few terms are used throughout: a **server** is a program running in a data centre that the apps talk to over the internet; an **API** (application programming interface) is the set of requests the server accepts; a **database** stores the records; and the **front end** is the part people see on their screens.

## Hardware

[[tab:hardware]] lists the hardware HAVEN needs. Every user-side device is one that people already carry or the reception already has; the servers are rented from cloud providers, on free plans for the demonstration version.

:::table Hardware used by HAVEN {#tab:hardware} | widths=24,46,30
| Who or what | Hardware | Notes |
| Guests and residents | Their own smartphone (Android or iPhone) with a browser, camera, GPS and mobile data | No app to install; the web app can be added to the home screen |
| Warden, office staff, admin | Their own phone or a laptop | Every staff screen works at phone width |
| Gate display | The reception's existing laptop or a tablet, in landscape | Shows only the rotating QR code; no scanner, kiosk or turnstile |
| Web hosting | Vercel's servers (shared, managed) | Serves the app's files over HTTPS |
| Application server | One small Render web service (Singapore) | Runs the API, the notification sender and the job runner |
| Database and storage | Supabase's managed PostgreSQL and file storage | Holds all records and the photos |
:::

Two capabilities of ordinary phones replace special equipment: the **camera** reads the gate's QR code and takes the live photo, and the **GPS receiver** tells the server whether the phone is at the gate.

## Software

The software is organised as one code base, written in one language (TypeScript) and split into an app, a server and shared code, so every team member can read every part. The hostel rules, for example, are written once and run both on the server, where they are enforced, and in the app, where they explain why something is not allowed. [[tab:software]] lists the main pieces with the version used and the reason for choosing each.

:::table Software used to build HAVEN, and why {#tab:software} | widths=25,22,53 | size=10 | split=yes
| Software | Part | Why we chose it |
| TypeScript 5 [@ts] | Everywhere | JavaScript with type checking: many mistakes are caught before the code runs, and the app and server share one language. |
| pnpm workspaces + Turborepo [@pnpm], [@turbo] | Code base | One repository holds the app, the server and the shared code; Turborepo runs builds and checks only where code changed. |
| Node.js 24 | Server | Runs TypeScript/JavaScript on the server; the same language as the app. |
| Fastify 5 [@fastify] | Server | A fast web-server framework with built-in input validation and plug-ins for security headers and rate limits. |
| Zod 3 [@zod] | Server and app | Describes the exact shape of every request; anything that does not match is refused before it reaches the logic. The same rules are reused by the app's forms. |
| Kysely + pg [@kysely] | Server | Builds database queries from typed code, so table and column names are checked and values are always sent separately from the query text (no SQL injection). |
| PostgreSQL on Supabase [@postgres], [@supabase] | Database | A reliable relational database. Constraints, triggers and scheduled jobs inside it enforce rules even if the server has a bug. Supabase manages the server, encryption at rest and the pg_cron scheduler (its paid plan adds daily backups). |
| Supabase Storage | Photos | Private buckets for photos, reachable only through short-lived signed links. |
| Expo 57, React Native 0.86, React Native Web [@expo], [@rnw] | App | One code base for every screen. It runs in the browser today and can be built as an Android app later without rewriting. |
| Expo Router | App | Screens are files; each role has its own section of the app. |
| expo-camera, @zxing/browser, expo-location | App | Live camera without a file picker; QR reading inside the page; GPS readings with accuracy and age. |
| jose (JWT, HS256) [@jose] | Server | Signs and checks the short-lived sign-in passes (JSON Web Tokens [@rfc7519]). |
| Node.js crypto | Server | HMAC-SHA256 for gate codes and one-time codes, SHA-256 for stored token fingerprints, AES-256-GCM for gate secrets, and a secure random number generator. |
| sharp [@sharp] | Server | Checks, resizes and strips hidden metadata (such as GPS position) from every photo. |
| pino [@pino] | Server | Structured logs with passwords, codes, tokens and phone numbers hidden automatically. |
| luxon [@luxon] | Server and app | Converts between UTC (how the database stores time) and Indian Standard Time (how the hostel rules are written). |
| Cloudflare Turnstile [@turnstile] | Sign-in | An invisible "are you human?" check after repeated code requests, to stop SMS abuse. |
| Render, Vercel [@render], [@vercel] | Hosting | Free plans for the demonstration version, automatic deployment from GitHub, HTTPS by default. |
| Git, GitHub, VS Code | Development | Version control, shared repository and code editor. |
:::

**Cryptographic building blocks.** A **hash** (SHA-256) turns any input into a fixed 256-bit fingerprint that cannot be reversed; HAVEN stores only the fingerprints of sign-in renewal tokens, pairing codes and device tokens, so a copy of the database does not reveal them. An **HMAC** (hash-based message authentication code, HMAC-SHA256 [@rfc2104]) mixes a secret key into the hash, so only someone holding the key can produce a valid value; the gate codes and the stored one-time codes use it. **AES-256-GCM** [@gcm] is an encryption method that also detects tampering; it protects each gate's secret key in the database. HAVEN stores no passwords: users prove their phone number with a one-time code.

## Development Tools

[[tab:tools]] lists the tools used to write, organise and deploy the software.

:::table Development tools {#tab:tools} | widths=32,68
| Tool | Use |
| Visual Studio Code | Code editor used by the team |
| Git and GitHub | Version history, the shared repository [@repo], and automatic deployment of the main branch |
| ESLint and Prettier | Keep the code style consistent across the team |
| esbuild | Packs the server into one file for deployment |
| Mermaid and Graphviz | Draw the diagrams in this report from text descriptions |
| AI-assisted coding tools | Help with writing code from the team's own design, with every change reviewed by the team |
:::
