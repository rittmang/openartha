# OpenArtha

OpenArtha is an open, source-aware library for reading primary texts, comparing interpretations, and following every reading to its source. Artha (AR-tha) means meaning, purpose, or sense in Sanskrit. The Gita, Bible and Quran readers retain original text, reading aids, translations, commentary, rights, review state and source evidence.

Production: https://openartha.rittmang.xyz

Shared pages describe the library; coverage, source rights and review requirements belong to each edition. Choose a text at `/texts`, explore available interpretations at `/commentaries`, and consult the per-text sections of `/sources`, `/data` and `/methodology`. The stable Gita release retains its requirement for two independent human review passes per passage.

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

Every text follows the [same corpus folder and manifest contract](corpus/README.md). Frozen records and provenance belong under `corpus/works/<work-id>/`; small runtime catalogues, publication pins and archive indexes have separate shared directories. Generated exports, indexes, SQL and caches stay out of Git. The [contributor guide](CONTRIBUTING.md) documents checks and adding future texts; the [documentation index](docs/README.md) identifies current instructions and historical evidence.

Use `scripts/publication/` for read-only master verification, offline generation, artifact preview and staging. B2 credentials stay in the existing private `ror-php` configuration and are never bundled. PostgreSQL credentials are server-only. Missing artifacts fail visibly.

The [V3 contract](docs/api/v3/README.md), OpenAPI and JSON Schemas document version/revision discovery, citations, source units, related texts and search. Source adapters and independent checks live under `scripts/corpus/` and `scripts/import/`; PostgreSQL operators live under `scripts/corpus-postgres/`. See [tool boundaries](scripts/README.md).

## Deployment and rollback

Complete the offline publication, verify parity, upload its immutable prefix, and review the concrete local reader before activation. **Ask for local confirmation before a user-facing push/deploy**, as required by `AGENTS.md`. Activate by deploying a single publication pin; rollback restores the prior pin/application. Do not perform post-deployment checks.

The old D1 runtime, generated migrations and duplicate exports have been removed from the active repository. The hosted database is untouched, and historical implementation is recoverable from Git. Rollback restores an earlier application/publication pin. Never modify shared Unspammed data or the movies/books Backblaze bucket. Workers and D1 must remain on Workers Free; quota exhaustion must not trigger a paid upgrade or overages.

## Rights

Project code is MIT licensed. Original project metadata and research annotations are CC BY 4.0. The root Gita source retains its source-specific public-domain status; all 29 imported commentary fields in the pinned VedicScriptures snapshot are redistributed under that repository-wide GPL-3.0 license. See [root rights](corpus/works/gita/sources/root/rights.json) and [commentary rights](corpus/works/gita/sources/commentaries/rights.json) for the exact source commit, locators, and checksums. Bible and Quran source-specific rights remain with their attributed records and source locks.

Gutenberg lists Arnold's translation as public domain in the USA. Its source-specific rights record and complete original Gutenberg file, including the full Project Gutenberg License, accompany the separate Arnold download. It is not relicensed under the commentary dataset's GPL-3.0 terms.
