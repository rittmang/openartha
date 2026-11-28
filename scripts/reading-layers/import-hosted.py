#!/usr/bin/env python3
"""Atomic additive publication of the reviewed reading companions.

Credentials arrive only from connect.mjs. All persistent writes are INSERTs
inside openartha; every field and retained row is checked before COMMIT.
"""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import time

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('hosted_safety', ROOT / 'scripts/corpus-postgres/remove-works.py')
safety = importlib.util.module_from_spec(spec)
spec.loader.exec_module(safety)
base = safety.base
TABLES = base.TABLES
PACKAGE = ROOT / 'work/reading-layers/package'
MANIFEST_ID = 'reading-layers-a700bf362891e483384ec96e'
HOSTED_TARGETS = {
    safety.HOSTED_TARGET,
    # Original pooled endpoint, independently checked against the direct
    # endpoint's schema, grants, bootstrap markers and outside catalog.
    '7b78c3e7fdbc9541739451c44466a36d222e99e5a4d8a363d44efa27fe9b21fe',
}


class PsycopgSession:
    """Bounded SQL staging alternative to a long proxy COPY protocol stream."""
    def __init__(self):
        import psycopg
        self.connection = psycopg.connect(autocommit=True)
        self.client_tls = None

    def connection_security(self):
        info = self.connection.pgconn
        return {'encrypted': info.ssl_in_use,
                'protocol': None,
                'protocolNote': 'This driver exposes SSL usage but not negotiated protocol metadata.',
                'verificationMode': self.connection.info.get_parameters().get('sslmode')}

    def step(self, query):
        result = []
        with self.connection.cursor() as cursor:
            cursor.execute(query, prepare=False)
            while True:
                if cursor.description:
                    for row in cursor.fetchall():
                        if len(row) != 1 or not isinstance(row[0], dict):
                            raise ValueError('Unexpected operator query response')
                        result.append(row[0])
                if not cursor.nextset():
                    break
        return result

    def one(self, query):
        result = self.step(query)
        if len(result) != 1:
            raise ValueError('Expected exactly one metadata result')
        return result[0]

    def copy_from(self, table, columns, path):
        with path.open('rb') as content:
                # The hosted proxy drops COPY streams with TLS record errors,
                # including modern libpq. Use ordinary parameter-bound SQL
                # batches instead. All batches remain in the same transaction.
                completed = 0
                while lines := content.readlines(256 * 1024):
                    rows = []
                    for line in lines:
                        fields = line.removesuffix(b'\n').split(b'\t')
                        if len(fields) != len(columns):
                            raise ValueError('Frozen TSV field count differs: ' + table)
                        row = {name: base.proof.copy_decode(value) for name, value in zip(columns, fields)}
                        for name in base.NUMBERS.get(table, set()):
                            row[name] = int(row[name])
                        rows.append(row)
                    self.insert_batch(table, rows)
                    completed += len(lines)
                    if completed // 25000 != (completed - len(lines)) // 25000:
                        print(json.dumps({'stage': 'staging-batch', 'table': table, 'rows': completed}), flush=True)

    def insert_batch(self, table, rows):
        with self.connection.cursor() as cursor:
            cursor.execute(f'INSERT INTO pg_temp.oa_reading_{table} SELECT * FROM json_populate_recordset(NULL::pg_temp.oa_reading_{table}, %s::json)',
                           (json.dumps(rows, ensure_ascii=False),), prepare=False)

    def finish(self, command):
        self.step(command)

    def close(self):
        self.connection.close()


