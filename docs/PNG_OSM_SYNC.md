# PNG OpenStreetMap sync

The existing Render start script runs one polling worker with a PostgreSQL job lease. Scheduled intervals run from last success (1, 7, 30 days). Failed jobs retry after six hours. Polling stops when the web service is suspended. Set PNG_OSM_SYNC=0 to pause and restart the service. No external scheduler or API key is required.

Use /admin/core/osmsync/ to inspect runs. A superuser can add a single-object task with an OSM node, way or relation URL or short ID such as n123. Only the parsed ID is sent to the fixed Overpass endpoint. New single-object requests go to review. Select a sync type instead to run a full batch. The initial backfill is specific to the December 2026 Wikonomi database.

Use /admin/core/osmplace/?status__exact=review to inspect proposed changes and follow source links. Select rows to approve or dismiss. Approval of an exact existing business name links a branch to that business. Verify ownership first. A similar name can create a distinct business. Dismissal keeps any prior publication and suppresses automatic changes. A single-object request can reopen a dismissed candidate. Disappearance from a snapshot never deletes data. Check missing records manually. Local edits and renames require manual reconciliation.

Geofabrik provides the monthly PNG PBF. Overpass provides the scheduled lighter queries. Bounding-box centres are approximate for ways and areas. The PNG bounding box is a coarse additional check, not an exact international boundary. The attribution link on the map supplies the current OSM-derived records without user reports. Data © OpenStreetMap contributors under ODbL 1.0 (https://www.openstreetmap.org/copyright).

Overpass requests try a mirror and the primary public service. A failed daily or weekly query uses a full PNG reconciliation from the preceding two hours when available, otherwise it reads a fresh PNG extract. Object lookups can fall back to the OSM API. Jobs record the source used and reject incomplete bulk responses. Review status and failure messages in the sync history.
