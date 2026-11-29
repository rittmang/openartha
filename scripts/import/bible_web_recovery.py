#!/usr/bin/env python3
"""Separately import official current WEB Classic 2 Esdras, preserving frozen WEB.

The whole 944-reference book is a preferred English companion, not a hybrid
sentence patch. Every body must agree across independently parsed official
USFX and USFM exports. No database is read-write or mutated here.
"""
import argparse
import collections
import concurrent.futures
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import urllib.request
import xml.etree.ElementTree as ET
import zipfile

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / 'work/reading-layers/bible-web-recovery'
LOCK = (ROOT / 'corpus/works/bible/sources/bible-web-recovery.lock.json')
OUT = ROOT / 'corpus/works/bible/records/bible-web-recovery.json'
REPORT = ROOT / 'research/corpus-model/bible-web-recovery-verification.json'
SOURCE_ID = 'web-classic-2020-2es-current'


def check(value, message):
    if not value:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def lock():
    return json.loads(LOCK.read_text())


def acquire():
    def one(source):
        path = CACHE / source['file']
        raw = path.read_bytes() if path.exists() else urllib.request.urlopen(
            urllib.request.Request(source['url'], headers={'User-Agent': 'Mozilla/5.0 (OpenArtha pinned-source acquisition)'}), timeout=90).read()
        check(sha(raw) == source['sha256'], 'Pinned WEB source changed: ' + source['file'])
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
        return source['file']
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        return list(pool.map(one, lock()['sources']))


def normalize(text):
    return ' '.join(text.split())


def usfx_book():
    with zipfile.ZipFile(CACHE / 'eng-web_usfx.zip') as archive:
        raw = archive.read('eng-web_usfx.xml')
        rights = archive.read('copr.htm').decode('utf-8-sig')
        check('2020 stable text edition' in rights and 'Public Domain' in rights, 'WEB edition/rights notice differs')
        check('13 Nov 2026 from source files dated 13 Nov 2026' in rights, 'WEB export/source date differs')
        root = ET.fromstring(raw)
    book = next(b for b in root.findall('book') if b.attrib['id'] == '2ES')
    tags = collections.Counter(n.tag for n in book.iter())
    check(set(tags) == {'book', 'id', 'h', 'toc', 'p', 'c', 'v', 've', 'f', 'fr', 'ft', 'fqa', 'ref', 'bk', 'x', 'xo', 'xt'}, 'Unexpected current WEB 2ES markup')
    check(tags['v'] == 944 and tags['f'] == 90 and tags['x'] == 1, 'Current WEB 2ES source inventory differs')
    values, notes = {}, {}
    chapter, active, pieces, current_notes = None, None, [], []

    def flush():
        nonlocal active, pieces, current_notes
        if active:
            check(active not in values, 'Duplicate WEB USFX verse: ' + active)
            values[active] = normalize(''.join(pieces))
            notes[active] = current_notes
        active, pieces, current_notes = None, [], []

    def walk(node):
        nonlocal chapter, active
        if node.tag == 'c':
            flush()
            chapter = node.attrib['id']
            return
        if node.tag == 'v':
            flush()
            active = '2ES/' + chapter + '/' + node.attrib['id']
            return
        if node.tag == 've':
            flush()
            return
        if node.tag in {'f', 'x'}:
            if active:
                current_notes.append({'kind': 'footnote' if node.tag == 'f' else 'cross-reference',
                    'text': normalize(''.join(node.itertext())),
                    'attributes': dict(node.attrib), 'sourceMarkup': ET.tostring(node, encoding='unicode').split('</' + node.tag + '>')[0] + '</' + node.tag + '>'})
            return
        if active and node.text:
            pieces.append(node.text)
        for child in node:
            walk(child)
            if active and child.tail:
                pieces.append(child.tail)

    walk(book)
    flush()
    return values, notes, dict(tags)


def usfm_book():
    """Independent flat marker parser; no USFX projection code or XML traversal.

    Remove complete footnote/cross-reference spans, then book formatting markers.
    The 2ES source vocabulary is explicitly constrained before projecting text.
    """
    with zipfile.ZipFile(CACHE / 'eng-web_usfm.zip') as archive:
        filename = next(name for name in archive.namelist() if re.fullmatch(r'\d+-2ESeng-web\.usfm', name))
        raw = archive.read(filename).decode('utf-8-sig')
    markers = collections.Counter(re.findall(r'\\(\+?\w+\*?)', raw))
    check(set(markers) == {'id', 'h', 'toc1', 'toc2', 'toc3', 'mt1', 'ip', 'c', 'p', 'v', 'f', 'fr', 'ft', 'fqa', 'f*', 'x', 'xo', 'xt', 'x*', 'bk', 'bk*'}, 'Unexpected current WEB 2ES USFM markers')
    check(markers['v'] == 944 and markers['f'] == markers['f*'] == 90 and markers['x'] == markers['x*'] == 1, 'WEB USFM source inventory differs')
    body = re.sub(r'\\f\s.*?\\f\*|\\x\s.*?\\x\*', '', raw, flags=re.S)
    values = {}
    chapters = re.split(r'\\c\s+(\d+)\s*', body)[1:]
    for chapter, content in zip(chapters[::2], chapters[1::2]):
        verses = re.split(r'\\v\s+(\d+)\s*', content)[1:]
        for verse, text in zip(verses[::2], verses[1::2]):
            # Paragraph markers and balanced bk formatting do not carry body
            # words. Their text and punctuation are retained, in source order.
            text = re.sub(r'\\p\s*|\\bk\*\s*|\\bk\s+', '', text)
            check('\\' not in text, 'Unprocessed WEB USFM body marker')
            key = '2ES/' + chapter + '/' + verse
            check(key not in values, 'Duplicate WEB USFM verse: ' + key)
            values[key] = normalize(text)
    return values, dict(markers)


