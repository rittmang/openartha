# Corpus storage experiment

The recommended direction is **ordered, immutable edition content with independent citation mappings and relations**, backed by original source files and a checksummed manifest. Start with the six logical tables below. D1 is not a design requirement. The original experiment was entirely local. A subsequent separately authorized [Gita bootstrap into the existing shared PlanetScale PostgreSQL database](planetscale-gita-import.md) has now committed and passed exact remote-data comparison and full reconstruction. The application still uses D1, which was never accessed during that bootstrap.

This is the smallest effective reading core among the explicit structures tested here. Finite imports cannot establish that a schema is literally the simplest possible across every text and scholarly practice. The experiment establishes preservation and useful retrieval for its declared inputs; advanced scholarly features have separate acceptance gates.

## Recommended core

| Table | Responsibility |
| --- | --- |
| `works` | Stable identity registry, independent of a particular edition. |
| `revisions` | Edition identity, immutable content-and-metadata checksum, language, provenance, rights, and remaining edition metadata. |
| `units` | Exact imported text, stable source key, explicit source order, kind, metadata, and checksum within one revision. Unnumbered content is ordinary ordered content. |
| `reference_entries` | Work-scoped named citation system and arbitrary string path, independent of edition segmentation. |
| `realizations` | A reference's ordered text spans in a selected revision, with present, partial, or omitted coverage. |
| `relations` | A text unit's typed links to named references: translation, commentary, note, and other imported predicates. Several targets do not require copying the body. |

Raw source bytes remain immutable files with source URLs, revision pins, SHA-256, and rights evidence. Deterministic JSONL exports carry all six tables; gzip is an optional lossless encoding. SQLite and PostgreSQL are rebuildable serving/index implementations, rather than the only surviving copy of the corpus. A backup must include the source assets and manifests as well as the normalized export.

This separation is necessary: an edition can change its segmentation without changing an abstract reference; two citation systems can overlap without forcing two copies of the text; a commentary can retain its own order, headings, and multiple targets. A citation without a realization remains distinct from an explicit omission. Existing historical editions require explicit revision selection, rather than silently resolving against the latest text.

Only frequently queried dimensions have columns. Source-specific structures and evidence stay in metadata and preserved source markup until an actual retrieval requirement justifies a further table. This does not make metadata a complete scholarly apparatus API. Avoid a separate graph database, universal XML schema conversion, or another search service in the first implementation.

The experiment uses **UTF-16 code-unit offsets**, explicitly declared in its manifest and validated against surrogate splitting. PostgreSQL substring offsets count characters differently; apply these slices using the declared convention in the application. A production format must version and document the offset convention. `resolveReference` resolves explicit entries; it does not infer ancestors such as a Gita chapter or Bible book from a leaf path. Section selection with declared hierarchy is a reader capability still to implement, rather than a reason to force every citation system into a tree.

## Actual imported coverage

| Input | Coverage imported into the common model | Units |
| --- | --- | ---: |
| Existing Gita corpus | All current representations, translations/commentaries, paratext, raw counterparts, variants, historical public releases, search projections, and reconstruction evidence | 79,676 |
| World English Bible | Complete pinned source edition: 84 scriptural books, plus preface and glossary; 37,654 verse markers | 59,142 |
| Tanzil Uthmani 1.1 Qur'an | All 114 surahs, 6,236 numbered ayahs and 112 actual unnumbered basmalas; alternate division mappings | 6,348 |
| Open Scriptures Hebrew Bible | Complete Ruth only: 85 verses, 1,306 morphology word anchors, 13 variant notes | 132 |
| SARIT Aṣṭāvakragītā | Complete source work: 20 chapters, 297 XML verse groups, 298 printed verse references and 43 paratext records | 340 |
| Perseus Iliad | Complete Book 1 only, Greek lines 1–611 | 611 |
| Perseus Aeneid | Complete Book 1 only, Latin lines 1–756 | 756 |
| CBETA Diamond Sutra T235 | Complete work: 342 body lines and 110 apparatus/note/bilingual records | 452 |
| Derived unpunctuated Diamond Sutra | Complete 342-line body projection, explicitly derived from the punctuated source | 342 |

The totals are **8 work IDs, 118 revisions, 147,799 units, 90,397 distinct references, 266,422 realization rows, and 79,399 relations**. These are actual imports, not generated placeholder verses. Source choices are local research fixtures, not a publication decision about a canon or a claim to cover every tradition.

A subsequent [Valmiki Ramayana and Ramcharitmanas fit check](ramayana-fit.md) passed unchanged-schema imports of 18,761 Valmiki source verse groups and all 1,074 supplied Ramcharitmanas blocks. Its separate artifacts and source-quality limitations are documented there; those additional counts are not included in this report's original 118-dataset totals.

