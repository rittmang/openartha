#!/usr/bin/env python3
"""Offline, lossless Bible capacity fixture; never opens a network database."""
from collections import Counter
from datetime import datetime, timezone
import gzip
import hashlib
import json
from pathlib import Path
import sqlite3

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'work/scale-1000/bible'
REPORT = ROOT / 'research/corpus-model/scale-1000/bible-measurements.json'
BASE = ROOT / 'work/corpus-postgres/expanded/union.sqlite'
PACKAGE = ROOT / 'work/reading-layers/package'
TABLES = ['works', 'revisions', 'units', 'reference_entries', 'realizations', 'relations']
LIMIT = 16 * 1024 * 1024


def encode(value):
    return json.dumps(value, ensure_ascii=False, separators=(',', ':')).encode()


def uncopy(value):
    if value == r'\N':
        return None
    result, index = [], 0
    escapes = {'t': '\t', 'n': '\n', 'r': '\r', '\\': '\\'}
    while index < len(value):
        if value[index] == '\\':
            index += 1
            if value[index] not in escapes:
                raise ValueError('Unrecognized COPY escape')
            result.append(escapes[value[index]])
        else:
            result.append(value[index])
        index += 1
    return ''.join(result)


def copy(value):
    if value is None:
        return r'\N'
    return str(value).replace('\\', '\\\\').replace('\t', r'\t').replace('\n', r'\n').replace('\r', r'\r')


