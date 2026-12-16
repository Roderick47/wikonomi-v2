# Wikonomi V3 • Phase 1

Use Node 24 and npm 11. From frontend/ run `npm ci`, `npm test`, then `npm run build`. Use `npm run dev` for local development or `npm exec vite preview` after building. Visit the address printed in the terminal. The relative asset base supports subdirectory hosting.

This isolated preview has fictional data and no API calls. Test at 320, 390 and 1280 px. Select cooking oil, filter by Boroko, then enter an unknown suburb and clear the filter. Sort rice by date and check that the lowest price stays with the correct store. Verify keyboard focus and no horizontal scrolling.

## Baseline and plan

The current site uses Django templates, a Tailwind CDN runtime and Leaflet in core/templates/base.html. core/urls.py exposes map prices, ATMs and OSM locations. Comments and categories already use REST views. build.sh installs Python dependencies, generates the social image, collects static assets and migrates. No changes to those steps are needed for this preview. No production speed baseline has been measured.

1. Establish React, strict TypeScript, Vite, compiled Tailwind, self-hosted Space Grotesk and components aligned with docs/BRAND_SYSTEM.md. Keep sample fixtures out of production routes.
2. Add the mobile shell behind an opt-in Django route. Compile assets before collectstatic, map hashed filenames via Vite's manifest, keep Django sessions and CSRF, and provide a rollback flag. Preserve existing routes and test back navigation.
3. Connect search and lazy-loaded maps. Audit live currency, units, market selection and timestamps before replacing sample prices. Compare performance on constrained mobile networks with the original pages.
4. Enhance server-rendered storefronts, product pages and posting. Preserve canonical links, share metadata and accessible HTML. Revisit the flyer prototype in PR #209.
5. Add Earn, open learning and referral tools independent of stewardship. Keep payouts disabled until eligibility and attribution are validated.
6. Add install support and recoverable drafts with explicit sync state. Keep private data out of shared caches.
7. Verify search visibility, data cost, accessibility and feature parity before retiring old code.
