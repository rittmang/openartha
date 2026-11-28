# Tazkirul Quran commentary companion

`quran-tafsir.json` adds an **independent published tafsir**, Tazkirul Quran by **Maulana Wahiduddin Khan**, translated into English by **Prof. Farida Khanam**. It is a separate commentary source, alongside the existing Noor and Rowwad translations and their translator notes. It does not replace or relabel those notes.

Goodword Books' publisher edition identifies the work as *Quran Commentary: English Translation, Commentary and Parallel Arabic Text*, first published 2011, reprinted 2024, ISBN **978-81-7898-746-0**. Its copyright page states:

> This translation and commentary of the Quran is copyright free

That explicit publisher grant appears on **PDF page 5** of the [publisher-hosted edition](https://www.cpsglobal.org/sites/default/files/2025-01/Quran-Commentary.pdf), linked from CPS Global's own website. The preceding PDF page identifies the author and English translator. The full PDF bytes are pinned in `scripts/reading-layers/quran-tafsir-sources.lock.json`; its grant, edition, publisher, authorship and ISBN are retained in the companion source metadata. Rights are grounded in this primary publisher statement, independently of API availability or a scraper repository's software licence.

## Digital transcript and group mappings

The digital transcript comes directly from **Quran.com's API resource 817**, slug `tazkirul-quran-en`. All 114 chapter responses and each unique commentary group's response are separately pinned by URL and SHA-256. The source HTML is retained intact in every group's `interpretation.sourceHtml`. The displayed plaintext decodes HTML entities and preserves paragraph boundaries; it trims paragraph-edge whitespace without rewriting wording. Source HTML is data, not executable reader markup.

Commentary often explains several ayahs together. A group such as **1:2–1:7** is stored once and explicitly linked to each of those references. Equal-looking text at unrelated references does not merge groups. No commentary is invented for a short ayah or copied from an adjacent unrelated passage.

An important API limit is accounted for: a grouped response's `verses` object lists **at most ten** references, even when its requested ayah comes later in a longer group. The importer detects references omitted by that list, requests each one through its own `/by_ayah/{reference}` endpoint, and verifies that the returned exact HTML and initial reference map match one existing group. Only then does it add that explicit reference-to-group mapping. It also requires complete, non-overlapping coverage, valid existing references, contiguous ranges, and chapter/group body equality.

The publisher PDF and API are distinct digital witnesses. Sample comparison confirms that these are the same commentary, but the PDF reprint contains some wording and layout differences. For example, the API's opening commentary says “constitute a supplication” where the 2024 PDF says “constitutes a supplication”. The API text remains unchanged and attributable to that transcript. Verification does **not** claim byte or word equality between the entire 1,794-page PDF and the API corpus.

## Reproduction

From the repository root:

```sh
python3 scripts/reading-layers/quran-tafsir.py
python3 scripts/reading-layers/quran-tafsir.py --check
```

Both commands are offline. Raw API/PDF inputs live under `work/reading-layers/quran/tafsir/`, and every input must match its pinned checksum. `--fetch` retrieves only those pinned inputs and rejects changed upstream bytes. `--acquire` is a one-time explicit snapshot-creation operation and refuses to overwrite an existing lock. The generator accesses neither a browser nor a database.

The output uses the existing companion contract with `work: "quran"`, one source, no new numbered `readings`, and `groups` containing `id`, `label`, `paths`, and an attributed `interpretation`. The package builder stores one unit per commentary group and creates separate relations to all existing reference targets. No Quran Arabic, Roman aid, English translation, translator note, or ayah reference is mutated.
