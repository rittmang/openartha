# Independent production reading recheck

Date: November 15, 2026 Pacific / November 16 UTC. Target: https://openartha.rittmang.xyz.

**Result: cannot give a clean confirmation.** Three independent browser reviewers observed repaired primary reading layers on the pages that loaded, but all three also encountered production failures. Some planned samples could not be inspected. Two smaller reading-aid/edition-presentation issues remain visible.

This is new production evidence after the approved release, rather than a repetition of the earlier pre-remediation reports. The user's explicit request authorized independent browser inspection for this audit, superseding AGENTS.md's default browser and post-deployment-check restrictions. No application, corpus, database, deployment or billing changes were made.

## Independent scope

Each reviewer used its own T3 browser tab, actually inspected screenshots, and closed its tab. Current shared browser tools worked; no alternative browser was used. Narrow layouts used a real 390px CSS viewport, verified against document width. The reviewers retained **88 browser screenshots**, excluding derivative contact sheets.

| Independent review | Successfully loaded new-text samples | Evidence |
| --- | --- | --- |
| Bible Hebrew/Aramaic | 14 verse detail URLs and Psalm 3 chapter; all eight chapter cards inspected at 390px | [Detailed review](/Users/ritomgupta/Desktop/Others/openartha/docs/reports/production-visual-bible-hebrew-recheck.md) |
| Bible Greek/additional books | 11 verse detail URLs and Matthew 17 chapter; 2 Esdras 7:36 and Matthew 17:21 card also inspected at 390px | [Detailed review](/Users/ritomgupta/Desktop/Others/openartha/docs/reports/production-visual-bible-greek-recheck.md) |
| Quran | Three verse detail URLs and surah 112 chapter; long 2:282 inspected through the end of its layers and tafsir at desktop and 390px | [Detailed review](/Users/ritomgupta/Desktop/Others/openartha/docs/reports/production-visual-quran-recheck.md) |

These are 28 distinct successfully loaded detail URLs and three chapters, plus Gita comparison pages. Success means the page rendered at least once; Isaiah 53:5 and Quran 1:7 also failed on other visits. Visual sampling does not establish every reference's linguistic correctness or commentary breadth. Full stored coverage and pre-release source checks remain separate evidence in [the remediation report](/Users/ritomgupta/Desktop/Others/openartha/docs/reports/reading-completeness-remediation.md).

## Repaired content actually seen

- Hebrew/Aramaic: Isaiah 53:5 has no earlier glyph boxes and retains the repaired Roman waw; Daniel 2:4–5 uses attributed pointed qere; Numbers 26:1 has its formerly missing mapped witnesses. Psalm 3 has a separate Hebrew/Roman/English superscription and correctly separated `Selah.` Psalm 119:1 shows its alphabetic heading.
- Greek: Matthew 6:13's doxology, Matthew 5:44's extra clauses and John 5:3's water-motion clause appear in the preferred Greek/Roman. Matthew 17:21, 18:11 and Mark 7:16/9:44 now have populated layers. Matthew 6:9's initial rough-breathing order is repaired.
- Additional-book recovery: 2 Esdras 7:36 visibly identifies the surviving transmitted Latin and its source, supplies its Roman aid, and displays the complete current WEB English including “The furnace of hell will be shown.”
- Quran: 2:282's Arabic, Roman, English and real Tazkirul tafsir can be scrolled through to their ends on desktop and mobile. Surah 112's unnumbered opening visibly has Arabic, Roman and English. Source attribution and machine-derived Roman-aid limitations are visible.

## Blocking production failures

**High priority: repeated Cloudflare Error 1102, “Worker exceeded resource limits.”** All three independent reviewers saw this at approximately 06:13–06:14 UTC. Examples include Bible Isaiah 53:5, Ecclesiastes 12:13, John 5:4, John 7:53, John 8:1/11 and Tobit 1:1; Quran 2:255, 9:1, 27:30 and 36:1. John 5:4 failed twice. These are full error pages, not intentional omissions in a textual witness.

