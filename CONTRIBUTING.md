# Contributing to OpenArtha

Read [AGENTS.md](AGENTS.md), [the architecture](docs/architecture.md) and [the corpus contract](corpus/README.md) first. Use pnpm with the repository-pinned Node runtime. Do not use a browser to inspect or test this project.

## Local checks

```sh
pnpm install --frozen-lockfile
pnpm corpus:validate
pnpm test
pnpm exec tsc --noEmit
pnpm lint
pnpm build
```

These checks need no hosted database credentials or corpus download restoration. Corpus validation also checks repository boundaries and maintained documentation links. It derives the Gita search index and TEI into ignored scratch output; TEI schema validation may download the schema into ignored `work/cache/tei/` on the first run and reuses it afterward. Normal local reading uses the pinned public artifacts. Dynamic PostgreSQL features need server-only `OPENARTHA_DATABASE_URL` configuration in an ignored `.env*` or `.dev.vars*` file.

Source-backed Python checks additionally require the pinned source cache and offline reference snapshot. Run `python3 -m unittest discover -s scripts/import -p 'test_*.py'`. The default reference snapshot is `work/corpus-postgres/expanded/union.sqlite`; `OPENARTHA_REFERENCE_SQLITE` can explicitly select an equivalent frozen SQLite reference snapshot. Missing inputs must fail; do not replace independent source checks with generated expectations.

## Add a work or edition

1. Assign a stable work ID and edition IDs. Reuse the existing reference model; never assume every text has verses or one reference per unit. Declare publication scope, omissions, alternate numbering, language, review state and rights before publishing.
2. Create `corpus/works/<work-id>/manifest.json`, `records/` and `sources/`, following [the manifest contract](corpus/README.md). Keep source-specific rights, original files where required, exact source URLs/versions and checksum locks under `sources/`. Do not create top-level folders by language, edition, API version or UI feature.
3. Write or reuse an offline adapter under `scripts/corpus/` for base datasets or `scripts/import/` for companion layers. Acquisition must be explicit and checksum pinned. Generation must use frozen inputs. Follow [the shared dataset contract](scripts/corpus/IMPORT-CONTRACT.md); preserve exact Unicode and source order. Keep generated SQL, archives, indexes, exports, caches and previews under ignored `work/`.
4. Validate source fidelity independently, including split/combined references, source omissions, notes, headings, shared commentary spans, rights and checksums. Add the normalized inputs to the work manifest with `pnpm corpus:index-inputs`, then inspect the resulting inventory. For companion-shaped inputs, declare them in `readingCompanions`; the package builder discovers them through manifests.
5. Rehearse the six-table import locally. Hosted import requires a concrete reviewed target and scope; use the existing operators in `scripts/corpus-postgres/` and `scripts/import/`. Only the `openartha` schema belongs to this project. Preserve immutable revisions and unrelated rows, and retain complete validation receipts. Database schema changes and new source shapes need their own reviewed migration; never extend a retired D1 schema.
6. Add the reviewed public edition to the V3 release catalogue, navigation and text catalogue. Research-only editions remain private. Runtime catalogue files must stay small and free of text bodies. Keep source and edition identity explicit rather than changing a work's text to fit a preferred translation. Shared pages and navigation must remain library-wide: place book-specific counts, examples, rights, download availability and review limits within that work's labelled section. The interpretations, source, data and methodology entry points discover available works through the text catalogue; supply accurate source metadata and any edition-specific limitations when adding one.
7. Verify the offline PostgreSQL replica against a read-only master snapshot, compile the selected work to immutable bounded JSON and HTML, and verify the output. Use `scripts/publication/`; retain the 8 MiB reading-object and 64 MiB archival bounds. Use incremental work publication. Adding a new textual shape may require extending the compiler dispatch; it must still use this delivery contract.
8. Stage and checksum-verify all objects in the existing `openartha` B2 bucket. Install the proposed pin locally and complete non-browser checks. Ask the user to review the concrete local change before pushing/deploying. Activate by deploying the reviewed pin; rollback restores its predecessor. Do not run post-deployment checks.

No import or deployment may upgrade Workers/D1, enable paid overages, alter the sibling project's schema or bucket, or expose credentials. Keep Workers/D1 Free.

## Where tools and evidence belong

| Location | Responsibility |
| --- | --- |
| `app/lib/artifact-delivery.ts`, `publication.ts`, `reader.ts` | Bounded artifact selection and reading delivery |
| `app/lib/reading-assembler.ts`, `reading-layers.ts`, `reading-groups.ts` | Offline assembly and explicitly dynamic selections |
| `app/lib/v3/` | Bounded, read-only PostgreSQL API and contracts |
| `app/lib/gita.ts`, `commentaries.ts`, `translations.ts` | Preserved Gita V1/V2 compatibility and presentation |
| `scripts/corpus/` | Shared six-table model, portable datasets, base source adapters, input validation and archive restoration |
| `scripts/import/` | Source-specific companion adapters, shared package preparation and verified companion import |
| `scripts/corpus-postgres/` | PostgreSQL schema, guarded operators and disposable import rehearsals |
| `scripts/publication/` | Offline compilation, integrity verification, B2 staging and artifact preview |
| `scripts/review/<work-id>/` | Source parsers, alignment and independent review tools; generated packets stay in `work/` |
| `scripts/api/`, `scripts/v3/` | Compatibility audits and the current API contract/fixtures |
| `tests/` | Automated regression and architecture boundaries |
| `research/`, `docs/reports/` | Source/review evidence and historical receipts |
| `docs/plans/` | Maintained milestone decisions and completion state |

Old plans and receipts describe the paths and systems that existed when they ran. [The documentation index](docs/README.md) distinguishes current instructions from those records. Superseded implementations and D1 migrations are recoverable from Git history; they do not belong in the active deployment workflow.
