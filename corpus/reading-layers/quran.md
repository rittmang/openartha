# Quran reading layers

`quran.json` adds separately attributed reading aids to all **6,236 numbered ayahs** in the existing Hafs/Kufan Quran reader. The original Tanzil Arabic stays in its existing revision and is never copied, normalized or modified by this generator.

The artifact contains:

- 6,236 Roman readings from Risan Bagja's `quran-json`, English transliteration with diacritics. The publisher labels these **machine-generated and not yet reviewed by a qualified reader**. They are reading aids, not verified recitation or a pronunciation guarantee. These readings retain CC BY-SA 4.0 attribution and terms.
- 6,236 English translations from **Noor International Center**, QuranEnc source key `english_saheeh`, XML version **v1.1.2-xml.1**. The attribution follows QuranEnc's published English catalog; the legacy source key alone must not be presented as a different translator's identity.
- 6,236 parallel English translations from **Rowwad Translation Center**, QuranEnc source key `english_rwwad`, XML version **v1.0.21-xml.1**.
- 1,613 Noor and 2,216 Rowwad **note-bearing ayah blocks**, reproduced intact. A block may contain several numbered notes. These are the translators' annotations, not a separately sourced tafsir edition. They appear as commentary entries with explicit “Translator notes” source titles.
- 112 **unnumbered chapter openings** now have separately attributed Roman, primary English, parallel English, and relevant note blocks. These witnesses reuse the basmala wording at numbered 1:1 verbatim. Arabic remains only in the existing Tanzil paratext units; the companions identify their exact source keys. Surah 1 keeps its numbered basmala and surah 9 has no opening. Tanzil's initial ba shadda at the openings of 95 and 97 is retained, with an explicit witness note.

The separate `quran-tafsir.json` companion adds **Tazkirul Quran**, an independent published commentary by Maulana Wahiduddin Khan, translated into English by Prof. Farida Khanam. See [the source and rights account](quran-tafsir.md). Its commentary groups have explicit source-provided ayah mappings and are stored once per passage.

The QuranEnc translation and note sources each retain their original XML transcript metadata, version, update URL, attribution and seven republication terms. Do not strip note markers or silently edit wording. Source versions must be checked for updates before publication; any changed input requires review and an explicit new checksum. No separate external notification or publication is performed by the generator.

## Reproduction

Run from the repository root:

```sh
python3 scripts/reading-layers/quran.py
python3 scripts/reading-layers/quran.py --check
```

Both commands are offline. They require the frozen inputs in `work/reading-layers/quran/` and the existing Arabic snapshot at `work/corpus-model/sources/abrahamic/quran-uthmani.xml`. All input URLs and SHA-256 values are pinned in the generator. `--fetch` downloads missing reading-layer inputs with `curl` and refuses any checksum change. It never downloads, changes or imports Arabic and never accesses a database. The source hosts serve changing URLs, so retain the local pinned snapshots; do not automatically accept newer bytes.

Verification checks every source's 114 chapters against an independent 6,236-ayah count table, all reference keys against the existing Arabic source, all 112 **unnumbered** opening basmala boundaries, explicit no-offset examples (1:1, 2:1, 9:1, 27:30, 114:6), and all 22,537 added source strings against their originals. Raw XML CDATA comparison also checks that parsing leaves translation and note text unchanged. No unnumbered basmala is inserted into the numbered reading layers.

The `openings` object is keyed by chapter number, with `sourceKey`, `referencePath` (the existing first-ayah anchor), `context: "chapter-opening"`, and `isUnnumbered: true`. Its Roman/English entries retain their own `sourceId`, and `reusedFromReference` records 1:1. The first-ayah anchor is a relation target for paratext; it does not make the opening another realization of that numbered ayah. Chapter pages render it separately, while detail pages and search exclude opening companions from numbered verse layers.

This verifies numbering, attribution and exact preservation. It does not claim a new scholarly review of either translation, the annotations or the machine-generated Roman reading aid.