- [Bible failure after an earlier successful rendering](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/production-visual/hebrew/isa-53-5-desktop.png).
- [Repeated John 5:4 failure](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/production-visual/greek/jhn5-4-retry-desktop.png).
- [Quran 2:255 resource-limit failure](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/production-visual/quran/quran-2-255-desktop-resource-limit.png).

**High priority: whole readings replaced by an unavailable fallback with HTTP 200.** Quran 1:7 twice, 2:1 and 2:2 returned “This reading is temporarily unavailable. Please try again shortly.” All main layers were absent. Measured fallback visits took approximately 6.4–6.6 seconds. A status-only smoke test would incorrectly regard these as successful pages. The catch in [the verse renderer](/Users/ritomgupta/Desktop/Others/openartha/components/layered-verse.tsx:25) explains the visible fallback, but the audit does not establish which underlying database/read error triggered it.

Broad requests stopped after the reviewers correlated failures. Later minimal requests recovered, including Quran 1:7/2:282, Psalm 3, 2 Esdras 7:36 and Matthew 17. Recovery establishes intermittency and does not clear the failure. Quran had eight failed visits out of thirteen Quran visits during this small audit; this is an observed audit result, not a general availability estimate.

A brief read-only Worker tail captured three recovered audit requests: 67–80 ms CPU and 2,607–3,217 ms wall time, all with `outcome: ok`. It began after the failures and therefore does **not** identify the cause of the earlier resource errors. Only sanitized audit-correlated events were retained; the tail was stopped. [Worker event evidence](/Users/ritomgupta/Desktop/Others/openartha/research/corpus-model/production-visual-recheck-worker-events.json).

## Remaining visible content/presentation issues

1. **Numbers 26:1 Roman aid reads a source paragraph marker as a letter.** Its `hamagēp̄āhp̄` retains a terminal `p̄` corresponding to the Hebrew paragraph marker פ. This is not missing text, but a pronunciation aid should distinguish editorial marks from spoken letters. Original source data must remain intact. [Screenshot](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/production-visual/hebrew/num-26-1-desktop.png).
2. **The retained historical WEB comparison at 2 Esdras 7:36 is still visibly incomplete.** The preferred current English is complete, but a lower comparison card retains “and the furnace of / shall be showed” from the frozen source. Its card is plainly labelled “World English Bible,” with the historical-edition explanation higher up. A direct defect/edition warning on that comparison would make the known source defect clearer. [Screenshot](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/production-visual/greek/2es7-36-retained-old-web-desktop.png).

Mixed Hebrew/Aramaic verses still use a single main language heading with an explanatory source note. Roman aids are not expert pronunciation-certified. Thirty genuine WEB omission records remain intentionally explicit, transmitted Latin is not a reconstructed lost original, and Bible's additional books still lack Matthew Henry commentary. Bible/Quran do not have Gita's diversity of independent commentaries. These limits were not resolved by filling primary text slots.

## Open verification and next work

Production reliability must be resolved within the existing free-plan/cost constraints, with correlated failure diagnostics and local profiling before choosing a fix. Do not infer the precise resource cause or upgrade billing from Error 1102 alone. The HTTP-200 failure path also needs an appropriate failure signal and a content-aware availability check.

Then repeat the failed URLs and finish the interrupted coverage: additional-book Greek/Nehemiah Latin, shifted Acts references and genuine omission examples; complete Psalm 119 and Quran 2 pagination; surah 9's lack of an opening; later Quran detail samples; and full visual scrolling through Bible commentaries. All 112 basmalas and all headings were covered by pre-release automated checks, but this production visual audit does not certify every one visually.

Any application fix remains subject to local user review before another deployment under AGENTS.md. This audit made no such fix or release. The current evidence supports repaired primary content in the loaded samples, with **production reliability and the remaining reading-aid/edition issues still open**.
