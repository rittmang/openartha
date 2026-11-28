#!/usr/bin/env python3
"""Lossless LOCAL PostgreSQL experiment for the six-table portable model.

Uses Python standard library and explicit local Postgres.app binaries only.
No production configuration, .env, credentials, or live database is read.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time


ROOT = Path(__file__).resolve().parents[2]
TABLES = ["works", "revisions", "units", "reference_entries", "realizations", "relations"]
ORDERS = {name: "id" for name in TABLES} | {"realizations": "unit_id, ref_ordinal"}
NUMBERS = {
    "revisions": {"record_count"}, "units": {"ordinal"},
    "realizations": {"ref_ordinal", "start_offset", "end_offset"},
    "relations": {"ordinal"},
}

SCHEMA = """
CREATE TABLE works (id TEXT PRIMARY KEY);
CREATE TABLE revisions (
 id TEXT PRIMARY KEY,
 edition_id TEXT NOT NULL,
 work_id TEXT NOT NULL REFERENCES works(id),
 title TEXT NOT NULL, language TEXT NOT NULL, kind TEXT NOT NULL,
 source_json TEXT NOT NULL CHECK(source_json::json IS NOT NULL),
 metadata_json TEXT NOT NULL CHECK(metadata_json::json IS NOT NULL),
 header_json TEXT NOT NULL CHECK(header_json::json IS NOT NULL),
 checksum TEXT NOT NULL UNIQUE,
 record_count BIGINT NOT NULL CHECK(record_count >= 0)
);
CREATE INDEX revisions_work ON revisions(work_id, edition_id);
CREATE TABLE units (
 id TEXT PRIMARY KEY,
 revision_id TEXT NOT NULL REFERENCES revisions(id),
 source_key TEXT NOT NULL,
 ordinal BIGINT NOT NULL CHECK(ordinal >= 0),
 kind TEXT NOT NULL, text TEXT NOT NULL, text_checksum TEXT NOT NULL,
 metadata_json TEXT NOT NULL CHECK(metadata_json::json IS NOT NULL),
 extras_json TEXT NOT NULL CHECK(extras_json::json IS NOT NULL),
 UNIQUE(revision_id, source_key), UNIQUE(revision_id, ordinal),
 UNIQUE(id, revision_id)
);
CREATE TABLE reference_entries (
 id TEXT PRIMARY KEY,
 work_id TEXT NOT NULL REFERENCES works(id),
 system TEXT NOT NULL,
 path_json TEXT NOT NULL CHECK(path_json::json IS NOT NULL),
 UNIQUE(work_id, system, path_json)
);
CREATE TABLE realizations (
 reference_id TEXT NOT NULL REFERENCES reference_entries(id),
 revision_id TEXT NOT NULL REFERENCES revisions(id),
 unit_id TEXT NOT NULL,
 ref_ordinal BIGINT NOT NULL CHECK(ref_ordinal >= 0),
 role TEXT NOT NULL CHECK(role IN ('primary', 'additional')),
 state TEXT NOT NULL CHECK(state IN ('present', 'omitted', 'partial')),
 start_offset BIGINT NOT NULL CHECK(start_offset >= 0),
 end_offset BIGINT NOT NULL CHECK(end_offset >= start_offset),
 descriptor_json TEXT NOT NULL CHECK(descriptor_json::json IS NOT NULL),
 PRIMARY KEY(unit_id, ref_ordinal),
 FOREIGN KEY(unit_id, revision_id) REFERENCES units(id, revision_id)
);
CREATE INDEX realizations_lookup ON realizations(reference_id, revision_id);
CREATE TABLE relations (
 id TEXT PRIMARY KEY,
 unit_id TEXT NOT NULL REFERENCES units(id),
 target_reference_id TEXT NOT NULL REFERENCES reference_entries(id),
 ordinal BIGINT NOT NULL CHECK(ordinal >= 0),
 predicate TEXT NOT NULL,
 descriptor_json TEXT NOT NULL CHECK(descriptor_json::json IS NOT NULL),
 UNIQUE(unit_id, ordinal)
);
CREATE INDEX relations_target ON relations(target_reference_id, predicate);
"""


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def literal(value):
    return "'" + str(value).replace("'", "''") + "'"


def copy_encode(value):
    if value is None:
        return "\\N"
    value = str(value)
    if "\0" in value:
        raise ValueError("PostgreSQL text cannot store U+0000; source must use a declared encoding")
    return (value.replace("\\", "\\\\").replace("\t", "\\t").replace("\n", "\\n")
            .replace("\r", "\\r").replace("\b", "\\b").replace("\f", "\\f").replace("\v", "\\v"))


def copy_decode(value):
    if value == b"\\N":
        return None
    output = bytearray()
    index = 0
    escape = {ord("b"): 8, ord("f"): 12, ord("n"): 10, ord("r"): 13, ord("t"): 9, ord("v"): 11}
    while index < len(value):
        item = value[index]
        index += 1
        if item != 92:
            output.append(item)
            continue
        if index == len(value):
            raise ValueError("Trailing COPY escape")
        item = value[index]
        index += 1
        if item in escape:
            output.append(escape[item])
        elif 48 <= item <= 55:
            digits = bytes([item])
            while index < len(value) and len(digits) < 3 and 48 <= value[index] <= 55:
                digits += bytes([value[index]])
                index += 1
            output.append(int(digits, 8))
        elif item == ord("x"):
            digits = b""
            while index < len(value) and len(digits) < 2 and chr(value[index]).lower() in "0123456789abcdef":
                digits += bytes([value[index]])
                index += 1
            if not digits:
                raise ValueError("Empty COPY hex escape")
            output.append(int(digits, 16))
        else:
            output.append(item)
    return output.decode("utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--portable", default="work/corpus-model/reading.jsonl")
    parser.add_argument("--pg-bin", default="/Applications/Postgres.app/Contents/Versions/latest/bin")
    args = parser.parse_args()
    started = time.monotonic()
    portable = (ROOT / args.portable).resolve()
    expected = json.loads((ROOT / "research/corpus-model/results.json").read_text())
    if portable != (ROOT / "work/corpus-model/reading.jsonl").resolve():
        raise ValueError("This verification uses the exact final portable artifact and its release report")
    work = ROOT / "work/corpus-model/pg"
    work.mkdir(parents=True, exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix="run-", dir=work))
    cluster = run / "data"
    socket = Path(tempfile.mkdtemp(prefix="s-", dir=work))
    socket.chmod(0o700)
    if len(os.fsencode(socket / ".s.PGSQL.65432")) >= 104:
        raise ValueError("Local Unix socket path exceeds PostgreSQL's platform limit")
    # Every libpq environment setting is removed; .pgpass/services are disabled.
    # All connections additionally specify host, port, user and database below.
    environment = {name: value for name, value in os.environ.items() if not name.startswith("PG")}
    environment.update({"PGPASSFILE": "/dev/null", "PGSERVICEFILE": "/dev/null", "PGSYSCONFDIR": str(run)})
    binaries = Path(args.pg_bin).resolve()
    for program in ["initdb", "pg_ctl", "psql", "postgres"]:
        if not (binaries / program).is_file():
            raise FileNotFoundError(str(binaries / program))

    def execute(program, arguments, *, timeout=900):
        result = subprocess.run([str(binaries / program), *arguments], env=environment,
                                capture_output=True, text=True, timeout=timeout)
        if result.returncode:
            raise RuntimeError(f"Local {program} failed ({result.returncode}): {result.stderr[-5000:]}")
        return result.stdout

    def sql(query, database="corpus_lab"):
        return execute("psql", ["--no-psqlrc", "--no-password", "--host", str(socket), "--port", "65432",
                                "--username", "corpus_lab", "--dbname", database,
                                "--set", "ON_ERROR_STOP=1", "--tuples-only", "--no-align", "--command", query]).strip()

    def sql_json(query):
        return json.loads(sql(query))

    # Prepare COPY files in a bounded streaming pass over the pinned artifact.
    print("Preparing explicit local PostgreSQL COPY inputs.", flush=True)
    digest = hashlib.sha256()
    columns = {}
    counts = {name: 0 for name in TABLES}
    handles = {name: (run / f"{name}.input.tsv").open("w", encoding="utf-8", newline="") for name in TABLES}
    source_hashes = {name: hashlib.sha256() for name in TABLES}
    try:
        with portable.open("rb") as lines:
            for line in lines:
                digest.update(line)
                item = json.loads(line)
                table, row = item["table"], item["row"]
                if table not in handles:
                    raise ValueError(f"Unexpected table {table}")
                if table not in columns:
                    columns[table] = sorted(row)
                if sorted(row) != columns[table]:
                    raise ValueError(f"Column mismatch {table}")
                handles[table].write("\t".join(copy_encode(row[name]) for name in columns[table]) + "\n")
                source_hashes[table].update((canonical(row) + "\n").encode("utf-8"))
                counts[table] += 1
    finally:
        for handle in handles.values():
            handle.close()
    if digest.hexdigest() != expected["storage"]["portableSha256"]:
        raise ValueError("Final portable source checksum changed")
    if counts != expected["counts"]:
        raise ValueError("Final portable table counts changed")
    prepare_seconds = time.monotonic() - started
    server_started = False
    report = None
    try:
        print("Starting a new local UTF-8 cluster with TCP disabled.", flush=True)
        execute("initdb", ["--pgdata", str(cluster), "--username", "corpus_lab", "--encoding", "UTF8",
                           "--locale", "C", "--auth-local", "trust", "--auth-host", "reject", "--no-instructions"])
        options = (f"-k {socket} -h '' -p 65432 -c unix_socket_permissions=0700 "
                   "-c max_connections=10 -c shared_buffers=128MB -c fsync=on -c synchronous_commit=on")
        execute("pg_ctl", ["--pgdata", str(cluster), "--log", str(run / "postgres.log"), "--options", options, "--wait", "start"])
        server_started = True
        sql("CREATE DATABASE corpus_lab ENCODING 'UTF8' TEMPLATE template0 LC_COLLATE 'C' LC_CTYPE 'C';", "postgres")
        locality = sql_json("SELECT json_build_object('listenAddresses', current_setting('listen_addresses'), 'socketDirectories', current_setting('unix_socket_directories'), 'serverAddress', inet_server_addr(), 'fsync', current_setting('fsync'), 'synchronousCommit', current_setting('synchronous_commit'), 'encoding', current_setting('server_encoding'))")
        if locality["listenAddresses"] != "" or locality["serverAddress"] is not None or locality["socketDirectories"] != str(socket):
            raise ValueError("PostgreSQL locality guard failed")
        statements = ["BEGIN;", SCHEMA]
        for table in TABLES:
            statements.append(f"\\copy {table} ({','.join(columns[table])}) FROM {literal(run / (table + '.input.tsv'))} WITH (FORMAT text)")
        statements.extend(["COMMIT;", "ANALYZE;"])
        import_file = run / "import.sql"
        import_file.write_text("\n".join(statements) + "\n")
        import_started = time.monotonic()
        execute("psql", ["--no-psqlrc", "--no-password", "--host", str(socket), "--port", "65432", "--username", "corpus_lab", "--dbname", "corpus_lab", "--set", "ON_ERROR_STOP=1", "--file", str(import_file)])
        import_seconds = time.monotonic() - import_started
        actual_counts = {table: int(sql(f"SELECT count(*) FROM {table}")) for table in TABLES}
        if actual_counts != counts:
            raise ValueError("PostgreSQL imported counts changed")
        print("Exporting and comparing every imported row.", flush=True)
        for table in TABLES:
            sql(f"\\copy (SELECT {','.join(columns[table])} FROM {table} ORDER BY {ORDERS[table]}) TO {literal(run / (table + '.output.tsv'))} WITH (FORMAT text)")
        output_hashes = {table: hashlib.sha256() for table in TABLES}
        output_counts = {table: 0 for table in TABLES}
        outputs = {table: (run / f"{table}.output.tsv").open("rb") for table in TABLES}
        try:
            with portable.open("rb") as lines:
                for line in lines:
                    source = json.loads(line)
                    table = source["table"]
                    exported = outputs[table].readline()
                    if not exported:
                        raise ValueError(f"PostgreSQL dropped row {table}:{output_counts[table]}")
                    fields = exported.removesuffix(b"\n").split(b"\t")
                    if len(fields) != len(columns[table]):
                        raise ValueError(f"PostgreSQL field count {table}")
                    row = {name: copy_decode(value) for name, value in zip(columns[table], fields)}
                    for name in NUMBERS.get(table, set()):
                        row[name] = int(row[name])
                    if row != source["row"]:
                        raise ValueError(f"PostgreSQL changed row {table}:{output_counts[table]}")
                    output_hashes[table].update((canonical(row) + "\n").encode("utf-8"))
                    output_counts[table] += 1
            for table, output in outputs.items():
                if output.read(1):
                    raise ValueError(f"PostgreSQL added rows {table}")
                if output_hashes[table].hexdigest() != source_hashes[table].hexdigest():
                    raise ValueError(f"PostgreSQL canonical row hash {table}")
        finally:
            for output in outputs.values():
                output.close()
        if int(sql("SELECT count(*) FROM realizations z JOIN units u ON u.id=z.unit_id WHERE z.revision_id <> u.revision_id")):
            raise ValueError("Cross-revision realizations found")
        # Each attempted invalid write must fail at the database constraint.
        invalid_cases = {
            "foreignKey": """DO $$ BEGIN
              BEGIN INSERT INTO revisions SELECT 'bad-revision', edition_id, 'missing-work', title, language, kind, source_json, metadata_json, header_json, 'bad-checksum', record_count FROM revisions LIMIT 1;
                RAISE EXCEPTION 'FK failed to reject invalid work';
              EXCEPTION WHEN foreign_key_violation THEN NULL; END;
            END $$;""",
            "crossRevisionRealization": """DO $$ BEGIN
              BEGIN INSERT INTO realizations SELECT z.reference_id, other.id, z.unit_id, 999999, 'additional', z.state, z.start_offset, z.end_offset, z.descriptor_json FROM realizations z CROSS JOIN LATERAL (SELECT id FROM revisions r WHERE r.id<>z.revision_id LIMIT 1) other LIMIT 1;
                RAISE EXCEPTION 'FK failed to reject cross-revision realization';
              EXCEPTION WHEN foreign_key_violation THEN NULL; END;
            END $$;""",
            "invalidJson": """DO $$ BEGIN
              BEGIN UPDATE revisions SET metadata_json = '{invalid-json' WHERE id=(SELECT id FROM revisions LIMIT 1);
                RAISE EXCEPTION 'JSON check failed to reject invalid JSON';
              EXCEPTION WHEN invalid_text_representation THEN NULL; END;
            END $$;""",
        }
        for query in invalid_cases.values():
            sql(query)
        passage_started = time.monotonic()
        passage = sql_json("""SELECT json_build_object('key',u.source_key,'text',u.text,'ordinal',u.ordinal,'revision',r.id)
          FROM reference_entries e JOIN realizations z ON z.reference_id=e.id JOIN units u ON u.id=z.unit_id JOIN revisions r ON r.id=z.revision_id
          WHERE e.work_id='gita' AND e.system='gita-standard' AND e.path_json='["1","1"]'
          AND r.edition_id='gita-devanagari-gita-1.0.0-rc.1' AND z.role='primary'""")
        passage_ms = (time.monotonic() - passage_started) * 1000
        if passage["key"] != "gita.1.1" or "धर्मक्षेत्रे" not in passage["text"]:
            raise ValueError("PostgreSQL Gita passage resolution failed")
        next_key = sql(f"SELECT source_key FROM units WHERE revision_id={literal(passage['revision'])} AND ordinal={passage['ordinal'] + 1}")
        if next_key != "gita.1.2":
            raise ValueError("PostgreSQL navigation failed")
        related = sql_json("""SELECT json_agg(row_to_json(t)) FROM (
          SELECT r.edition_id,x.predicate,u.source_key,u.kind FROM reference_entries e
          JOIN relations x ON x.target_reference_id=e.id JOIN units u ON u.id=x.unit_id JOIN revisions r ON r.id=u.revision_id
          WHERE e.work_id='gita' AND e.system='gita-standard' AND e.path_json='["1","1"]'
          AND r.metadata_json::json->>'role'='current-reading-edition' ORDER BY r.edition_id,u.ordinal,x.ordinal) t""")
        if len(related) != 31:
            raise ValueError(f"PostgreSQL related reading count {len(related)}")
        omitted = int(sql("SELECT count(*) FROM units u JOIN revisions r ON r.id=u.revision_id WHERE r.edition_id='edwin-arnold-et-gita-edwin-arnold-1.0.0' AND u.kind='omission'"))
        if omitted != 16:
            raise ValueError("PostgreSQL lost explicit omissions")
        search_started = time.monotonic()
        chinese = sql_json("""SELECT json_build_object('matches',count(*),'revisions',count(DISTINCT r.id)) FROM units u JOIN revisions r ON r.id=u.revision_id
          WHERE (r.language LIKE 'zh%' OR r.language LIKE 'lzh%') AND u.kind='text' AND position('菩薩' in u.text)>0""")
        chinese_ms = (time.monotonic() - search_started) * 1000
        if chinese["matches"] <= 0:
            raise ValueError("PostgreSQL unspaced Chinese search failed")
        size = int(sql("SELECT pg_database_size(current_database())"))
        table_sizes = sql_json("SELECT json_object_agg(relname, bytes) FROM (SELECT c.relname, pg_total_relation_size(c.oid) AS bytes FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='public' AND c.relkind='r') t")
        report = {
            "status": "passed", "runtime": {"postgres": execute("postgres", ["--version"]).strip(), "python": os.sys.version.split()[0]},
            "input": {"path": str(portable.relative_to(ROOT)), "sha256": digest.hexdigest(), "bytes": portable.stat().st_size},
            "counts": counts, "rowsCompared": sum(output_counts.values()),
            "tables": {table: {"rows": counts[table], "sourceCanonicalSha256": source_hashes[table].hexdigest(), "postgresCanonicalSha256": output_hashes[table].hexdigest(), "totalRelationBytes": table_sizes[table]} for table in TABLES},
            "checks": {"allRowsExactlyEqual": True, "countsEqual": True, "foreignKeysEnforced": True, "crossRevisionInvariant": "zero violations; invalid write rejected", "jsonValidityEnforced": True, "transactionalImport": True},
            "examples": {"passage": {"sourceKey": passage["key"], "nextSourceKey": next_key}, "relatedReadings": {"count": len(related), "examples": related[:5]}, "arnoldExplicitOmissions": omitted, "chineseSubstringSearch": chinese},
            "timings": {"prepareSeconds": prepare_seconds, "importAndAnalyzeSeconds": import_seconds, "passageIncludingPsqlStartupMilliseconds": passage_ms, "chineseSearchIncludingPsqlStartupMilliseconds": chinese_ms, "totalSeconds": time.monotonic() - started},
            "storage": {"postgresDatabaseBytes": size, "sqliteDatabaseBytes": expected["storage"]["sqliteBytes"], "postgresToSqliteRatio": size / expected["storage"]["sqliteBytes"]},
            "locality": {**locality, "inheritedPGEnvironmentRemoved": True, "credentialAndServiceFilesDisabled": True, "clusterPath": str(cluster.relative_to(ROOT)), "socketPath": str(socket.relative_to(ROOT)), "serverStopped": False},
            "decisions": ["JSON remains TEXT with ::json validity checks to preserve every original JSON string exactly, including key order/escape spelling. A future query projection may add jsonb separately.", "Offsets remain explicit UTF-16 code units. PostgreSQL substring counts Unicode code points; slice offsets in the application instead.", "The composite realization foreign key makes the same-revision integrity invariant an enforced write constraint without adding a logical table."],
            "limitations": ["Local PostgreSQL 16.6 compatibility and exact row parity; no connection to or verification of PlanetScale service limits, extensions, pooling or backups.", "Timings include CLI startup where stated, are one-machine measurements and are not a production load benchmark.", "No application driver, production migration, remote write, deployment, billing or subscription change.", "PostgreSQL TEXT cannot store actual U+0000; this imported corpus contains none. Future binary/NUL-bearing sources need an explicit encoding or byte asset."],
        }
    finally:
        if server_started:
            execute("pg_ctl", ["--pgdata", str(cluster), "--mode", "fast", "--wait", "stop"])
            if report is not None:
                report["locality"]["serverStopped"] = True
        shutil.rmtree(socket, ignore_errors=True)
    if report is None:
        raise RuntimeError("PostgreSQL experiment did not produce a report")
    target = ROOT / "research/corpus-model/postgres-results.json"
    target.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
