#!/usr/bin/env python3
"""One real Bible plus up to 1,000 full citation indexes, in a fresh socket-only DB.

Never reads credentials or connects to an existing server. Deletes its own cluster
on completion, retaining only measured results. This is not a PS-5 load test.
"""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil
import statistics
import subprocess
import tempfile
import time

ROOT = Path(__file__).resolve().parents[2]
BIN = Path('/Applications/Postgres.app/Contents/Versions/latest/bin')
FIXTURE = ROOT / 'work/scale-1000/bible'
REPORT = ROOT / 'research/corpus-model/scale-1000/postgres-capacity.json'


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--work-counts', default='1,10,100,1000')
    args = parser.parse_args()
    scales = [int(value) for value in args.work_counts.split(',')]
    if not scales or min(scales) < 1 or max(scales) > 1000:
        raise ValueError('Invalid bounded scale')
    if shutil.disk_usage(ROOT).free < 40 * 1024**3:
        raise RuntimeError('Need 40 GiB disposable local disk headroom')
    measurements = json.loads((ROOT / 'research/corpus-model/scale-1000/bible-measurements.json').read_text())
    fixture = json.loads((FIXTURE / 'fixture.json').read_text())
    references = json.loads((FIXTURE / 'references.json').read_text())
    directory = Path(tempfile.mkdtemp(prefix='openartha-scale-'))
    cluster, socket = directory / 'data', directory / 'socket'
    socket.mkdir()
    environment = {key: value for key, value in os.environ.items() if not key.startswith(('PG', 'OPENARTHA_'))}
    environment.update(PGPASSFILE='/dev/null', PGSERVICEFILE='/dev/null')
    common = ['-X', '-qAt', '-v', 'ON_ERROR_STOP=1', '-h', str(socket), '-p', '65439', '-U', 'scale_owner', '-d', 'postgres']

    def run(binary, arguments, data=None, timeout=1200):
        completed = subprocess.run([str(BIN / binary), *arguments], input=data, env=environment,
                                   text=True, capture_output=True, timeout=timeout)
        if completed.returncode:
            raise RuntimeError(completed.stderr[-3000:])
        return completed.stdout.strip()

    def sql(value, timeout=1200):
        return run('psql', common, value, timeout)

    def literal(value):
        return "'" + value.replace("'", "''") + "'"

    def save(result):
        REPORT.write_text(json.dumps(result, indent=2) + '\n')

    report = {'status': 'running', 'startedAt': datetime.now(timezone.utc).isoformat(),
              'method': 'Disposable socket-only PostgreSQL; actual full Bible import, original-schema indexed citation lookup at increasing work counts',
              'productionDatabaseAccess': False, 'd1Access': False, 'stages': [],
              'limits': ['Not a production PlanetScale PS-5 benchmark or 1,000 complete body imports',
                         'Citation benchmark has full unique paths and SHA-256-width IDs, but does not replicate units, relations or full-text indexes',
                         'Local machine has 16 GiB RAM and OS cache; shared_buffers=64MB is not a 512 MiB host simulation',
                         'Fresh query sessions do not imply cold physical disk caches',
                         'No concurrent traffic, export throughput or global search service-level claim']}
    started = False
    try:
        run('initdb', ['-D', str(cluster), '-U', 'scale_owner', '--encoding=UTF8', '--locale=C', '--auth-local=trust'])
        run('pg_ctl', ['-D', str(cluster), '-l', str(directory / 'postgres.log'), '-o',
                      f"-h '' -k '{socket}' -p 65439 -c shared_buffers=64MB -c max_connections=10 -c maintenance_work_mem=128MB", '-w', 'start'])
        started = True
        commands = ['BEGIN;', (ROOT / 'scripts/corpus-postgres/schema.sql').read_text()]
        for table, columns in fixture['columns'].items():
            path = str(FIXTURE / (table + '.tsv')).replace("'", "''")
            commands.append(f"\\copy openartha.{table} ({','.join(columns)}) FROM '{path}' WITH (FORMAT text)")
        commands.extend(['COMMIT;', 'ANALYZE;'])
        begin = time.monotonic()
        sql('\n'.join(commands))
        report['actualBibleImportSeconds'] = round(time.monotonic() - begin, 3)
        size_sql = """SELECT json_agg(json_build_object('table',c.relname,'heapBytes',pg_table_size(c.oid),
          'indexBytes',pg_indexes_size(c.oid),'totalBytes',pg_total_relation_size(c.oid)))
          FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='openartha' AND c.relkind='r'"""
        report['actualBibleTables'] = json.loads(sql(size_sql))
        report['actualBibleTotalBytes'] = sum(table['totalBytes'] for table in report['actualBibleTables'])
        report['actualBibleCounts'] = json.loads(sql("SELECT json_build_object(" + ','.join(
            literal(table) + f",(SELECT count(*) FROM openartha.{table})" for table in fixture['columns']) + ')'))
        assert report['actualBibleCounts'] == measurements['counts']
        report['projected1000BibleBytesBeforeHeadroom'] = report['actualBibleTotalBytes'] * 1000
        report['projected1000BibleRows'] = measurements['totalRows'] * 1000
        save(report)
        print('Actual Bible imported:', report['actualBibleTotalBytes'], 'bytes;', measurements['totalRows'], 'rows', flush=True)
        # Retain the original Bible while benchmarking the indexed reference
        # table separately. All fixture data stays inside this new cluster.
        pathfile = directory / 'paths.tsv'
        with pathfile.open('w') as stream:
            for entry in references:
                path = json.dumps(entry['path'], ensure_ascii=False, separators=(',', ':'))
                stream.write(path.replace('\\', '\\\\').replace('\t', r'\t').replace('\n', r'\n') + '\n')
        sql("CREATE SCHEMA bench; CREATE TABLE bench.paths(path_json text);\n" +
            f"\\copy bench.paths FROM '{pathfile}' WITH (FORMAT text)\n")
        sample_paths = [json.dumps(entry['path'], separators=(',', ':')) for entry in [references[0], references[len(references)//2], references[-1]]]
        for count in scales:
            begin = time.monotonic()
            sql(f"""DROP TABLE IF EXISTS bench.reference_entries; DROP TABLE IF EXISTS bench.works;
              CREATE TABLE bench.works(id text PRIMARY KEY);
              INSERT INTO bench.works SELECT 'work-'||to_char(i,'FM0000') FROM generate_series(0,{count-1}) i;
              CREATE TABLE bench.reference_entries(id text NOT NULL,work_id text NOT NULL,system text NOT NULL,path_json text NOT NULL);
              INSERT INTO bench.reference_entries
              SELECT 'ref_'||encode(sha256(convert_to(w.id||'/'||p.path_json,'UTF8')),'hex'),w.id,'bible-web',p.path_json
              FROM bench.works w CROSS JOIN bench.paths p;
              ALTER TABLE bench.reference_entries ADD PRIMARY KEY(id),
                ADD FOREIGN KEY(work_id) REFERENCES bench.works(id), ADD UNIQUE(work_id,system,path_json);
              ANALYZE bench.reference_entries;""")
            stage = {'works': count, 'rows': len(references) * count, 'buildSeconds': round(time.monotonic() - begin, 3),
                     'tableAndIndexBytes': int(sql("SELECT pg_total_relation_size('bench.reference_entries')")), 'queries': []}
            for work in sorted(set([0, count//2, count-1, count])):
                for path in sample_paths:
                    predicate = f"work_id={literal('work-'+str(work).zfill(4))} AND system='bible-web' AND path_json={literal(path)}"
                    plan = json.loads(sql('EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) SELECT * FROM bench.reference_entries WHERE ' + predicate))[0]
                    nodes = []
                    def walk(node):
                        nodes.append(node['Node Type'])
                        for child in node.get('Plans', []):
                            walk(child)
                    walk(plan['Plan'])
                    assert any('Index' in node for node in nodes) and 'Seq Scan' not in nodes
                    assert plan['Plan']['Actual Rows'] == (0 if work == count else 1)
                    stage['queries'].append({'work': work, 'path': json.loads(path), 'nodes': nodes,
                                             'rows': plan['Plan']['Actual Rows'], 'executionMs': plan['Execution Time'],
                                             'planningMs': plan['Planning Time']})
            times = sorted(query['executionMs'] for query in stage['queries'])
            stage['executionMsMedian'] = statistics.median(times)
            stage['executionMsMax'] = max(times)
            stage['allLookupsIndexed'] = True
            report['stages'].append(stage)
            save(report)
            print('Indexed stage:', count, 'works;', stage['rows'], 'references;', stage['executionMsMax'], 'ms max', flush=True)
        report['status'] = 'passed'
        report['finishedAt'] = datetime.now(timezone.utc).isoformat()
    except BaseException as error:
        report['status'] = 'failed'
        report['error'] = str(error)
        raise
    finally:
        if started:
            run('pg_ctl', ['-D', str(cluster), '-m', 'immediate', '-w', 'stop'], timeout=60)
        shutil.rmtree(directory)
        report['disposableClusterRemoved'] = True
        save(report)


if __name__ == '__main__':
    main()
