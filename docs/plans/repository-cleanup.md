# Repository cleanup and corpus standards

Status: complete. The original cleanup shipped in PR #3; the second repository audit and shared-page neutrality follow-up shipped in PR #4 and are deployed to Cloudflare. The user confirmed local review and authorized PR, merge and deployment with “ok pr merge deploy” on November 28, 2026.

## Goal and agreed architecture

Make the repository explain and enforce the architecture in `docs/architecture.md`: reviewed sources → PostgreSQL master (`openartha` schema only) → offline immutable publication → Backblaze B2 → Cloudflare. Ordinary readers must not regain a bundled corpus or D1 dependency.

## Work

- [x] Trace runtime, import, publication, and validation dependencies; distinguish evidence from reproducible output.
- [x] Give each text the same corpus/source layout and document the contract for future texts.
- [x] Retire dead D1 code, duplicate generated exports, obsolete experiments, and commands after checking references.
- [x] Clarify data delivery boundaries and update scripts, tests, existing CI entry points, and documentation together.
- [x] Run non-browser validation and record the result and remaining limitations.
- [x] Prepare concrete local changes and contributor instructions for review before any push/deployment.
- [x] Receive user confirmation for PR creation, merge and deployment.
- [x] Commit the cleanup and open its PR.
- [x] Merge after required checks pass and complete the Cloudflare deployment.
- [x] Record the merge and deployment outcome without post-deployment application checks.

## Decisions and safeguards

- Preserve unique source, rights, checksum, review, and import evidence. Git history can retain superseded implementation and generated SQL/export duplicates.
- Do not alter hosted PostgreSQL, D1, B2 objects, release pins, credentials, subscriptions, or billing during this cleanup.
- Keep existing public URLs, payloads, approved reading content, and shared social-image behavior.
- Research receipts remain historical evidence; current operational guidance belongs in the architecture and contributor documentation.

## Audit

The initial inventory found text-specific inputs split among `corpus/gita*` and `corpus/reading-layers`, duplicate generated downloads under `public/data`, retired D1 seed/migration files, and root build commands from the former runtime. Tracing showed the D1 commentary mapper still served publication/PostgreSQL conversion, and hosted companion import reused safeguards from a completed work-removal script. Those live functions were retained separately; their obsolete SQL queries/removal operations were deleted.

## Implemented decisions

- All three works now use `corpus/works/<work-id>/manifest.json`, `records/` and `sources/`. Manifests inventory every input by role, size and SHA-256. Reading-companion preparation discovers inputs through these manifests, rather than a fixed Bible/Quran list.
- Shared runtime metadata lives in `corpus/catalogs/`; `corpus/publication/` contains the active pin only. Automated checks reject runtime imports of text bodies, archives, scratch output and retired D1 code.
- Renamed the Gita-specific runtime helper to `app/lib/gita.ts`, the pure commentary converter to `commentary-record.ts`, and shared reading entry/assembly modules to `reader.ts` and `reading-assembler.ts`. Source adapters now have clearly named `scripts/corpus/` and `scripts/import/` homes.
- Removed `db/`, all checked-in Drizzle migrations/seeds/configuration, Drizzle dependencies, D1 binding/migration commands, D1-only tests, obsolete export/seed builders, scale/prototype workers, and completed work-removal tools. Extracted the still-required hosted import safeguards to `scripts/corpus-postgres/safety.py`.
- Removed all 41 duplicate `public/data/` download bodies. Retained one current normalized commentary input per language under Gita records, with the GPL license and source evidence. Small download descriptors remain available to the `/data` page. Archive restoration and publication verify original bytes against a committed B2 checksum index; URLs and published objects are unchanged.
- Search indexes and TEI are reproducible scratch output under `work/derived/`; the app build no longer needs an asset-pruning workaround. Type checks and normal builds do not require an existing compiler cache.
- Historical reconstruction keys remain unchanged database identities. A semantic digest index and relocation map verify all preserved documents without recreating retired folders in Git. Exceptional migration replay restores only the original Gita-era inputs from pinned local Git history into scratch space; ordinary CI/builds never restore or execute legacy SQL.
- Added `CONTRIBUTING.md`, the corpus/tool/documentation indexes and durable standards in `AGENTS.md`; updated the canonical architecture and current operational links. Unique research/review receipts retain their original historical paths.
- Tracked file contents fell from 434,416,482 bytes to about 146.6 MB: **287.8 MB / 274.46 MiB removed**, with 86 fewer files at measurement. This measures the current checkout, not Git history or ignored source caches.

