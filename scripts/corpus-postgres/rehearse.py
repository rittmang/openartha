#!/usr/bin/env python3
"""Exercise the actual bootstrap against a disposable Unix-socket-only cluster."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import tempfile
import sys

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('operation', ROOT / 'scripts/corpus-postgres/operate.py')
operation = importlib.util.module_from_spec(spec)
spec.loader.exec_module(operation)


def main():
    binaries = Path('/Applications/Postgres.app/Contents/Versions/latest/bin')
    parent = ROOT / 'work/corpus-postgres'
    parent.mkdir(parents=True, exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix='rehearsal-', dir=parent))
    cluster = run / 'data'
    # macOS Unix-domain socket path must fit sockaddr_un.
    socket = Path(tempfile.mkdtemp(prefix='oa-pg-'))
    socket.chmod(0o700)
    for key in list(os.environ):
        if key.startswith('PG') or key.startswith('OPENARTHA_'):
            del os.environ[key]
    os.environ.update(PGHOST=str(socket), PGPORT='65431', PGDATABASE='postgres', PGUSER='corpus_setup', PGPASSFILE='/dev/null', PGSERVICEFILE='/dev/null')

    def command(program, args):
        result = subprocess.run([str(binaries / program), *args], capture_output=True, text=True, timeout=120)
        if result.returncode:
            raise RuntimeError(result.stderr[-3000:])
        return result.stdout

    started = False
    try:
        command('initdb', ['-D', str(cluster), '-U', 'corpus_setup', '--encoding=UTF8', '--locale=C', '--auth-local=trust', '--auth-host=reject'])
        command('pg_ctl', ['-D', str(cluster), '-l', str(run / 'postgres.log'), '-o', f"-k {socket} -h '' -p 65431 -c max_connections=10 -c shared_buffers=64MB", '-w', 'start'])
        started = True
        locality = operation.read_json("SELECT json_build_object('tcp',inet_server_addr(),'listen',current_setting('listen_addresses'),'socket',current_setting('unix_socket_directories'))")
        if locality != {'tcp': None, 'listen': '', 'socket': str(socket)}:
            raise ValueError('Local-only guard failed')
        operation.sql("CREATE SCHEMA unrelated; CREATE TABLE unrelated.sentinel(id integer PRIMARY KEY, payload text NOT NULL); INSERT INTO unrelated.sentinel VALUES (1,'unchanged');")
        source = parent / 'gita'
        if '--reservation-only' in sys.argv:
            # Exercise the production path with no database CREATE privilege:
            # administrator owns/reserves namespace and grants only schema CREATE.
            release = json.loads((source / 'release.json').read_text())
            marker = f"openartha-gita-bootstrap/1 reserved portable={release['portableSha256']} schema={release['schemaSha256']}"
            operation.sql("CREATE ROLE corpus_runtime LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE; GRANT USAGE ON SCHEMA unrelated TO corpus_runtime; GRANT SELECT ON unrelated.sentinel TO corpus_runtime; CREATE SCHEMA openartha; GRANT USAGE,CREATE ON SCHEMA openartha TO corpus_runtime; COMMENT ON SCHEMA openartha IS " + operation.lit(marker))
            os.environ['PGUSER'] = 'corpus_runtime'
            before = operation.read_json(operation.catalog_query(False))
            try:
                operation.operate(source, run / 'failed-reservation', corrupt=True)
                raise ValueError('Corrupt reserved import unexpectedly passed')
            except RuntimeError as error:
                if 'missing data' not in str(error):
                    raise
            if operation.sql("SELECT count(*) FROM pg_class WHERE relnamespace='openartha'::regnamespace") != '0':
                raise ValueError('Failed reserved import leaked tables')
            if operation.sql("SELECT obj_description(oid,'pg_namespace') FROM pg_namespace WHERE nspname='openartha'") != marker:
                raise ValueError('Failed reserved import changed reservation')
            imported = operation.operate(source, run / 'success')
            rerun = operation.operate(source, run / 'rerun')
            if before != operation.read_json(operation.catalog_query(False)):
                raise ValueError('Reserved import changed outside catalog')
            if operation.sql('SELECT payload FROM unrelated.sentinel') != 'unchanged':
                raise ValueError('Reserved import changed unrelated data')
            report = {'status': 'passed', 'databaseCreatePrivilege': False, 'reservedSchemaImport': imported['status'], 'rerun': rerun['status'], 'rollbackLeavesEmptyReservation': True, 'unrelatedCatalogAndDataUnchanged': True, 'counts': imported['counts'], 'artifacts': str(run.relative_to(ROOT))}
            (ROOT / 'research/corpus-model/planetscale-reservation-rehearsal.json').write_text(json.dumps(report, indent=2) + '\n')
            print(json.dumps(report), flush=True)
            return
        before = operation.read_json(operation.catalog_query(False))
        try:
            operation.operate(source, run / 'failed-import', corrupt=True)
            raise ValueError('Corrupt import unexpectedly passed')
        except RuntimeError as error:
            if 'invalid input syntax' not in str(error) and 'missing data' not in str(error):
                raise
        if operation.sql("SELECT count(*) FROM pg_namespace WHERE nspname='openartha'") != '0':
            raise ValueError('Failed transaction leaked schema/data')
        if before != operation.read_json(operation.catalog_query(False)):
            raise ValueError('Failed transaction changed unrelated catalog')
        print('Corrupt mid-import rolled back all DDL/data.', flush=True)
        first = operation.operate(source, run / 'success')
        rerun = operation.operate(source, run / 'rerun')
        if first['status'] != 'imported-verified' or rerun['status'] != 'already-imported-verified':
            raise ValueError('Import/rerun outcomes failed')
        # Matching marker/data is insufficient if an integrity constraint vanished.
        definition = operation.sql("SELECT pg_get_constraintdef(oid) FROM pg_constraint WHERE conrelid='openartha.realizations'::regclass AND conname='realizations_state_check'")
        operation.sql('ALTER TABLE openartha.realizations DROP CONSTRAINT realizations_state_check')
        try:
            operation.operate(source, run / 'changed-constraint')
            raise ValueError('Missing constraint unexpectedly accepted')
        except ValueError as error:
            if 'types, constraints, indexes, or defaults' not in str(error):
                raise
        operation.sql('ALTER TABLE openartha.realizations ADD CONSTRAINT realizations_state_check ' + definition)
        # A recognized marker with corrupted contents must still refuse to repair.
        operation.sql("UPDATE openartha.units SET text='corrupted' WHERE id=(SELECT id FROM openartha.units ORDER BY id LIMIT 1)")
        try:
            operation.operate(source, run / 'corrupt-existing')
            raise ValueError('Changed existing row unexpectedly accepted')
        except ValueError as error:
            if 'Export row changed' not in str(error):
                raise
        # This is a disposable LOCAL cluster, never the hosted operation path.
        operation.sql('DROP SCHEMA openartha CASCADE; CREATE SCHEMA openartha; CREATE TABLE openartha.collision(id integer)')
        try:
            operation.operate(source, run / 'collision')
            raise ValueError('Unrecognized existing schema accepted')
        except ValueError as error:
            if 'unrecognized' not in str(error):
                raise
        if operation.sql('SELECT payload FROM unrelated.sentinel WHERE id=1') != 'unchanged':
            raise ValueError('Unrelated application data changed')
        report = {'status': 'passed', 'server': 'local PostgreSQL 16.6; TCP disabled', 'counts': first['counts'], 'atomicRollback': True, 'exactRoundTripBeforeCommit': True, 'idempotentReadOnlyRerun': True, 'alteredConstraintRefused': True, 'corruptedExistingRefused': True, 'schemaCollisionRefused': True, 'unrelatedCatalogAndDataUnchanged': True, 'artifacts': str(run.relative_to(ROOT))}
        (ROOT / 'research/corpus-model/planetscale-rehearsal.json').write_text(json.dumps(report, indent=2) + '\n')
        print(json.dumps(report), flush=True)
    finally:
        if started:
            command('pg_ctl', ['-D', str(cluster), '-m', 'fast', '-w', 'stop'])
        socket.rmdir()


if __name__ == '__main__':
    main()
