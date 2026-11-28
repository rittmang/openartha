# Independent Quran browser audit after Backblaze activation

Date: November 16, 2026 Pacific / November 17, 2026 UTC, approximately 05:13–05:19 UTC. Target: https://openartha.rittmang.xyz. Independent reviewer: `/root/visual_quran_b2`. Release identified by the parent: `d71d650b-82ba-4bd4-b9e9-251318b0edd9`.

**Pass for the inspected reading layers, responsive rendering and ordinary navigation.** All 22 Quran document navigations succeeded with HTTP 200 and populated reading content. No Cloudflare 1102 page or whole-reading unavailable fallback appeared. The formerly failed routes now loaded successfully during this audit. This is a bounded production browser sample, not a guarantee of every ayah or future availability.

The current explicit user request authorized independent visual browser inspection for this scoped audit, superseding the repository's default browser/postdeployment-check restriction. The reviewer changed no application code, corpus, hosted database, publication, deployment or billing setting.

## Method and scope

- Read the earlier Quran and aggregate production visual reports and the Backblaze publication report before inspecting the live site. Findings below come from this new browser session, not those earlier HTTP checks.
- Used T3 shared `preview_*` browser tools exclusively for live inspection: status first, then a fresh tab with `reuseExistingTab:false`; operated and closed only that returned tab. No curl, fetch, web retrieval, alternative browser or direct B2 request was used.
- Inspected actual screenshots at 1280×800 and 390×844 CSS pixels. Mobile DOM readings confirmed `innerWidth=390` and document width 390; saved mobile PNGs are 780×1688 device pixels. CSS resize initially reported an old viewport in its immediate tool return; the next DOM evaluation and screenshot confirmed the effective 390px viewport.
- Read-only DOM evaluation supplemented screenshots with section text, geometry, navigation response status and timing. Browser timing includes cache effects and is not a measurement of Worker CPU.
- **18 distinct Quran URLs:** 10 detail URLs, three first chapter pages, and five continuation URLs for surah 2. **22 Quran navigations**, including revisits and internal link navigation. One additional Gita comparison URL/navigation makes 19 distinct site URLs and 23 document navigations in total.
- **71 screenshots** are retained, including source/interpretation footers and two screenshots of the unchanged chapter after a rejected automation action. Those rejected actions are not counted as document navigations or successful verse visits.

## Detail pages actually inspected

Every detail row below visibly had Arabic original, Roman reading aid and English in the Gita-like ordered layout, with attributed translation/tafsir sections in the rendered document. The longest reading received the full scrolling inspection described separately.

| URL | CSS viewport inspected | Navigations and browser duration | Observation |
| --- | --- | --- | --- |
| `/gita/1/1` | 1280×800 | 200, 91.7 ms | Comparison screenshot: established Sanskrit-first verse layout, section dividers and review badge. |
| `/quran/1/7` | 1280×800 and 390×844 | 200, 344.3 ms; repeated visit 200, 62.5 ms | Previously unavailable route now has all three primary layers. Mobile interpretation, notes and source/footer samples also inspected. |
| `/quran/2/1` | 1280×800 | 200, 263.1 ms; PREVIOUS return 200, 24.1 ms | Arabic abbreviated letters, `Alif lām mīm`, English letter names, and explanatory tafsir/notes. |
| `/quran/2/2` | 1280×800 | 200, 300.8 ms | Complete original/Roman and attributed English. English ends with the source edition's continuation punctuation; this is not CSS truncation. |
| `/quran/2/255` | 1280×800 | 200, 60.8 ms | Former 1102 route now shows all Arabic, Roman and English through the final “Most High … Most Great” clause. |
| `/quran/2/282` | 1280×800 and 390×844 | 200, 625.8 ms; mobile chapter-link revisit 200, 90.1 ms | Longest ayah: all primary layers and real tafsir inspected to their ends on both layouts. |
| `/quran/9/1` | 390×844 | 200, 343.2 ms; chapter-link revisit 200, 131.2 ms | Former 1102 route now renders all layers. |
| `/quran/27/30` | 390×844 | 200, 222.8 ms | Embedded basmala retained inside the ayah's Arabic, Roman and English; no stripped phrase. |
| `/quran/36/1` | 390×844 | 200, 301.8 ms | Former 1102 route now renders Arabic letters, `Yā sīn`, and English letter names, with source notes. |
| `/quran/112/1` | 390×844 | 200, 273.9 ms | All primary layers populated; source and machine-derived aid labels visible. |
| `/quran/114/6` | 390×844 | 200, 211.6 ms | Final ayah populated: Arabic, `Minal-jinnati wan-nās`, English “From among the jinn and mankind.” |

All entries use the origin `https://openartha.rittmang.xyz`. Full exact URLs, timestamps, DOM text, viewport measurements and navigation observations, including every continuation cursor, are retained in [browser-observations.json](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/post-b2-visual/quran/browser-observations.json).

## Chapters and actual link interactions