## Verification

- `pnpm install --frozen-lockfile`: passed with retired dependencies removed.
- `pnpm corpus:validate`: passed shared manifests, 700 Gita passage checksums, all 20,300 current commentary records and derived TEI P5 Relax NG validation.
- `pnpm test`: **84 passed**, including actual local workerd streaming/social-image checks, corpus boundaries, catalogue projections, archive restore/refusal/repair, source identity, APIs and reader regressions. D1-only tests were retired with their implementation.
- Python independent source tests: **48 passed**, using the existing checksum-pinned source cache and explicitly selected `work/corpus-model/reading.sqlite` reference snapshot. The default union snapshot had previously been pruned; no hosted data was accessed to replace it.
- TypeScript, ESLint (zero warnings), production build and whitespace checks: passed. Built client assets are about **1.8 MiB**, with no corpus `data/` directory.
- Byte comparison against pre-cleanup Git inputs: **27 retained/moved JSON/JSONL/source-lock/original files matched exactly**. Operational Markdown paths were intentionally updated.
- Offline Gita master reconstruction: **756 documents** verified against the indexed originals and relocated retained inputs. Historical replay: **110 datasets, 79,676 records, 823 source assets, 756 JSON documents and 16 logical SQL tables** verified.
- Full local Gita publication: **5,641 artifacts**, **1,251 HTML pages**, **700 passages**, **21,000 interpretations**. Independent output audit checked all object hashes and **209,403,907 bytes across 41 original downloads**. Largest ordinary object: 6,371,087 bytes, below the 8 MiB bound. No hydration bundle was introduced.
- Python operator modules load and all literal tool paths resolve after moves. The shared hosted safeguards remain importable without opening a connection.

Logs and detailed local receipts are under ignored `work/repository-cleanup/`. The generated Gita publication remains under ignored `work/publication/reading-3deab9eef94b1db4f25a23dd/` for local inspection. The temporary historical input tree was removed after replay. The disposable PostgreSQL fixture started for verification was stopped with its pre-existing state preserved.

No source text, public route, API envelope or active publication pin changed. Full Bible/Quran republication was unnecessary for this structural cleanup; their source checks and reader/API regressions passed. The Gita compiler check used the existing parity-verified offline replica; the local validation phase did not query the hosted master, upload objects, deploy, browse the application, or change subscriptions/credentials. Historical reports are intentionally not rewritten into current setup instructions.

## Publication

