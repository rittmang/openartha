# Second independent Septuagint boundary review

Date: 2026-11-15. Review used pinned local raw source XML, the frozen WEB verse bodies, and the final additional-witness artifact. No browser or database mutations.

Final reviewed artifact SHA-256: `1d1c05a43a0940fa84fb89c01d732cc1949cc0a3a97a024050ac5fa5127f6e18`.

All **59** newly corrected adjacent Greek boundary shifts were read independently against the publisher Greek and corresponding frozen WEB clauses. The exact moved clauses match their target scope, including the cross-chapter **Tobit 6:17 → 7:1** arrival in Ecbatana and **Sirach 38:34 → 39:1** meditation on the law. Prayer of Manasseh's repentance, confession and forgiveness clauses, Baruch 4:17–20's four-way redistribution, and Sirach 20:2's joined source 2–3 all follow the actual WEB passage boundaries.

The final two repairs were separately checked: Tobit 1:16 receives “my bread to the hungry” from the start of Greek 1:17, while 1:17 begins “garments to the naked”; 1 Esdras 1:13 receives “brought them to all the people” from the end of Greek 1:12. No neighbouring full Greek verse is copied into both entries.

In **4 Maccabees 11:11–12**, the Greek reporting verb *ἔλεγεν* (“he said”) occurs parenthetically inside the opening quotation, while WEB places it at the end of verse 11. The implementation preserves the Greek's source order and explicitly explains this small syntactic placement difference in the verse 12 note.

A separate raw-XML reparse verified **all 5,582** additional Greek reading bodies against their declared exact source character ranges and source text hashes. Every used non-whitespace source character is assigned exactly once, with **zero overlaps**. The only unused part of a used source verse is the deliberately excluded *ΠΕΡΙ ʼΥΓΙΕΙΑΣ.* section heading at Sirach 30:13b. Thus the boundary repairs conserve the acquired source text without assigning duplicate neighbouring clauses.

The final independent Septuagint test file passes **12 tests**, including all-body source/Roman comparison, all seventeen book inventories, semantic sentinels and global source-character conservation:

```sh
python3 -m unittest discover -s scripts/reading-layers -p test_bible_lxx_independent.py -v
```

The machine-readable second-review receipt is `research/corpus-model/bible-lxx-boundary-second-review.json`. This review certifies the described source-range and boundary checks; it does not claim professional linguistic certification of all books or word-for-word identity between separate Greek and WEB editions. Genuine edition variants and included source title material remain explicitly attributed.
