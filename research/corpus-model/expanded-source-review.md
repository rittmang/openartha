# Expanded corpus source and publication review

Reviewed 2026-11-15 against the existing local experiments. This review made no database connection, used no credentials, D1 or browser, and changed no importer or application code. Evidence comes from original cached XML/JSON, pinned license files, tracked importer pins, existing preservation reports, and the official HTTP sources listed below. Recommendations describe the supplied editions; they do not certify every religious tradition, canon or recension.

**The existing non-Gita material covers nine works in 16 datasets. Six datasets have terms supporting public distribution with the conditions below. Ten datasets should remain outside the public API release manifest under the current publication policy. All 16 can be retained as isolated, private research imports with their source evidence and exact coverage.** A paid database subscription does not itself determine whether a particular use satisfies a noncommercial license.

The original experiment has 118 revisions including Gita; the separate Ramayana experiment adds eight. Combining those exact experiments would produce 126 stored revisions across ten works, before adding replacement or newly completed editions. Those figures are a baseline, not a claim that an expanded hosted import has happened.

## Dataset decisions

| Dataset | Actual existing coverage | Public API recommendation and conditions |
| --- | --- | --- |
| `bible-web-usfx` | Complete pinned WEB mirror: 84 scriptural books plus FRT preface/GLO glossary; 86 containers, 1,391 chapters, 37,654 verse markers, 59,142 ordered records | **Publish.** Public domain. Identify the immutable mirror revision and its canon/edition. The World English Bible name identifies faithful copies; do not present edited scripture or a different current WEB edition under this identity. |
| `quran-tanzil-uthmani` | Complete Tanzil Uthmani 1.1 Arabic text: 114 surahs, 6,236 numbered ayahs and 112 unnumbered basmalas; 6,348 records | **Publish with verbatim/notice conditions.** Preserve exact Arabic strings, attribution to Tanzil Project and link to `https://tanzil.net`, and the complete source copyright notice in substantial outputs/downloads. Keep separate metadata rights. This license is not research-only and explicitly permits websites/applications. |
| `hebrew-oshb-ruth` | Complete Ruth only: four chapters, 85 verses, 1,306 words including qere, 269 punctuation/section markers, 36 notes; 132 records | **Publish.** WLC base text is public domain; OSHB morphology/lemma/annotations are CC BY 4.0. Include the required OSHB attribution. Do not label this edition as a complete Hebrew Bible/Tanakh. |
| `ashtavakragita-sarit` | Complete supplied Sanskrit IAST work: 20 chapters, 297 XML groups, 298 printed verses, 596 lines, 340 records | **Publish under CC BY-SA 3.0.** Credit Suryansu Ray and SARIT, retain license/source link and change/projection information, and preserve share-alike conditions for adaptations. The 1971 print bibliography mentions Hindi commentary; that commentary is absent from this XML. |
| `iliad-perseus-book1` | Semantically imported Book 1 only: 611 lines. Cached XML contains all 24 books/15,687 lines | **Publish the explicitly partial edition under CC BY-SA 4.0.** Credit Homer, Monro/Allen edition and Perseus with repository/license links. Preserve the header's corrections request. Full source acquisition is not full semantic import. |
| `aeneid-perseus-book1` | Semantically imported Book 1 only: 756 lines. Cached XML contains all 12 books/9,897 lines | **Publish the explicitly partial edition under repository CC BY-SA 4.0.** Retain Greenough/Perseus edition attribution, license and projection declaration. Underlying print text is public domain; do not erase the digital source's declared terms. |
| `diamond-cbeta-t235` | Complete supplied T08 no.235: 342 physical body lines plus 110 back records, 452 records total | **Private research by default.** Header explicitly permits noncommercial use when distributed with the header intact. This is not a license for unrestricted public redistribution. A compliant noncommercial release could be considered separately; keep it out of an unrestricted release today. |
| `diamond-cbeta-t235-unpunctuated-derived` | All 342 body lines with declared punctuation removal; apparatus remains in the source edition | **Private research by default**, under the same CBETA conditions. It is a modern derived projection, not a second historical witness or an independent transcription. |
| `valmiki-ramayana-gretil-check` | Complete supplied GRETIL body: seven kāṇḍas, 606 sargas, 18,761 verse groups and 38,043 lines | **Private research by default.** GRETIL declares CC BY-NC-SA 4.0. A public noncommercial distribution may be possible under that license, with attribution/share-alike and notices; unrestricted/commercial distribution is not established. Preserve exact source/edition scope, not a traditional 24,000-verse or all-recensions claim. |
| `ramcharitmanas-balkanda-check` | All 361 supplied Bālakāṇḍa blocks | **Private research pending provenance/publication review.** See limitations below. |
| `ramcharitmanas-ayodhyakanda-check` | All 326 supplied Ayodhyākāṇḍa blocks | **Private research pending provenance/publication review.** |
| `ramcharitmanas-aranyakanda-check` | All 46 supplied Araṇyakāṇḍa blocks | **Private research pending provenance/publication review.** |
| `ramcharitmanas-kishkindhakanda-check` | All 30 supplied Kiṣkindhākāṇḍa blocks | **Private research pending provenance/publication review.** |
| `ramcharitmanas-sundarkanda-check` | All 60 supplied Sundarakāṇḍa blocks | **Private research pending provenance/publication review.** |
| `ramcharitmanas-lankakanda-check` | All 121 supplied Laṅkākāṇḍa blocks | **Private research pending provenance/publication review.** |
| `ramcharitmanas-uttarakanda-check` | All 130 supplied Uttarakāṇḍa blocks | **Private research pending provenance/publication review.** |