- User local-review confirmation and PR/merge/deploy authorization received November 28, 2026.
- Cleanup commit: `1b30b5d8b8881a709f59758b1e6c3a00ee00bdf4`.
- [PR #3](https://github.com/rittmang/openartha/pull/3) merged as `6cca28c2bf59881c67229577f7cfa3668ec15c96` after the [GitHub validation check](https://github.com/rittmang/openartha/actions/runs/46204302892) passed, with no unresolved review threads or merge conflicts.
- [Cloudflare deployment workflow](https://github.com/rittmang/openartha/actions/runs/46204428993) succeeded for the merge commit. Corpus validation, all 84 JavaScript tests, TypeScript, ESLint, production build and deployment passed in GitHub Actions. The deployment step completed at `2026-11-29T00:03:17Z`; the job completed successfully at `2026-11-29T00:03:22Z`.
- Cloudflare Worker `openartha` version: `f31c884d-3b13-46f3-a3d8-5ffcafabf6ed`. The workflow log reports the Worker and its triggers deployed successfully; the local log is retained under ignored `work/repository-cleanup/cloudflare-deployment.log`.
- Active Bible/Quran/site and Gita publication pins remain unchanged. No new local publication was uploaded or activated.
- No browser or post-deployment application checks were performed, per `AGENTS.md`. Completion is established by the deployment workflow outcome and deployment log. This documentation-only receipt is committed with `[skip ci]` to avoid another deployment.

## Second audit

Requested after deployment on November 28, 2026. Re-examine every tracked area for obsolete files, unused code/assets/dependencies, broken active instructions, inconsistent tool locations, and generated-file or corpus-boundary violations. Preserve source/provenance evidence and avoid assuming an unreferenced operator is dead. Work remains local until the concrete follow-up is ready for review; no hosted data or deployed application checks are part of this audit.

- [x] Inventory all tracked areas and examine active code/tool/documentation dependencies.
- [x] Fix verified leftovers and add proportionate regression guards.
- [x] Run relevant local checks and record findings, intentional retentions, and remaining limits.

### Findings fixed

- Removed the unreferenced early heuristic review-scoring script, the empty Next configuration, the unused author-list CSS and unused runtime exports. Removed nine unused Python imports; TypeScript now rejects unused local declarations and parameters.
- Moved Gita validators under `scripts/corpus/`, review/parsing tools under `scripts/review/gita/` and the independent V1/V2 auditor under `scripts/api/`. Updated all active callers. Review preparation writes only new packets under ignored `work/`, refuses existing destinations and leaves pinned research evidence alone. Existing Arnold evidence can still be validated independently.
- Moved the exact reviewed Bensly transcription beside the Bible source locks and added it to the work's shared input inventory. Its historical source identity and checksum stay unchanged. The separate unpublished Ramayana/Manas experimental lock now lives with its research evidence, rather than executable tools.
- Replaced the PostgreSQL operator README with current responsibilities and safeguards; retained its original migration procedures in a dated report. Moved the dated V3 verification record into `docs/reports/`. Replaced the research directory's stale operational introduction with an evidence index while retaining the complete original storage-experiment report byte-for-byte in `storage-experiment.md`.
- Corrected obsolete D1 retrieval and pending-activation statements in the roadmap/API guide. Updated `llms.txt` and product context for the three available readers. Marked superseded deployment/rename status in older milestone plans explicitly as historical.
- Added `.dev.vars*` to Git's ignored secret configuration. Git-based tests verify the documented environment/Cloudflare secret filenames are actually ignored.
- Added `pnpm repository:validate`, included by normal corpus validation and tests. It resolves aliases, path traversal, re-exports and imports before checking runtime boundaries; rejects new text-bearing/oversized catalogues and per-reference inventories; checks tool/source-lock placement, public assets, retired D1 dependencies/configuration and documentation links, including plans and reports. Work roots and input folders reject symlinks.
- The final diff review found and repaired 14 broken documentation links. Current architecture and moved-tool links resolve locally; links to retired experiments now point to exact files in pinned Git history, verified from local Git objects. Historical findings and receipts are unchanged.
- TEI schema validation now reuses its existing cache under ignored `work/cache/tei/`, matching the documented first-run behavior instead of fetching it on every validation.

### Audit evidence and local checks

- Inventoried **600 baseline tracked files** at `2b35e614ad30eefdcefbfb469cff09510180d759`; the follow-up contains **603 files**, with small guides/guards added and original evidence retained.
- Parsed/resolved **156 code modules** from **40 framework/configuration entry points**: no unresolved local imports, orphaned runtime modules or unused runtime exports remain in the static audit. Standalone operators were reviewed separately because they are explicit command-line tools, not runtime dependencies. All 39 Python modules parse; the unused-import scan is clear.
- Checked all **77 runtime source modules**, **11 catalogues** and **57 Markdown documents** with the repository guard. This includes all 46 Markdown files under `docs/`, plus root, corpus and tool guides. No active old-tool paths or obsolete migration-status strings remain in the searched maintained surfaces.
- **312 protected source, rights, catalogue, publication-pin and evidence files** match their pre-audit Git bytes, including intentional relocations. The only input-manifest change inventories the already reviewed Bible transcription. No reading body, approval label, release catalogue or active publication pin changed.
- Regenerated all **71 Bible witness-recovery references and paired Roman readings** from the relocated source into scratch: the complete 187,132-byte reading artifact matches the frozen input byte-for-byte. The unchanged research lock still parses all eight Ramayana/Manas datasets with their recorded record counts, without acquisition or database writes.
- `pnpm corpus:validate`, **87 JavaScript tests**, **48 independent Python source tests**, TypeScript with unused-declaration checks, ESLint, production build and whitespace checks passed. The source-backed Python checks use the explicitly selected existing `work/corpus-model/reading.sqlite` snapshot. After expanding documentation coverage, reran the guard and all seven repository-layout tests successfully; whitespace checks remained clear.
- Exercised the relocated review CLIs: 700 prepared records across 18 chapters; existing-output and evidence-directory refusal; source inspection; validation of all existing Arnold review records. The compatibility auditor retains explicit-origin and argument validation.

Detailed audit reports and logs are in ignored `work/repository-cleanup/second-audit-*`. No browser, hosted data operation, production request, push or deployment was used for this follow-up.

### Intentional retentions and assurance limit

Supported immutable V3 releases retain their original Gita reference inventories; new works must use database-backed reference systems, and the new guard enforces that distinction. Per-run receipts may repeat schema/metadata bytes because the separate run context is evidence. Copyright/license notices, public API specifications, public rights metadata and installed contributor skills are maintained assets, not corpus-output junk. Historical bootstrap/replay operators remain isolated recovery/audit tools with current guidance distinguishing them from onboarding future works. Ignored source caches and frozen import packages were not pruned.

No confirmed cleanup finding remains open in this audit of the current tracked tree. Static analysis, tests and source comparisons establish the checks listed above; they do not prove that no future maintainer will find another simplification or that arbitrary new code can never bypass a boundary. The first sweep missed real items; an absolute “100% nothing left” claim would exceed this evidence.

### Follow-up publication authorization

The user confirmed local review with “ok pr merge deploy” on November 28, 2026. Publish the second audit and library-neutrality changes together. Rebuild all three works and shared HTML, verify master parity read-only, stage the existing `openartha` B2 bucket, and activate the reviewed immutable pin through a checked PR and Cloudflare deployment. No browser or post-deployment application checks are authorized or planned. Publication and deployment are complete; the follow-up receipt is recorded below.

Publication validation found a stale chapter-cache entry retaining the Quran tafsir source-lock path from before the folder migration. The cache key used the unchanged layer release ID; it now includes the complete layer-manifest checksum. The SQL-backed exact-reading assertion refused the stale build before upload. Regeneration must preserve every reading byte except the reviewed source-lock path relocation in source metadata.

Follow-up publication is ready for PR: `reading-6fa606dc520a5e9b84e6f24e` rebuilds every work and shared page. All 96,806 objects were staged and independently inventoried in the existing `openartha` bucket. The local pin is installed; corpus validation, 87 JavaScript tests, TypeScript, ESLint, production build and repository guards pass. The independent output audit verified 589,201 text hashes, preserved original downloads and neutral navigation on all 46,834 HTML pages. The source-lock path relocation is the only reading-JSON metadata difference. See the [website milestone](multi-text-website.md) for the complete publication receipt. PR #4 is merged and Cloudflare deployment succeeded; the follow-up receipt is recorded below.

### PR #4 CI portability correction

The first validation run on `07e7464` failed because 22 historical Quran screenshot/observation links targeted ignored `work/` files present on the maintainer machine but absent in a fresh checkout. The link guard previously checked local existence alone. Those references now explicitly identify local-only evidence as code paths, with observation text and original paths preserved. The guard now requires relative Markdown link targets to be tracked files/directories as well as locally present. A regression fixture checks that an existing ignored artifact is rejected while tracked file/directory links pass. Validation passed in an isolated Git-index fixture copied from repository files with no local `work/` artifacts or credentials: full corpus validation and all **88 JavaScript tests**, including the new ignored-file regression. ESLint, focused repository tests and whitespace checks pass. The temporary checkout was removed after verification; logs remain under ignored `work/library-neutrality/ci-fix-*`. The subsequent PR validation check passed on `2318fdc`; staged publication bytes and pin were unchanged by this CI correction.

### Deployment receipt — November 29, 2026 UTC

- [PR #4](https://github.com/rittmang/openartha/pull/4) merged the verified head `2318fdc48fa5cfa5e2e0bd2f5a936cfb4db21c43` as `3eae1a5d0336ca777db1de27956745bee03be0ab`, after [validation](https://github.com/rittmang/openartha/actions/runs/46227864856) passed with no conflicts or unresolved review threads.
- [Cloudflare deployment workflow](https://github.com/rittmang/openartha/actions/runs/46227959063) succeeded for that exact merge commit. Corpus validation, all **88 JavaScript tests**, TypeScript, ESLint, production build and deployment passed in Actions.
- The deploy step completed at `2026-11-29T05:11:22Z`; the job completed at `2026-11-29T05:11:25Z`. The log confirms Worker `openartha` and its triggers deployed successfully, with version **`a3481a14-0c79-442d-861c-81073d8db982`**.
- Active site, Gita, Bible and Quran publication: `reading-6fa606dc520a5e9b84e6f24e`. All 96,806 immutable objects were staged and verified before activation. This includes the rebuilt homepage, shared pages, interpretations hub and shared navigation inside every reading page.
- Deployment completion is established by workflow status and deployment logs. No browser or post-deployment application requests were performed, per `AGENTS.md`. Hosted databases, billing and subscriptions were unchanged. Local workflow JSON/logs and publication receipts remain under ignored `work/library-neutrality/` and `work/publication/reading-6fa606dc520a5e9b84e6f24e/`.
- This documentation-only receipt is committed with `[skip ci]` to avoid another deployment.

