#!/usr/bin/env python3
"""Resumable verified INSERT batches; publish the Worker only after completion.

Each bounded connection carries approximately two MiB of source TSV. A held direct
session advisory lock excludes other corpus operators. A failed connection is
never blindly retried: a fresh transaction compares any existing rows exactly.
"""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import time

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('companion_import', Path(__file__).with_name('import-hosted.py'))
core = importlib.util.module_from_spec(spec)
spec.loader.exec_module(core)
base = core.base
CHUNK_BYTES = 2 * 1024 * 1024


def batches(table, columns):
    with (core.PACKAGE / (table + '.tsv')).open('rb') as content:
        while lines := content.readlines(CHUNK_BYTES):
            rows = []
            for line in lines:
                fields = line.removesuffix(b'\n').split(b'\t')
                if len(fields) != len(columns):
                    raise ValueError('Invalid frozen TSV field count')
                row = {name: base.proof.copy_decode(value) for name, value in zip(columns, fields)}
                for name in base.NUMBERS.get(table, set()):
                    row[name] = int(row[name])
                rows.append(row)
            yield rows


def fingerprints(revision_ids):
    ids = '(' + ','.join(base.lit(value) for value in revision_ids) + ')'
    conditions = {
        'revisions': f'd.id IN {ids}', 'units': f'd.revision_id IN {ids}',
        'relations': f'EXISTS (SELECT 1 FROM openartha.units u WHERE u.id=d.unit_id AND u.revision_id IN {ids})',
    }
    queries = []
    for table in core.TABLES:
        order = ','.join('d.' + column + (' COLLATE "C"' if column not in base.NUMBERS.get(table, set()) else '')
                         for column in core.safety.PRIMARY[table])
        queries.append(f"""SELECT json_build_object('table',{base.lit(table)},'count',count(*),
          'sha256',encode(sha256(convert_to(coalesce(string_agg(
            encode(sha256(convert_to(to_jsonb(d)::text,'UTF8')),'hex'),'' ORDER BY {order}),''),'UTF8')),'hex'))
          FROM openartha.{table} d WHERE NOT ({conditions.get(table, 'false')});""")
    return '\n'.join(queries), conditions


def apply_batch(table, columns, rows, baseline, own_before, outside_before, local_fixture, rehearse):
    """Reconcile exact committed fields on each fresh connection before retry."""
    fields = ','.join(columns)
    for attempt in range(5):
        session = core.NodeSession()
        try:
            session.client_tls = session.connection_security()
            session.step("BEGIN; SET LOCAL search_path=pg_catalog,pg_temp; SET LOCAL lock_timeout='5s'; SET LOCAL statement_timeout='60s'")
            session.step('LOCK TABLE openartha.revisions,openartha.units,openartha.relations IN SHARE ROW EXCLUSIVE MODE')
            _, own, outside = core.validate(session, baseline, local_fixture)
            if own != own_before or outside != outside_before:
                raise ValueError('Catalog/grants changed during import')
            stored = session.request({'action': 'query',
                'sql': f"SELECT json_build_object('rows',coalesce(json_agg(d),'[]'::json)) FROM openartha.{table} d WHERE id=ANY($1::text[])",
                'values': [[row['id'] for row in rows]]})[0]['rows']
            existing = {row['id']: row for row in stored}
            if any(row['id'] in existing and existing[row['id']] != row for row in rows):
                raise ValueError('Existing immutable companion fields differ')
            missing = [row for row in rows if row['id'] not in existing]
            if missing:
                session.step(f'CREATE TEMP TABLE oa_reading_{table} (LIKE openartha.{table} INCLUDING CONSTRAINTS) ON COMMIT DROP')
                session.insert_batch(table, missing)
                session.step(f'CREATE UNIQUE INDEX ON pg_temp.oa_reading_{table}(id)')
                session.step(f'INSERT INTO openartha.{table} ({fields}) SELECT {fields} FROM pg_temp.oa_reading_{table} ON CONFLICT DO NOTHING')
                session.step(f"""DO $$ BEGIN IF EXISTS(
                  SELECT {fields} FROM pg_temp.oa_reading_{table}
                  EXCEPT SELECT {','.join('d.'+column for column in columns)}
                  FROM openartha.{table} d JOIN pg_temp.oa_reading_{table} s ON s.id=d.id)
                  THEN RAISE EXCEPTION 'Immutable companion batch conflict'; END IF; END $$""")
            session.finish('ROLLBACK' if rehearse else 'COMMIT')
            return len(missing)
        except RuntimeError as error:
            if attempt == 4 or not any(code in str(error) for code in ['ERR_SSL_', 'ECONNRESET', 'CONNECTION_ERROR', 'connection closed']):
                raise
            print(json.dumps({'stage': 'transient-connection-reconcile', 'table': table, 'attempt': attempt+1}), flush=True)
        finally:
            session.close()


