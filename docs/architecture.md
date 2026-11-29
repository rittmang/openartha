# OpenArtha storage and delivery

This is the current architecture decision, approved November 16, 2026. PostgreSQL owns the corpus. Backblaze owns generated public releases. Cloudflare serves a lightweight reader and API on Workers Free.

This setup is live at `https://openartha.rittmang.xyz`. The [publication report](reports/backblaze-publication.md) records the initial migration and cleanup; the [KJV and clean-reader report](reports/bible-primary-kjv.md) records the current releases and deployment receipt.

The [corpus contract](../corpus/README.md) defines the repository layout for every work. The [contributor guide](../CONTRIBUTING.md) defines the import, review and publication workflow for future texts. Historical reports describe earlier implementations; they do not override this architecture.

```mermaid
flowchart LR
  Sources[Reviewed sources] --> PG[PlanetScale PostgreSQL master]
  PG --> Export[Offline export and verification]
  Export --> B2[Backblaze B2: openartha bucket]
  B2 --> CDN[Cloudflare cache]
  CDN --> Reader[HTML reader and JSON API]
  PG --> Search[Bounded dynamic queries]
```

## Authority and preservation

The existing PlanetScale PostgreSQL database is shared with Unspammed. Only the `openartha` schema belongs to this project. Publication opens read-only transactions; it does not alter another project's tables, roles, storage, or settings. The six-table corpus remains `works`, `revisions`, `units`, `reference_entries`, `realizations`, and `relations`. Units retain source order and exact Unicode; references and realization spans express textual structure without requiring every work to be chapter/verse shaped. Offsets are JavaScript UTF-16 code units. Revision and text checksums, rights, notes, omissions, alternate numbering, commentary links, review evidence, and source differences remain data.

PostgreSQL is the master for corrections and future imports. A JSON release is reproducible delivery output, never a second independently edited corpus. The existing Gita preservation catalog can reconstruct the original JSON documents and logical D1 tables exactly. Publication verifies that reconstruction and compares every field in the offline export replica with a consistent master snapshot. Source imports and research evidence stay available to maintainers; only explicitly approved public editions and companions may be published.

## Backblaze

Use the **same Backblaze account as `../ror-php`**, with a separate bucket named **`openartha`** in `us-west-000`. Its contents are public, approved corpus artifacts. Do not reuse or change the movies/books bucket, its ACL, objects, keys, or lifecycle rules. Credentials stay outside Git and browser bundles. The publisher uses the existing account credentials locally; runtime delivery needs no database or Backblaze write credential.

Each publication has an immutable prefix. Reading records are bounded JSON files; full original-script, Roman, English, interpretation, notes and provenance fields travel together. HTML is generated offline using the same reading records and existing page components, so the edge can stream complete pages without assembling verses or rendering React per visit. Chapter pagination and independent verse URLs stay intact. Large downloads and preservation exports belong in object storage as well. Public artifacts carry MIME types, SHA-256 checksums and long-lived immutable caching. A failed or missing artifact must return a non-cacheable error, never an empty successful reading.

A release is staged and checked completely before activation. The application pins a small map of work IDs to publication IDs, plus a site publication. Updating that configuration is the atomic cutover. `build.mjs --work bible` rebuilds just one work; unchanged works keep their existing object prefixes. At 1,000 works this map is about 60–100 KB, never a verse inventory, and each lookup remains constant time. Rollback restores the previous pin/application deployment. Uploading a new release does not change the active reader. Avoid mutable per-verse updates or a global request-time inventory of all books. Generation inventories and verification reports are offline artifacts.

## Cloudflare delivery and API

Ordinary reading requests select an immutable object and stream its body through Cloudflare's cache. They do not open PostgreSQL/D1, parse a book, run transliteration, concatenate fragments, or SSR React. JSON and HTML come from the same publication. The CDN is Cloudflare's cache in front of the Backblaze origin; Backblaze itself is the object store. CDN cache misses must work within the same CPU/memory bounds as hits.

The shared Open Graph card is `/og.png`. Existing published HTML receives its image metadata through streaming `HTMLRewriter` on a cache miss; future publication builds emit it directly. The HTML delivery cache and validator include the metadata version. This updates the head without rebuilding the corpus, buffering the document or changing its reading text. JSON, Markdown and downloads keep their original delivery path.

