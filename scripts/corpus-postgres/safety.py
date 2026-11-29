"""Shared hosted import connection and catalog safeguards. No removal operation."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import threading
import uuid
ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('import_base', ROOT / 'scripts/corpus-postgres/operate.py')
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
TABLES = base.TABLES
HOSTED_TARGET = '4935a4a8d6b2eb69e5ff04886c148c6f49759a758504e741397f79a72c6f0d4b'
PRIMARY = {table: ['id'] for table in TABLES} | {'realizations': ['unit_id', 'ref_ordinal']}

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

def counts_query(conditions=None):
    return 'SELECT json_build_object(' + ','.join(
        base.lit(table) + f',(SELECT count(*) FROM openartha.{table} d' +
        (f' WHERE {conditions[table]}' if conditions else '') + ')' for table in TABLES) + ')'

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
        sentinel = 'OPENARTHA_IMPORT_' + uuid.uuid4().hex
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
        raise ValueError('Hosted import requires connect.mjs, verified TLS, and the exact authorized target fingerprint')
    return HOSTED_TARGET