def operate(output, expected_target, max_database_bytes, local_fixture=False, rehearse=False):
    started = time.monotonic()
    if output.exists():
        raise ValueError('Choose a new receipt path')
    if local_fixture:
        target = core.safety.connection_guard(True, expected_target)
    else:
        target = os.environ.get('OPENARTHA_TARGET_FINGERPRINT')
        if (target != core.safety.HOSTED_TARGET or target != expected_target or
                os.environ.get('OPENARTHA_VERIFIED_TLS') != '1' or os.environ.get('PGSSLMODE') != 'verify-full'):
            raise ValueError('Use the exact verified direct endpoint with verified TLS')
    package, baseline = core.load_package()
    revision_ids = [row['id'] for rows in batches('revisions', package['columns']['revisions']) for row in rows]
    if len(revision_ids) != package['counts']['revisions']:
        raise ValueError('Revision inventory changed')
    fingerprint_sql, members = fingerprints(revision_ids)
    control = core.NodeSession()
    try:
        control.client_tls = control.connection_security()
        control.step("BEGIN READ ONLY; SET LOCAL search_path=pg_catalog,pg_temp; SET LOCAL statement_timeout='180s'; SET LOCAL work_mem='64MB'")
        state, own_before, outside_before = core.validate(control, baseline, local_fixture)
        if not control.one("SELECT json_build_object('locked',pg_try_advisory_lock(1869636978,1734964321))")['locked']:
            raise ValueError('Another corpus operator is active')
        before = control.step(fingerprint_sql)
        if not local_fixture and before != json.loads((ROOT / 'research/corpus-model/hosted-work-removal.json').read_text())['retainedRows']:
            raise ValueError('Existing hosted corpus differs from the verified baseline')
        bytes_before = control.one("SELECT json_build_object('bytes',pg_database_size(current_database()))")['bytes']
        current = {table: control.one(f"SELECT json_build_object('count',count(*)) FROM openartha.{table} d WHERE {condition}")['count']
                   for table, condition in members.items()}
        remaining_bytes = sum((core.PACKAGE / (table + '.tsv')).stat().st_size *
                              max(0, package['counts'][table] - current[table]) / package['counts'][table]
                              for table in package['columns'])
        estimate = int(bytes_before + 4 * remaining_bytes + 256 * 1024 * 1024)
        if current != package['counts'] and (not max_database_bytes or estimate > max_database_bytes):
            raise ValueError('Companion import exceeds the explicit existing storage budget')
        control.finish('COMMIT')
        print(json.dumps({'stage': 'original-corpus-and-capacity-verified', 'databaseBytes': bytes_before, 'estimatedBytes': estimate, 'existingCompanions': current}), flush=True)
        inserted = {table: 0 for table in package['columns']}
        counts = {table: 0 for table in package['columns']}
        batch_count = 0
        for table, columns in package['columns'].items():
            for rows in batches(table, columns):
                inserted[table] += apply_batch(table, columns, rows, baseline, own_before, outside_before, local_fixture, rehearse)
                counts[table] += len(rows)
                batch_count += 1
                if batch_count <= 3 or batch_count % 10 == 0:
                    control.one("SELECT json_build_object('alive',true)")
                    print(json.dumps({'stage': 'verified-batches', 'batches': batch_count, 'rows': counts}), flush=True)
        if counts != package['counts']:
            raise ValueError('Imported inventory differs from frozen package')
        control.step("BEGIN READ ONLY; SET LOCAL search_path=pg_catalog,pg_temp; SET LOCAL statement_timeout='180s'; SET LOCAL work_mem='64MB'")
        after_state, own_after, outside_after = core.validate(control, baseline, local_fixture)
        after = control.step(fingerprint_sql)
        if before != after or own_before != own_after or outside_before != outside_after:
            raise ValueError('Retained corpus, schema/grants or outside catalog changed')
        if any(state[key] != after_state[key] for key in ['schemaComment','tableComment']):
            raise ValueError('Bootstrap markers changed')
        actual = {table: control.one(f"SELECT json_build_object('count',count(*)) FROM openartha.{table} d WHERE {condition}")['count']
                  for table, condition in members.items()}
        if not rehearse and actual != package['counts']:
            raise ValueError('Final companion inventory differs')
        control.finish('COMMIT')
        receipt = {
            'format': 'openartha-batched-reading-import/1', 'status': 'rehearsed' if rehearse else 'committed-and-verified',
            'manifest': package['manifestId'], 'manifestSha256': package['manifestSha256'],
            'targetFingerprint': target, 'localFixture': local_fixture, 'clientTLS': control.client_tls,
            'packageCounts': package['counts'], 'insertedCounts': inserted, 'verifiedBatches': batch_count,
            'transactionScope': 'one verified source batch; application release gated on final whole-package verification',
            'sourceBytesPerBatch': CHUNK_BYTES, 'everyImportedFieldEqualBeforeEachCommit': True,
            'previousCorpusUnchanged': True, 'retainedRows': after, 'schemaAndGrantsUnchanged': True,
            'outsideCatalogUnchanged': True, 'databaseBytesBefore': bytes_before,
            'explicitStorageBudgetBytes': max_database_bytes, 'd1Accessed': False,
            'unspammedMutated': False, 'billingChanged': False, 'seconds': round(time.monotonic()-started, 3),
        }
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(receipt, indent=2)+'\n')
        print(json.dumps(receipt), flush=True)
    finally:
        control.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--expected-target')
    parser.add_argument('--max-database-bytes', type=int, required=True)
    parser.add_argument('--local-fixture', action='store_true')
    parser.add_argument('--rehearse', action='store_true')
    args = parser.parse_args()
    if args.rehearse and not args.local_fixture:
        raise ValueError('Full rollback rehearsal uses the already-populated disposable fixture only')
    operate(args.output, args.expected_target, args.max_database_bytes, args.local_fixture, args.rehearse)


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        raise SystemExit(base.safe_error(str(error)))
