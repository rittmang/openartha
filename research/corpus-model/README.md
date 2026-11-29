# Corpus research and historical evidence

This directory retains source reviews, structural experiments, independent validation results, safety audits and deployment receipts. These records describe the state when they were produced. Follow [the architecture](../../docs/architecture.md), [the contributor workflow](../../CONTRIBUTING.md) and [the corpus input contract](../../corpus/README.md) for current work.

- The [original storage experiment report](storage-experiment.md), Gita preservation, PostgreSQL bootstrap and expanded-import receipts establish source fidelity and the original six-table migration. The experiment report is retained byte-for-byte from its former README location.
- Bible/Quran reading-layer, witness, commentary and tafsir reports retain reviewed source boundaries and limitations. Current frozen inputs and their source locks live under `corpus/works/<work-id>/`.
- `ramayana-sources.lock.json` is the original multi-source lock for the separate, unpublished Ramayana/Manas structural experiment. It accompanies `ramayana-results.json`; the offline research replay tools still verify it. It is not a public reading input or the layout template for adding a work.
- `scale-1000/`, `backblaze-publication/` and `bible-primary-kjv/` preserve measured capacity, migration and release evidence, including checks that were explicitly authorized at the time.

Historical paths, database identities, schemas, checksums and rights statements remain as recorded. The reviewed Bensly transcription now lives at `corpus/works/bible/sources/bensly-1875-fragment.tsv`; its source lock retains the original path as provenance and pins the same exact bytes. Do not execute a historical operator or production probe solely because it appears in an old receipt.
