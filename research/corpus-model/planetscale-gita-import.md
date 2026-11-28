# Shared PlanetScale Gita import — November 14, 2026

Status: **imported, committed and verified** on November 14, 2026; no application cutover.

The user authorized new-format Gita storage inside the existing PlanetScale PostgreSQL database shared with Unspammed, while keeping D1 alive and untouched. The user separately authorized browser login for the one-time provider administration. No new database instance, subscription, permanent credential, role membership, deployment, or application routing change is included.

The administrator-owned `openartha` namespace was provisioned through the provider console. Only schema-specific `USAGE, CREATE` was granted to the existing runtime credential; it still lacks database-level `CREATE`. Temporary production web-console access was restored to disabled before the data import. Existing Unspammed schema/roles/defaults were not changed.

The frozen Gita projection contains **261,724 rows** across the same six logical tables:

| Table | Rows |
| --- | ---: |
| works | 1 |
| revisions | 110 |
| units | 79,676 |
| reference_entries | 5,712 |
| realizations | 99,863 |
| relations | 76,362 |

This includes all current translations/commentaries, the three 700-passage canonical representations, raw-source representations, historical releases, 515 Vedic paratext records, Arnold omissions/grouping/notes, metadata, rights, provenance and separate review states. The record count includes multiple editions and preservation records; it is not a new Gita verse count.

Preservation package: `work/corpus-postgres/gita/gita-bootstrap.tar.gz` (**135,187,067 bytes**), with 813 distinct original assets covering 823 original paths, plus portable data, source inventory, and release manifest. This archive is local; no remote object-storage backup was created. An independent agent streamed and verified all 816 archive members.

- Gita portable SHA-256: `e1dc8fbafcc88f09f9ea7bc2c8d2e9ecda6f6bad89f06cd813d17583882f0cee`
- Source archive SHA-256: `2bf14fe8fc86682d222b7dcaa689a9457b75021ef9fb2d9b81715897152a1868`
- Schema SQL SHA-256: `988a257c50b780752c85166d2717a9643d9baafe449ac2a3e0daa5d169338346`

Local rehearsal passed atomic rollback, every-field comparison before commit, immutable read-only rerun, unrecognized-schema/altered-constraint/corrupted-row refusal, and unrelated sentinel/catalog preservation. A separate restricted-role rehearsal passed the administrator-reserved namespace workflow. Full Gita reconstruction from the frozen portable artifact recovered all 756 JSON/JSONL documents and all rows of all 16 logical SQL tables. The implementation audit's schema-shape gap was fixed with complete expected-type/constraint/index comparison and an actual missing-CHECK refusal case.

The final independent safety review found no remaining concrete blocker. It checked schema-qualified additive writes, the empty reservation guard, exact row verification before commit, immutable reruns, and commit-acknowledgment reconciliation. Its review made no database connections or edits.

The first hosted transfer was deliberately canceled before commit when measured upload throughput showed that the original 300-second statement timeout was too short. The pooled-endpoint retry then reached its 900-second statement timeout. PostgreSQL rolled back both attempts completely; a read-only direct-endpoint check confirmed an empty reserved namespace and the exact original outside-schema catalogue fingerprint. No destructive cleanup was used.

The successful attempt explicitly selected the provider's verified direct PostgreSQL port, using the same host/database/credential with a separately pinned endpoint fingerprint. It allowed 1,800 seconds per statement and 3,600 seconds overall. Certificate and hostname verification remained mandatory. No provider, role, or database setting was changed to address the slow transfer.

The hosted PostgreSQL **18.7** import returned `imported-verified`: every field in all **261,724 rows** was compared with the frozen source before the transaction committed. The complete column/constraint/index shape passed against the pinned schema. The successful import and verification took **1,033.927 seconds**; the six indexed tables occupied approximately **330 MB**. This is a measured bootstrap size, not a guarantee about future capacity, performance or cost.

A separate rerun returned `already-imported-verified` in **203.445 seconds**, exporting and comparing the committed database without DDL or DML. Its portable SHA-256 matched the source exactly. Reconstructing from **that committed remote export** passed:

- All **110 revisions / 79,676 ordered records** and **823 source assets** verified.
- All **756 JSON/JSONL documents** and every row of all **16 logical legacy SQL tables** reconstructed.
- Sanskrit, IAST and Telang each retained **700 passages**; all **30 commentary-edition records**, metadata, rights, provenance, historical versions and existing review states retained.
- All **29 Vedic fields** and **515 paratext records** retained.
- Arnold retained **700 references, 16 omissions, 21 grouped records, 37 notes and 18 chapters**.

Bounded hosted read examples passed Gita **1.1 → 1.2**, **31 related current translation/commentary readings** at 1.1, and the **16 Arnold omissions**. There are **33 current reading editions** among the 110 revisions. A small read check initially encountered a direct-endpoint connection timeout; it was retried successfully through the already verified pooled endpoint after the large committed export completed. No broad load test was run.

The outside-schema catalogue contains the same **57 objects** as before console provisioning. Its fingerprint remained `4dff368b1a64d4028d5d5efcca3d36bf37c95e866d47c8958367a00f86ad06f7` throughout the successful import, committed rerun and final check. These fingerprints cover catalogue structure, ownership and ACLs, not the contents of live Unspammed rows. The operator issued no writes to Unspammed tables.

**D1 was never queried or written.** The original D1 binding and application routing remain in place; the app still uses D1. No push, deployment, app cutover or billing change occurred; no permanent credential or database instance was created. Production web-console access remains disabled. No live-only D1 parity is claimed: the import baseline is the checked-in corpus/releases/migrations and pinned sources. The original-assets archive remains local; hosted backup/restore and a PostgreSQL reader/API adapter are later milestones.

Sanitized evidence: [import receipt](planetscale-gita-import-receipt.json), [committed-data verification](planetscale-gita-committed-verification.json), [full Gita preservation](planetscale-gita-preservation.json), [hosted read and isolation checks](planetscale-gita-read-checks.json). Local project validation passed **53 tests**, focused ESLint, Python syntax and whitespace checks. Independent package, implementation and final safety reviews found no unresolved blocker.

Implementation and reproduction: [operator instructions](../../scripts/corpus-postgres/README.md), [standard rehearsal](planetscale-rehearsal.json), [restricted-role rehearsal](planetscale-reservation-rehearsal.json). The maintained milestone is [generalized corpus model](../../docs/plans/generalized-corpus-model.md).
