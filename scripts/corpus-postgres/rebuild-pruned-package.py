#!/usr/bin/env python3
"""Rebuild the reviewed local expanded package after the explicit work purge."""
import gzip
import hashlib
import importlib.util
import json
from pathlib import Path
import sqlite3
import tarfile

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'work/corpus-postgres/expanded'
spec = importlib.util.spec_from_file_location('expanded', ROOT / 'scripts/corpus-postgres/prepare-expanded.py')
expanded = importlib.util.module_from_spec(spec)
spec.loader.exec_module(expanded)


def main():
    receipt = json.loads((ROOT / 'work/corpus-model/removal.json').read_text())
    if receipt['status'] != 'removed' or set(receipt['works']) != {'hebrew-bible', 'ashtavakragita'}:
        raise ValueError('Scoped purge receipt required')
    approved = next(x for x in receipt['databases'] if x['path'] == 'work/corpus-postgres/expanded/union.sqlite')
    with sqlite3.connect(f'file:{OUT / "union.sqlite"}?mode=ro', uri=True) as db:
        db.row_factory = sqlite3.Row
        if expanded.portable_hash(db) != approved['after']['portableSha256']:
            raise ValueError('Pruned union differs from preservation receipt')
        if db.execute("SELECT count(*) FROM works WHERE id IN ('hebrew-bible','ashtavakragita')").fetchone()[0]:
            raise ValueError('Removed work still present')
        union = expanded.export(db, OUT / 'union')
        delta = expanded.export(db, OUT / 'delta', delta=True)
    release = json.loads((OUT / 'release.json').read_text())
    release['revisions'] = [r for r in release['revisions'] if r['workId'] not in receipt['works']]
    sources = json.loads((OUT / 'source-inventory.json').read_text())
    for s in sources:
        path = ROOT / s['localPath']
        if expanded.sha(path) != s['sha256']:
            raise ValueError('Retained source hash changed')
    release.update(deltaPortableSha256=delta['portableSha256'], unionPortableSha256=union['portableSha256'],
                   sourceExperimentSha256=receipt['portable']['sha256'], sourceAssets=len(sources),
                   counts={**release['counts'], 'delta': delta['counts'], 'union': union['counts']},
                   removalReceiptSha256=expanded.sha(ROOT / 'work/corpus-model/removal.json'))
    if any(release['counts']['baseline'][t] + delta['counts'][t] != union['counts'][t] for t in expanded.TABLES):
        raise ValueError('Gita baseline count identity failed')
    (OUT / 'release.json').write_text(json.dumps(release, ensure_ascii=False, indent=2) + '\n')
    assets = {s['sha256']: ROOT / s['localPath'] for s in sources}
    with (OUT / 'expanded-sources.tar.gz').open('wb') as raw:
        with gzip.GzipFile(fileobj=raw, mode='wb', filename='', mtime=0) as gz:
            with tarfile.open(fileobj=gz, mode='w|') as archive:
                entries = {'release.json': OUT / 'release.json', 'source-inventory.json': OUT / 'source-inventory.json',
                           **{f'assets/{h}': p for h, p in sorted(assets.items())}}
                for name, path in entries.items():
                    info = tarfile.TarInfo(name)
                    info.size, info.mode = path.stat().st_size, 0o600
                    with path.open('rb') as content:
                        archive.addfile(info, content)
    proof = {'status': 'prepared-after-authorized-removal', 'unionPortableSha256': union['portableSha256'],
             'deltaPortableSha256': delta['portableSha256'], 'counts': release['counts'],
             'sourceArchiveSha256': expanded.sha(OUT / 'expanded-sources.tar.gz'), 'gitaUnchanged': True,
             'removedWorks': receipt['works'], 'sourceAssets': len(sources)}
    (OUT / 'preparation.json').write_text(json.dumps(proof, indent=2) + '\n')
    print(json.dumps(proof), flush=True)


if __name__ == '__main__':
    main()
