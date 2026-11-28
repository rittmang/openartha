# Independent corpus-model audit

Date: 2026-11-14. Verdict: **accept the six-table model as a tested reading core, with explicit boundaries; do not freeze it as a complete universal scholarly model.** No production database, application route, deployment, browser, or live PlanetScale/D1 connection was used in this audit.

The independent verifier is `scripts/corpus-lab/audit-independent.mjs`. Run it offline from the project root with `pnpm exec node scripts/corpus-lab/audit-independent.mjs`, after the main importer has generated its final artifacts. It writes the detailed evidence to ignored `work/corpus-model/independent-audit.json`.

## Independent evidence

Expected source text and inventories were derived directly from original files, without importing any importer, parser, or expected-record builder. Python's standard-library XML parser and direct read-only SQLite queries inspect the completed `reading.sqlite`. The original SQL migrations are executed afresh in a separate in-memory database, rather than trusting the importer's cached SQL inventory or reconstruction templates. Shared model code is used only for isolated synthetic attacks and checksum-format consistency.

| Original evidence | Independently checked against the completed store |
| --- | --- |
| Current Gita canonical JSON | All 2,100 Sanskrit, IAST, and English bodies; every passage field outside the separately stored representations/variants, including provenance and review evidence |
| Fresh execution of all checked-in SQL migrations | All 21,537 current commentary/translation units; every original unit column; original edition/author/source catalog objects; complete text and exact UTF-16 boundaries from all 21,675 original chunks; original display checksums |
| Original Arnold translation JSON | Complete review and alignment objects for all 700 canonical records, compared without promoting or flattening their review states |
| Original public 0.1.0 and 0.2.0 JSONL | All 29,400 historical bodies and every non-body field, preserving historical review/provenance state |
| Tanzil XML | All 6,236 numbered ayahs and all 112 unnumbered basmalas, matched individually |
| WEB USFX XML | Entire ordered nonblank source text stream, including notes and paratext; all 37,654 verse markers across 86 containers |
| OSHB Ruth XML | All 85 verse containers and all 1,306 individually addressed source word bodies, including qere words and their exact Unicode |
| Perseus Greek and Latin XML | Every line in the declared complete first books: Iliad 611 and Aeneid 756; no claim to import their remaining books |
| SARIT Aṣṭāvakragītā XML | All 297 original verse groups; real printed reference 1.12 reconstructed from two original source groups without including 1.13 |
| CBETA Diamond Sutra XML | All 342 physical body lines, complete body character coverage, and all four supplementary-plane PUA gaiji occurrences |
| Original Gita source inventory | All 823 byte archives matched to the original file bytes and SHA-256, independently of parsed-document reconstruction |

The completed store contains 8 works, 118 immutable dataset revisions, 147,799 ordered units, 90,397 reference entries, 266,422 realizations, and 79,399 relations. These totals were queried directly; matching totals alone were not used as proof of textual preservation.

The audit also checks the manifest checksum, exact JSONL bytes, gzip bytes, and the decompressed JSONL checksum. The final audited release checksum is `15d61b9013f42834210c5773b4b29c28f64cd7774a47b7a6c01f34173f0a509f`; it is recorded in `work/corpus-model/independent-audit.json` and agrees with `research/corpus-model/results.json`. The complete independent verifier and its ten synthetic checks pass; the new verifier also passes the project's ESLint configuration.

## Findings and resolution

The audit identified the following defects or omissions. The parent implementation resolved the first five; the final independent verifier rechecks the relevant behavior.

1. **Bookkeeping-key collision.** A valid extra record field named `$fields` was overwritten by the old internal presence bookkeeping. Import succeeded, but export failed with `Revision checksum mismatch`. The stored representation now wraps source extras and field-presence bookkeeping separately; `$fields`, `fields`, and `extras` source fields all round-trip.
2. **Mixed presence reported as a complete split.** A reference with one present part and one explicitly omitted part originally returned overall `split`. It now returns `partial`, retaining the individual part states and empty omission body.
3. **Historical related readings lacked revision identity.** Two revisions of the same edition could return the same source key with no way to distinguish their historical identity. Results now include `revision_id` and deterministic revision ordering. Ambiguous unpinned edition selection is independently verified to fail.
4. **Portable semantic-integrity failure could be masked after commit.** Integrity validation originally ran after commit, followed by an unconditional rollback in error handling. Validation now occurs before commit. An independently constructed, correctly hashed portable file with a cross-revision realization rejects with the original `Cross-revision realization` error. A byte-checksum mismatch and a missing gzip input also reject cleanly.
5. **Integrated Chinese search checks silently skipped Classical Chinese.** The main runner originally matched `zh` but the actual imported language was `lzh-Hant`. The parent fixed fixture selection, added an explicit failure if the expected Chinese fixture is absent, and refreshed the final artifact checks. Independent direct queries against the saved database found exact ordered hit sets for both one- and two-character queries: `佛` returns 69 punctuated / 64 derived-body records, and `菩薩` returns 28 / 28. These values differ legitimately because the punctuated edition also includes apparatus.
6. **Generic section selection remains unimplemented.** Exact citation lookup does not synthesize ancestor selections: Gita `['1']`, Qur'an `['2']`, and WEB `['GEN','1']` have no declared entries in their ordinary citation systems. Their section information and source order survive, but they cannot currently be read through a generic section resolver. This is a pending V3 capability, not a defect to solve by assuming every arbitrary coordinate prefix defines a hierarchy. Declare sections or their selection rules, then test Gita/Bible/Qur'an reading parity before claiming a complete replacement reader/API.

