# Indic, Greek, Latin, and Chinese local source experiment

All text remains in ignored `work/corpus-model/`; this document contains source descriptions and results, not redistributed corpus bodies. This is a local storage experiment, not approval to publish these editions or a claim to cover every scholarly feature.

## Rebuild

```sh
# Explicit online acquisition from exact Git commit URLs; no floating branches.
pnpm exec node scripts/corpus-lab/import-diverse.mjs --acquire
# Offline extraction, with every raw file and license checked against tracked pins.
pnpm exec node scripts/corpus-lab/import-diverse.mjs
# Offline source/model checks, including negative integrity/markup cases.
pnpm exec node scripts/corpus-lab/verify-diverse.mjs
```

`import-diverse.mjs` tracks exact revisions, URLs, bytes, SHA-256 values, and rights evidence in `diverseSourceLock`. Acquisition writes an identical source lock beside the original raw bytes. Import rejects changed bytes, a changed lock, unknown body structures, missing coverage, malformed source numbering, and duplicate record identities. XML parsing uses Python's standard library; no application or package dependency changes are required.

## Imported scope and rights

| Edition | Semantically imported coverage | Upstream revision | Rights evidence |
| --- | --- | --- | --- |
| SARIT Aṣṭāvakragītā | Complete Sanskrit IAST work: 20 chapters, 297 XML verse groups, **298 printed verse references**, 596 source lines, 43 ordered headings/speaker announcements/paratext records | `1eac9ee0b055c8d11147edac4a75c76008ccc363` | [Pinned XML header](https://raw.githubusercontent.com/sarit/SARIT-corpus/1eac9ee0b055c8d11147edac4a75c76008ccc363/astavakragita.xml): copyright Suryansu Ray 2012, SARIT CC BY-SA 3.0 Unported. Print bibliography names Hindi commentary; that commentary is absent from this XML and is not claimed imported. |
| Homer, Iliad, Monro/Allen Perseus Greek edition | **Complete Book 1 only**, lines 1–611. Raw source includes all 24 books; other books are not semantically imported. | `dacb04909e43dc47738828d33cc3d2b0635bc54c` | [Pinned XML](https://raw.githubusercontent.com/PerseusDL/canonical-greekLit/dacb04909e43dc47738828d33cc3d2b0635bc54c/data/tlg0012/tlg001/tlg0012.tlg001.perseus-grc2.xml) explicitly declares CC BY-SA 4.0 and attribution/corrections requests; [repository license](https://raw.githubusercontent.com/PerseusDL/canonical-greekLit/dacb04909e43dc47738828d33cc3d2b0635bc54c/license.md) retained locally. |
| Vergil, Aeneid, Greenough Perseus Latin edition | **Complete Book 1 only**, lines 1–756. Raw source includes all 12 books; other books are not semantically imported. | `192fef80a2fd785a389e6584ca2315fd1f80a94e` | [Pinned XML](https://raw.githubusercontent.com/PerseusDL/canonical-latinLit/192fef80a2fd785a389e6584ca2315fd1f80a94e/data/phi0690/phi003/phi0690.phi003.perseus-lat2.xml) records the 1881 edition and underlying public-domain text history. [Pinned repository CC BY-SA 4.0 license](https://raw.githubusercontent.com/PerseusDL/canonical-latinLit/192fef80a2fd785a389e6584ca2315fd1f80a94e/license.md) is retained; no file-specific broader license is invented. |
| CBETA Diamond Sutra, Kumārajīva translation, T08 no. 235 | Complete one-juan work, 342 body physical-line addresses `0748c15`–`0752c07`, 139 source anchors, all back apparatus: 30 variant groups, 75 notes including nested notes, 5 bilingual entries; 452 ordered records in total | `8ebac86d00719479db5777dc6cd77ba111c3067a` | [Pinned XML header](https://raw.githubusercontent.com/cbeta-org/xml-p5/8ebac86d00719479db5777dc6cd77ba111c3067a/T/T08/T08n0235.xml): **noncommercial use with header intact**. Restricted to local research here; no unrestricted redistribution or publication approval is assumed. |
| Derived unpunctuated Diamond Sutra body | All 342 body lines; deterministic removal of Unicode punctuation-category code points. Source punctuated edition and apparatus remain separate and unchanged. | Same CBETA source plus recorded Python Unicode-data version | Same CBETA restrictions. **A derived modern projection, not an imported unpunctuated historical witness.** |

Raw XML SHA-256:

| Source | SHA-256 |
| --- | --- |
| Aṣṭāvakragītā | `907a2e652b8757bc699cbd64a1e5db644993b76bb44e33d9f311b7308b21f708` |
| Iliad | `cd74db353d411844774d7a6b5d870084967e6f7b082a30ea5be86f9e164bd71b` |
| Aeneid | `91a1882ad5c348c86120f5af374d38f2e35a18c044e077323ebb5aaa885dd09b` |
| Diamond Sutra | `45c5103fa03a6f12338cb7c5680a7b9a82e034c661ea9687e4b9f99540adea55` |

## Real structural findings

The SARIT source makes content identity based on citation numbers fail in an actual import:

- XML groups `verse_1.13` and `verse_1.12` appear in that order. Printed verse **1.12 crosses those groups**, and the latter group also contains all of printed verse **1.13**.
- XML group `verse_18.96` contains both printed verses **18.95 and 18.96**. There are 99 source groups and 100 printed verse references in chapter 18.

The importer retains original source identities and order. A separate named reference system realizes printed verse citations as explicit UTF-16 intervals over one or several groups. Reference 1.12 therefore returns two ordered parts; reference 1.13 returns its span inside the shared group; 18.95 and 18.96 return different spans of one group. Nothing is silently renumbered or presented as missing.

CBETA shows why physical citation and logical divisions must also remain independent. Paragraphs cross Taishō page/column/line milestones; the importer preserves ordered XML events and paragraph identifiers while indexing physical coordinates as `['T','08','0235',page,column,line]`. Apparatus records have their own identities and `comments_on` relations to the line containing the original start anchor. They do not become additional body text returned by the physical-line reference. Original `from`/`to`/`target`, witness, responsibility, and reading-group attributes remain available; the line relation is explicitly a coarse discovery relation, not an exact subline scholarly anchor.

The source contains four actual gaiji occurrences in back notes, all referencing `CB00972`. The PUA code point `U+F03CC`, header composition `[自/幸]`, normalized-form declaration, and mapping are retained. The normalized form is not substituted. This edition has no source IVS and is punctuated, so it cannot establish support for historical unpunctuated witnesses or IVS anchoring.

The Greek and Latin imports retain line order, card references, source milestones, quotation contexts, and semantic source XML. Latin Book 1 includes two source-marked deletions. Its display projection includes their text and marks them explicitly; it is not claimed to be a corrected critical reading.

## Verified and limited

The offline verification checks all five edition datasets against the shared local model, exact canonical dataset reconstruction, continuous scoped source coverage, actual split/merged Indic citation lookup, body-only Chinese coordinate lookup, actual gaiji retention, and one-/two-character Chinese substring retrieval. It deliberately corrupts source bytes and introduces unsupported Indic body markup in temporary test copies; both must fail. Two offline imports must be identical, with network fetch disabled during verification.

Raw-source preservation and dataset reconstruction establish different things. Original XML bytes are retained and checksummed. Per-record `sourceXml` is ElementTree's semantic serialization, **not original byte slices**. Display text trims element-boundary formatting whitespace, retains source code points without Unicode normalization, and joins Sanskrit lines with LF. Chinese source line formatting newlines are removed while source XML events remain recorded. Complete non-whitespace source character coverage is checked within every declared imported scope.

No claim is made for a complete TEI processor, apparatus adjudication, inferred speakers, aligned translations of these new works, manuscript/epigraphic surfaces, recitation, scholarly IVS anchoring, or expert verification of source readings. The CBETA back-note display concatenates descendants for discovery; grouped XML readings retain the alternatives and witness information instead of pretending that concatenation is a chosen critical reading. The existing Gita importer separately proves retention of the project's translations/commentaries; these new source editions do not themselves contain equivalent translation/commentary collections.
