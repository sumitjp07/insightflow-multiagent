# Security model

Run the local workspace on loopback. It has no user login or tenant boundary suitable for internet hosting.
The server accepts CSV and XLSX, limits compressed input to 5 MiB and expanded XLSX entries to 20 MiB,
and caps dimensions, record length and uploads per signed browser session. Old XLS files are unsupported.

The SQLite file stores raw uploads, queries and PDF reports without encryption. Keep its directory private.
A reset removes this browser's workspace. Inactive workspaces are purged on a later access after 24 hours.
Legacy tables from older versions are not migrated. Use a fresh database path to isolate old data.
Do not put patient, financial, credential or other sensitive records in the app.

Provider access is off by default. Enabling it sends column names and questions to Gemini.
The server validates suggested columns before selecting deterministic operations. No model code runs.

CI reports every dependency advisory. The only temporary exception is
[Pillow ImageMath](https://github.com/python-pillow/Pillow/security/advisories/GHSA-rr9w-vmjp-9cg9)
in 13.0.0, required transitively by ReportLab. The renderer uses escaped text and no image operations.
The gate closes on a published fix, version change or 1 February 2027, whichever comes first.

Please use GitHub private vulnerability reporting if enabled or the contact on my profile.
Avoid posting sensitive data in issues.
