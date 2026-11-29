# Source review tools

Keep work-specific review tools under `<work-id>/`; keep shared validators in this directory when a second work needs them. Review source text and alignment independently. A model review never completes a required human review.

`gita/` contains the Gutenberg parser, Arnold alignment and review validators, and three offline entry points:

- `inspect-arnold-alignment.mjs <chapter>` displays the original Arnold chapter alongside canonical witnesses.
- `prepare-arnold-review.mjs --output work/review/gita/<round>` freezes a new input packet in ignored scratch and refuses an existing destination.
- `validate-arnold-review.mjs` revalidates the pinned evidence in `research/arnold-first-review/`; `--directory work/review/gita/<round>` selects another reviewed packet. `--assemble` writes that packet's combined result.

Preparation and validation never call an inference provider. Preserve original source bytes, input hashes, execution provenance and review judgments when retaining a completed review as evidence. Do not overwrite an earlier review round or promote its editorial state during cleanup.
