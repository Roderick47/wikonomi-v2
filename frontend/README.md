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

## Phase 2 • Opt-in Django shell

The original Vite dev entry is the sample comparison page only. To exercise the real shell, run `npm ci && npm run build:django` in frontend, then start Django with `WIKONOMI_V3=1 python wikonomi/manage.py runserver` from the repository root. Visit /v3/ or follow the classic footer link. Use the same flag during build and runtime. build.sh runs the separate Vite entry before collectstatic only when enabled. Ensure Node 24 and npm are available on that build host. Leave the flag unset to keep classic only. Restart without the flag to roll back.

The shell uses hash navigation and Django's session. Existing Django pages handle results, authentication, profile, notifications and submissions. No sample data is bundled into this entry. The Earn practice question is local and grants no credit. Test all five tabs, back and reload, the guest and signed-in profile, Escape on the lesson, search and Classic site. Run `python wikonomi/manage.py test core.test_v3` with the project's normal test environment.

## Phase 3 • Discovery

With V3 enabled, search from Home or open /v3/#/explore. Search terms and the Prices or Businesses selection are in the URL. Prices are reports in descending record ID order, including historical observations. Product titles and reported amounts open the Django product and report pages respectively. Business results include active local branches. The map covers loaded results only. Opening it loads Leaflet and requests OpenStreetMap tiles. No device location permission is needed.

Run the Phase 2 build steps and `python wikonomi/manage.py test core.test_discovery core.test_v3`. Check search, pagination, Back, branch address matches and slow or blocked tile requests. Verify tile service suitability before broad rollout. No production speed comparison has been made.

## Phase 4 • Storefronts and reporting

The same V3 flag and build enable #/store/:id, #/product/:id and #/post. Classic URLs remain shareable. Explore a business, filter its catalogue, open a product and report a price at the selected branch. For the same product, store, branch and currency only the latest observation is displayed. Full reports link back to Django. The optional flyer uses recent reports from the current catalogue page. The PNG downloads locally and WhatsApp receives text only.

The price form uses the masked Django CSRF token and multipart photos. Missing first locations require GPS or the full form. Test against staging with an approved test shop before enabling. Run python wikonomi/manage.py test core.test_storefront core.test_discovery core.test_v3. Database rollback cannot remove files already written to external storage.

## Phase 5 • Earn pilot

Apply Django migrations before serving requests. The earn app backfills contributor IDs and registers new accounts even with V3 off. V3 pages and referral redirects use WIKONOMI_V3=1. Disabling this flag also stops public referral URLs. Run python wikonomi/manage.py test earn core.test_discovery core.test_v3 core.test_storefront.

Guests can practise ten quizzes. Signed-in users earn 50 XP once per quiz and can generate links for any market-visible store or product regardless of stewardship. Store links feed into the flyer when generated on the same screen. Visits are approximate. The session remembers the most recent link and deduplicates up to 40 campaigns for 24 hours. Bots, cookie resets and shared devices can skew counts. Links carry no payment rights.

Pilot reservations are limited to five pending stores and 14 days per store. Submit 20 distinct products with photo-backed price reports plus three marketing notes. Staff with change permission must independently check receipts, shelf tags, branch, dates, duplicates, permission to share and the stated promotional activity in Django admin before approval. A reviewer cannot approve their own store. Renew after five new photo-backed products and one marketing note within 30 days. Deadlines also apply while awaiting review. Expired slots stop counting immediately and are marked expired at the next reservation. Progress measures evidence submitted, not authenticity. No ownership or exclusive promotion rights transfer. The pilot uses the same quota for all stores. No service-specific workflow yet.

The internal ledger accepts test records only through Python. No webhook, checkout, merchant verification, billing or payout is connected. For future verified monthly invoices the pilot uses 50% during one 12-month window per store. Product sales must specify a separate agreed amount and a qualifying product campaign. Before live use add merchant enrollment, verified payment and refund events, identity checks, attribution dispute rules and reconciliation. Review PostgreSQL concurrency and actual staff workflows in staging.
