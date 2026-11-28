#!/usr/bin/env python3
"""Additive, atomic Gita bootstrap, using libpq environment supplied by connect.mjs.

No credential discovery, D1 calls, unqualified writes, role changes, or app cutover.
The exact frozen bootstrap is immutable: reruns export/compare, never overwrite.
"""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import tempfile
import threading
import time

ROOT = Path(__file__).resolve().parents[2]
TABLES = ['works', 'revisions', 'units', 'reference_entries', 'realizations', 'relations']
ORDERS = {table: 'id' for table in TABLES} | {'realizations': 'unit_id, ref_ordinal'}
NUMBERS = {'revisions': {'record_count'}, 'units': {'ordinal'}, 'realizations': {'ref_ordinal', 'start_offset', 'end_offset'}, 'relations': {'ordinal'}}
SCHEMA = ROOT / 'scripts/corpus-postgres/schema.sql'
PSQL = '/Applications/Postgres.app/Contents/Versions/latest/bin/psql'
spec = importlib.util.spec_from_file_location('proof', ROOT / 'scripts/corpus-lab/verify-postgres.py')
proof = importlib.util.module_from_spec(spec)
spec.loader.exec_module(proof)


def sha(path):
    digest = hashlib.sha256()
    with path.open('rb') as content:
        for part in iter(lambda: content.read(1024 * 1024), b''):
            digest.update(part)
    return digest.hexdigest()


def lit(value):
    return "'" + str(value).replace("'", "''") + "'"


def safe_error(raw):
    # libpq may echo host/role in connection errors. Never return DSNs or passwords.
    result = raw
    for key in ['PGPASSWORD', 'PGHOST', 'PGUSER']:
        if os.environ.get(key):
            result = result.replace(os.environ[key], '[redacted]')
    return result[-2000:]


def sql(query, *, timeout=90):
    result = subprocess.run([PSQL, '-X', '-w', '-qAt', '-v', 'ON_ERROR_STOP=1'],
                            input=query, capture_output=True, text=True, timeout=timeout)
    if result.returncode:
        raise RuntimeError(safe_error(result.stderr))
    return result.stdout.strip()


def read_json(query):
    return json.loads(sql("BEGIN READ ONLY; SET LOCAL statement_timeout='30s'; " + query + '; COMMIT;'))


def catalog_query(own):
    condition = "n.nspname='openartha'" if own else "n.nspname <> 'openartha' AND n.nspname NOT LIKE 'pg_%' AND n.nspname <> 'information_schema'"
    # Include schema/table/column/constraint/index ownership and ACLs. Never read
    # unrelated application rows, and exclude PG18's added NOT NULL constraints.
    return f"""SELECT json_build_object(
      'schemas',(SELECT coalesce(json_agg(t ORDER BY t.name),'[]'::json) FROM (
        SELECT n.nspname AS name, pg_get_userbyid(n.nspowner) AS owner, n.nspacl::text AS acl
        FROM pg_namespace n WHERE {condition}) t),
      'objects',(SELECT coalesce(json_agg(t ORDER BY t.schema,t.name),'[]'::json) FROM (
        SELECT n.nspname AS schema,c.relname AS name,c.relkind AS kind,pg_get_userbyid(c.relowner) AS owner,c.relacl::text AS acl,
          (SELECT coalesce(json_agg(json_build_array(a.attname,format_type(a.atttypid,a.atttypmod),a.attnotnull,pg_get_expr(d.adbin,d.adrelid)) ORDER BY a.attnum),'[]'::json)
           FROM pg_attribute a LEFT JOIN pg_attrdef d ON d.adrelid=a.attrelid AND d.adnum=a.attnum WHERE a.attrelid=c.oid AND a.attnum>0 AND NOT a.attisdropped) AS columns,
          (SELECT coalesce(json_agg(json_build_array(k.conname,k.contype,pg_get_constraintdef(k.oid)) ORDER BY k.conname),'[]'::json)
           FROM pg_constraint k WHERE k.conrelid=c.oid AND k.contype<>'n') AS constraints,
          (SELECT coalesce(json_agg(pg_get_indexdef(i.indexrelid) ORDER BY i.indexrelid::regclass::text),'[]'::json) FROM pg_index i WHERE i.indrelid=c.oid) AS indexes
        FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE {condition} AND c.relkind IN ('r','p','v','m','S')) t))"""


