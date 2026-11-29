#!/usr/bin/env python3
"""Audit layered verse SSR through loopback GETs and frozen read-only sources.

No browser, remote database, credentials, network source fetch or database writes.
Run only against an already-built stable local preview. Companion source strings
are compared exactly; this does not certify pronunciation, theology, layout or
the correctness of a source's translation or editorial versification mapping.
"""
import argparse
from collections import OrderedDict
from datetime import datetime, timezone
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import sqlite3
import sys
import time
import unicodedata
import xml.etree.ElementTree as ET
from xml.parsers import expat
import zipfile
from urllib.error import HTTPError
from urllib.parse import quote, urlencode, urlparse
from urllib.request import HTTPRedirectHandler, Request, build_opener

ROOT = Path(__file__).resolve().parents[2]
FILES = {'bible': ['bible.json', 'bible-witnesses.json', 'bible-headings.json', 'bible-commentary.json', 'bible-witness-recovery.json', 'bible-web-recovery.json'],
         'quran': ['quran.json', 'quran-tafsir.json']}
VOID = set('area base br col embed hr img input link meta param source track wbr'.split())


def sha(value):
    return hashlib.sha256(value.encode('utf-8') if isinstance(value, str) else value).hexdigest()


def file_sha(path):
    result = hashlib.sha256()
    with path.open('rb') as stream:
        for part in iter(lambda: stream.read(1024 * 1024), b''):
            result.update(part)
    return result.hexdigest()


def href(work, path=()):
    return '/' + work + ('/' + '/'.join(quote(part, safe='') for part in path) if path else '')


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'))


def companion_documents():
    """Independently model every attributed layer without overwriting witnesses."""
    result = {}
    for work, files in FILES.items():
        combined = {'work': work, 'sources': [], 'readings': {}, 'coverage': {}, 'inputs': {},
                    'openings': {}, 'headings': {}, 'layers': {}}
        for filename in files:
            path = ROOT / 'corpus/works' / filename.split('-')[0].split('.')[0] / 'records' / filename
            if not path.exists():
                continue
            doc = json.loads(path.read_text())
            if doc['work'] != work:
                raise ValueError('Supplemental work mismatch: ' + filename)
            combined['inputs'][filename] = sha(path.read_bytes())
            combined['sources'].extend(doc['sources'])
            combined['coverage'].update(doc.get('coverage', {}))

            def append(key, slot, value, **metadata):
                combined['layers'].setdefault(key, []).append({**value, 'slot': slot, **metadata})

            def representations(key, reading, context=None, source_key=None):
                meta = {'context': context, 'sourceKey': source_key}
                for slot in ('original', 'roman', 'english'):
                    if reading.get(slot):
                        append(key, slot, reading[slot], **meta,
                               pairedSourceId=reading.get('roman', {}).get('sourceId') if slot == 'original' else None)
                for value in reading.get('interpretations', []):
                    append(key, 'interpretation', value, **meta)
                for index, variant in enumerate(reading.get('variants', [])):
                    for slot in ('original', 'roman'):
                        if variant.get(slot):
                            append(key, slot, variant[slot], **meta, variantKind=variant.get('kind', 'variant'),
                                   variantGroup=variant.get('kind', 'variant') + ':' + str(index), variantLabel=variant['label'],
                                   pairedSourceId=variant.get('roman', {}).get('sourceId') if slot == 'original' else None)

            for key, reading in doc.get('readings', {}).items():
                representations(key, reading)
            for chapter, opening in doc.get('openings', {}).items():
                combined['openings'][chapter] = opening
                representations('/'.join(opening['referencePath']), opening, 'chapter-opening', opening['sourceKey'])
            for heading in doc.get('headings', []):
                combined['headings'][heading['sourceKey']] = heading
                representations('/'.join(heading['referencePath']), heading, 'source-heading', heading['sourceKey'])
            for group in doc.get('groups', []):
                for parts in group['paths']:
                    append('/'.join(parts), 'interpretation', group['interpretation'], groupLabel=group['label'], groupId=group['id'])
        result[work] = combined
    return result


class Node:
    def __init__(self, tag, attrs=()):
        self.tag, self.attrs, self.children, self.first = tag, dict(attrs), [], True

    @property
    def text(self):
        return ''.join(child.text if isinstance(child, Node) else child for child in self.children)

    def find(self, tag=None, cls=None, **attrs):
        matches = (not tag or self.tag == tag) and (not cls or cls in self.attrs.get('class', '').split())
        matches = matches and all(self.attrs.get(key.replace('_', '-')) == value for key, value in attrs.items())
        result = [self] if matches else []
        for child in self.children:
            if isinstance(child, Node):
                result.extend(child.find(tag, cls, **attrs))
        return result

    @property
    def links(self):
        return [node.attrs['href'] for node in self.find('a') if 'href' in node.attrs]


