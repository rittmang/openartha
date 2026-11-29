# PostgreSQL operators

PostgreSQL is authoritative. Only the `openartha` schema in the existing shared database belongs to this project. Follow [the current architecture](../../docs/architecture.md), [the contributor workflow](../../CONTRIBUTING.md), and [the per-work input contract](../../corpus/README.md). Ordinary reads stream immutable B2 artifacts; these operators are offline tools, never app dependencies.

## Current operations

| Tool | Purpose |
| --- | --- |
| `schema.sql`, `schema-shape.json` | The shared six-table model and verified schema shape |
| `safety.py` | Endpoint, TLS, target, capacity and catalogue safeguards reused by companion imports |
| `connect.mjs` | Private credential handoff and explicit operator selection; no credential values in argv or logs |
| `../import/prepare.py` | Prepare companions discovered through each work's checksummed manifest |
| `../import/import-local.py` | Rehearse the companion package against a disposable local database |
| `../import/import-hosted.py`, `import-hosted-batched.py` | Explicitly scoped, guarded hosted companion imports |
| `verify-gita.mjs`, `verify-expanded.mjs` | Reconstruct returned PostgreSQL fields and independently verify preserved content |

The connector accepts an explicit private `--env-file` or `--url-file`. Select `--operation reading-layers` or `reading-layers-batched` for the companion operators; these operation names are compatibility identifiers. Every hosted operation requires the reviewed package, exact target fingerprint and storage scope. Read the operator's argument parser before invoking it. Do not infer hosted authorization from a request to run local tests.

Do not change roles, database defaults, subscriptions, billing or unrelated schemas. Never access remote D1. Keep credentials outside Git; `.env*` and Cloudflare `.dev.vars*` files are ignored.

## Historical bootstrap and expansion

`prepare.py`, `operate.py`, `rehearse.py`, `prepare-expanded.py`, `expand.py` and `rehearse-expanded.py` reproduce the original, frozen migration packages. They are retained for preservation audits and recovery, rather than as a generic importer for future works. Their bootstrap markers, source identities and package checksums must remain stable.

The [original migration procedures and verification record](../../docs/reports/postgres-import-history.md) describe those completed operations. They include past rollout state and are not current deployment instructions. Historical Gita input replay first requires `pnpm corpus:restore-legacy`; it restores a pinned local Git tree into ignored scratch and never connects to D1. Keep frozen import/source evidence when pruning generated output.

Future work and edition imports must use the shared input inventory and reviewed six-table import workflow, then compile and stage immutable publications under `scripts/publication/`. No operator publishes the site by editing frozen inputs alone.
