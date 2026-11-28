# Page Open Graph images

Status: GitHub reconciliation, PR merge and deployment complete. The Cloudflare credential is repaired and deployment through GitHub Actions succeeds. Per-page cards were explored and then dropped.

## Decision

Every page uses `public/og.png`, the existing 1200×630 OpenArtha card. A page-specific image would have to be painted while publishing, about 45,000 JPEGs and a few gigabytes of bucket storage, because the Workers Free plan allows 10ms of CPU per request and cannot draw the card on demand.

## Why the shared card was missing

The root layout already declared `/og.png`. Production does not use that layout metadata. Published HTML is built in `scripts/publication/render.tsx`, and that head had no `og:image`. Gita chapter and verse metadata also set `images` to an empty list, which removed the inherited image on any request that reached Next.

The publication head now emits `og:image`, its width, height, and alt, plus a Twitter large-image card, all pointing at `https://openartha.rittmang.xyz/og.png`. Chapter and verse metadata point at the same file instead of clearing it. Other pages inherit the layout image.

Existing immutable bucket HTML predates these tags. The Worker now uses streaming `HTMLRewriter` to add the shared image metadata to that HTML on a cache miss, updating existing image tags without duplicates. The transformed cache and weak ETag have their own version so previously cached HTML cannot hide the change. JSON, Markdown, downloads, source text and publication pins are preserved. Future publication builds emit the same metadata directly. The shared card is already the file served at `/og.png`; deployment activates the metadata for the existing publications without a corpus rebuild or bucket upload.

## GitHub reconciliation — November 28, 2026

The November multi-text reader, reading layers, V3 API and Backblaze migration were deployed directly from the shared local checkout without Git commits/pushes. The deployment receipts and Git reflog establish this: GitHub `main` remained at `62ef4a3` from October 19, and the reading-layer deployment receipt explicitly records `gitPushPerformed: false`.

The interrupted November 28 run committed the accumulated implementation as `af1cf48`, then removed generated Python bytecode in `12411c0`, but SSH push attempts failed. Both commits are now safely pushed on `feature/shared-og-image` using HTTPS. Keep the source imports, release catalogs and verification evidence in Git; generated publications remain in the existing `openartha` bucket.

The user authorized “ok so pr merge deploy”, then “pr merge deploy necessary stuff” and “continue where you leftoff”. This continues the existing approval; no renewed review prompt is needed for the same shared-card behavior. No browser or production HTTP verification is authorized in this continuation. D1, PostgreSQL, bucket objects and billing remain unchanged.

- [x] Establish local commits, remote branch state and direct-deployment history.
- [x] Push the previously unpublished Bible/Quran and bucket integration code.
- [x] Add streaming metadata for existing publications and cache/ETag invalidation.
- [x] Pass all 88 tests, including actual local workerd gzip/cache/metadata coverage; TypeScript, corpus and TEI validation, and lint (one existing warning).
- [x] Complete production build.
- [x] Create and merge [PR #2](https://github.com/rittmang/openartha/pull/2) after its validation check passed on `4059766`; merged as `636504ac301fa6f3e2989c87ad4efe2eb2d471ea`.
- [x] Deploy the merged commit and record the [deployment receipt](../../research/corpus-model/backblaze-publication/shared-og-deployment.json) without post-deployment checks.

CI now runs TypeScript and lint alongside corpus validation, tests and build. Deployment uses `--skip-build` to upload the artifact built by that same workflow.

The first attempt of the [GitHub deployment run](https://github.com/rittmang/openartha/actions/runs/46191905247) passed validation and build, then failed before upload: its stored `CLOUDFLARE_API_TOKEN` was rejected with Cloudflare authentication codes `10000` / `9109`. The local Cloudflare OAuth login remained valid for the existing account. Deploying the already-tested local build with `--skip-build` succeeded as version `8345b2e1-de9c-41ad-a96e-2d06133a3d0b` for both existing custom domains. The merged source tree exactly matches the validated PR head. That initial release used no browser or post-deployment application checks, database writes, bucket changes or billing changes. The subsequent credential repair below restores GitHub automation with a dedicated API token.

## Cloudflare credential repair

The user explicitly authorized creating the replacement token in the open Cloudflare console (“page is open do it yourself”, then “continue”). Created `OpenArtha GitHub deployment`, restricted to the existing account and `rittmang.xyz`. Its permissions are Workers Scripts Edit, Workers Observability Edit, Account Settings Read, zone Workers Routes Edit, User Details Read and Memberships Read. Unrelated storage, Pages, containers, agents, builds and tail permissions were removed from the template. The token uses the default no-expiration setting for ongoing GitHub deployments.

Saved the new value in GitHub Actions' `CLOUDFLARE_API_TOKEN`, set `CLOUDFLARE_ACCOUNT_ID` to the existing configured account, removed the temporary secret transport file, and retried the failed deployment job. Credential-console automation is separate from application verification; the public reader has not been inspected in a browser or checked after deployment.

- [x] Create and securely install the replacement Cloudflare deployment credential.
- [x] Complete the GitHub deployment retry and record its version.

[Attempt 2](https://github.com/rittmang/openartha/actions/runs/46191905247/attempts/2) passed all 88 tests, corpus/TEI validation, TypeScript, lint and production build, then deployed merged commit `636504ac301fa6f3e2989c87ad4efe2eb2d471ea` as version `deff2b8b-a07b-4784-8fca-8c2b4cb1809b`. The successful deployment command and workflow status are recorded in the existing deployment receipt. The public application was not checked after deployment. No database, bucket, subscription or billing changes were made.