class Document(HTMLParser):
    def __init__(self, data):
        super().__init__(convert_charrefs=True)
        self.root, self.stack, self.ignored = Node('document'), [], None
        self.stack = [self.root]
        self.feed(data)
        self.close()

    def handle_starttag(self, tag, attrs):
        if tag in ('script', 'style'):
            self.ignored = tag
        if self.ignored:
            return
        node = Node(tag, attrs)
        self.stack[-1].children.append(node)
        self.stack[-1].first = False
        if tag not in VOID:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        if self.ignored:
            if tag == self.ignored:
                self.ignored = None
            return
        for index in range(len(self.stack) - 1, 0, -1):
            if self.stack[index].tag == tag:
                self.stack = self.stack[:index]
                break

    def handle_data(self, data):
        if not self.ignored:
            if self.stack[-1].first and self.stack[-1].tag in ('pre', 'textarea', 'listing'):
                data = data.removeprefix('\n')
            self.stack[-1].first = False
            self.stack[-1].children.append(data)


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class Audit:
    def __init__(self, args):
        parsed = urlparse(args.base_url)
        if (parsed.scheme not in ('http', 'https') or parsed.hostname not in ('localhost', '127.0.0.1', '::1')
                or parsed.username or parsed.password or parsed.path not in ('', '/') or parsed.query or parsed.fragment):
            raise ValueError('A credential-free loopback base URL is required')
        self.args, self.base, self.started = args, args.base_url.rstrip('/'), time.monotonic()
        self.db = sqlite3.connect(args.database.resolve().as_uri() + '?mode=ro', uri=True)
        self.db.row_factory = sqlite3.Row
        self.db.execute('PRAGMA query_only=ON')
        self.release = json.loads((ROOT / 'corpus/catalogs/releases/expanded-public.json').read_text())
        self.navigation = json.loads((ROOT / 'corpus/catalogs/reader-navigation.json').read_text())
        self.manifest = json.loads((ROOT / 'corpus/catalogs/reading-layers.json').read_text())
        self.companions = companion_documents()
        self.opener = build_opener(NoRedirect())
        self.checks, self.cache, self.requests, self.suites = 0, {}, [], []
        self.counts = {'detailPages': 0, 'exactRepresentations': 0, 'exactInterpretations': 0,
                       'sourceNotes': 0, 'chapterReadings': 0, 'chapterRepresentations': 0,
                       'editionNotes': 0,
                       'gitaChapterReadings': 0, 'sourceRecords': 0, 'searchReadings': 0,
                       'layeredBasmalas': 0, 'psalmHeadings': 0, 'hebrewHeadingPairs': 0, 'headingQerePairs': 0,
                       'textualWitnessPairs': 0, 'rangeCommentaries': 0}
        self.records, self.catalogues, self.readings, self.revisions = {}, {}, {}, {}
        self.detail_paths = set()

    def check(self, condition, message):
        self.checks += 1
        if not condition:
            raise AssertionError(message)

    def get(self, path, status=200):
        self.check(path.startswith('/') and not path.startswith('//'), 'Request must stay on loopback')
        if path not in self.cache:
            started = time.monotonic()
            try:
                response = self.opener.open(Request(self.base + path, headers={'Accept': 'text/html'}), timeout=45)
            except HTTPError as error:
                response = error
            with response:
                data = response.read(8 * 1024 * 1024 + 1)
                self.check(len(data) <= 8 * 1024 * 1024, 'Bounded HTML response: ' + path)
                self.check(response.status == status, f'HTTP {response.status} != {status}: {path}')
                self.check('text/html' in response.headers.get('Content-Type', ''), 'HTML content type: ' + path)
            doc = Document(data.decode('utf-8'))
            mains = doc.root.find('main')
            self.check(len(mains) == 1, 'Exactly one SSR main: ' + path)
            self.cache[path] = mains[0]
            self.requests.append({'path': path, 'status': status, 'bytes': len(data), 'sha256': sha(data),
                                  'elapsedMs': round((time.monotonic() - started) * 1000)})
        return self.cache[path]

    def sources(self):
        self.check(self.manifest['baseRelease'] == self.release['id'], 'Companion manifest release pin')
        for work, document in self.companions.items():
            navigation = self.navigation['works'][work]
            revision = next(row for row in self.release['revisions'] if row['id'] == navigation['revision'])
            self.revisions[work] = revision
            records = {row['id']: dict(row) for row in self.db.execute('SELECT * FROM units WHERE revision_id=? ORDER BY ordinal', (revision['id'],))}
            self.records[work] = records
            grouped = {}
            for row in self.db.execute('''SELECT e.id AS reference,e.path_json,z.*,u.ordinal,u.text,u.metadata_json
                FROM realizations z JOIN units u ON u.id=z.unit_id JOIN reference_entries e ON e.id=z.reference_id
                WHERE z.revision_id=? AND e.system=? ORDER BY u.ordinal,z.ref_ordinal''', (revision['id'], navigation['system'])):
                path = tuple(json.loads(row['path_json']))
                value = grouped.setdefault(path, {'id': row['reference'], 'parts': [], 'notes': [], 'ordinal': row['ordinal'],
                                                   'position': (row['ordinal'], row['ref_ordinal'], row['reference'])})
                text = row['text'].encode('utf-16-le')[row['start_offset'] * 2:row['end_offset'] * 2].decode('utf-16-le')
                value['parts'].append({'id': row['unit_id'], 'text': text, 'checksum': sha(text), 'state': row['state'],
                                       'ordinal': row['ordinal'],
                                       'metadata': json.loads(row['metadata_json'])})
                value['alias'] = work == 'bible' and json.loads(row['metadata_json']).get('sourceVerseLabel') != path[-1]
            for path, value in grouped.items():
                value['text'] = ('' if work == 'bible' else '\n').join(row['text'] for row in value['parts'])
                value['notes'] = [dict(row) for row in self.db.execute('''SELECT u.* FROM relations r JOIN units u ON u.id=r.unit_id
                    WHERE r.target_reference_id=? AND u.revision_id=? AND u.kind='note' ORDER BY u.ordinal,r.ordinal''', (value['id'], revision['id']))]
                display = ''
                previous_block = None
                previous_ordinal = None
                for part in value['parts']:
                    pause = any(any(element.get('tag') == 'qs' for element in span.get('elements', []))
                                for span in part['metadata'].get('sourceSpans', []))
                    block = part['metadata'].get('block')
                    separate_block = previous_block and block and previous_block != block
                    if work == 'bible' and display and not display[-1].isspace() and part['text'] and not part['text'][0].isspace():
                        if pause or separate_block:
                            display += '\n'
                        elif previous_ordinal is not None and any(previous_ordinal < note['ordinal'] < part['ordinal'] for note in value['notes']):
                            category = unicodedata.category(part['text'][0])
                            if category[0] in ('L', 'N') or category == 'Pi':
                                display += ' '
                    display += ('\n' if work != 'bible' and display else '') + part['text']
                    previous_block = block
                    previous_ordinal = part['ordinal']
                value['displayText'] = display
                value['state'] = 'omitted' if all(part['state'] == 'omitted' for part in value['parts']) else 'present'
            self.readings[work] = grouped
            self.catalogues[work] = sorted((path for path in grouped if not grouped[path]['alias']), key=lambda path: grouped[path]['position'])
            sources = {source['id']: source for source in document['sources']}
            self.check(len(sources) == len(document['sources']), 'Unique companion source IDs: ' + work)
            self.check(document['work'] == work, 'Companion work identity: ' + work)
            self.check(self.manifest['works'][work]['inputs'] == document['inputs'], 'All merged manifest input digests: ' + work)
            self.check(self.manifest['works'][work]['inputSha256'] == sha(canonical(document['inputs'])), 'Merged manifest companion digest: ' + work)
            manifest_sources = {source['id']: source for source in self.manifest['works'][work]['sources']}
            self.check(set(manifest_sources) == set(sources), 'Merged manifest sources: ' + work)
            for key, values in document['layers'].items():
                self.check(tuple(key.split('/')) in grouped, 'Exact existing reference for companion: ' + work + '/' + key)
                values.sort(key=lambda part: manifest_sources[part['sourceId']]['revisionId'])
                for part in values:
                    if part:
                        self.check(part['sourceId'] in sources and isinstance(part['text'], str) and part['text'].strip() and '\0' not in part['text'], 'Nonempty attributed source string: ' + work + '/' + key)
                document['readings'][key] = self.model_reading(work, key)
            for record in records.values():
                self.check(sha(record['text']) == record['text_checksum'], 'Frozen source checksum: ' + record['id'])
        self.suites.append('all companion references/source attributions and frozen source unit checksums; exact UTF-16 source realizations')

    def model_reading(self, work, key, context=None, source_key=None):
        values = [part for part in self.companions[work]['layers'].get(key, [])
                  if part.get('context') == context and (source_key is None or part.get('sourceKey') == source_key)]
        originals = [part for part in values if part['slot'] == 'original']
        selected = next((part for part in originals if part.get('priority') == 'preferred'), None)
        selected = selected or next((part for part in originals if part.get('variantKind') == 'qere'), None)
        selected = selected or next((part for part in originals if not part.get('variantGroup')), None)
        selected = selected or next(iter(originals), None)

        def paired(part):
            return next((value for value in values if value['slot'] == 'roman'
                         and value['sourceId'] == (part.get('pairedSourceId') or part['sourceId'] + '-roman')
                         and value.get('variantGroup') == part.get('variantGroup')), None)

        english = next((part for part in values if part['slot'] == 'english' and part.get('priority') == 'preferred'), None)
        english = english or next((part for part in values if part['slot'] == 'english'), None)
        return {'original': selected,
                'roman': paired(selected) if selected else next((part for part in values if part['slot'] == 'roman'), None),
                'english': english,
                'interpretations': [part for part in values if part['slot'] == 'interpretation'],
                'variants': [{'original': part, 'roman': paired(part), 'label': part.get('variantLabel')} for part in originals if part is not selected]}

    def expected_english(self, work, core, companion):
        if work != 'bible':
            return companion.get('english')
        if core['state'] == 'omitted':
            return None
        value = companion.get('english')
        return value if value and value.get('priority') == 'preferred' else {
            'text': core['displayText'], 'language': 'en', 'sourceId': self.revisions[work]['id']}

    def heading_records(self):
        if hasattr(self, '_heading_records'):
            return self._heading_records
        records = sorted(self.records['bible'].values(), key=lambda row: row['ordinal'])
        headings = []
        for index, record in enumerate(records):
            meta = json.loads(record['metadata_json'])
            if record['kind'] != 'heading' or meta.get('book') != 'PSA' or not any(
                    any(element.get('tag') == 'd' for element in span.get('elements', [])) for span in meta.get('sourceSpans', [])):
                continue
            following = next(row for row in records[index + 1:] if row['kind'] in ('text', 'omission')
                             and json.loads(row['metadata_json']).get('sourceVerseLabel') is not None)
            headings.append({**record, 'path': ('PSA', str(meta['chapter']), str(json.loads(following['metadata_json'])['sourceVerseLabel']))})
        self._heading_records = headings
        return headings

    def rights(self, work, main, companion=None):
        context = href(work)
        core = self.revisions[work]
        self.check(bool(main.find('aside', aria_label='Edition and source')), 'Original edition source panel: ' + context)
        self.check(str(core['source']['url']) in main.links or work == 'quran' and 'https://tanzil.net' in main.links, 'Original source URL: ' + context)
        for notice in core.get('notices', []):
            self.check(any(node.text == notice for node in main.find('pre')), 'Complete original source notice: ' + context)
        if companion:
            used = {value['sourceId'] for value in [companion.get('original'), companion.get('roman'), companion.get('english'), *companion.get('interpretations', [])] if value}
            for source in self.companions[work]['sources']:
                if source['id'] not in used:
                    continue
                panels = [node for aside in main.find('aside', 'companion-sources') for node in aside.find('details')
                          if any(child.text == source['title'] for child in node.find('summary'))]
                self.check(len(panels) == 1, 'Unique source rights panel: ' + source['id'])
                panel = panels[0]
                self.check(source['rights'] in panel.text and source['review'] in panel.text, 'Exact rights/review: ' + source['id'])
                self.check(source['url'] in panel.links and source['rightsUrl'] in panel.links, 'Source and rights links: ' + source['id'])
                self.check(source['sha256'] in panel.text, 'Source digest: ' + source['id'])
                for notice in source.get('notices', []):
                    self.check(any(node.text == notice for node in panel.find('pre')), 'Full companion notice: ' + source['id'])

    def detail(self, work, path):
        location = href(work, path)
        if location in self.detail_paths:
            return
        main = self.get(location)
        core = self.readings[work][tuple(path)]
        companion = self.model_reading(work, '/'.join(path))
        self.check(main.attrs.get('data-reference') == json.dumps(path, separators=(',', ':')), 'Exact detail reference identity: ' + location)
        articles = main.find('article', 'detail-verse')
        self.check(len(articles) == 1 and not main.find('article', 'reader-passage'), 'One verse detail instead of chapter cards: ' + location)
        sections = articles[0].find('section')
        self.check([section.attrs.get('data-layer') for section in sections] == ['original', 'roman', 'english'], 'Original → Roman → English order: ' + location)
        self.check([node.attrs.get('class', '') for node in main.children if isinstance(node, Node)].index('commentary-panel') > [node.attrs.get('class', '') for node in main.children if isinstance(node, Node)].index('detail-verse'), 'Interpretations follow English: ' + location)
        expected = {'original': companion.get('original') or ({'text': core['displayText'], 'language': self.revisions[work]['language']} if work != 'bible' else None),
                    'roman': companion.get('roman'),
                    'english': self.expected_english(work, core, companion)}
        for section, (slot, value) in zip(sections, expected.items()):
            nodes = section.find('blockquote') if slot == 'english' else section.find('p', 'detail-original' if slot == 'original' else 'detail-iast')
            if value:
                self.check(len(nodes) == 1 and nodes[0].text == value['text'], 'Exact source ' + slot + ': ' + location)
                language = value.get('language', 'en')
                direction = 'rtl' if slot == 'original' and language.split('-')[0] in ('ar', 'he', 'arc') else 'ltr'
                self.check(nodes[0].attrs.get('lang') == language and nodes[0].attrs.get('dir') == direction, 'Layer language and direction: ' + location + '/' + slot)
                if slot == 'original' and language == 'arc':
                    self.check(section.find('h2')[0].text == 'Aramaic', 'Aramaic is labeled accurately: ' + location)
                if slot == 'original' and language == 'la':
                    self.check(section.find('h2')[0].text == 'Latin', 'Transmitted Latin is labeled accurately: ' + location)
                    self.check('Latin' in section.text and ('witness' in section.text or 'transmitted' in section.text),
                               'Latin is visibly attributed as a surviving witness: ' + location)
                self.representation_notes(section, value, location + '/' + slot)
                if slot == 'english':
                    self.counts['editionNotes'] += len(value.get('sourceNotes', []))
                self.counts['exactRepresentations'] += 1
            else:
                gap = self.companions[work].get('coverage', {}).get('withheldMappings', {}).get('/'.join(path)) if slot == 'original' else None
                self.check(not nodes and (gap in section.text if gap else 'not been imported' in section.text or 'not yet available' in section.text or 'omitted' in section.text), 'Explicit missing source layer: ' + location + '/' + slot)
        sources = {source['id']: source for source in self.companions[work]['sources']}
        expected_interpretations = []
        if expected['english']:
            source_id = expected['english']['sourceId']
            expected_interpretations.append((source_id, expected['english']['text'], 'translation'))
            if work == 'bible' and source_id != self.revisions[work]['id']:
                expected_interpretations.append((self.revisions[work]['id'], core['displayText'], 'translation'))
        # PostgreSQL orders imported units by revision and ordinal. Check each
        # source separately so source ordering cannot mask duplicate/missing text.
        expected_interpretations.extend((part['sourceId'], part['text'], sources[part['sourceId']]['kind']) for part in companion.get('interpretations', []))
        actual = [node for node in main.find('article', 'witness-reading') if 'data-source' in node.attrs]
        self.check(len(actual) == len(expected_interpretations), 'Interpretation count: ' + location)
        kinds = [0 if 'witness-reading-translation' in node.attrs.get('class', '').split() else 1 for node in actual]
        self.check(kinds == sorted(kinds), 'Translations precede translator notes/commentaries: ' + location)
        expected_by_source = {}
        actual_by_source = {}
        for source_id, text, kind in expected_interpretations:
            expected_by_source.setdefault(source_id, []).append(text)
        for node in actual:
            texts = node.find('p', 'witness-text')
            self.check(len(texts) == 1, 'One interpretation body: ' + location)
            actual_by_source.setdefault(node.attrs['data-source'], []).append(texts[0].text)
            self.check(texts[0].attrs.get('dir') == 'ltr', 'English interpretations read left to right: ' + location)
            self.counts['exactInterpretations'] += 1
        self.check(actual_by_source == expected_by_source, 'Exact attributed interpretation strings: ' + location)
        for node in actual:
            entries = [part for part in companion.get('interpretations', []) if part['sourceId'] == node.attrs['data-source']
                       and part['text'] == node.find('p', 'witness-text')[0].text]
            if expected['english'] and node.attrs['data-source'] == expected['english']['sourceId']:
                entries.append(expected['english'])
            self.representation_notes(node, next((entry for entry in entries if entry.get('sourceNotes')), {}),
                                      location + '/interpretation/' + node.attrs['data-source'])
            for entry in entries:
                if entry.get('groupLabel'):
                    self.check(any(part.text == 'Commentary on ' + entry['groupLabel'] for part in node.find('p', 'alignment-note')),
                               'Explicit shared commentary range: ' + location)
                    self.counts['rangeCommentaries'] += 1
        variants = [node for section in main.find('section', 'textual-variants')
                    for node in section.find('details', 'textual-variant')]
        self.check(len(variants) == len(companion['variants']), 'All alternative textual witnesses retained: ' + location)
        for value in companion['variants']:
            matching = [node for node in variants if [p.text for p in node.find('p', 'detail-original')] == [value['original']['text']]]
            self.check(len(matching) == 1, 'Exact alternative original witness: ' + location)
            self.check([node.text for node in matching[0].find('p', 'detail-iast')] == ([value['roman']['text']] if value['roman'] else []),
                       'Alternative original retains its own Roman pair: ' + location)
            self.counts['textualWitnessPairs'] += 1
        note_nodes = [node for note_list in main.find('ol', 'verse-source-notes') for node in note_list.find('p', 'witness-text')]
        self.check([node.text for node in note_nodes] == [note['text'] for note in core['notes']], 'Exact attached source notes: ' + location)
        self.counts['sourceNotes'] += len(note_nodes)
        for part in core['parts']:
            self.check(href(work, ['source', part['id']]) in main.links and part['checksum'] in main.text, 'Original source evidence: ' + location)
        for note in core['notes']:
            self.check(href(work, ['source', note['id']]) in main.links, 'Source note evidence: ' + location)
        self.check(sha(core['text']) in main.text, 'Original assembled reading checksum: ' + location)
        navigation = main.find('nav', aria_label='Passage navigation')
        self.check(len(navigation) == 1, 'One previous/next navigation: ' + location)
        catalogue = self.catalogues[work]
        previous = [key for key in catalogue if self.readings[work][key]['position'] < core['position']]
        following = [key for key in catalogue if self.readings[work][key]['position'] > core['position']]
        adjacent = ([href(work, previous[-1])] if previous else []) + ([href(work, following[0])] if following else [href(work)])
        self.check(navigation[0].links == adjacent, 'Previous/next complete verse references: ' + location)
        all_values = self.companions[work]['layers'].get('/'.join(path), [])
        self.rights(work, main, {'interpretations': all_values})
        self.counts['detailPages'] += 1
        self.detail_paths.add(location)

    def representation_notes(self, node, value, location):
        expected = [note['text'] for note in value.get('sourceNotes', [])]
        details = node.find('details', 'representation-notes')
        self.check(len(details) == bool(expected), 'Source edition notes disclosure: ' + location)
        if expected:
            self.check([part.text for part in details[0].find('p')] == expected,
                       'All exact notes from the selected source edition: ' + location)
            self.check([part.text for part in details[0].find('summary')] == [f'Notes from this edition ({len(expected)})'],
                       'Visible exact source edition note count: ' + location)

    def more(self, main):
        links = [anchor.attrs['href'] for node in main.find('div', 'reader-more') for anchor in node.find('a') if anchor.text.startswith('Continue ')]
        self.check(len(links) <= 1, 'At most one continuation link')
        return links[0] if links else None

    def chapter(self, work, path, complete=False):
        expected = [key for key in self.catalogues[work] if key[:-1] == tuple(path)]
        location, position, pages = href(work, path), 0, 0
        seen = set()
        while location:
            self.check(location not in seen, 'No chapter cursor cycle')
            seen.add(location)
            main = self.get(location)
            heading = main.find('header', 'chapter-header')
            section = next(section for section in self.navigation['works'][work]['sections'] if section['path'] == path)
            self.check(len(heading) == 1 and heading[0].find('h1')[0].text == section['title'], 'Gita-style centered chapter heading: ' + location)
            self.check(heading[0].find('div', 'chapter-kicker')[0].text == ('Surah' if work == 'quran' else 'Chapter') + ' ' + path[-1].zfill(2), 'Chapter/surah number: ' + location)
            self.check(heading[0].find('span')[0].text == str(len(expected)) + (' ayahs' if work == 'quran' else ' verses'), 'Complete deduplicated chapter count: ' + location)
            grids = main.find('div', 'chapter-passages')
            self.check(len(grids) == 1 and 'passage-list' in grids[0].attrs.get('class', '').split(), 'Shared Gita two-column card grid: ' + location)
            numbered = grids[0].find('article', 'passage-card')
            self.check(not main.find('article', 'reader-passage') and not main.find('div', 'reader-passages')
                       and not any(card.find('details') for card in numbered),
                       'Reading cards replace source-style chapter list/evidence widgets: ' + location)
            keys = [tuple(json.loads(card.attrs['data-reference'])) for card in numbered]
            self.check(keys == expected[position:position + len(keys)] and len(keys) > 0, 'Complete ordered chapter references: ' + location)
            ranges = heading[0].find('nav', 'chapter-reading-range')
            if len(expected) > 50:
                self.check(len(ranges) == 1 and f'Showing {"ayahs" if work == "quran" else "verses"} {position + 1}–{position + len(keys)} of {len(expected)}' in ranges[0].text,
                           'Visible displayed range near chapter heading: ' + location)
                continuation = self.more(main)
                self.check(([continuation] if continuation else []) == [a.attrs['href'] for a in ranges[0].find('a') if a.text == 'Continue reading →'],
                           'Header continuation matches footer: ' + location)
            for card, key in zip(numbered, keys):
                self.chapter_card(work, card, key)
                self.counts['chapterReadings'] += 1
            unnumbered = main.find('aside', data_context='chapter-opening')
            if work == 'quran' and not position and path[0] not in ('1', '9'):
                source = next(record for record in self.records[work].values() if record['source_key'] == path[0] + ':basmala')
                self.check(len(unnumbered) == 1 and unnumbered[0].find('p', 'passage-original')[0].text == source['text'], 'Exact separate unnumbered basmala: ' + location)
                self.check(href(work, ['source', source['id']]) in unnumbered[0].links and 'unnumbered' in unnumbered[0].text, 'Basmala remains unnumbered with source link: ' + location)
                model = self.model_reading(work, path[0] + '/1', 'chapter-opening', source['source_key'])
                self.check([node.text for node in unnumbered[0].find('p', 'passage-iast')] == [model['roman']['text']], 'Source-exact opening Roman: ' + location)
                self.check([node.text for node in unnumbered[0].find('p', 'passage-english')] == [model['english']['text']], 'Source-exact opening English: ' + location)
                self.counts['layeredBasmalas'] += 1
            else:
                self.check(not unnumbered, 'No fabricated/duplicated basmala: ' + location)
            if work == 'bible' and path[0] == 'PSA':
                expected_headings = [row for row in self.heading_records() if row['path'] in keys]
                actual_headings = grids[0].find('aside', data_context='source-heading')
                self.check(len(actual_headings) == len(expected_headings), 'All Psalm headings present once on owning page: ' + location)
                for node, record in zip(actual_headings, expected_headings):
                    self.context_heading(node, record, location)
                sequence = []
                for child in grids[0].children:
                    if isinstance(child, Node) and child.tag == 'aside' and child.attrs.get('data-context') == 'source-heading':
                        sequence.append(('heading', next((row['path'] for row in expected_headings if href('bible', ['source', row['id']]) in child.links), None)))
                    elif isinstance(child, Node) and child.tag == 'article':
                        sequence.append(('verse', tuple(json.loads(child.attrs['data-reference']))))
                expected_sequence = []
                for key in keys:
                    expected_sequence.extend(('heading', row['path']) for row in expected_headings if row['path'] == key)
                    expected_sequence.append(('verse', key))
                self.check(sequence == expected_sequence, 'Psalm headings precede correct numbered cards in exact order: ' + location)
            companion_values = [value for key in keys for value in self.companions[work]['layers'].get('/'.join(key), [])]
            self.rights(work, main, {'interpretations': companion_values})
            sections = self.navigation['works'][work]['sections']
            section_index = sections.index(section)
            adjacent = ([href(work, sections[section_index - 1]['path'])] if section_index else []) + [href(work, sections[section_index + 1]['path']) if section_index + 1 < len(sections) else href(work)]
            nav = main.find('nav', 'chapter-navigation')
            self.check(len(nav) == 1 and nav[0].links == adjacent, 'Previous/next chapter links including book boundaries: ' + location)
            position += len(keys)
            pages += 1
            location = self.more(main)
            if not complete:
                break
            self.check(pages <= 20, 'Bounded chapter pagination')
        if complete:
            self.check(position == len(expected), 'Complete chapter reconstruction: ' + href(work, path))

    def chapter_card(self, work, card, key):
        location = href(work, key)
        core = self.readings[work][key]
        companion = self.model_reading(work, '/'.join(key))
        expected = {'original': companion.get('original') or ({'text': core['displayText'], 'language': self.revisions[work]['language']} if work != 'bible' else None),
                    'roman': companion.get('roman'),
                    'english': self.expected_english(work, core, companion)}
        nodes = [node for node in card.find('p') if 'data-layer' in node.attrs]
        self.check([node.attrs['data-layer'] for node in nodes] == [slot for slot, value in expected.items() if value], 'Original → Roman → English card order: ' + location)
        for slot, value in expected.items():
            actual = [node for node in nodes if node.attrs['data-layer'] == slot]
            if value:
                self.check(len(actual) == 1 and actual[0].text == value['text'], 'Exact complete chapter ' + slot + ': ' + location)
                language = value.get('language', 'en')
                direction = 'rtl' if slot == 'original' and language.split('-')[0] in ('ar', 'he', 'arc') else 'ltr'
                self.check(actual[0].attrs.get('lang') == language and actual[0].attrs.get('dir') == direction, 'Chapter layer language/direction: ' + location + '/' + slot)
                self.counts['chapterRepresentations'] += 1
            else:
                marker = 'original-language' if slot == 'original' else 'Roman reading aid' if slot == 'roman' else 'omitted' if core['state'] == 'omitted' else 'English translation'
                self.check(not actual and any(marker in node.text for node in card.find('p', 'passage-gap')), 'Explicit missing/omitted chapter layer: ' + location + '/' + slot)
        links = card.find('a', 'text-link')
        self.check(len(links) == 1 and links[0].attrs['href'] == location and links[0].text.startswith('Read ayah' if work == 'quran' else 'Read verse'), 'Gita-style verse link: ' + location)

    def context_heading(self, node, record, location):
        model = self.model_reading('bible', '/'.join(record['path']), 'source-heading', record['source_key'])
        self.check([part.text for part in node.find('p', 'passage-english')] == [record['text']], 'Psalm heading English source-exact: ' + location)
        self.check(href('bible', ['source', record['id']]) in node.links and 'unnumbered' in node.text,
                   'Heading remains unnumbered with raw source trail: ' + location)
        for slot, cls in [('original', 'passage-original'), ('roman', 'passage-iast')]:
            # Primary contextual representations use paragraph classes. Other
            # witnesses, if shown in nested details, are checked separately.
            nodes = [child for child in node.children if isinstance(child, Node) and cls in child.attrs.get('class', '').split()]
            value = model[slot]
            self.check([part.text for part in nodes] == ([value['text']] if value else []), 'Psalm heading matched ' + slot + ': ' + location)
        variants = node.find('details', 'textual-variant')
        self.check(len(variants) == len(model['variants']), 'All alternate heading witnesses retained: ' + location)
        for value in model['variants']:
            matching = [variant for variant in variants
                        if [part.text for part in variant.find('p', 'passage-original')] == [value['original']['text']]]
            self.check(len(matching) == 1, 'Exact alternate heading original witness: ' + location)
            self.check([part.text for part in matching[0].find('p', 'passage-iast')]
                       == ([value['roman']['text']] if value['roman'] else []),
                       'Alternate heading retains its own Roman pair: ' + location)
        self.counts['psalmHeadings'] += 1
        if model['original']:
            self.counts['hebrewHeadingPairs'] += 1
            self.check(model['roman'] is not None, 'No orphaned original heading witness')
        if model['original'] and model['original'].get('variantKind') == 'qere':
            self.counts['headingQerePairs'] += 1

    def static_repairs(self):
        bible, quran = self.companions['bible'], self.companions['quran']
        self.check(len(quran['openings']) == 112 and '1' not in quran['openings'] and '9' not in quran['openings'],
                   'Exactly 112 unnumbered openings and no surah9 opening')
        for chapter, opening in quran['openings'].items():
            for slot in ['roman', 'english']:
                self.check(opening[slot]['text'] == self.model_reading('quran', '1/1')[slot]['text'], 'Opening source-backed reuse ' + chapter + '/' + slot)
        headings = self.heading_records()
        self.check(len(headings) == 138, 'All 138 frozen Psalm headings accounted')
        self.check(len(bible['headings']) == 63, '63 source-backed Hebrew heading pairs')
        self.check(sum(bool(value.get('variants')) for value in bible['headings'].values()) == 2, 'Two source-backed qere headings')
        self.check(all(any(row['source_key'] == key for row in headings) for key in bible['headings']), 'Hebrew headings match frozen English source keys')
        for key, word in [('ISA/53/5', 'mēʿăwōnōṯênû'), ('ECC/12/13', 'miṣəwōṯāyw')]:
            self.check(word in self.model_reading('bible', key)['roman']['text'], 'Consonantal waw restored: ' + key)
        for key in ['DAN/2/4', 'DAN/2/5']:
            value = self.model_reading('bible', key)
            self.check(value['original'].get('variantKind') == 'qere' and value['original']['pairedSourceId'] == value['roman']['sourceId'],
                       'Pointed qere selected with own Roman pair: ' + key)
            self.check(any(item['original']['sourceId'] == 'oshb-wlc' for item in value['variants']), 'Unchanged ketiv witness retained: ' + key)
        for key, fragment in [('MAT/6/13', 'βασιλεία'), ('MAT/5/44', 'εὐλογεῖτε'), ('JHN/5/3', 'ἐκδεχομένων')]:
            value = self.model_reading('bible', key)
            self.check(value['original']['sourceId'] == 'rp2018-byzantine' and fragment in value['original']['text'],
                       'WEB-family Greek witness contains omitted phrase: ' + key)
            self.check(any(item['original']['sourceId'] == 'sblgnt-2010' for item in value['variants']), 'Critical Greek witness retained: ' + key)
        greek = self.model_reading('bible', 'JHN/3/16')
        self.check(greek['roman']['text'].startswith('hoytōs') and not greek['roman']['text'].startswith('ohytōs'), 'Greek diphthong rough breathing fixed')
        lxx_sentinels = {'JDT/1/1': ('contains', 'ὃς ἐβασίλευσε Μήδων ἐν Ἐκβατάνοις'),
                         'JDT/1/2': ('starts', 'καὶ ᾠκοδόμησεν'),
                         'SIR/20/2': ('contains', 'καὶ ὁ ἀνθομολογούμενος ἀπὸ ἐλαττώσεως κωλυθήσεται'),
                         'SIR/39/1': ('starts', 'Πλὴν τοῦ ἐπιδόντος'),
                         'TOB/7/1': ('starts', 'καὶ ἦλθεν εἰς Ἐκβάτανα'),
                         'BAR/4/18': ('starts', 'Ὁ γὰρ ἐπαγαγὼν'),
                         'BAR/4/19': ('starts', 'Βαδίζετε τέκνα')}
        for key, (mode, fragment) in lxx_sentinels.items():
            text = self.model_reading('bible', key)['original']['text']
            self.check(text.startswith(fragment) if mode == 'starts' else fragment in text,
                       'Clause-aligned Septuagint sentinel: ' + key)
        if 'bible-witness-recovery.json' in bible['inputs']:
            recovery = json.loads((ROOT / 'corpus/works/bible/records/bible-witness-recovery.json').read_text())
            expected = {'2ES/7/' + str(verse) for verse in range(36, 106)} | {'NEH/7/68'}
            self.check(set(recovery['readings']) == expected, 'All 71 restored Latin references are explicitly mapped')
            for key in sorted(expected):
                value = self.model_reading('bible', key)
                self.check(value['original']['language'] == 'la' and value['roman']['language'] == 'la-Latn'
                           and value['original']['text'] == value['roman']['text'],
                           'Already-Roman Latin remains exact in both reading slots: ' + key)
            for key, fragments in {'2ES/7/36': ['Et apparebit lacus tormenti'],
                                   '2ES/7/98': ['Septimus ordo', 'gloriosi mercedem recipere.'],
                                   'NEH/7/68': ['Equi eorum, septingenti triginta sex', 'muli eorum, ducenti quadraginta quinque']}.items():
                self.check(all(fragment in self.model_reading('bible', key)['original']['text'] for fragment in fragments),
                           'Recovered Latin source clause sentinel: ' + key)
        self.check('God.”\nSelah.' in self.readings['bible'][('PSA', '3', '2')]['displayText'], 'Source-pause display newline separated')
        self.check('God.”Selah.' in self.readings['bible'][('PSA', '3', '2')]['text'], 'Stored Selah source body remains unchanged')
        for key, joined, separated in [('DEU/32/22', 'Sheol,devours', 'Sheol,\ndevours'),
                                       ('NUM/7/13', 'shekels,one silver bowl', 'shekels,\none silver bowl'),
                                       ('JOB/14/13', 'Sheol,that you', 'Sheol,\nthat you'),
                                       ('MAT/4/10', 'me,Satan', 'me, Satan'),
                                       ('MAT/5/18', 'letteror one', 'letter or one'),
                                       ('MAT/7/14', 'Hownarrow', 'How narrow')]:
            value = self.readings['bible'][tuple(key.split('/'))]
            self.check(joined in value['text'] and separated in value['displayText'], 'Source block joins repaired only in display: ' + key)
        revelation = self.readings['bible'][('REV', '1', '8')]['displayText']
        self.check('Omega,” says' in revelation and 'God, “who' in revelation,
                   'Inline notes preserve closing punctuation while separating next opening quote')
        lost = [key for key in self.catalogues['bible'] if not self.model_reading('bible', '/'.join(key))['original']]
        for key in lost:
            self.check('/'.join(key) in bible['coverage'].get('withheldMappings', {}) or self.readings['bible'][key]['state'] == 'omitted',
                       'Every unresolved original has explicit witness/omission reason: ' + '/'.join(key))
        self.suites.append('Static repair sentinels: 112 openings, 138 source headings/63 Hebrew pairs/2 qere titles, fixed waw/Greek breathing, selected pointed qere, Byzantine phrase witnesses, preserved ketiv/critical witnesses, display-only Selah newline, explicit lost-witness gaps')

    def raw_quran_sources(self):
        cache = ROOT / 'work/reading-layers/quran'
        roman = json.loads((cache / 'roman-en.json').read_text())
        source_strings = 0
        for chapter in roman:
            for verse in chapter['verses']:
                key = f'{chapter["id"]}/{verse["id"]}'
                self.check(self.model_reading('quran', key)['roman']['text'] == verse['transliteration'], 'Raw Roman source preservation: ' + key)
                source_strings += 1
        for filename, source_id, primary in [('english-saheeh.xml', 'quranenc-english-saheeh', True),
                                               ('english-rowwad.xml', 'quranenc-english-rowwad', False)]:
            for surah in ET.fromstring((cache / filename).read_bytes()).find('sura_list'):
                for verse in surah:
                    key = surah.attrib['number'] + '/' + verse.attrib['number']
                    model = self.model_reading('quran', key)
                    values = ([model['english']] if primary else model['interpretations'])
                    actual = [value['text'] for value in values if value['sourceId'] == source_id]
                    self.check(actual == [verse.find('translation').text], 'Raw English source preservation: ' + key + '/' + source_id)
                    source_strings += 1
                    notes = verse.find('footnotes').text
                    self.check([value['text'] for value in model['interpretations'] if value['sourceId'] == source_id + '-notes'] == ([notes] if notes else []),
                               'Raw translator-note preservation: ' + key + '/' + source_id)
                    source_strings += bool(notes)
        self.check(source_strings == 22537, 'All 22,537 existing Quran source strings verified')
        document = json.loads((ROOT / 'corpus/works/quran/records/quran-tafsir.json').read_text())
        covered, supplemental = set(), 0
        lock = json.loads((ROOT / 'corpus/works/quran/sources/quran-tafsir-sources.lock.json').read_text())
        for name, pinned in lock['inputs'].items():
            self.check(file_sha(cache / 'tafsir' / name) == pinned['sha256'], 'Pinned independent tafsir input checksum: ' + name)
        for group in document['groups']:
            raw = json.loads((cache / 'tafsir' / f'group-{group["id"]}.json').read_text())['tafsir']
            value = group['interpretation']
            self.check(value['sourceHtml'] == raw['text'], 'Raw tafsir HTML preservation: ' + group['id'])
            parsed = Document(raw['text'])
            self.check(''.join(value['text'].split()) == ''.join(parsed.root.text.split()), 'Every non-whitespace tafsir character retained: ' + group['id'])
            for path in group['paths']:
                key = '/'.join(path)
                self.check(key not in covered and tuple(path) in self.readings['quran'], 'Explicit unique tafsir reference: ' + key)
                covered.add(key)
                if ':'.join(path) not in raw['verses']:
                    lookup = json.loads((cache / 'tafsir' / f'reference-{int(path[0]):03d}-{int(path[1]):03d}.json').read_text())['tafsir']
                    self.check(lookup['text'] == raw['text'] and lookup['verses'] == raw['verses'], 'Individual source lookup for long-group mapping: ' + key)
                    supplemental += 1
        self.check(len(covered) == 6236 and supplemental == 284, 'Complete 6,236 ayah tafsir mappings, including 284 API-cap supplements')
        self.suites.append('Independent raw Quran XML/JSON and pinned tafsir comparison: all 22,537 existing source strings; all 1,952 HTML bodies and 6,236 group mappings including 284 individual long-group lookups')

    def raw_web_recovery_sources(self):
        path = ROOT / 'corpus/works/bible/records/bible-web-recovery.json'
        if not path.exists():
            return
        document = json.loads(path.read_text())
        cache = ROOT / 'work/reading-layers/bible-web-recovery'
        lock = json.loads((ROOT / 'corpus/works/bible/sources/bible-web-recovery.lock.json').read_text())
        for source in lock['sources']:
            self.check(file_sha(cache / source['file']) == source['sha256'], 'Pinned current WEB input: ' + source['file'])
        # Independent streaming Expat projection, separate from the artifact
        # generator's ElementTree traversal and flat USFM marker parser.
        state = {'target': False, 'depth': 0, 'noteDepth': 0, 'chapter': None,
                 'reference': None, 'body': [], 'notes': [], 'noteBody': []}
        bodies, notes = {}, {}

        def normalized(parts):
            return ' '.join(''.join(parts).split())

        def flush():
            if state['reference']:
                key = state['reference']
                self.check(key not in bodies, 'Unique raw current WEB verse: ' + key)
                bodies[key] = normalized(state['body'])
                notes[key] = state['notes']
            state.update(reference=None, body=[], notes=[])

        def start(name, attrs):
            state['depth'] += 1
            if name == 'book':
                state['target'] = attrs.get('id') == '2ES'
            if not state['target'] or state['noteDepth']:
                return
            if name == 'c':
                flush()
                state['chapter'] = attrs['id']
            elif name == 'v':
                flush()
                state['reference'] = '2ES/' + state['chapter'] + '/' + attrs['id']
            elif name == 've':
                flush()
            elif name in ('f', 'x') and state['reference']:
                state.update(noteDepth=state['depth'], noteBody=[], noteKind='footnote' if name == 'f' else 'cross-reference',
                             noteAttributes=attrs)

        def end(name):
            if state['target'] and state['noteDepth'] == state['depth']:
                state['notes'].append({'kind': state['noteKind'], 'text': normalized(state['noteBody']),
                                       'attributes': state['noteAttributes']})
                state['noteDepth'] = 0
            if name == 'book' and state['target']:
                flush()
                state['target'] = False
            state['depth'] -= 1

        def characters(value):
            if state['target'] and state['reference']:
                state['noteBody' if state['noteDepth'] else 'body'].append(value)

        parser = expat.ParserCreate()
        parser.StartElementHandler, parser.EndElementHandler, parser.CharacterDataHandler = start, end, characters
        with zipfile.ZipFile(cache / 'eng-web_usfx.zip') as archive:
            parser.Parse(archive.read('eng-web_usfx.xml'), True)
        self.check(set(bodies) == set(document['readings']) and len(bodies) == 944, 'All 944 current WEB 2 Esdras source references')
        for key, text in bodies.items():
            value = document['readings'][key]['english']
            self.check(value['text'] == text and value['priority'] == 'preferred', 'Raw current WEB exact English: ' + key)
            self.check([{field: note[field] for field in ('kind', 'text', 'attributes')} for note in value['sourceNotes']] == notes[key],
                       'All current WEB source notes retained separately: ' + key)
            self.check(value['sourceReferences'] == [key] and value['sourceId'] == 'web-classic-2020-2es-current',
                       'Exact separately attributed current WEB reference: ' + key)
        self.check(sum(note['kind'] == 'footnote' for entries in notes.values() for note in entries) == 90
                   and sum(note['kind'] == 'cross-reference' for entries in notes.values() for note in entries) == 1,
                   'All 90 current WEB footnotes and one cross-reference preserved')
        repaired = 'The pit of torment will appear, and near it will be the place of rest. The furnace of hell will be shown, and near it the paradise of delight.'
        self.check(bodies['2ES/7/36'] == repaired, 'Complete official 2 Esdras 7:36 source body')
        html = Document((cache / '2ES07.htm').read_text(encoding='utf-8-sig'))
        self.check('The furnace of hell' in ' '.join(html.root.text.split()), 'Independent official HTML retains the missing English phrase')
        self.suites.append('Independent streaming raw official WEB USFX verification: 944 current 2 Esdras English bodies, exact references, all 90 footnotes/one cross-reference, pinned official sources and complete 7:36 hell clause confirmed in HTML')

    def card(self, work, card, key):
        core = self.readings[work][key]
        nodes = card.find('p', 'reader-text')
        if core['state'] == 'omitted':
            self.check(not nodes and 'omitted' in card.text, 'Explicit omitted chapter verse')
        else:
            self.check(len(nodes) == 1 and nodes[0].text == core['text'], 'Exact complete source text in chapter/search card: ' + href(work, key))
        links = card.find('a', 'reader-verse-link')
        self.check(len(links) == 1 and links[0].attrs['href'] == href(work, key), 'Explicit verse detail link: ' + href(work, key))
        english = self.companions[work]['readings'].get('/'.join(key), {}).get('english')
        previews = [node for preview in card.find('div', 'reader-english-preview') for node in preview.find('p')]
        self.check([node.text for node in previews] == ([english['text']] if english else []), 'Exact English preview: ' + href(work, key))
        if previews:
            self.check(previews[0].attrs.get('lang') == 'en' and previews[0].attrs.get('dir') == 'ltr', 'English preview language/direction')

    def searches(self):
        work = 'quran'
        for query, complete in [('Solomon', True), ('Allāh', False)]:
            expected = []
            for key in self.catalogues[work]:
                companion = self.companions[work]['readings']['/'.join(key)]
                texts = [self.readings[work][key]['text'], *(value['text'] for value in [companion.get('original'), companion.get('roman'), companion.get('english'), *companion.get('interpretations', [])] if value)]
                if any(query in text for text in texts):
                    expected.append(key)
            self.check(len(expected) > 20, 'English search fixture exercises pagination: ' + query)
            location, offset, pages, seen = href(work) + '?' + urlencode({'q': query}), 0, 0, set()
            all_keys = []
            while location:
                self.check(location not in seen, 'No search pagination cycle')
                seen.add(location)
                main = self.get(location)
                cards = main.find('article', 'reader-passage')
                self.check(all('data-reference' in card.attrs for card in cards), 'English query yields canonical verses only')
                keys = [tuple(json.loads(card.attrs['data-reference'])) for card in cards]
                self.check(keys == expected[offset:offset + len(keys)] and len(keys) > 0, 'Exact deduplicated English search references: ' + location)
                for card, key in zip(cards, keys):
                    self.card(work, card, key)
                all_keys.extend(keys)
                offset += len(keys)
                pages += 1
                location = self.more(main)
                if not complete and pages == 3:
                    break
                self.check(pages < 100, 'Bounded search pagination')
            self.check(len(all_keys) == len(set(all_keys)), 'No duplicate search verses across pages: ' + query)
            if complete:
                self.check(offset == len(expected), 'All English search matches reconstructed: ' + query)
            self.counts['searchReadings'] += len(all_keys)
        self.suites.append('English Quran source/translation/note search; deduplicated source-order verses across pagination; complete Solomon search')

    def source_records(self):
        for work, records in self.records.items():
            selected = [next(iter(records.values())), list(records.values())[-1]]
            if work == 'bible':
                selected += [records[part['id']] for part in self.readings[work][('GEN', '1', '1')]['parts']]
                selected += self.readings[work][('GEN', '1', '1')]['notes']
            if work == 'quran':
                selected += [next(record for record in records.values() if record['source_key'] == '2:basmala')]
            for record in selected:
                main = self.get(href(work, ['source', record['id']]))
                nodes = main.find('p', 'reader-text')
                self.check(len(nodes) == 1 and nodes[0].text == record['text'], 'Raw source unit unchanged: ' + record['id'])
                self.check(record['text_checksum'] in main.text, 'Raw source checksum unchanged: ' + record['id'])
                self.rights(work, main)
                self.counts['sourceRecords'] += 1
        self.suites.append('raw source unit boundary/inline-fragment/note/basmala pages retain exact stored text and checksums')

    def gita(self):
        main = self.get('/gita/1/1')
        verse = json.loads((ROOT / 'corpus/works/gita/records/root.json').read_text())['verses'][0]
        article = main.find('article', 'detail-verse')
        self.check(len(article) == 1, 'Existing Gita detail retained')
        for tag, cls, key in [('p', 'detail-devanagari', 'devanagari'), ('p', 'detail-iast', 'iast'), ('blockquote', None, 'english')]:
            nodes = article[0].find(tag, cls)
            self.check(len(nodes) == 1 and nodes[0].text == verse['representations'][key], 'Existing Gita exact ' + key)
        self.check('/gita/1/2' in main.links and verse['checksum'] in main.text, 'Existing Gita next reference/source digest')
        self.suites.append('Gita 1.1 bundled original/IAST/English exact continuity; local-only commentary binding required')
        main = self.get('/gita/1')
        self.check(len(main.find('header', 'chapter-header')) == 1, 'Gita chapter heading retained')
        grids = main.find('div', 'chapter-passages')
        self.check(len(grids) == 1 and 'passage-list' in grids[0].attrs.get('class', '').split(), 'Gita chapter shares the same grid classes')
        cards = grids[0].find('article', 'passage-card')
        verses = [verse for verse in json.loads((ROOT / 'corpus/works/gita/records/root.json').read_text())['verses'] if verse['chapter'] == 1]
        self.check(len(cards) == len(verses) == 47, 'All Gita chapter 1 cards retained')
        for card, verse in zip(cards, verses):
            for cls, slot in [('passage-devanagari', 'devanagari'), ('passage-iast', 'iast'), ('passage-english', 'english')]:
                self.check(card.find('p', cls)[0].text == verse['representations'][slot], 'Exact existing Gita chapter ' + slot)
            self.check('/gita/1/' + str(verse['verse']) in card.links, 'Existing Gita card verse link')
        self.counts['gitaChapterReadings'] = len(cards)
        self.suites.append('all 47 Gita chapter 1 cards retain exact Sanskrit/IAST/English and share the chapter header/grid styles')

    def run(self):
        self.sources()
        self.static_repairs()
        self.raw_quran_sources()
        self.raw_web_recovery_sources()
        if self.args.static_only:
            return
        for work, paths in {
            'quran': ['1/1', '1/2', '2/1', '2/255', '2/282', '9/1', '27/30', '114/6'],
            'bible': ['GEN/1/1', 'PSA/3/1', 'PSA/119/1', 'MAL/4/1', 'MAT/1/1', 'JHN/1/1', 'TOB/1/1', 'SIR/1/1',
                      'ISA/53/5', 'ECC/12/13', 'DAN/2/4', 'DAN/2/5', 'DAN/7/1', 'JHN/3/16', 'MAT/6/13', 'MAT/5/44', 'JHN/5/3',
                      'PSA/3/2', 'PSA/39/1', 'PSA/77/1', 'NEH/7/68', '2ES/7/36', '2ES/7/98', '2ES/7/104',
                      'JDT/1/1', 'JDT/1/2', 'SIR/20/2', 'SIR/20/3', 'SIR/39/1', 'TOB/7/1', 'BAR/4/18', 'BAR/4/19',
                      'DEU/32/22', 'NUM/7/13', 'JOB/14/13', 'MAT/4/10', 'MAT/5/18', 'MAT/7/14', 'REV/1/8',
                      'ACT/19/40', 'ACT/19/41', 'SIR/11/15-16', 'SIR/11/15', 'SIR/11/16'],
        }.items():
            for path in paths:
                self.detail(work, path.split('/'))
        recovery_path = ROOT / 'corpus/works/bible/records/bible-web-recovery.json'
        if recovery_path.exists():
            recovery = json.loads(recovery_path.read_text())
            for key, reading in recovery['readings'].items():
                if reading['english']['sourceNotes']:
                    self.detail('bible', key.split('/'))
            self.check(self.counts['editionNotes'] == 91, 'All 91 newly retained WEB edition notes verified on detail and comparison pages')
        self.suites.append('Bible/Quran verse details: exact selected original/Roman/English, retained frozen WEB translations and alternative witness pairs, range commentary bodies/labels, all 91 new edition notes in main/comparison readings, source notes, rights/review, ordering, direction, evidence and adjacent references; accurate Aramaic/Latin labels, corrected LXX clauses, explicit omission gaps and joined-verse aliases')
        psalms = sorted({key[:2] for key in (row['path'] for row in self.heading_records())}, key=lambda parts: int(parts[1]))
        for work, paths in {'quran': [str(chapter) for chapter in range(1, 115)],
                            'bible': ['GEN/1', 'ACT/19', 'TOB/1', 'SIR/11', 'ISA/53', 'MAT/6', 'JHN/5', 'NEH/7',
                                      *['2ES/' + str(chapter) for chapter in range(1, 17)],
                                      'JDT/1', 'SIR/20', 'SIR/39', 'TOB/7', 'BAR/4', 'DEU/32', 'NUM/7', 'JOB/14', 'MAT/4', 'MAT/5', 'MAT/7', 'REV/1',
                                      *['/'.join(path) for path in psalms]]}.items():
            for path in paths:
                self.chapter(work, path.split('/'), complete=work == 'bible' and (path.startswith(('PSA/', '2ES/')) or path == 'NEH/7')
                             or (work, path) == ('quran', '2'))
        self.check(self.counts['layeredBasmalas'] == 112, 'All 112 chapter openings verified through HTTP')
        self.check(self.counts['psalmHeadings'] == 138, 'All 138 Psalm headings verified through HTTP pagination')
        self.check(self.counts['hebrewHeadingPairs'] == 63 and self.counts['headingQerePairs'] == 2,
                   'All Hebrew heading and qere pairs verified through HTTP')
        self.suites.append('All 114 Quran chapter starts and 112 complete unnumbered openings; all 138 Psalm headings in correct chapter order/pagination with 63 Hebrew/2 qere pairs; source-exact chapter cards and rights, near-header displayed ranges/continuation, complete Quran2/Psalm119 pagination and combined-reference deduplication')
        self.searches()
        self.source_records()
        self.gita()
        for page in ['/', '/texts', '/sources', '/data']:
            main = self.get(page)
            self.check(all(not any(link == '/' + work or link.startswith('/' + work + '/') for link in main.links)
                           for work in ['hebrew-bible', 'ashtavakragita', 'iliad', 'aeneid']), 'Removed works absent from website discovery: ' + page)
        for work in ['hebrew-bible', 'ashtavakragita', 'iliad', 'aeneid']:
            self.get(href(work), 404)
            self.get(href(work, ['1', '1']), 404)
            self.get(href(work, ['edition']), 404)
            if work == 'hebrew-bible':
                self.get(href(work, ['Ruth', '1']), 404)
                self.get(href(work, ['Ruth', '1', '1']), 404)
            self.get(href(work, ['source', 'removed-source-unit']), 404)
        self.suites.append('Removed standalone works and hidden classical epics absent from website discovery and reading/source routes; retained Bible/Quran frozen storage artifacts verified')

    def report(self, failure=None):
        implementation = ['components/layered-verse.tsx', 'components/text-reader.tsx', 'components/text-passage-card.tsx', 'components/reading-sources.tsx', 'app/lib/reading-layers.ts', 'app/lib/text-navigation.ts',
                          'app/lib/reading-assembler.ts', 'app/lib/verse-layers.ts', 'app/lib/text-catalog.ts',
                          'app/[text]/[...reference]/page.tsx', 'app/globals.css',
                          'scripts/import/prepare.py', 'scripts/import/import-local.py', 'components/reading-context.tsx', 'app/lib/reading-groups.ts']
        inputs = ['corpus/catalogs/releases/expanded-public.json', 'corpus/catalogs/reader-navigation.json',
                  'corpus/catalogs/reading-layers.json', 'corpus/works/gita/records/root.json',
                  *[name for name in ['corpus/works/quran/sources/quran-tafsir-sources.lock.json',
                                      'corpus/works/bible/sources/bible-web-recovery.lock.json'] if (ROOT / name).exists()],
                  *['corpus/works/' + name.split('-')[0].split('.')[0] + '/records/' + name for names in FILES.values() for name in names if (ROOT / 'corpus/works' / name.split('-')[0].split('.')[0] / 'records' / name).exists()]]
        return {'status': 'failed' if failure else 'passed', 'verifiedAt': datetime.now(timezone.utc).isoformat(),
                'method': ('Offline merged companion/source verification only; HTTP intentionally skipped' if self.args.static_only else
                           'Loopback read-only HTTP SSR DOM parsing without scripts/browser; independent merged companion model, pinned raw Quran/tafsir inputs and frozen SQLite Unicode/source slices'),
                'limits': 'No browser layout/hydration test, source pronunciation/theological certification, remote database access, production check or deployment. Companion generation/source mapping requires its independent pinned-source audit. Gita HTTP may read only local emulated D1.',
                'baseUrl': self.base, 'release': self.release['id'], 'manifest': self.manifest['id'],
                'assertions': self.checks, 'requests': len(self.requests), 'counts': self.counts,
                'elapsedSeconds': round(time.monotonic() - self.started, 2), 'suites': self.suites,
                'implementationSha256': {file: sha((ROOT / file).read_bytes()) for file in implementation},
                'inputSha256': {**{file: file_sha(ROOT / file) for file in inputs}, 'frozenSQLite': file_sha(self.args.database), 'verifier': file_sha(Path(__file__))},
                **({'failure': str(failure)} if failure else {}), 'http': self.requests}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base-url', default='http://localhost:5175')
    parser.add_argument('--database', type=Path, default=ROOT / 'work/corpus-postgres/expanded/union.sqlite')
    parser.add_argument('--output', type=Path, default=ROOT / 'research/corpus-model/layered-reader-pages.json')
    parser.add_argument('--static-only', action='store_true', help='Validate merged artifacts and repair sentinels without HTTP')
    args = parser.parse_args()
    audit = Audit(args)
    failure = None
    try:
        audit.run()
    except Exception as error:
        failure = error
    finally:
        audit.db.close()
    report = audit.report(failure)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({key: report[key] for key in ['status', 'assertions', 'requests', 'counts', 'elapsedSeconds']}))
    if failure:
        print(str(failure), file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
