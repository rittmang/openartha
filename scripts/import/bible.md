# Bible reading companions

Current reader preference: KJV (1769) is primary where already imported; WEB remains the immutable reference edition, a comparison translation and the explicitly labelled fallback. The generation coverage below records the initial import, before later witness repairs; see the maintained [reader plan](../../docs/plans/layered-reading-pages.md) for the current state.

The generator adds traceable reading layers to the frozen 84-book World English Bible edition. It does not replace WEB, modify PostgreSQL, change a release or perform network requests while generating artifacts.

```sh
python3 scripts/import/bible.py acquire
python3 scripts/import/bible.py generate
```

Acquisition only accepts the 104 exact hashes in [bible-sources.lock.json](../../corpus/works/bible/sources/bible-sources.lock.json). Generation is offline and requires the frozen Bible records at `work/corpus-postgres/expanded/union.sqlite`. It writes `corpus/works/bible/records/bible.json` and the receipt at `research/corpus-model/bible-reading-layers.json`.

## Coverage

| Companion | References | Original + Roman | English | Additional translation |
| --- | ---: | ---: | --- | ---: |
| Bible | 37,654 | 31,061 | Existing WEB remains the main English layer | 31,100 KJV readings |

The Bible originals comprise 23,127 Hebrew/Aramaic readings (267 wholly Aramaic) and 7,934 SBLGNT Greek readings. Hebrew/Aramaic companions include 1,961 explicitly renumbered references. Every original has a corresponding Roman aid; no text is manufactured to fill gaps.

The 6,593 Bible references without a displayed original include the books absent from the source witnesses, omitted readings, and verse boundaries that cannot safely be equated. There are 23 expressly withheld mapping references:

- Numbers 26:1.
- 1 Kings 18:33–34, 20:2–3, 22:21–22, 22:43.
- Nehemiah 7:68–69.
- Psalm 13:5–6, 51:1, 52:1, 54:1, 60:1.
- Isaiah 63:19, 64:1.
- Acts 19:40–41.
- 2 Corinthians 13:12–14.

The source SBLGNT exports omit some readings that WEB includes, including the Romans doxology printed at WEB 14:24–26. These remain explicit gaps. The current witnesses do not supply the deuterocanonical originals. No new commentary is claimed; KJV is a translation comparison.

## Source identity and rights

- OSHB/WLC: all 39 books and `VerseMap.xml` at `openscriptures/morphhb` commit `db6c5c9b46b8f39346f10915ddb1a70dcd429901`. WLC text is public domain; Open Scriptures annotations are CC BY 4.0 with attribution. The displayed ketiv text retains source pointing, cantillation, morpheme slashes and section markers. The Bible's Ruth source remains part of this full 39-book witness. Qere notes are not substituted into the ketiv base text.
- SBL Greek New Testament: 27 XML books, corresponding 27 publisher text exports, README and license from `LogosBible/SBLGNT` commit `d7f35adca9ec410e1d1499c63b4dd989d76c8d4d`. Michael W. Holmes, general editor; copyright 2010 Society of Biblical Literature and Logos Bible Software; CC BY 4.0, as explicitly declared in the publisher's updated README and license. It is a separate critical witness, not a claim to be the exact source of WEB. Greek accents, punctuation and apparatus markers are retained. XML words are separated by declared spaces; source prefix/suffix characters remain unchanged. Both publisher formats independently agree on every one of the 7,939 Greek verse bodies after whitespace removal.
- KJV: the 1769 JSON and its rights README from `scrollmapper/bible_databases` commit `59b18c5af5845728c275d5b7178ad0d024172b1f`. The distributor declares GPL without naming a version; this is preserved verbatim in source metadata. The Authorized Version has jurisdiction-specific rights including Crown rights in the United Kingdom. KJV is an independent translation witness, not a translation of the exact displayed OSHB/SBLGNT readings.
- SIL: Original and English versification tables and MIT license from `sillsdev/libpalaso` commit `3a323161eaf996463ddec628d40163df6a5577a9`. These map English references to BHS/Masoretic numbering; explicit OSHB mappings independently check the proposed associations. Multiple, partial, conflicting and overlapping mappings are withheld.
- WEB: existing pinned public-domain source and its existing provenance; the Bible retains its exact already-imported whole-verse English bodies.

The earlier acquired Byzantine source is excluded from the pinned input manifest and artifacts because the distributor declares a noncommercial license. No Byzantine content is published by this generator.

## Roman reading aids and verification

Roman layers are deterministic graphemic transliterations labelled as machine generated and pending human review. They are not phonetic pronunciation or recitation guides. Hebrew cantillation and morpheme delimiters are omitted only in the derived aid; written vowels and consonants are mapped without inventing silent-sheva rules or a divine-name pronunciation. `YHWH` remains `YHWH`. Greek rough breathing and iota subscript are represented, while accents are omitted in the derived aid.

Generation checks every input hash, every generated original and KJV body, every Roman derivation, all source IDs, the full Bible canonical reference set, including Ruth, and independent publisher Greek text exports. Regression sentinels cover Genesis 31/32, Psalm headings, Joel chapter shifts, partial/combined verses, Aramaic language labels and missing deuterocanonical originals. These are machine integrity and alignment checks, not human linguistic review.