Complex searches and non-precomputed V3 selections may use the existing bounded read-only PostgreSQL API. These are explicitly separate from the common reading path. They remain subject to Worker CPU and daily request quotas; moving normal reads to objects does not prove those dynamic queries fit 10 ms CPU. Preserve their response bounds, allowlisted revisions, checksums, release pins, negotiation, pagination and error contracts. Do not silently redirect unsupported selections to unrelated default text.

The reader bundle contains code and small configuration, never whole-book text or an inventory proportional to every verse in every book. A URL identifies one work and a bounded object; adding works increases PostgreSQL and B2 storage and offline build time, rather than the Worker bundle or per-read work. Fonts and styles are ordinary static assets.

## Capacity and cost boundaries

The high limit is 1,000 Bible-sized works. Measured lossless PostgreSQL storage for one current Bible collection is about 523 MB, projecting to about 523 GB for 1,000; actual editions and indexes change this. The prior full archive projection is about 82 GB compressed for 1,000. Reader JSON and prebuilt HTML are additional measured output, not that archive estimate. See [capacity evidence](reports/corpus-scale-1000.md). A growing library needs per-work publication, incremental rebuilds and paged navigation; it must not rebuild or fetch all works for a single reading.

Workers Free currently has a 10 ms CPU limit and 100,000 Worker requests/day. Streaming avoids corpus assembly CPU but does not remove the request quota. This architecture scales storage and bounded reads to the stated corpus size; it cannot promise unlimited traffic on a free plan. Keep Workers/D1 Free. Do not enable paid overages, upgrade subscriptions, or change billing automatically. Backblaze storage/operation costs use the existing account's terms; no new subscription is authorized by this migration.

## Repository and request boundaries

Every work's frozen inputs live under `corpus/works/<work-id>/{records,sources}`, inventoried by the same `manifest.json` contract. Source acquisition and normalization stay offline. These snapshots support import review; corrections still go through PostgreSQL. Small runtime projections live in `corpus/catalogs/`; the deployment pin lives in `corpus/publication/active.json`. The app cannot import full text snapshots, archives or scratch output; automated checks enforce that boundary.

`worker.ts` calls `app/lib/artifact-delivery.ts` before the application router. It maps ordinary page, reading API, Gita V1/V2 and download URLs to immutable B2 objects, applies streaming HTML metadata, and streams through the Cloudflare cache. `app/lib/publication.ts` provides bounded JSON fetching for application routes; `app/lib/reader.ts` selects published passage objects. Neither needs a database for a normal reading.

`app/lib/reading-assembler.ts`, `reading-layers.ts` and `reading-groups.ts` assemble source units and companions during offline publication. Explicit source-order, search and advanced selection paths reuse that logic with the bounded read-only PostgreSQL implementation in `app/lib/v3/`. `app/lib/gita.ts` names the Gita-specific compatibility interface explicitly; it is not the shared corpus model. That model lives in PostgreSQL and the offline tools under `scripts/corpus/`.

The two supported immutable V3 release catalogues retain fixed Gita reference inventories from the original API. This compatibility exception does not extend to future works: their reference catalogues are queried from PostgreSQL. The shared reader navigation contains section summaries, not verse bodies. Repository checks resolve runtime imports and reject new bundled text or per-reference inventories; each runtime catalogue is capped at 1 MiB.

## Legacy retirement and rollback

D1 and bundled Gita JSON were the former production read path. The runtime binding, Drizzle dependency/schema, generated SQL seeds, old export builders, duplicate download bodies and R2/streaming capacity prototype have been retired from the active repository. The hosted D1 database is untouched; do not migrate, delete, rename or write it. Its old name is an infrastructure rollback identifier. A normal rollback restores the preceding application and publication pin. A deeper historical audit can restore the pre-cleanup inputs from pinned Git history into ignored scratch space with `pnpm corpus:restore-legacy`; it never executes remote D1 operations. Source rights and unique review/validation evidence remain versioned.

Deployment is gated by local user review under [AGENTS.md](../AGENTS.md). Perform non-browser local validation, stage the B2 objects, present the concrete review result, then wait for confirmation before the user-facing push/deploy. The repository default excludes post-deployment checks; an explicit user request can authorize them. For the November 16 activation, the user explicitly requested deployment and verification; HTTP checks were authorized and no browser was used.

## Publication commands

The publisher requires the verified offline PostgreSQL replica recorded in `work/v3/local-postgres.json`, frozen import inputs and local access to the existing master. It fails if any master field differs; refresh the disposable replica through the import workflow before retrying. It never edits the hosted master to match local files.

