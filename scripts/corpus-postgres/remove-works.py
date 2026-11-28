#!/usr/bin/env python3
"""Remove exactly the authorized standalone Hebrew Bible and Ashtavakragita.

No removed text is exported or backed up. Receipts contain only identifiers,
counts and SHA-256 fingerprints. No schema changes or outside-schema writes.
Use connect.mjs --operation remove for the pinned hosted destination.
"""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import threading
import time
import uuid

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('removal_base', ROOT / 'scripts/corpus-postgres/operate.py')
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
TABLES = base.TABLES
WORKS = ('hebrew-bible', 'ashtavakragita')
HOSTED_TARGET = '4935a4a8d6b2eb69e5ff04886c148c6f49759a758504e741397f79a72c6f0d4b'
TARGETS = '(' + ','.join(base.lit(work) for work in WORKS) + ')'
PRIMARY = {table: ['id'] for table in TABLES} | {'realizations': ['unit_id', 'ref_ordinal']}


def removal_conditions(targets=TARGETS):
    revision = f'EXISTS (SELECT 1 FROM openartha.revisions r WHERE r.id=d.revision_id AND r.work_id IN {targets})'
    reference = f'EXISTS (SELECT 1 FROM openartha.reference_entries e WHERE e.id=d.reference_id AND e.work_id IN {targets})'
    target_reference = f'EXISTS (SELECT 1 FROM openartha.reference_entries e WHERE e.id=d.target_reference_id AND e.work_id IN {targets})'
    unit = f'EXISTS (SELECT 1 FROM openartha.units u JOIN openartha.revisions r ON r.id=u.revision_id WHERE u.id=d.unit_id AND r.work_id IN {targets})'
    return {
        'works': f'd.id IN {targets}',
        'revisions': f'd.work_id IN {targets}',
        'units': revision,
        'reference_entries': f'd.work_id IN {targets}',
        'realizations': f'({revision} OR {reference})',
        'relations': f'({unit} OR {target_reference})',
    }


CONDITIONS = removal_conditions()


def identity_query():
    return """SELECT json_build_object(
      'database',current_database(),'role',current_user,
      'serverAddress',inet_server_addr()::text,'serverPort',inet_server_port(),
      'serverVersion',current_setting('server_version'),
      'schemaComment',(SELECT obj_description(oid,'pg_namespace') FROM pg_namespace WHERE nspname='openartha'),
      'tableComment',obj_description('openartha.revisions'::regclass,'pg_class'),
      'tls',(SELECT ssl FROM pg_stat_ssl WHERE pid=pg_backend_pid()))"""


def safety_query():
    return """SELECT json_build_object(
      'functions',(SELECT count(*) FROM pg_proc WHERE pronamespace='openartha'::regnamespace),
      'triggers',(SELECT count(*) FROM pg_trigger t JOIN pg_class c ON c.oid=t.tgrelid WHERE c.relnamespace='openartha'::regnamespace AND NOT t.tgisinternal),
      'policies',(SELECT count(*) FROM pg_policy p JOIN pg_class c ON c.oid=p.polrelid WHERE c.relnamespace='openartha'::regnamespace),
      'rls',(SELECT count(*) FROM pg_class WHERE relnamespace='openartha'::regnamespace AND (relrowsecurity OR relforcerowsecurity)),
      'rules',(SELECT count(*) FROM pg_rewrite r JOIN pg_class c ON c.oid=r.ev_class WHERE c.relnamespace='openartha'::regnamespace),
      'externalIncomingForeignKeys',(SELECT count(*) FROM pg_constraint k JOIN pg_class target ON target.oid=k.confrelid JOIN pg_class source ON source.oid=k.conrelid WHERE k.contype='f' AND target.relnamespace='openartha'::regnamespace AND source.relnamespace<>'openartha'::regnamespace),
      'disabledOrUnvalidatedConstraints',(SELECT count(*) FROM pg_constraint k JOIN pg_class c ON c.oid=k.conrelid WHERE c.relnamespace='openartha'::regnamespace AND (NOT k.convalidated OR (k.contype='f' AND EXISTS(SELECT 1 FROM pg_trigger t WHERE t.tgconstraint=k.oid AND t.tgenabled<>'O')))))"""


