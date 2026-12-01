## Maintenance

A hostel system has to keep working for years, with changes made by people who may not have built it. HAVEN's maintenance plan covers updates, the database, data retention, dependencies, documentation and access.

### Updates and Deployment

All code is kept in the GitHub repository [@repo]. A change is made on a short-lived branch, described in a message that says what it does and why, and merged into the main branch. The hosting services watch the main branch: Vercel rebuilds and publishes the web app, and Render rebuilds and restarts the API, automatically after each merge. A change therefore reaches users within minutes, and a faulty change can be undone by reverting it in Git, which redeploys the previous version. Before a change is merged, it must pass type checking and the code-style checks.

### Database Migrations and Backups

The database is never changed by hand. Every change to its structure is a new, numbered migration file (21 so far), which is never edited once applied. A script applies the pending files in order and records which have run, so every copy of the database, from a developer's laptop to the cloud, has exactly the same structure. New migrations must stay compatible with the version of the server that is already running, so the server and the database can be updated one after the other without downtime. Supabase's free plan does not include automatic backups; for the pilot, the team will either use the paid plan, which keeps daily backups for seven days, or run an encrypted nightly export of the database and practise restoring it.

### Automatic Data Retention and Deletion

The retention schedule ([[tab:retention]]) is not a manual chore: the data-retention job runs every night at 3 am and the photo purge every hour, and each run writes a summary of what it removed (counts only) to the audit log. Account deletions requested by users are carried out by their own job every 15 minutes. If the hostel's policy changes, the schedule is changed in one database function through a new migration.

### Dependency and Security Updates

HAVEN depends on open-source libraries, which occasionally have security problems reported. Every library version is fixed in a lock file, so builds are repeatable. On each change, the production dependencies are checked against public security advisories, and a high-severity problem blocks the change. When a fix exists, the library is upgraded in its own change; when no fix exists yet, the problem is analysed, accepted only if it cannot harm HAVEN, and written down in the decision log with a date to revisit it.

### Handover Documentation

The repository contains everything a new team needs: a setup guide for a developer's laptop, a click-by-click deployment guide, a guide to running a demonstration, a log of all design decisions with their reasons, and a record linking each requirement to the code that implements it. The hostel rules are documented in the rules editor itself, and the warden can change them without a developer.

### Who Can Administer the System

Access is limited by design. Inside the app, the super admin creates hostels and invites wardens, the warden manages one hostel's residents, rules, gates and office staff, and no one can give themselves a role. Behind the app, at most two people hold owner access to the cloud accounts (Supabase, Render, Vercel and GitHub), and each of these accounts is to be protected by two-factor sign-in before the pilot. Secrets are entered directly into the providers' dashboards by those owners and are never written in the code, in documents or in chat. If a secret ever leaks, it is replaced the same day.
