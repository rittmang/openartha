#!/usr/bin/env python3
"""Freeze reading companions into the existing revisions/units/relations model.

Offline preparation only. Neither remote credentials nor database writes are used.
"""
import hashlib
import json
from pathlib import Path
import sqlite3

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'work/reading-layers/package'
def companion_inputs():
    """Every work declares its inputs through the same repository manifest."""
    for path in sorted((ROOT / 'corpus/works').glob('*/manifest.json')):
        manifest = json.loads(path.read_text())
        for name in manifest['readingCompanions']:
            if name not in {entry['path'] for entry in manifest['inputs'] if entry['role'] == 'records'}:
                raise ValueError('Unregistered reading companion: ' + name)
            yield manifest['workId'], path.parent / name
COLUMNS = {
    'revisions': ['id', 'edition_id', 'work_id', 'title', 'language', 'kind', 'source_json', 'metadata_json', 'header_json', 'checksum', 'record_count'],
    'units': ['id', 'revision_id', 'source_key', 'ordinal', 'kind', 'text', 'text_checksum', 'metadata_json', 'extras_json'],
    'relations': ['id', 'unit_id', 'target_reference_id', 'ordinal', 'predicate', 'descriptor_json'],
}


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'))


def sha(value):
    return hashlib.sha256(value.encode() if isinstance(value, str) else value).hexdigest()


def copy_value(value):
    return str(value).replace('\\', '\\\\').replace('\t', '\\t').replace('\n', '\\n').replace('\r', '\\r')


def complete_coverage(info, canonical_keys, paired_keys, commentary_keys):
    """Report the merged canonical inventory, retaining acquisition-era receipts.

    Counts from a partial source artifact describe that source's acquisition,
    not the final union. In particular, a recovered witness must clear its old
    unavailable explanation rather than keep displaying stale missing data.
    """
    coverage = info['coverage']
    info['readingCount'] = len(canonical_keys)
    if not paired_keys.issubset(canonical_keys) or not commentary_keys.issubset(canonical_keys):
        raise ValueError('Companion coverage includes noncanonical source references')
    if 'bible.json' in info['inputs']:
        missing = canonical_keys - paired_keys
        info['coverage'] = {
            'canonicalReferences': len(canonical_keys),
            'pairedSurvivingWitnessReferences': len(paired_keys),
            'withoutOriginal': len(missing),
            'remainingWithoutWitness': len(missing),
            'genuineWebOmissions': coverage.get('genuineWebOmissions', 0),
            'independentCommentaryReferences': len(commentary_keys),
            'withheldMappings': {key: note for key, note in coverage.get('withheldMappings', {}).items() if key in missing},
            'policy': 'All non-omitted WEB references have attributed surviving witnesses. Latin transmission is explicitly identified where the earlier-language form is unavailable. Independent editions can differ; no text is invented to match WEB.',
            'sourceReview': 'Pinned source fidelity, reviewed boundary mappings and independent regression checks; no blanket scholarly certification.',
        }