def cross_work_query():
    return f"""SELECT json_build_object(
      'realizations',(SELECT count(*) FROM openartha.realizations d JOIN openartha.revisions r ON r.id=d.revision_id JOIN openartha.reference_entries e ON e.id=d.reference_id WHERE (r.work_id IN {TARGETS} OR e.work_id IN {TARGETS}) AND r.work_id<>e.work_id),
      'relations',(SELECT count(*) FROM openartha.relations d JOIN openartha.units u ON u.id=d.unit_id JOIN openartha.revisions r ON r.id=u.revision_id JOIN openartha.reference_entries e ON e.id=d.target_reference_id WHERE (r.work_id IN {TARGETS} OR e.work_id IN {TARGETS}) AND r.work_id<>e.work_id))"""


def counts_query(conditions=None):
    return 'SELECT json_build_object(' + ','.join(
        base.lit(table) + f',(SELECT count(*) FROM openartha.{table} d' +
        (f' WHERE {conditions[table]}' if conditions else '') + ')' for table in TABLES) + ')'


def fingerprint_queries():
    # Hash every complete retained row, in deterministic primary-key order.
    # Fixed-length row digests make concatenation unambiguous. Only aggregate
    # fingerprints cross the connection: no passage body ever reaches disk.
    queries = []
    for table in TABLES:
        order = ','.join('d.' + column + (' COLLATE "C"' if column not in base.NUMBERS.get(table, set()) else '') for column in PRIMARY[table])
        queries.append(f"""SELECT json_build_object('table',{base.lit(table)},'count',count(*),
          'sha256',encode(sha256(convert_to(coalesce(string_agg(
            encode(sha256(convert_to(to_jsonb(d)::text,'UTF8')),'hex'),'' ORDER BY {order}),''),'UTF8')),'hex'))
          FROM openartha.{table} d WHERE NOT ({CONDITIONS[table]});""")
    return '\n'.join(queries)


class Session:
    def __init__(self):
        # Ephemeral diagnostics only, never a persistent content export.
        self.errors = tempfile.TemporaryFile(mode='w+')
        self.process = subprocess.Popen([base.PSQL, '-X', '-w', '-qAt', '-v', 'ON_ERROR_STOP=1'],
                                        stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                        stderr=self.errors, text=True, bufsize=1)
        self.timer = threading.Timer(1200, self.process.terminate)
        self.timer.daemon = True
        self.timer.start()
        self.ended = False
        self.client_tls = None

    def connection_security(self):
        # PlanetScale terminates TLS at its proxy, so pg_stat_ssl on the
        # backend is not evidence of this client's encryption. psql asks its
        # own libpq connection. Parse privately and discard connection details.
        sentinel = 'OPENARTHA_TLS_' + uuid.uuid4().hex
        self.process.stdin.write('\\conninfo\n\\echo ' + sentinel + '\n')
        self.process.stdin.flush()
        protocol = None
        while True:
            line = self.process.stdout.readline()
            if not line:
                raise RuntimeError('Could not inspect client TLS connection; operation refused')
            if line.strip() == sentinel:
                return {'encrypted': protocol is not None, 'protocol': protocol,
                        'verificationMode': os.environ.get('PGSSLMODE')}
            match = re.match(r'^SSL connection \(protocol: (TLSv1\.[23]),', line.strip())
            if match:
                protocol = match.group(1)

    def step(self, query):
        sentinel = 'OPENARTHA_REMOVAL_' + uuid.uuid4().hex
        self.process.stdin.write(query.rstrip(';\n') + ';\n\\echo ' + sentinel + '\n')
        self.process.stdin.flush()
        lines = []
        while True:
            line = self.process.stdout.readline()
            if not line:
                self.errors.seek(0)
                raise RuntimeError(base.safe_error(self.errors.read()) or 'Connection closed; reconcile read-only before retrying')
            if line.strip() == sentinel:
                # PostgreSQL's json_agg can insert physical newlines inside
                # one JSON value; parse complete responses after the sentinel.
                remaining = ''.join(lines).strip()
                result = []
                decoder = json.JSONDecoder()
                while remaining:
                    value, end = decoder.raw_decode(remaining)
                    if not isinstance(value, dict):
                        raise RuntimeError('Unexpected database response; operation refused')
                    result.append(value)
                    remaining = remaining[end:].lstrip()
                return result
            lines.append(line)

    def one(self, query):
        result = self.step(query)
        if len(result) != 1:
            raise ValueError('Expected one metadata result; operation refused')
        return result[0]

    def finish(self, command):
        # A lost COMMIT acknowledgement must be reconciled read-only, never
        # automatically retried as another write.
        self.step(command)
        self.ended = True

    def close(self):
        self.timer.cancel()
        if self.process.poll() is None:
            if self.ended:
                self.process.stdin.close()
                self.process.wait(timeout=15)
            else:
                self.process.terminate()
                self.process.wait(timeout=15)
        if not self.process.stdin.closed:
            self.process.stdin.close()
        self.process.stdout.close()
        self.errors.close()


