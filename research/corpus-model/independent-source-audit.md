# Independent source-to-storage audit

Status: passed against the finalized local `work/corpus-model/reading.sqlite` on 2026-11-14. No confirmed importer or storage defect was found within the audited scope.

The independently implemented [audit script](../../scripts/corpus-lab/audit-sources-independent.py) uses Python's XML parser, Unicode library, hashing, and read-only SQLite queries. It does not import or call an adapter, the model, export/rebuild functions, or the existing source verifiers. Its expected bodies, word identities, source spans, printed citations, and counts come directly from cached upstream XML. Reading the adapter contracts informed which projections to inspect; their self-reported verification flags were not accepted as evidence.

Reproduce after the lab finishes:

```sh
python3 scripts/corpus-lab/audit-sources-independent.py
```

The final run passed **135,311 assertions**, including all 13 pinned primary, metadata, and license-evidence file hashes. Assertions include mechanical coverage and value comparisons; the count is not an accuracy score or independent scholarly endorsement.

## Independently observed coverage

| Source | Raw source scope checked | Storage checks |
| --- | --- | --- |
| World English Bible USFX | 84 scriptural books, plus FRT preface/GLO glossary; 86 book containers; 1,391 chapter markers; 37,654 verse markers | All substantive XML text nodes exactly equal the complete ordered 59,142-record stream; every verse resolves to its exact source body; all 2,514 footnotes and 358 cross-reference notes retain ordered bodies and attributes; grouped ranges and 30 explicit omissions resolve with declared states. |
| Tanzil Uthmani Qur'an 1.1 | All 114 surahs, 6,236 numbered ayahs, 112 unnumbered basmalas | Every ayah attribute value and citation matches exactly. Every source basmala matches and has no invented numbered citation. Every membership in 30 juz, 240 hizb quarters, 7 manzils, 556 ruku and 604 page divisions matches the companion XML boundaries. All surah/division metadata and the exact upstream copyright notice survive. |
| OSHB/WLC Ruth | Complete four-chapter book: 85 verses, 1,306 words including qere, 269 punctuation/section markers, 36 notes | Exact leaf text/attributes/morphology preserved; all 1,306 word references slice the original word. Every base verse contains its own ketiv leaves and excludes note/qere bodies. Thirteen qere bodies, including one explicit empty reading, survive; 13 `qere_of`, 11 `catchword_of` and 23 `note_on` relationships are queryable. |
| SARIT Aṣṭāvakragītā | Complete 20 chapters: 297 XML verse groups, **298 printed verses**, 340 total records | Every source child has corresponding text and semantically equal source XML. All 298 printed verse citations reproduce the correct body, including references crossing XML group boundaries. XML identity/order remains distinct from printed citation. |
| Perseus Iliad | **Complete Book 1 only**, 611 lines; cached upstream source contains 24 books/15,687 lines | Every numbered line and citation matches exactly; source XML semantics survive; every substantive Book 1 body character is accounted for. The imported Book 1 includes 5,250 precomposed characters with diacritic decompositions, preserved unchanged. |
| Perseus Aeneid | **Complete Book 1 only**, 756 lines; cached upstream source contains 12 books/9,897 lines | Same exact line/citation/XML-semantic checks; two source `del` elements remain explicit. Text includes those source-marked deletions according to the declared reading profile. |
| CBETA Diamond Sutra T08n0235 | Complete work, 342 physical body lines from 0748c15 to 0752c07, plus all 110 back records | Every line body and physical citation matches independently reconstructed XML text. Every back entry preserves its body and XML semantics: 30 apparatus entries, 75 notes including nested notes, five bilingual entries and four gaiji occurrences. All 139 source anchors survive, anchored back entries have queryable line targets, and the complete TEI header survives semantically. The separate 342-line punctuation-stripped projection matches its declared Unicode policy. |

