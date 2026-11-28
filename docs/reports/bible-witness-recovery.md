# Recovery of the final non-omitted Bible witness gaps

Date: 2026-11-15. Source acquisition, local source-image review and offline artifact verification only. No browser use, database writes or deployment.

`corpus/reading-layers/bible-witness-recovery.json` supplies **71** explicitly attributed surviving Latin original/Roman pairs. Latin already uses Roman characters, so its Roman layer retains the same text rather than inventing a pronunciation. These records do not claim that a lost Hebrew or Greek original has been recovered.

## Restored IV Esdras fragment

Robert Lubbock Bensly, *The missing fragment of the Latin translation of the fourth book of Ezra* (Cambridge University Press, 1875), printed pages **55–73**, publishes the complete passage now numbered **WEB 2 Esdras 7:36–105**. The historical edition is public domain. The University of Toronto scan is archived at [Internet Archive, `missingfragmento00bensuoft`](https://archive.org/details/missingfragmento00bensuoft).

All **19** printed-page images were inspected locally, and all **70** verse bodies transcribed from their main text. Discovery OCR is retained and pinned but is too corrupt to import as trusted Latin. The source's marginal verse numerals frequently occur at the beginning of a line whose first words still belong to the previous verse; each actual clause boundary was checked against the source sentence and corresponding WEB passage.

The source transcription is retained in `research/corpus-model/sources/bensly-1875-fragment.tsv`. The generator removes only page/line wrapping and typographic line-break hyphens, excluding apparatus and English notes from verse bodies. Historical spellings, editorial square brackets and critical daggers remain. Bensly's printed superscript `(rr)` above *honoribus* at 7:87 is expanded to *horroribus†*, as explicitly confirmed by his apparatus; the pre-correction form, correction and source page remain in the reading metadata.

This is a separate Latin transmitted edition. Real differences from WEB are explained rather than filled with back-translated Latin, including the closing phrase at 7:80, repeated seven-day wording at 7:101, and the additional clause at 7:105. The older Clementine IV Esdras witness remains preserved separately; its source 7:36 resumes at WEB 7:106.

## Nehemiah 7:68

The selected WLC Hebrew and Brenton Greek witnesses omit the horses-and-mules clause at this location. The Clementine Vulgate's **II Esdras 7:68** genuinely preserves it:

> Equi eorum, septingenti triginta sex : muli eorum, ducenti quadraginta quinque :

The source's *II Esdras* means **Nehemiah**, distinct from Latin *IV Esdras*, which WEB calls **2 Esdras**. The Latin explicitly describes **736 horses and 245 mules**, matching WEB Nehemiah 7:68. No Hebrew is copied from the parallel in Ezra, and the following camels-and-donkeys verse is not substituted.

The pinned source is [Latin Wikisource revision 146839](https://la.wikisource.org/w/index.php?title=Vulgata_Clementina/Liber_II_Esdrae&oldid=146839), dated 2 March 2021. The historical Latin is public domain; Wikisource transcription attribution and CC BY-SA terms are retained. The original-language slot explicitly labels the surviving witness as Latin rather than claiming a Hebrew source body.

## Verification

`scripts/reading-layers/bible-witness-recovery.lock.json` pins **23** acquired inputs (19 printed-page images, three discovery/page-index artifacts, one Wikisource API revision) and the reviewed transcription. Generation is offline and verifies every pinned input, exact target inventory, pairing, non-empty unique bodies, explicit source ranges and semantic boundary sentinels. It fails if the reviewed transcription changes without explicit repinning.

```sh
python3 scripts/reading-layers/bible_witness_recovery.py acquire
python3 scripts/reading-layers/bible_witness_recovery.py generate
```

Local combination with the base and additional witnesses yielded **37,624 of 37,654** canonical references with original/Roman witnesses. The remaining **30** are all explicit WEB omission records (25 Sirach entries and five New Testament entries), not unacquired content. This inventory does not assert exact word-for-word identity between independently transmitted editions, or blanket linguistic certification. Independent source-scan spot review was requested separately.

Independent integration review subsequently inspected all 19 pinned printed-page images against all 70 restored verse bodies, including page-break boundaries and editorial marks. No transcription or clause-boundary mismatch was found. Receipt: `research/corpus-model/bensly-independent-review.json`. No browser was used.
