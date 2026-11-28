# Independent verification of frozen WEB display separators

Date: 2026-11-15. Read-only frozen SQLite and pinned source XML inspection; no browser or stored-source changes.

An independent raw XML parser projected all **37,654** canonical WEB verse bodies, retaining supported inline body text and excluding `f`/`x` apparatus and `vp` printed numbers. Every non-whitespace character matches the stored frozen verse bodies. **219** references have missing display separators where body units were split at source blocks or notes.

The proposed display-only policy matches the raw source exactly for **all 37,654 references**, after ordinary layout-whitespace normalization:

1. Consider a separator only when neither adjacent stored body boundary already has whitespace.
2. Insert a newline when both nonempty `metadata.block` identities differ, or a side has source `qs` context (such as Selah).
3. Otherwise insert one space when a note with the same canonical reference has its source ordinal strictly between the adjacent body unit ordinals, and the next body begins with a Unicode letter, number or **initial quotation punctuation (`Pi`)**.
4. Keep closing quotation punctuation (`Pf`) attached; stored units and notes remain unchanged.

The audit found **182 block/Selah separators** and **79 note-boundary spaces across 76 references**, leaving **zero body mismatches** and introducing **zero false-positive joins**.

The letter/number predicate alone leaves one mismatch, **Revelation 1:8**. Stored ordinal 58432 ends `” says the Lord God,`; note 58433 intervenes; ordinal 58434 begins `“who is and who was...`. The opening double quotation mark requires the `Pi` category. The earlier boundary before closing `”` correctly gets no added space.

Representative changed-block cases are Deuteronomy 32:22 (`q-2227` ends `Sheol,`; `q-2228` begins `devours`), Numbers 7:13 (`p-1498` ends `shekels,`; `p-1499` begins `one silver bowl`), and Job 14:13. Same-block note cases include Matthew 4:10 (`me,` / `Satan!`), Matthew 5:18 (`letter` / `or one tiny pen stroke` / `shall`), and Matthew 7:14 (`How` / `narrow`).

The source-bound machine-readable receipt and all insertion sites are retained in `research/corpus-model/bible-web-display-separator-verification.json`. This receipt validates the proposed rule against frozen source evidence; implementation and actual HTTP rendering are verified separately by the parent task.