The final whole-database inventory is eight works, 118 revisions, 147,799 units, 90,397 reference entries, 266,422 realizations and 79,399 relations. These whole-database counts include the existing Gita materials. **This independent script audits the seven non-Gita source families above; it does not independently certify Gita conservation.** Gita preservation has its separate inventory, raw-assets, original-table and migration checks described in [gita-preservation.md](gita-preservation.md).

## Cases that challenge a numeric chapter/verse model

The WEB source's printed labels reverse two XML verse IDs: source `S3Y.1.55` prints `56`, and source `S3Y.1.56` prints `55`. Both identities are separately queryable and return the correct source body. Thirty empty source verse markers retain explicit omission states; note bodies do not make an omitted verse appear to contain base text. Grouped source ranges retain grouped bodies and partial individual-verse coverage.

The SARIT edition's XML groups are not a reliable printed-verse identity. Chapter 1 has out-of-order group IDs, one printed verse crosses groups, and chapter 18 has 99 XML groups containing 100 printed verses. The independent audit reconstructs all printed bodies from closing source markers and verifies their stored UTF-16 citation ranges.

Ruth's explicit empty qere is an alternative reading related to a base verse. The base verse remains present. Qur'an basmalas are unnumbered source content where supplied; they do not become artificial ayah zero. CBETA physical line boundaries cross logical paragraph boundaries, so a forced chapter/verse tree would discard useful structure.

## Rights and Unicode findings

Every audited revision retains the exact primary source URL, pinned revision, hash, rights statement and rights URL from its lock record. All TEI editions retain their complete source headers with XML semantics intact. The exact Tanzil notice is present in revision metadata. Referenced license-evidence and metadata files match their pinned hashes. This verifies evidence retention, not legal clearance of every underlying text.

The CBETA header explicitly allows noncommercial use with the header intact. Its cached and generated text remains local research material; this audit does not authorize unrestricted publication. SARIT and Perseus carry attribution/share-alike conditions; OSHB distinguishes public-domain WLC text from CC BY morphology/annotations; those distinctions remain attached to the actual revisions.

Exact string and source-span comparisons exercise Arabic vocalization, Hebrew cantillation/morpheme separators, Sanskrit IAST and Greek precomposed diacritics. XML-semantic comparisons and raw pinned hashes preserve original markup and source bytes separately. Display whitespace follows each declared projection. This sample does not establish handling of every Unicode edge case: notably the Greek Book 1 sample has precomposed diacritics and no combining-code-point sequence, and the CBETA source has no IVS example. Synthetic Unicode cases and another historical witness remain separate evidence.

## What the result does and does not establish

The six-table reading projection stores these actual texts with ordered content, independent citation systems, explicit spans/states and note/commentary relationships. Bodies, references and relationships are queryable without reparsing the raw XML. Source-specific morphology, apparatus readings, witness attributes, XML events and provenance remain structured JSON or XML metadata plus authoritative raw bytes; they have not all become one normalized scholarly ontology.

CBETA apparatus relations currently point to the line containing the start anchor. End anchors and reading/witness structure survive in metadata; the model does not claim exact word-level apparatus alignment. Ruth's qere is related to its verse without inventing an unambiguous base-word alignment absent from the source. Aeneid deletion markup is retained rather than editorially adjudicated. These are declared semantic boundaries, not independently verified critical editions.

The checks support this core's adequacy for the selected imports. They do not prove the mathematically simplest schema, universal support for all religions/manuscripts, equivalent citation systems across editions, or expert correctness of the upstream editions. No Qur'an translation/tafsir, full Tanakh, Talmud, complete Greek/Latin epics, or second Buddhist historical witness was imported by these adapters. The derived unpunctuated CBETA edition is a modern projection, not an independently imported historical witness. Local source fidelity is strong evidence for this milestone; additional adapters and expert review are still needed before broader claims.

No browser, production database, cloud connection, publication, push, deployment or paid resource was used by this audit.
