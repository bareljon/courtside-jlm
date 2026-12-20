# Sources / maintenance
Only presentation metadata (public venue names/addresses and organization badges) is in this repository. The website has no admin screen, no raw-data or sources screen. Do NOT put private user information, credentials, push tokens or unapproved private material in this public repository.

- Team badges are employer/organization symbols, not verified basketball-team crests. Unknown Allenby organization: use letters until Jonathan confirms the employer/team logo.
- MFA: https://commons.wikimedia.org/wiki/File:ForeignAffairsIsrael.svg
- CBS: https://www.arcgis.com/apps/instant/sidebar/index.html?appid=e3861b18311d4087b178e2e7977c9039
- Mercantile: https://online.tzmiha.org.il/
- Bank Jerusalem: https://br.tradingview.com/symbols/TASE-JBNK/etfs/
- Ministry of Finance: https://x.com/Israel_MOF
- Ministry of Justice: https://x.com/praklitut
- Courts: https://podcasts.apple.com/us/podcast/id1651624393 (Judicial Authority podcast artwork)
- PMO: https://www.magaltech.com/ (organization symbol)
- LAVI: https://giv-solutions.com/our-customers/
- Gilo: https://www.matnasgilo.org.il/page.php?type=contactUs ; https://ibasketball.co.il/team/6509-הפועל-גילה-ירושלים/
- Pisgat Zeev sports hall: https://www.pzeev.org.il/page.php?ht=&id=3765&m=50&type=page
- Ramot: https://ibasketball.co.il/venue/1707/ (street only; ask admin for actual entrance/pin).

To correct a label/venue, update config/presentation.json, not the league snapshot. Preserve calendar slugs once published; new teams get a stable fallback slug. Unconfirmed addresses only use text search, never invented coordinates. Logo assets are embedded optimized WebP; no runtime third-party image requests. Remove/replace symbols on request. 
