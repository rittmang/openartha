# Independent production Quran visual recheck

Date: 2026-11-16, approximately 06:10–06:17 UTC (November 15 Pacific). Site: https://openartha.rittmang.xyz. Read-only review, independently performed by `/root/live_quran_visual_recheck`.

## Verdict

**Cannot confirm that the live reader is consistently complete.** Successfully loaded Quran samples show the intended Arabic → Roman → English → interpretations structure, including the longest ayah and a restored opening basmala. However, several other live reading pages failed entirely: four visits rendered an unavailable-reading fallback and four returned Cloudflare Error 1102. A later controlled retry recovered. Intermittent recovery does not erase these failures.

The visible failures are availability/rendering failures, not evidence that the underlying stored verse strings are absent. No production configuration, code, data, credentials, billing, or deployment was changed during this audit.

## Method and scope

- The current user explicitly requested independent browser inspection. This scoped read-only browser authorization superseded the repository's general no-browser/post-deployment-check default.
- Used shared T3 `preview_*` tools throughout: `preview_status` first; a fresh private tab with `reuseExistingTab:false`; only that returned tab was operated. No fallback browser was needed. The audit tab was closed after evidence collection.
- Inspected actual screenshots and browser-rendered content. Read-only page evaluation supplied DOM text, section geometry, HTTP status, navigation timing, and horizontal-overflow measurements.
- Desktop CSS viewport: 1280×800. Mobile CSS viewport: **390×844**, confirmed by `innerWidth=390` and `document.documentElement.scrollWidth=390`; genuine CSS resizing, not cropped desktop screenshots.
- **12 distinct URLs visited:** two Gita comparison pages, nine Quran detail pages, and one Quran chapter. **15 total visits:** 13 Quran and two Gita, including retries. **35 screenshots saved**; repeated fallback screenshots are retained as evidence, not counted as successful layer inspections.
- Of the 13 Quran visits, five loaded content and eight failed. Four distinct Quran URLs loaded successfully at least once; six never loaded successfully during this audit.
- Requests were stopped when independent reviewers observed repeated resource errors. Only a minimum mobile/chapter check and one parent-coordinated final retry followed; subsequent mobile inspection only scrolled the already-loaded page.

## Successfully loaded samples

| URL | Visible result |
| --- | --- |
| `/gita/1/1` | Desktop comparison: established verse layout, original Sanskrit section and source/review heading. |
| `/gita/1` | Desktop comparison: established chapter card layout. |
| `/quran/1/1` | Desktop: Arabic basmala; `Bismillāhir-raḥmānir-raḥīm`; English translation. Browser DOM also contained two translations, actual Tazkirul Quran commentary, and translator notes. Roman and English sections were visually inspected. |
| `/quran/2/282` | Desktop and 390px: Arabic, Roman, English inspected at beginning/middle/end; all three text endings present. Actual independent Tazkirul tafsir and translator notes visible. No horizontal overflow, clipped text container, placeholder, or visible missing-glyph boxes observed. |
| `/quran/1/7` | Two earlier desktop failures; later 390px retry loaded Arabic, Roman, English and interpretations in DOM. Screenshot visually confirms original and Roman. Multi-ayah tafsir is explicitly labelled `Commentary on 1:2–1:7` in DOM; its entire body was not visually inspected. |
| `/quran/112` | Mobile chapter: opening basmala visibly has Arabic, Roman and English. Explicitly labelled `Opening basmala · Unnumbered`; explanation preserves numbered ayahs. DOM contains all four ayah cards with Arabic/Roman/English and detail links. Initial chapter/basmala screenshot inspected; lower cards were not scrolled into view before requests stopped. |

The long 2:282 reading visibly ends in Arabic `وَٱللَّهُ بِكُلِّ شَىْءٍ عَلِيمٌ`, Roman `wallāhu bikulli shayʾin ʿalīm`, and English “And Allāh is Knowing of all things.” The tafsir begins with cash transactions/debt, continues through written proof and witnesses, and ends with concealing evidence. The translator note identifies this as Āyat ad-Dayn, the longest verse. Desktop and mobile screenshots confirm that the long content can be scrolled through without truncating its end.

Roman reading aids are visibly attributed and labelled machine-generated/unreviewed. This audit checks visible presence and layout; it does **not** certify Arabic recitation, transliteration accuracy, or all 6,236 ayahs through expert linguistic review.

## Failures and retries

