# Capacity verification: 1,000 Bible-sized works

Verified locally November 15, 2026 (November 16 UTC). No browser use, production requests, hosted database access, provisioning, billing changes or deployment.

An [interactive capacity chart](corpus-scale-1000.html) compares the measured collection and equal-size storage projections. Chart preview/render tools were used for this standalone report artifact only; the project itself was not inspected in a browser.

## Finding

Keep PostgreSQL as the authoritative structured store. Publish approved, immutable reading JSON and, where needed, prebuilt HTML to object storage/CDN. Keep corpus bodies out of application code and assemble published readings outside the request path.

**Provider decision after verification:** the user selected existing **Backblaze B2 + CDN** infrastructure for generated JSON, with PostgreSQL as master and a lightweight reader/API application. This architecture is recorded in the maintained plan. The R2 experiments and prices below are retained as local pattern/capacity evidence; they are not verification of B2 integration or estimates of its bill. Backblaze-specific delivery and costs remain part of implementation verification.

This separates corpus growth from application size and ordinary reading CPU. Local experiments support this design at 1,000-work citation cardinality. They do **not** establish that 1,000 fully populated works fit the existing $5 PostgreSQL instance, that arbitrary dynamic search fits Workers Free, or that a local latency number measures Cloudflare CPU.

Workers can remain on **Free**. PostgreSQL capacity and auxiliary object storage have separate costs. About **523 GB of indexed PostgreSQL data** and **82 GB of compressed lossless snapshots** are projected at the stated high limit. The current public PS-5 allocation of 10 GiB and R2's 10 GB free storage allowance do not cover those volumes. The hosted account's allocation was not inspected or changed.

## What “Bible-sized” means here

The measured fixture is the current complete local Bible collection: base corpus plus the reviewed reading-layer import package, covering all six tables and all their fields. It includes 26 revisions, originals, Roman aids, English, source notes, headings, variants, commentary records, mappings and provenance. This is substantially more than one English translation.

Every exported field was independently decoded against the COPY fixture. This verifies serialization preservation of the existing package, not new source correctness or commentary coverage comparable to Gita. Additional editions and commentaries increase the size; a book count alone is not a storage ceiling. Use byte and row budgets as imports expand.

| Metric | One actual Bible collection |
| --- | ---: |
| Six-table records | 538,502 |
| Revisions | 26 |
| Source units | 188,691 |
| Canonical verses | 37,654 |
| Default-system navigation references, including valid aliases | 37,671 |
| Chapter groups | 1,391 |
| Text field bytes | 30,115,094 |
| PostgreSQL tables, TOAST and indexes | 522,633,216 bytes |
| Lossless array snapshot plus full record index | 323,906,407 bytes |
| Same snapshot, independently gzip-compressed parts | 81,893,882 bytes |
| Largest portable record | 47,285 bytes |

There are 73,050 total stored reference entries across reference systems, source layout and notes. These are not 73,050 canonical verses. The 37,671 navigation references include legitimate aliases and likewise must not be relabeled as distinct canonical verses.

## Local experiments and evidence

### PostgreSQL

Created a new socket-only local PostgreSQL cluster, loaded the full actual Bible fixture into the existing six-table schema and measured physical storage. Separately built the original-style citation table with primary key, work foreign key, unique citation index and SHA-256-width identifiers at increasing work counts.

| Works | Actual citation rows built | Citation table + indexes | Largest sampled SQL execution time |
| ---: | ---: | ---: | ---: |
| 1 | 37,671 | 11,231,232 bytes | 0.098 ms |
| 10 | 376,710 | 111,525,888 bytes | 0.040 ms |
| 100 | 3,767,100 | 1,114,734,592 bytes | 0.364 ms |
| 1,000 | 37,671,000 | 11,146,690,560 bytes | 0.669 ms |

Queries sampled beginning/middle/end works and citations, plus nonexistent works. All produced indexed plans and the expected zero or one row, with no sequential scan. The existing citation key supports point lookup at the target cardinality; no additional database product or schema rewrite is indicated by this experiment.

