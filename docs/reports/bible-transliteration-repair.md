# Bible reading-aid and Psalm-title repair

Date: 2026-11-15. Scope: offline source projection and companion artifacts. No database, browser, deployment, D1 or hosted PostgreSQL operations were performed by this repair.

## Changes and verified preservation

- Corrected all **386** affected Hebrew Roman readings: **412** U+05BA consonantal-waw occurrences now retain `w`. Isaiah 53:5 has `mēʿăwōnōṯênû`; Ecclesiastes 12:13 has `miṣəwōṯāyw`. Ordinary waw+holam U+05B9 and shureq retain their existing behavior.
- Corrected all **2,280** affected Greek Roman readings. Initial rough-breathing diphthongs now place `h` before the entire pair: `Οὕτως` → `hoytōs`, `οἱ` → `hoi`. The established upsilon=`y` convention remains unchanged.
- Verified that **all 31,061 existing original objects** and **all 31,100 KJV interpretation objects** are unchanged. Every Hebrew correction only inserts the missing consonantal `w`; every Greek correction only moves `h`, preserving character counts and order after removing `h`.
- Added **1,106** separately attributed qere original/Roman verse pairs with exact source edit traces. Two further qere pairs are Psalm superscriptions, exposed in the heading artifact. Together they preserve all **1,260** qere source notes: 1,245 substitutions, nine additions and six omissions. All **1,268** existing written ketiv words remain in the primary original witnesses.

For Daniel 2:5, the written `ל/כשדי/א` and its unchanged consonantal Roman remain available. The source's separately pointed read witness `לְ/כַשְׂדָּאֵ֔/י` supplies its own Roman `ləḵaśədāʾê`. Ruth 3:12's empty qere removes the written `אם`; it does not invent a pronunciation. Every variant names its source, source reference, catchword, exact ketiv/qere replacement, source leaf range and source word IDs.

These are deterministic graphemic reading aids; the repair does not turn them into certified phonetic transcriptions or resolve all Hebrew reading traditions.

## Psalm heading companions

`corpus/reading-layers/bible-headings.json` associates **63** complete Hebrew superscriptions with the exact retained WEB heading `sourceKey` and the first following WEB verse reference. It has 63 Roman partners and the two additional qere partners at Psalms 39 and 77.

- **59** titles use complete WLC verse 1; SIL and OSHB agree that WEB verse 1 begins at WLC verse 2.
- **Four** historical titles use complete WLC verses 1–2 at Psalms 51, 52, 54 and 60. SIL starts WEB verse 1 at WLC verse 3; OSHB also associates WLC verse 2 with WEB verse 1. The artifact explicitly declares that difference and independently checks the named events in the English/Hebrew titles: Nathan/Bathsheba, Doeg, the Ziphites, and Joab.
- **53** other English superscriptions occur inside WLC verse 1. Their Hebrew prefixes have not been split without independent boundary evidence. Full WLC verse text remains in the existing verse witnesses.
- Psalm 119's **22** English alphabetic headings do not receive invented Hebrew bodies. All **138** English headings remain the responsibility of the existing base-unit reader integration.

The heading source IDs have `-heading` suffixes, preventing repeated source IDs from shadowing the ordinary Bible companions. Nothing is assigned a new numbered verse.

## Verification

Run:

```sh
python3 scripts/reading-layers/bible.py generate
python3 -m unittest discover -s scripts/reading-layers -p 'test_bible_transliteration.py' -v
```

**18 tests pass**, including independently specified Unicode/transliteration examples, source-backed qere additions/omissions/multiword replacements, exact source-word attribution, paired-witness derivation and complete Psalm-title boundaries. Generation also checks all 104 pinned inputs and all 7,939 Greek XML bodies against the publisher's independently formatted plain-text export.

Two separate Python generation processes produce identical hashes for both artifacts and the source-verification receipt. A pre-existing nondeterministic set iteration in withheld Greek mapping reasons was sorted to make serialization reproducible.

Machine-readable preservation evidence: `research/corpus-model/bible-transliteration-repair.json`. Source/input and full generation receipt: `research/corpus-model/bible-reading-layers.json`. These checks cover this repair's artifacts, not the separate additional-witness, commentary, font, renderer or database integration work.