class NodeSession(PsycopgSession):
    """Use the application's pg/Node TLS stack instead of libpq."""
    def __init__(self):
        self.process = subprocess.Popen([os.environ.get('OPENARTHA_OPERATOR_NODE', 'node'),
                                         str(ROOT / 'scripts/reading-layers/pg-operator-bridge.mjs')],
                                        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                        text=True, bufsize=1)
        self.client_tls = None

    def request(self, message):
        self.process.stdin.write(json.dumps(message, ensure_ascii=False) + '\n')
        self.process.stdin.flush()
        line = self.process.stdout.readline()
        if not line:
            raise RuntimeError('Node database connection closed; reconcile before retrying')
        response = json.loads(line)
        if 'error' in response:
            raise RuntimeError('Node database operation failed: ' + response['error'])
        return response['result']

    def connection_security(self):
        result = self.request({'action': 'security'})
        if not result['authorized'] and result['verificationMode'] != 'disable':
            raise ValueError('Node client certificate validation failed')
        return result

    def step(self, query):
        return self.request({'action': 'query', 'sql': query})

    def insert_batch(self, table, rows):
        self.request({'action': 'query', 'sql': f'INSERT INTO pg_temp.oa_reading_{table} SELECT * FROM json_populate_recordset(NULL::pg_temp.oa_reading_{table}, $1::json)',
                      'values': [json.dumps(rows, ensure_ascii=False)]})

    def close(self):
        try:
            if self.process.poll() is None:
                self.request({'action': 'close'})
                self.process.stdin.close()
                self.process.wait(timeout=15)
        finally:
            if self.process.poll() is None:
                self.process.terminate()
                self.process.wait(timeout=15)
            if not self.process.stdin.closed:
                self.process.stdin.close()
            self.process.stdout.close()


def load_package():
    package = json.loads((PACKAGE / 'package.json').read_text())
    if package['format'] != 'openartha-reading-layers/1' or package['manifestId'] != MANIFEST_ID:
        raise ValueError('Only the locally reviewed companion release is authorized')
    if base.sha(ROOT / 'corpus/reading-layers/manifest.json') != package['manifestSha256']:
        raise ValueError('Reviewed manifest checksum changed')
    for name, digest in package['files'].items():
        if name not in ['revisions.tsv', 'units.tsv', 'relations.tsv'] or base.sha(PACKAGE / name) != digest:
            raise ValueError('Frozen COPY checksum changed: ' + name)
    baseline = json.loads((ROOT / 'work/corpus-postgres/gita/release.json').read_text())
    if base.sha(base.SCHEMA) != baseline['schemaSha256']:
        raise ValueError('Reviewed schema checksum changed')
    if set(package['columns']) != {'revisions', 'units', 'relations'}:
        raise ValueError('Companions may only add revisions, units and relations')
    for table, columns in package['columns'].items():
        if sorted(columns) != baseline['columns'][table]:
            raise ValueError('Package columns disagree with schema: ' + table)
    return package, baseline


def validate(session, baseline, local_fixture):
    state = session.one(safety.identity_query())
    marker = f"openartha-gita-bootstrap/1 portable={baseline['portableSha256']} schema={baseline['schemaSha256']}"
    markers = [marker, marker.replace('/1 portable=', '/1 reserved portable=', 1)]
    if local_fixture:
        markers.append(None)
        if state['database'] != 'postgres' or state['role'] != 'v3_setup' or state['serverPort'] != 65432:
            raise ValueError('Unexpected disposable fixture identity')
        if state['serverAddress'] not in ['127.0.0.1', '127.0.0.1/32']:
            raise ValueError('Fixture is not loopback')
    elif not session.client_tls or not session.client_tls['encrypted']:
        raise ValueError('Hosted import requires verified client TLS')
    if state['schemaComment'] not in markers or state['tableComment'] != marker:
        raise ValueError('Bootstrap identity changed')
    own = session.one(base.catalog_query(True))
    base.validate_own_shape(own, baseline)
    if any(session.one(safety.safety_query()).values()):
        raise ValueError('Unexpected trigger/function/policy/rule/RLS/external FK/constraint')
    if session.one("SELECT json_build_object('count',count(*)) FROM openartha.works WHERE id IN ('hebrew-bible','ashtavakragita')")['count']:
        raise ValueError('Previously deleted works must remain absent')
    return state, own, session.one(base.catalog_query(False))


def member(table):
    if table == 'revisions':
        return 'EXISTS (SELECT 1 FROM pg_temp.oa_reading_revisions s WHERE s.id=d.id)'
    if table == 'units':
        return 'EXISTS (SELECT 1 FROM pg_temp.oa_reading_revisions s WHERE s.id=d.revision_id)'
    if table == 'relations':
        return 'EXISTS (SELECT 1 FROM pg_temp.oa_reading_units s WHERE s.id=d.unit_id)'
    return 'false'