| URL | Observed result | Evidence/timing |
| --- | --- | --- |
| `/quran/1/7` first desktop visit | Full-page fallback: “This reading is temporarily unavailable. Please try again shortly.” and “Return to contents.” No reading layers. | Screenshot saved. Initial document observed in browser network as HTTP 200 at 06:12:18 UTC. |
| `/quran/1/7` desktop retry | Same full-page fallback, still no reading layers. | HTTP **200**, navigation **6,578.5 ms**, approximately 06:12:56 UTC. |
| `/quran/2/1` | Same unavailable-reading fallback, no Arabic/Roman/English. | HTTP **200** in browser network, approximately 06:12:25 UTC. |
| `/quran/2/2` | Same unavailable-reading fallback, no Arabic/Roman/English. | HTTP **200**, navigation **6,418 ms**; `cfWorker` server timing **6,352 ms**, approximately 06:12:32 UTC. |
| `/quran/2/255` | Cloudflare **Error 1102 — Worker exceeded resource limits**. No site reading. | HTTP **503**, **96.5 ms**; 06:13:31 UTC; Ray `a5b459a93a2a6807`. |
| `/quran/9/1` | Same Cloudflare Error 1102. | HTTP **503**, **125.8 ms**; 06:14:03 UTC; Ray `a5b45a6dbf0c6807`. |
| `/quran/27/30` | Same Cloudflare Error 1102. | HTTP **503**, **86 ms**; 06:14:03 UTC; Ray `a5b45a6f7f1b6807`. |
| `/quran/36/1` | Same Cloudflare Error 1102. | HTTP **503**, **105.5 ms**; 06:14:03 UTC; Ray `a5b45a70ef376807`. |
| `/quran/1/7` later mobile retry | Recovered complete detail content. | HTTP **200**, **6,355.5 ms**. This was the third visit to that URL. |
| `/quran/112` mobile chapter | Loaded restored basmala and chapter content. | HTTP **200**, **2,708.6 ms**. |
| `/quran/2/282` coordinated final mobile retry | Loaded complete reading. Parent coordinated this request with a read-only Worker tail. | Request 06:15:22–06:15:25 UTC; HTTP **200**, **3,378.9 ms**. No more network reads after this visit. |

Returning HTTP 200 for the unavailable-reading fallback also makes a status-only smoke test insufficient: the document may load successfully while all reading content is missing. The Worker error is a material production failure regardless of whether a later retry succeeds. Its underlying cause is not established by these screenshots alone.

## Evidence

Screenshots are retained as local-only audit artifacts under ignored `work/reading-layers/production-visual/quran/`. They are not included in a Git checkout or CI; the paths below identify that original local evidence, rather than repository links.

- Desktop long-ayah original start (`work/reading-layers/production-visual/quran/quran-2-282-desktop-arabic-start.png`), original end (`work/reading-layers/production-visual/quran/quran-2-282-desktop-arabic-end.png`), Roman (`work/reading-layers/production-visual/quran/quran-2-282-desktop-roman.png`), English end (`work/reading-layers/production-visual/quran/quran-2-282-desktop-english-end.png`).
- Desktop tafsir beginning (`work/reading-layers/production-visual/quran/quran-2-282-desktop-tafsir-start.png`), tafsir ending and translator note (`work/reading-layers/production-visual/quran/quran-2-282-desktop-tafsir-end.png`).
- Mobile long-ayah original start (`work/reading-layers/production-visual/quran/quran-2-282-mobile-final-retry.png`), original end (`work/reading-layers/production-visual/quran/quran-2-282-mobile-arabic-end.png`), Roman end (`work/reading-layers/production-visual/quran/quran-2-282-mobile-roman-end.png`), English end (`work/reading-layers/production-visual/quran/quran-2-282-mobile-english-end.png`), tafsir start (`work/reading-layers/production-visual/quran/quran-2-282-mobile-tafsir-start.png`), tafsir ending (`work/reading-layers/production-visual/quran/quran-2-282-mobile-tafsir-end.png`).
- Restored mobile chapter opening basmala (`work/reading-layers/production-visual/quran/quran-112-mobile-chapter.png`).
- Unavailable 1:7 (`work/reading-layers/production-visual/quran/quran-1-7-desktop-top.png`), unavailable 2:1 (`work/reading-layers/production-visual/quran/quran-2-1-desktop-top.png`), unavailable 2:2 (`work/reading-layers/production-visual/quran/quran-2-2-desktop-top.png`), recovered 1:7 at 390px (`work/reading-layers/production-visual/quran/quran-1-7-mobile-retry.png`).
- 2:255 resource error (`work/reading-layers/production-visual/quran/quran-2-255-desktop-resource-limit.png`), 9:1 resource error (`work/reading-layers/production-visual/quran/quran-9-1-desktop-top.png`), 27:30 resource error (`work/reading-layers/production-visual/quran/quran-27-30-desktop-top.png`), 36:1 resource error (`work/reading-layers/production-visual/quran/quran-36-1-desktop-top.png`).
- Browser observations (`work/reading-layers/production-visual/quran/browser-observations.json`) retains DOM, timing and status for the latter recorded visits. Earlier observations are documented in the table and screenshots; the JSON is not a complete visit log.

## Remaining verification

Cannot verify chapter 2 continuation/range labels, chapter 9's deliberate lack of opening basmala, or all 112 basmalas visually from this interrupted audit. Planned detail samples 55:13, 96:1, 112:1 and 114:6 were not visited. Surah 112's basmala fix is visually confirmed for that sample; this is not a corpus-wide browser confirmation.

Re-run the unvisited samples and failed routes after the production availability issue is resolved. Successful loaded samples support the reading-layer remediation, but the current production audit **does not pass**.
