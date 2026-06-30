# archie — Morley's personal-assistant skills

Custom skills that give Archie (the DO Hermes gateway, `default`/`glm-5.2` profile) real-world
reach on Morley's behalf. These are firm-credentialed and outward-facing — every skill confirms
destination + content with Morley before any send/call/create.

- **twilio** — SMS + spoken voice calls on the firm's Twilio number.
- **graph** — firm email (read/send), calendar (read/create), SharePoint/OneDrive files via Microsoft Graph (app-only).

Roadmap candidates (not yet built): PACER docket pull (creds present), GIPHY (key present),
firm web/site search, a "daily brief" cron that summarizes new mail + today's calendar.
