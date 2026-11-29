# Gita bootstrap into shared PlanetScale PostgreSQL

Archived migration procedures. The rollout state, package inventory and command examples below describe the original import. Use [the current operator guide](../../scripts/corpus-postgres/README.md) for current tool locations and authorization boundaries.

Historical implementation/import record. Current production architecture and setup are maintained only in [the architecture guide](../architecture.md). Bundled Gita bodies and request-time D1 reading are retired by the Backblaze publication migration; retain historical source and rollback evidence.

Current source organization and adding future texts are documented in [CONTRIBUTING.md](../../CONTRIBUTING.md). D1 migrations/download duplicates are no longer checked in. Historical preservation replay uses `pnpm corpus:restore-legacy` and the isolated `work/legacy-gita/` input tree; normal publication never uses D1. Shared hosted-import safeguards are in `safety.py`; the completed work-removal operation has been retired.

This imports the verified six-table Gita projection into **`openartha`**, inside the existing database shared with Unspammed. It does not change app routing, D1 bindings, D1 data, Unspammed tables, database defaults, role memberships, subscriptions, or deployments.

Requires Python 3, Node >=22.13, and Postgres.app `psql` (the binary path is explicit in `operate.py`). Use a Node executable matching the project's engine. Some pnpm versions consume a script's `--env-file` flag themselves; invoke the Node executable directly for the hosted operation.

## Immutable source package

```sh
python3 scripts/corpus-postgres/prepare.py
```

Reads the already verified `work/corpus-model/reading.jsonl`, checks its experiment checksum, and selects the complete Gita reference closure. It never reacquires/reimports sources with different provenance paths. The result under ignored `work/corpus-postgres/gita/` contains:

- `reading.jsonl`, the exact six-table portable projection: 110 revisions and 79,676 units, including current/historical readings, raw-source representations, and reconstruction maps.
- Explicit per-table COPY inputs, with pinned hashes and UTF-8 text preserved exactly. JSON stays `TEXT`; offsets stay UTF-16 code units.
- `release.json`, counts, column lists, source and DDL checksums.
- `gita-bootstrap.tar.gz`, containing that release, portable data, the frozen inventory and all 813 distinct original assets covering 823 original paths. Archive paths are content hashes; original provenance is retained unchanged inside revisions. The archive is local, not an uploaded object-storage backup.
- `preparation.json`, with the archive checksum outside the archive to avoid recursive hashing.

The raw archive plus release is the preservation package. The six tables are an indexed reading projection. Original JSON/JSONL and SQL records reconstruct from returned table data; source byte formatting and XML/CSV exports are retained in the archive.

## Local rehearsal

```sh
python3 scripts/corpus-postgres/rehearse.py
python3 scripts/corpus-postgres/rehearse.py --reservation-only
```

Creates disposable UTF-8 PostgreSQL clusters with TCP disabled. Tests actual import, exact returned-field equality before commit, corrupt mid-import rollback, immutable read-only rerun, schema collision/constraint alteration/content corruption refusal, and unrelated catalog/data preservation. The second invocation tests an administrator-owned namespace with only schema-specific `USAGE, CREATE` granted to a runtime role that cannot create schemas. Both stop their local server on exit. Destructive statements exist only in this disposable local rehearsal, never in the hosted operator.

## One-time namespace provisioning

If the existing runtime role lacks database `CREATE`, an administrator can provision just the empty namespace. The user authorized this through PlanetScale's web console. Generate the reservation marker from `release.json`; it must match `operate.py` exactly:

```sql
BEGIN;
SET LOCAL ROLE postgres;
SET LOCAL lock_timeout='5s';
SET LOCAL statement_timeout='15s';
CREATE SCHEMA openartha;
COMMENT ON SCHEMA openartha IS 'openartha-gita-bootstrap/1 reserved portable=<portableSha256> schema=<schemaSha256>';
GRANT USAGE, CREATE ON SCHEMA openartha TO <existing_runtime_role>;
COMMIT;
```

The namespace stays administrator-owned. No new credential, database-level permission, or role membership is necessary. Restore temporary production web-console access to disabled afterward. An existing unmarked namespace is refused. A reserved namespace must contain no relations, functions or types, and the runtime must have `CREATE` there.

## Authorized hosted import

Supply an explicit private dotenv file with `OPENARTHA_DATABASE_URL`, `DATABASE_ADMIN_URL`, `PLANETSCALE_ADMIN_DATABASE_URL`, `DATABASE_URL` or `PLANETSCALE_DATABASE_URL` (in that precedence), or a private URL file through `--url-file`. No automatic credential discovery or dotenv sourcing occurs. No secret goes into argv or tracked files. The wrapper passes libpq values only in the child environment and always enforces certificate and hostname verification. On this Mac, the OS PEM bundle handles URLs with `sslrootcert=system`; Postgres.app's OpenSSL system-store loader does not work.

```sh
node scripts/corpus-postgres/connect.mjs --env-file /absolute/private/file \
  --output work/corpus-postgres/unique-import-directory \
  --expected-target <verified-host-port-database-sha256>
```

