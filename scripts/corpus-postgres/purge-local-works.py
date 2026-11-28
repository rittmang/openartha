#!/usr/bin/env python3
"""Explicit user-authorized purge of two discontinued local corpora.

No backup of deleted content is made. Receipts contain identifiers and hashes.
Run once before regenerating the publication and reading-layer packages.
"""
import gzip
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import sqlite3

ROOT = Path(__file__).resolve().parents[2]
WORKS = ['hebrew-bible', 'ashtavakragita']
DATASETS = ['hebrew-oshb-ruth', 'ashtavakragita-sarit']
TABLES = ['works', 'revisions', 'units', 'reference_entries', 'realizations', 'relations']
ORDER = dict.fromkeys(TABLES, 'id') | {'realizations': 'unit_id, ref_ordinal'}
FILTERS = {
    'works': 'id IN (SELECT id FROM removed_works)',
    'revisions': 'id IN (SELECT id FROM removed_revisions)',
    'units': 'id IN (SELECT id FROM removed_units)',
    'reference_entries': 'id IN (SELECT id FROM removed_references)',
    'realizations': 'revision_id IN (SELECT id FROM removed_revisions) OR reference_id IN (SELECT id FROM removed_references)',
    'relations': 'unit_id IN (SELECT id FROM removed_units) OR target_reference_id IN (SELECT id FROM removed_references)',
}


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'))


def fingerprint(db, retained=False):
    whole, counts = hashlib.sha256(), {}
    for table in TABLES:
        where = f' WHERE NOT ({FILTERS[table]})' if retained else ''
        counts[table] = 0
        for row in db.execute(f'SELECT * FROM {table}{where} ORDER BY {ORDER[table]}'):
            whole.update((canonical({'table': table, 'row': dict(row)}) + '\n').encode())
            counts[table] += 1
    return {'portableSha256': whole.hexdigest(), 'counts': counts}


def purge_database(path):
    with sqlite3.connect(path) as db:
        db.row_factory = sqlite3.Row
        if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='works'").fetchone():
            return None
        if not db.execute('SELECT 1 FROM works WHERE id IN (?,?)', WORKS).fetchone():
            return None
        db.execute('PRAGMA foreign_keys=ON')
        db.execute('PRAGMA secure_delete=ON')
        db.execute('BEGIN IMMEDIATE')
        db.execute('CREATE TEMP TABLE removed_works AS SELECT id FROM works WHERE id IN (?,?)', WORKS)
        db.execute('CREATE TEMP TABLE removed_revisions AS SELECT id FROM revisions WHERE work_id IN (SELECT id FROM removed_works)')
        db.execute('CREATE TEMP TABLE removed_units AS SELECT id FROM units WHERE revision_id IN (SELECT id FROM removed_revisions)')
        db.execute('CREATE TEMP TABLE removed_references AS SELECT id FROM reference_entries WHERE work_id IN (SELECT id FROM removed_works)')
        for table in ['removed_works', 'removed_revisions', 'removed_units', 'removed_references']:
            db.execute(f'CREATE UNIQUE INDEX {table}_id ON {table}(id)')
        cross = db.execute('''SELECT count(*) FROM relations WHERE
          (unit_id IN (SELECT id FROM removed_units)) != (target_reference_id IN (SELECT id FROM removed_references))''').fetchone()[0]
        cross += db.execute('''SELECT count(*) FROM realizations WHERE
          (revision_id IN (SELECT id FROM removed_revisions)) != (reference_id IN (SELECT id FROM removed_references))''').fetchone()[0]
        if cross:
            raise ValueError(f'Cross-work dependencies in {path.relative_to(ROOT)}; aborting')
        before, expected = fingerprint(db), fingerprint(db, retained=True)
        removed = {t: before['counts'][t] - expected['counts'][t] for t in TABLES}
        for table in ['relations', 'realizations', 'units', 'reference_entries', 'revisions', 'works']:
            db.execute(f'DELETE FROM {table} WHERE {FILTERS[table]}')
        after = fingerprint(db)
        if after != expected or db.execute('PRAGMA foreign_key_check').fetchall():
            raise ValueError('Retained data/integrity check failed; transaction rolls back')
        db.commit()
        db.execute('PRAGMA wal_checkpoint(TRUNCATE)')
        db.execute('VACUUM')
        if db.execute('PRAGMA integrity_check').fetchone()[0] != 'ok':
            raise ValueError('Post-purge SQLite integrity failed')
    return {'path': str(path.relative_to(ROOT)), 'before': before, 'after': after,
            'removed': removed, 'retainedUnchanged': True}


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


