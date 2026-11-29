# OpenArtha reading API V3

Contract `3.0.0-preview.1`. The authoritative reading model is the six-table PostgreSQL corpus. Ordinary website reads stream verified publications from Backblaze B2 through Cloudflare; advanced API selections and search retain the bounded read-only PostgreSQL implementation. See the [canonical architecture](../../architecture.md) for setup, deployment and rollback. This document defines the API contract, not a separate storage architecture.

The public release contains the Gita, tested World English Bible, Tanzil Qur’an, and historical Iliad/Aeneid structural fixtures. The website lists only Gita, Bible and Qur’an as available readers. Standalone Hebrew Ruth and Aṣṭāvakragītā were removed, including their exclusive stored data and sources. Publication-pending Ramayana, Manas and Diamond Sutra inputs are excluded from public API discovery by policy.

Start at `GET /api/v3`, follow `links.works`, select a version and reference system, then follow the returned reading links. [OpenAPI 3.1.2](../../../public/api-spec/v3/openapi.json) and [JSON Schema 2020-12](../../../public/api-spec/v3/schema.json) describe the implemented surface. Regenerate them with `pnpm v3:contract`. Every success has `data`, `meta`, `links`. Resource operations return objects; list operations return arrays, including zero-length arrays. Null navigation links mean no neighbor/page. Errors always return RFC 9457 `application/problem+json`.

## Reading

```sh
curl 'http://localhost:5173/api/v3/works'
curl 'http://localhost:5173/api/v3/works/gita/versions?limit=100'
curl --get 'http://localhost:5173/api/v3/works/gita/versions/gita-devanagari/passages' \
  --data-urlencode 'system=gita-standard' --data-urlencode 'path=["1","1"]'
curl --get 'http://localhost:5173/api/v3/works/gita/versions/gita-english/passages' \
  --data-urlencode 'path=["13"]' --data-urlencode 'scope=section'
curl --get 'http://localhost:5173/api/v3/works/gita/versions/prabhupada-et/search' \
  --data-urlencode 'q=Kṛṣṇa'
curl --get 'http://localhost:5173/api/v3/works/bible/versions/bible-web-usfx/passages' \
  --data-urlencode 'path=["GEN","1"]' --data-urlencode 'scope=section'
curl --get 'http://localhost:5173/api/v3/works/quran/versions/quran-tanzil-uthmani/passages' \
  --data-urlencode 'system=quran-tanzil-juz' --data-urlencode 'path=["1"]'
```

`path` is a JSON array of string components. Components retain case, punctuation and exact Unicode; no automatic normalization or numeric coercion occurs. Section depth is declared by the reference system. Sections return mapping occurrences for descendant references, **not concatenated chapter text**. Use the unit stream for complete source order and paratext. An abstract reference is edition-independent; its default passage link explicitly selects the work's default version.

Gita's canonical system has 700 references. `gita-vedic-source` includes source numbering and paratext; canonical 13.1 usually maps to source 13.2. `gita-arnold-canonical-alignment` includes Arnold's chapter material. Prabhupada's grouped canonical 1.36/1.37 retains one source unit. Arnold's grouped readings and explicit omissions retain their identities and target descriptors. Do not concatenate mapping occurrences as independent translations without examining their unit/target identities.

Direct realizations take precedence over relation fallback for each revision/reference. Fallback returns the complete related unit and marks its coverage `partial`: a target relation does not prove a precise span. Follow each unit's paginated `references` and `targets` to inspect all mappings/groupings. These endpoints also preserve undeclared archival reference descriptors; such descriptors do not automatically become navigable public reference systems.

`meta.resolution` describes the whole selection before pagination: `unmapped` means no mapping; `omitted` means every mapping explicitly omits text; `partial` means partial coverage or mixed omissions; `split` means several present parts for one reference in one revision; `present` means the mapped parts are present. Inspect individual parts and `mappedReferences` for a section's coverage. Empty omitted text is a successful reading, not a missing resource. No ambiguity-resolving interpretation or synthesized text is provided.

## Reproducibility, integrity and bounds

`release` pins an immutable allowlisted corpus snapshot. The omitted value resolves once, and links pin the resolved release. Version IDs select editions; `revision` selects a published immutable revision belonging to that version. Default related readings use all current versions **within the pinned release**. `version` plus optional `revision` filters related readings. Raw imports, search projections, reconstruction records and unpublished revisions cannot be selected through the API.

All growing lists default to 20 and allow 1–100 items. Follow `links.next`; keep other parameters and page size identical. Cursors bind the release, manifest checksum, operation, selection, query and page size. Works/versions/revisions use manifest order; reference systems use declared order; references use first occurrence in the declared ordered anchor revisions. New reference catalogues are read from PostgreSQL rather than bundled into the Worker. Units and search hits use source ordinal. Passage/related order is reference position, revision ID, unit ordinal, mapping ordinal. Revision IDs are an opaque tie-breaker across editions, not a ranking. No mandatory search totals are calculated. A passage selection can include at most 10,000 references; larger selections return `422 SELECTION_TOO_LARGE`. Reference-list pagination remains available for larger catalogues.

Responses are bounded to 1 MiB of UTF-8 bytes; full units and spans are never silently truncated. Request a smaller page after `413 RESPONSE_TOO_LARGE`. A single oversized unit may still be unavailable through this bounded reading API. Requests allow at most 2,048 path characters and 8,192 query characters; reference paths allow 1–16 components of 1–128 UTF-16 code units. Unknown, empty or repeated query parameters are rejected.

