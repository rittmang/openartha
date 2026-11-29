#!/usr/bin/env python3
"""Independent expanded-source -> read-only SQLite -> loopback HTTP audit.

Uses only Python's standard library. Never imports API, repository, adapter, or
importer code, acquires sources, reads credentials, or accesses hosted services.
Start both local API publication profiles before running this auditor.
"""
import argparse
import collections
import datetime
import hashlib
import json
import pathlib
import re
import sqlite3
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parents[2]
N = {'t': 'http://www.tei-c.org/ns/1.0'}
XML_ID = '{http://www.w3.org/XML/1998/namespace}id'
KANDAS = ['balkanda', 'ayodhyakanda', 'aranyakanda', 'kishkindhakanda',
          'sundarkanda', 'lankakanda', 'uttarakanda']
CHECKS = 0


def check(value, message):
    global CHECKS
    CHECKS += 1
    if not value:
        raise AssertionError(message)


def sha(value):
    return hashlib.sha256(value if isinstance(value, bytes) else value.encode()).hexdigest()


def compact(value):
    return json.dumps(value, ensure_ascii=False, separators=(',', ':'))


def query(url, **values):
    parsed = urllib.parse.urlsplit(url)
    params = urllib.parse.parse_qs(parsed.query)
    params.update({key: [str(value)] for key, value in values.items()})
    return parsed.path + '?' + urllib.parse.urlencode(params, doseq=True)


def slice16(text, start, end):
    return text.encode('utf-16-le')[start * 2:end * 2].decode('utf-16-le')


def len16(text):
    return len(text.encode('utf-16-le')) // 2


def semantic(element):
    return (element.tag, dict(element.attrib), element.text or '',
            [(semantic(child), child.tail or '') for child in element])


