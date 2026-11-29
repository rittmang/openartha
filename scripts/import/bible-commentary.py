#!/usr/bin/env python3
"""Pinned public-domain MHCC: one source passage, many explicit verse relations.

The SWORD KJV index supplies the verse references. Every book/chapter header is
checked against its OSIS ID before use. This is historical Protestant commentary
on the 66-book canon, not commentary on WEB's eighteen additional books.
"""
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import struct
import sys
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET
import zipfile
import zlib

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / 'work/reading-layers/commentary'
URL = 'https://www.crosswire.org/ftpmirror/pub/sword/packages/rawzip/MHCC.zip'
SHA = '5599108faf01753864d51136a87f120d022e70867cc9df70206a0af3c3a5ef7d'
CCEL_URL = 'https://ccel.org/ccel/h/henry/mhcc/cache/mhcc.txt'
CCEL_SHA = '7af7f0feef2a8522263d48825a170125f4c421d14250212d83db6aef6d4f5269'
BOOKS = 'GEN EXO LEV NUM DEU JOS JDG RUT 1SA 2SA 1KI 2KI 1CH 2CH EZR NEH EST JOB PSA PRO ECC SNG ISA JER LAM EZK DAN HOS JOL AMO OBA JON MIC NAM HAB ZEP HAG ZEC MAL MAT MRK LUK JHN ACT ROM 1CO 2CO GAL EPH PHP COL 1TH 2TH 1TI 2TI TIT PHM HEB JAS 1PE 2PE 1JN 2JN 3JN JUD REV'.split()
OSIS = 'Gen Exod Lev Num Deut Josh Judg Ruth 1Sam 2Sam 1Kgs 2Kgs 1Chr 2Chr Ezra Neh Esth Job Ps Prov Eccl Song Isa Jer Lam Ezek Dan Hos Joel Amos Obad Jonah Mic Nah Hab Zeph Hag Zech Mal Matt Mark Luke John Acts Rom 1Cor 2Cor Gal Eph Phil Col 1Thess 2Thess 1Tim 2Tim Titus Phlm Heb Jas 1Pet 2Pet 1John 2John 3John Jude Rev'.split()


def sha(value):
    return hashlib.sha256(value.encode() if isinstance(value, str) else value).hexdigest()


def text_projection(raw):
    root = ET.fromstring('<root>' + raw + '</root>')
    pieces = []
    def walk(node):
        if node is not root and node.tag in ('div', 'title', 'p', 'chapter', 'hi'):
            if node.tag != 'hi' or node.attrib.get('type') == 'bold':
                pieces.append('\n\n')
        if node.text:
            pieces.append(node.text)
        for child in node:
            walk(child)
            if child.tail:
                pieces.append(child.tail)
    walk(root)
    # Markup-only milestones become paragraph boundaries; textual spelling and
    # punctuation stay intact. SWORD's markup and hashes remain in metadata.
    value = '\n\n'.join(re.sub(r'\s+', ' ', part).strip() for part in ''.join(pieces).split('\n\n') if part.strip())
    assert value and '\0' not in value
    # Independent source-tree traversal proves that paragraph insertion and
    # declared whitespace normalization never discard or reorder textual nodes.
    assert ''.join(value.split()) == ''.join(''.join(root.itertext()).split()), 'Commentary XML text was changed'
    return value


