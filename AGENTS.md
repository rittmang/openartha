# Project instructions

## Planning artifacts

- For every planning request, create or update a Markdown plan under `docs/plans/` before replying.
- Keep scope changes, decisions, blockers, and completion state in the relevant plan file so the project does not depend on chat history.
- Prefer one maintained plan per milestone instead of creating duplicate planning documents.

## Corpus and data boundaries

- Follow `docs/architecture.md`, `corpus/README.md` and `CONTRIBUTING.md` for storage, folders and adding texts.
- Every work uses `corpus/works/<work-id>/manifest.json`, `records/` and `sources/`. Keep editions, commentaries and witnesses inside their work; update and validate the shared input inventory after reviewed input changes.
- PostgreSQL is authoritative. Runtime code may import only small corpus catalogues and publication pins; ordinary reads use immutable B2 artifacts. Do not import frozen text bodies or offline tools into the app.
- Generated SQL, exports, indexes, caches, local databases and publication bodies belong in ignored `work/`, not `public/` or tracked corpus inputs. Preserve source rights, exact required original bytes and unique review evidence.
- Do not reintroduce the retired D1 runtime, migration commands or Drizzle dependencies. Historical replay belongs in isolated scratch space and never accesses remote D1.

## Browser and deployment verification

- Never use a real browser, in-app browser, browser-control tool, Chrome automation, or Computer Use to inspect or test this project. Browser usage is intentionally reserved.
- Use non-browser local checks such as tests, linting, type checks, builds, and static source inspection where appropriate.
- Before pushing or deploying a user-facing change, ask the user to review and confirm it locally.
- After the user confirms, push or deploy without performing browser-based or other post-deployment checks.

## D1 cost constraint

- Keep this project's D1 usage on Workers Free so it cannot incur D1 usage or storage charges. The user confirmed this account uses Workers Free on October 19, 2026.
- Never upgrade Workers/D1, enable paid overages, or raise limits through a paid subscription without the user's explicit approval of the cost change. General deployment authorization does not authorize spending.
- If a free quota is exhausted, retain the free plan and report the availability issue. Optimize usage or wait for the quota reset; do not solve quota errors by enabling billing.
- Before using D1 in a different account or after a plan change, verify that its plan satisfies the same zero-cost requirement. Do not treat low usage, a budget alert, or a Worker CPU limit as a hard D1 spending cap on a paid plan.
