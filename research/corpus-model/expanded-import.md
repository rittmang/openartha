# Expanded corpus import and V3 verification

Milestone: November 14, 2026. Status: additive hosted import, committed read-only rerun, returned-data reconstruction, hosted-reader verification and final full-corpus regression passed. Implementation is ready for local review; no push or deployment.

The user selected the tested World English Bible and requested all texts from the previous experiments in the new PlanetScale format. The destination is the existing database shared with Unspammed, using only the six existing `openartha` tables. The additive import preserves Gita rows, revision identifiers, bootstrap comments, constraints and indexes. D1 remains alive and is never accessed. No deployment, application cutover, role/default change, paid upgrade or storage-setting change is part of this milestone.

## Corpus scope and publication

The complete declared datasets add **nine works, 16 revisions, 87,958 units and 482,100 rows**. The target has **ten works, 126 stored revisions, 167,634 units and 743,824 rows**. Storage includes preservation/history records beyond the public reading allowlist.

| Edition | Imported scope | Current API policy |
| --- | --- | --- |
| World English Bible | Complete tested pinned edition, 84 scriptural books plus preface/glossary; 59,142 ordered records | Public; public domain, exact edition/canon identified |
| Tanzil Uthmani 1.1 | 114 surahs, 6,236 numbered ayahs and 112 separate basmalas | Public; exact Arabic, attribution/link and complete copyright notice retained |
| Open Scriptures Hebrew Bible | Complete Ruth, four chapters/85 verses, words, qere and annotations | Public; base/annotation rights distinguished |
| SARIT Aṣṭāvakragītā | Complete supplied IAST source; 20 chapters/298 printed verses | Public; CC BY-SA 3.0/source attribution |
| Perseus Iliad/Aeneid | Complete Book 1 of each supplied edition | Public; CC BY-SA 4.0/source attribution |
| CBETA Diamond Sutra | Complete supplied T235 including apparatus, plus declared derived unpunctuated body | Private research under current publication policy |
| GRETIL Valmiki Ramayana | Complete supplied critical-edition body, seven kāṇḍas/606 sargas/18,761 verse groups | Private research under current publication policy |
| Supplied Ramcharitmanas | All 1,074 source blocks across seven kāṇḍas | Private research; incomplete opening matter and unresolved source rights |

There is no universally authoritative Bible edition across all traditions. The WEB snapshot is the edition explicitly selected by the user. The Qur’an source is one precise Uthmani text/counting edition, with no claim of covering every reading tradition. Full source authority, known errors, rights conditions and raw-file pins are in the [independent source review](expanded-source-review.md). Private-by-default is this project's current publication decision; the NC sources may permit a separately compliant noncommercial distribution.

## Preservation and transaction evidence

The offline freezer verifies the original experiment portable hash, checks the exact original SQLite projection, verifies all 23 source/license assets, merges the separate Ramayana experiment and proves the original Gita projection is an exact unchanged subset. Original raw assets and intact source notices remain in a local content-addressed archive; hosted backup/retention is still separate.

- Original Gita portable SHA-256: `e1dc8fbafcc88f09f9ea7bc2c8d2e9ecda6f6bad89f06cd813d17583882f0cee`.
- Additional-data portable SHA-256: `ad7b818ea791e2b77267a7f7263d2406edf12a777c08148496e9785e7d993883`.
- Complete target portable SHA-256: `9aef5b200bf21720117abe65052240543b46ab4d296ffbad1d2802995faf867a`.
- Schema SHA-256 remains `988a257c50b780752c85166d2717a9643d9baafe449ac2a3e0daa5d169338346`.

The separate additive operator accepts only the exact original baseline or complete target. It pins the TLS-verified destination, validates manifests/DDL/markers, takes the original advisory lock and locks only OpenArtha tables. It compares every baseline field inside the transaction, loads temporary staging, compares every staged field, inserts in dependency order, and compares every target row and the separate Gita closure before commit. A rerun uses a genuinely read-only path. It never repairs or overwrites a conflicting database.

The [full local PostgreSQL rehearsal](planetscale-expanded-rehearsal.json) passed real secondary-unique collision rollback after prior insertion, corrupt COPY rollback, endpoint/capacity refusal, altered baseline/target/constraint refusal, exact comparisons and a rerun with `default_transaction_read_only=on`. Schema, original comments, unrelated catalogue/ACLs and an unrelated sentinel stayed unchanged. See the [safety review](expanded-import-safety-review.md) and [operator instructions](../../scripts/corpus-postgres/README.md).

Read-only hosted discovery observed PostgreSQL 18.7 and 350,484,159 database bytes. The official public pricing catalogue reports a 10 GiB starting network volume for the user's stated $5 PS-5 class. The importer uses a conservative **2 GiB operational ceiling** against current whole-database bytes + four times actual delta bytes + 256 MiB reserve. This is not an account-setting inspection or a guarantee about future unrelated activity. See [capacity evidence](expanded-capacity-evidence.json). No capacity or billing setting changes.

The [hosted import receipt](planetscale-expanded-import.json) confirms the additive transaction committed successfully after exact staging, complete union and separate Gita comparisons. The destination retained the original schema/bootstrap markers and identical OpenArtha/outside catalogue fingerprints. Whole-database size after commit was **705,590,975 bytes** (about 673 MiB), below the operational ceiling. The original Gita checksum remains unchanged. No D1 access, Unspammed mutation or application cutover occurred.