def digest_json(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def validate_own_shape(catalog, release):
    objects = catalog['objects']
    if {item['name'] for item in objects} != set(TABLES) or any(item['kind'] != 'r' for item in objects):
        raise ValueError('Existing openartha objects do not match the six-table core')
    for item in objects:
        if sorted(column[0] for column in item['columns']) != release['columns'][item['name']]:
            raise ValueError('Existing openartha columns do not match the release')
        if not all(column[2] for column in item['columns']):
            raise ValueError('Existing openartha nullable columns are incompatible')
    # A marker is checked too; verify that critical constraints and indexes exist.
    constraints = [value for item in objects for value in item['constraints']]
    if sum(value[1] == 'p' for value in constraints) != 6 or sum(value[1] == 'f' for value in constraints) != 8:
        raise ValueError('Existing openartha keys are incompatible')
    realizations = next(item for item in objects if item['name'] == 'realizations')
    if not any('FOREIGN KEY (unit_id, revision_id)' in value[2] for value in realizations['constraints']):
        raise ValueError('Missing cross-revision constraint')
    expected = json.loads((ROOT / 'scripts/corpus-postgres/schema-shape.json').read_text())
    if schema_shape(catalog) != expected:
        raise ValueError('Existing openartha types, constraints, indexes, or defaults are incompatible')


def schema_shape(catalog):
    return [{key: item[key] for key in ['name', 'kind', 'columns', 'constraints', 'indexes']} for item in catalog['objects']]


def export_commands(directory, release):
    return '\n'.join(f"\\copy (SELECT {','.join(release['columns'][table])} FROM openartha.{table} ORDER BY {ORDERS[table]}) TO {lit(directory / (table + '.output.tsv'))} WITH (FORMAT text)" for table in TABLES)


def compare_export(directory, source, release):
    outputs = {table: (directory / f'{table}.output.tsv').open('rb') for table in TABLES}
    counts = dict.fromkeys(TABLES, 0)
    digest = hashlib.sha256()
    portable = directory / 'remote-reading.jsonl'
    try:
        with (source / 'reading.jsonl').open('rb') as lines, portable.open('wb') as exported:
            for line in lines:
                item = json.loads(line)
                table = item['table']
                raw = outputs[table].readline()
                fields = raw.removesuffix(b'\n').split(b'\t')
                if not raw or len(fields) != len(release['columns'][table]):
                    raise ValueError(f'Export row/column count mismatch: {table}')
                row = {name: proof.copy_decode(value) for name, value in zip(release['columns'][table], fields)}
                for name in NUMBERS.get(table, set()):
                    row[name] = int(row[name])
                if row != item['row']:
                    raise ValueError(f'Export row changed: {table}/{counts[table]}')
                # Re-encode returned values canonically, not by copying expected bytes.
                result = (proof.canonical({'table': table, 'row': row}) + '\n').encode()
                digest.update(result)
                exported.write(result)
                counts[table] += 1
        if any(output.read(1) for output in outputs.values()):
            raise ValueError('Export contains unexpected rows')
        if counts != release['counts'] or digest.hexdigest() != release['portableSha256']:
            raise ValueError('Export checksum/count mismatch')
    finally:
        for output in outputs.values():
            output.close()
    return portable


def transactional_import(source, output, release, marker, *, corrupt=False, reserved=False):
    ddl = SCHEMA.read_text()
    if reserved:
        # The provider console can provision only this empty, marked namespace,
        # with CREATE granted to runtime, without disclosing an admin secret.
        ddl = ddl.replace('CREATE SCHEMA openartha;\n', '', 1)
        reservation = marker.replace('/1 portable=', '/1 reserved portable=', 1)
        guard = f"""DO $$ BEGIN
          IF NOT EXISTS (SELECT 1 FROM pg_namespace WHERE nspname='openartha'
            AND has_schema_privilege(current_user,oid,'CREATE') AND obj_description(oid,'pg_namespace')={lit(reservation)})
            OR EXISTS(SELECT 1 FROM pg_class WHERE relnamespace='openartha'::regnamespace)
            OR EXISTS(SELECT 1 FROM pg_proc WHERE pronamespace='openartha'::regnamespace)
            OR EXISTS(SELECT 1 FROM pg_type WHERE typnamespace='openartha'::regnamespace)
          THEN RAISE EXCEPTION 'Reserved namespace changed; import refused'; END IF;
        END $$;"""
        ddl = guard + '\n' + ddl
    commands = ["BEGIN; SET LOCAL lock_timeout='5s'; SET LOCAL statement_timeout='1800s'; SET LOCAL idle_in_transaction_session_timeout='120s'; SET LOCAL max_parallel_workers_per_gather=0; SET LOCAL work_mem='8MB';",
                "DO $$ BEGIN PERFORM pg_advisory_xact_lock(1869636978, 1734964321); END $$;", ddl]
    for table in TABLES:
        input_file = source / f'{table}.tsv'
        if corrupt and table == 'units':
            input_file = output / 'corrupt.tsv'
            input_file.write_text('not\ta\tvalid\trow\n')
        commands.append(f"\\copy openartha.{table} ({','.join(release['columns'][table])}) FROM {lit(input_file)} WITH (FORMAT text)")
        commands.append(f"\\echo OPENARTHA_COPIED_{table}")
    commands.append(f'COMMENT ON TABLE openartha.revisions IS {lit(marker)};')
    if not reserved:
        commands.append(f'COMMENT ON SCHEMA openartha IS {lit(marker)};')
    commands.extend([export_commands(output, release), "SELECT 'OPENARTHA_READY_TO_VERIFY';"])
    error_path = output / 'psql.stderr'
    with error_path.open('w+') as errors:
        process = subprocess.Popen([PSQL, '-X', '-w', '-qAt', '-v', 'ON_ERROR_STOP=1'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=errors, text=True, bufsize=1)
        timeout = threading.Timer(3600, process.terminate)
        timeout.daemon = True
        timeout.start()
        try:
            process.stdin.write('\n'.join(commands) + '\n')
            process.stdin.flush()
            while True:
                line = process.stdout.readline()
                if not line:
                    errors.seek(0)
                    raise RuntimeError(safe_error(errors.read()))
                if line.strip().startswith('OPENARTHA_COPIED_'):
                    print(json.dumps({'stage': 'copied-uncommitted', 'table': line.strip().removeprefix('OPENARTHA_COPIED_')}), flush=True)
                if line.strip() == 'OPENARTHA_READY_TO_VERIFY':
                    break
            # Every returned field must equal the frozen source before COMMIT.
            compare_export(output, source, release)
            process.stdin.write("COMMIT; SELECT 'OPENARTHA_COMMITTED';\n")
            process.stdin.close()
            process.wait(timeout=60)
            tail = process.stdout.read()
            if process.returncode or 'OPENARTHA_COMMITTED' not in tail:
                errors.seek(0)
                raise RuntimeError('Commit result requires read-only reconciliation: ' + safe_error(errors.read()))
        finally:
            timeout.cancel()
            if process.poll() is None:
                process.terminate()
                process.wait(timeout=15)
            process.stdout.close()
            if not process.stdin.closed:
                process.stdin.close()


def operate(source, output, *, expected_target=None, corrupt=False):
    started = time.monotonic()
    release = json.loads((source / 'release.json').read_text())
    if sha(SCHEMA) != release['schemaSha256'] or sha(source / 'reading.jsonl') != release['portableSha256']:
        raise ValueError('Frozen source or schema changed')
    for table in TABLES:
        if sha(source / f'{table}.tsv') != release['copySha256'][table]:
            raise ValueError('COPY source changed')
    identity = read_json("SELECT json_build_object('database',current_database(),'role',current_user,'version',current_setting('server_version'),'canCreateSchema',has_database_privilege(current_user,current_database(),'CREATE'),'openarthaExists',EXISTS(SELECT 1 FROM pg_namespace WHERE nspname='openartha'),'schemaComment',(SELECT obj_description(oid,'pg_namespace') FROM pg_namespace WHERE nspname='openartha'),'schemaCreate',(SELECT has_schema_privilege(current_user,oid,'CREATE') FROM pg_namespace WHERE nspname='openartha'),'tableComment',(SELECT obj_description(c.oid,'pg_class') FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='openartha' AND c.relname='revisions'))")
    target = os.environ.get('OPENARTHA_TARGET_FINGERPRINT', 'local-rehearsal')
    if expected_target and target != expected_target:
        raise ValueError('Destination fingerprint mismatch; no writes attempted')
    outside_before = read_json(catalog_query(False))
    marker = f"openartha-gita-bootstrap/1 portable={release['portableSha256']} schema={release['schemaSha256']}"
    output.mkdir(parents=True, exist_ok=False)
    reservation = marker.replace('/1 portable=', '/1 reserved portable=', 1)
    reserved = identity['openarthaExists'] and identity['schemaComment'] == reservation and identity['tableComment'] is None and identity['schemaCreate']
    if identity['openarthaExists'] and not reserved:
        if identity['schemaComment'] not in [marker, reservation] or identity['tableComment'] != marker:
            raise ValueError('Existing openartha schema is unrecognized; refusing any change')
        before_own = read_json(catalog_query(True))
        validate_own_shape(before_own, release)
        sql("BEGIN READ ONLY; SET LOCAL statement_timeout='1800s';\n" + export_commands(output, release) + '\nCOMMIT;', timeout=3600)
        compare_export(output, source, release)
        outcome = 'already-imported-verified'
    else:
        if not reserved and not identity['canCreateSchema']:
            raise PermissionError('Connection lacks CREATE on this database; no writes attempted')
        transactional_import(source, output, release, marker, corrupt=corrupt, reserved=reserved)
        outcome = 'imported-verified'
    own = read_json(catalog_query(True))
    validate_own_shape(own, release)
    outside_after = read_json(catalog_query(False))
    if outside_before != outside_after:
        raise ValueError('Outside-schema catalog changed; investigate concurrent DDL; no automatic cleanup performed')
    sizes = read_json("SELECT json_build_object('schemaBytes',(SELECT sum(pg_total_relation_size(c.oid)) FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='openartha' AND c.relkind='r'),'databaseBytes',pg_database_size(current_database()))")
    receipt = {'status': outcome, 'targetFingerprint': target, 'serverVersion': identity['version'], 'schema': 'openartha', 'counts': release['counts'],
               'portableSha256': release['portableSha256'], 'schemaSha256': release['schemaSha256'], 'outsideCatalogSha256': digest_json(outside_after),
               'outsideCatalogUnchanged': True, 'schemaCatalogSha256': digest_json(own), 'allRowsComparedBeforeCommit': outcome == 'imported-verified',
               'consoleProvisionedNamespace': reserved, 'appCutover': False, 'd1Accessed': False, 'seconds': round(time.monotonic() - started, 3), 'sizes': sizes}
    (output / 'receipt.json').write_text(json.dumps(receipt, indent=2) + '\n')
    (output / 'schema-catalog.json').write_text(json.dumps(own, indent=2) + '\n')
    print(json.dumps(receipt), flush=True)
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', default=str(ROOT / 'work/corpus-postgres/gita'))
    parser.add_argument('--output', required=True)
    parser.add_argument('--expected-target', required=True)
    args = parser.parse_args()
    # connect.mjs sets this only after enforcing certificate/hostname verification.
    if os.environ.get('OPENARTHA_VERIFIED_TLS') != '1' or os.environ.get('PGSSLMODE') != 'verify-full':
        raise ValueError('Use connect.mjs for hosted operations with verified TLS')
    operate(Path(args.source).resolve(), Path(args.output).resolve(), expected_target=args.expected_target)


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        raise SystemExit(safe_error(str(error)))
