# Courtside JLM
Jerusalem Workplace Basketball League – Courtside JLM.
## v1.2
- The existing public data engine remains the sole source of league results. The build creates a single HTML frontend, stable public team calendars, manifest, and offline app shell.
- Run `python -m pip install -r requirements.txt`, `python -m unittest discover -s tests -v`, `python build.py`, `node tests/test_ui.js`.
- To review locally: `python build.py --base-url http://localhost:8765/` then `python -m http.server 8765 --directory public`, visit http://localhost:8765/. Use the production base when publishing (default).
- Real Chromium test: `npm install --no-save playwright@1.62.1`, `npx playwright install chromium`, `node tests/test_browser.js`. The test serves the site locally and verifies desktop/mobile, calendar downloads, exact match deep links, navigation choices and service worker offline fallback.
- `config/presentation.json` is maintained by the project owner via repository updates. Only display fields are built into the public site. It is not an admin interface. See `config/admin-notes.md`. This is a public repository; do not store private data or tokens here.
- Calendar feed URLs: `calendar/<team-slug>.ics`. They update with the daily build and have stable event UIDs and source match links; external calendar clients control refresh timing, reminder handling and import deduplication. No paid server. Technical/overdue games are excluded; scheduled and actually played games remain in the live feed.
- PWA installation depends on the browser and HTTPS (localhost is supported for testing). Offline access uses the last cached successful page; the official capture date is displayed.
- Direct push notifications are **not enabled**. Web Push needs a protected subscription store, server signing credentials, opt-in, a reliable scheduled sender, deduplication and endpoint cleanup. A free-tier Cloudflare Worker + database is plausible at this scale, but actual end-to-end delivery and cost/limits must be tested with an account before enabling. Until then, iCalendar reminders are the supported mechanism. No push credentials or private endpoints belong in this repo.
- Deploy workflow remains scoped to `main`; the validation workflow only checks PRs and uploads a test artifact, never publishes Pages.

Short game links use season/round/team slugs and preserve the exact fixture. Navigation shortcuts in public/n/ are generated from venue configuration, with an explicit map-link fallback. Venue display labels do not alter the official snapshot.

Waze shortcuts now serve a user-gesture launch page with direct native app, official web and alternative map links. No automatic install redirect. New Waze share links include ?v=2 to avoid a cached old redirect.

WhatsApp Waze links use the official direct HTTPS deep-link format rather than a redirect. When an installed app cannot be launched by the OS, the game preparation screen still offers the native launch-page fallback. Verified coordinates are used only for Ramot; other venues use the published street address. Existing short launch URLs remain supported.

- v1.2 uses approved D1 Jerusalem branding, including separate Android maskable and Apple touch icons, favicon, and C1 header (96px mobile / 108px desktop at top, 40px while scrolling). Theme mode is saved in user preferences. The production build keeps the existing production URL, storage keys and calendar UIDs.

## v1.2.1
One-hour events with explicit UTC DTSTART/DTEND and venue + street address as LOCATION, shipping preparation/navigation links in DESCRIPTION. WhatsApp adds 📊 and 🧭. Common-opponent comparison shows the latest actual result (last technical result only if no actual one), explicit normal/technical outcome badges, additional fixtures only on expansion, and recency/rank sorting. Technical fixtures are not used in professional metrics.
