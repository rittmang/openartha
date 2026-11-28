#!/usr/bin/env python3
"""Freeze all previously tested non-Gita datasets, preserving the Gita baseline.

Offline only. Original evidence bytes, all six-table fields and source-specific
rights survive unchanged. Public release membership is a separate decision.
"""
import gzip
import hashlib
import importlib.util
import json
from pathlib import Path
import sqlite3
import tarfile

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'work/corpus-postgres/expanded'
TABLES = ['works', 'revisions', 'units', 'reference_entries', 'realizations', 'relations']
ORDER = dict.fromkeys(TABLES, 'id') | {'realizations': 'unit_id, ref_ordinal'}
PUBLIC = {'bible-web-usfx', 'quran-tanzil-uthmani', 'iliad-perseus-book1', 'aeneid-perseus-book1'}
spec = importlib.util.spec_from_file_location('proof', ROOT / 'scripts/corpus-lab/verify-postgres.py')
proof = importlib.util.module_from_spec(spec)
spec.loader.exec_module(proof)


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def export(db, directory, *, delta=False):
    directory.mkdir()
    counts, columns, table_hashes, whole = {}, {}, {}, hashlib.sha256()
    filters = {
        'works': "id <> 'gita'", 'revisions': "work_id <> 'gita'",
        'units': "revision_id IN (SELECT id FROM revisions WHERE work_id <> 'gita')",
        'reference_entries': "work_id <> 'gita'",
        'realizations': "revision_id IN (SELECT id FROM revisions WHERE work_id <> 'gita')",
        'relations': "unit_id IN (SELECT id FROM units WHERE revision_id IN (SELECT id FROM revisions WHERE work_id <> 'gita'))",
    }
    with (directory / 'reading.jsonl').open('wb') as portable:
        for table in TABLES:
            count, h = 0, hashlib.sha256()
            columns[table] = sorted(r[1] for r in db.execute(f'PRAGMA table_info({table})'))
            where = f' WHERE {filters[table]}' if delta else ''
            with (directory / f'{table}.tsv').open('w', encoding='utf-8', newline='') as copy:
                for row in db.execute(f'SELECT * FROM {table}{where} ORDER BY {ORDER[table]}'):
                    row = dict(row)
                    line = (proof.canonical({'table': table, 'row': row}) + '\n').encode()
                    portable.write(line)
                    whole.update(line)
                    h.update(line)
                    copy.write('\t'.join(proof.copy_encode(row[k]) for k in columns[table]) + '\n')
                    count += 1
            counts[table], table_hashes[table] = count, h.hexdigest()
    release = {'format': 'openartha-expanded-projection/1', 'offsetUnit': 'UTF-16 code units',
               'portableSha256': whole.hexdigest(), 'portableBytes': (directory / 'reading.jsonl').stat().st_size,
               'counts': counts, 'columns': columns, 'tablePortableSha256': table_hashes,
               'copySha256': {t: sha(directory / f'{t}.tsv') for t in TABLES},
               'schemaSha256': sha(ROOT / 'scripts/corpus-postgres/schema.sql')}
    (directory / 'release.json').write_text(json.dumps(release, indent=2) + '\n')
    return release


def portable_hash(db):
    h = hashlib.sha256()
    for table in TABLES:
        for row in db.execute(f'SELECT * FROM {table} ORDER BY {ORDER[table]}'):
            h.update((proof.canonical({'table': table, 'row': dict(row)}) + '\n').encode())
    return h.hexdigest()


