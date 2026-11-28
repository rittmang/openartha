# Official WEB 2 Esdras English source recovery

Date: 2026-11-15. Source HTTP downloads, static source inspection and offline checks only; no browser or database writes.

The older frozen WEB XML contains a genuine incomplete source sentence in **2 Esdras 7:36**:

```xml
the furnace of
<f caller="+"><ft>Lat.</ft><fqa>Gehenna.</fqa></f>
shall be showed
```

*Gehenna* occurs solely in an alternate-reading footnote, not in its verse body. The existing importer correctly retained that distinction; the missing body noun was not dropped by the page renderer or a supported inline tag.

Three official current eBible exports independently contain the complete wording:

> The furnace of hell will be shown, and near it the paradise of delight.

The complete official **World English Bible Classic, 2020 stable text edition** is public domain. The acquired exports and their source files are dated **13 November 2026**. `copr.htm` explicitly describes the stable edition and dedication to the public domain. Current official [USFX](https://ebible.org/Scriptures/eng-web_usfx.zip), [USFM](https://ebible.org/Scriptures/eng-web_usfm.zip), and [2 Esdras 7 HTML source](https://ebible.org/eng-web/2ES07.htm) bytes are SHA-256 pinned in `scripts/reading-layers/bible-web-recovery.lock.json`.

`corpus/reading-layers/bible-web-recovery.json` adds the **whole 2 Esdras book** as a separate preferred English companion, source ID `web-classic-2020-2es-current`. Importing the whole published book avoids producing a synthesized WEB text by selectively filling old sentences from footnotes or other editions. The older frozen WEB book and all its notes remain unchanged for comparison.

All **944** verse bodies across **16** chapters were independently projected from XML USFX and flat-marker USFM. All bodies agree exactly after declared layout-whitespace normalization; their canonical reference set exactly matches the frozen 944 references. The XML parser retains `bk` inline body words and treats `f`/`x` as separate apparatus. The independently implemented USFM parser removes balanced note spans and formatting markers while retaining body words and punctuation. Both source tag/marker vocabularies and source counts are constrained, so unknown markup fails generation.

The new companion retains **90 footnotes and one cross-reference** in per-reading `sourceNotes` metadata, including the source XML markup, plus the unchanged source archives. **919** verse bodies differ from the much older frozen source, including later wording/style corrections. The source identity and date are explicit; the new text is not represented as byte-identical to the frozen edition.

```sh
python3 scripts/reading-layers/bible_web_recovery.py acquire
python3 scripts/reading-layers/bible_web_recovery.py generate
```

Generation is offline, checks every source hash, verifies USFX/USFM agreement for all 944 readings, and fails if source or canonical inventories differ. The machine-readable receipt is `research/corpus-model/bible-web-recovery-verification.json`.