class Corpus:
    def __init__(self, path):
        self.path = pathlib.Path(path).resolve()
        self.db = sqlite3.connect(self.path.as_uri() + '?mode=ro', uri=True)
        self.db.row_factory = sqlite3.Row
        self.revisions = {row['edition_id']: dict(row) for row in self.db.execute('SELECT * FROM revisions')}

    def units(self, revision):
        return [dict(row) for row in self.db.execute('SELECT * FROM units WHERE revision_id=? ORDER BY ordinal', (revision,))]

    def refs(self, work, system):
        """First source-order occurrence across ordered anchor revisions."""
        result, seen = [], set()
        anchors = system.get('anchorRevisions', [system['anchorRevision']])
        for index, revision in enumerate(anchors):
            rows = self.db.execute('''SELECT e.*,u.ordinal,z.ref_ordinal FROM reference_entries e
                JOIN realizations z ON z.reference_id=e.id JOIN units u ON u.id=z.unit_id
                WHERE e.work_id=? AND e.system=? AND z.revision_id=?
                ORDER BY u.ordinal,z.ref_ordinal''', (work, system['id'], revision))
            for row in rows:
                if row['id'] not in seen:
                    seen.add(row['id'])
                    result.append({'id': row['id'], 'path': json.loads(row['path_json']),
                                   'ordinal': row['ordinal'], 'refOrdinal': row['ref_ordinal'], 'anchorIndex': index})
        return result

    def parts(self, refs, revisions):
        result = []
        for position, ref in enumerate(refs, 1):
            for revision in revisions:
                rows = list(self.db.execute('''SELECT u.*,z.ref_ordinal AS mapping_ordinal,z.state,
                    z.start_offset,z.end_offset,z.descriptor_json,NULL AS predicate
                    FROM realizations z JOIN units u ON u.id=z.unit_id
                    WHERE z.reference_id=? AND z.revision_id=? ORDER BY u.ordinal,z.ref_ordinal''',
                    (ref['id'], revision['id'])))
                via = 'realization'
                if not rows:
                    via = 'relation'
                    rows = list(self.db.execute('''SELECT u.*,z.ordinal AS mapping_ordinal,'partial' AS state,
                        0 AS start_offset,NULL AS end_offset,z.descriptor_json,z.predicate
                        FROM relations z JOIN units u ON u.id=z.unit_id
                        WHERE z.target_reference_id=? AND u.revision_id=? ORDER BY u.ordinal,z.ordinal''',
                        (ref['id'], revision['id'])))
                for row in rows:
                    start = row['start_offset']
                    end = len16(row['text']) if row['end_offset'] is None else row['end_offset']
                    text = slice16(row['text'], start, end)
                    result.append({'referenceId': ref['id'], 'position': position, 'unitId': row['id'],
                        'revisionId': row['revision_id'], 'unitOrdinal': row['ordinal'],
                        'mappingOrdinal': row['mapping_ordinal'], 'state': row['state'], 'via': via,
                        'predicate': row['predicate'], 'descriptor': json.loads(row['descriptor_json']),
                        'start': start, 'end': end, 'text': text, 'checksum': sha(text),
                        'unitChecksum': row['text_checksum'], 'metadata': json.loads(row['metadata_json']),
                        'versionId': revision['versionId']})
        return sorted(result, key=lambda p: (p['position'], p['revisionId'], p['unitOrdinal'], p['mappingOrdinal']))

    def raw_ramayana(self):
        directory = ROOT / 'work/corpus-model/sources/ramayana-check'
        locks = json.loads((ROOT / 'research/corpus-model/ramayana-sources.lock.json').read_text())
        evidence = {}
        for lock in locks:
            body = (directory / lock['file']).read_bytes()
            check(sha(body) == lock['sha256'] and len(body) == lock['bytes'], 'Pinned Ramayana source changed')
            evidence[lock['file']] = {'sha256': sha(body), 'bytes': len(body)}
        revision = self.revisions['valmiki-ramayana-gretil-check']
        units = self.units(revision['id'])
        root = ET.parse(directory / 'valmiki-gretil.xml').getroot()
        groups = [g for d in root.findall('.//t:div[@type="kāṇḍa"]', N) for g in d.findall('t:lg', N)]
        check(len(groups) == len(units) == 18761, 'Valmiki full supplied group count')
        meta = json.loads(revision['metadata_json'])
        check(semantic(root.find('t:teiHeader', N)) == semantic(ET.fromstring(meta['sourceHeaderXml'])), 'Valmiki complete header')
        refs = {row['id']: (row['system'], json.loads(row['path_json']))
                for row in self.db.execute('SELECT * FROM reference_entries WHERE work_id=?', ('valmiki-ramayana',))}
        line_count = 0
        kanda_counts = collections.Counter()
        for index, (group, unit) in enumerate(zip(groups, units)):
            source_id = group.get(XML_ID)
            match = re.fullmatch(r'R_([1-7])\.(\d{3})\.(\d{3})', source_id)
            check(match is not None, 'Valmiki group identity')
            kanda, sarga, verse = [str(int(x)) for x in match.groups()]
            lines = group.findall('t:l', N)
            texts = [''.join(line.itertext()) for line in lines]
            check(unit['source_key'] == source_id and unit['ordinal'] == index and unit['text'] == '\n'.join(texts), 'Valmiki exact text/order')
            unitmeta = json.loads(unit['metadata_json'])
            # This source-preservation field is intentionally escaped twice by the source adapter.
            preserved = unitmeta['sourceXml'].replace('\\"', '"').replace('\\n', '\n').replace('\\t', '\t')
            check(semantic(group) == semantic(ET.fromstring(preserved)), 'Valmiki complete group XML')
            expected = [('valmiki-gretil-critical', [kanda, sarga, verse], 0, len16(unit['text']))]
            offset = 0
            for ordinal, (line, text) in enumerate(zip(lines, texts), 1):
                expected.append(('valmiki-gretil-line', [source_id, str(ordinal), line.get(XML_ID)], offset, offset + len16(text)))
                offset += len16(text) + 1
            actual = [(refs[z['reference_id']][0], refs[z['reference_id']][1], z['start_offset'], z['end_offset'])
                      for z in self.db.execute('SELECT * FROM realizations WHERE unit_id=? ORDER BY ref_ordinal', (unit['id'],))]
            check(actual == expected, 'Valmiki all exact line references/spans')
            line_count += len(lines)
            kanda_counts[kanda] += 1
        check(line_count == 38043, 'Valmiki line coverage')
        check(dict(kanda_counts) == {'1': 1941, '2': 3160, '3': 2060, '4': 1987, '5': 2487, '6': 4436, '7': 2690}, 'Valmiki seven kandas')
        meters = re.compile(r'(?m)^[ \t]*(चौपाई|दोहा/सोरठा|श्लोक|छंद|सोरठा|दोहा)[ \t]*\r?$')
        labels = re.compile(r'[।॥]([0-9०-९]+(?:\([^\)\r\n]+\))?)[।॥]+')
        total = 0
        for kanda, name in enumerate(KANDAS, 1):
            revision = self.revisions[f'ramcharitmanas-{name}-check']
            rows = json.loads((directory / f'{name}.json').read_text())
            units = self.units(revision['id'])
            check(len(rows) == len(units), name + ' supplied source coverage')
            for index, (raw, unit) in enumerate(zip(rows, units)):
                check(set(raw) == {'verse-number', 'content'}, 'Manas original fields')
                check(unit['ordinal'] == index and unit['source_key'] == f'{name}:source-block:{index+1}'
                      and unit['text'] == raw['content'], 'Manas exact text/CRLF/source order')
                meta = json.loads(unit['metadata_json'])
                check(meta['original'] == {'verse-number': raw['verse-number']} and meta['sourceIdIsAmbiguous'] is True, 'Manas original numeric ID retained')
                text = raw['content']
                expected = [('manas-source-block', [str(kanda), str(index+1)], 0, len16(text))]
                headers = list(meters.finditer(text))
                for header_index, header in enumerate(headers, 1):
                    start = header.end()
                    end = headers[header_index].start() if header_index < len(headers) else len(text)
                    expected.append(('manas-source-meter-block', [str(kanda), str(index+1), header.group(1), str(header_index)], len16(text[:start]), len16(text[:end])))
                    if header.group(1) == 'चौपाई':
                        line_number = 0
                        for line in re.finditer(r'[^\r\n]+', text[start:end]):
                            if not line.group().strip():
                                continue
                            line_number += 1
                            expected.append(('manas-source-chaupai-line', [str(kanda), str(index+1), str(header_index), str(line_number)],
                                             len16(text[:start+line.start()]), len16(text[:start+line.end()])))
                    if header.group(1) == 'दोहा/सोरठा':
                        previous = start
                        for label in labels.finditer(text, start, end):
                            expected.append(('manas-source-doha-or-soratha', [str(kanda), label.group(1)], len16(text[:previous]), len16(text[:label.end()])))
                            previous = label.end()
                actual = [(r['system'], json.loads(r['path_json']), r['start_offset'], r['end_offset'])
                    for r in self.db.execute('''SELECT e.system,e.path_json,z.* FROM realizations z
                    JOIN reference_entries e ON e.id=z.reference_id WHERE z.unit_id=? ORDER BY z.ref_ordinal''', (unit['id'],))]
                check(actual == expected, name + ' every meter/line/printed label span')
            total += len(rows)
        check(total == 1074, 'Manas seven supplied source arrays')
        return {'files': evidence, 'valmikiGroups': len(groups), 'valmikiLines': line_count, 'manasBlocks': total}