The destination fingerprint is SHA-256 of `hostname:port/database`; obtain it from read-only discovery and pin it explicitly. Different direct/pooled endpoints have different fingerprints even for the same database; verify rather than silently accepting a replacement. Never put a URL/password in the command line.

To select a separately verified direct endpoint on the same host, pass `--port 5432` immediately after the private filename and pin the direct endpoint's fingerprint. The hosted pooled transfer exceeded its statement timeout and rolled back; the direct endpoint was then checked against the pre-console outside-schema catalogue and reservation marker before retrying. The operator allows 1,800 seconds per statement and 3,600 seconds overall for the bounded import.

All writes are schema-qualified. Creation and COPY run in one bounded transaction with a dedicated advisory lock. Every returned field is exported and compared to the frozen source **before COMMIT**. On failure, newly created tables roll back; a console-provisioned empty reservation remains available for retry. If commit acknowledgment is lost, reconcile read-only before retrying. No automatic destructive cleanup occurs.

Rerun with a fresh output directory to export/compare the committed database without DDL/DML. The schema/release marker, complete column types/defaults/nullability, PK/FK/UNIQUE/CHECK constraints, indexes, and every existing row must match. The bootstrap intentionally refuses later expanded/changed corpora; future additive releases need their own migration/import operation.

Each run records a receipt and returned portable data. Outside-schema catalog/ownership/ACL fingerprints must match before/after, avoiding content scans or locks on active Unspammed tables. These fingerprints do not claim to freeze normal Unspammed application writes.

Then reconstruct Gita from the **returned** portable file:

```sh
node --max-old-space-size=4096 scripts/corpus-postgres/verify-gita.mjs \
  work/corpus-postgres/gita \
  work/corpus-postgres/unique-import-directory/remote-reading.jsonl \
  work/corpus-postgres/unique-import-directory/reconstructed.sqlite
```

This checks all revision/text checksums, original assets, 756 JSON/JSONL documents, all 16 logical legacy SQL tables, translations/commentaries/paratext, historical versions, and existing review states. It executes checked-in SQL migrations only in a local scratch SQLite database. **It never queries D1**, so it cannot establish parity with unknown live-only D1 edits.

## Rollback and later app migration

The application remains on its original D1 binding. No cutover occurs here, so the old application/database remains available throughout. Do not delete or rename D1. Do not run Unspammed migrations/tests against this shared production database.

Removing the new namespace would delete only the imported projection, but is a separate destructive action and is never automatic. Keep it for the later PostgreSQL reader/API implementation. Before any user-facing deployment, follow the project's local-review requirement.

## Additive expansion of the existing corpus

Freeze the complete previously tested datasets and source evidence offline with `python3 scripts/corpus-postgres/prepare-expanded.py`. It refuses an existing frozen directory. The package includes all 16 additional datasets, source assets/notices, an exact union SQLite projection, and separate delta/union portable records. The source archive stays local; it is not a hosted backup. `verify-expanded.mjs <returned-reading.jsonl> <new-local.sqlite>` reconstructs all 126 revisions, compares every added dataset with its original projection, reparses the Ramayana sources, and reruns full Gita preservation checks using returned PostgreSQL fields.

`expand.py` is a separate operator for adding the frozen, previously tested works. It preserves the six-table schema and both original bootstrap comments. It never runs schema bootstrap, replaces existing rows, changes roles/defaults, touches D1, or operates on Unspammed rows. The original bootstrap verifier intentionally refuses extra whole-database rows after expansion; use the expansion verifier for the complete corpus.

The prepared `work/corpus-postgres/expanded/` directory has standard `delta/` and `union/` packages (`release.json`, canonical `reading.jsonl`, six TSVs). Its root manifest uses `format: "openartha-expanded-import/1"`, `baselinePortableSha256`, `deltaPortableSha256`, `unionPortableSha256`, `schemaSha256`, and `counts: {baseline, delta, union}`. Baseline is the original frozen Gita package. Preparation must retain source assets/notices and source coverage separately; research-only stored editions are not automatically publication-cleared API releases.

Read-only discovery reports the verified endpoint fingerprint, server version, original markers, catalogs and database size. It neither establishes the provider storage limit nor reads unrelated application rows:

```sh
node scripts/corpus-postgres/connect.mjs --env-file /absolute/private/file \
  --port 5432 --operation discover --output work/corpus-postgres/unique-discovery
```

Verify the existing plan's capacity independently. Then supply that allocation explicitly as `--max-database-bytes`. The operator requires room for the current whole database plus four times the delta's portable bytes plus 256 MiB; this conservative allowance is an estimate for indexed rows, staging and WAL, not a provider billing guarantee. No plan upgrade or spending change is performed.

```sh
python3 scripts/corpus-postgres/rehearse-expanded.py
node scripts/corpus-postgres/connect.mjs --env-file /absolute/private/file \
  --port 5432 --operation expand \
  --output work/corpus-postgres/unique-expansion \
  --expected-target <verified-host-port-database-sha256> \
  --max-database-bytes <independently-verified-existing-allocation>
```