def retained_fingerprints():
    queries = []
    for table in TABLES:
        order = ','.join('d.' + column + (' COLLATE "C"' if column not in base.NUMBERS.get(table, set()) else '')
                         for column in safety.PRIMARY[table])
        queries.append(f"""SELECT json_build_object('table',{base.lit(table)},'count',count(*),
          'sha256',encode(sha256(convert_to(coalesce(string_agg(
            encode(sha256(convert_to(to_jsonb(d)::text,'UTF8')),'hex'),'' ORDER BY {order}),''),'UTF8')),'hex'))
          FROM openartha.{table} d WHERE NOT ({member(table)});""")
    return '\n'.join(queries)


def check_package(session, package):
    for table, columns in package['columns'].items():
        fields = ','.join(columns)
        session.step(f"""DO $$ BEGIN
          IF EXISTS ((SELECT {fields} FROM pg_temp.oa_reading_{table}
                      EXCEPT SELECT {fields} FROM openartha.{table} d WHERE {member(table)})
                     UNION ALL
                     (SELECT {fields} FROM openartha.{table} d WHERE {member(table)}
                      EXCEPT SELECT {fields} FROM pg_temp.oa_reading_{table}))
          THEN RAISE EXCEPTION 'Companion field/count conflict: {table}'; END IF;
        END $$""")


