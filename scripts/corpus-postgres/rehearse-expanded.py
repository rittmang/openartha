#!/usr/bin/env python3
"""Full frozen-package additive proof on a disposable socket-only PostgreSQL."""
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('expansion', ROOT / 'scripts/corpus-postgres/expand.py')
expansion = importlib.util.module_from_spec(spec)
spec.loader.exec_module(expansion)
base = expansion.base


def replace_text(path, value):
    temporary = path.with_suffix(path.suffix + '.new')
    temporary.write_text(value)
    temporary.replace(path)


def change_revision_checksum(source, destination, checksum):
    """Make a hash-consistent candidate which conflicts with baseline UNIQUE."""
    shutil.copytree(source, destination, copy_function=os.link)
    first_revision = None
    for name in ['delta', 'union']:
        directory = destination / name
        portable = directory / 'reading.jsonl'
        changed = portable.with_suffix('.new')
        with portable.open() as original, changed.open('w') as output:
            for line in original:
                item = json.loads(line)
                if item['table'] == 'revisions' and (first_revision is None or item['row']['id'] == first_revision):
                    first_revision = item['row']['id']
                    item['row']['checksum'] = checksum
                    line = base.proof.canonical(item) + '\n'
                output.write(line)
        changed.replace(portable)
        release_path = directory / 'release.json'
        release = json.loads(release_path.read_text())
        columns = release['columns']['revisions']
        tsv = directory / 'revisions.tsv'
        lines = []
        for raw in tsv.read_bytes().splitlines():
            row = {column: base.proof.copy_decode(field) for column, field in zip(columns, raw.split(b'\t'))}
            if row['id'] == first_revision:
                row['checksum'] = checksum
            lines.append('\t'.join(base.proof.copy_encode(row[column]) for column in columns) + '\n')
        replace_text(tsv, ''.join(lines))
        release['portableSha256'] = base.sha(portable)
        release['portableBytes'] = portable.stat().st_size
        release['copySha256']['revisions'] = base.sha(tsv)
        replace_text(release_path, json.dumps(release, indent=2) + '\n')
    root_path = destination / 'release.json'
    root = json.loads(root_path.read_text())
    for name in ['delta', 'union']:
        root[name + 'PortableSha256'] = json.loads((destination / name / 'release.json').read_text())['portableSha256']
    replace_text(root_path, json.dumps(root, indent=2) + '\n')