def main():
    release = json.loads((ROOT / 'corpus/catalogs/releases/expanded-public.json').read_text())
    db = sqlite3.connect((ROOT / 'work/corpus-postgres/expanded/union.sqlite').as_uri() + '?mode=ro', uri=True)
    tables = {name: [] for name in COLUMNS}
    manifest = {'schemaVersion': 1, 'baseRelease': release['id'], 'works': {}}
    coverage_keys = {}
    for expected_work, path in companion_inputs():
        filename = path.name
        document = json.loads(path.read_text())
        work = document['work']
        if work != expected_work:
            raise ValueError('Companion belongs to another work: ' + str(path))
        inventory = coverage_keys.setdefault(work, {'canonical': set(), 'paired': set(), 'commentary': set()})
        if filename in ('bible.json', 'quran.json'):
            inventory['canonical'].update(document.get('readings', {}))
        inventory['paired'].update(key for key, reading in document.get('readings', {}).items()
                                   if reading.get('original') and reading.get('roman'))
        policy = next(entry for entry in release['works'] if entry['id'] == work)
        references = {canonical(json.loads(path)): identity for identity, path in db.execute(
            'SELECT id,path_json FROM reference_entries WHERE work_id=? AND system=?', (work, policy['defaultSystem']))}
        sources = {source['id']: source for source in document['sources']}
        if len(sources) != len(document['sources']):
            raise ValueError('Duplicate source ID: ' + filename)
        records = {identity: [] for identity in sources}
        slot_counts = {}

        def append(key, slot, value, extra=None, note=None, target_keys=None):
            targets = target_keys or [key]
            target_ids = []
            for target in targets:
                reference = references.get(canonical(target.split('/')))
                if not reference:
                    raise ValueError('Companion has no exact existing reference: ' + work + '/' + target)
                target_ids.append(reference)
            source = sources[value['sourceId']]
            for field in ['title', 'language', 'kind', 'url', 'rights', 'rightsUrl', 'sha256', 'review']:
                if not source.get(field):
                    raise ValueError('Missing source ' + field + ': ' + source['id'])
            if not isinstance(value['text'], str) or not value['text'].strip() or '\0' in value['text']:
                raise ValueError('Invalid reading: ' + key)
            metadata = {**{k: v for k, v in value.items() if k != 'text'}, 'readingLayer': slot,
                        'referencePath': targets[0].split('/'), 'sourceId': source['id'],
                        'language': value.get('language', source['language']), **(extra or {})}
            if note:
                metadata['alignmentNote'] = note
            record = {'reference': target_ids[0], 'key': key, 'slot': slot,
                      'text': value['text'], 'metadata': metadata}
            if len(target_ids) > 1:
                record['references'] = target_ids
            records[source['id']].append(record)
            slot_counts[slot] = slot_counts.get(slot, 0) + len(target_ids)

        for key, reading in document.get('readings', {}).items():
            values = [(slot, reading[slot]) for slot in ['original', 'roman', 'english'] if reading.get(slot)]
            values += [('interpretation', value) for value in reading.get('interpretations', [])]
            for slot, value in values:
                pair = {'pairedSourceId': reading['roman']['sourceId']} if slot == 'original' and reading.get('roman') else None
                append(key, slot, value, pair, reading.get('note'))
            for index, variant in enumerate(reading.get('variants', [])):
                extra = {**{field: variant[field] for field in ('sourceReference', 'sourceReferences', 'substitutions') if field in variant},
                         'variantGroup': variant.get('kind', 'variant') + ':' + str(index),
                         'variantKind': variant.get('kind', 'variant'), 'variantLabel': variant['label']}
                for slot in ['original', 'roman']:
                    if variant.get(slot):
                        pair = {'pairedSourceId': variant['roman']['sourceId']} if slot == 'original' and variant.get('roman') else {}
                        append(key, slot, variant[slot], {**extra, **pair}, variant.get('note'))
        for heading in document.get('headings', []):
            key = '/'.join(heading['referencePath'])
            extra = {'context': 'source-heading', 'sourceKey': heading['sourceKey'], 'isUnnumbered': True}
            for slot in ['original', 'roman']:
                pair = {'pairedSourceId': heading['roman']['sourceId']} if slot == 'original' else {}
                append(key, slot, heading[slot], {**extra, **pair}, heading.get('note'))
            for index, variant in enumerate(heading.get('variants', [])):
                variant_meta = {**{field: variant[field] for field in ('sourceReference', 'sourceReferences', 'substitutions') if field in variant},
                                'variantGroup': variant.get('kind', 'variant') + ':' + str(index),
                                'variantKind': variant.get('kind', 'variant'), 'variantLabel': variant['label']}
                for slot in ['original', 'roman']:
                    if variant.get(slot):
                        pair = {'pairedSourceId': variant['roman']['sourceId']} if slot == 'original' and variant.get('roman') else {}
                        append(key, slot, variant[slot], {**extra, **variant_meta, **pair}, variant.get('note'))
        for chapter, opening in document.get('openings', {}).items():
            key = '/'.join(opening['referencePath'])
            extra = {'context': 'chapter-opening', 'sourceKey': opening['sourceKey'], 'isUnnumbered': True,
                     'reusedFromReference': opening['reusedFromReference']}
            for slot in ['roman', 'english']:
                append(key, slot, opening[slot], extra, opening.get('note'))
            for value in opening.get('interpretations', []):
                append(key, 'interpretation', value, extra, opening.get('note'))
        for group in document.get('groups', []):
            targets = ['/'.join(parts) for parts in group['paths']]
            if not targets or len(targets) != len(set(targets)):
                raise ValueError('Empty or duplicate commentary range: ' + group['id'])
            append(group['id'], 'interpretation', group['interpretation'],
                   {'groupId': group['id'], 'groupLabel': group['label']},
                   group['interpretation'].get('note'), targets)
            if sources[group['interpretation']['sourceId']]['kind'] == 'commentary':
                inventory['commentary'].update(targets)
        public_sources = []
        for source_id, source in sources.items():
            entries = records[source_id]
            if not entries:
                continue
            # The immutable revision identity must also bind its acquisition
            # header. An unchanged source can appear in a newly generated file;
            # reusing its old ID with a different input hash is a conflict.
            header = {'sourceFile': filename, 'sourceFileSha256': sha(path.read_bytes())}
            checksum = sha(canonical({'work': work, 'source': source, 'records': entries, 'header': header}))
            revision = 'rev_' + checksum
            public_sources.append({**source, 'revisionId': revision, 'checksum': checksum, 'recordCount': len(entries)})
            tables['revisions'].append([revision, 'reading-layer-' + work + '-' + source_id, work, source['title'], source['language'],
                                       source['kind'], canonical(source), canonical({'readingLayers': 1, 'review': source['review']}),
                                       canonical(header), checksum, len(entries)])
            for ordinal, entry in enumerate(entries):
                source_key = entry['key'] + ':' + entry['slot'] + ':' + str(ordinal)
                unit_id = 'unit_' + sha(canonical([revision, source_key]))
                tables['units'].append([unit_id, revision, source_key, ordinal, source['kind'], entry['text'], sha(entry['text']), canonical(entry['metadata']), '{}'])
                predicate = {'original': 'original-language-witness', 'roman': 'transliteration', 'english': 'translation'}.get(entry['slot'], source['kind'])
                for relation_ordinal, reference in enumerate(entry.get('references', [entry['reference']])):
                    relation_id = 'rel_' + sha(canonical([unit_id, reference]))
                    tables['relations'].append([relation_id, unit_id, reference, relation_ordinal, predicate,
                                                canonical({'readingLayer': entry['slot'], 'alignment': 'source-reference', 'review': source['review']})])
        if work not in manifest['works']:
            manifest['works'][work] = {'sources': [], 'coverage': {}, 'readingCount': len(document.get('readings', {})),
                                       'slotCounts': {}, 'inputs': {}, 'inputCoverage': {}}
        info = manifest['works'][work]
        existing = {source['id'] for source in info['sources']}
        if existing.intersection(source['id'] for source in public_sources):
            raise ValueError('Source ID reused across companion files: ' + filename)
        info['sources'].extend(public_sources)
        info['coverage'].update(document.get('coverage', {}))
        info['inputCoverage'][filename] = document.get('coverage', {})
        info['inputs'][filename] = sha(path.read_bytes())
        info['inputSha256'] = sha(canonical(info['inputs']))
        for slot, count in slot_counts.items():
            info['slotCounts'][slot] = info['slotCounts'].get(slot, 0) + count
    for work, inventory in coverage_keys.items():
        complete_coverage(manifest['works'][work], inventory['canonical'], inventory['paired'], inventory['commentary'])
    OUT.mkdir(parents=True, exist_ok=True)
    package = {'format': 'openartha-reading-layers/1', 'columns': COLUMNS, 'counts': {}, 'files': {}}
    for name, rows in tables.items():
        data = ''.join('\t'.join(copy_value(cell) for cell in row) + '\n' for row in rows)
        (OUT / (name + '.tsv')).write_text(data)
        package['counts'][name] = len(rows)
        package['files'][name + '.tsv'] = sha(data)
    manifest['id'] = 'reading-layers-' + sha(canonical(manifest))[:24]
    text = json.dumps(manifest, ensure_ascii=False, indent=2) + '\n'
    (ROOT / 'corpus/catalogs/reading-layers.json').write_text(text)
    package['manifestSha256'] = sha(text)
    package['manifestId'] = manifest['id']
    (OUT / 'package.json').write_text(json.dumps(package, indent=2) + '\n')
    print(json.dumps({'manifest': manifest['id'], 'counts': package['counts'],
                      'works': {work: info['slotCounts'] for work, info in manifest['works'].items()}}, indent=2))


if __name__ == '__main__':
    main()