def operate(mode, output, expected_target, max_database_bytes, local_fixture=False, corrupt_copy=False, driver='psql'):
    started = time.monotonic()
    if local_fixture:
        target = safety.connection_guard(True, expected_target)
    else:
        target = os.environ.get('OPENARTHA_TARGET_FINGERPRINT')
        if (target not in HOSTED_TARGETS or target != expected_target or
                os.environ.get('OPENARTHA_VERIFIED_TLS') != '1' or os.environ.get('PGSSLMODE') != 'verify-full'):
            raise ValueError('Verified TLS and an explicitly pinned, independently discovered hosted endpoint are required')
    if output.exists():
        raise ValueError('Choose a new receipt path; never overwrite evidence')
    package, baseline = load_package()
    session = NodeSession() if driver == 'node' else PsycopgSession() if driver == 'psycopg' else safety.Session()
    try:
        session.client_tls = session.connection_security()
        session.step("BEGIN; SET LOCAL search_path=pg_catalog,pg_temp; SET LOCAL lock_timeout='5s'; SET LOCAL statement_timeout='600s'; SET LOCAL idle_in_transaction_session_timeout='120s'; SET LOCAL work_mem='64MB'; SET LOCAL max_parallel_workers_per_gather=0")
        validate(session, baseline, local_fixture)
        session.step("DO $$ BEGIN IF NOT pg_try_advisory_xact_lock(1869636978,1734964321) THEN RAISE EXCEPTION 'OpenArtha operator already active'; END IF; END $$; LOCK TABLE " + ','.join('openartha.' + table for table in TABLES) + ' IN SHARE ROW EXCLUSIVE MODE')
        state, own_before, outside_before = validate(session, baseline, local_fixture)
        total_before = session.one(safety.counts_query())
        for table, columns in package['columns'].items():
            session.step(f'CREATE TEMP TABLE oa_reading_{table} (LIKE openartha.{table} INCLUDING CONSTRAINTS) ON COMMIT DROP')
            path = PACKAGE / (table + '.tsv')
            if corrupt_copy and table == 'units':
                path = ROOT / 'work/reading-layers/hosted-corrupt-test.tsv'
                path.write_text('invalid\tcopy\trow\n')
            if driver in ['psycopg', 'node']:
                session.copy_from(table, columns, path)
            else:
                session.step(f"\\copy pg_temp.oa_reading_{table} ({','.join(columns)}) FROM {base.lit(path)} WITH (FORMAT text)")
            session.step(f'CREATE UNIQUE INDEX ON pg_temp.oa_reading_{table}(id)')
            count = session.one(f"SELECT json_build_object('count',count(*)) FROM pg_temp.oa_reading_{table}")['count']
            if count != package['counts'][table]:
                raise ValueError('Staged count differs: ' + table)
            print(json.dumps({'stage': 'copied-temporary', 'table': table, 'count': count}), flush=True)
        if session.one("SELECT json_build_object('count',count(*)) FROM pg_temp.oa_reading_revisions WHERE work_id NOT IN ('bible','quran')")['count']:
            raise ValueError('Only reviewed Bible/Quran companions are allowed')
        retained_before = session.step(retained_fingerprints())
        if len(retained_before) != 6:
            raise ValueError('Incomplete retained corpus fingerprint')
        if not local_fixture:
            expected = json.loads((ROOT / 'research/corpus-model/hosted-work-removal.json').read_text())['retainedRows']
            if retained_before != expected:
                raise ValueError('Hosted baseline differs from last verified retained corpus')
        bytes_before = session.one("SELECT json_build_object('bytes',pg_database_size(current_database()))")['bytes']
        missing = {}
        for table in package['columns']:
            missing[table] = session.one(f"SELECT json_build_object('count',count(*)) FROM pg_temp.oa_reading_{table} s WHERE NOT EXISTS (SELECT 1 FROM openartha.{table} d WHERE d.id=s.id)")['count']
        estimated_bytes = bytes_before + 4 * sum((PACKAGE / name).stat().st_size for name in package['files']) + 256 * 1024 * 1024
        if any(missing.values()) and (not max_database_bytes or estimated_bytes > max_database_bytes):
            raise ValueError('Import exceeds explicit existing storage budget')
        print(json.dumps({'stage': 'baseline-and-capacity-verified', 'missing': missing, 'databaseBytes': bytes_before, 'estimatedBytes': estimated_bytes}), flush=True)
        for table, columns in package['columns'].items():
            fields = ','.join(columns)
            session.step(f'INSERT INTO openartha.{table} ({fields}) SELECT {fields} FROM pg_temp.oa_reading_{table} ON CONFLICT DO NOTHING')
        check_package(session, package)
        retained_after = session.step(retained_fingerprints())
        if retained_after != retained_before:
            raise ValueError('Existing corpus changed; rolling back')
        total_after = session.one(safety.counts_query())
        if any(total_after[t] != total_before[t] + missing.get(t, 0) for t in TABLES):
            raise ValueError('Unexpected additional/deleted rows')
        after_state, own_after, outside_after = validate(session, baseline, local_fixture)
        if own_before != own_after or outside_before != outside_after or any(state[k] != after_state[k] for k in ['schemaComment','tableComment']):
            raise ValueError('Schema, grants or outside catalog changed')
        print(json.dumps({'stage': 'every-field-and-preservation-verified-before-commit', 'countsAfter': total_after}), flush=True)
        session.finish('COMMIT' if mode == 'execute' else 'ROLLBACK')
        receipt = {
            'format': 'openartha-hosted-reading-layers/1',
            'status': 'committed' if mode == 'execute' else 'verified-and-rolled-back',
            'manifest': package['manifestId'], 'manifestSha256': package['manifestSha256'],
            'targetFingerprint': target, 'localFixture': local_fixture,
            'driver': driver,
            'stagingTransport': 'parameter-bound-sql-batches' if driver in ['psycopg', 'node'] else 'copy',
            'clientTLS': session.client_tls, 'countsBefore': total_before,
            'packageCounts': package['counts'], 'insertedCounts': missing,
            'countsAfter': total_after if mode == 'execute' else total_before,
            'everyImportedFieldEqualBeforeCommit': True, 'retainedRowsUnchangedBeforeCommit': True,
            'retainedRows': retained_before, 'schemaAndGrantsUnchanged': True,
            'outsideCatalogUnchanged': True, 'ownCatalogSha256': base.digest_json(own_before),
            'outsideCatalogSha256': base.digest_json(outside_before),
            'databaseBytesBefore': bytes_before, 'estimatedBytes': estimated_bytes,
            'explicitStorageBudgetBytes': max_database_bytes,
            'd1Accessed': False, 'unspammedMutated': False, 'billingChanged': False,
            'seconds': round(time.monotonic() - started, 3),
        }
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(receipt, indent=2) + '\n')
        print(json.dumps(receipt), flush=True)
        return receipt
    finally:
        session.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument('--rehearse', action='store_true')
    modes.add_argument('--execute', action='store_true')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--expected-target')
    parser.add_argument('--max-database-bytes', type=int)
    parser.add_argument('--local-fixture', action='store_true')
    parser.add_argument('--driver', choices=['psql', 'psycopg', 'node'], default='psql')
    args = parser.parse_args()
    operate('execute' if args.execute else 'rehearse', args.output, args.expected_target,
            args.max_database_bytes, args.local_fixture, driver=args.driver)


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        raise SystemExit(base.safe_error(str(error)))