```sh
pnpm publication:verify-master
pnpm build
# Only needed when compiling Gita/download artifacts; verifies immutable bytes:
pnpm corpus:restore-downloads
pnpm publication:build
# Incremental rebuild example (same compiler, one selected work):
pnpm exec node scripts/publication/build.mjs --work gita
# For that selected build, run alias preservation and final integrity pass:
pnpm exec node scripts/publication/add-aliases.mjs
pnpm exec node scripts/publication/finalize.mjs
pnpm exec node scripts/publication/verify-output.mjs
```

`work/publication/current-build.json` records the output directory. The output contains `verification.json`, `independent-output-verification.json`, `routes.json`, `upload-manifest.json`, immutable compressed objects and a proposed `pin.json`. The release ID is derived from sorted object keys, decoded content checksums and MIME types. Full reading objects are capped at 8 MiB; archival downloads have a separate 64 MiB cap and are streamed. This is separate from the existing V3 response limit of 1 MiB.

After a successful verified activation, duplicate local object bodies and compiler caches may be pruned. Manifests and receipts remain, and complete immutable releases stay in B2. Regenerate or restore local bodies before offline artifact preview or re-upload. `pnpm corpus:restore-downloads` checks the archive index in `corpus/archives/` and writes only to `work/archives/`. The ordinary `pnpm preview` still reads the active public B2 releases. Keep frozen preservation/import packages and authoritative source evidence through any cleanup.

Stage with `python3 scripts/publication/b2.py upload --directory work/publication/<release>`. The bucket operator is fixed to `openartha`, verifies upload checksums, reuses HTTPS connections and records resumable acknowledgements. It does not update the active site. Credentials default to the existing private `../ror-php/.env`; do not print or commit them. All uploads must succeed before activation; a proposed pin can be installed locally while staging for pre-deployment checks. `pnpm publication:preview work/publication/<release>` runs a no-database artifact preview; `PORT=5177` changes its default port.

The layered JSON endpoint is `/api/reader/bible/GEN/1/1` or `/api/reader/quran/2/255`; chapter URLs omit the last component and accept the generated `cursor`. Other work shapes can select `scope=exact` or `scope=section` explicitly. These bounded responses include the assembled reading, its original parts, all layers and their source evidence. Gita V1/V2 passage and V2 author/chapter JSON and Markdown preserve their existing URLs and envelopes. Arbitrary V3 requests, source-order views and searches retain their separate dynamic path in this migration; the lightweight publication endpoint does not change the V3 contract.

Copy the proposed pin into `corpus/publication/active.json` **locally**, then run tests, type/lint checks, build and non-browser HTTP verification. Corpus download bodies are absent from `public/`; the build needs no pruning workaround. `pnpm preview --host 0.0.0.0 --port 5178` exercises the actual local Cloudflare Worker against staged B2. Preserve the approved pin and validation reports for review. Obtain the required local confirmation, then deploy the unchanged reviewed build using `pnpm exec vinext-cloudflare deploy --skip-build`. Follow the default post-deployment restriction unless the user explicitly requests verification.

## Bible translation preference

The reader selects the existing KJV (1769) translation where imported, while preserving WEB and all other interpretations in comparisons. The underlying 84-book reference catalogue and immutable base revision remain WEB. Additional books and WEB-only labels use explicitly attributed WEB (including the preferred complete current WEB where supplied). Omission state belongs to the base WEB revision and cannot suppress a present KJV reading. Original-language witnesses and Roman aids retain their own source identities; they are not relabelled as the exact source underlying KJV. Search and source-order views explicitly identify their WEB content.

This display preference requires regenerated Bible and shared-site HTML, not a database migration. The subsequent clean-reading presentation also rebuilds Quran HTML, moving lengthy guidance and provenance into closed source details without changing reading JSON. The library-neutrality follow-up rebuilds all three works and shared pages as `reading-6fa606dc520a5e9b84e6f24e`, replacing site/Bible/Quran `reading-62e7ee080cfe44ff25252ddc` and Gita `reading-972254d26834a904d37869cb`. The deployment pin selects the release; its activation progress and receipt are recorded in the [website plan](plans/multi-text-website.md). Source bodies, rights, checksums, notes, headings, historical revisions and API version identities are preserved. The Quran tafsir source-lock metadata now points to its relocated work source folder. Chapter compiler caches include the complete layer-manifest checksum so metadata relocations cannot reuse stale records.
