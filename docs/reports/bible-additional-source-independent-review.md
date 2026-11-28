# Independent review of additional Bible sources

Date: 2026-11-15. Review used pinned local raw sources and generated artifacts, without browser or database changes. Small commentary-generator scope corrections were applied and its artifact regenerated.

## Additional Greek witness

Nine independent tests pass in `scripts/reading-layers/test_bible_witnesses_independent.py`. This test parses the 27 publisher CSV files directly, without importing the additional-witness generator or its mapping implementation.

Every one of the **7,953** non-omitted WEB New Testament references has an exact Robinson–Pierpont 2018 Greek source body and a Roman aid derived from that displayed body. All pinned additional-source hashes match.

The semantic regressions specifically verify the previously missing Matthew 6:13 kingdom/power/glory doxology, Matthew 5:44 blessing/doing-good clauses and John 5:3 waiting-for-the-water clause. They also check:

- This frozen WEB edition numbers the widows saying at Matthew 23:13 and kingdom saying at 23:14. The new witness follows that source, avoiding an inappropriate substitution of another edition's numbering.
- Acts 19:40–41 and 2 Corinthians 13:12–14 are separate source verses, with no combined-verse duplication.
- Romans' doxology remains at 14:24–26; the retained omitted 16:25 record is not silently filled.
- First John 5:7 has the Byzantine reading without the Johannine Comma; KJV additions are not copied into its Greek.
- Five actual WEB New Testament omission records remain unfilled: Luke 17:36, Acts 8:37, Acts 15:34, Acts 24:7 and Romans 16:25.

Twelve additional independent tests in `scripts/reading-layers/test_bible_lxx_independent.py` cover **5,582 Greek pairs across all seventeen additional Greek books**. This test parses both raw Greek and English Brenton USFX separately, without importing the witness generator. Every projected original body matches its exact publisher character ranges; every Roman aid comes from the displayed body. No source ranges overlap. Every non-whitespace character in every used source body is assigned exactly once. The sole excluded body suffix is the displaced Sirach health section heading, retained visibly in the source note for Sirach 30:14.

Expanded semantic review found and repaired **59 neighbouring clause-boundary shifts**, plus Sirach 20:2's second clause at omitted publisher marker 20:3 and Baruch 4:17–20's displaced whole clauses. These corrections affect **119 target readings**. The English Brenton bridge alone had hidden many defects because its English verse boundaries agree with WEB while the Greek archive cuts the clause earlier or later. Independent peer review checked the Greek/WEB clause meaning; literal semantic regression checks now cover every additional book. The machine-readable receipt and exact reviewed split anchors are in `research/corpus-model/bible-lxx-independent-review.json`.

Examples include Judith 1:1's Medes/Ecbatana clause formerly at the start of Greek 1:2; Wisdom 18:16's sharp-sword clause formerly at the end of Greek 18:15; Tobit 7:1's arrival at Ecbatana formerly at the end of Greek 6:17; Sirach 39:1's law-meditation clause formerly at the end of Greek 38:34; and 4 Maccabees 6:27's “You know, O God” formerly in Greek 6:26. Existing Esther additions, Tobit lettered markers, Sirach transposed chapters and the Daniel song mapping remain covered by exact non-overlapping source ranges.

Actual source differences remain explicit. The selected Greek archive lacks several phrases present in WEB, including most of 1 Esdras 8:18, Tobit 6:16's fish-organ clause, and Manasseh 1:9's sands-of-the-sea comparison. Those phrases are disclosed as absent from the selected witness and are never reconstructed or back-translated. Psalm 151's publisher superscription and nine embedded Sirach section headings are retained and labelled as source title material. The Greek speech at 4 Maccabees 11:12 retains its embedded parenthetical “he said,” while WEB puts that reporting verb in verse 11.

These checks establish exact source conservation and reviewed semantic boundaries. They do **not** certify that every word of separate Greek and WEB editions is identical, or make a claim to have recovered lost originals.

## Matthew Henry commentary

Six independent tests pass in `scripts/reading-layers/test_bible_commentary_independent.py`. This test decompresses the pinned SWORD ZIP directly, resolves every source group by its block/start/length, checks that every group exists in the original verse-index bytes, and compares every XML text/tail sequence against the rendered plain text modulo declared whitespace normalization.

All **4,047** source passages preserve their exact raw OSIS body and matching body hash. No source words or punctuation are lost or reordered. All **3,928** explicit prose verse-range headings now match the claimed source range. **119** chapter overviews are explicitly labelled as shared chapter commentary, including Amos 1, rather than presented as distinct verse-specific interpretations.

Independent comparison of the prose headings and binary index found two defects in the source index:

| Passage | Binary index association | Source's explicit prose heading | Imported commentary scope |
| --- | --- | --- | --- |
| 1 Samuel 25 | 32–44 | Verses 32–39 | 32–39 |
| Psalm 95 | 1–11 | Verses 1–7 | 1–7 |

The generator now retains the original index association in `sourceIndexRange` while using the explicit source heading in `sourceRange`. It removes **nine false relations** to verses not covered by the passage. Corrected coverage is **30,995** references, from 4,047 shared passages. Raw source evidence remains attached; no commentary is invented to fill the gaps.

The generation code independently verifies **1,255** source book/chapter OSIS headers against the KJV index. The commentary remains a historical Protestant interpretation of the 66-book collection; it makes no claim to cover WEB's eighteen additional books or represent other traditions.

Run the independent Bible reviews:

```sh
python3 -m unittest discover -s scripts/reading-layers -p 'test_bible_*.py' -v
```
