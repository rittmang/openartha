#!/usr/bin/env python3
"""Idempotent companions import into the disposable loopback fixture ONLY.

No remote mode, credentials, schema changes, source replacements or deletion.
"""
import hashlib
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('fixture', ROOT / 'scripts/v3/local-postgres.py')
fixture = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fixture)


def main():
    state = json.loads(fixture.STATE.read_text())
    cluster = Path(state['cluster']).resolve()
    if not cluster.is_relative_to(ROOT / 'work/v3') or not (cluster / 'postmaster.pid').exists():
        raise ValueError('Disposable cluster guard failed')
    package_dir = ROOT / 'work/reading-layers/package'
    package = json.loads((package_dir / 'package.json').read_text())
    manifest = ROOT / 'corpus/catalogs/reading-layers.json'
    if hashlib.sha256(manifest.read_bytes()).hexdigest() != package['manifestSha256']:
        raise ValueError('Manifest changed after preparation')
    for name, checksum in package['files'].items():
        if hashlib.sha256((package_dir / name).read_bytes()).hexdigest() != checksum:
            raise ValueError('Frozen COPY changed: ' + name)
    args = ['-X', '-qAt', '-v', 'ON_ERROR_STOP=1', '-h', '127.0.0.1', '-p', str(int(state['port'])), '-U', 'v3_setup', '-d', 'postgres']
    expected_cluster = str(cluster).replace("'", "''")
    commands = ['BEGIN;', f"DO $$ BEGIN IF current_setting('data_directory') <> '{expected_cluster}' THEN RAISE EXCEPTION 'Disposable server identity mismatch'; END IF; END $$;",
                "SET LOCAL statement_timeout='120s';", "SET LOCAL work_mem='64MB';", "SELECT pg_advisory_xact_lock(816263058);", 'SET LOCAL lock_timeout=\'2s\';']
    for name, columns in package['columns'].items():
        commands.append('CREATE TEMP TABLE stage_' + name + ' (LIKE openartha.' + name + ');')
        path = str(package_dir / (name + '.tsv')).replace("'", "''")
        commands.append(f"\\copy stage_{name} ({','.join(columns)}) FROM '{path}' WITH (FORMAT text)")
        commands.append(f'CREATE UNIQUE INDEX ON stage_{name}(id);')
    # Capture original rows excluding this exact additive set, including unrelated
    # sentinel, reference mappings and DDL. Detect mutation before committing.
    excluded = {
        'revisions': 't.id NOT IN (SELECT id FROM stage_revisions)',
        'units': 't.revision_id NOT IN (SELECT id FROM stage_revisions)',
        'relations': 'NOT EXISTS (SELECT 1 FROM stage_units s WHERE s.id=t.unit_id)',
        'works': 'true', 'reference_entries': 'true', 'realizations': 'true',
    }
    fingerprints = []
    for name, condition in excluded.items():
        order = 't.unit_id,t.ref_ordinal' if name == 'realizations' else 't.id'
        fingerprints.append(f"SELECT '{name}' AS name,count(*) AS count,md5(string_agg(md5(t::text),'' ORDER BY {order})) AS hash FROM openartha.{name} t WHERE {condition}")
    fingerprint = ' UNION ALL '.join(fingerprints)
    commands += ['CREATE TEMP TABLE before_rows AS ' + fingerprint + ';',
                 "CREATE TEMP TABLE before_sentinel AS SELECT * FROM unrelated.sentinel;",
                 "CREATE TEMP TABLE before_schema AS SELECT c.oid,c.relname,c.relacl,c.relowner,obj_description(c.oid,'pg_class') AS comment FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='openartha';"]
    for name, columns in package['columns'].items():
        fields = ','.join(columns)
        commands += [f'INSERT INTO openartha.{name} ({fields}) SELECT {fields} FROM stage_{name} ON CONFLICT DO NOTHING;',
                     f"DO $$ BEGIN IF EXISTS(SELECT {fields} FROM stage_{name} EXCEPT SELECT {fields} FROM openartha.{name}) THEN RAISE EXCEPTION 'Reading layer conflict in {name}'; END IF; END $$;"]
    commands += ['CREATE TEMP TABLE after_rows AS ' + fingerprint + ';',
                 "DO $$ BEGIN IF EXISTS((SELECT * FROM before_rows EXCEPT SELECT * FROM after_rows) UNION ALL (SELECT * FROM after_rows EXCEPT SELECT * FROM before_rows)) THEN RAISE EXCEPTION 'Existing corpus changed'; END IF;",
                 "IF EXISTS((SELECT * FROM before_sentinel EXCEPT SELECT * FROM unrelated.sentinel) UNION ALL (SELECT * FROM unrelated.sentinel EXCEPT SELECT * FROM before_sentinel)) THEN RAISE EXCEPTION 'Unrelated sentinel changed'; END IF;",
                 "IF EXISTS(SELECT * FROM before_schema EXCEPT SELECT c.oid,c.relname,c.relacl,c.relowner,obj_description(c.oid,'pg_class') FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='openartha') THEN RAISE EXCEPTION 'Schema changed'; END IF; END $$;",
                 'COMMIT;', 'ANALYZE openartha.revisions; ANALYZE openartha.units; ANALYZE openartha.relations;']
    fixture.run('psql', args, input='\n'.join(commands))
    report = {'status': 'passed', 'target': 'disposable-loopback-only', 'manifest': package['manifestId'],
              'counts': package['counts'], 'everyImportedFieldEqual': True, 'previousCorpusUnchanged': True,
              'schemaUnchanged': True, 'unrelatedSentinelUnchanged': True, 'remoteAccess': False}
    report_path = ROOT / 'research/corpus-model/reading-layers-local-import.json'
    report_path.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report))


if __name__ == '__main__':
    main()
