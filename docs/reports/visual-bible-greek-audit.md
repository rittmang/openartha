# Independent Bible Greek and deuterocanonical reading audit

Status: **material content gaps found; Gita-equivalent completeness is not achieved.** Audited the local preview at `http://localhost:5175` on 2026-11-15. No application code, corpus data, database records or imports were changed by this audit.

## Method and limits

The user expressly requested independent browser inspection, overriding the repository's usual no-browser rule for this audit. I used an isolated T3 preview tab for actual navigation, rendered DOM, layout and text inspection. `preview_snapshot(includeImage:true,save:true)` repeatedly returned **“Preview automation snapshot timed out after 15000ms.”** After this repeated failure, screenshots were captured in isolated headless Google Chrome profiles and actually inspected with `view_image`. Human browser profiles and other agents' tabs were not used. My T3 tab was closed at completion.

Desktop screenshots use 1440 × 2400. Mobile screenshots were corrected using Chrome DevTools device metrics at a **real CSS viewport of 390 × 2400**, because a Chrome CLI window-size-only capture cropped its larger minimum layout viewport. For all four corrected mobile captures `innerWidth`, body width and document width were 390. T3's independently emulated 390px viewport also showed no horizontal overflow for Matthew 6:13. These are viewport screenshots, not complete captures of the long commentary pages. Browser inspection and source/body comparison were supplemented by a full artifact coverage count; passing hashes alone were not treated as evidence of semantic completeness.

Browser detail samples: John 1:1; Matthew 6:9, 6:13, 5:44, 17:21, 18:11; Mark 7:16, 9:44, 16:9; John 7:53, 8:1, 8:11, 5:3, 5:4; Acts 8:37, 19:40, 24:6, 24:7, 24:8; 1 John 5:7; Romans 14:24; 2 Corinthians 13:14; Tobit 1:1; Sirach 1:1; Wisdom 1:1. Gita 1:1 was the baseline. Browser chapter samples: John 1, Matthew 17 and Sirach 1, plus Gita 1 as baseline.

Saved evidence:

- [Browser text and layout observations](/Users/ritomgupta/Desktop/Others/openartha/work/visual-audit/bible-greek-browser.json).
- [Full New Testament coverage and omitted-reference inventory](/Users/ritomgupta/Desktop/Others/openartha/work/visual-audit/bible-greek-coverage.json).
- [Screenshot inventory with corrected mobile viewport and file sizes](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/visual-browser/greek-screenshot-manifest.json).

## Findings

### 1. All 6,551 references outside the 66-book Protestant collection lack original and Roman text

Severity: **high**, directly contradicting the desired consistent reading experience.

On `/bible/TOB/1/1`, `/bible/SIR/1/1` and `/bible/WIS/1/1`, original and Roman sections contain unavailable notices while the English body is present. Tobit 1:1's comparison section consists solely of the same WEB English body already displayed above. Sirach's chapter cards repeatedly show two unavailable notices before the English.

This is not a display truncation or a local-loading failure: there is no original/Roman pair in the artifact for **any** of the 6,551 references outside the 66-book collection. The imported source inventory supplies Hebrew/Aramaic for the 39-book Hebrew collection and SBLGNT Greek for the 27 New Testament books; it supplies no deuterocanonical originals. Rebuilding or reimporting the current companion artifact cannot fill these gaps.

An appropriate additional textual witness, its rights and its reference mapping are needed. Greek would be a relevant complete witness for many of these books, but it must be identified as the particular witness, not invented or asserted to be a uniquely recoverable original language for every book.

### 2. Twenty-four New Testament references lack original and Roman text

Severity: **high for the requested completeness**, with several deliberate textual-edition exceptions.

Matthew 17:21, Matthew 18:11 and Mark 7:16 visibly have WEB English bodies but no Greek/Roman body. Matthew 17:21 eventually explains “NU omits verse 21” in its source notes, below the duplicated WEB and KJV comparisons. The original section itself has the generic “not imported” message. That message does not distinguish an absent reading in the chosen critical witness from an alignment problem or an unacquired source.