These are sampled local SQL execution times, excluding planning, network and connection setup. The machine has 16 GiB RAM and an OS cache; `shared_buffers=64MB` does not simulate a 512 MiB PS-5 host. This is not a concurrency, complete reading-assembly, full-text search or production latency benchmark. Only the citation index was expanded to 1,000 works; 538.5 million full-body records were not imported simultaneously. The disposable cluster was stopped and removed.

### Delivery independent of corpus size

The experimental generic streamer is **2,881 source bytes**, unchanged at 1, 10, 100 and 1,000 works. It contains no corpus imports, SQL driver or rendering framework. It reads one per-work publication pointer, limited to 2,048 bytes, and streams one selected published HTML object. It never parses or buffers the reading body and never scans the full catalog.

Actual local workerd/Miniflare R2 integration created all work pointers and two sentinel readings per work, using real source-backed Bible records for Genesis 1:1 and 2 Esdras 7:36. It made an uncached reading request for every work, verified exact body hashes, and checked HEAD, ETag/304, release switching, pinned historical reads, missing/malformed references, unsupported methods, oversized pointers and upstream failure. **3,405 assertions passed.** A separate instrumented invocation of the same function verified two object operations and no body parsing.

This tested 1,000 work pointers and 2,000 sentinel objects at the largest stage, not 37.7 million complete pages. Sentinel documents preserve structured evidence; they are not a finished reader UI or complete production export. Local workerd wall times are not Cloudflare CPU measurements. The experiment demonstrates bounded routing and streaming work; production compliance with the Free 10 ms CPU limit remains unmeasured. The local runtime was disposed.

## Storage and capacity projection

All numbers below multiply the one measured full collection; only the first full-body import is actual. Decimal GB are used here, with binary GiB called out explicitly.

| Works | Six-table rows | PostgreSQL before headroom | Lossless snapshot raw | Lossless snapshot gzip |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 538,502 | 0.523 GB | 0.324 GB | 0.082 GB |
| 10 | 5,385,020 | 5.226 GB | 3.239 GB | 0.819 GB |
| 100 | 53,850,200 | 52.263 GB | 32.391 GB | 8.189 GB |
| 1,000 | 538,502,000 | 522.633 GB | 323.906 GB | 81.894 GB |

The PostgreSQL projection is about **487 GiB**, before WAL, maintenance space, backups, historical revisions, new search indexes and the unrelated Unspammed application's data. At an illustrative 50% occupancy target, data-volume provisioning alone would approach **1.05 TB**. That is a planning allowance, not a claim that a particular PlanetScale SKU is needed or currently configured. Server CPU/memory and import throughput also need sizing. The earlier project import guard is 2 GiB; it must not be silently raised by an importer.

The current schema stores long identifiers and several indexes, so indexes are material. Smaller identifiers or removal of demonstrably redundant indexes might reduce storage, but no savings are assumed and no schema was modified. Do not preemptively shard the database based only on the work count. Measure real operations before adding partitioning or extra infrastructure.

## Why free static hosting alone is insufficient

Official current Workers Free limits include **20,000 static files/version**, **25 MiB/file**, **64 MiB uncompressed Worker code**, **128 MB isolate memory**, **10 ms CPU/request** and **100,000 dynamic requests/day/account**. The documentation currently has no compressed Worker bundle limit; old 3 MiB statements should not be reused.

- One HTML/JSON file per canonical verse would mean **37,654,000 files** at 1,000 works. This exceeds the static-file count even for one full Bible.
- Even a chapter-file arrangement starts at **1,391,000 files** before byte splitting and separate layers.
- The measured capacity archive has 17 body chunks, plus a 50.9 MB index. Its original single index exceeds the per-asset limit. Splitting the index at 16 MiB yields **22 files/work** including a manifest, or **22,000 files** before application assets. Reserving 1,000 files for the app/catalog yields 23,000.
- This particular archive's failure is not a proof that every packing scheme exceeds the file count. Larger or cross-work packs could fit by count. But it is not a practical reader: the index and large pack downloads are unsuitable for a single verse, and Workers Static Assets do **not** support range responses. Serving ranges in a Worker consumes dynamic invocations and requires its own resource verification.
- Workers KV's **1 GB/account** free storage allowance also cannot hold the projected corpus.

