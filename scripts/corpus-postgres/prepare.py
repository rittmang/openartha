#!/usr/bin/env python3
"""Freeze the previously verified Gita rows and original assets; no network access."""
import gzip
import hashlib
import importlib.util
import json
from pathlib import Path
import tarfile

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'work/corpus-postgres/gita'
TABLES = ['works', 'revisions', 'units', 'reference_entries', 'realizations', 'relations']


def sha(path):
    digest = hashlib.sha256()
    with path.open('rb') as source:
        for part in iter(lambda: source.read(1024 * 1024), b''):
            digest.update(part)
    return digest.hexdigest()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    proof_spec = importlib.util.spec_from_file_location('proof', ROOT / 'scripts/corpus/verify-postgres.py')
    proof = importlib.util.module_from_spec(proof_spec)
    proof_spec.loader.exec_module(proof)
    expected = json.loads((ROOT / 'research/corpus-model/results.json').read_text())
    source = ROOT / 'work/corpus-model/reading.jsonl'
    if sha(source) != expected['storage']['portableSha256']:
        raise ValueError('Frozen verified experiment artifact changed')
    counts = dict.fromkeys(TABLES, 0)
    columns = {}
    revisions, units, refs = set(), set(), set()
    catalog = None
    hashes = {table: hashlib.sha256() for table in TABLES}
    handles = {table: (OUT / f'{table}.tsv').open('w', encoding='utf-8', newline='') for table in TABLES}
    try:
        with source.open('rb') as lines, (OUT / 'reading.jsonl').open('wb') as portable:
            for line in lines:
                item = json.loads(line)
                table, row = item['table'], item['row']
                if table == 'works':
                    selected = row['id'] == 'gita'
                elif table == 'revisions':
                    selected = row['work_id'] == 'gita'
                    if selected:
                        revisions.add(row['id'])
                        if row['edition_id'] == 'gita-preservation-catalog-v1':
                            catalog = json.loads(row['metadata_json'])
                elif table == 'units':
                    selected = row['revision_id'] in revisions
                    if selected:
                        units.add(row['id'])
                elif table == 'reference_entries':
                    selected = row['work_id'] == 'gita'
                    if selected:
                        refs.add(row['id'])
                elif table == 'realizations':
                    selected = row['unit_id'] in units
                    if selected and (row['reference_id'] not in refs or row['revision_id'] not in revisions):
                        raise ValueError('Gita reference closure changed')
                elif table == 'relations':
                    selected = row['unit_id'] in units
                    if selected and row['target_reference_id'] not in refs:
                        raise ValueError('Gita relation closure changed')
                else:
                    raise ValueError('Unknown source table')
                if not selected:
                    continue
                columns.setdefault(table, sorted(row))
                if sorted(row) != columns[table]:
                    raise ValueError('Column mismatch')
                portable.write(line)
                handles[table].write('\t'.join(proof.copy_encode(row[name]) for name in columns[table]) + '\n')
                hashes[table].update(line)
                counts[table] += 1
    finally:
        for handle in handles.values():
            handle.close()
    baseline = dict(zip(TABLES, [1, 110, 79676, 5712, 99863, 76362]))
    if counts != baseline or not catalog:
        raise ValueError(f'Gita frozen baseline changed: {counts}')
    # Derive inventory from the frozen revision, never mutable scratch inventories.
    inventory = catalog['inventory']
    if len(inventory) != 823:
        raise ValueError('Source inventory changed')
    assets = {}
    for item in inventory:
        path = ROOT / item['assetPath']
        if path.stat().st_size != item['bytes'] or sha(path) != item['sha256']:
            raise ValueError(f'Original source archive mismatch: {item["path"]}')
        assets[item['sha256']] = path
    (OUT / 'source-inventory.json').write_text(json.dumps(inventory, ensure_ascii=False, indent=2) + '\n')
    # Portable archive locators are storage independent; original provenance stays exact.
    release = {
        'format': 'openartha-gita-bootstrap/1',
        'offsetUnit': 'UTF-16 code units',
        'sourceExperimentSha256': expected['storage']['portableSha256'],
        'portableSha256': sha(OUT / 'reading.jsonl'),
        'portableBytes': (OUT / 'reading.jsonl').stat().st_size,
        'counts': counts, 'columns': columns,
        'tablePortableSha256': {table: digest.hexdigest() for table, digest in hashes.items()},
        'copySha256': {table: sha(OUT / f'{table}.tsv') for table in TABLES},
        'schemaSha256': sha(ROOT / 'scripts/corpus-postgres/schema.sql'),
        'sourceAssetEntries': len(inventory), 'distinctSourceAssets': len(assets),
        'sourceAssetBytes': sum(path.stat().st_size for path in assets.values()),
        'archiveLayout': 'reading.jsonl + source-inventory.json + assets/<sha256> + release.json',
        'baseline': 'Checked-in corpus/catalogs/releases/migrations and pinned source assets; no live D1 access.',
    }
    (OUT / 'release.json').write_text(json.dumps(release, ensure_ascii=False, indent=2) + '\n')
    with (OUT / 'gita-bootstrap.tar.gz').open('wb') as raw:
        with gzip.GzipFile(fileobj=raw, mode='wb', filename='', mtime=0) as compressed:
            with tarfile.open(fileobj=compressed, mode='w|') as archive:
                entries = {'reading.jsonl': OUT / 'reading.jsonl', 'source-inventory.json': OUT / 'source-inventory.json', 'release.json': OUT / 'release.json'}
                entries.update({f'assets/{digest}': path for digest, path in sorted(assets.items())})
                for name, path in entries.items():
                    info = tarfile.TarInfo(name)
                    info.size = path.stat().st_size
                    info.mode = 0o644
                    with path.open('rb') as content:
                        archive.addfile(info, content)
    # Archive has no recursive hash dependency on its own manifest.
    receipt = {'archiveSha256': sha(OUT / 'gita-bootstrap.tar.gz'), 'archiveBytes': (OUT / 'gita-bootstrap.tar.gz').stat().st_size, 'releaseSha256': sha(OUT / 'release.json'), **release}
    (OUT / 'preparation.json').write_text(json.dumps(receipt, indent=2) + '\n')
    print(json.dumps({'status': 'prepared', 'counts': counts, 'portableSha256': release['portableSha256'], 'archiveSha256': receipt['archiveSha256']}), flush=True)


if __name__ == '__main__':
    main()
