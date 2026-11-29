# OpenArtha roadmap

Current storage, delivery and contributor standards are defined in [the architecture](architecture.md) and [CONTRIBUTING.md](../CONTRIBUTING.md). Future proposals below do not authorize implementation, inference spending or infrastructure changes.

## Current — multi-text reading and V3 API

Gita, Bible and Quran use the same per-work corpus input contract. PostgreSQL owns the corpus; ordinary reading pages and JSON stream from immutable B2 publications through Cloudflare. The bounded V3 API supports edition/revision discovery, source-order reading and advanced queries. Dynamic selections and searches use read-only PostgreSQL. D1 and Drizzle have been retired from the active repository.

## V1 — raw corpus and reader

The stable release candidate contains the versioned corpus, provenance, downloads, unified search, read-only APIs, and the minimal public reader. The Bhagavad Gita is available at `/gita` within the OpenArtha multi-text shell.

## V2 — historical commentaries

The deployed `gita-commentaries-0.2.1` research preview contains all 29 supplied fields from 22 authors in Sanskrit, English, and Hindi, aligned to the 700-verse canon with explicit paratext and source checksums. It is available under `/gita/commentaries` and is licensed according to the pinned source snapshot. Stable editorial release remains gated on human review of attribution and alignment.

The maintained implementation plan expands this milestone to the full multilingual, 22-author source dataset and unified search: [`docs/plans/v2-commentaries.md`](plans/v2-commentaries.md).

## Future — BYOK curator

Add a grounded curator on Cloudflare Agents using OpenRouter OAuth PKCE. Retrieval must use the existing corpus publication and bounded read-only PostgreSQL API; any new search index needs a separately reviewed design. Provider keys and conversations are session-only and never logged or stored. Owner-funded inference, Vectorize, Workers AI, and AI Search remain excluded by default. Add a read-only remote MCP interface only in this phase.

## Future — comparative model experiment

This phase requires separate authorization and explicit manual cost approval. It must never run automatically.

- Models: `openai/gpt-5.6-sol-pro`, `anthropic/claude-opus-5`, `google/gemini-3.7-flash`, and `deepseek/deepseek-v4-pro-0813`.
- Coverage: 700 passages × 4 models × 3 isolated contexts = 8,400 raw outputs.
- Contexts: current passage only, complete containing chapter, and complete Gita. Historical commentaries are excluded from model context.
- Freeze corpus version, prompts, system instructions, model and provider identifiers, parameters, timestamps, token usage, cost, and response hashes.
- Preserve raw model output immutably; keep human and automated annotations separate.
- Evaluate blind and randomized outputs for grounding, interpretive diversity, consistency, citation accuracy, unsupported claims, and context sensitivity.