def main():
    receipt_path = ROOT / 'work/corpus-model/removal.json'
    if receipt_path.exists():
        raise ValueError('Removal receipt already exists; inspect it instead of overwriting evidence')
    receipt = {'status': 'in-progress', 'works': WORKS, 'datasets': DATASETS, 'databases': [], 'deletedPaths': []}
    for path in sorted((ROOT / 'work').rglob('*.sqlite')):
        result = purge_database(path)
        if result:
            receipt['databases'].append(result)
            print(json.dumps({'purged': result['path'], 'removed': result['removed']}), flush=True)
    # The authoritative frozen snapshots above retain every other row. Dispose
    # obsolete mixed exports/cluster copies rather than archive deleted bodies.
    obsolete = [ROOT / 'work/corpus-model/pg']
    obsolete += list((ROOT / 'work/corpus-postgres').glob('expanded-rehearsal-*'))
    obsolete += list((ROOT / 'work/corpus-postgres').glob('expanded-hosted-*'))
    obsolete += [ROOT / 'work/corpus-postgres/expanded/union', ROOT / 'work/corpus-postgres/expanded/delta',
                 ROOT / 'work/corpus-postgres/expanded/expanded-sources.tar.gz', ROOT / 'work/reading-layers/package']
    exclusive = [ROOT / 'work/reading-layers/ashtavakragita',
                 ROOT / 'work/corpus-model/sources/diverse/ashtavakra.xml',
                 ROOT / 'work/corpus-model/sources/abrahamic/Ruth.xml',
                 ROOT / 'work/corpus-model/sources/abrahamic/oshb-LICENSE.md',
                 ROOT / 'work/corpus-model/sources/abrahamic/oshb-README.md',
                 ROOT / 'corpus/reading-layers/bible-hebrew-ruth.json',
                 ROOT / 'corpus/reading-layers/ashtavakragita.json']
    exclusive += list((ROOT / 'scripts/reading-layers').glob('ashtavakragita*'))
    for path in obsolete + exclusive:
        if not path.exists():
            continue
        if path.is_dir():
            if list(path.rglob('postmaster.pid')):
                raise ValueError(f'Potential running PostgreSQL cluster under {path}; inspect before deletion')
            shutil.rmtree(path)
        else:
            path.unlink()
        receipt['deletedPaths'].append(str(path.relative_to(ROOT)))
    # Remove acquisition/inventory entries, retaining shared Bible witness cache.
    for name, key, field in [
        ('work/corpus-model/sources/abrahamic/sources.lock.json', 'sources', 'id'),
        ('work/corpus-model/sources/diverse/source-lock.json', 'sources', 'id'),
        ('work/corpus-postgres/expanded/source-inventory.json', 'sources', 'id'),
    ]:
        path = ROOT / name
        value = json.loads(path.read_text())
        entries = value if isinstance(value, list) else value[key]
        entries[:] = [x for x in entries if x.get(field) not in ['ashtavakra', 'ruth', 'oshb-rights', 'oshb-readme']]
        write(path, value)
    path = ROOT / 'research/corpus-model/source-catalog.json'
    write(path, [x for x in json.loads(path.read_text()) if x['workId'] not in WORKS])
    # Canonical portable projection is regenerated with the original row format.
    path = ROOT / 'work/corpus-model/reading.jsonl'
    with sqlite3.connect(ROOT / 'work/corpus-model/reading.sqlite') as db, path.open('wb') as output:
        db.row_factory = sqlite3.Row
        digest, statistics = hashlib.sha256(), {}
        for table in TABLES:
            statistics[table] = {'records': 0, 'bytes': 0}
            for row in db.execute(f'SELECT * FROM {table} ORDER BY {ORDER[table]}'):
                line = (canonical({'table': table, 'row': dict(row)}) + '\n').encode()
                output.write(line); digest.update(line)
                statistics[table]['records'] += 1; statistics[table]['bytes'] += len(line)
    compressed = path.with_suffix('.jsonl.gz')
    with path.open('rb') as original, gzip.open(compressed, 'wb', compresslevel=6) as output:
        shutil.copyfileobj(original, output)
    manifest_path = ROOT / 'work/corpus-model/manifest.json'
    manifest = json.loads(manifest_path.read_text())
    manifest.pop('releaseChecksum')
    manifest['datasets'] = [x for x in manifest['datasets'] if x['id'] not in DATASETS]
    manifest['sources'] = [x for x in manifest['sources'] if not any(p in x['path'] for p in ['ashtavakra.xml', '/abrahamic/Ruth.xml', '/abrahamic/oshb-'])]
    manifest['portable'] = {'path': str(path.relative_to(ROOT)), 'sha256': digest.hexdigest(), 'bytes': path.stat().st_size,
                            'tables': statistics, 'compressed': {'path': str(compressed.relative_to(ROOT)),
                            'bytes': compressed.stat().st_size, 'sha256': hashlib.file_digest(compressed.open('rb'), 'sha256').hexdigest()}}
    manifest['releaseChecksum'] = hashlib.sha256(canonical(manifest).encode()).hexdigest()
    write(manifest_path, manifest)
    receipt.update(status='removed', portable={'path': str(path.relative_to(ROOT)), 'sha256': digest.hexdigest()},
                   sharedBibleRuthRetained=(ROOT / 'work/reading-layers/bible/wlc/Ruth.xml').is_file())
    write(receipt_path, receipt)
    print(json.dumps({'status': receipt['status'], 'databases': len(receipt['databases']), 'deletedPaths': len(receipt['deletedPaths'])}), flush=True)


if __name__ == '__main__':
    main()