class Http:
    def __init__(self, url, manifest, corpus):
        parsed = urllib.parse.urlsplit(url)
        check(parsed.scheme == 'http' and parsed.hostname in ['127.0.0.1', 'localhost', '::1'], 'Only HTTP loopback targets allowed')
        check(not parsed.username and not parsed.password and not parsed.query and not parsed.fragment, 'Credentials/query/fragment rejected')
        check(parsed.path.rstrip('/') in ['', '/api/v3'], 'Unexpected API base path')
        self.origin = urllib.parse.urlunsplit((parsed.scheme, parsed.netloc, '', '', ''))
        self.manifest_path = pathlib.Path(manifest)
        self.manifest = json.loads(self.manifest_path.read_text())
        self.release = {k: self.manifest[k] for k in ['id', 'checksum']}
        self.corpus = corpus
        self.stats = {'requests': 0, 'bytes': 0, 'largestResponseBytes': 0, 'expectedErrors': [], 'oversizeRetries': 0}
        self.revisions = {r['id']: r for r in self.manifest['revisions']}
        self.refs = {}
        self.results = {'revisions': [], 'systems': [], 'passages': 0, 'passageParts': 0, 'searches': [], 'unitMappings': 0}

    def request(self, path, markdown=False):
        check(path.startswith('/api/v3') and not urllib.parse.urlsplit(path).netloc, 'API link escaped local origin')
        with urllib.request.urlopen(self.origin + path, timeout=60) as response:
            body = response.read()
        check(len(body) <= 1048576, 'Response exceeds 1 MiB')
        self.stats['requests'] += 1
        self.stats['bytes'] += len(body)
        self.stats['largestResponseBytes'] = max(self.stats['largestResponseBytes'], len(body))
        if markdown:
            matches = re.findall(r'```json\n(.*?)\n```', body.decode(), re.S)
            check(bool(matches), 'Markdown canonical JSON envelope absent')
            value = json.loads(matches[-1])
        else:
            value = json.loads(body)
        check(value['meta']['release'] == self.release, 'Release changed')
        check(value['meta']['offsetUnit'] == 'utf16-code-unit' and value['meta']['normalization'] == 'none', 'Offset/normalization contract')
        for source in value['meta'].get('sources', []):
            check(source['revisionId'] in self.revisions, 'Unpublished revision source leaked')
            revision = self.revisions[source['revisionId']]
            raw = self.corpus.revisions[revision['datasetId']]
            expected_source = json.loads(raw['source_json'])
            check(all(source.get(k) == v for k, v in expected_source.items() if k != 'localPath'), 'Text-bearing source rights/provenance differs')
            if revision['datasetId'] == 'quran-tanzil-uthmani':
                notice = json.loads(raw['metadata_json'])['copyrightNotice']
                check(source.get('notices') == [notice], 'Full verbatim Tanzil copyright notice absent')
                check('https://tanzil.net' in source.get('attribution', ''), 'Tanzil attribution/link absent')
        data = value['data']
        text_bearing = isinstance(data, dict) and 'text' in data or isinstance(data, list) and any(isinstance(item, dict) and 'text' in item for item in data)
        if text_bearing:
            check(bool(value['meta'].get('sources')), 'Text-bearing response has no source rights')
        return value

    def error(self, path, status=404):
        try:
            self.request(path)
        except urllib.error.HTTPError as error:
            problem = json.loads(error.read())
            check(error.code == status and problem['status'] == status, 'Unexpected problem status')
            self.stats['expectedErrors'].append({'path': path, 'status': status, 'code': problem['code']})
            return
        check(False, 'Expected publication/validation refusal')

    def pages(self, path):
        """A 413 retries the complete traversal at a smaller pinned page size."""
        initial = path
        limit = int(urllib.parse.parse_qs(urllib.parse.urlsplit(path).query).get('limit', ['100'])[0])
        while True:
            rows, seen, first = [], set(), None
            try:
                while path:
                    check(path not in seen, 'Pagination cycle')
                    seen.add(path)
                    response = self.request(path)
                    first = first or response
                    rows.extend(response['data'])
                    path = response['links'].get('next')
                    if path:
                        params = urllib.parse.parse_qs(urllib.parse.urlsplit(path).query)
                        check(params.get('release') == [self.release['id']], 'Pagination lost release pin')
                        selected = response['meta']['selection'].get('revision')
                        if selected:
                            check(params.get('revision') == [selected], 'Pagination lost revision pin')
                return rows, first, len(seen)
            except urllib.error.HTTPError as error:
                if error.code != 413 or limit <= 1:
                    raise
                limit = max(1, limit // 4)
                self.stats['oversizeRetries'] += 1
                path = query(initial, limit=limit)

    def base(self, revision):
        return '/api/v3/works/' + revision['workId'] + '/versions/' + revision['versionId']

    def check_unit(self, actual, row):
        expected = {'id': row['id'], 'revisionId': row['revision_id'], 'sourceKey': row['source_key'],
                    'ordinal': row['ordinal'], 'kind': row['kind'], 'text': row['text'], 'checksum': row['text_checksum'],
                    'metadata': json.loads(row['metadata_json']), 'extras': json.loads(row['extras_json'])}
        check({k: actual[k] for k in expected} == expected, 'Complete HTTP unit differs: ' + row['source_key'])
        check(sha(actual['text']) == actual['checksum'], 'HTTP text checksum')
        for link in actual['links'].values():
            if link:
                check(urllib.parse.parse_qs(urllib.parse.urlsplit(link).query).get('release') == [self.release['id']], 'Unit link release pin')

    def verify_revision(self, revision):
        base = self.base(revision)
        row = self.corpus.revisions[revision['datasetId']]
        detail = self.request(base + '/revisions/' + revision['id'])['data']
        for key, column in [('source', 'source_json'), ('metadata', 'metadata_json'), ('header', 'header_json')]:
            check(detail[key] == json.loads(row[column]), 'Full revision provenance/header/metadata differs')
        check(detail['source'].get('rights') and detail['source'].get('url'), 'Revision source rights/link missing')
        units, first, page_count = self.pages(query(base + '/units', revision=revision['id'], limit=100))
        expected = self.corpus.units(revision['id'])
        check(len(units) == len(expected) == revision['recordCount'], 'Full revision unit count')
        for actual, source in zip(units, expected):
            self.check_unit(actual, source)
        markdown = self.request(query(base + '/units', revision=revision['id'], limit=1, format='markdown'), markdown=True)
        self.check_unit(markdown['data'][0], expected[0])
        for index in sorted({0, len(units)//2, len(units)-1}):
            response = self.request(units[index]['links']['self'])
            self.check_unit(response['data'], expected[index])
            for name, delta in [('previous', -1), ('next', 1)]:
                neighbor = response['links'].get(name)
                target = index + delta
                if 0 <= target < len(units):
                    check(neighbor and ('/units/' + units[target]['id']) in neighbor, 'Unit neighbor source order')
                else:
                    check(neighbor is None, 'Unit boundary neighbor')
            for kind in ['references', 'targets']:
                mappings, _, _ = self.pages(query(units[index]['links'][kind], limit=100))
                table = 'realizations' if kind == 'references' else 'relations'
                column = 'ref_ordinal' if kind == 'references' else 'ordinal'
                source = list(self.corpus.db.execute('SELECT z.*,e.system,e.path_json,e.work_id FROM ' + table + ' z JOIN reference_entries e ON e.id=z.' + ('reference_id' if kind == 'references' else 'target_reference_id') + ' WHERE z.unit_id=? ORDER BY z.' + column, (expected[index]['id'],)))
                check(len(mappings) == len(source), 'Unit mapping count')
                for actual, raw in zip(mappings, source):
                    check(actual['ordinal'] == raw[column] and actual['descriptor'] == json.loads(raw['descriptor_json'])
                          and actual['reference']['path'] == json.loads(raw['path_json']) and actual['reference']['system'] == raw['system'], 'Unit mapping exact data')
                    if kind == 'references':
                        check((actual['start'], actual['end'], actual['state'], actual['role']) == (raw['start_offset'], raw['end_offset'], raw['state'], raw['role']), 'Unit realization exact span')
                    else:
                        check(actual['predicate'] == raw['predicate'], 'Relation predicate')
                self.results['unitMappings'] += len(mappings)
        # Literal Unicode search: expected matches are derived from every source unit.
        sample = next(u['text'] for u in expected if len(u['text'].strip()) >= 8)
        needle = sample.strip()[:12]
        found, _, _ = self.pages(query(base + '/search', revision=revision['id'], q=needle, limit=100))
        expected_matches = [u for u in expected if needle in u['text']]
        check([u['id'] for u in found] == [u['id'] for u in expected_matches], 'Literal multilingual search full result set')
        for actual, raw in zip(found, expected_matches):
            self.check_unit(actual, raw)
        self.results['searches'].append({'version': revision['versionId'], 'query': needle, 'matches': len(found)})
        self.results['revisions'].append({'dataset': revision['datasetId'], 'units': len(units), 'pages': page_count})
        print(json.dumps({'profile': self.manifest['access'], 'revision': revision['datasetId'], 'units': len(units)}), flush=True)

    def verify_systems(self):
        for work in self.manifest['works']:
            if work['id'] == 'gita':
                continue
            path = '/api/v3/works/' + work['id']
            systems, _, _ = self.pages(query(path + '/reference-systems', limit=100))
            check([s['id'] for s in systems] == [s['id'] for s in work['referenceSystems']], 'All reference systems published')
            for system in work['referenceSystems']:
                expected = self.corpus.refs(work['id'], system)
                actual, _, pages = self.pages(query(path + '/references', system=system['id'], limit=100))
                check(len(actual) == len(expected) == system['referenceCount'], 'Complete reference system count')
                for raw, api in zip(expected, actual):
                    check(all(api[k] == v for k, v in raw.items()), 'Full reference ordering/identity differs')
                self.refs[(work['id'], system['id'])] = expected
                for index in sorted({0, len(actual)//2, len(actual)-1}):
                    response = self.request(actual[index]['links']['self'])
                    check(response['data']['id'] == expected[index]['id'], 'Individual reference selection')
                    for name, delta in [('previous', -1), ('next', 1)]:
                        neighbor = response['links'].get(name)
                        target = index + delta
                        if 0 <= target < len(actual):
                            check(neighbor and expected[target]['id'] in neighbor, 'Reference previous/next ordering')
                        else:
                            check(neighbor is None, 'Reference boundary navigation')
                self.results['systems'].append({'work': work['id'], 'system': system['id'], 'references': len(actual), 'pages': pages})
                print(json.dumps({'profile': self.manifest['access'], 'system': system['id'], 'references': len(actual)}), flush=True)

    def passage(self, revision, system, path, section=False, related=False):
        refs = self.refs[(revision['workId'], system)]
        selected = ([r for r in refs if r['path'][:len(path)] == path and len(r['path']) > len(path)]
                    if section else [r for r in refs if r['path'] == path])
        check(bool(selected), 'Auditor selected nonexistent reference')
        revisions = [r for r in self.manifest['revisions'] if r['workId'] == revision['workId'] and r['current']] if related else [revision]
        suffix = '/api/v3/works/' + revision['workId'] + '/related' if related else self.base(revision) + '/passages'
        params = {'system': system, 'path': compact(path), 'limit': 100}
        if not related:
            params['revision'] = revision['id']
            if section:
                params['scope'] = 'section'
        actual, first, _ = self.pages(query(suffix, **params))
        expected = self.corpus.parts(selected, revisions)
        check(len(actual) == len(expected), 'Exact passage part count: ' + system + '/' + compact(path))
        for a, e in zip(actual, expected):
            check(all(a[k] == v for k, v in e.items()), 'Exact HTTP passage/slice differs: ' + system + '/' + compact(path))
        omitted = sum(p['state'] == 'omitted' for p in expected)
        partial = sum(p['state'] == 'partial' for p in expected)
        mapped = len({p['referenceId'] for p in expected})
        state = ('unmapped' if not expected else 'partial' if mapped < len(selected) else 'omitted' if omitted == len(expected)
                 else 'partial' if partial or omitted else 'split' if len(expected) > 1 and len(selected) == 1 and len(revisions) == 1 else 'present')
        check(first['meta']['resolution'] == {'state': state, 'parts': len(expected), 'mappedReferences': mapped, 'requestedReferences': len(selected)}, 'Passage resolution summary')
        if not section and not related:
            index = refs.index(selected[0])
            for name, delta in [('previous', -1), ('nextReference', 1)]:
                link = first['links'].get(name)
                if 0 <= index + delta < len(refs):
                    check(link and json.loads(urllib.parse.parse_qs(urllib.parse.urlsplit(link).query)['path'][0]) == refs[index+delta]['path'], 'Passage citation neighbor')
                else:
                    check(link is None, 'Passage citation boundary')
        self.results['passages'] += 1
        self.results['passageParts'] += len(actual)
        return actual

    def verify_passages(self):
        for work in self.manifest['works']:
            if work['id'] == 'gita':
                continue
            revisions = [r for r in self.manifest['revisions'] if r['workId'] == work['id']]
            for system in work['referenceSystems']:
                refs = self.refs[(work['id'], system['id'])]
                for index in sorted({0, len(refs)//2, len(refs)-1}):
                    ref = refs[index]
                    revision = next((r for r in revisions if r['id'] == system.get('anchorRevisions', [system['anchorRevision']])[ref['anchorIndex']]), revisions[0])
                    self.passage(revision, system['id'], ref['path'])
                for depth in system['sectionDepths']:
                    for ref in [refs[0], refs[-1]]:
                        if len(ref['path']) > depth:
                            revision = next((r for r in revisions if r['id'] == system.get('anchorRevisions', [system['anchorRevision']])[ref['anchorIndex']]), revisions[0])
                            self.passage(revision, system['id'], ref['path'][:depth], section=True)
            # Related endpoint proves union of all selected current versions without leaking unpublished datasets.
            self.passage(revisions[0], work['defaultSystem'], self.refs[(work['id'], work['defaultSystem'])][0]['path'], related=True)
        by_dataset = {r['datasetId']: r for r in self.manifest['revisions']}
        special = [
            ('bible-web-usfx', 'bible-web', ['SIR', '26', '19-27'], False),
            ('bible-web-usfx', 'bible-web', ['S3Y', '1', '55'], False),
            ('bible-web-usfx', 'bible-web', ['S3Y', '1', '56'], False),
            ('quran-tanzil-uthmani', 'quran-kufan', ['2'], True),
            ('quran-tanzil-uthmani', 'quran-tanzil-juz', ['1'], False),
            ('quran-tanzil-uthmani', 'quran-tanzil-madani-page', ['2'], False),
        ]
        for dataset, system, path, section in special:
            if dataset in by_dataset:
                self.passage(by_dataset[dataset], system, path, section)
        for kanda, name in enumerate(KANDAS, 1):
            dataset = f'ramcharitmanas-{name}-check'
            if dataset in by_dataset:
                self.passage(by_dataset[dataset], 'manas-source-block', [str(kanda)], section=True)
        dataset = 'ramcharitmanas-balkanda-check'
        if dataset in by_dataset:
            for label in ['3(क)', '3(ख)']:
                self.passage(by_dataset[dataset], 'manas-source-doha-or-soratha', ['1', label])

    def publication(self, other):
        works, _, _ = self.pages('/api/v3/works?limit=100')
        check([w['id'] for w in works] == [w['id'] for w in self.manifest['works']], 'Publication work allowlist')
        for removed in ['hebrew-bible', 'ashtavakragita']:
            check(removed not in {work['id'] for work in self.manifest['works']}, 'Removed work excluded from release')
            self.error('/api/v3/works/' + removed)
        for work in self.manifest['works']:
            versions, _, _ = self.pages('/api/v3/works/' + work['id'] + '/versions?limit=100')
            check([v['id'] for v in versions] == [r['id'] for r in self.manifest['revisions'] if r['workId'] == work['id'] and r['current']], 'Version allowlist')
        if self.manifest['access'] == 'public':
            allowed_works = {w['id'] for w in self.manifest['works']}
            for work in other.manifest['works']:
                if work['id'] not in allowed_works:
                    self.error('/api/v3/works/' + work['id'])
            self.error('/api/v3?release=' + other.release['id'])
            for row in self.corpus.revisions.values():
                if row['id'] not in self.revisions:
                    self.error('/api/v3/works/' + row['work_id'] + '/versions/' + row['edition_id'] + '/units?revision=' + row['id'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--database', default=str(ROOT / 'work/corpus-postgres/expanded/union.sqlite'))
    parser.add_argument('--public-base', default='http://127.0.0.1:4317/api/v3')
    parser.add_argument('--research-base', required=True)
    parser.add_argument('--public-manifest', default=str(ROOT / 'corpus/catalogs/releases/expanded-public.json'))
    parser.add_argument('--research-manifest', default=str(ROOT / 'work/v3/expanded-research-release.json'))
    parser.add_argument('--output', default=str(ROOT / 'research/corpus-model/expanded-http-audit.json'))
    args = parser.parse_args()
    started = time.time()
    corpus = Corpus(args.database)
    report = {'method': 'Independent Python stdlib; pinned raw XML/JSON, read-only SQLite, and loopback HTTP; no adapter/model/repository imports',
              'limitations': ['Source completeness covers the stated pinned source scope, not scholarly completeness or cross-edition equivalence.',
                              'Every non-Gita unit and every reference catalog entry is compared; passage endpoints are tested on source-specific edge cases and representative exact/section selections.'],
              'auditorSha256': sha(pathlib.Path(__file__).read_bytes()), 'databaseSha256': sha(corpus.path.read_bytes())}
    try:
        raw = subprocess.run([sys.executable, str(ROOT / 'scripts/corpus/audit-sources-independent.py'), str(corpus.path)],
                             check=True, capture_output=True, text=True)
        report['rawSourceAudit'] = json.loads(raw.stdout)
        report['ramayanaRawAudit'] = corpus.raw_ramayana()
        public = Http(args.public_base, args.public_manifest, corpus)
        research = Http(args.research_base, args.research_manifest, corpus)
        public.publication(research)
        research.publication(public)
        for client in [public, research]:
            # Public revisions are fully traversed once through the public API.
            selected = [r for r in client.manifest['revisions'] if r['workId'] != 'gita'
                        and (client is public or r['id'] not in public.revisions)]
            for revision in selected:
                client.verify_revision(revision)
            client.verify_systems()
            client.verify_passages()
            report[client.manifest['access']] = {'release': client.release, 'manifestSha256': sha(client.manifest_path.read_bytes()),
                                               'http': client.stats, 'results': client.results}
        report['status'] = 'passed'
    except Exception as error:
        report['status'] = 'failed'
        report['failure'] = {'type': type(error).__name__, 'message': str(error)}
        raise
    finally:
        report['checks'] = CHECKS
        report['elapsedSeconds'] = round(time.time()-started, 3)
        report['completedAt'] = datetime.datetime.now(datetime.timezone.utc).isoformat()
        output = pathlib.Path(args.output)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
        print(json.dumps({'status': report['status'], 'checks': CHECKS, 'output': str(output), 'elapsedSeconds': report['elapsedSeconds']}), flush=True)


if __name__ == '__main__':
    main()