Do not embed whole Bible/Quran files in the Worker to imitate Gita. Gita's small bundled file contains only its core reading layers; its extra website interpretations still rely on D1. That is not a complete scalable storage precedent.

## Concrete delivery design

1. **PostgreSQL is the master.** Retain the existing structured corpus, distinct editions/reference systems and every translation/commentary/source field. Preserve pinned source archives as evidence. Published files are disposable derivatives, never independently edited truth. Import/export jobs run outside a reader request or Free Worker cron; stream one work/revision at a time.
2. **Publish versioned readings once.** Produce deterministic release-scoped JSON by work/section/layer, with byte-bound splitting. Keep originals, pronunciation aids, English, headings/openings, all interpretations, variants, notes and provenance accessible. Store shared range commentary once with links rather than repeating its full body on every verse. Oversized individual records are ordered parts, never truncations. The 16 MiB lossless archive above is evidence, not the proposed mobile payload.
3. **Keep navigation bounded.** Use a small per-work current-release pointer, section-specific manifests and paginated catalog/edition lists. Proposed production budgets are a 2 KiB pointer, 64 KiB section manifests, 256 KiB target reading chunks and 1 MiB maximum decoded chunks; these are implementation acceptance criteria, not measurements of a finished exporter. Fetch additional translation/commentary chunks when needed. Never fetch a global verse index or parse all books to open one verse. Keep immutable historical objects long enough for already-open pages; publish complete objects before advancing the pointer.
4. **Keep the main app generic and static where possible.** Retain independent text/chapter/verse URLs and the same layered presentation. The corpus and per-work catalogs live outside the app bundle. A client reading shell with Workers Static Assets SPA routing can load only the selected release's JSON directly from an R2 custom domain/CDN, with appropriate CORS, cache eligibility and immutable cache headers. Ordinary reading then invokes **no Worker script**, including a CDN miss: R2 serves the object. JSON/HTML cache eligibility must be configured; default extension rules are not sufficient to assume caching.
5. **Preserve readable HTML deliberately.** If initial source HTML/SEO must match today's server-rendered pages, publish HTML too and stream it through a small same-URL Worker. The local prototype verifies that pattern, but each such request—including cached replies and HEAD/304—still counts toward the dynamic Free quota. Direct static shell delivery changes initial HTML/JavaScript requirements and must be reviewed before migration. Direct object-domain HTML is another option, but preserving the current canonical host/path needs a concrete routing decision. Do not promise both arbitrary same-URL SSR and unlimited Free dynamic requests.
6. **Bound the remaining dynamic surface separately.** PostgreSQL-backed search, arbitrary V3 queries, imports and administration do not inherit the static reader's capacity proof. Use pagination, indexed work/reference filters, result-size limits and pooled connections where appropriate. Verify heavy search independently and return real non-cacheable errors rather than HTTP-200 “temporarily unavailable” content. Public read delivery must not fall back to expensive request-time SQL/SSR when an artifact is absent.

This recommendation changes delivery, not the ability of the storage model to represent different sacred texts. It does not authorize a migration of the existing site or public API contract changes. The current production 1102 issue was not fixed by this experiment.

## Workers Free and separate storage costs

Workers Free's dynamic quota is shared across the account. Leaving all reading pages behind a Worker means at most 100,000 calls/day **minus other account usage**, regardless of the number of books; caching does not remove invocations. Direct Static Assets navigation and direct R2 custom-domain requests avoid that Worker script path. More books alone do not require a Workers paid upgrade.

R2 has independent pricing: Standard storage $0.015/GB-month after 10 GB-month free, 1 million Class A operations/month free, 10 million Class B operations/month free, then $4.50 and $0.36 per million respectively. Egress is free; request and storage charges still apply. The free allowances are account-wide. Use a production custom domain, not the rate-limited `r2.dev` endpoint.

For one full 1,000-work snapshot release retained for an entire month, assuming all free allowances are otherwise unused:

| Representation or publication choice | Indicative R2-only cost |
| --- | ---: |
| Measured 81.894 GB compressed lossless snapshot | $1.08/month storage |
| Same snapshot stored uncompressed, 323.906 GB | $4.71/month storage |
| Hypothetical one object per chapter, 1,391,000 PUTs | At least $4.50 for initial publication |
| Hypothetical one object per navigation reference, 37,671,000 PUTs | At least $166.50 for initial publication |