def frozen_source_hash(original):
    """Accept only the historical snapshot or its explicitly recorded removal.

    Removal never means importing these works again to reconstruct the original
    experiment. The receipt pins the before/after projection and records that
    every retained row was unchanged during the scoped deletion.
    """
    historical = original['storage']['portableSha256']
    receipt_path = ROOT / 'work/corpus-model/removal.json'
    if not receipt_path.exists():
        return historical
    receipt = json.loads(receipt_path.read_text())
    if receipt.get('status') != 'removed' or set(receipt.get('works', [])) != {'hebrew-bible', 'ashtavakragita'}:
        raise ValueError('Unexpected corpus removal receipt')
    selected = [entry for entry in receipt.get('databases', [])
                if entry.get('path') == 'work/corpus-model/reading.sqlite']
    if len(selected) != 1:
        raise ValueError('Removal receipt must pin the frozen reading database')
    entry = selected[0]
    after_hash = entry.get('after', {}).get('portableSha256')
    if (entry.get('retainedUnchanged') is not True
            or entry.get('before', {}).get('portableSha256') != historical
            or not isinstance(after_hash, str) or len(after_hash) != 64
            or receipt.get('portable') != {'path': 'work/corpus-model/reading.jsonl', 'sha256': after_hash}):
        raise ValueError('Removal receipt does not match the historical source and retained projection')
    return after_hash


