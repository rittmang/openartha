# Independent Quran reader audit

Date: 2026-11-15. Auditor: `/root/visual_quran`. Read-only audit; no application or corpus changes.

The numbered Quran readings sampled contain the complete Arabic, Roman aid and English witness. I found a real missing-layer case in the **unnumbered chapter-opening basmala**, and a substantial difference in commentary coverage from the Gita. I did not establish truncation of the sampled numbered ayahs.

## Browser evidence and method

The user explicitly requested independent browser inspection, overriding the project's usual no-browser instruction for this audit. I opened my own T3 preview tab, inspected browser DOM text and layout at 1280px and 375/390px, and attempted `preview_snapshot` repeatedly. All snapshots timed out with `Preview automation snapshot timed out after 15000ms.`

Following those failures, isolated headless Google Chrome sessions captured actual browser screenshots, which I opened and visually inspected. A fresh temporary Chrome profile was used for each capture. The mobile image was recaptured with CDP `Emulation.setDeviceMetricsOverride` at a verified 390px layout viewport: Chrome's plain `--window-size=390,...` initially produced a cropped image despite the application fitting a real 390px viewport, so that first image was replaced rather than treated as an application defect.

Screenshots:

- `work/reading-layers/visual-browser/quran-gita-baseline.png` — `/gita/1/1`, 1440px. Original, IAST, English, 30-reading interpretation section.
- `work/reading-layers/visual-browser/quran-basmala-desktop.png` — `/quran/112`, 1440px. Arabic-only unnumbered opening above four complete three-layer cards.
- `work/reading-layers/visual-browser/quran-basmala-mobile.png` — `/quran/112`, verified 390px. Same missing opening layers; numbered cards fit and remain readable.
- `work/reading-layers/visual-browser/quran-long-2-282.png` — `/quran/2/282`, 1440px. Long Arabic and Roman text wrap without clipping; English continues farther down the page.
- `work/reading-layers/visual-browser/quran-short-2-1.png` — `/quran/2/1`, 1440px. Legitimately short disconnected letters.
- `work/reading-layers/visual-browser/quran-final-114-6.png` — `/quran/114/6`, 1440px. Final ayah and source-attributed interpretation entries.

DOM samples: `/gita/1/1`, `/gita/1`; Quran details `1/1`, `1/7`, `2/1`, `2/2`, `2/255`, `2/282`, `9/1`, `27/30`, `36/1`, `55/13`, `96/1`, `112/1`, `114/6`; chapters `1`, `2`, `9`, `112`; chapter 2 continuation beginning at ayah 51. These DOM inspections supplement actual screenshot inspection, rather than serving as visual evidence themselves.

## Findings

### 1. Missing Roman and English layers for the unnumbered chapter opening — medium

On `/quran/112` and `/quran/2`, the opening basmala shows Arabic plus a source-record link. It has neither Roman text nor English. In contrast, the identical phrase at numbered `/quran/1/1` has both `Bismillāhir-raḥmānir-raḥīm` and the Noor translation. This leaves a reader unable to read Arabic without the promised help at the opening of 112 chapters.

Root cause: `app/lib/reader-data.ts:107` prepends a bare source unit without reading layers; `components/text-reader.tsx:80` deliberately renders only `item.text` for those unnumbered items. `scripts/reading-layers/quran.py` covers numbered ayahs only. This is a representation/data-contract omission, not truncated Arabic. Keep these openings unnumbered and preserve the special absence at surah 9; add separately attributed Roman/English representations to the unnumbered opening, without shifting ayah references or silently presenting it as 1:1 of each surah.

### 2. No independent tafsir and sparse translator notes — medium content gap

The Gita baseline says 30 readings. The Quran has two English witnesses everywhere, and translator notes where the publishers supply them. Across the pinned artifact, 1,613 ayahs have Noor note blocks and 2,216 have Rowwad blocks; 2,568 unique ayahs have at least one block. **3,668 of 6,236 ayahs have no translator notes, and none has an independently sourced tafsir edition.** For example `/quran/27/30` and `/quran/96/1` show only the two translations in Interpretations. The large shared heading “Compare translations and commentaries” can imply a richer collection than exists at these references, although the small explanatory footer correctly distinguishes translator notes from tafsir.

Root cause is source coverage rather than rendering loss. Complete Arabic/Roman/English coverage does not meet the Gita's depth of interpretation. A remedy requires acquiring a licensed, attributable tafsir with an actual coverage audit; repeated translations or generated filler do not fill this gap. Until then, show the available interpretation kinds/count and an explicit statement where independent commentary has not been imported.

### 3. Chapter pagination can look like an incomplete chapter — low to medium

`/quran/2` announces “286 ayahs” while rendering ayahs 1–50. “Continue reading” appears only after the 50th card, with no visible “showing 1–50 of 286” near the heading. The Gita baseline renders all 47 chapter-one verses, so readers comparing the two may reasonably infer the Quran stops early. The continuation correctly renders 51–100 with no duplicate basmala.

Root cause: `components/text-reader.tsx:49` bounds pages at 50 and `:75` displays only the total, while `:96` places the continuation below the cards. Expose the displayed range and continuation near the heading as well. This is navigation clarity, not missing stored ayahs.

### 4. Roman reading is an unreviewed aid, not Gita-equivalent verification — quality limitation

All 6,236 Roman strings exist and none contains Arabic-script characters. The source is explicitly machine-generated from Kemenag Arabic with connected-reading/pausal rules, while the displayed original is Tanzil Uthmani. The UI discloses the machine generation. Numbering checks and exact copying do not verify phonetic correctness or establish a character-for-character derivation from the displayed Arabic witness. No qualified recitation review was performed in this audit. Preserve the honest attribution and review status, and commission or acquire a reviewed Roman witness before claiming pronunciation completeness or scholarly verification.

## Cases that are complete rather than broken

- `/quran/2/1`: Arabic `الٓمٓ`, Roman `Alif lām mīm`, English `Alif, Lām, Meem.[7]`. These are the full numbered ayah, not the beginning of a truncated sentence.
- `/quran/36/1`: Arabic `يسٓ`, Roman `Yā sīn`, English `Yā, Seen.[1260]`; similarly complete short letters.
- `/quran/96/1` English ends with a dash and `/quran/27/30` with a comma because the publisher's sentence continues across ayahs. The browser matches the raw publisher XML. Do not insert text from the next ayah to make each verse appear to be a full sentence.
- `/quran/9/1` has no opening basmala, as required; `/quran/27/30` retains the basmala embedded inside its numbered text.
- `/quran/2/282` retains all 1,173 Arabic, 974 Roman and 1,366 English characters in the browser. At 375px, each layer's scroll size matches its displayed box; document width is 375px. At 390px, `/quran/112` has a one-column grid and document width of 390px. No clipping was found after using a correctly emulated viewport.

## Independent preservation checks and limits

I parsed the pinned **raw** Tanzil XML, Roman JSON and both publisher XML files, rather than treating PostgreSQL-to-UI equality as source correctness. Each has all 6,236 numbered keys. All committed Roman/primary-English/parallel-English strings match those raw source strings. The browser text of the sampled detail pages, including the longest ayah's beginning and end, matches these witnesses. This verifies preservation of the selected witnesses; it does not independently validate the Roman generator's recitation rules or adjudicate theological authority.

No production database, source files, application code, or other agent's browser tab was changed. Screenshots and this report are the only durable outputs.