def frozen_web():
    spec = importlib.util.spec_from_file_location('reading_bible', Path(__file__).with_name('bible.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return {k: v for k, v in module.frozen_readings('bible', 'bible-web').items() if k.startswith('2ES/')}


def generate():
    for source in lock()['sources']:
        check(sha((CACHE / source['file']).read_bytes()) == source['sha256'], 'Pinned WEB input differs: ' + source['file'])
    xml, notes, xml_tags = usfx_book()
    usfm, usfm_markers = usfm_book()
    old = frozen_web()
    check(set(xml) == set(usfm) == set(old) and len(xml) == 944, 'Current/frozen WEB 2ES canonical target inventories differ')
    mismatches = [key for key in xml if xml[key] != usfm[key]]
    check(not mismatches, 'Independent USFX/USFM body disagreement: ' + ', '.join(mismatches))
    check(all(xml.values()) and all(not v['omitted'] for v in old.values()), 'Unexpected current/frozen 2ES omission')
    check('The furnace of hell' in xml['2ES/7/36'], 'Known complete English source correction missing')
    check('furnace of hell' not in old['2ES/7/36']['text'], 'Frozen source defect differs from reviewed evidence')
    source = {'id': SOURCE_ID, 'kind': 'translation', 'language': 'en',
        'title': 'World English Bible Classic — current 2 Esdras (2020 stable edition)',
        'author': 'World English Bible contributors; eBible.org', 'url': 'https://ebible.org/eng-web/2ES01.htm',
        'rights': 'Public Domain. World English Bible name is an eBible.org trademark; text is used unchanged as this explicitly identified source edition.',
        'rightsUrl': 'https://ebible.org/eng-web/copyright.htm',
        'sha256': next(s['sha256'] for s in lock()['sources'] if s['file'] == 'eng-web_usfx.zip'),
        'review': 'All 944 source verse bodies independently parsed from official USFX and USFM agree exactly modulo declared source whitespace normalization; canonical target inventory agrees with frozen WEB.',
        'notices': ['Official World English Bible Classic, 2020 stable text edition. Source files and generated export dated 13 November 2026; acquired 15 November 2026, SHA-256 pinned.',
            'The complete 2 Esdras book is supplied as a separate English companion, preserving the older frozen WEB edition and its notes. No sentence is synthesized by mixing editions or translating a footnote into missing text.',
            'The older pinned WEB export has a genuine incomplete source body at 2 Esdras 7:36, reading furnace of [footnote Latin Gehenna] shall be showed. This official complete edition reads The furnace of hell ... will be shown.',
            'Source body words, order and punctuation remain unchanged; XML/USFM formatting and layout whitespace are projected to single word separators. All 90 footnotes and one cross-reference are retained separately in per-reading sourceNotes metadata and pinned source archives.',
            'This newer official WEB edition also contains wording and style corrections throughout 2 Esdras. It is labelled separately and does not silently replace the stored frozen source.']}
    readings = {}
    for key, text in xml.items():
        note = ('Official WEB Classic 2020 stable edition, source/export dated 13 November 2026. '
            'A complete separately attributed English companion for 2 Esdras; the older frozen WEB translation remains retained for comparison. '
            'All verse-body words and punctuation match both official USFX and USFM exports; source footnotes remain separate.')
        readings[key] = {'english': {'text': text, 'sourceId': SOURCE_ID, 'language': 'en', 'priority': 'preferred',
            'alignment': 'source-reference', 'sourceReferences': [key], 'sourceNotes': notes[key],
            'sourceRanges': [{'reference': key, 'start': 0, 'end': len(text), 'sourceTextSha256': sha(text.encode())}],
            'sourceEdition': 'World English Bible Classic, 2020 stable text, eBible.org export 2026-11-13'},
            'interpretations': [], 'note': note}
    coverage = {'preferredEnglishReferences': len(readings), 'book': '2ES', 'chapters': 16,
        'currentUsfxUsfmExactBodyAgreement': len(mismatches) == 0, 'newFootnotesRetained': sum(n['kind'] == 'footnote' for ns in notes.values() for n in ns),
        'newCrossReferencesRetained': sum(n['kind'] == 'cross-reference' for ns in notes.values() for n in ns),
        'changedVersusFrozenBodies': sum(xml[k] != normalize(old[k]['text']) for k in xml),
        'frozenSourceMutated': False, 'databaseWrites': False}
    OUT.write_text(json.dumps({'schemaVersion': 1, 'work': 'bible', 'sources': [source], 'readings': readings, 'coverage': coverage}, ensure_ascii=False, separators=(',', ':')) + '\n')
    REPORT.write_text(json.dumps({'schemaVersion': 1, 'status': 'passed', 'coverage': coverage,
        'artifactSha256': sha(OUT.read_bytes()), 'sourceLockSha256': sha(LOCK.read_bytes()),
        'sourceInputs': lock()['sources'], 'sourceUsfxTags': xml_tags, 'sourceUsfmMarkers': usfm_markers,
        'knownSourceDefect': {'reference': '2ES/7/36', 'frozenBody': old['2ES/7/36']['text'], 'currentBody': xml['2ES/7/36'],
            'finding': 'The older frozen XML places Gehenna only in a footnote and has no body noun after furnace of. Current official USFX, USFM and HTML independently contain furnace of hell.'}}, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(coverage, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['acquire', 'generate'])
    if parser.parse_args().command == 'acquire':
        print(json.dumps({'acquired': acquire()}))
    else:
        generate()