def main():
    binaries = Path('/Applications/Postgres.app/Contents/Versions/latest/bin')
    parent = ROOT / 'work/corpus-postgres'
    run = Path(tempfile.mkdtemp(prefix='expanded-rehearsal-', dir=parent))
    socket = Path(tempfile.mkdtemp(prefix='oa-ex-'))
    socket.chmod(0o700)
    cluster = run / 'data'
    source, baseline = parent / 'expanded', parent / 'gita'
    for key in list(os.environ):
        if key.startswith('PG') or key.startswith('OPENARTHA_'):
            del os.environ[key]
    os.environ.update(PGHOST=str(socket), PGPORT='65432', PGDATABASE='postgres', PGUSER='corpus_setup', PGPASSFILE='/dev/null', PGSERVICEFILE='/dev/null')

    def command(program, args):
        result = subprocess.run([str(binaries / program), *args], capture_output=True, text=True, timeout=120)
        if result.returncode:
            raise RuntimeError(result.stderr[-3000:])
        return result.stdout

    def operate(label, *, package=source, capacity=10 * 1024 ** 3, target='local-rehearsal', corrupt=False):
        return expansion.operate(package, baseline, run / label, expected_target=target, max_database_bytes=capacity, corrupt=corrupt)

    def refuse(label, expected, **kwargs):
        try:
            operate(label, **kwargs)
        except (ValueError, RuntimeError) as error:
            if not any(value in str(error) for value in expected):
                raise
            print(json.dumps({'test': label, 'status': 'refused-as-required'}), flush=True)
            return
        raise ValueError(label + ' unexpectedly succeeded')

    started = False
    try:
        command('initdb', ['-D', str(cluster), '-U', 'corpus_setup', '--encoding=UTF8', '--locale=C', '--auth-local=trust', '--auth-host=reject'])
        command('pg_ctl', ['-D', str(cluster), '-l', str(run / 'postgres.log'), '-o', f"-k {socket} -h '' -p 65432 -c max_connections=10 -c shared_buffers=64MB", '-w', 'start'])
        started = True
        local = base.read_json("SELECT json_build_object('tcp',inet_server_addr(),'listen',current_setting('listen_addresses'),'socket',current_setting('unix_socket_directories'))")
        if local != {'tcp': None, 'listen': '', 'socket': str(socket)}:
            raise ValueError('Socket-only locality guard failed')
        release = json.loads((baseline / 'release.json').read_text())
        marker = f"openartha-gita-bootstrap/1 reserved portable={release['portableSha256']} schema={release['schemaSha256']}"
        base.sql("CREATE SCHEMA unrelated; CREATE TABLE unrelated.sentinel(id integer PRIMARY KEY,payload text NOT NULL); INSERT INTO unrelated.sentinel VALUES(1,'unchanged'); CREATE ROLE corpus_runtime LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE; GRANT USAGE ON SCHEMA unrelated TO corpus_runtime; GRANT SELECT ON unrelated.sentinel TO corpus_runtime; CREATE SCHEMA openartha; GRANT USAGE,CREATE ON SCHEMA openartha TO corpus_runtime; COMMENT ON SCHEMA openartha IS " + base.lit(marker))
        os.environ['PGUSER'] = 'corpus_runtime'
        outside = base.read_json(base.catalog_query(False))
        base.operate(baseline, run / 'gita-bootstrap')
        own = base.read_json(base.catalog_query(True))
        refuse('wrong-target', ['fingerprint'], target='wrong-endpoint')
        refuse('capacity', ['capacity gate'], capacity=1)
        refuse('corrupt-stage', ['missing data', 'invalid input syntax'], corrupt=True)
        expansion.readonly_export(run / 'rollback-proof', baseline, release)
        checksum = base.sql('SELECT checksum FROM openartha.revisions ORDER BY id LIMIT 1')
        conflicted = run / 'secondary-unique-package'
        change_revision_checksum(source, conflicted, checksum)
        refuse('secondary-unique', ['duplicate key value violates unique constraint'], package=conflicted)
        expansion.readonly_export(run / 'secondary-rollback-proof', baseline, release)
        # Changed baseline content must be refused even if counts and markers agree.
        original = base.read_json("SELECT json_build_object('id',id,'text',text) FROM openartha.units ORDER BY id LIMIT 1")
        base.sql('UPDATE openartha.units SET text=\'changed\' WHERE id=' + base.lit(original['id']))
        refuse('changed-baseline', ['Export row changed'])
        base.sql('UPDATE openartha.units SET text=' + base.lit(original['text']) + ' WHERE id=' + base.lit(original['id']))
        # The complete shape check must run before expansion.
        definition = base.sql("SELECT pg_get_constraintdef(oid) FROM pg_constraint WHERE conrelid='openartha.realizations'::regclass AND conname='realizations_state_check'")
        base.sql('ALTER TABLE openartha.realizations DROP CONSTRAINT realizations_state_check')
        refuse('changed-constraint', ['types, constraints, indexes, or defaults'])
        base.sql('ALTER TABLE openartha.realizations ADD CONSTRAINT realizations_state_check ' + definition)
        success = operate('success')
        os.environ['PGOPTIONS'] = '-c default_transaction_read_only=on'
        try:
            rerun = operate('readonly-rerun', capacity=0)
        finally:
            del os.environ['PGOPTIONS']
        base.sql('UPDATE openartha.units SET text=\'changed\' WHERE id=' + base.lit(original['id']))
        refuse('changed-target', ['Export row changed'])
        base.sql('UPDATE openartha.units SET text=' + base.lit(original['text']) + ' WHERE id=' + base.lit(original['id']))
        if success['status'] != 'expanded-verified' or rerun['status'] != 'already-expanded-verified':
            raise ValueError('Unexpected expansion/rerun status')
        if own != base.read_json(base.catalog_query(True)) or outside != base.read_json(base.catalog_query(False)):
            raise ValueError('Catalog changed outside added rows')
        if base.sql('SELECT payload FROM unrelated.sentinel') != 'unchanged':
            raise ValueError('Unrelated application data changed')
        report = {'status': 'passed', 'server': 'local PostgreSQL 16.6; TCP disabled', 'fullFrozenPackage': True,
                  'counts': success['counts'], 'atomicRollback': True, 'secondaryUniqueCollisionRolledBack': True,
                  'changedBaselineRefused': True, 'changedTargetRefused': True, 'alteredConstraintRefused': True,
                  'wrongEndpointRefused': True, 'capacityGateRefused': True, 'exactStageUnionAndGitaBeforeCommit': True,
                  'defaultReadOnlyRerun': True, 'bootstrapMarkersAndSchemaUnchanged': True, 'unrelatedCatalogAndDataUnchanged': True,
                  'artifacts': str(run.relative_to(ROOT))}
        (ROOT / 'research/corpus-model/planetscale-expanded-rehearsal.json').write_text(json.dumps(report, indent=2) + '\n')
        print(json.dumps(report), flush=True)
    finally:
        if started:
            command('pg_ctl', ['-D', str(cluster), '-m', 'fast', '-w', 'stop'])
        socket.rmdir()


if __name__ == '__main__':
    main()