The operator accepts only the exact baseline or exact complete target. It first verifies every package hash and stream-merges baseline plus delta to prove the complete target without overwrites. On baseline, it locks only the OpenArtha tables in a bounded transaction, verifies their original rows, COPYs temporary staging tables, exports/compares every staged value, rejects unequal primary-key collisions, and inserts missing rows in foreign-key order. Secondary UNIQUE conflicts fail and roll back. Before commit, the complete union and the separate original Gita reference closure must export exactly. Schema, bootstrap comments and outside-schema catalogs must remain unchanged.

Run the same command with a fresh output directory to export/compare committed data through a read-only path with no staging or mutation. `--max-database-bytes` is required only for a new expansion, so a read-only rerun remains available even when import headroom changes. The receipt records predecessor/target/Gita hashes, counts, preserved catalogs, capacity input and observed sizes. A lost commit acknowledgment requires this read-only reconciliation before retrying; no automatic cleanup or repair exists.

The full-package socket-only rehearsal checks corrupt COPY rollback, a real secondary-unique collision after prior inserts, changed baseline/target refusal, schema constraint changes, capacity/fingerprint gates, exact staging/union/Gita equality, and a rerun with `default_transaction_read_only=on`. It uses a disposable local cluster and preserves an unrelated sentinel. Its local 10 GiB test capacity is synthetic and makes no claim about the hosted plan.

## Reviewed reading companions

`scripts/import/import-hosted.py` publishes only the pinned reviewed Bible/Quran companion manifest. It checks frozen COPY hashes, the exact hosted target and bootstrap shape, encrypted `verify-full` client connection, absence of triggers/rules/external foreign keys, the explicit storage budget, and the previous hosted corpus fingerprint. All persistent statements insert missing rows into the existing `openartha.revisions`, `units` and `relations` tables. Every staged field, retained complete-row fingerprint, schema/grant and outside-schema catalog must agree before commit. Old D1 and unrelated application rows are never accessed.

The hosted proxy dropped COPY transfers with TLS record errors using both Postgres.app 16.6 and current libpq, including bounded COPY attempts. No permanent inserts had run, and read-only reconciliation confirmed all prior rows unchanged. A current private operator dependency and parameter-bound SQL batches avoid the COPY protocol:

```sh
python3 -m pip install --target work/reading-layers/operator-deps 'psycopg[binary]==3.3.9'
PYTHONPATH=work/reading-layers/operator-deps node scripts/corpus-postgres/connect.mjs \
  --env-file /absolute/private/file --port 5432 --operation reading-layers \
  --driver psycopg --rehearse --expected-target <verified-target-sha256> \
  --max-database-bytes 2147483648 --output /new/metadata-rehearsal.json
```

After successful rehearsal, use `--execute` and a fresh receipt path. The 2 GiB limit is an operational budget within the existing allocation, not a subscription or storage change. Frozen TSV rows are decoded exactly, staged through `json_populate_recordset` with bound parameters, and compared against every stored field before commit. All batches remain inside one atomic transaction; there are no per-batch commits. The same importer supports the fixed disposable loopback fixture for rollback and no-op regression checks. The psycopg driver attests client SSL usage and `verify-full`; it does not expose the negotiated protocol version. Credentials remain private file inputs and child environment values.

Before publishing the Worker, `verify-hosted-before-deploy.mjs <private-dotenv> <new-receipt>` exercises the real read-only website reader and V3 Gita API against the hosted rows. The private Worker `OPENARTHA_DATABASE_URL` binding is a separate release prerequisite. Follow the project local-review gate; do not perform post-deployment checks after the approved Worker release.

### Resumable release path for TLS transfer failures

Long sessions also reproduced the TLS record error with Node/pg and ordinary bound SQL, through both independently verified direct and pooled endpoints. Use `import-hosted-batched.py` through `--operation reading-layers-batched` in that situation. It uses the project's existing Node/pg dependency, fresh certificate-verified connections per bounded batch, the same frozen package and destination pin, and a direct-session advisory lock held across the import. Every batch checks schema, grants, external-trigger/FK safety and every staged field before committing only missing companion rows.

```sh
node scripts/corpus-postgres/connect.mjs --env-file /absolute/private/file \
  --port 5432 --operation reading-layers-batched \
  --expected-target <verified-direct-target-sha256> \
  --max-database-bytes 2147483648 --output /new/batched-import-receipt.json
```

The entire import is deliberately resumable rather than one atomic transaction: completed companion batches remain after an interruption, and an identical rerun verifies their fields before continuing. The previous application release does not select these new manifest IDs. Whole-package counts, original six-table row fingerprints and unchanged schema/grants/outside catalogs gate the application release. Never deploy an incomplete package. No previous row is updated or deleted. Capacity estimates account for remaining source rows when resuming. A full local `--local-fixture --rehearse` run rolls each batch back against the populated disposable fixture and verifies final preservation.
