#!/usr/bin/env python3
"""Pinned-source reading projections. Python standard library only; invoked by JS."""
import bisect
import collections
import hashlib
import json
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

ROOT = Path(sys.argv[1])
CACHE = ROOT / 'work/corpus-model/sources/abrahamic'


def check(condition, message):
    if not condition:
        raise ValueError(message)


def sha(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def ref(system, path, label=None):
    return {'system': system, 'path': [str(x) for x in path], 'label': label or ':'.join(str(x) for x in path)}


def nonblank_text(element):
    return ''.join(text for text in element.itertext() if text.strip())


def web():
    root = ET.parse(CACHE / 'web.usfx.xml').getroot()
    check(root.tag == 'usfx', 'Expected WEB USFX')
    expected_tags = {'usfx', 'languageCode', 'book', 'id', 'h', 'toc', 'p', 'c', 'v', 've', 'q', 'f', 'ft', 'fqa', 'add', 'wj', 'b', 'ref', 'x', 'd', 'k', 'qs', 'ide', 'fl', 'fr', 'xt', 'fq', 'it', 'vp', 'bk', 'cl', 'cp', 'xo'}
    check({e.tag for e in root.iter()} == expected_tags, 'Unsupported/changed WEB element vocabulary')
    books = root.findall('book')
    # Pinned source inventory was independently counted from raw XML marker attributes.
    expected_book_counts = {
        'FRT':0, 'GEN':1533, 'EXO':1213, 'LEV':859, 'NUM':1288, 'DEU':959, 'JOS':658,
        'JDG':618, 'RUT':85, '1SA':810, '2SA':695, '1KI':816, '2KI':719, '1CH':942,
        '2CH':822, 'EZR':280, 'NEH':406, 'EST':167, 'JOB':1070, 'PSA':2461, 'PRO':915,
        'ECC':222, 'SNG':117, 'ISA':1292, 'JER':1364, 'LAM':154, 'EZK':1273, 'DAN':357,
        'HOS':197, 'JOL':73, 'AMO':146, 'OBA':21, 'JON':48, 'MIC':105, 'NAM':47,
        'HAB':56, 'ZEP':53, 'HAG':38, 'ZEC':211, 'MAL':55, 'TOB':244, 'JDT':339,
        'ESG':164, 'WIS':436, 'SIR':1381, 'BAR':140, 'LJE':73, 'S3Y':64, 'SUS':64,
        'BEL':42, '1MA':924, '2MA':555, '1ES':448, 'MAN':15, 'PS2':7, '3MA':228,
        '2ES':944, '4MA':483, 'MAT':1071, 'MRK':678, 'LUK':1151, 'JHN':879, 'ACT':1007,
        'ROM':434, '1CO':437, '2CO':257, 'GAL':149, 'EPH':155, 'PHP':104, 'COL':95,
        '1TH':89, '2TH':47, '1TI':113, '2TI':83, 'TIT':46, 'PHM':25, 'HEB':303,
        'JAS':108, '1PE':105, '2PE':61, '1JN':105, '2JN':13, '3JN':14, 'JUD':25,
        'REV':404, 'GLO':0,
    }
    check({b.attrib['id']: len(list(b.iter('v'))) for b in books} == expected_book_counts, 'WEB source book/verse inventory differs')
    check(len(list(root.iter('c'))) == 1391, 'WEB chapter count differs')
    records, inventory, source_verse_ids = [], [], []
    omission_ids, range_ids, published_numbers = [], [], []
    counters = collections.Counter()

    for book in books:
        book_id = book.attrib['id']
        state = {'chapter': None, 'verse': None, 'block': None, 'publishedVerse': None,
                 'parts': [], 'spans': [], 'verseHasText': False, 'context': []}
        book_verses = []

        def references():
            result = []
            if state['verse']:
                result.append(ref('bible-web', [book_id, state['chapter'], state['verse']]))
                match = re.fullmatch(r'(\d+)-(\d+)', state['verse'])
                if match:
                    for verse in range(int(match[1]), int(match[2]) + 1):
                        result.append({**ref('bible-web', [book_id, state['chapter'], verse]),
                                       'state': 'partial', 'coverage': 'grouped-source-passage; no separate verse boundary supplied'})
                if state['publishedVerse']:
                    result.append(ref('bible-web-printed', [book_id, state['chapter'], state['publishedVerse']]))
            if state['block']:
                result.append(ref('bible-web-layout', [book_id, state['block']]))
            return result

        def emit(text, kind, metadata=None):
            if not text and kind != 'omission':
                return
            key = f'{book_id}:record:{len(records)}'
            refs = references()
            if kind == 'omission':
                refs = [{**reference, 'state': 'omitted'} for reference in refs]
            record = {'key': key, 'order': len(records), 'kind': kind, 'text': text,
                      'metadata': {'book': book_id, 'chapter': state['chapter'],
                                   'sourceVerseLabel': state['verse'], **(metadata or {})}}
            if kind == 'note' or (metadata or {}).get('isVerseNumberMarker'):
                source_refs = [reference for reference in refs if reference['system'] == 'bible-web']
                relation = 'note_on' if kind == 'note' else 'printed_number_of'
                if source_refs:
                    record['targets'] = [{'workId': 'bible', 'system': reference['system'],
                        'path': reference['path'], 'relation': relation} for reference in source_refs]
                own_system = 'bible-web-notes' if kind == 'note' else 'bible-web-markers'
                refs = [ref(own_system, [book_id, key])] + [reference for reference in refs
                    if reference['system'] == 'bible-web-layout']
            if refs:
                record['reference'] = refs[0]
                record['references'] = refs[1:]
            records.append(record)

        def flush():
            text = ''.join(state['parts'])
            if text:
                kind = 'text' if state['verse'] else 'paratext'
                if state['context'] and state['context'][-1][0] in {'id', 'h', 'toc', 'd', 'cl'}:
                    kind = 'heading'
                emit(text, kind, {'sourceSpans': state['spans'], 'block': state['block']})
                if state['verse']:
                    state['verseHasText'] = True
            state['parts'], state['spans'] = [], []

        def append(text):
            if not text or not text.strip():
                return  # XML marker/indentation-only whitespace, declared projection policy.
            start = sum(len(p) for p in state['parts'])
            state['parts'].append(text)
            state['spans'].append({'start': start, 'end': start + len(text), 'elements': [
                {'tag': tag, 'attributes': attributes} for tag, attributes in state['context']]})

        def close_verse():
            flush()
            if state['verse'] and not state['verseHasText']:
                emit('', 'omission', {'sourceMarker': 'v', 'coverage': 'source-declared empty reading; note retained independently'})
                omission_ids.append(f"{book_id}.{state['chapter']}.{state['verse']}")
            state['verse'] = None
            state['publishedVerse'] = None
            state['verseHasText'] = False

        def note(element):
            flush()
            text = nonblank_text(element)
            spans, offset = [], 0
            def collect(node, ancestors):
                nonlocal offset
                context = ancestors + [{'tag': node.tag, 'attributes': node.attrib}]
                if node.text and node.text.strip():
                    spans.append({'start': offset, 'end': offset + len(node.text), 'elements': context})
                    offset += len(node.text)
                for child in node:
                    collect(child, context)
                    if child.tail and child.tail.strip():
                        spans.append({'start': offset, 'end': offset + len(child.tail), 'elements': context})
                        offset += len(child.tail)
            collect(element, [])
            check(offset == len(text), 'WEB note text accounting mismatch')
            emit(text, 'note', {'sourceElement': element.tag, 'attributes': element.attrib, 'sourceSpans': spans})
            counters[element.tag] += 1

        def walk(element):
            tag = element.tag
            if tag == 'c':
                close_verse()
                state['chapter'] = element.attrib['id']
                check(not list(element), 'Unexpected WEB chapter children')
                return
            if tag == 'v':
                check(state['verse'] is None, 'WEB overlapping verse markers')
                flush()
                state['verse'] = element.attrib['id']
                check(state['chapter'] is not None, 'WEB verse before chapter')
                verse_id = f"{book_id}.{state['chapter']}.{state['verse']}"
                check(verse_id not in source_verse_ids_set, f'Duplicate WEB verse: {verse_id}')
                source_verse_ids_set.add(verse_id)
                source_verse_ids.append(verse_id)
                book_verses.append(verse_id)
                if '-' in state['verse']:
                    check(re.fullmatch(r'\d+-\d+', state['verse']), 'Unsupported WEB verse range')
                    range_ids.append(verse_id)
                return
            if tag == 've':
                check(state['verse'] is not None, 'WEB end marker without verse')
                close_verse()
                return
            if tag in {'f', 'x'}:
                note(element)
                return
            if tag == 'vp':
                flush()
                state['publishedVerse'] = nonblank_text(element)
                published_numbers.append({'source': f"{book_id}.{state['chapter']}.{state['verse']}", 'printed': state['publishedVerse']})
                emit(state['publishedVerse'], 'paratext', {'sourceElement': 'vp', 'isVerseNumberMarker': True})
                return
            if tag == 'cp':
                flush()
                counters['cp'] += 1
                return  # No text body; retained in chapter inventory below.
            is_block = tag in {'p', 'q', 'd', 'id', 'h', 'toc', 'cl', 'ide', 'b'}
            previous_block = state['block']
            if is_block:
                flush()
                counters['blocks'] += 1
                state['block'] = f'{tag}-{counters["blocks"]}'
            state['context'].append((tag, element.attrib))
            append(element.text)
            for child in element:
                walk(child)
                append(child.tail)
            if is_block:
                flush()
            state['context'].pop()
            if is_block:
                state['block'] = previous_block

        # Mutable lookup avoids a quadratic uniqueness check over 37k source markers.
        source_verse_ids_set = set(source_verse_ids)
        for element in book:
            walk(element)
            append(element.tail)
        close_verse()
        inventory.append({'id': book_id, 'verseMarkers': len(book_verses),
                          'chapterIds': [c.attrib['id'] for c in book.iter('c')],
                          'chapterPrintMarkers': [c.attrib for c in book.iter('cp')]})

    source_text = ''.join(nonblank_text(book) for book in books)
    output_text = ''.join(r['text'] for r in records)
    check(source_text == output_text, 'WEB substantive XML text stream changed/lost/reordered')
    check(len(source_verse_ids) == 37654, 'WEB imported verse count differs')
    check(counters['f'] == 2514 and counters['x'] == 358, 'WEB note coverage differs')
    check(len(published_numbers) == 2, 'WEB alternative printed numbering count differs')
    check(any(r['reference']['path'] == ['GEN', '1', '1'] and 'In the beginning, God' in r['text']
              for r in records if 'reference' in r), 'WEB independent opening sentinel absent')
    return {
        'id': 'bible-web-usfx', 'workId': 'bible', 'title': 'World English Bible (complete pinned 84-book USFX edition)',
        'tradition': 'christian-bible', 'language': 'en', 'kind': 'translation',
        'metadata': {
            'sourceId': 'web', 'coverage': {'scripturalBooks': 84, 'sourceBookContainers': 86,
                'chapters': 1391, 'verseMarkers': 37654, 'footnotes': 2514, 'crossReferenceNotes': 358,
                'psalmSuperscriptions': 139, 'omissionMarkers': len(omission_ids),
                'joinedVerseLabels': len(range_ids), 'includes': 'Every source book including FRT preface and GLO glossary'},
            'books': inventory, 'omissionSourceIds': omission_ids, 'joinedVerseSourceIds': range_ids,
            'printedVerseNumbers': published_numbers,
            'projection': {'policy': 'Preserve every nonblank XML text node exactly, including inline notes, superscriptions, headings, front/back matter, markup spans and attributes. Discard XML whitespace-only nodes. Split records at verse, layout-block, note and print-marker boundaries; a citation can realize multiple records.',
                'offsetUnit': 'Unicode code points', 'normalization': 'none',
                'limitations': ['This pinned WEB edition has 84 scriptural book containers; it is not a claim of one universal Bible canon.',
                    'Source non-text empty layout markers are not reconstructed as display text; complete raw XML remains authoritative.',
                    'Paragraph/poetry block references use source-order IDs local to this immutable revision.',
                    'Joined source verse labels retain grouped coverage rather than inventing separately attested verse bodies.']},
            'verification': {'sourceVerseInventory': 'fixed independent per-book counts and all marker identities accounted',
                'substantiveXmlTextSha256': sha(source_text), 'outputTextSha256': sha(output_text),
                'sourceTextExactlyAccounted': source_text == output_text,
                'verseIdSha256': sha('\n'.join(source_verse_ids)), 'fixedTotalVerseMarkers': 37654},
        }, 'records': records,
    }


def quran():
    raw = (CACHE / 'quran-uthmani.xml').read_text(encoding='utf-8')
    root = ET.fromstring(raw)
    meta = ET.parse(CACHE / 'quran-data.xml').getroot()
    check(root.tag == 'quran' and len(root) == 114, 'Expected 114 Qur’an surahs')
    check({e.tag for e in root.iter()} == {'quran', 'sura', 'aya'}, 'Unknown Qur’an XML elements')
    notice = re.search(r'<!--(.*?)-->', raw, re.S).group(1)
    check('Tanzil Quran Text (Uthmani, Version 1.1)' in notice, 'Tanzil source version differs')
    surah_metadata = list(meta.find('suras'))
    check(len(surah_metadata) == 114, 'Expected independent 114-surah metadata')
    # Independent standard Kufan ayah-count table, not produced by the text parser.
    ayah_counts = [7,286,200,176,120,165,206,75,129,109,123,111,43,52,99,128,111,110,98,135,112,78,118,64,77,227,93,88,69,60,34,30,73,54,45,83,182,88,75,85,54,53,89,59,37,35,38,29,18,45,60,49,62,55,78,96,29,22,24,13,14,11,11,18,12,12,30,52,52,44,28,28,20,56,40,31,50,40,46,42,29,19,36,25,22,17,19,26,30,20,15,21,11,8,8,19,5,8,8,11,11,8,3,9,5,4,7,3,6,3,5,4,5,6]
    check(sum(ayah_counts) == 6236, 'Invalid independent ayah-count table')
    check([int(s.attrib['ayas']) for s in surah_metadata] == ayah_counts, 'Tanzil metadata counts differ from standard table')
    starts, total = {}, 0
    for sura, count in enumerate(ayah_counts, 1):
        starts[sura] = total
        total += count

    divisions = {}
    division_config = {'juzs': ('juz', 30), 'hizbs': ('hizb-quarter', 240), 'manzils': ('manzil', 7),
                       'rukus': ('ruku', 556), 'pages': ('madani-page', 604)}
    for container, (name, expected_count) in division_config.items():
        elements = list(meta.find(container))
        check(len(elements) == expected_count, f'Qur’an {name} division inventory differs')
        cuts = [starts[int(e.attrib['sura'])] + int(e.attrib['aya']) - 1 for e in elements]
        check(cuts == sorted(set(cuts)) and cuts[0] == 0, f'Invalid {name} boundaries')
        divisions[name] = (cuts, elements)
    sajdas = {(e.attrib['sura'], e.attrib['aya']): e.attrib for e in meta.find('sajdas')}
    check(len(sajdas) == 15, 'Expected 15 sajda metadata markers')
    records, basmalas, ordered_ayahs = [], [], []
    for surah_index, sura in enumerate(root, 1):
        check(sura.tag == 'sura' and sura.attrib['index'] == str(surah_index), 'Invalid Qur’an surah order')
        check(set(sura.attrib) == {'index', 'name'}, 'Unsupported Qur’an surah attributes')
        check(len(sura) == ayah_counts[surah_index - 1], f'Qur’an surah {surah_index} incomplete')
        check(sura.attrib['name'] == surah_metadata[surah_index - 1].attrib['name'], 'Qur’an Arabic surah names differ')
        for ayah_index, aya in enumerate(sura, 1):
            check(aya.tag == 'aya' and aya.attrib['index'] == str(ayah_index), 'Invalid Qur’an ayah order')
            check(set(aya.attrib) <= {'index', 'text', 'bismillah'}, 'Unsupported Qur’an ayah attributes')
            check(aya.attrib.get('text'), 'Empty Qur’an ayah')
            if 'bismillah' in aya.attrib:
                check(ayah_index == 1 and surah_index not in (1, 9), 'Unexpected unnumbered basmala')
                records.append({'key': f'{surah_index}:basmala', 'order': len(records), 'kind': 'paratext',
                    'text': aya.attrib['bismillah'], 'metadata': {'sura': str(surah_index),
                        'sourceAttribute': 'bismillah', 'position': 'before first numbered ayah', 'isUnnumbered': True}})
                basmalas.append(surah_index)
            absolute = starts[surah_index] + ayah_index - 1
            references = []
            division_metadata = {}
            for name, (cuts, elements) in divisions.items():
                index = bisect.bisect_right(cuts, absolute) - 1
                number = elements[index].attrib['index']
                references.append(ref(f'quran-tanzil-{name}', [number]))
                division_metadata[name] = number
            # The metadata explicitly supplies 240 quarters; derived 60-hizb membership is labeled.
            quarter = int(division_metadata['hizb-quarter'])
            references.append(ref('quran-tanzil-hizb', [(quarter - 1) // 4 + 1]))
            record = {'key': f'{surah_index}:{ayah_index}', 'order': len(records), 'kind': 'text',
                'text': aya.attrib['text'], 'reference': ref('quran-kufan', [surah_index, ayah_index]),
                'references': references, 'metadata': {'sura': str(surah_index), 'aya': str(ayah_index),
                    'divisions': division_metadata, 'hizbDerivation': 'floor((source quarter index - 1)/4)+1'}}
            if (str(surah_index), str(ayah_index)) in sajdas:
                record['metadata']['sajda'] = sajdas[(str(surah_index), str(ayah_index))]
            records.append(record)
            ordered_ayahs.append(aya.attrib['text'])
    check(len(ordered_ayahs) == 6236 and len(basmalas) == 112, 'Qur’an exact coverage mismatch')
    check(basmalas == [n for n in range(2, 115) if n != 9], 'Qur’an basmala distribution differs')
    check(ordered_ayahs[0] == 'بِسْمِ ٱللَّهِ ٱلرَّحْمَٰنِ ٱلرَّحِيمِ', 'Qur’an independent opening sentinel differs')
    check(ordered_ayahs[-1] == 'مِنَ ٱلْجِنَّةِ وَٱلنَّاسِ', 'Qur’an independent final sentinel differs')
    for section in meta:
        check(section.tag in {'suras', 'juzs', 'hizbs', 'manzils', 'rukus', 'pages', 'sajdas'}, 'Unaccounted Quran metadata section')
    return {
        'id': 'quran-tanzil-uthmani', 'workId': 'quran', 'title': 'Qur’an — Tanzil Uthmani 1.1',
        'tradition': 'islamic-quran', 'language': 'ar', 'kind': 'root',
        'metadata': {'sourceId': 'quran', 'copyrightNotice': notice,
            'attribution': 'Tanzil Project — https://tanzil.net (verbatim Uthmani text; source notice retained)',
            'coverage': {'surahs': 114, 'numberedAyahs': 6236, 'unnumberedBasmalas': 112,
                'juzs': 30, 'hizbQuarters': 240, 'derivedHizbs': 60, 'manzils': 7, 'rukus': 556,
                'madaniPages': 604, 'sajdaMarkers': 15},
            'surahs': [s.attrib for s in surah_metadata], 'sourceMetadataAttributes': meta.attrib,
            'sourceDivisions': {section.tag: [e.attrib for e in section] for section in meta if section.tag != 'suras'},
            'projection': {'normalization': 'none; exact parsed XML attribute values',
                'readingProfile': 'Tanzil Uthmani source with standard 6236-ayah Kufan numbering; no claim of alternative qira’at support',
                'limitations': ['No Qur’an translation, tafsir, recitation, timing or alternative reading imported.',
                    'Basmala text is retained as unnumbered content where source provides it; no invented ayah zero.',
                    'Juz/hizb/page/ruku divisions are this metadata edition’s conventions, not universal text identity.',
                    'Upstream text and metadata URLs are mutable: fixed hashes intentionally reject changed responses.']},
            'verification': {'independentCountTable': ayah_counts, 'metadataCountAgreement': True,
                'numberedAyahsTextSha256': sha('\n'.join(ordered_ayahs)),
                'allSourceAttributesAccounted': True, 'fixedTotalAyahs': 6236,
                'basmalaSurahs': basmalas, 'openingAndClosingSentinels': True}}, 'records': records,
    }


if __name__ == '__main__':
    print(json.dumps([web(), quran()], ensure_ascii=False, separators=(',', ':')))