def connection_guard(local_fixture, expected_target):
    if local_fixture:
        expected = {'PGHOST': '127.0.0.1', 'PGPORT': '65432', 'PGDATABASE': 'postgres', 'PGUSER': 'v3_setup', 'PGSSLMODE': 'disable'}
        if any(os.environ.get(key) != value for key, value in expected.items()):
            raise ValueError('Local fixture requires explicit loopback:65432/postgres v3_setup with TLS disabled')
        if os.environ.get('PGOPTIONS') or os.environ.get('PGSERVICE'):
            raise ValueError('Local fixture cannot use libpq service or option overrides')
        return hashlib.sha256(b'127.0.0.1:65432/postgres').hexdigest()
    if (expected_target != HOSTED_TARGET or os.environ.get('OPENARTHA_TARGET_FINGERPRINT') != HOSTED_TARGET or
            os.environ.get('OPENARTHA_VERIFIED_TLS') != '1' or os.environ.get('PGSSLMODE') != 'verify-full'):
        raise ValueError('Hosted removal requires connect.mjs, verified TLS, and the exact authorized target fingerprint')
    return HOSTED_TARGET


def validate(session, baseline, local_fixture):
    state = session.one(identity_query())
    marker = f"openartha-gita-bootstrap/1 portable={baseline['portableSha256']} schema={baseline['schemaSha256']}"
    allowed_schema = [marker, marker.replace('/1 portable=', '/1 reserved portable=', 1)]
    if local_fixture:
        allowed_schema.append(None)
        local_identity = {'database': 'postgres', 'role': 'v3_setup', 'serverPort': 65432}
        if any(state[key] != value for key, value in local_identity.items()) or state['serverAddress'] not in ['127.0.0.1', '127.0.0.1/32']:
            raise ValueError('Connected server is not the authorized disposable local fixture')
    elif not session.client_tls or session.client_tls['encrypted'] is not True:
        raise ValueError('Hosted client session has no verified TLS evidence')
    if state['schemaComment'] not in allowed_schema or state['tableComment'] != marker:
        raise ValueError('Unrecognized bootstrap markers; removal refused')
    own = session.one(base.catalog_query(True))
    base.validate_own_shape(own, baseline)
    extras = session.one(safety_query())
    if any(extras.values()):
        raise ValueError('Unexpected trigger/function/policy/RLS/rule/external FK or disabled constraint; removal refused')
    crossing = session.one(cross_work_query())
    if any(crossing.values()):
        raise ValueError('Removed works have cross-work dependencies; removal refused')
    return state, own, session.one(base.catalog_query(False))