Acts 8:37 and Acts 24:7 are marked omitted in WEB itself, so their missing main English body is an edition property, not a dropped import. Acts 8:37 retains its KJV reading and a WEB note describing the Textus Receptus addition. It should not be silently filled with another edition's words under the WEB label.

All 24 original/Roman gaps are:

`MAT/17/21`, `MAT/18/11`, `MAT/23/14`; `MRK/7/16`, `MRK/9/44`, `MRK/9/46`, `MRK/11/26`, `MRK/15/28`; `LUK/17/36`, `LUK/23/17`; `JHN/5/4`; `ACT/8/37`, `ACT/15/34`, `ACT/19/40`, `ACT/19/41`, `ACT/24/7`, `ACT/28/29`; `ROM/14/24`, `ROM/14/25`, `ROM/14/26`, `ROM/16/25`; `2CO/13/12`, `2CO/13/13`, `2CO/13/14`.

Five of these (Acts 19:40–41 and 2 Corinthians 13:12–14) are explicitly withheld because the Greek export and WEB have combined or shifted verse boundaries. The source has text, but the current one-whole-verse-to-one-whole-verse policy cannot express the association safely. This needs a reviewed span mapping, not copying a combined verse into each component verse. Romans' doxology also needs edition-aware reference treatment. The generator's relevant decision is at [bible.py:371](/Users/ritomgupta/Desktop/Others/openartha/scripts/reading-layers/bible.py:371) and [bible.py:393](/Users/ritomgupta/Desktop/Others/openartha/scripts/reading-layers/bible.py:393).

### 3. Populated Greek/Roman layers can still be shorter than the English because they are different witnesses

Severity: **high for a reader expecting one matched original → Roman → translation**.

On `/bible/MAT/6/13`, Greek and Roman finish at the equivalent of “deliver us from the evil one.” WEB continues “For yours is the Kingdom, the power, and the glory forever. Amen.” The Greek is not clipped: the pinned SBLGNT source itself lacks that doxology here. Likewise:

| Page | WEB words with no counterpart in the displayed SBLGNT body |
| --- | --- |
| Matthew 5:44 | “bless those who curse you, do good to those who hate you” |
| John 5:3 | “waiting for the moving of the water” |

The separate-witness notice below the Greek/Roman text is truthful and useful. It does not make the three primary blocks a source-matched reading. A reviewer can easily mistake these shorter bodies for incomplete imports, particularly on chapter cards where the per-verse notice is absent. Source edition selection and textual variants need to be visible at the point of reading.

Mark 16:9 and John 7:53–8:11 retain SBLGNT bracket/apparatus markers. John 8:1 is present, and the closing bracket appears at John 8:11; these samples were not accidentally omitted. Apparatus characters such as `⸀`, `⟦` and `⟧` also appear in the Roman aid, without a nearby explanation. They should not be interpreted as missing letters or pronunciation symbols.

### 4. Greek Roman aids put rough-breathing h inside initial diphthongs

Severity: **medium**, an actual deterministic transliteration defect rather than absent content.

Rendered examples:

| Page | Greek | Current Roman | Expected conventional order |
| --- | --- | --- | --- |
| Matthew 6:9 | `Οὕτως` | `ohytōs` | `houtōs` (or `hoytōs` if retaining this project's y convention) |
| John 1:2 chapter card | `οὗτος` | `ohytos` | `houtos` / `hoytos` |
| 1 John 5:7 | `οἱ` | `ohi` | `hoi` |
| Acts 24:8 | `οὗ` | `ohy` | `hou` / `hoy` |

The generator decomposes Unicode and prefixes `h` to each individual rough-breathed vowel cluster. Greek writes the breathing mark on the second letter of an initial diphthong; Roman transliteration puts it before the whole diphthong. The responsible implementation is [bible.py:267](/Users/ritomgupta/Desktop/Others/openartha/scripts/reading-layers/bible.py:267).

A full word-level scan of the 7,934 published Greek originals finds **2,985 such initial diphthong instances across 2,280 verses**. The count was independently checked using Greek word segmentation before NFD normalization, rather than relying on word boundaries around combining marks. The current aid is appropriately labelled machine generated and not a pronunciation guide, but that limitation does not justify the inconsistent ordering. No untranslated Greek codepoints were found in the generated Roman text; the problem is the mapping, not leftover glyphs.

### 5. The interpretations area is much thinner than Gita and overpromises by its heading

Severity: **medium**, content coverage and presentation.

Gita 1:1 has 30 available attributed readings, including real commentaries. In the Bible companion artifact, every additional interpretation is KJV: **31,100 additional translations, zero independent commentary entries**. The page renderer also repeats the main WEB translation as the first comparison. Outside the 66-book collection there is no KJV entry, so Tobit 1:1 has only that repeated WEB body under “Compare translations and commentaries.” Source notes elsewhere are correctly labelled source notes, and the rights note correctly says they are not independent commentary. Those disclosures should be reflected in the heading and coverage summary.

This is not solved by restyling the section or counting the repeated WEB reading as another interpretation. Matching Gita's depth requires independently sourced and attributed commentaries and additional translations, with honest coverage where unavailable.

## Full coverage, distinct from visual samples

| Collection in the existing WEB artifact | Reference entries | Original + Roman pairs | Missing pairs |
| --- | ---: | ---: | ---: |
| First 39 books | 23,145 | 23,127 | 18 |
| New Testament | 7,958 | 7,934 | 24 |
| Outside those 66 books | 6,551 | 0 | 6,551 |
| Total | 37,654 | 31,061 | 6,593 |

There are **zero cases where an original is present but its Roman companion is absent**, or vice versa. This pairing integrity is useful, but does not imply full Bible coverage. The retained English edition includes intentional omission records and combined labels; reference entries are not a claim about one universal verse numbering scheme.

The 7,939 source Greek XML verse bodies also agree character-for-character, after declared whitespace normalization, with the publisher's separately formatted text export. The 7,934 displayed originals are faithful to those source readings. This supports the conclusion that the sampled shorter texts are witness or mapping differences; it does not make SBLGNT text the underlying Greek of WEB.

## Layout observations

Desktop and corrected mobile screenshots show the Gita-aligned original → Roman → English hierarchy and typography. On the sampled complete verses, Greek diacritics and Roman diacritics render, words wrap, and there is no evidence of CSS cutting the displayed bodies. The empty sections are populated by explicit notices, so they look sparse for a real content reason.

John 1 has 50 cards on the first bounded page, rather than all 51 verses; continuation is pagination. Matthew 17 has 27 cards, with the expected empty original/Roman fields at verse 21. Sirach 1's 30 cards expose the collection-wide missing layers. The chapter layouts are card grids like Gita, not the earlier source-fragment list view.

## Screenshot references actually inspected

| Page | Desktop | Corrected 390px mobile |
| --- | --- | --- |
| Gita 1:1 | [PNG](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/visual-browser/greek-gita-desktop.png) | [PNG](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/visual-browser/greek-gita-mobile.png) |
| Matthew 6:13 | [PNG](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/visual-browser/greek-mat6-13-desktop.png) | [PNG](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/visual-browser/greek-mat6-13-mobile.png) |
| Matthew 17:21 | [PNG](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/visual-browser/greek-mat17-21-desktop.png) | [PNG](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/visual-browser/greek-mat17-21-mobile.png) |
| Tobit 1:1 | [PNG](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/visual-browser/greek-tob1-1-desktop.png) | [PNG](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/visual-browser/greek-tob1-1-mobile.png) |

Recommended order: fix the measured Greek Roman ordering defect; expose exact gap reasons and separate-witness differences in the reading view; acquire a rights-checked deuterocanonical witness and reviewed mappings; add real commentary coverage. Preserve WEB's actual omitted readings and every retained Gita reading during any subsequent correction.