def main():
    CACHE.mkdir(parents=True, exist_ok=True)
    for name, url, digest in [('mhcc.zip', URL, SHA), ('mhcc.txt', CCEL_URL, CCEL_SHA)]:
        path = CACHE / name
        if not path.exists():
            path.write_bytes(urlopen(Request(url, headers={'User-Agent': 'OpenArtha-source-verification'}), timeout=45).read())
        assert sha(path.read_bytes()) == digest, 'Changed commentary input: ' + name
    archive = zipfile.ZipFile(CACHE / 'mhcc.zip')
    conf = archive.read('mods.d/mhcc.conf').decode()
    assert 'DistributionLicense=Public Domain' in conf and 'Version=2.0' in conf
    assert 'Rights: Public Domain' in (CACHE / 'mhcc.txt').read_text()
    kjv_path = ROOT / 'work/reading-layers/bible/KJV.json'
    lock = json.loads((ROOT / 'corpus/works/bible/sources/bible-sources.lock.json').read_text())
    assert sha(kjv_path.read_bytes()) == next(x['sha256'] for x in lock['sources'] if x['file'] == 'KJV.json')
    books = json.loads(kjv_path.read_text())['books']
    db = sqlite3.connect((ROOT / 'work/corpus-postgres/expanded/union.sqlite').resolve().as_uri() + '?mode=ro', uri=True)
    web = {tuple(json.loads(path)) for path, in db.execute("SELECT path_json FROM reference_entries WHERE work_id='bible' AND system='bible-web'")}
    grouped, header_checks, indexed = {}, 0, 0
    base = 'modules/comments/zcom/mhcc/'
    for testament, indices in [('ot', range(39)), ('nt', range(39, 66))]:
        index = archive.read(base + testament + '.bzv')
        block_index = archive.read(base + testament + '.bzs')
        compressed = archive.read(base + testament + '.bzz')
        assert len(index) % 10 == 0 and len(block_index) % 12 == 0
        blocks = []
        for offset in range(0, len(block_index), 12):
            start, size, plain_size = struct.unpack('<III', block_index[offset:offset + 12])
            plain = zlib.decompress(compressed[start:start + size])
            assert len(plain) == plain_size
            blocks.append(plain)

        def entry(ordinal):
            block, start, length = struct.unpack('<IIH', index[ordinal * 10:(ordinal + 1) * 10])
            assert block < len(blocks) and start + length <= len(blocks[block])
            return (testament, block, start, length), blocks[block][start:start + length].decode()

        ordinal = 2  # SWORD module and testament introduction positions.
        for book_index in indices:
            book, code, osis = books[book_index], BOOKS[book_index], OSIS[book_index]
            _, heading = entry(ordinal)
            assert f'osisID="{osis}"' in heading, ('Book index mismatch', code, ordinal)
            header_checks += 1
            ordinal += 1
            for chapter in book['chapters']:
                number = str(chapter['chapter'])
                _, heading = entry(ordinal)
                assert f'osisID="{osis}.{number}"' in heading, ('Chapter index mismatch', code, number, ordinal)
                header_checks += 1
                ordinal += 1
                for expected, verse in enumerate(chapter['verses'], 1):
                    assert verse['verse'] == expected
                    identity, raw = entry(ordinal)
                    ordinal += 1
                    indexed += 1
                    if not raw:
                        continue
                    group = grouped.setdefault(identity, {'raw': raw, 'sourcePaths': []})
                    assert group['raw'] == raw
                    group['sourcePaths'].append([code, number, str(expected)])
        assert ordinal * 10 == len(index), ('Unconsumed SWORD verse positions', testament, ordinal, len(index))
    assert header_checks == 66 + 1189 and indexed == 31102
    groups, covered = [], set()
    by_chapter = {}
    for value in grouped.values():
        key = tuple(value['sourcePaths'][0][:2])
        by_chapter.setdefault(key, []).append(value)
    chapter_paths = {(code, str(chapter['chapter'])): [[code, str(chapter['chapter']), str(v['verse'])] for v in chapter['verses']]
                     for code, book in zip(BOOKS, books) for chapter in book['chapters']}
    chapter_overviews, explicit_headers = 0, 0
    index_header_discrepancies = []
    for identity, value in grouped.items():
        index_paths = value['sourcePaths']
        source_paths = index_paths
        assert len({tuple(path[:2]) for path in source_paths}) == 1, 'Unexpected cross-chapter source range'
        chapter_key = tuple(source_paths[0][:2])
        tree = ET.fromstring('<root>' + value['raw'] + '</root>')
        verse_headers = [re.fullmatch(r'Verses? (\d+)(?:-(\d+))?', ''.join(node.itertext()).strip())
                         for node in tree.iter('hi') if node.attrib.get('type') == 'bold']
        verse_headers = [match for match in verse_headers if match]
        assert len(verse_headers) <= 1, 'Ambiguous commentary verse-range headings'
        if verse_headers:
            match = verse_headers[0]
            start, end = int(match[1]), int(match[2] or match[1])
            declared_paths = [[chapter_key[0], chapter_key[1], str(number)] for number in range(start, end + 1)]
            assert declared_paths and all(path in chapter_paths[chapter_key] for path in declared_paths), 'Commentary header out of chapter bounds'
            explicit_headers += 1
            if declared_paths != index_paths:
                # The SWORD index overextends two passages past their own clear
                # headings. Preserve that evidence without assigning the earlier
                # passage to later verses that its body does not discuss.
                expected_discrepancies = {('1SA', '25'): (32, 39, 32, 44), ('PSA', '95'): (1, 7, 1, 11)}
                assert expected_discrepancies.get(chapter_key) == (start, end, int(index_paths[0][-1]), int(index_paths[-1][-1])), 'Unknown source index/header discrepancy'
                index_header_discrepancies.append({'chapter': list(chapter_key), 'indexPaths': index_paths,
                    'declaredHeaderPaths': declared_paths, 'policy': 'Use the explicit textual heading for commentary scope; retain original index relations as evidence only.'})
                source_paths = declared_paths
        overview = (len(by_chapter[chapter_key]) == 1 and source_paths[0][-1] == '1'
                    and not verse_headers)
        if overview:
            # The source gives a chapter overview rather than verse-by-verse
            # entries. Label its actual scope instead of claiming verse notes.
            source_paths = chapter_paths[chapter_key]
            chapter_overviews += 1
        paths = [path for path in source_paths if tuple(path) in web]
        # WEB prints the Romans doxology after 14:23; KJV prints it at 16:25–27.
        for path in source_paths:
            if path[:2] == ['ROM', '16'] and path[-1] in ['25', '26', '27']:
                target = ['ROM', '14', str(int(path[-1]) - 1)]
                if tuple(target) in web and target not in paths:
                    paths.append(target)
            if path == ['3JN', '1', '14'] and ('3JN', '1', '15') in web:
                paths.append(['3JN', '1', '15'])
        if not paths:
            continue
        first, last = source_paths[0], source_paths[-1]
        label = (f"{first[0]} {first[1]} (chapter overview; KJV numbering)" if overview else
                 f"{first[0]} {first[1]}:{first[2]}" + (f"–{last[-1]}" if last != first else '') + ' (KJV numbering)')
        group_id = 'mhcc-' + '-'.join(str(part) for part in identity)
        groups.append({'id': group_id, 'label': label, 'paths': paths, 'interpretation': {
            'sourceId': 'matthew-henry-concise-2', 'language': 'en', 'kind': 'commentary',
            'text': text_projection(value['raw']), 'sourceRange': source_paths,
            'sourceIndexRange': index_paths, 'scope': 'chapter-overview' if overview else 'explicit-verse-range',
            'sourceOsis': value['raw'], 'sourceOsisSha256': sha(value['raw']),
            'note': 'Historical Protestant commentary on the stated KJV verse range; one shared passage is shown at each covered reference.'}})
        covered.update(map(tuple, paths))
    source = {'id': 'matthew-henry-concise-2', 'title': "Matthew Henry's Concise Commentary on the Whole Bible",
              'author': 'Matthew Henry; historical concise abridgment; CCEL / CrossWire SWORD module 2.0',
              'language': 'en', 'kind': 'commentary', 'url': 'https://ccel.org/ccel/henry/mhcc.html',
              'rights': 'Public Domain — Copy Freely. Public-domain status stated independently in the CCEL text and CrossWire module configuration.',
              'rightsUrl': CCEL_URL, 'sha256': SHA,
              'review': 'Source-backed historical commentary; indexed source ranges and every book/chapter header verified locally.',
              'notices': ['A historical Protestant interpretation, not an ecumenical statement or a translation of the displayed original witness.',
                          'Covers the 66-book canon. No commentary is claimed for the eighteen additional books in this WEB edition.',
                          'Shared passages are stored once and explicitly linked to their source verse ranges. KJV verse numbering is stated beside each commentary.',
                          'OSIS markup is projected to plain text with paragraph boundaries; original markup and its checksum remain attached.'],
              'metadata': {'moduleUrl': URL, 'moduleConfig': conf, 'ccelSourceUrl': CCEL_URL, 'ccelSourceSha256': CCEL_SHA}}
    result = {'schemaVersion': 1, 'work': 'bible', 'sources': [source], 'readings': {}, 'groups': groups,
              'coverage': {'commentaryReferences': len(covered), 'commentarySourcePassages': len(groups),
                           'commentaryIndexReferences': indexed, 'commentaryVerifiedHeaders': header_checks,
                           'commentaryChapterOverviews': chapter_overviews, 'commentaryExplicitVerseHeaders': explicit_headers,
                           'commentaryIndexHeaderDiscrepancies': index_header_discrepancies,
                           'allSourceXmlTextPreservedModuloWhitespace': True}}
    out = ROOT / 'corpus/works/bible/records/bible-commentary.json'
    out.write_text(json.dumps(result, ensure_ascii=False, separators=(',', ':')) + '\n')
    report = {'status': 'passed', **result['coverage'], 'sourceArchiveSha256': SHA,
              'artifactSha256': sha(out.read_bytes()), 'sourceRights': 'Public Domain',
              'baseCorpusChanged': False, 'sharedPassagesStoredOnce': True}
    (ROOT / 'research/corpus-model/bible-commentary.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