def main():
    if OUT.exists():
        raise RuntimeError('Refusing to overwrite an existing measurement fixture')
    OUT.mkdir(parents=True)
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(BASE.resolve().as_uri() + '?mode=ro', uri=True)
    columns = {table: [row[1] for row in db.execute('PRAGMA table_info(' + table + ')')] for table in TABLES}
    sql = {
        'works': "SELECT * FROM works WHERE id='bible'",
        'revisions': "SELECT * FROM revisions WHERE work_id='bible'",
        'units': "SELECT u.* FROM units u JOIN revisions r ON r.id=u.revision_id WHERE r.work_id='bible' ORDER BY u.ordinal",
        'reference_entries': "SELECT * FROM reference_entries WHERE work_id='bible'",
        'realizations': "SELECT z.* FROM realizations z JOIN revisions r ON r.id=z.revision_id WHERE r.work_id='bible'",
        'relations': "SELECT z.* FROM relations z JOIN units u ON u.id=z.unit_id JOIN revisions r ON r.id=u.revision_id WHERE r.work_id='bible'",
    }
    package = json.loads((PACKAGE / 'package.json').read_text())
    companion_revisions = set()
    with (PACKAGE / 'revisions.tsv').open() as stream:
        for line in stream:
            row = [uncopy(cell) for cell in line.rstrip('\n').split('\t')]
            if row[2] == 'bible':
                companion_revisions.add(row[0])
    companion_units = set()
    counts, text_bytes, portable_bytes, largest_record = Counter(), 0, 0, 0
    digest = hashlib.sha256()
    chunks, pending, pending_size, index_rows = [], [], 2, []

    def flush():
        nonlocal pending, pending_size
        if not pending:
            return
        payload = b'[' + b','.join(pending) + b']'
        number = len(chunks)
        path = OUT / f'chunk-{number:03}.json'
        path.write_bytes(payload)
        compressed = gzip.compress(payload, compresslevel=6, mtime=0)
        chunks.append({'file': path.name, 'bytes': len(payload), 'gzipBytes': len(compressed),
                       'records': len(pending), 'sha256': hashlib.sha256(payload).hexdigest()})
        pending, pending_size = [], 2

    def append(table, row, output):
        nonlocal pending_size, text_bytes, portable_bytes, largest_record
        raw = encode([table, list(row)])
        largest_record = max(largest_record, len(raw))
        if len(raw) + 2 > LIMIT:
            raise ValueError('A record exceeds the bounded chunk size')
        if pending_size + len(raw) + bool(pending) > LIMIT:
            flush()
        chunk_number = len(chunks)
        pending.append(raw)
        pending_size += len(raw) + (len(pending) > 1)
        counts[table] += 1
        # A compact offset-free index makes the capacity comparison include
        # record lookup overhead; production must separately optimize fetching.
        key = str(row[0]) if table != 'realizations' else str(row[2]) + ':' + str(row[3])
        index_rows.append([table, key, chunk_number, len(pending) - 1])
        output.write('\t'.join(copy(value) for value in row) + '\n')
        digest.update(raw + b'\n')
        portable_bytes += len(raw) + 1
        if table == 'units':
            text_bytes += len(str(row[5]).encode())

    for table in TABLES:
        with (OUT / (table + '.tsv')).open('w') as output:
            for row in db.execute(sql[table]):
                append(table, row, output)
            if table not in package['columns']:
                continue
            if columns[table] != package['columns'][table]:
                raise ValueError('Package columns differ')
            with (PACKAGE / (table + '.tsv')).open() as stream:
                for line in stream:
                    row = [uncopy(cell) for cell in line.rstrip('\n').split('\t')]
                    selected = row[0] in companion_revisions if table == 'revisions' else row[1] in companion_revisions if table == 'units' else row[1] in companion_units
                    if not selected:
                        continue
                    if table == 'units':
                        companion_units.add(row[0])
                    # TSV numbers are strings; restore exact column types.
                    for name in ['ordinal', 'record_count', 'ref_ordinal', 'start_offset', 'end_offset']:
                        if name in columns[table]:
                            position = columns[table].index(name)
                            row[position] = int(row[position])
                    append(table, row, output)
        print(table, counts[table], flush=True)
    flush()
    index_payload = encode(index_rows)
    (OUT / 'record-index.json').write_bytes(index_payload)
    index_compressed = gzip.compress(index_payload, compresslevel=6, mtime=0)
    release = json.loads((ROOT / 'corpus/releases/expanded-public.json').read_text())
    system = next(work for work in release['works'] if work['id'] == 'bible')['defaultSystem']
    references = []
    for identity, path in db.execute('SELECT id,path_json FROM reference_entries WHERE work_id=? AND system=?', ('bible', system)):
        references.append({'id': identity, 'path': json.loads(path)})
    chapters = {tuple(entry['path'][:-1]) for entry in references}
    (OUT / 'references.json').write_bytes(encode(references))
    # Independent decode/reconstruction: verify every field of every chunk
    # against the COPY fixture, not only the encoder's own digest.
    readers = {table: iter((OUT / (table + '.tsv')).open()) for table in TABLES}
    decoded = Counter()
    for chunk in chunks:
        for table, row in json.loads((OUT / chunk['file']).read_bytes()):
            expected = [uncopy(cell) for cell in next(readers[table]).rstrip('\n').split('\t')]
            if [str(value) if value is not None else None for value in row] != expected:
                raise ValueError('Snapshot did not round-trip')
            decoded[table] += 1
    for reader in readers.values():
        if next(reader, None) is not None:
            raise ValueError('Omitted source row')
    assert counts == decoded
    measurements = {'measuredAt': datetime.now(timezone.utc).isoformat(),
                    'method': 'Read-only frozen SQLite plus reviewed companion COPY; all six tables, all fields; independently decoded against COPY',
                    'counts': dict(counts), 'totalRows': sum(counts.values()),
                    'canonicalReferences': 37654, 'navigationReferenceEntries': len(references), 'chapters': len(chapters),
                    'textBytes': text_bytes, 'portableArrayBytes': portable_bytes, 'largestRecordBytes': largest_record,
                    'chunkLimitBytes': LIMIT, 'chunks': chunks,
                    'recordIndexBytes': len(index_payload), 'recordIndexGzipBytes': len(index_compressed),
                    'snapshotBytes': sum(chunk['bytes'] for chunk in chunks) + len(index_payload),
                    'snapshotGzipBytes': sum(chunk['gzipBytes'] for chunk in chunks) + len(index_compressed),
                    'snapshotFilesPerWork': len(chunks) + 2,
                    'fieldRoundTrip': 'passed', 'columns': columns, 'portableSha256': digest.hexdigest(),
                    'limits': ['One actual Bible collection, not 1,000 distinct works or a production load test',
                               'Full lossless pack is a capacity experiment, not an efficient mobile random-access reader',
                               'Gzip measurements are measured representations, not a guarantee of CDN negotiation',
                               'A real release needs publication allowlisting, bounded indexes, and atomic publication']}
    REPORT.write_text(json.dumps(measurements, indent=2) + '\n')
    (OUT / 'fixture.json').write_text(json.dumps({'columns': columns, 'counts': dict(counts)}) + '\n')
    print(json.dumps({key: value for key, value in measurements.items() if key not in ['chunks', 'columns']}, indent=2), flush=True)


if __name__ == '__main__':
    main()