def operate(*, mode, output, expected_target=None, local_fixture=False):
    started = time.monotonic()
    target = connection_guard(local_fixture, expected_target)
    if output.exists():
        raise ValueError('Receipt already exists; choose a new path instead of overwriting evidence')
    baseline = json.loads((ROOT / 'work/corpus-postgres/gita/release.json').read_text())
    if base.sha(base.SCHEMA) != baseline['schemaSha256']:
        raise ValueError('Bootstrap schema checksum changed')
    session = Session()
    try:
        session.client_tls = session.connection_security()
        session.step("BEGIN" + (' READ ONLY' if mode == 'discover' else '') + "; SET LOCAL search_path=pg_catalog,pg_temp; SET LOCAL lock_timeout='5s'; SET LOCAL statement_timeout='180s'; SET LOCAL idle_in_transaction_session_timeout='60s'; SET LOCAL work_mem='64MB'; SET LOCAL max_parallel_workers_per_gather=0")
        # Inspect before locking so unexpected external FK paths never acquire
        # locks on another application's relations. Recheck under own locks.
        validate(session, baseline, local_fixture)
        if mode != 'discover':
            session.step("DO $$ BEGIN IF NOT pg_try_advisory_xact_lock(1869636978,1734964321) THEN RAISE EXCEPTION 'OpenArtha operator already active'; END IF; END $$; LOCK TABLE " + ','.join('openartha.' + table for table in TABLES) + ' IN SHARE ROW EXCLUSIVE MODE')
        state, own_before, outside_before = validate(session, baseline, local_fixture)
        total_before = session.one(counts_query())
        removed = session.one(counts_query(CONDITIONS))
        per_work = {work: session.one(counts_query(removal_conditions('(' + base.lit(work) + ')'))) for work in WORKS}
        retained_before = session.step(fingerprint_queries())
        if len(retained_before) != 6:
            raise ValueError('Incomplete retained row fingerprint')
        if any(total_before[t] != removed[t] + next(r['count'] for r in retained_before if r['table'] == t) for t in TABLES):
            raise ValueError('Removal closure and retained rows do not partition the corpus')
        if mode != 'discover':
            if removed['works'] != 2 or any(per_work[w]['works'] != 1 for w in WORKS):
                raise ValueError('Expected exactly both authorized works; use --discover to reconcile')
            print(json.dumps({'stage': 'locked-retained-rows-fingerprinted', 'mode': mode, 'removedCounts': removed}), flush=True)
            for table in ['relations', 'realizations', 'units', 'reference_entries', 'revisions', 'works']:
                deleted = session.one(f"WITH deleted AS (DELETE FROM openartha.{table} d WHERE {CONDITIONS[table]} RETURNING 1) SELECT json_build_object('count',count(*)) FROM deleted")
                if deleted['count'] != removed[table]:
                    raise ValueError('Deletion count differs from authorized closure: ' + table)
            if any(session.one(counts_query(CONDITIONS)).values()):
                raise ValueError('Authorized work closure remains after deletion')
            retained_after = session.step(fingerprint_queries())
            total_after = session.one(counts_query())
            if retained_before != retained_after or any(total_after[t] != total_before[t] - removed[t] for t in TABLES):
                raise ValueError('Retained corpus rows changed; transaction will roll back')
        else:
            retained_after, total_after = retained_before, total_before
        own_after, outside_after = session.one(base.catalog_query(True)), session.one(base.catalog_query(False))
        after_state = session.one(identity_query())
        if own_before != own_after or outside_before != outside_after or any(state[key] != after_state[key] for key in ['schemaComment', 'tableComment']):
            raise ValueError('Catalog or bootstrap markers changed; transaction will roll back')
        end = 'COMMIT' if mode == 'execute' else 'ROLLBACK'
        session.finish(end)
        receipt = {
            'format': 'openartha-work-removal/1', 'status': {'discover': 'read-only-discovered', 'rehearse': 'verified-and-rolled-back', 'execute': 'removed-and-verified'}[mode],
            'schema': 'openartha', 'workIds': list(WORKS), 'targetFingerprint': target, 'localFixture': local_fixture,
            'serverVersion': state['serverVersion'], 'countsBefore': total_before, 'removedCounts': removed,
            'clientTLS': session.client_tls, 'backendTLSObserved': state['tls'],
            'removedCountsByWork': per_work, 'countsAfter': total_before if mode == 'rehearse' else total_after,
            'retainedRows': retained_before, 'retainedRowsSha256': base.digest_json(retained_before),
            'fingerprintFormat': 'SHA256(concatenated SHA256(UTF8(to_jsonb(row)::text)) hexadecimal digests ordered by primary key using C text collation)',
            'retainedRowsIdenticalBeforeCommit': mode != 'discover',
            'ownCatalogUnchanged': True, 'outsideCatalogUnchanged': True, 'bootstrapMarkersUnchanged': True,
            'ownCatalogSha256': base.digest_json(own_after), 'outsideCatalogSha256': base.digest_json(outside_after),
            'crossWorkDependencies': False, 'externalIncomingForeignKeys': False, 'removedBodiesExported': False,
            'd1Accessed': False, 'unspammedMutated': False, 'seconds': round(time.monotonic() - started, 3),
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
    for mode in ['discover', 'rehearse', 'execute']:
        modes.add_argument('--' + mode, action='store_true')
    parser.add_argument('--output', required=True, help='Metadata-only JSON receipt path; must not exist')
    parser.add_argument('--expected-target')
    parser.add_argument('--local-fixture', action='store_true', help='Only the fixed loopback disposable v3_setup fixture')
    args = parser.parse_args()
    mode = next(mode for mode in ['discover', 'rehearse', 'execute'] if getattr(args, mode))
    operate(mode=mode, output=Path(args.output).resolve(), expected_target=args.expected_target, local_fixture=args.local_fixture)


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        raise SystemExit(base.safe_error(str(error)))
