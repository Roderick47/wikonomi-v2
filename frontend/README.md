# Wikonomi frontend

## Build and routing

Use Node 24 and npm 11. Run `npm ci`, `npm test` and `npm run build:django` inside frontend. Run Django migrations, collectstatic and check_v3_assets before starting the server. The Vite dev entry is a separate sample. Use Django for real application testing. Render runs build.sh and start.sh.

Every successful build provides the app at /v3/ and routes / there for all users. Legacy search URLs carry the query into Explore. The homepage cookie and classic query flag have no effect. When no frontend manifest exists, the source tree can still serve the server-rendered feed. Build assets before testing navigation and forms. The initial budget is 130000 bytes for compressed assets and fonts. Leaflet loads on demand in the app. Django pages use the same local Leaflet distribution and precompiled template CSS.

## Discovery and posting

Home links to the shared map and Guides. Explore searches prices, businesses and guides together, with individual tabs for paging. Prices include historical observations. Business maps load up to 500 active, located branches per page independently of the list. Dark grey means zero priced products. Each distinct priced product adds 10% green up to ten. Groups sum these branch counts. The number inside a group counts locations. On the Prices tab, each mapped report contributes one. Open a cluster to separate nearby dots, then choose a branch to report a price. The list remains available if tiles fail. Map tiles come from OpenStreetMap.

The price form supports saved branches, GPS or manual map selection, photos, tags and categories. Product creators and staff can edit product metadata. Authentication, business forms, bulk import, guide editing and public detail pages use Django sessions and server validation. Test login return URLs, country changes, same-location shops, first-price submission and offline recovery. Run core.test_rollout, core.test_discovery, core.test_storefront and core.test_v3 against the built app.

## Phase 5 • Earn pilot

Apply Django migrations before serving requests. The earn app backfills contributor IDs and registers new accounts during migration. Run python wikonomi/manage.py test earn core.test_discovery core.test_v3 core.test_storefront.

Guests can practise ten quizzes. Signed-in users earn 50 XP once per quiz and can generate links for any market-visible store or product regardless of stewardship. Store links feed into the flyer when generated on the same screen. Visits are approximate. The session remembers the most recent link and deduplicates up to 40 campaigns for 24 hours. Bots, cookie resets and shared devices can skew counts. Links carry no payment rights.

Pilot reservations are limited to five pending stores and 14 days per store. Submit 20 distinct products with photo-backed price reports plus three marketing notes. Staff with change permission must independently check receipts, shelf tags, branch, dates, duplicates, permission to share and the stated promotional activity in Django admin before approval. A reviewer cannot approve their own store. Renew after five new photo-backed products and one marketing note within 30 days. Deadlines also apply while awaiting review. Expired slots stop counting immediately and are marked expired at the next reservation. Progress measures evidence submitted, not authenticity. No ownership or exclusive promotion rights transfer. The pilot uses the same quota for all stores. No service-specific workflow yet.

The internal ledger accepts test records only through Python. No webhook, checkout, merchant verification, billing or payout is connected. For future verified monthly invoices the pilot uses 50% during one 12-month window per store. Product sales must specify a separate agreed amount and a qualifying product campaign. Before live use add merchant enrollment, verified payment and refund events, identity checks, attribution dispute rules and reconciliation. Review PostgreSQL concurrency and actual staff workflows in staging.

## Phase 6 • Installation, drafts and notifications

Set WIKONOMI_V3=1 on the optional notification job if using it. Apply earn migration 0004 and install the updated Python requirements. Serve /v3/ over HTTPS. Check the manifest and worker on that route, test installation from Home or Profile, then reopen offline after one successful online visit. The service worker caches versioned public shell assets and serves a generic offline price form on navigation failure. It never queues writes or caches API responses, account pages or maps.

Use Save draft on a private device. IndexedDB stores the form, selected photos and optional coordinates for the browser profile, including after logout. Drafts are visible to anyone using that browser. Storage eviction or clearing site data can remove them. Reconnect, check the market, account, store and current price, then submit explicitly. Submission date is the report date. A UUID receipt prevents resubmitting the same saved draft. A rejected validation attempt rolls the receipt back. Deleting a draft removes only the local copy.

The bell shows recent unmuted notifications. Opening the inbox also checks stewardship deadlines. To enable optional Web Push, configure VAPID_PUBLIC_KEY (base64url uncompressed P-256 public key), VAPID_PRIVATE_KEY (pywebpush-compatible private key) and VAPID_SUBJECT (operator contact URI) on the web and job environments. Keep the private key server-side. Schedule a single non-overlapping run of python wikonomi/manage.py wikonomi_updates periodically, for example every 15 minutes. The command creates reminders within 72 hours of deadlines even without push credentials. It sends a generic alert only for opted-in devices with new unread activity. No scheduler or credentials are provisioned by this PR. Test real-device permission, delivery and opt-out before rollout. Disable push on shared devices before signing out.

Run python wikonomi/manage.py test earn core.test_v3 core.test_discovery core.test_storefront plus npm test and npm run build:django. Verify offline reload, explicit restore and draft deletion after a successful upload. Confirm other accounts cannot read inbox messages.
