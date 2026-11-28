#!/usr/bin/env python3
"""Frozen additive expansion. No persistent DDL, updates, deletes or repairs."""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import threading
import time

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('bootstrap', ROOT / 'scripts/corpus-postgres/operate.py')
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
TABLES = base.TABLES
PRIMARY = {table: ['id'] for table in TABLES} | {'realizations': ['unit_id', 'ref_ordinal']}


def identity():
    return base.read_json("SELECT json_build_object('serverVersion',current_setting('server_version'),'schemaComment',(SELECT obj_description(oid,'pg_namespace') FROM pg_namespace WHERE nspname='openartha'),'tableComment',(SELECT obj_description(c.oid,'pg_class') FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='openartha' AND c.relname='revisions'),'databaseBytes',pg_database_size(current_database()),'temporaryTablesAllowed',has_database_privilege(current_user,current_database(),'TEMP'))")


def discovery(output=None):
    result = {'targetFingerprint': os.environ.get('OPENARTHA_TARGET_FINGERPRINT', 'local-rehearsal'),
              'identity': identity(), 'ownCatalog': base.read_json(base.catalog_query(True)),
              'outsideCatalog': base.read_json(base.catalog_query(False)),
              'providerStorageLimit': None,
              'storageLimitNote': 'PostgreSQL database size does not establish provider allocation or free disk.'}
    if output:
        output.mkdir(parents=True, exist_ok=False)
        (output / 'discovery.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result), flush=True)
    return result


def packages(source, baseline):
    root = json.loads((source / 'release.json').read_text())
    if root.get('format') != 'openartha-expanded-import/1':
        raise ValueError('Unrecognized expansion manifest')
    result = {}
    for name, directory in [('baseline', baseline), ('delta', source / 'delta'), ('union', source / 'union')]:
        release = json.loads((directory / 'release.json').read_text())
        if release['schemaSha256'] != root['schemaSha256'] or base.sha(base.SCHEMA) != root['schemaSha256']:
            raise ValueError('Schema checksum mismatch')
        if base.sha(directory / 'reading.jsonl') != release['portableSha256'] or release['portableSha256'] != root[name + 'PortableSha256']:
            raise ValueError(f'{name} portable checksum mismatch')
        if (directory / 'reading.jsonl').stat().st_size != release['portableBytes']:
            raise ValueError(f'{name} portable size mismatch')
        if release['counts'] != root['counts'][name] or set(release['counts']) != set(TABLES):
            raise ValueError(f'{name} counts mismatch')
        for table in TABLES:
            if base.sha(directory / (table + '.tsv')) != release['copySha256'][table]:
                raise ValueError(f'{name} COPY checksum mismatch: {table}')
        result[name] = (directory, release)
    if any(release['columns'] != result['baseline'][1]['columns'] for _, release in result.values()):
        raise ValueError('Package columns disagree')
    validate_union(result)
    return root, result


def rows(directory, release):
    counts = dict.fromkeys(TABLES, 0)
    previous = None
    with (directory / 'reading.jsonl').open('rb') as content:
        for line in content:
            item = json.loads(line)
            table, row = item['table'], item['row']
            if table not in TABLES or sorted(row) != release['columns'][table]:
                raise ValueError('Portable row columns changed')
            key = (TABLES.index(table), *(row[name] for name in PRIMARY[table]))
            if previous is not None and key <= previous:
                raise ValueError('Portable rows not in unique canonical primary-key order')
            if line != (base.proof.canonical(item) + '\n').encode():
                raise ValueError('Portable row is not canonical')
            for name, value in row.items():
                if name in base.NUMBERS.get(table, set()):
                    if not isinstance(value, int) or isinstance(value, bool):
                        raise ValueError('Expected integer portable field')
                elif not isinstance(value, str) or '\0' in value:
                    raise ValueError('Expected non-NUL text portable field')
            previous = key
            counts[table] += 1
            yield key, item
    if counts != release['counts']:
        raise ValueError('Portable counts mismatch')


def validate_union(package):
    """Stream-merge exact baseline+delta; reject overlaps or silently changed rows."""
    left, right, target = [iter(rows(*package[name])) for name in ['baseline', 'delta', 'union']]
    a, b = next(left, None), next(right, None)
    while a is not None or b is not None:
        if a is not None and b is not None and a[0] == b[0]:
            raise ValueError('Delta collides with baseline primary key; no overwrite allowed')
        if b is None or (a is not None and a[0] < b[0]):
            expected, a = a, next(left, None)
        else:
            expected, b = b, next(right, None)
        if next(target, None) != expected:
            raise ValueError('Target is not the exact baseline plus delta')
    if next(target, None) is not None:
        raise ValueError('Target has unexpected rows')


def export_commands(directory, release, *, staging=False, gita=False):
    clauses = {
        'works': "id='gita'", 'revisions': "work_id='gita'", 'reference_entries': "work_id='gita'",
        'units': "revision_id IN (SELECT id FROM openartha.revisions WHERE work_id='gita')",
        'realizations': "revision_id IN (SELECT id FROM openartha.revisions WHERE work_id='gita')",
        'relations': "unit_id IN (SELECT u.id FROM openartha.units u JOIN openartha.revisions r ON r.id=u.revision_id WHERE r.work_id='gita')",
    }
    commands = []
    for table in TABLES:
        relation = 'pg_temp.oa_stage_' + table if staging else 'openartha.' + table
        where = ' WHERE ' + clauses[table] if gita else ''
        order = ','.join(name + (' COLLATE "C"' if name not in base.NUMBERS.get(table, set()) else '') for name in PRIMARY[table])
        commands.append(f"\\copy (SELECT {','.join(release['columns'][table])} FROM {relation}{where} ORDER BY {order}) TO {base.lit(directory / (table + '.output.tsv'))} WITH (FORMAT text)")
    return '\n'.join(commands)


def readonly_export(output, source, release, *, gita=False):
    output.mkdir(parents=True, exist_ok=False)
    base.sql("BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY; SET LOCAL statement_timeout='1800s';\n" + export_commands(output, release, gita=gita) + '\nCOMMIT;', timeout=3600)
    return base.compare_export(output, source, release)


def validate_destination(own, state, baseline_release):
    marker = f"openartha-gita-bootstrap/1 portable={baseline_release['portableSha256']} schema={baseline_release['schemaSha256']}"
    if state['schemaComment'] not in [marker, marker.replace('/1 portable=', '/1 reserved portable=', 1)] or state['tableComment'] != marker:
        raise ValueError('Original bootstrap identity changed; expansion refused')
    base.validate_own_shape(own, baseline_release)
    extras = base.read_json("SELECT json_build_object('functions',(SELECT count(*) FROM pg_proc WHERE pronamespace='openartha'::regnamespace),'triggers',(SELECT count(*) FROM pg_trigger t JOIN pg_class c ON c.oid=t.tgrelid WHERE c.relnamespace='openartha'::regnamespace AND NOT t.tgisinternal),'policies',(SELECT count(*) FROM pg_policy p JOIN pg_class c ON c.oid=p.polrelid WHERE c.relnamespace='openartha'::regnamespace),'rls',(SELECT count(*) FROM pg_class WHERE relnamespace='openartha'::regnamespace AND (relrowsecurity OR relforcerowsecurity)))")
    if any(extras.values()):
        raise ValueError('Unexpected OpenArtha function/trigger/policy/RLS; expansion refused')


def transaction(source, output, package, *, corrupt=False):
    baseline, baseline_release = package['baseline']
    delta, delta_release = package['delta']
    union, union_release = package['union']
    directories = {name: output / name for name in ['locked-baseline', 'staged-delta', 'verified-union', 'verified-gita']}
    for directory in directories.values():
        directory.mkdir()
    error_path = output / 'psql.stderr'
    with error_path.open('w+') as errors:
        process = subprocess.Popen([base.PSQL, '-X', '-w', '-qAt', '-v', 'ON_ERROR_STOP=1'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=errors, text=True, bufsize=1)
        timer = threading.Timer(3600, process.terminate)
        timer.daemon = True
        timer.start()

        def step(commands):
            process.stdin.write(commands + "\n\\echo OPENARTHA_STEP_READY\n")
            process.stdin.flush()
            while True:
                line = process.stdout.readline()
                if not line:
                    errors.seek(0)
                    raise RuntimeError(base.safe_error(errors.read()) or 'Expansion connection closed; transaction not acknowledged')
                if line.strip() == 'OPENARTHA_STEP_READY':
                    return
                if line.strip().startswith('OPENARTHA_STAGED_'):
                    print(json.dumps({'stage': 'copied-temporary', 'table': line.strip().removeprefix('OPENARTHA_STAGED_')}), flush=True)

        try:
            step("BEGIN; SET LOCAL lock_timeout='5s'; SET LOCAL statement_timeout='1800s'; SET LOCAL idle_in_transaction_session_timeout='120s'; SET LOCAL work_mem='8MB'; SET LOCAL max_parallel_workers_per_gather=0; SELECT pg_advisory_xact_lock(1869636978,1734964321); LOCK TABLE " + ','.join('openartha.' + table for table in TABLES) + ' IN SHARE ROW EXCLUSIVE MODE;\n' + export_commands(directories['locked-baseline'], baseline_release))
            base.compare_export(directories['locked-baseline'], baseline, baseline_release)
            print(json.dumps({'stage': 'locked-baseline-verified'}), flush=True)
            commands = []
            for table in TABLES:
                commands.append(f'CREATE TEMP TABLE oa_stage_{table} (LIKE openartha.{table} INCLUDING DEFAULTS INCLUDING CONSTRAINTS) ON COMMIT DROP;')
                input_file = delta / (table + '.tsv')
                if corrupt and table == 'units':
                    input_file = output / 'corrupt.tsv'
                    input_file.write_text('not\ta\tvalid\trow\n')
                commands.append(f"\\copy pg_temp.oa_stage_{table} ({','.join(delta_release['columns'][table])}) FROM {base.lit(input_file)} WITH (FORMAT text)")
                commands.append(f'\\echo OPENARTHA_STAGED_{table}')
            commands.append(export_commands(directories['staged-delta'], delta_release, staging=True))
            step('\n'.join(commands))
            base.compare_export(directories['staged-delta'], delta, delta_release)
            print(json.dumps({'stage': 'staged-delta-verified'}), flush=True)
            for table in TABLES:
                columns = delta_release['columns'][table]
                match = ' AND '.join('s.' + name + '=d.' + name for name in PRIMARY[table])
                different = 'ROW(' + ','.join('s.' + name for name in columns) + ') IS DISTINCT FROM ROW(' + ','.join('d.' + name for name in columns) + ')'
                step(f"DO $$ BEGIN IF EXISTS(SELECT 1 FROM pg_temp.oa_stage_{table} s JOIN openartha.{table} d ON {match} WHERE {different}) THEN RAISE EXCEPTION 'Unequal primary-key collision: {table}'; END IF; END $$;\nINSERT INTO openartha.{table} ({','.join(columns)}) SELECT {','.join('s.' + name for name in columns)} FROM pg_temp.oa_stage_{table} s WHERE NOT EXISTS(SELECT 1 FROM openartha.{table} d WHERE {match});")
                print(json.dumps({'stage': 'inserted-uncommitted', 'table': table}), flush=True)
            step(export_commands(directories['verified-union'], union_release) + '\n' + export_commands(directories['verified-gita'], baseline_release, gita=True))
            base.compare_export(directories['verified-union'], union, union_release)
            base.compare_export(directories['verified-gita'], baseline, baseline_release)
            print(json.dumps({'stage': 'union-and-gita-verified-before-commit'}), flush=True)
            process.stdin.write("COMMIT; SELECT 'OPENARTHA_EXPANSION_COMMITTED';\n")
            process.stdin.close()
            process.wait(timeout=90)
            tail = process.stdout.read()
            if process.returncode or 'OPENARTHA_EXPANSION_COMMITTED' not in tail:
                raise RuntimeError('Expansion commit acknowledgment lost; reconcile read-only before retrying')
        finally:
            timer.cancel()
            if process.poll() is None:
                process.terminate()
                process.wait(timeout=15)
            process.stdout.close()
            if not process.stdin.closed:
                process.stdin.close()


def operate(source, baseline, output, *, expected_target, max_database_bytes, corrupt=False):
    started = time.monotonic()
    target = os.environ.get('OPENARTHA_TARGET_FINGERPRINT', 'local-rehearsal')
    if target != expected_target:
        raise ValueError('Destination fingerprint mismatch; no writes attempted')
    root, package = packages(source, baseline)
    state = identity()
    own_before = base.read_json(base.catalog_query(True))
    outside_before = base.read_json(base.catalog_query(False))
    validate_destination(own_before, state, package['baseline'][1])
    output.mkdir(parents=True, exist_ok=False)
    counts = base.read_json("SELECT json_build_object(" + ','.join(base.lit(table) + f',(SELECT count(*) FROM openartha.{table})' for table in TABLES) + ')')
    if counts == package['union'][1]['counts']:
        readonly_export(output / 'verified-union', *package['union'])
        readonly_export(output / 'verified-gita', *package['baseline'], gita=True)
        outcome = 'already-expanded-verified'
    elif counts == package['baseline'][1]['counts']:
        # Explicit verified provider allocation is supplied by the operator;
        # PostgreSQL itself does not expose hosted-plan capacity.
        allowance = package['delta'][1]['portableBytes'] * 4 + 256 * 1024 * 1024
        if max_database_bytes <= 0 or state['databaseBytes'] + allowance > max_database_bytes:
            raise ValueError('Conservative shared-database capacity gate failed; no writes attempted')
        if not state['temporaryTablesAllowed']:
            raise PermissionError('Runtime lacks TEMP privilege; no writes attempted')
        transaction(source, output, package, corrupt=corrupt)
        outcome = 'expanded-verified'
    else:
        raise ValueError('Database is neither exact baseline nor exact target; no writes attempted')
    own_after = base.read_json(base.catalog_query(True))
    outside_after = base.read_json(base.catalog_query(False))
    after_state = identity()
    if own_before != own_after or outside_before != outside_after or any(state[key] != after_state[key] for key in ['schemaComment', 'tableComment']):
        raise ValueError('Catalog or bootstrap marker changed; inspect committed state; no automatic cleanup')
    validate_destination(own_after, after_state, package['baseline'][1])
    receipt = {'status': outcome, 'targetFingerprint': target, 'schema': 'openartha', 'serverVersion': state['serverVersion'],
               'baselinePortableSha256': root['baselinePortableSha256'], 'deltaPortableSha256': root['deltaPortableSha256'], 'unionPortableSha256': root['unionPortableSha256'],
               'gitaPortableSha256': package['baseline'][1]['portableSha256'], 'schemaSha256': root['schemaSha256'], 'expansionManifestSha256': base.sha(source / 'release.json'), 'counts': root['counts'],
               'allRowsComparedBeforeCommit': outcome == 'expanded-verified', 'readOnlyRerun': outcome == 'already-expanded-verified',
               'ownCatalogUnchanged': True, 'outsideCatalogUnchanged': True, 'bootstrapMarkersUnchanged': True,
               'ownCatalogSha256': base.digest_json(own_after), 'outsideCatalogSha256': base.digest_json(outside_after),
               'databaseBytesBefore': state['databaseBytes'], 'databaseBytesAfter': after_state['databaseBytes'], 'explicitMaxDatabaseBytes': max_database_bytes,
               'd1Accessed': False, 'unspammedMutated': False, 'appCutover': False, 'seconds': round(time.monotonic() - started, 3)}
    (output / 'receipt.json').write_text(json.dumps(receipt, indent=2) + '\n')
    print(json.dumps(receipt), flush=True)
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--discover', action='store_true')
    parser.add_argument('--source', default=str(ROOT / 'work/corpus-postgres/expanded'))
    parser.add_argument('--baseline', default=str(ROOT / 'work/corpus-postgres/gita'))
    parser.add_argument('--output')
    parser.add_argument('--expected-target')
    parser.add_argument('--max-database-bytes', type=int, default=0)
    args = parser.parse_args()
    if os.environ.get('OPENARTHA_VERIFIED_TLS') != '1' or os.environ.get('PGSSLMODE') != 'verify-full':
        raise ValueError('Use connect.mjs with verified TLS')
    if args.discover:
        discovery(Path(args.output).resolve() if args.output else None)
        return
    if not args.output or not args.expected_target:
        parser.error('--output and --expected-target are required for expansion')
    operate(Path(args.source).resolve(), Path(args.baseline).resolve(), Path(args.output).resolve(), expected_target=args.expected_target, max_database_bytes=args.max_database_bytes)


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        raise SystemExit(base.safe_error(str(error)))
