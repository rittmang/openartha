# Corpus repository contract

PostgreSQL is authoritative. These files are frozen import/provenance inputs and small release catalogues, not the website's datastore. See [the architecture](../docs/architecture.md) and [adding a text](../CONTRIBUTING.md).

```text
corpus/
  works/<work-id>/
    manifest.json     # same versioned inventory for every work
    records/          # reviewed, normalized import snapshots (JSON/JSONL)
    sources/          # source locks, rights, original bytes and alignment evidence
  catalogs/           # small runtime projections: navigation, editions, releases
  publication/
    active.json       # immutable B2 publication pins
  archives/           # checksums/locations for historical downloads and replay
```

Gita, Bible and Quran use this structure. A translation, commentary or recovered witness belongs to its work; it does not create another top-level corpus folder. The common manifest declares `schemaVersion`, `workId`, `title`, `authority`, `description`, `readingCompanions` and a complete input inventory (`path`, `role`, byte count and SHA-256). Paths are relative to that work. `readingCompanions` lists the records accepted by the shared companion importer; it is empty for Gita's preserved compatibility input.

Source payloads retain their original import contracts and review states. A Gita verse export and a multi-verse tafsir group need different source adapters. They become the same six-table model in PostgreSQL, with exact text, references, realizations and relations. A uniform folder contract does not flatten their textual differences.

`pnpm corpus:index-inputs` refreshes an inventory **after** a reviewed source change. `pnpm corpus:validate` refuses unlisted files, altered bytes, mismatched work identities and unexpected directories. Runtime code imports `catalogs/` and `publication/` only; tests enforce that it cannot import `works/`, archives or scratch output. Corrections go through the master import/review workflow, followed by a new publication; editing a frozen JSON file alone cannot change the website.

Generated search/TEI output lives in ignored `work/derived/`. Publication JSON/HTML and historical download bodies live in B2, with optional local copies under ignored `work/`. `public/` contains application assets, fonts, rights and API specifications; it contains no corpus download bodies.

`pnpm repository:validate` resolves runtime import paths, checks maintained documentation links, rejects misplaced tools/downloads and limits each runtime catalogue to 1 MiB with no text bodies. Two immutable API releases retain their original Gita reference inventories for compatibility; new works must use database-backed reference systems. Required license notices remain metadata.

The archive index pins the existing Gita downloads to their immutable B2 release. `pnpm corpus:restore-downloads` restores and checks those bytes into `work/archives/gita-downloads/` for offline audits or publication. Public `/data/...` URLs are unchanged. The historical Gita preservation index retains old file names as **database identities** and maps retained records to their current locations; those strings are not instructions to recreate old folders in the repository.