“Private research” is a publication-manifest recommendation for this project, not a claim that the NC licenses prohibit every public noncommercial use. Public release and authenticated research access need distinct, explicit policies; importing a row must not automatically publish it. Existing source lock text saying “local research only” records the earlier experiment's scope, rather than replacing an actual upstream license grant.

## Authority and completeness findings

**WEB:** the pinned source's own preface says the translation is public domain and reserves its name for faithful copies. The current official [World English Bible site](https://worldenglish.bible/) independently confirms public-domain distribution, distinguishes Classic/Updated/British editions and denominational subsets, and identifies the name as a trademark. Our snapshot is the commit-pinned `seven1m/open-bibles` mirror, not a newly acquired official current edition. Its 84-book inventory must not become a claim about one universal Bible canon.

**Tanzil:** [official text terms](https://tanzil.net/docs/text_license) explicitly say “CHANGING IT IS NOT ALLOWED”, require source identification/link and full notice reproduction in verbatim or substantial derived files. The cached XML notice is dated 2007–2026; the current documentation example still says 2007–2021. Preserve the exact **cached source notice**, rather than replacing it with the older documentation example. Metadata XML separately declares `(C) 2008-2009 Tanzil.info`, license `cc-by`, with no version specified. Neither the acquired text nor metadata supplies a translation, tafsir, recitation, word segmentation or alternative reading edition.

**OSHB:** the pinned LICENSE states the required attribution verbatim: “Original work of the Open Scriptures Hebrew Bible available at https://github.com/openscriptures/morphhb”. Preserve base-text and linguistic-annotation rights distinctions. There is no existing complete Tanakh acquisition in this fixture.

**Valmiki:** the cached GRETIL header credits Tokunaga, John Smith and the listed proofreaders/converters; it says apparent errors were silently corrected and documents GRETIL's IAST normalization. Our importer preserves the supplied strings, but must not claim the upstream source was never normalized. The header points to [John Smith's Rāmāyaṇa page](https://indology.info/bombay/ramayana/welcome.html), whose current landing page confirms critical-edition provenance while explicitly saying its text is “still far from correct”. That does not certify expert accuracy or make the GRETIL 2020 snapshot the latest corrected edition. The selected e-text has 18,761 groups; missing traditional/vulgate verses are not automatically importer losses.

**Ramcharitmanas:** the pinned `WirelessAlien/Ramcharitmanas` README declares Unlicense and says the JSON may be used as a dataset, but credits IIT Kanpur. Its LICENSE text dedicates software to the public domain; it does not independently establish the contributor's authority over every third-party transcription. This is a provenance uncertainty, not proof of infringement. There are 1,074 supplied blocks and 106 repeated parsed numeric IDs. JSON numeric identifiers collapse decimal-looking labels such as `1.10` and `1.1`; preserve raw bytes and use source-order identity. Bālakāṇḍa starts with guru-vandana chaupais and lacks preceding opening invocations. Seven files therefore mean seven supplied sections, **not a certified complete authoritative Ramcharitmanas edition**. No translation or commentary is supplied. Do not infer metrical or per-span language classifications absent from the source.

The old IIT Ramcharitmanas hostname now redirects to [Heritage IIT Kanpur's RCM page](https://heritage.iitk.ac.in/RCM), which identifies the work and seven sections. That page exposes no blanket redistribution license. Its structured metadata links `swanthropos/hss`; GitHub repository/license API requests returned 404 during this review. That lead does not establish a new open data license or supply a replacement corpus.

**Greek/Latin expansion:** a full import can reuse already pinned raw files, but extending the Book 1 loop alone is insufficient evidence. Full Iliad contains deletions and a note beyond the current Book 1 scope. Full Aeneid additionally contains `choice/orig/reg`, `sic/corr`, `note` and `gap` structures. Define the selected reading for alternatives/gaps, retain all markup/evidence, and independently compare every source line before calling the full works semantically supported. Existing Book 1 revisions should remain immutable if new complete editions are added.

## Required preservation and API assertions

- **Every edition:** independently compare all unit bodies/checksums/order and complete source/review/rights metadata with source artifacts. Reconstruct every record from committed hosted returns; verify original raw assets separately. Bind every response and pagination cursor to immutable release/revision IDs. Test final pages, long units, smaller-page recovery after a size refusal, and source-order navigation. Public query parameters or raw revision IDs must not bypass publication restrictions; verify catalog, unit, passage, related, search and Markdown representations.
- **WEB:** preserve all 59,142 records and the complete substantive XML text stream, including preface/glossary, 2,514 footnotes, 358 cross-reference notes and 139 Psalm superscriptions. Verse bodies can be multipart. Verify all 37,654 source verse markers, five joined labels and 30 explicit omissions. Notes must not make an omitted base verse present. `SIR 26:19-27` remains an omitted grouped reading; nonempty grouped aliases remain partial where no internal boundary exists. `S3Y 1:55` and `1:56` have reversed printed labels: source and printed systems must stay distinct.
- **Qur'an:** compare every ayah and basmala attribute exactly; 112 unnumbered basmalas must never become ayah zero. Preserve all surah/division metadata. Verify 30 juz, 240 hizb quarters, seven manzils, 556 ruku, 604 pages and 15 sajda markers; label the 60 full hizbs as derived. Juz 1 (`1:1–2:141`) and surah 2 (`2:1–2:286`) overlap without containment. Page 2 must return exactly `2:1–2:5`. Every substantial representation must retain the source notice and Tanzil attribution/link; do not strip Arabic marks in returned text.
- **Ruth:** keep ketiv base text, qere, catchword and notes separate. Verify all 1,306 word identities, text slices, cantillation, vowel marks, `/` separators, morphology/lemma and attributes. The empty qere at Ruth 3:12 is an explicit omitted alternative; its base verse stays present. Preserve 13 `qere_of`, 11 `catchword_of` and 23 `note_on` relations without fabricating word alignment.
- **Aṣṭāvakragītā:** test all 298 printed references independently of 297 XML identities. Printed 1.12 crosses source groups; 1.13 shares one group; 18.95 and 18.96 are different spans inside a shared group. Section selection must follow references/spans and source order, not lexical XML IDs.
- **Iliad/Aeneid:** compare all lines of the declared scope; retain line numbers/card references/quotations and source XML. Existing Aeneid Book 1 includes two marked deletions. New full editions must explicitly test the additional markup above and cannot silently inherit the Book 1 semantic claim.
- **CBETA:** compare all 342 physical lines `0748c15–0752c07`, all 110 back records, 139 anchors, 30 apparatus entries, 75 notes including nested notes, five bilingual entries and four gaiji occurrences. Keep the complete header. Start-anchor `comments_on` links identify a containing line, not exact word-level apparatus alignment. Preserve `from/to/target`, witness and reading structure. U+F03CC/CB00972 must survive without substituting its normalized form. Derived punctuation removal is labeled and does not overwrite the source edition.
- **Valmiki:** compare all 18,761 groups/38,043 lines, all seven kāṇḍas and 606 sargas. Validate every kāṇḍa/sarga/śloka reference and line slice. Original IDs `R_5.015.024cd` and `R_5.015.031cd` each repeat: qualify by parent group and line ordinal so distinct bodies never merge. Retain original pāda markup and full source header.
- **Ramcharitmanas:** reconstruct every one of the seven original JSON arrays and CRLF bodies; retain raw JSON bytes as well as parsed numeric metadata. Keep all 1,074 blocks despite repeated numeric IDs. `3(क)` and `3(ख)` in Bālakāṇḍa are separate nonoverlapping slices of the same block. Preserve combined `दोहा/सोरठा` labels; do not invent a distinction, canonical ordinal, missing invocation, language tag, translation or commentary.

## Independently checked raw evidence

All **23 source/metadata/license files, 16,781,384 bytes**, matched their expected SHA-256 values on this review. Abrahamic/diverse hashes were checked against both cached locks and literal hashes in the tracked importers; Ramayana hashes and sizes were checked against the tracked source lock. This verifies the exact existing acquisitions, not a future expanded import.

Paths below are relative to `work/corpus-model/sources/`.

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| `abrahamic/web.usfx.xml` | 6210746 | `5ffa2626f170a109a4a96afc90775c06f0821cb4ba81ed34e63663e085708d68` |
| `abrahamic/web-README.md` | 10596 | `aa607d1970046b18a4cc1a7b5fd935d87f43010aa6c3a2fa501fc5dc0859144a` |
| `abrahamic/quran-uthmani.xml` | 1516178 | `203f0f1bf3158b1e5be4ab9f8f6870e570aab6d9a626fe6192a70b75d4afe0fd` |
| `abrahamic/quran-data.xml` | 77234 | `8867c1d88191472adec9db694b3cd9f135b1a2ef580574d32cf888dcb22c5c7a` |
| `abrahamic/Ruth.xml` | 136188 | `fb6a2660383c7176941cb87b2be182ef634b66d49d057635869f4d9cb1f0a11e` |
| `abrahamic/oshb-LICENSE.md` | 1476 | `9bf4a2890c25372e4c1dc750d550bfb4eacfbfcb63c53123b0628159370d1878` |
| `abrahamic/oshb-README.md` | 5170 | `4a9e90f33e13d1330c9fcdbadf30f443611a250b77e9efb8651360610af0fa17` |
| `diverse/ashtavakra.xml` | 68528 | `907a2e652b8757bc699cbd64a1e5db644993b76bb44e33d9f311b7308b21f708` |
| `diverse/iliad.xml` | 2043739 | `cd74db353d411844774d7a6b5d870084967e6f7b082a30ea5be86f9e164bd71b` |
| `diverse/aeneid.xml` | 695038 | `91a1882ad5c348c86120f5af374d38f2e35a18c044e077323ebb5aaa885dd09b` |
| `diverse/diamond.xml` | 60525 | `45c5103fa03a6f12338cb7c5680a7b9a82e034c661ea9687e4b9f99540adea55` |
| `diverse/greek-license.txt` | 18625 | `ccf0e8ce183761bf82700126cc45a4e907b2cede024e65e3fef5c2338b9b7063` |
| `diverse/latin-license.txt` | 18625 | `ccf0e8ce183761bf82700126cc45a4e907b2cede024e65e3fef5c2338b9b7063` |
| `ramayana-check/valmiki-gretil.xml` | 4244751 | `a569551e8a972935d540bc53e57effa919868367234ab3b5334d07a1e7f84901` |
| `ramayana-check/README.md` | 988 | `92d83153fdfadd1f37b3d10a710dba7499e88e32eeba6041c0d63828f62e4c9a` |
| `ramayana-check/LICENSE` | 1211 | `6b0382b16279f26ff69014300541967a356a666eb0b91b422f6862f6b7dad17e` |
| `ramayana-check/balkanda.json` | 545898 | `0e1253afa6816501bc5f0433b9d6ccad68513d27a84c7462fdf8974a250ec768` |
| `ramayana-check/ayodhyakanda.json` | 478009 | `67bddebb204ab0e7039634e8f517f9fec7bb8da3076a0404400f63c7968c28f8` |
| `ramayana-check/aranyakanda.json` | 94808 | `ece69b631cea2d842285156f144c8e1b545df2fc494f70c92dafc8ce0686d702` |
| `ramayana-check/kishkindhakanda.json` | 53280 | `f407d99b6d621f68abb5a6d7677793ffeede4fcb5a0dd06cf021057ec9ad77c9` |
| `ramayana-check/sundarkanda.json` | 98311 | `ec64dd5359fd1e070c0d203398db30916e12af7821d5c04957dfda61c0320cdb` |
| `ramayana-check/lankakanda.json` | 202491 | `ba38b97a7d036d120f8272fc9885c5e6de79019cacbbc0299d61b6547a61de65` |
| `ramayana-check/uttarakanda.json` | 198969 | `454baae0153780ba735f2a2291dfe71962ed092ce7b6aabd31e561dc6d044fa7` |

Official HTTP evidence fetched during this review:

| Resource | Result | Response SHA-256 |
| --- | --- | --- |
| [Tanzil text license](https://tanzil.net/docs/text_license) | HTTP 200; verbatim/attribution/full-notice conditions | `ba3c00d78c1c49ee6bd0ada6759bb5ad6f40e6b626545b11c905c55d31ed67c3` |
| [World English Bible](https://worldenglish.bible/) | HTTP 200; public domain, faithful-copy name restriction, current edition distinctions | `bf43def217b358bf8235d507abc57704cfb8013859151e5393a7fe0ca95ebd61` |
| [John Smith Rāmāyaṇa](https://indology.info/bombay/ramayana/welcome.html) | HTTP 200 after redirect from the GRETIL header's URL; critical-edition description and accuracy limitation | `943fd89d90fbb8c09202f83b63db59871a16708c1dc6e248c30c465fd8656793` |
| [IIT Kanpur RCM](https://heritage.iitk.ac.in/RCM) | HTTP 200 after redirect from old IIT hostname; work/section metadata, no blanket license found | `4833d6a12e30d240623409fb97cdd32e4f16f3b90c5a2a63c9cf35abde186a48` |

HTTP hashes identify observations, not a replacement tracked raw-source acquisition. The attempted WEB `copyright.htm` URL and IIT-linked GitHub repository/license API returned 404; no rights conclusion relies on either failed request. Existing [independent source audit](independent-source-audit.md), [Abrahamic scope report](abrahamic-sources.md), [diverse scope report](diverse-sources.md), and [Ramayana fit report](ramayana-fit.md) provide the earlier local storage evidence. This review confirms raw hashes/headers and independently counts source containers; it does not claim a new complete hosted round-trip or expert textual review.
