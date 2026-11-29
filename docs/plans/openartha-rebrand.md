# OpenArtha rebrand and text-scoped API plan

Current disposition — November 28, 2026: The project is OpenArtha. D1 has since been retired from the runtime; the historical remote-rename blocker below does not authorize a new D1 migration. Leave the hosted legacy database untouched. See [current architecture](../architecture.md).

Status: complete

Last updated: 2026-11-13

## Goal

Rename the public project to OpenArtha and make the Bhagavad Gita the first text in a multi-text library. The existing Gita reader remains at `/gita`; the home page becomes a work-neutral entry point.

## Decisions

- Public brand: OpenArtha.
- Primary hostname: `https://openartha.rittmang.xyz`; the former `gita.rittmang.xyz` hostname remains a legacy alias during the transition.
- Bhagavad Gita reader and search: `/gita`, `/gita/:chapter`, `/gita/:chapter/:verse`, and `/gita?q=...`.
- Gita commentary browsing moves under `/gita/commentaries`; old Gita commentary URLs remain compatibility links while the new canonical paths are introduced.
- Search is always scoped to one work. The Gita reader and canonical V2 endpoint use one unified index across the root text, Telang witness, and published Gita commentary fields; there is no cross-work search endpoint. The V1 scoped route remains a root-corpus compatibility surface.
- The current D1 database and Worker binding remain in place while the public Worker/project identity changes to OpenArtha. This avoids a data migration solely for branding.

## API shape

Canonical text-scoped endpoints:

- `GET /api/v1/works` — discover available works and their route/API roots.
- `GET /api/v1/works/gita/passages/:chapter/:verse` — retrieve one canonical Gita passage.
- `GET /api/v1/works/gita/search?q=...` — compatibility search over the Gita root corpus; optional `limit` applies to that work.
- `GET /api/v1/works/gita/sources` — Gita source registry and rights metadata.
- `GET /api/v1/works/gita/versions` — Gita corpus and commentary release identifiers.
- `GET /api/v2/works/gita/passages/:chapter/:verse` — Gita passage plus published commentary witnesses.
- `GET /api/v2/works/gita/search?q=...` — unified Gita root + translation + commentary search; only the optional result `limit` changes the response.

Compatibility endpoints remain available for existing clients (`/api/v1/passages/gita/...`, `/api/v1/search`, `/api/v2/passages/gita/...`, `/api/v2/search`). New clients should use the work-scoped forms. Passage objects include `workId`, `canonicalRef`, and `corpusVersion`. V2 search includes the work and root/commentary release identifiers in `meta`, even for empty results, and each hit includes `workId`, `canonicalRef`, and its own `corpusVersion`. Registry and error responses use their documented identifiers/error codes rather than inventing a canonical passage reference. Content negotiation remains JSON or Markdown.

Future texts add a work registry entry and the same scoped route family; they do not change Gita search semantics or identifiers. A future cross-work discovery endpoint, if needed, will be explicitly separate from text search.

## Implementation checklist

- [x] Rename app metadata, navigation, footer, docs, and package/Worker display identity.
- [x] Update canonical host, sitemap, robots, JSON-LD, and download links to `openartha.rittmang.xyz`.
- [x] Add the text-scoped API route family and work metadata.
- [x] Add canonical `/gita/commentaries` links while preserving old compatibility paths.
- [x] Configure the Cloudflare custom domain for `openartha.rittmang.xyz`, move the legacy alias, and deploy the Worker.
- [x] Verify Gita pages, scoped search, legacy API compatibility, canonical headers, DNS, and deployment health.

## Implementation record

- Cloudflare Worker: `openartha`, current version `24fd7531-df2d-4109-b37c-4f72c5ff2d33`.
- Custom domains: `openartha.rittmang.xyz` (primary) and `gita.rittmang.xyz` (legacy alias to the OpenArtha Worker).
- The D1 database remains named `agentic-gita` to avoid a data migration for a public-brand change.
- Canonical Gita API routes are live under `/api/v1/works/gita/*` and `/api/v2/works/gita/*`; the pre-existing unscoped routes remain compatibility endpoints.
- The unified V2 search interface accepts one query and searches every Gita representation and witness together; author, language, and content-type filters were removed locally and approved by the user on 2026-08-27.
- Local development now pins pnpm 10.34.5 and Node.js 24.19.0 through repository configuration. This fixes `pnpm dev` in shells still using Node.js 16 and eliminates the unsupported-engine and ignored-build-script warnings. The combined search/runtime change awaits final local review before deployment.

## Out of scope

No additional religious texts, curator AI, MCP interface, model calls, or cross-work search are introduced by this rebrand.

## Remaining infrastructure names (2026-11-13)

Status: local naming complete; remote database rename remains blocked on a staged migration within free quotas. The user requested renaming the local folder and remaining D1 name to OpenArtha.

- D1 is still required for commentary and additional translation passage/chapter retrieval and full-text search. The root Gita corpus is bundled separately.
- The existing database is `24054012-b616-4d15-af0b-51e3ff061df7`, bound as `DB`. Its current size is 108,314,624 bytes; Wrangler reported 129 read queries and no write queries in the last 24 hours.
- [x] Confirm whether Cloudflare accepts an in-place database rename while preserving the UUID and data: it does not. `PATCH /accounts/:account/d1/database/:uuid` with `{ "name": "openartha" }` returned HTTP 400, code 7400, `Invalid input: Unrecognized key(s) in object: 'name'`.
- [x] Rename the local checkout to `/Users/ritomgupta/Desktop/Others/openartha` and update the registered T3 project title to `OpenArtha` and workspace root to the new path. The old checkout path no longer exists; the GitHub remote was already `rittmang/openartha`.
- [x] Update migration commands to use the stable `DB` binding instead of hard-coding the historical database name; correct README terminology and document the database limitation.
- [x] Verify local tooling and record any remaining platform limitation. From the renamed checkout, all 41 tests passed, `wrangler d1 migrations list DB --local` resolved the existing local database with no pending migrations, and `git diff --check` passed. Existing uncommitted changes were retained.

Keep the existing Workers Free account and data intact. A database name change does not authorize billing changes, deleting the active database, or an unreviewed production cutover. No browser verification, push, or deployment is part of this follow-up.

### Database migration blocker

Cloudflare's [partial-update API](https://developers.cloudflare.com/api/resources/d1/subresources/database/methods/edit/) only accepts read-replication configuration, and the live API explicitly rejected a name change. [Time Travel](https://developers.cloudflare.com/d1/reference/time-travel/) does not support cloning or forking a database either.

The current database contains 21,537 commentary units, 21,675 content chunks, and all 46 applied migrations. Copying just the units and chunks, including their existing indexes, would already exceed the account's 100,000 free rows-written/day allowance; FTS and other tables add further writes. [Index writes count toward D1's allowance](https://developers.cloudflare.com/d1/platform/pricing/). Do not consume the shared production quota with an unbounded one-shot import or change the account plan.

Remaining database rename work requires a replacement named `openartha`, a resumable copy spread over available free quota windows, data/index/migration verification, and local user review before deploying the new `database_id`. Preserve the existing database for rollback through cutover. No replacement database was created, and no production binding or stored content was changed during this naming follow-up.

## Superseding infrastructure decision — November 16, 2026

The subsequent PostgreSQL master and Backblaze `openartha` publication architecture cancels the proposed D1 rename/copy. Keep the original D1 unchanged for rollback; no replacement D1 is needed. Its legacy name is no longer an open rebrand migration task. See `docs/architecture.md` for current setup.