These are **not the total system bill**. Snapshot storage excludes separate delivery JSON, HTML, original-source archives, old releases, backups, read operations and PostgreSQL. A chapter object count is only a lower bound before byte splitting and extra layers. Costs use the documented rounding up of billable GB-month/million-operation units. Object reuse and publishing only changed releases reduce repeated writes. Compression reduces stored capacity only if the compressed representation is actually stored; HTTP transfer compression alone does not.

The 82 GB pack is lossless capacity evidence, not the final reader representation. Production HTML/JSON storage and generation time must be measured with the actual exporter before estimating its complete bill. Nothing paid was enabled, and no spending is authorized by this report.

## Verification state and next milestone

Completed: official-limit evidence, full Bible serialization round trip, actual one-Bible PostgreSQL footprint, 37.7 million-row indexed citation experiment, 1,000-work bounded delivery experiment, and capacity/cost arithmetic.

Not completed: production delivery migration, complete production reading exporter, concurrent database/API/search benchmarking, full 1,000-body import, actual CDN configuration, and production CPU/memory measurement. Current production behavior is unchanged.

Before release, implement the bounded exporter and selected UI/HTML delivery path, check complete content equality and URLs locally, measure output/storage/file counts, confirm auxiliary spending separately if required, and obtain the user's local review. Existing instructions require that review before push/deployment and prohibit post-deployment checks without further authorization.

## Reproduction and retained evidence

- [Offline full Bible measurement](https://github.com/rittmang/openartha/blob/db6e4ee0caa3ca2476e74a29ff45207671b04bec/scripts/scale/measure-bible.py); input data stays under ignored `work/`. The measurement refuses to overwrite an existing fixture.
- [Disposable PostgreSQL benchmark](https://github.com/rittmang/openartha/blob/db6e4ee0caa3ca2476e74a29ff45207671b04bec/scripts/scale/verify-postgres-capacity.py), default stages `1,10,100,1000`. Needs local Postgres.app and at least 40 GiB free scratch disk; it never reads hosted credentials.
- [Local workerd/R2 verification](https://github.com/rittmang/openartha/blob/db6e4ee0caa3ca2476e74a29ff45207671b04bec/scripts/scale/verify-delivery.mjs), run with `pnpm exec node scripts/scale/verify-delivery.mjs` using the already installed Wrangler/Miniflare dependency.
- [Streaming prototype](https://github.com/rittmang/openartha/blob/db6e4ee0caa3ca2476e74a29ff45207671b04bec/scripts/scale/stream-reader-worker.mjs), experimental and not deployed.
- [Capacity arithmetic](https://github.com/rittmang/openartha/blob/db6e4ee0caa3ca2476e74a29ff45207671b04bec/scripts/scale/build-capacity-model.py), run after the experiments complete.
- [Bible measurement receipt](../../research/corpus-model/scale-1000/bible-measurements.json), [PostgreSQL receipt](../../research/corpus-model/scale-1000/postgres-capacity.json), [delivery receipt](../../research/corpus-model/scale-1000/delivery-verification.json), [capacity model](../../research/corpus-model/scale-1000/capacity-model.json).
- [Official-source receipts](../../research/corpus-model/scale-1000/sources/receipts.json), with retrieval times and hashes. The PlanetScale local snapshot omits public example connection parameters; its sanitized hash is recorded separately. Two failed exploratory URLs are recorded as failures and are not evidence.

Official sources: [Workers limits](https://developers.cloudflare.com/workers/platform/limits/), [Workers pricing](https://developers.cloudflare.com/workers/platform/pricing/), [Static Assets](https://developers.cloudflare.com/workers/static-assets/billing-and-limitations/), [SPA routing](https://developers.cloudflare.com/workers/static-assets/routing/single-page-application/), [KV limits](https://developers.cloudflare.com/kv/platform/limits/), [R2 pricing](https://developers.cloudflare.com/r2/pricing/), [R2 limits](https://developers.cloudflare.com/r2/platform/limits/), [R2 public domains](https://developers.cloudflare.com/r2/buckets/public-buckets/), and [PlanetScale pricing](https://planetscale.com/pricing).