def main():
    # Never mutate or silently regenerate a previously frozen import package.
    if OUT.exists():
        raise ValueError('Expanded package already exists; verify it or choose a separately reviewed milestone')
    original = json.loads((ROOT / 'research/corpus-model/results.json').read_text())
    ramayana = json.loads((ROOT / 'research/corpus-model/ramayana-results.json').read_text())
    baseline = json.loads((ROOT / 'work/corpus-postgres/gita/release.json').read_text())
    source_hash = frozen_source_hash(original)
    if sha(ROOT / 'work/corpus-model/reading.jsonl') != source_hash:
        raise ValueError('Original frozen portable source changed')
    sources = []
    for file in ['work/corpus-model/sources/abrahamic/sources.lock.json',
                 'work/corpus-model/sources/diverse/source-lock.json']:
        sources.extend(json.loads((ROOT / file).read_text())['sources'])
    sources.extend({**s, 'localPath': f'work/corpus-model/sources/ramayana-check/{s["file"]}'} for s in ramayana['sources'])
    for item in sources:
        path = ROOT / item['localPath']
        if sha(path) != item['sha256'] or ('bytes' in item and path.stat().st_size != item['bytes']):
            raise ValueError(f'Source asset changed: {item["localPath"]}')
        item['bytes'] = path.stat().st_size
    OUT.mkdir(parents=True)
    with sqlite3.connect(f'file:{ROOT / "work/corpus-model/reading.sqlite"}?mode=ro', uri=True) as source:
        source.row_factory = sqlite3.Row
        if source.execute("SELECT id FROM works WHERE id IN ('hebrew-bible', 'ashtavakragita')").fetchall():
            raise ValueError('Removed works remain in the source database')
        if portable_hash(source) != source_hash:
            raise ValueError('Original SQLite does not match the frozen portable projection')
        with sqlite3.connect(OUT / 'union.sqlite') as db:
            source.backup(db)
    with sqlite3.connect(OUT / 'union.sqlite') as db:
        db.row_factory = sqlite3.Row
        db.execute('PRAGMA foreign_keys=ON')
        db.execute('ATTACH DATABASE ? AS ramayana', (str(ROOT / 'work/corpus-model/ramayana-check.sqlite'),))
        # Independent source follow-up is pinned by exact selected revision IDs,
        # raw source hashes, original counts, and its reproducible result report.
        expected_revisions = 8
        if db.execute('SELECT count(*) FROM ramayana.revisions').fetchone()[0] != expected_revisions:
            raise ValueError('Ramayana source revision inventory changed')
        for table in TABLES:
            db.execute(f'INSERT INTO main.{table} SELECT * FROM ramayana.{table}')
        if db.execute('PRAGMA foreign_key_check').fetchall() or db.execute('PRAGMA integrity_check').fetchone()[0] != 'ok':
            raise ValueError('Union integrity failed')
        db.commit()
        union = export(db, OUT / 'union')
        delta = export(db, OUT / 'delta', delta=True)
        revisions = []
        for row in db.execute("SELECT * FROM revisions WHERE work_id <> 'gita' ORDER BY work_id, edition_id"):
            metadata = json.loads(row['metadata_json'])
            revisions.append({'id': row['id'], 'datasetId': row['edition_id'], 'workId': row['work_id'],
                              'checksum': row['checksum'], 'records': row['record_count'],
                              'coverage': metadata.get('coverage'), 'source': json.loads(row['source_json']),
                              'publication': 'public-candidate-with-source-terms' if row['edition_id'] in PUBLIC else 'private-research-only'})
    if any(union['counts'][t] != baseline['counts'][t] + delta['counts'][t] for t in TABLES):
        raise ValueError('Additive count identity failed')
    # Ensure the original frozen Gita is an exact subset, never reconstructed from
    # a modern importer with subtly changed paths or metadata.
    check = sqlite3.connect(OUT / 'union.sqlite')
    check.row_factory = sqlite3.Row
    check.execute('BEGIN')
    for table in reversed(TABLES):
        where = {'works': "id <> 'gita'", 'revisions': "work_id <> 'gita'",
                 'reference_entries': "work_id <> 'gita'", 'units': "revision_id IN (SELECT id FROM revisions WHERE work_id <> 'gita')",
                 'realizations': "revision_id IN (SELECT id FROM revisions WHERE work_id <> 'gita')",
                 'relations': "unit_id IN (SELECT id FROM units WHERE revision_id IN (SELECT id FROM revisions WHERE work_id <> 'gita'))"}[table]
        # Disposable local transaction rolled back below; never a hosted path.
        check.execute(f'DELETE FROM {table} WHERE {where}')
    if portable_hash(check) != baseline['portableSha256']:
        raise ValueError('Gita exact-subset checksum failed')
    check.rollback()
    check.close()
    release = {'format': 'openartha-expanded-import/1', 'baselinePortableSha256': baseline['portableSha256'],
               'deltaPortableSha256': delta['portableSha256'], 'unionPortableSha256': union['portableSha256'],
               'schemaSha256': baseline['schemaSha256'],
               'counts': {'baseline': baseline['counts'], 'delta': delta['counts'], 'union': union['counts']},
               'sourceExperimentSha256': source_hash,
               'ramayanaReportSha256': sha(ROOT / 'research/corpus-model/ramayana-results.json'),
               'revisions': revisions, 'sourceAssets': len(sources),
               'publication': 'Storage is private preservation. API releases have independent explicit allowlists.'}
    (OUT / 'release.json').write_text(json.dumps(release, ensure_ascii=False, indent=2) + '\n')
    (OUT / 'source-inventory.json').write_text(json.dumps(sources, ensure_ascii=False, indent=2) + '\n')
    assets = {s['sha256']: ROOT / s['localPath'] for s in sources}
    with (OUT / 'expanded-sources.tar.gz').open('wb') as raw:
        with gzip.GzipFile(fileobj=raw, mode='wb', filename='', mtime=0) as gz:
            with tarfile.open(fileobj=gz, mode='w|') as archive:
                entries = {'release.json': OUT / 'release.json', 'source-inventory.json': OUT / 'source-inventory.json',
                           **{f'assets/{h}': path for h, path in sorted(assets.items())}}
                for name, path in entries.items():
                    info = tarfile.TarInfo(name)
                    info.size, info.mode = path.stat().st_size, 0o600
                    with path.open('rb') as content:
                        archive.addfile(info, content)
    receipt = {'status': 'prepared', 'unionPortableSha256': union['portableSha256'],
               'deltaPortableSha256': delta['portableSha256'], 'counts': release['counts'],
               'sourceArchiveSha256': sha(OUT / 'expanded-sources.tar.gz'), 'gitaUnchanged': True,
               'archiveNote': 'Original Gita source archive remains separate. All assets stay local.'}
    (OUT / 'preparation.json').write_text(json.dumps(receipt, indent=2) + '\n')
    print(json.dumps(receipt), flush=True)


if __name__ == '__main__':
    main()
