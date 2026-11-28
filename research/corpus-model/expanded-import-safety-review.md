# Additive corpus import safety review

Status: design review completed for the expanded-import milestone. This is a read-only review of local source and existing reports. No database connection, credential access, browser operation, or hosted verification was performed. Implementation and its rehearsal still require review before the expanded hosted write.

Implementation follow-up: the separate additive operator and full socket-only PostgreSQL rehearsal were subsequently completed. The [rehearsal receipt](planetscale-expanded-rehearsal.json) records exact staging/union/Gita comparisons, both real rollback cases, collision/state/shape/capacity refusal and the read-only rerun. Hosted execution and committed verification are recorded separately in the maintained [milestone report](expanded-import.md).

The authorized operation adds the previously tested corpora to the existing `openartha` six-table schema, retains every Gita row, and leaves D1 and Unspammed unchanged. The existing Gita bootstrap operator intentionally refuses an expanded database. Do not weaken that refusal or run schema bootstrap SQL again to implement expansion.

## Minimal operator contract

Use a separate additive operator accepting a pinned baseline manifest, pinned complete target manifest, explicit verified endpoint fingerprint, and fresh output directory. Both manifests must contain exact portable checksums, row counts, column lists, COPY hashes, schema hash, and source/provenance inventory. The target must be a byte-for-byte superset of the baseline, keyed by each table's complete primary key. There is no update, delete, merge-repair, truncate, replacement namespace, role change, extension, default-setting change, or subscription change.

Before any hosted write, compose and validate the target locally from frozen artifacts. Do not reacquire sources or regenerate Gita with different local provenance paths. Reject a duplicate primary key with unequal fields, duplicate secondary-unique values associated with different keys, missing FK targets, cross-revision unit/realization mismatches, NUL-bearing text, invalid JSON, and source/checksum changes. Sharing an existing work or reference is valid only when its complete stored row agrees exactly.

There are only two accepted database states for this transition:

1. Exact baseline: perform the additive import in one transaction.
2. Exact target: export and verify in a genuinely read-only transaction, then return an already-imported receipt. Do not create temporary tables, COPY, INSERT, alter comments, or issue repair writes on this path.

Any other state is refused. A database matching only some counts or carrying the expected marker is not sufficient. A lost commit acknowledgment is reconciled by this same state check before any retry; partial, unexpected, or corrupted states are never repaired automatically.

For a baseline import, acquire the existing OpenArtha advisory transaction lock, then revalidate the baseline within the transaction. Use bounded lock/statement/idle/wall-clock timeouts. If exclusive mutation protection is needed, acquire `SHARE ROW EXCLUSIVE` locks on only the six OpenArtha tables in a fixed order: normal readers remain available, while concurrent DML cannot invalidate the baseline comparison. Advisory locking alone protects only cooperating writers. Do not lock Unspammed tables or database-wide objects.

Stage the new rows in explicitly named temporary tables with `ON COMMIT DROP`; verify the runtime has the required TEMP privilege before choosing this design. Avoid persistent staging tables and their cleanup. COPY inputs must be hash-pinned; compare the staged values to the frozen candidate where necessary to ensure SQL values, not merely file hashes, agree. Compare every colliding primary-key row across every field before live inserts. Insert only missing rows in FK order: works, revisions, units, reference entries, realizations, relations. A conflict on a different UNIQUE constraint must fail. `ON CONFLICT DO NOTHING` without exact conflict verification is insufficient; `ON CONFLICT DO UPDATE` is forbidden.

Before COMMIT, export all six complete live tables using the manifest's fixed columns and deterministic primary-key order. Decode returned COPY text, compare every field to the independently frozen complete target, require exact counts/no trailing rows, and recompute the canonical portable checksum from returned values. Separately derive the Gita subset from these returned rows and require its original bootstrap checksum `e1dc8fbafcc88f09f9ea7bc2c8d2e9ecda6f6bad89f06cd813d17583882f0cee`. This catches an accidental change hidden within aggregate target statistics. Use explicit binary/C ordering wherever textual ordering could otherwise depend on the hosted database's collation.

Confirm the original schema shape and the outside-schema catalog/ownership/ACL fingerprint before and after. Use qualified `openartha.*` mutation targets and temporary staging names throughout. No destructive automatic cleanup occurs after an error. A failed transaction rolls back additions; a post-commit verification failure is reported as a committed-state investigation, not as a rolled-back import.

## Release and marker compatibility

Retain the original administrator-owned schema reservation comment and owned revisions-table bootstrap comment exactly. Those comments identify the genesis Gita import; do not replace their checksum with the expanded release or imply they cover the entire expanded current database. Store the new release identity, predecessor checksum, counts, imported revision IDs, Gita-preservation checksum, source hashes, and final target checksum in an immutable external manifest and sanitized operation receipt. This keeps the six-table reading model unchanged.