| URL/page | CSS viewport | Result | Visible inspection |
| --- | --- | --- | --- |
| `/quran/112` | 390×844 | 200, 216.1 ms | Opening basmala has Arabic, Roman and English, explicitly unnumbered; all four numbered cards inspected by scrolling, each with the same three layers. |
| `/quran/9` | 390×844 | 200, 234.9 ms | Chapter starts at ayah 9:1 without an added opening basmala. First card has all three layers. |
| `/quran/2`, first page | 390×844 | 200, 76.3 ms | Range 1–50 of 286 and complete unnumbered Arabic/Roman/English basmala. |
| `/quran/2`, continuation 50 | 390×844 | 200, 292.0 ms | Actual Continue link opens range 51–100; 50 rendered cards. |
| `/quran/2`, continuation 100 | 390×844 | 200, 401.3 ms | Actual Continue link opens range 101–150; 50 cards. |
| `/quran/2`, continuation 150 | 390×844 | 200, 299.6 ms | Actual Continue link opens range 151–200; 50 cards. |
| `/quran/2`, continuation 200 | 390×844 | 200, 436.7 ms | Actual Continue link opens range 201–250; 50 cards. |
| `/quran/2`, continuation 250 | 390×844 | 200, 237.2 ms | Actual Continue link opens range 251–286; final 36 cards and no further Continue link. Fully scrolled long 2:282 card. |

Actual NEXT links worked from 1:7 → 2:1 → 2:2, and PREVIOUS worked from 2:2 → 2:1. A fresh snapshot's chapter link opened 9:1 from chapter 9. The final chapter 2 page's actual **Read ayah** link opened the dedicated 2:282 detail view. Pagination was followed by clicking each successive rendered Continue link, not by constructing cursor URLs. The continuation DOM checks found three nonempty text paragraphs in each of their 236 cards; visual checks sampled each page's heading/first card and fully inspected 2:282, rather than claiming every card was linguistically read.

## Longest ayah and interpretations

On desktop and mobile, 2:282's primary Arabic, Roman and English were scrolled with overlapping screenshots from beginning to end. The endpoints were visibly present:

- Arabic ends `وَٱللَّهُ بِكُلِّ شَىْءٍ عَلِيمٌ`.
- Roman ends `wallāhu bikulli shayʾin ʿalīm`.
- English ends “And Allāh is Knowing of all things.”

Its Tazkirul Quran tafsir begins with cash transactions and contracting debt, continues through written evidence and witnesses, and ends with withholding evidence being like witnessing one's own crime. The full tafsir was inspected through this ending in both layouts. Its independent author/translator, group mapping note, source link and checksum are visible; the separate Rowwad translator note identifies Āyat ad-Dayn as the longest verse. The interpretations footer distinguishes translator notes from independent commentary. Edition/source and reading-aid footers remain accessible below it.

DOM geometry agrees with the screenshots: primary text and tafsir have visible overflow, no line clamp and content heights that accommodate their strings. At 390px, the detail Arabic/Roman/English heights were approximately 1742/985/1957 CSS px; the tafsir was 1199px. The corresponding chapter 2:282 card was 3060px tall and retained all three endings. No horizontal overflow, ellipsis truncation, clipped fixed-height reading container, blank layer or missing-glyph box was observed in these samples.

Representative screenshots:

- [Desktop Arabic ending and Roman start](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/post-b2-visual/quran/quran-2-282-desktop-y1300.png), [Roman ending](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/post-b2-visual/quran/quran-2-282-desktop-y1950.png), [English ending](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/post-b2-visual/quran/quran-2-282-desktop-y4550.png).
- [Mobile Arabic ending](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/post-b2-visual/quran/quran-2-282-mobile-y1950.png), [Roman ending](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/post-b2-visual/quran/quran-2-282-mobile-y2600.png), [English ending](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/post-b2-visual/quran/quran-2-282-mobile-y5200.png), [tafsir ending](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/post-b2-visual/quran/quran-2-282-mobile-y10950.png).
- [Unnumbered chapter 112 opening](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/post-b2-visual/quran/quran-112-mobile-top.png), [chapter 9 without added basmala](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/post-b2-visual/quran/quran-9-mobile-opening-without-basmala.png), [final surah 2 pagination range](/Users/ritomgupta/Desktop/Others/openartha/work/reading-layers/post-b2-visual/quran/quran-2-mobile-page6.png).

## Errors, objections and limits

No application navigation failed, so no eventual successful retry is hiding an earlier application error in this session. Two browser automation click attempts with nonunique chapter href selectors were rejected by the tool and left the chapter unchanged; using a fresh aria-ref or unique accessible Read ayah target succeeded. An initial unbounded Gita DOM dump exceeded the tool's 64KB response cap; a bounded evaluation succeeded. These tool errors are explicitly recorded in the evidence and are not site availability failures.

The earlier report's unavailable-reading and 1102 defects were **not reproduced** on the revisited routes. All 22 Quran navigation timings were approximately 24–626ms in this session. This observation does not prove that resource errors are impossible at other routes, cache states, traffic levels or times, and supplies no independent Worker CPU/quota measurement. The parent collected any Worker-tail evidence separately.

Primary layer completeness should not be confused with expert pronunciation review: Roman aids remain visibly labelled machine-generated and unreviewed, and recitation instruction is explicitly outside their scope. English punctuation can continue a sentence or quotation across ayahs. Arabic source text is attributed to Tanzil; its rights and verbatim-text conditions remain visible. This audit does not certify all 6,236 ayahs, all 112 basmalas, theological interpretation or phonetic accuracy. Quran currently offers two English translations plus one independent Tazkirul tafsir and translator notes; its variety of commentaries remains narrower than Gita's 30 readings.

**Independent conclusion:** no remaining missing-layer, clipping, whole-reading fallback or 1102 objection was found in this inspected Quran scope. A clean statement should be limited to the tested pages and session, with the linguistic-review and commentary-breadth limits retained.
