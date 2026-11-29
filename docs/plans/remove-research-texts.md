# Remove standalone Hebrew Bible and Aṣṭāvakragītā

Current disposition — November 28, 2026: The scoped removals and resulting website/API release were subsequently deployed. The original local-review handoff below is historical; the removed works remain excluded. See [current architecture](../architecture.md) and [the cleanup deployment](repository-cleanup.md#publication).

Status: complete locally and in hosted storage, 2026-11-15. Website/API code is locally verified and awaits user review before any push or deployment.

The user explicitly requested removing both entries, then clarified that their stored data and sources must also be deleted. This supersedes the earlier preservation decision for these two works. Scope is the standalone `hebrew-bible` / `hebrew-oshb-ruth` dataset and `ashtavakragita` / `ashtavakragita-sarit`, including their companion revisions, local source copies and packaged database copies, and their rows in the hosted OpenArtha schema.

The retained Bible still includes Ruth and its Hebrew witness as part of the selected Bible edition; its shared OSHB/WLC source cache must remain. Preserve all other works, their data, Unspammed schemas/records, old D1 and billing settings. Do not back up or archive the removed text. Keep only deletion evidence (IDs/counts/fingerprints), without removed source bodies.

No browser. No push or deployment before user local review under `AGENTS.md`. Explicit deletion authorization covers the scoped hosted database operation, not unrelated data or schema changes.

## Work

- [x] Inventory exclusive and shared files, local database copies, release/fixture dependencies and hosted destination identity.
- [x] Prepare a guarded transactional deletion and rehearse row preservation/rollback and exact removal locally.
- [x] Remove exclusive content/source files and purge mixed local corpus packages/databases; update acquisition/preparation and release/reader verification so removed works cannot reappear.
- [x] Delete the two works from hosted `openartha` tables with verified TLS and destination pinning, preserving unrelated data and all retained corpus rows.
- [x] Regenerate the active API release, reading-layer manifest and navigation; run project/API/HTTP checks and refresh the local preview.
- [x] Record counts, preservation evidence, limitations and local review handoff.

## Decisions

- Removing a library item alone is insufficient: the user explicitly revoked storage preservation for these two works.
- Shared Bible witness data is retained because deleting it would also remove authorized content from the Bible. Exclusive Ruth source copies and standalone dataset records are removed.
- Historical verification metadata may record that the datasets once existed; content-bearing snapshots and source assets must be purged rather than preserved as rollback copies.

## Local removal evidence

- Local PostgreSQL: deleted 2 works, 9 revisions, 1,706 units, 2,033 references, 2,034 realizations and 1,281 relations; all retained row hashes matched through rollback rehearsal, deletion and committed-state readback. Receipts: `research/corpus-model/local-work-removal*.json`.
- Purged six mixed SQLite snapshots with transactional retained-row SHA-256 equality, `secure_delete`, integrity checks and vacuum; removed obsolete content exports, source archives and stopped disposable clusters. Metadata-only evidence: `work/corpus-model/removal.json`.
- Removed exclusive XML, scan/OCR, English transcription and companion source files; retained the Bible WLC/OSHB cache including Ruth. Rebuilt source archive contains only retained assets.
- Regenerated expanded union has 8 works, 124 source revisions, 167,162 units, 158,282 references, 334,306 realizations and 79,352 relations. Gita baseline and every retained row remain unchanged. Local reading companions add 10 Bible/Quran revisions.
- Physical secure erasure of provider-managed WAL/backups is outside the application deletion operation. No new backup or content archive of the removed works was made.

## Hosted removal evidence

- Direct endpoint target pin matched the previously authorized PlanetScale database; client connection used TLS 1.3 with `verify-full` certificate/hostname verification. PlanetScale terminates client TLS at its proxy, so backend `pg_stat_ssl` is recorded separately.
- Read-only discovery, rolled-back rehearsal, committed removal and fresh read-only reconciliation all passed. Exact hosted deletion: 2 works, 2 base revisions, 472 units, 2,033 references, 2,034 realizations and 47 relations (4,590 rows). Reading companions for the removed works had been local-only.
- All 739,234 retained rows matched by deterministic complete-row SHA-256. Aggregate retained fingerprint: `f2f5c29f377c40053e82e579277c571d8f03a07acda63d0276e569ef1ec83179`. Every removed closure count is zero after commit. Own/outside catalog fingerprints remain identical.
- Receipts: `research/corpus-model/hosted-work-removal{,-discovery,-rehearsal,-readback}.json`. No Unspammed writes, old D1 access, schema/role/billing changes or removed-body exports.

## Publication and final verification

- Website reading library: Gita, Bible, Quran. Both removed routes return 404. Bible Ruth and its Hebrew/Roman/KJV layers remain.
- Current public API: five works (Gita, Bible, Quran, Iliad, Aeneid), 79 revisions; release `release_9d563cafda69cc40c094a17f7ff5665522266d3edc669748af4b2852f267b752`. Epics remain API structural fixtures, excluded from the website as previously requested. Local research projection has 8 works/89 revisions.
- Current companions: `reading-layers-0a3cb5a7a3bc79846653a35b`, 10 Bible/Quran revisions, 115,759 units/relations. Retained Bible/Quran companion documents were not rewritten.
- Passed: 72 project tests, TypeScript, ESLint, production build; deterministic Bible/Quran/diverse import checks; independent raw-source audit and portable/SQLite preservation audit; V3 HTTP contract (47 requests).
- Layered reader HTTP: 233,178 assertions/75 requests, 20 detail pages, 660 chapter readings, 47 Gita cards. Discovery HTTP: 3,630 assertions/149 requests and all 1,505 retained section links. Removal API checks: 22 requests including both removed work 404s in default/current/old Gita releases, plus retained Bible Ruth/Quran/Gita passage reads. Receipts: `research/corpus-model/removed-works-{reader,discovery,api}-verification.json`.
- Stable local preview: `http://localhost:5175`. No browser checks, push or deployment performed. Local review examples: `/texts`, `/bible/GEN/1`, `/bible/RUT/1/1`, `/quran/1`, `/gita/1/1`.

Independent final audit passed: `research/corpus-model/work-removal-audit.json`. It recomputed all surviving SQLite and local PostgreSQL fingerprints, scanned regenerated portable copies, validated release/package checksums and verified agreement of all hosted receipts. No remaining blockers.