Offsets are UTF-16 code units in the stored unit text. `checksum` on a unit or part is SHA-256 over the exact returned text encoded as UTF-8. `unitChecksum` on a part covers the complete source unit; start/end delimit the returned slice. Metadata may contain original checksums with source-specific meanings; those are retained without reinterpretation. The release checksum covers the canonically serialized release manifest excluding its own checksum; `corpusChecksum` covers the verified portable database export. No original text is normalized on read.

Search profile `unicode-literal-substring-v1` uses PostgreSQL `strpos` on a single revision: exact Unicode substring, no wildcard operators, normalization, stemming or language-specific ranking. Query length is 1–128 UTF-16 code units without NUL. There is no full-text index. A 4-second SQL timeout, 1-second lock timeout, 5-second connection timeout and 6-second client query timeout bound database reads; provider/network scheduling can add wall time.

## HTTP

JSON is default. `Accept` supports JSON/Markdown, quality and wildcard specificity; no acceptable representation returns 406. `format=json|markdown` overrides Accept. Markdown contains the complete same envelope as fenced JSON. Errors stay Problem JSON in either format. CORS allows `*` for GET/HEAD/OPTIONS and exposes ETag, Content-Location and release/version headers. Unsupported write methods receive 405.

ETag is SHA-256 of the actual representation bytes. Weak/list/`*` If-None-Match can produce bodyless 304. HEAD computes the same result/status/headers as GET and omits the body. Responses vary on Accept. Explicit release requests cache for a year as immutable; current-pointer requests cache for 60 seconds. Errors are `no-store`. Database configuration, connectivity, timeouts, release mismatch and integrity failures return 503, never an empty successful list or D1 fallback. Provider-generated Worker failures can occur outside this error envelope. No client rate limiter or 429 behavior is advertised.

Rights/provenance and editorial claims are retained in revision `source`, `metadata`, `header` and unit metadata. New text-bearing responses also carry `meta.sources` with source/rights links, attribution and any required notices. Tanzil responses include the complete exact source copyright notice; Arabic is never normalized or changed. SARIT and Perseus retain their attribution/share-alike conditions. Import/checksum fidelity does not certify editorial accuracy. Telang's known 13.1 truncation remains as recorded, and pending second/human reviews remain pending. Source-specific licenses still apply; follow source metadata before redistribution. The explicit local research handler uses `private, no-store` caching.

## Configuration and local verification

Set the **server-only** Worker secret `OPENARTHA_DATABASE_URL` to the existing PostgreSQL connection; do not use a `NEXT_PUBLIC_` variable. The reader uses qualified `openartha.*` queries, a read-only repeatable-read transaction, no named prepared statements, verified TLS and the exact bootstrap marker. Connection setup has a 15-second budget; SQL statements retain a four-second limit. It does not run migrations or write data. A dedicated SELECT-only role on `openartha` is recommended. Do not use the disposable test credential in a deployment.

For local Worker development, put the secret in an ignored `.env` or `.dev.vars` file loaded by Cloudflare's Vite plugin. Remote connections always require verified TLS. `sslmode=disable` is supported only for an explicitly loopback local PostgreSQL server. No secret is bundled into client code or returned in errors. The production `OPENARTHA_DATABASE_URL` secret was configured for the approved November 15, 2026 release; hosted reader/API checks passed before the Worker deployment. Keep disposable local credentials separate from this binding.

```sh
pnpm v3:contract
pnpm test
python3 scripts/v3/local-postgres.py
python3 scripts/v3/load-expanded-local.py
node scripts/v3/serve-local.mjs
# In another terminal:
pnpm v3:verify
pnpm v3:fixtures
pnpm exec node scripts/v3/verify-readonly.mjs
# Optional complete local research release on a separate loopback port:
OPENARTHA_TEST_HTTP_PORT=4318 node scripts/v3/serve-local.mjs \
  --release-file work/v3/expanded-research-release.json
# With public 4317 and research 4318 running:
python3 scripts/v3/audit-expanded-http.py
python3 scripts/v3/audit-navigation-http.py
# After stopping the HTTP server:
python3 scripts/v3/local-postgres.py stop
pnpm exec tsc --noEmit
pnpm lint
pnpm build
```

The disposable PostgreSQL helper first imports the frozen Gita package into a fresh loopback cluster with a SELECT-only runtime role. `load-expanded-local.py` adds the complete frozen delta to that disposable cluster. They require PostgreSQL binaries (defaults to Postgres.app; override `OPENARTHA_TEST_PG_BIN`) and ignored frozen import artifacts, and never read production credentials. `scripts/v3/build-expanded-release.mjs` builds the two explicit release policies offline. The research manifest is never imported by application code or selectable through the public handler. HTTP checks use no browser.

The predecessor Gita-only source auditor assumes the original default release. To rerun it, restart the standalone public handler with `node scripts/v3/serve-local.mjs --release-file corpus/catalogs/releases/gita-bootstrap.json`, then run `python3 scripts/v3/audit-source-http.py`. The expanded handler continues to resolve that original release through explicit release selection.

To verify the built Cloudflare Worker, use `pnpm build`, `pnpm preview --port 5175`, then `OPENARTHA_V3_BASE_URL=http://localhost:5175 pnpm v3:verify`. Vinext's development server intentionally rejects external-origin requests before the route; the built Worker preview exercises the API's CORS behavior. Same-shape Gita/Bible/Qur’an response examples are retained in [examples.json](examples.json); use discovery for current release and revision identifiers.

V3 retains its preview contract label. The Backblaze reading path is active; current pins and deployment rules are documented in [the architecture](../../architecture.md). The [November 14 local verification report](../../reports/v3-local-verification.md) records that earlier milestone. Dynamic queries remain subject to measured hosted CPU and latency constraints. This implementation does not upgrade D1, change billing or touch Unspammed.