A fresh [committed-state read-only rerun](planetscale-expanded-readonly.json) passed exact full-corpus and separate Gita exports with the same portable hashes, counts, schema, catalogue fingerprints and bootstrap markers. It performed no staging or DML. Whole-database size remained **705,713,855 bytes** during that rerun; the small difference from the earlier observation includes ordinary shared-database/background activity.

[Reconstruction from the actual hosted export](planetscale-expanded-reconstruction.json) passed all 126 revision checksums and exact original-dataset comparisons for every added edition. All eight Ramayana datasets were reparsed from their pinned originals; the seven Manas source arrays reconstructed exactly. Full Gita recovery passed **756 JSON/JSONL documents, all 16 logical SQL tables and 823 original source assets**, including current/historical translations, commentaries, metadata and review states. A separate [raw-source auditor rerun](planetscale-expanded-source-audit.json) against that reconstructed database passed **135,311 assertions**. Reconstruction uses the fields returned inside the successfully committed transaction; the subsequent read-only export independently reproduced the identical full-target checksum.

## API and verification

The expanded public release is `release_f73556effb0546f8dd7e4be56d6ca7301e44b26a69475b482931e22a7cc68d53`: **seven works, 39 current versions and 81 reading revisions**. It retains all 75 original Gita reading revisions. The previous Gita-only release remains addressable with its original ID and checksum. New reference catalogues are database-backed and ordered by declared source anchors rather than bundled into the Worker. All seven Manas source sections are explicit ordered research anchors.

The same HTTP contract serves every work: exact reference and section reads, paginated source units, mappings, related readings, previous/next, exact Unicode search, JSON/Markdown and source-specific rights metadata. Text-bearing Tanzil responses carry its exact full notice. Public handlers cannot select the private research release or its excluded works. Sections exceeding 10,000 references return a documented 422; units and references remain pageable. Response cap is 1 MiB without silent text truncation.

Hosted pre-deployment checks exposed two differences from the disposable local database. Remote TCP/TLS setup could exceed the initial five-second connection limit, so the bounded connection budget is now **15 seconds**; the **four-second SQL limit remains unchanged**. Bible reference pagination initially exceeded that SQL limit because joining the anchor array through `unnest` produced severely underestimated revision cardinalities and repeated index lookups. Filtering revisions explicitly with `ANY` and deriving the same ordered anchor index with `array_position` selected a better plan; the equivalent bounded query completed in about **1.8 seconds** on the hosted database. This changes only read SQL and connection configuration, with no schema/index/data changes. Complete local and hosted checks passed against the final implementation.

The [final hosted V3 receipt](expanded-hosted-http.json) passes **35 HTTP requests** through a temporary loopback handler using the actual PostgreSQL adapter, verified TLS, the separately pinned normal pooled endpoint (6432) and read-only repeatable-read transactions. It checks all six newly public editions' exact first units/metadata/checksums, revision metadata, references, passages, search and Tanzil notices, plus the original Gita release and private-work exclusions. Observed end-to-end latency was about **1.70 seconds median / 4.45 seconds maximum**, including connection setup and multiple statements. No production server or secret was configured. These are bounded pre-deployment functional observations, not an availability or load-test guarantee.

Preparation reconstruction checked all 126 revision checksums, all original added datasets, reparsed Valmiki/Manas originals and full Gita preservation. The independent source audit checks 135,311 raw-source assertions; its Ramayana extension adds 79,362 assertions.

The [complete independent HTTP audit](expanded-http-audit.md) passed **923,669 assertions and 4,331 successful requests**, covering every field of all **87,958 additional units**, complete ordered public/research reference catalogues, 288 passage selections, exact source slices, multilingual search, publication boundaries and rights notices. The full audit was rerun after the hosted-driven query optimization and passed again in **352.07 seconds**. A separate audit of the final handlers passed **967 assertions / 123 requests**, following first/last references in every Manas reference system across all seven kāṇḍas and checking cache/conditional responses. These full-corpus checks extend the earlier bounded excerpt fixtures.

Project verification passes 64 tests, TypeScript, ESLint, whitespace, strict JSON Schema and Redocly OpenAPI lint, and production build. The built Cloudflare Worker passes 47 contract requests and [28 expanded-edition requests](expanded-worker-http.json). Read-only rejection, sanitized 503 failures and the original cross-text adversarial fixtures also pass. All checks use non-browser tools.

The consolidated [final verification receipt](expanded-verification.json) pins the final implementation and evidence files. The local built-Worker preview is available at `http://localhost:5175/api/v3`, backed by the complete disposable local corpus and a SELECT-only role. The separate standalone audit handlers are stopped after verification. See [local setup/cleanup instructions](../../docs/api/v3/README.md#configuration-and-local-verification).

Local user review is required by `AGENTS.md` before any push or deployment. No production API secret has been configured. V1/V2 and the website retain their D1 behavior. This milestone does not certify editorial accuracy, complete every work beyond its declared scope, clear additional publication rights, or establish offsite backup/restore.