Detailed provenance and rights: [source catalogue](source-catalog.json), [Gita preservation](gita-preservation.md), [Bible/Qur'an/Hebrew](abrahamic-sources.md), [Indic/Greek/Latin/Chinese](diverse-sources.md). Importers pin raw files and auxiliary licenses/metadata; the top-level report's 14 source files count only dataset-primary inputs. Gita additionally checks its complete 823-asset inventory.

## Evidence for choosing the structure

The current fixed numeric chapter/verse shape cannot represent **160,590 imported reference occurrences** without extending its coordinate model. That count concerns reference occurrences, not missing verses. Arbitrary-depth string paths support Bible book/chapter/verse, Chinese canon coordinates, source IDs, and printed labels without inventing numeric verse fields.

A single hierarchy that owns all content fails actual crossing intervals:

- Qur'an juz 1 covers 1:1–2:141, while surah 2 covers 2:1–2:286. Neither contains the other.
- The WEB source's Genesis paragraph `p-103` occupies source records 178–185, while Genesis 4:23 occupies 185–189. Paragraph and verse membership cross.

A tree plus independent mappings could represent these cases, but the independent mappings are precisely the necessary separation in the recommended core. The experiment rejects a tree as the sole owner of text, not hierarchical navigation.

Further real checks expose mistakes that a shape-only test misses:

- Aṣṭāvakragītā printed 1.12 crosses two XML groups whose IDs occur as 1.13 and 1.12; XML group 18.96 contains printed 18.95 and 18.96. Source identity, order, and printed references survive separately.
- Joined Bible verses keep grouped text and partial individual aliases; genuinely omitted readings remain omitted even when an explanatory footnote is present. Printed numbering can differ from source verse IDs.
- Ruth's empty qere is separate from its present base verse; morphology references return exact word slices.
- CBETA retains canon/volume/text/page/column/line coordinates, paragraph memberships, back apparatus, and all actual gaiji occurrences without adding notes to the body passage result. Apparatus discovery links are coarse line links; original detailed markup and witness attributes survive separately.

These checks support the ordered-content model for the tested reading operations. They do not compare every conceivable serialization, prove a universal lower bound on table count, or validate every optional scholarly feature.

## Gita preservation

The storage output reconstructs **756 original parsed JSON/JSONL documents and every row of all 16 logical SQL tables**. All **823 original source assets** have byte-preserving snapshots and verified SHA-256. Reconstruction templates reference the ordinary stored text records; commentary and translation bodies are not hidden in opaque backup blobs.

The SQL baseline is an isolated database built from all checked-in migrations, not an export of live D1. This experiment proves preservation of repository data; any live-only edits must be snapshotted and reconciled before production migration.

All 700 Sanskrit, IAST, and Telang readings survive, together with every one of the 29 Vedic public fields, all 515 Vedic paratext records, original chunk boundaries, source coordinates, raw/display checksums, rights, and distinct review states. Arnold retains 700 canonical references, 16 omissions, 21 grouped-target records, 37 translator notes, 18 source chapters, headings, paratext, and the complete raw source. Public releases 0.1.0 and 0.2.0 remain separate from the current data.

Eight deliberate mutations are rejected: changed Unicode text, citation, passage count, order, shared targets, review state, source chunk boundary, and source inventory checksum. This proves preservation relative to the project's existing inputs; it does not promote inherited review labels or certify textual correctness.

## Rebuild and verification results

[Machine-readable results](results.json) record the runtime, checksums, dataset reports, and measured timings. The final local SQLite run passed:

- Exact complete dataset reconstruction for all 118 revisions, preserving every imported field, record order, and Unicode string.
- Resolution of every imported citation; reverse lookup of 3,173 target references accounting for all 79,399 relation rows; boundary/interior navigation samples in each dataset.
- Gita document/SQL reconstruction and original-asset checks.
- One- and two-character Chinese exact-substring searches, plus source-substring checks per dataset.
- SQLite integrity and foreign-key checks, correctly hashed semantic-corruption rejection, and a second database rebuilt from the compressed portable export with exact revision checksums.
- All 43 datasets included in a separate current-reading projection round-trip exactly; excluded historical/raw/proof datasets remain in the full archive.

Observed storage on this machine, decimal MB:

| Artifact | Bytes | Purpose |
| --- | ---: | --- |
| Full local SQLite | 602,480,640 | Reading data plus historical/raw/proof records |
| Portable JSONL | 501,333,287 | Deterministic six-table export |
| Gzip portable JSONL | 105,885,241 | Same export, lossless compression |
| Current-reading SQLite projection | 306,667,520 | 43 selected current datasets; archived evidence retained elsewhere |

Original raw assets are additional to these sizes. The full run took about 129 seconds, including verification, compression, and rebuilding. Full SQLite compilation took about 19 seconds. These are local observations, not hosted latency or a cost projection. The full verification SQLite exceeds D1's 500 MB per-database Free limit; the smaller projection is not proof of adequate D1 quota headroom or performance.

## PostgreSQL / PlanetScale decision

Prefer the existing PostgreSQL service as the next production adapter candidate if its actual plan capacity and connection limits meet measured needs. Keep the same six logical tables and portable records. Immutable archives do not require purchasing a second database, and D1's free size limit should not force loss of history or a more complicated logical model.

The actual local PostgreSQL 16.6 trial **passed all 584,143 rows across the six tables**, comparing every field and per-table canonical hashes after export. Foreign keys, cross-revision consistency, and JSON validity rejected invalid writes; passage reading, navigation, related readings, omissions, and Chinese substring search passed. The local database measured **524,997,091 bytes**; import plus ANALYZE took about 13 seconds. The isolated cluster was stopped. See [the PostgreSQL report](postgres-results.md) and [machine-readable evidence](postgres-results.json).

This is a local engine test, not a connection to PlanetScale and not a live migration. The user's existing $5 service is an input assumption; plan limits, backup retention, included storage, pooled connections, TLS, app/Worker connectivity, and actual hosted cost/performance must be verified before cutover. Do not upgrade either service or change billing as part of this experiment. PostgreSQL database size excludes WAL, cluster system databases, backups, raw source assets, and service overhead.

## Reproduction

Use the repository-pinned Node runtime through `pnpm exec node`, plus Python 3 standard library. The PostgreSQL trial also needs local PostgreSQL 16+ binaries and starts an isolated cluster with no TCP listener.

```sh
# Explicit network acquisition of pinned sources; never connects to a database.
pnpm exec node scripts/corpus-lab/run.mjs --acquire-only

# Entire offline import, SQLite compile, preservation checks, gzip and rebuild.
pnpm exec node --max-old-space-size=6144 scripts/corpus-lab/run.mjs

# Focused source and negative checks.
pnpm exec node scripts/corpus-lab/verify-abrahamic.mjs
pnpm exec node scripts/corpus-lab/verify-diverse.mjs
pnpm exec node --max-old-space-size=4096 scripts/corpus-lab/check-gita-preservation.mjs
pnpm exec node scripts/corpus-lab/verify-chinese.mjs

# Isolated local PostgreSQL import/export parity, after the combined run.
python3 scripts/corpus-lab/verify-postgres.py

# Independent expectations from raw XML/JSON and freshly executed migrations.
python3 scripts/corpus-lab/audit-sources-independent.py
pnpm exec node scripts/corpus-lab/audit-independent.mjs

pnpm test
pnpm exec eslint scripts/corpus-lab tests/corpus-model.test.mjs
git diff --check
```

Acquisition is separate from import: offline import fails on missing/changed inputs rather than fetching silently. An existing valid pinned Gita cache is read without mutation; explicit acquisition can create an isolated pinned clone under `work/corpus-model/sources/gita/`. Bulky source files, source locks, source snapshots, SQLite databases, portable JSONL/gzip, and the release manifest live under ignored `work/corpus-model/`; they are not committed or deployed.

The explicit pinned Gita fetch and a complete acquired-source import were exercised successfully. Local evidence paths are part of the preservation metadata, so byte-identical dataset/release checksums currently require the same input-path layout. Production release identities should use storage-independent content/source locators before the format is frozen.

## Remaining gates

This completes a local structural/preservation experiment, not the app transition. Before production adoption:

1. Select editions with publishable rights. CBETA here is restricted to local research under its retained noncommercial/header terms; the derived body has the same restrictions. Tanzil's full notice, attribution, and verbatim-text conditions must survive publication. Do not publish the research database as a corpus bundle.
2. Define the stable V3 reading contract and implement a shared PostgreSQL/bundle repository with bounded pagination and revision-pinned reads. Snapshot and reconcile live data before migration. Add declared section selection and verify Gita chapter, Bible book/chapter, and Qur'an surah behavior; an arbitrary string path alone does not declare a hierarchy. Compare current V1/V2 responses, metadata, Markdown/JSON, checksums, ETags, and search behavior before adapting those endpoints. No route parity is claimed by table reconstruction alone.
3. Design language-specific search indexes against measured queries. Current exact substring scans are correctness baselines, not the final production search engine.
4. Test hosted capacity, backup/restore, connections, and query performance without increasing the existing spending commitment. Keep D1 on Workers Free while any D1 use remains.
5. Add actual fixtures and typed modules only for demanded scholarly features: manuscript/artifact identity, images/audio, uncertain/contextual targets, alternative counting systems, full n-ary witness apparatus, and ordered cross-work assemblies. Preserved raw markup is not an implemented query API for these features. The broader plan's untested fixture matrix remains open.
6. Obtain the user's local review before pushing or deploying a user-facing change. No browser inspection, push, deployment, production corpus change, or database cutover occurred here.

Both independent reviews passed within their stated scopes: [model audit](independent-model-audit.md) and [source audit](independent-source-audit.md). The source audit passed **135,311 assertions** derived directly from raw XML and read-only SQL; the model audit independently re-executed the original migrations and compared current/historical Gita bodies and metadata, source inventories, archive hashes, and adversarial behavior. Findings about field preservation, partial coverage, revision identity, restore error handling, and Classical Chinese verification were fixed. Generic section selection remains an explicit production gate. The full project suite passes **53 tests**; focused JavaScript lint, Python syntax checks, and `git diff --check` pass.
