# Local PostgreSQL compatibility result

The same six-table model passed an actual PostgreSQL 16.6 import and export of the final corpus-lab artifact. **All 584,143 rows matched exactly**, including every text, JSON metadata string, reference, relation, checksum, order value, omission, and immutable revision identity. This establishes local PostgreSQL compatibility for the tested corpus. No PlanetScale service was contacted and no production connection or application configuration was changed.

Reproduce after the main corpus-lab run:

```sh
python3 scripts/corpus-lab/verify-postgres.py
```

The default executable path is `/Applications/Postgres.app/Contents/Versions/latest/bin`; `--pg-bin` can explicitly select another local installation. Input must be the final `work/corpus-model/reading.jsonl`, whose checksum and counts are checked against `research/corpus-model/results.json`. The exact source SHA-256 was `b3fc73840820e719a76cc519fdd07a5409b3a7666cab2fffb09a9dfd18e15ec9`.

| Table | Rows verified |
| --- | ---: |
| Works | 8 |
| Immutable edition revisions | 118 |
| Ordered text units | 147,799 |
| Named reference entries | 90,397 |
| Reference realizations | 266,422 |
| Target relations | 79,399 |

The script streams the portable input into PostgreSQL COPY files, imports all six tables in one transaction, exports every column in the same deterministic row order, and compares each restored row to the independent portable input. Per-table canonical source and PostgreSQL SHA-256 values match; the full evidence is in `postgres-results.json`. This is a complete row comparison, not a sample or count-only check.

The PostgreSQL schema retains the SQLite logical columns and uses `BIGINT` for its integer fields. Metadata stays `TEXT` with `::json` validity checks. This keeps exact source JSON strings, including key order and escape spelling; `jsonb` is a possible future indexed query projection rather than the sole authoritative representation. No new logical table is required. A composite foreign key from each realization's `(unit_id, revision_id)` to its unit enforces revision consistency at write time.

The experiment also verified:

- Ordinary foreign keys reject a revision targeting a missing work.
- A realization targeting a unit in another revision is rejected, and existing rows have zero cross-revision violations.
- Invalid JSON is rejected by a database check.
- A standard Gita reference resolves to Sanskrit `gita.1.1`, navigation returns `gita.1.2`, and the same target retrieves 31 current translations/commentaries.
- All 16 explicit Arnold omissions remain distinct records.
- Exact substring search finds `菩薩` in 56 Classical Chinese text units across both imported Chinese projections, without a Western word tokenizer.

The source artifact was 501,333,287 bytes. PostgreSQL's measured database size was 524,997,091 bytes (500.7 MiB); the full SQLite projection was 602,480,640 bytes (574.6 MiB). This single corpus measurement does not establish a universal storage advantage: PostgreSQL uses its own page/index layout and TOAST compression, and the database-size measurement excludes WAL, the separate cluster system databases, COPY scratch files, backups, and hosted-service overhead.

Preparing COPY files took 8.57 seconds, transactional import plus ANALYZE took 13.34 seconds, and the full experiment took about 55 seconds on this machine. Passage resolution took 12.31 ms and the Chinese scan took 16.57 ms, each including a fresh psql process. These are reproducibility checks rather than a production load benchmark.

The cluster was newly initialized under ignored `work/corpus-model/pg/`, used UTF-8 and a private Unix socket, and had TCP listening disabled. Inherited `PG*` settings were removed; password/service files were disabled; every connection specified the private host, port, user, and database. Both `fsync` and synchronous commit were enabled. The script stopped the cluster successfully in its `finally` block and removed the socket directory.

Offsets remain declared UTF-16 code units. PostgreSQL string functions count Unicode code points, so stored selectors must be sliced by the application rather than passed directly to PostgreSQL substring. PostgreSQL `TEXT` also cannot store an actual U+0000; these inputs contain none, and future NUL-bearing/binary material needs a declared byte representation.

The user's existing PlanetScale PostgreSQL subscription makes PostgreSQL a practical production candidate, but this local result does not verify that service's quotas, permitted extensions, connection pooling, or backups. No live migration, deployment, billing change, or production driver was performed.
