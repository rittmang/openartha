# OpenArtha

OpenArtha is an open, source-aware library for finding meaning in primary texts by reading the text, comparing interpretations, and following every reading to its source. Artha (AR-tha) means meaning, purpose, or sense in Sanskrit. The Bhagavad Gita is the first work, with 700 canonical passages in Devanagari, IAST, and a provisional verse-aligned English translation, together with interpretations, provenance, review state, variants, and checksums.

Production: https://openartha.rittmang.xyz

The stable `gita-1.0.0` corpus is intentionally blocked until every passage receives two independent human review passes.

## Architecture and operation

[Architecture](docs/architecture.md) is the canonical setup: PlanetScale PostgreSQL is the authoritative six-table corpus; offline publication generates bounded JSON and complete HTML into the **`openartha` Backblaze B2 bucket**, in the same account used by `ror-php`. Cloudflare caches and streams normal reads on Workers Free. Dynamic search and advanced V3 selections retain bounded read-only PostgreSQL access.

The website has dedicated readers at `/gita`, `/bible` and `/quran`, with chapter grids and individual layered verse pages such as `/gita/1/1`, `/bible/GEN/1/1` and `/quran/2/255`. Full source order, original text, Roman aids, translations, interpretations, notes, headings, source differences, genuine omissions, rights and provenance remain preserved. The Bible reader prefers the imported King James Version (1769), retains WEB in translation comparisons, and labels WEB fallback where KJV is unavailable. Its reference catalogue remains the edition-specific 84-book WEB inventory; source editions and their numbering stay distinct. The Qur’an contains 6,236 numbered ayahs and 112 unnumbered opening basmalas. Publication-pending works retain availability pages.

## Local development

Requires pnpm. The workspace pins pnpm 10.34.5 and Node.js 24.19.0.

```sh
pnpm install
pnpm dev
pnpm test
pnpm build
```

The migration and review state is maintained in [the reading-page plan](docs/plans/layered-reading-pages.md). Use the publication scripts under `scripts/publication/` for read-only master verification, generation, local artifact preview and staging. B2 credentials stay in the existing private `ror-php` configuration and are never bundled. PostgreSQL credentials are server-only. Missing artifacts must fail visibly; no silent fallback to incomplete content.

The [V3 contract](docs/api/v3/README.md), OpenAPI and JSON Schemas document version/revision discovery, citations, source units, related texts and search. Existing corpus build tools and frozen source files remain useful for import/review reproducibility. They are not the production runtime datastore.

## Deployment and rollback

Complete the offline publication, verify parity, upload its immutable prefix, and review the concrete local reader before activation. **Ask for local confirmation before a user-facing push/deploy**, as required by `AGENTS.md`. Activate by deploying a single publication pin; rollback restores the prior pin/application. Do not perform post-deployment checks.

Do not run D1 migrations as part of deployment. The existing D1 database and historical corpus exports are retained for rollback. Never modify shared Unspammed data or the movies/books Backblaze bucket. Workers and D1 must remain on Workers Free; quota exhaustion must not trigger a paid upgrade or overages.

## Rights

Project code is MIT licensed. Original project metadata and research annotations are CC BY 4.0. The root Gita source retains its source-specific public-domain status; all 29 imported commentary fields in the pinned VedicScriptures snapshot are redistributed under that repository-wide GPL-3.0 license. See `corpus/gita/rights.json` and `corpus/gita-commentaries/rights.json` for the exact source commit, locators, and checksums.

Gutenberg lists Arnold's translation as public domain in the USA. Its source-specific rights record and complete original Gutenberg file, including the full Project Gutenberg License, accompany the separate Arnold download. It is not relicensed under the commentary dataset's GPL-3.0 terms.