The legacy bootstrap verifier exports all rows and therefore will refuse the expanded database despite unchanged bootstrap comments. That is its safe existing behavior. Document use of the new whole-corpus verifier, or implement an explicit Gita-scoped verification command using the exact reference closure. Do not suppress unexpected rows in the original full-database comparison or silently reinterpret an old manifest as the new release.

API release manifests must enumerate permitted immutable revision IDs. Adding stored revisions must not cause an old API release to select them automatically, alter an existing default version, or change pagination between pages. The PostgreSQL reader must apply release membership in lookup, reference resolution, related readings, navigation, and search. Unknown/unavailable database states must not silently route to D1 or produce successful empty results.

## Candidate size and coverage

The existing Gita bootstrap has 261,724 rows and measured approximately 330 MB for its six indexed tables, approximately 350 MB for the shared database at that historical observation. Its portable file is 352,840,545 bytes. The original eight-work local trial measured 524,997,091 bytes for its whole PostgreSQL database; that number excludes WAL, backups and hosted overhead and does not include the separate Ramayana experiment.

If the original eight-work artifact and separate Ramayana artifact have disjoint identities as expected, their union is 10 works, 126 revisions, 167,634 units, 160,315 references, 336,340 realizations, and 79,399 relations: 743,824 rows. Relative to Gita, the candidate adds 482,100 rows across nine works and sixteen revisions. These are design estimates from reports, not a verified combined manifest; the actual preparation must derive and verify union keys.

Before the hosted transaction, establish the current provider storage allocation and present shared-database usage; allow room for new indexed rows, staging/temp spills, WAL and ordinary Unspammed growth. `pg_database_size` is an observation, not free disk or the provider's billable allocation. The $5 plan name alone is not a capacity guarantee. Use one import connection, bounded memory, no broad load test, and measured batch progress; the earlier 0.65 MB/s upload and statement-timeout failures show why transfer deadlines need explicit budgets. Do not resolve insufficient headroom by enabling storage billing, scaling the instance, or increasing subscriptions without new cost authorization.

Preserve the tested scope rather than enlarging claims: WEB includes its supplied 84 scriptural books plus front/glossary containers; Tanzil has 6,236 numbered ayahs plus 112 unnumbered basmalas; Hebrew covers Ruth only; Iliad and Aeneid cover Book 1 only; Ramcharitmanas is the complete supplied JSON set with known missing opening/structural content, not an independently verified complete edition. GRETIL is the supplied critical-edition Ramayana, not every recension or a claimed 24,000-verse vulgate.

Source rights and notices remain data: Tanzil verbatim text/notice terms; SARIT and Perseus attribution/share-alike; CBETA noncommercial/header conditions; GRETIL CC BY-NC-SA; and unresolved Ramcharitmanas source provenance. Existing research metadata labels CBETA and the Ramayana fixtures as local research or not independently publication-cleared. Authorized storage does not itself clear public redistribution. Do not automatically put every stored research revision into a public API release. Keep notices, coverage, and any publication exclusions explicit in the release metadata.

## Required local failure checks

- Seed a disposable local database with the exact Gita bootstrap plus an unrelated sentinel, then import the complete target through the real additive path. Require exact target export and original Gita checksum before commit.
- Rerun against the target with a read-only role/session and require no DDL/DML/staging. Reconcile a simulated lost commit acknowledgment using the same read-only path.
- Corrupt a staged row midway and require transaction rollback to the exact original baseline; the unrelated sentinel and catalog remain unchanged.
- Test unequal existing PK content and conflicts on secondary UNIQUE values, including revision checksum, `(revision_id, source_key)`, `(revision_id, ordinal)`, `(work_id, system, path_json)`, and `(unit_id, ordinal)`. Each refuses without repairing existing content.
- Test a valid shared work/reference row is reused exactly, while an altered shared row, missing reference target, or cross-revision realization is refused.
- Remove or change a CHECK/FK/default/type/index and require the complete schema-shape comparison to refuse. Test baseline extras, missing baseline rows, incorrect target fingerprint, changed COPY bytes, and altered baseline/target manifests.
- Verify a previously frozen Gita release still selects the same revisions and API payloads after expansion; test all added works through actual local HTTP routes using PostgreSQL-backed reads, including declared partial coverage, source notices, and database-unavailable errors.

The operator receipt should record predecessor/target/Gita checksums, per-table added/existing/final counts, complete shape verification, outside-catalog fingerprint, pre-commit comparison, post-commit read-only verification, observed sizes, source archive location/checksum, and an explicit statement that D1 and Unspammed were not mutated. Retain the distinction between a local original-source archive and a hosted backup. No push/deployment is part of this import; the project's separate local review requirement still governs any later user-facing deployment.
