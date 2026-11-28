#!/usr/bin/env python3
"""Load the complete frozen delta into the existing disposable loopback fixture.

This is local test setup, not the hosted operator. It never reads credentials.
"""
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('local', ROOT / 'scripts/v3/local-postgres.py')
local = importlib.util.module_from_spec(spec)
spec.loader.exec_module(local)
state = json.loads(local.STATE.read_text())
directory = Path(state['cluster']).resolve()
if not directory.is_relative_to(ROOT / 'work/v3') or not (directory / 'postmaster.pid').exists():
    raise ValueError('Disposable cluster locality guard failed')
port = int(state['port'])
args = ['-X', '-qAt', '-v', 'ON_ERROR_STOP=1', '-h', '127.0.0.1', '-p', str(port), '-U', 'v3_setup', '-d', 'postgres']
source = ROOT / 'work/corpus-postgres/expanded'
package = json.loads((source / 'release.json').read_text())
tables = ['works', 'revisions', 'units', 'reference_entries', 'realizations', 'relations']
counts = json.loads(local.run('psql', args, input="SELECT json_build_object(" + ','.join(f"'{t}',(SELECT count(*) FROM openartha.{t})" for t in tables) + ');'))
if counts == package['counts']['union']:
    print('Complete expanded local fixture already loaded.')
elif counts == package['counts']['baseline']:
    delta = json.loads((source / 'delta/release.json').read_text())
    commands = ['BEGIN;']
    for table in tables:
        path = str(source / f'delta/{table}.tsv').replace("'", "''")
        commands.append(f"\\copy openartha.{table} ({','.join(delta['columns'][table])}) FROM '{path}' WITH (FORMAT text)")
    commands.append('COMMIT; ANALYZE openartha.revisions; ANALYZE openartha.units; ANALYZE openartha.realizations; ANALYZE openartha.reference_entries; ANALYZE openartha.relations;')
    local.run('psql', args, input='\n'.join(commands))
    print(json.dumps({'status': 'complete-expanded-local-fixture-loaded', 'counts': package['counts']['union']}))
else:
    raise ValueError('Local fixture is neither original baseline nor complete target')
