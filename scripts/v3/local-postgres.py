#!/usr/bin/env python3
"""Disposable local API verification only. Never reads remote credentials."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
STATE = ROOT / 'work/v3/local-postgres.json'
BIN = Path(os.environ.get('OPENARTHA_TEST_PG_BIN', '/Applications/Postgres.app/Contents/Versions/latest/bin'))


def run(name, args, **kwargs):
    env = {k: v for k, v in os.environ.items() if not k.startswith(('PG', 'OPENARTHA_'))}
    env.update(PGPASSFILE='/dev/null', PGSERVICEFILE='/dev/null')
    result = subprocess.run([str(BIN / name), *args], env=env, capture_output=True, text=True, timeout=180, **kwargs)
    if result.returncode:
        raise RuntimeError(result.stderr[-4000:])
    return result.stdout


def main():
    STATE.parent.mkdir(parents=True, exist_ok=True)
    if sys.argv[1:] == ['stop']:
        state = json.loads(STATE.read_text())
        run('pg_ctl', ['-D', state['cluster'], '-m', 'fast', '-w', 'stop'])
        STATE.unlink()
        print('Disposable V3 PostgreSQL stopped.')
        return
    if STATE.exists():
        raise RuntimeError('Local cluster state already exists; stop it before starting another.')
    port = int(os.environ.get('OPENARTHA_TEST_PG_PORT', '65432'))
    directory = Path(tempfile.mkdtemp(prefix='postgres-', dir=STATE.parent))
    cluster = directory / 'data'
    started = False
    try:
        run('initdb', ['-D', str(cluster), '-U', 'v3_setup', '--encoding=UTF8', '--locale=C', '--auth-local=trust', '--auth-host=trust'])
        run('pg_ctl', ['-D', str(cluster), '-l', str(directory / 'postgres.log'), '-o', f'-h 127.0.0.1 -p {port} -c max_connections=20 -c shared_buffers=64MB', '-w', 'start'])
        started = True
        args = ['-X', '-v', 'ON_ERROR_STOP=1', '-h', '127.0.0.1', '-p', str(port), '-U', 'v3_setup', '-d', 'postgres']
        release = json.loads((ROOT / 'work/corpus-postgres/gita/release.json').read_text())
        schema = (ROOT / 'scripts/corpus-postgres/schema.sql').read_text()
        commands = ['BEGIN;', schema]
        # Follow FK dependency order.
        for table in ['works', 'revisions', 'units', 'reference_entries', 'realizations', 'relations']:
            columns = release['columns'][table]
            file = ROOT / f'work/corpus-postgres/gita/{table}.tsv'
            commands.append(f"\\copy openartha.{table} ({','.join(columns)}) FROM '{str(file).replace(chr(39), chr(39)*2)}' WITH (FORMAT text)")
        marker = f"openartha-gita-bootstrap/1 portable={release['portableSha256']} schema={release['schemaSha256']}"
        commands += [f"COMMENT ON TABLE openartha.revisions IS '{marker}';",
                     'CREATE ROLE v3_reader LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE;',
                     'GRANT USAGE ON SCHEMA openartha TO v3_reader;',
                     'GRANT SELECT ON ALL TABLES IN SCHEMA openartha TO v3_reader;',
                     'CREATE SCHEMA unrelated; CREATE TABLE unrelated.sentinel(value text); INSERT INTO unrelated.sentinel VALUES (\'unchanged\');',
                     'COMMIT; ANALYZE;']
        run('psql', args, input='\n'.join(commands))
        state = {'cluster': str(cluster), 'directory': str(directory), 'port': port,
                 'url': f'postgresql://v3_reader@127.0.0.1:{port}/postgres?sslmode=disable'}
        STATE.write_text(json.dumps(state, indent=2) + '\n')
        print(f'Disposable V3 PostgreSQL ready on loopback port {port}, SELECT-only API role.')
    except BaseException:
        if started:
            run('pg_ctl', ['-D', str(cluster), '-m', 'fast', '-w', 'stop'])
        shutil.rmtree(directory)
        raise


if __name__ == '__main__':
    main()