Additional synthetic checks reject undeclared empty bodies, offsets past the body, and UTF-16 positions splitting a surrogate pair. These fixtures are adversarial test evidence, not evidence that the acquired editions contain every possible Unicode or omission case.

## Is the model comparison fair?

The numeric chapter/verse candidate fails the actual coordinate inventory: WEB needs book/chapter/verse, physical Chinese citations need collection/volume/text/page/column/line, and several divisions have one-part or opaque paths. Assigning artificial integers could store an encoding, but would require an additional mapping that is the missing reference layer. The unsupported-reference count is a count of imported mappings, not a count of different theological problems or a performance benchmark.

A single tree can organize a primary reading sequence. It cannot make all overlapping divisions its exclusive ancestry without duplication or independent links. A direct source-level counterexample is sufficient: source Qur'an metadata starts juz 2 at surah 2:142. Thus juz 1 contains surah 1 and 2:1–141, while surah 2 also contains 2:142–286. Their intersection is nonempty, and both have content outside the other. This conclusion does not depend on the comparison helper's interval algorithm. Separate overlapping selectors are necessary if both divisions are to remain available.

The six-table core retains ordered bodies independently of those selectors, permits several mappings into one body or one citation across several bodies, and separately links translations/commentaries to their targets. That is an effective minimal separation for this evidence. Counting six physical tables is not proof that no representation with fewer tables exists, nor does this experiment exhaust document, graph, XML, object-store, or relational alternatives.

## Semantic support versus preservation

Actual reading bodies, reference realizations, source order, omission states, translation/commentary targets, and bounded reverse lookups are queryable fields and rows. Existing Gita bodies are not supported merely by hiding their source documents inside an opaque backup. The independent SQL comparison verifies the actual body rows and the original provenance/alignment columns stored as JSON metadata.

JSON metadata remains an appropriate preservation envelope for source fields that have no shared query contract yet. This preserves Gita review and rights distinctions, but it does **not** establish a normalized, interoperable scholarly review workflow or a validated rights-policy engine. Similarly, retaining CBETA grouped XML readings and witness attributes supports source discovery and future interpretation; it does not make the concatenated note display a chosen critical reading or provide a complete n-ary apparatus API. The coarse `comments_on` line relation is not an exact subline scholarly anchor.

The portable row archive is not a self-contained archive of all original bytes. Original XML, licenses, the Gita content-addressed byte assets, and source locks must be retained as immutable sidecars. The manifest and dataset inventories pin those source digests; backing up only the gzip would lose the byte-authoritative source artifacts.

## Boundaries before a universal scholarly claim

The demonstrated core covers normalized reading editions with ordered blocks, named citation systems, string/span realizations, optional metadata, and binary passage relationships. It does not validate the complete adversarial fixture matrix in the maintained plan. Necessary optional modules or contracts remain for:

- Explicit collections/canons, declared section selection, named reference-system definitions, and concrete composite or interleaved publication assemblies.
- Stable version catalogs and published immutable releases with response-affecting review/assertion history and historical selection rules; real corrected editions sharing one catalog identity should be exercised beyond the synthetic test.
- Typed anchors spanning immutable revisions, point/quote/token/glyph/morpheme selectors, cross-resource selections, spatial regions, audio timing, unresolved/ambiguous citations, and contextual reference resolution.
- Manuscripts, physical artifacts, surfaces, exemplars, fragments/testimonia, images, witnesses, and their distinction from digital files.
- N-ary apparatus/assertion bodies, competing claims and confidence, grouped readings/witnesses, recitation transmission identity, and independently reviewed scholarly annotations.
- Language-aware indexed search, cursor pagination, navigation/section parity, public API contracts, and production-storage adapter parity.

No source IVS, alternate Qur'anic reading, recitation series, manuscript image, critical apparatus adjudication, or new aligned translation/commentary collection for the imported non-Gita works was demonstrated. A derived unpunctuated Chinese projection remains explicitly derived; it is not an historical witness.

## Storage conclusion

The logical distinction between immutable source/revision data and a disposable indexed read model is database independent. The existing allowed $5 PlanetScale PostgreSQL service is a legitimate candidate; this SQLite audit neither connects to it nor establishes its physical storage or performance. Local PostgreSQL portability is a separate check.

The full proof/history SQLite artifact is 602,480,640 bytes and therefore exceeds a single 500 MB Workers Free D1 database. The generated 43-revision current reading projection is 306,667,520 bytes, and the complete compressed portable row archive is 105,885,241 bytes. Those are measurements of different artifacts, not proof that the full archive or unlimited future corpora fit a free D1 database. Retention, production indexing, query quotas, future growth, and the actual chosen service's limits still require a production decision.

The result is a concrete, independently checked foundation for the simplest tested reading model. Its value is the small separation of content, reference realization, and relationships, while preserving complete evidence for later refinement. A production cutover and a claim to universal scholarly completeness remain separate acceptance gates.
