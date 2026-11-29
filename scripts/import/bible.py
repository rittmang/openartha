#!/usr/bin/env python3
"""Pinned, offline Bible reading companions; no database writes or invented alignment.

python3 scripts/import/bible.py acquire   # fetch only checksum-pinned inputs
python3 scripts/import/bible.py generate  # offline artifacts + verification
"""
import argparse
import collections
import concurrent.futures
import hashlib
import json
import os
import re
import sqlite3
import unicodedata
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / 'work/reading-layers/bible'
OUT = ROOT / 'corpus/works/bible/records'
LOCK = (ROOT / 'corpus/works/bible/sources/bible-sources.lock.json')
SQLITE = Path(os.environ.get('OPENARTHA_REFERENCE_SQLITE', ROOT / 'work/corpus-postgres/expanded/union.sqlite'))
NS = {'o': 'http://www.bibletechnologies.net/2003/OSIS/namespace'}
OSIS = 'Gen Exod Lev Num Deut Josh Judg Ruth 1Sam 2Sam 1Kgs 2Kgs 1Chr 2Chr Ezra Neh Esth Job Ps Prov Eccl Song Isa Jer Lam Ezek Dan Hos Joel Amos Obad Jonah Mic Nah Hab Zeph Hag Zech Mal'.split()
BOOKS = 'GEN EXO LEV NUM DEU JOS JDG RUT 1SA 2SA 1KI 2KI 1CH 2CH EZR NEH EST JOB PSA PRO ECC SNG ISA JER LAM EZK DAN HOS JOL AMO OBA JON MIC NAM HAB ZEP HAG ZEC MAL MAT MRK LUK JHN ACT ROM 1CO 2CO GAL EPH PHP COL 1TH 2TH 1TI 2TI TIT PHM HEB JAS 1PE 2PE 1JN 2JN 3JN JUD REV'.split()
OSIS_CODES = dict(zip(OSIS, BOOKS))
REVIEW = 'Source-backed machine alignment; human review pending.'
HEBREW_NOTE = ('The Hebrew/Aramaic companion is the OSHB/WLC ketiv textual witness, not a reconstruction of a unique original. '
               'Cantillation, pointing, source morpheme slashes and section markers are retained; explicitly attributed qere variants are supplied separately. '
               'English-to-Masoretic references require agreement with pinned SIL and OSHB mappings; partial or disputed boundaries are withheld.')
QERE_NOTE = ('A separately attributed OSHB/WLC qere (read) witness: only the source XML x-qere readings replace their associated catchWord, '
             'or insert a source word where no catchWord is given. Empty qere readings omit the indicated written word. '
             'The unchanged ketiv (written) witness remains available. Pointing and vowels come only from the source; no vowels are reconstructed. '
             'Projection uses the same declared word spacing as the ketiv witness, retaining source punctuation and morpheme slashes.')
ROMAN_NOTE = ('Automatically generated graphemic Roman reading aid, not a phonetic transcription, recitation guide or human-reviewed pronunciation. '
              'Hebrew cantillation and morpheme slashes are omitted only in this derived aid; the source remains unchanged. '
              'YHWH preserves the divine name without claiming a pronunciation. Consonants and written vowels do not resolve silent sheva or all reading traditions.')
GREEK_ROMAN_NOTE = ('Automatically generated graphemic Roman reading aid, not a phonetic transcription, recitation guide or human-reviewed pronunciation. '
                    'Greek accents are omitted in this derived aid; rough breathing and iota subscript are represented. '
                    'The original accented Greek, punctuation and apparatus markers remain in the source layer.')
GREEK_NOTE = ('The SBL Greek New Testament (Michael W. Holmes, general editor) is a separate critically edited Greek witness. '
              'Copyright 2010 Society of Biblical Literature and Logos Bible Software; CC BY 4.0. '
              'It is not the exact source edition underlying WEB; parallel references do not claim an exact translation relationship. '
              'Source apparatus markers are retained; verse text is projected from XML words, prefixes and punctuation with declared spaces.')
KJV_NOTE = ('KJV is an additional historical English translation, not the translation of the displayed SBLGNT or OSHB witness. '
            'The source distributor labels this dataset GPL without a version. The Authorized Version has jurisdiction-specific rights, including Crown rights in the UK; retain the source rights notice.')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def check(condition, message):
    if not condition:
        raise ValueError(message)


def sources():
    data = json.loads(LOCK.read_text())
    check(data['schemaVersion'] == 1 and len(data['sources']) == 104, 'Unexpected pinned Bible source inventory')
    return data['sources']


def acquire():
    def one(source):
        target = CACHE / source['file']
        if target.exists():
            raw = target.read_bytes()
        else:
            raw = urllib.request.urlopen(source['url'], timeout=60).read()
        check(digest(raw) == source['sha256'], 'Source hash mismatch: ' + source['file'])
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
        return source['file']
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        return list(pool.map(one, sources()))


def verify_inputs():
    for source in sources():
        check(digest((CACHE / source['file']).read_bytes()) == source['sha256'], 'Source hash mismatch: ' + source['file'])


def osis_key(value):
    book, chapter, verse = value.split('.')
    return '/'.join([OSIS_CODES[book], chapter, verse.split('!')[0]])


def hebrew_sources(mixtures=None):
    verses = {}
    langs = {}
    for book in OSIS:
        tree = ET.parse(CACHE / f'wlc/{book}.xml')
        for verse in tree.findall('.//o:verse', NS):
            key = osis_key(verse.attrib['osisID'])
            text = ''
            codes = set()
            for leaf in verse:
                tag = leaf.tag.rsplit('}', 1)[-1]
                if tag == 'note':
                    continue
                check(tag in {'w', 'seg'}, f'Unknown OSHB base element {tag}: {key}')
                value = ''.join(leaf.itertext()).strip()
                check(value, 'Empty OSHB base leaf: ' + key)
                if tag == 'w' and text and not text.endswith('־'):
                    text += ' '
                text += value
                if tag == 'w':
                    codes.add(leaf.attrib.get('morph', '')[:1])
            check(key not in verses and text, 'Duplicate/empty OSHB verse: ' + key)
            verses[key] = text
            langs[key] = 'arc' if codes == {'A'} else 'he'
            if mixtures is not None and codes == {'H', 'A'}:
                mixtures[key] = ['he', 'arc']
    check(len(verses) == 23213, f'Unexpected OSHB verse count {len(verses)}')
    return verses, langs


def hebrew_leaf_text(leaves):
    """The existing, lossless leaf-body projection and declared word boundaries."""
    text = ''
    for leaf in leaves:
        tag = leaf.tag.rsplit('}', 1)[-1]
        check(tag in {'w', 'seg'}, 'Unknown OSHB reading element: ' + tag)
        value = ''.join(leaf.itertext()).strip()
        check(value, 'Empty OSHB reading element')
        if tag == 'w' and text and not text.endswith('־'):
            text += ' '
        text += value
    return text


def hebrew_qere_sources():
    """Project explicitly encoded read variants, preserving an exact edit trace.

    Catchwords refer to the immediately preceding source leaves, sometimes spanning
    more than one word. Nine source qere notes have no written counterpart and six
    explicitly have no read counterpart. Neither case permits invented vocalization.
    """
    readings = {}
    inventory = collections.Counter()
    for book in OSIS:
        for verse in ET.parse(CACHE / f'wlc/{book}.xml').findall('.//o:verse', NS):
            key = osis_key(verse.attrib['osisID'])
            base, edits = [], []
            for leaf in verse:
                if leaf.tag.rsplit('}', 1)[-1] != 'note':
                    base.append(leaf)
                    continue
                qere = leaf.find('o:rdg[@type="x-qere"]', NS)
                if qere is None:
                    continue
                catch = leaf.find('o:catchWord', NS)
                catchword = ''.join(catch.itertext()).strip() if catch is not None else ''
                # Some source catchwords omit the morphological slash. Do not
                # strip letters, vowel points, accents or punctuation to force a fit.
                def comparable(value):
                    return ''.join(unicodedata.normalize('NFD', value).replace('/', '').split())
                count = 0
                if catchword:
                    candidates = [n for n in range(1, len(base) + 1)
                        if comparable(hebrew_leaf_text(base[-n:])) == comparable(catchword)]
                    check(len(candidates) == 1, 'Ambiguous/missing qere catchword: ' + key)
                    count = candidates[0]
                replacement = list(qere)
                check(not qere.text or not qere.text.strip(), 'Unexpected free-text qere: ' + key)
                start = len(base) - count
                check(not edits or start >= edits[-1]['start'] + edits[-1]['count'], 'Overlapping qere edits: ' + key)
                written = base[start:] if count else []
                edits.append({'start': start, 'count': count, 'replacement': replacement,
                    'substitution': {'kind': 'addition' if not count else ('omission' if not replacement else 'substitution'),
                        'catchWord': catchword, 'ketiv': hebrew_leaf_text(written), 'qere': hebrew_leaf_text(replacement),
                        'ketivWordIds': [w.attrib['id'] for w in written if w.tag.rsplit('}', 1)[-1] == 'w'],
                        'qereWordIds': [w.attrib['id'] for w in replacement if w.tag.rsplit('}', 1)[-1] == 'w'],
                        'sourceLeafStart': start, 'sourceLeafCount': count}})
            if not edits:
                continue
            projected, cursor = [], 0
            for edit in edits:
                projected += base[cursor:edit['start']] + edit['replacement']
                cursor = edit['start'] + edit['count']
                inventory['qereNotes'] += 1
                inventory[edit['substitution']['kind'] + 's'] += 1
            projected += base[cursor:]
            reading = hebrew_leaf_text(projected)
            check(reading and reading != hebrew_leaf_text(base), 'Qere projection did not change the witness: ' + key)
            readings[key] = {'text': reading, 'substitutions': [edit['substitution'] for edit in edits]}
    check(len(readings) == 1108 and inventory['qereNotes'] == 1260, 'Unexpected qere source inventory')
    check(inventory['additions'] == 9 and inventory['omissions'] == 6, 'Unexpected qere addition/omission inventory')
    return readings, dict(inventory)


def parallel_json(name):
    books = json.loads((CACHE / f'{name}.json').read_text())['books']
    check(len(books) == 66, 'Unexpected parallel-book inventory: ' + name)
    out = {}
    for code, book in zip(BOOKS, books):
        for chapter in book['chapters']:
            for verse in chapter['verses']:
                check(verse['chapter'] == chapter['chapter'], 'Inconsistent parallel chapter')
                key = f"{code}/{chapter['chapter']}/{verse['verse']}"
                check(key not in out, 'Duplicate parallel verse: ' + key)
                if verse['text']:
                    out[key] = verse['text']
    return out


def greek_sources():
    names = 'Matt Mark Luke John Acts Rom 1Cor 2Cor Gal Eph Phil Col 1Thess 2Thess 1Tim 2Tim Titus Phlm Heb Jas 1Pet 2Pet 1John 2John 3John Jude Rev'.split()
    labels = ['Matthew', 'Mark', 'Luke', 'John', 'Acts', 'Romans', '1 Corinthians', '2 Corinthians', 'Galatians',
        'Ephesians', 'Philippians', 'Colossians', '1 Thessalonians', '2 Thessalonians', '1 Timothy', '2 Timothy',
        'Titus', 'Philemon', 'Hebrews', 'James', '1 Peter', '2 Peter', '1 John', '2 John', '3 John', 'Jude', 'Revelation']
    readings = {}
    for code, name, label in zip(BOOKS[39:], names, labels):
        root = ET.parse(CACHE / f'sblgnt/{name}.xml').getroot()
        key = None
        previous = None
        for paragraph in root.findall('p'):
            if key and len(paragraph) and paragraph[0].tag != 'verse-number':
                readings[key] += '\n'
            for node in paragraph:
                if node.tag == 'verse-number':
                    match = re.fullmatch(re.escape(label) + r' (\d+):(\d+)', node.attrib['id'])
                    check(match is not None, 'Unknown SBLGNT verse marker: ' + node.attrib['id'])
                    chapter, verse = match.groups()
                    key = f'{code}/{chapter}/{verse}'
                    check(key not in readings, 'Duplicate SBLGNT verse marker: ' + key)
                    readings[key] = ''
                else:
                    check(key and node.tag in {'prefix', 'w', 'suffix'}, 'Unknown SBLGNT source element: ' + node.tag)
                    text = node.text or ''
                    if node.tag == 'w' and readings[key] and not readings[key][-1].isspace() and previous != 'prefix':
                        readings[key] += ' '
                    readings[key] += text
                previous = node.tag
    check(len(readings) == 7939, 'Unexpected SBLGNT verse inventory')
    check(sum(len(re.findall(r'\S+', r)) for r in readings.values()) > 130000, 'Truncated SBLGNT source')
    # Independent publisher text export verifies every projected verse's character order.
    parallel = {}
    for code, name, label in zip(BOOKS[39:], names, labels):
        lines = (CACHE / f'sblgnt-verify/{name}.txt').read_text(encoding='utf-8-sig').splitlines()
        for line in lines[1:]:
            if not line.strip():
                continue
            marker, text = line.split('\t', 1)
            match = re.fullmatch(re.escape(name) + r' (\d+):(\d+)', marker)
            check(match is not None, 'Unknown SBLGNT verification marker: ' + marker)
            key = f'{code}/{match.group(1)}/{match.group(2)}'
            check(key not in parallel, 'Duplicate SBLGNT verification verse: ' + key)
            parallel[key] = text
    check(set(parallel) == set(readings), 'SBLGNT XML/plain-text verse inventory differs')
    for key, text in readings.items():
        check(''.join(text.split()) == ''.join(parallel[key].split()), 'SBLGNT XML/plain-text body differs: ' + key)
    return readings


def mappings():
    """SIL English→BHS, independently checked against OSHB's explicit KJV→WLC map."""
    explicit = collections.defaultdict(list)
    for line in (CACHE / 'eng.vrs.txt').read_text().splitlines():
        line = line.split('#')[0].strip()
        match = re.fullmatch(r'(\w+) (\d+):(\d+)(?:-(\d+))?\s*=\s*(\w+) (\d+):(\d+)(?:-(\d+))?', line)
        if not match:
            continue
        b, c, v, e, B, C, V, F = match.groups()
        a, z = list(range(int(v), int(e or v) + 1)), list(range(int(V), int(F or V) + 1))
        check(len(a) == len(z), 'Unsupported unequal versification range: ' + line)
        for x, y in zip(a, z):
            explicit[f'{b}/{c}/{x}'].append(f'{B}/{C}/{y}')
    oshb = collections.defaultdict(list)
    partial_english, partial_hebrew = set(), set()
    for node in ET.parse(CACHE / 'wlc/VerseMap.xml').getroot().iter():
        if 'wlc' not in node.attrib:
            continue
        english, hebrew = osis_key(node.attrib['kjv']), osis_key(node.attrib['wlc'])
        oshb[english].append((hebrew, node.attrib['type']))
        if node.attrib['type'] == 'partial':
            partial_english.add(english)
            partial_hebrew.add(hebrew)
    # SIL comments explicitly document an unsupported split beyond its active mapping.
    partial_english.add('NUM/26/1')
    return explicit, oshb, partial_english, partial_hebrew


HEBREW_CONSONANTS = {'א': 'ʾ', 'ב': 'ḇ', 'ג': 'ḡ', 'ד': 'ḏ', 'ה': 'h', 'ו': 'w', 'ז': 'z', 'ח': 'ḥ',
    'ט': 'ṭ', 'י': 'y', 'כ': 'ḵ', 'ך': 'ḵ', 'ל': 'l', 'מ': 'm', 'ם': 'm', 'נ': 'n', 'ן': 'n',
    'ס': 's', 'ע': 'ʿ', 'פ': 'p̄', 'ף': 'p̄', 'צ': 'ṣ', 'ץ': 'ṣ', 'ק': 'q', 'ר': 'r', 'ש': 'š', 'ת': 'ṯ'}
HEBREW_VOWELS = {'ְ': 'ə', 'ֱ': 'ĕ', 'ֲ': 'ă', 'ֳ': 'ŏ', 'ִ': 'i', 'ֵ': 'ē', 'ֶ': 'e', 'ַ': 'a',
    'ָ': 'ā', 'ֹ': 'ō', 'ֺ': 'ō', 'ֻ': 'u', 'ׇ': 'o'}
HEBREW_STOPS = {'ב': 'b', 'ג': 'g', 'ד': 'd', 'כ': 'k', 'ך': 'k', 'פ': 'p', 'ף': 'p', 'ת': 't'}
GREEK_LETTERS = dict(zip('αβγδεζηθικλμνξοπρσςτυφχψω', ['a', 'b', 'g', 'd', 'e', 'z', 'ē', 'th', 'i', 'k', 'l', 'm', 'n', 'x', 'o', 'p', 'r', 's', 's', 't', 'y', 'ph', 'ch', 'ps', 'ō']))


def hebrew_roman(text):
    # Remove only marked source morpheme boundaries, not letters; retain word boundaries.
    def word(value):
        value = value.replace('/', '')
        clusters = []
        for char in unicodedata.normalize('NFD', value):
            if unicodedata.combining(char) and clusters:
                clusters[-1] += char
            else:
                clusters.append(char)
        out = ''
        skip = 0
        for index, cluster in enumerate(clusters):
            if skip:
                skip -= 1
                continue
            if ''.join(c[0] for c in clusters[index:index + 4]) == 'יהוה':
                out += 'YHWH'
                skip = 3
                continue
            letter, marks = cluster[0], cluster[1:]
            if letter not in HEBREW_CONSONANTS:
                out += {'־': '-', '׃': '.', '׀': '|', '׆': '', 'פ': 'p̄', 'ס': 's'}.get(letter, letter)
                continue
            vowels = ''.join(HEBREW_VOWELS.get(mark, '') for mark in marks)
            # U+05BA explicitly marks consonantal waw with holam haser. Only
            # U+05B9 is allowed to collapse the mater into a vowel-only ō.
            if letter == 'ו' and 'ֹ' in marks:
                out += 'ō'
            elif letter == 'ו' and 'ּ' in marks and not vowels:
                out += 'û'
            elif letter == 'י' and not vowels and out.endswith(('i', 'ē')):
                out = out[:-1] + ('î' if out.endswith('i') else 'ê')
            else:
                consonant = HEBREW_CONSONANTS[letter]
                if letter == 'ש' and 'ׂ' in marks:
                    consonant = 'ś'
                if 'ּ' in marks and letter in HEBREW_STOPS:
                    consonant = HEBREW_STOPS[letter]
                out += consonant + vowels
        return out
    result = ' '.join(word(value) for value in text.split())
    check(not re.search(r'[\u0590-\u05ff]', result), 'Untransliterated Hebrew character')
    return unicodedata.normalize('NFC', result)


def greek_roman(text):
    clusters = []
    for char in unicodedata.normalize('NFD', text):
        if unicodedata.combining(char) and clusters:
            clusters[-1] += char
        else:
            clusters.append(char)
    values = []
    for index, cluster in enumerate(clusters):
        char, marks = cluster[0], cluster[1:]
        value = GREEK_LETTERS.get(char.lower(), char)
        if '\u0314' in marks:
            # In an initial diphthong Greek writes the breathing on its second
            # vowel. Its Roman h precedes the whole diphthong, not just that vowel.
            pair = ''.join(c[0].lower() for c in clusters[max(0, index - 1):index + 1])
            initial_pair = index == 1 or (index > 1 and clusters[index - 2][0].lower() not in GREEK_LETTERS)
            if initial_pair and pair in {'αι', 'ει', 'οι', 'υι', 'αυ', 'ευ', 'ου', 'ηυ'} and '\u0308' not in marks:
                values[-1] = 'h' + values[-1]
            else:
                value = value + 'h' if char.lower() == 'ρ' else 'h' + value
        if '\u0345' in marks:
            value += 'i'
        values.append(value)
    out = ''.join(values)
    check(not re.search(r'[\u0370-\u03ff\u1f00-\u1fff]', out), 'Untransliterated Greek character')
    return out


def frozen_readings(work, system):
    connection = sqlite3.connect(f'file:{SQLITE}?mode=ro', uri=True)
    connection.row_factory = sqlite3.Row
    rows = connection.execute('''SELECT r.path_json,u.text,u.ordinal,u.kind,u.metadata_json
       FROM reference_entries r JOIN realizations z ON z.reference_id=r.id
       JOIN units u ON u.id=z.unit_id JOIN revisions v ON v.id=u.revision_id
       WHERE r.work_id=? AND r.system=? AND v.work_id=? ORDER BY u.ordinal,z.ref_ordinal''', (work, system, work))
    readings = {}
    for row in rows:
        path, metadata = json.loads(row['path_json']), json.loads(row['metadata_json'])
        if work == 'bible' and path[-1] != metadata.get('sourceVerseLabel'):
            continue
        key = '/'.join(path)
        item = readings.setdefault(key, {'text': '', 'omitted': True})
        item['text'] += row['text']
        item['omitted'] = item['omitted'] and row['kind'] == 'omission'
    connection.close()
    return readings


def source_descriptors():
    locked = {s['file']: s for s in sources()}
    def source(identifier, title, author, language, kind, filename, rights, rights_url, notices):
        pin = locked[filename]
        return {'id': identifier, 'title': title, 'author': author, 'language': language, 'kind': kind,
            'url': pin['url'], 'rights': rights, 'rightsUrl': rights_url, 'sha256': pin['sha256'],
            'review': REVIEW, 'notices': notices}
    oshb_rights = locked['oshb-LICENSE.md']['url']
    aggregate_hash = digest('\n'.join(s['sha256'] for s in sources() if s['file'].startswith('wlc/')).encode())
    original = source('oshb-wlc', 'Open Scriptures Hebrew Bible / Westminster Leningrad Codex — ketiv',
        'Open Scriptures Hebrew Bible; Westminster Leningrad Codex', 'he', 'original', 'wlc/Ruth.xml',
        'WLC text public domain. OSHB annotations CC BY 4.0. Original work of the Open Scriptures Hebrew Bible available at https://github.com/openscriptures/morphhb.', oshb_rights, [HEBREW_NOTE])
    original['url'] = 'https://github.com/openscriptures/morphhb/tree/db6c5c9b46b8f39346f10915ddb1a70dcd429901/wlc'
    original['sha256'] = aggregate_hash
    original['notices'].append('Source SHA-256 identifies the ordered SHA-256 inventory of the 39 book XML files plus VerseMap.xml; individual bytes and hashes are pinned in bible-sources.lock.json.')
    roman = {**original, 'id': 'oshb-wlc-roman', 'title': 'Hebrew / Aramaic — graphemic Roman reading aid',
        'author': 'OpenArtha deterministic transliteration from OSHB/WLC', 'language': 'he-Latn', 'kind': 'transliteration',
        'sha256': digest(Path(__file__).read_bytes()), 'notices': [ROMAN_NOTE, HEBREW_NOTE]}
    qere = {**original, 'id': 'oshb-wlc-qere', 'title': 'Open Scriptures Hebrew Bible / WLC — qere (read) witness',
        'notices': [QERE_NOTE, HEBREW_NOTE, original['notices'][-1]]}
    qere_roman = {**roman, 'id': 'oshb-wlc-qere-roman', 'title': 'Hebrew / Aramaic qere — graphemic Roman reading aid',
        'notices': [ROMAN_NOTE, QERE_NOTE, HEBREW_NOTE]}
    greek = source('sblgnt-2010', 'SBL Greek New Testament',
        'Michael W. Holmes, general editor; Society of Biblical Literature and Logos Bible Software', 'grc', 'original', 'sblgnt.xml',
        'Copyright 2010 Society of Biblical Literature and Logos Bible Software. Creative Commons Attribution 4.0 International (CC BY 4.0).',
        'https://creativecommons.org/licenses/by/4.0/', [GREEK_NOTE])
    greek['url'] = 'https://github.com/LogosBible/SBLGNT/tree/d7f35adca9ec410e1d1499c63b4dd989d76c8d4d/data/sblgnt/xml'
    greek['sha256'] = digest('\n'.join(s['sha256'] for s in sources() if s['file'].startswith('sblgnt/')).encode())
    greek['notices'].append('Source SHA-256 identifies the ordered SHA-256 inventory of the 27 book XML files; individual bytes and hashes are pinned in bible-sources.lock.json.')
    greek_roman_source = {**greek, 'id': 'sblgnt-2010-roman', 'title': 'Greek — graphemic Roman reading aid',
        'author': 'OpenArtha deterministic transliteration from SBLGNT; adapted from Michael W. Holmes, Society of Biblical Literature and Logos Bible Software', 'language': 'grc-Latn', 'kind': 'transliteration',
        'sha256': digest(Path(__file__).read_bytes()), 'notices': [GREEK_ROMAN_NOTE, GREEK_NOTE]}
    kjv = source('kjv-1769', 'King James Version (1769)', 'King James Version translators; source distributor: scrollmapper/bible_databases',
        'en', 'translation', 'KJV.json', 'GPL (version unspecified by the source distributor); Authorized Version rights vary by jurisdiction.',
        locked['KJV-README.md']['url'], [KJV_NOTE])
    return [original, roman, qere, qere_roman, greek, greek_roman_source, kjv]


def bible_heading_companions(hebrew, qere, explicit, oshb, descriptors):
    """Align only complete standalone Hebrew superscriptions to exact WEB d units.

    Fifty-three other WEB superscriptions lie inside WLC verse 1. They are left
    English-only rather than fabricating a prefix split or repeating a whole verse.
    """
    connection = sqlite3.connect(f'file:{SQLITE}?mode=ro', uri=True)
    connection.row_factory = sqlite3.Row
    rows = [dict(row) for row in connection.execute('''
        SELECT u.source_key,u.ordinal,u.kind,u.text,u.metadata_json
        FROM units u JOIN revisions v ON v.id=u.revision_id
        WHERE v.work_id='bible' AND json_extract(u.metadata_json,'$.book')='PSA'
        ORDER BY u.ordinal''')]
    connection.close()
    for row in rows:
        row['metadata'] = json.loads(row.pop('metadata_json'))
    # Independent English/Hebrew event-name anchors identify the four complete
    # two-verse historical titles. OSHB's whole-verse map overlaps title verse 2
    # with WEB verse 1 here; no boundary inside any Hebrew verse is asserted.
    double_titles = {'51': ('Nathan', 'נתן'), '52': ('Doeg', 'דואג'),
                     '54': ('Ziphites', 'הזיפים'), '60': ('Joab', 'יואב')}
    headings, withheld = [], []
    inventory = collections.Counter()
    for index, row in enumerate(rows):
        metadata = row['metadata']
        if row['kind'] != 'heading' or not any(element['tag'] == 'd'
                for span in metadata.get('sourceSpans', []) for element in span['elements']):
            continue
        inventory['preservedEnglishHeadings'] += 1
        chapter = metadata['chapter']
        following = next((entry for entry in rows[index + 1:] if entry['kind'] == 'text'
            and entry['metadata'].get('sourceVerseLabel')), None)
        check(following and following['metadata']['chapter'] == chapter, 'Heading has no following verse in its chapter')
        verse = following['metadata']['sourceVerseLabel']
        reference_path = ['PSA', chapter, verse]
        if chapter == '119':
            inventory['englishAlphabeticHeadings'] += 1
            continue
        inventory['englishSuperscriptions'] += 1
        check(verse == '1', 'Unexpected numbered Psalm superscription location')
        key = '/'.join(reference_path)
        targets = explicit.get(key, [key])
        check(len(targets) == 1, 'Ambiguous Psalm title map: ' + key)
        target = targets[0]
        start = int(target.rsplit('/', 1)[-1])
        if start == 1:
            withheld.append({'sourceKey': row['source_key'], 'referencePath': reference_path,
                'reason': 'The Hebrew superscription is embedded inside WLC verse 1; no independently reviewed prefix split is asserted.'})
            continue
        check(target == f'PSA/{chapter}/{start}' and start in {2, 3}, 'Unexpected Psalm title boundary')
        refs = [f'PSA/{chapter}/{n}' for n in range(1, start)]
        if start == 2:
            check(oshb.get(key) == [(target, 'full')], 'Psalm title versification witnesses disagree: ' + key)
            evidence = 'SIL and OSHB agree that WEB verse 1 begins at WLC verse 2; preceding complete WLC verse 1 is the superscription.'
        else:
            check(chapter in double_titles and oshb.get(key) == [(refs[1], 'full'), (target, 'full')], 'Unexpected two-verse superscription map')
            english_anchor, hebrew_anchor = double_titles[chapter]
            plain = ''.join(c for c in unicodedata.normalize('NFD', hebrew[refs[1]]) if not unicodedata.combining(c)).replace('/', '')
            check(english_anchor in row['text'] and hebrew_anchor in plain, 'Historical superscription anchor differs: ' + key)
            evidence = ('SIL places WEB verse 1 at WLC verse 3. The complete WLC verses 1–2 are the historical superscription, '
                        f'independently identified by the English/Hebrew {english_anchor} event-name anchor. '
                        'OSHB also associates WLC verse 2 with WEB verse 1, so this title-specific whole-verse span is declared explicitly.')
        text = '\n'.join(hebrew[ref] for ref in refs)
        note = f"Unnumbered WEB superscription. Masoretic title source: {', '.join(refs)}. {evidence}"
        entry = {'sourceKey': row['source_key'], 'referencePath': reference_path, 'sourceReferences': refs,
            'englishHeadingSha256': digest(row['text'].encode()), 'mappingEvidence': evidence, 'note': note,
            'original': {'text': text, 'sourceId': 'oshb-wlc-heading', 'language': 'he', 'sourceReferences': refs},
            'roman': {'text': hebrew_roman(text), 'sourceId': 'oshb-wlc-roman-heading', 'language': 'he-Latn', 'sourceReferences': refs}}
        if any(ref in qere for ref in refs):
            read_text = '\n'.join(qere[ref]['text'] if ref in qere else hebrew[ref] for ref in refs)
            entry['variants'] = [{'kind': 'qere', 'label': 'Qere — source-backed read witness',
                'sourceReference': ', '.join(refs), 'sourceReferences': refs, 'note': QERE_NOTE,
                'substitutions': [{**edit, 'sourceReference': ref} for ref in refs if ref in qere for edit in qere[ref]['substitutions']],
                'original': {'text': read_text, 'sourceId': 'oshb-wlc-qere-heading', 'language': 'he', 'sourceReferences': refs},
                'roman': {'text': hebrew_roman(read_text), 'sourceId': 'oshb-wlc-qere-roman-heading', 'language': 'he-Latn', 'sourceReferences': refs}}]
            inventory['qereHeadingVariants'] += 1
        headings.append(entry)
        inventory['hebrewSuperscriptions'] += 1
        inventory['twoVerseHebrewSuperscriptions' if start == 3 else 'singleVerseHebrewSuperscriptions'] += 1
    check(inventory['preservedEnglishHeadings'] == 138 and inventory['englishSuperscriptions'] == 116
        and inventory['englishAlphabeticHeadings'] == 22, 'Unexpected frozen Psalm heading inventory')
    check(len(headings) == 63 and len(withheld) == 53 and inventory['qereHeadingVariants'] == 2, 'Unexpected Hebrew heading alignment inventory')
    needed = {'oshb-wlc', 'oshb-wlc-roman', 'oshb-wlc-qere', 'oshb-wlc-qere-roman'}
    heading_sources = [{**source, 'id': source['id'] + '-heading', 'title': source['title'] + ' — Psalm superscriptions'}
        for source in descriptors if source['id'] in needed]
    return {'schemaVersion': 1, 'work': 'bible', 'sources': heading_sources, 'headings': headings,
        'coverage': {**dict(inventory), 'embeddedHebrewTitleSplitsWithheld': withheld,
            'policy': 'Every English heading remains preserved. Hebrew companions use complete standalone source verses only; no inferred prefixes or alphabetic headings are fabricated.'}}


def generate():
    verify_inputs()
    mixtures = {}
    hebrew, languages = hebrew_sources(mixtures)
    qere, qere_inventory = hebrew_qere_sources()
    greek, kjv = greek_sources(), parallel_json('KJV')
    web = frozen_readings('bible', 'bible-web')
    check(len(web) == 37654, 'Frozen canonical reference inventory differs')
    explicit, oshb, partial_english, partial_hebrew = mappings()
    mapping = {}
    reasons = {}
    for key in web:
        if key.split('/')[0] not in BOOKS[:39]:
            continue
        candidates = explicit.get(key, [key])
        if len(candidates) != 1:
            reasons[key] = 'The pinned versification table has multiple source references; no single-verse alignment is asserted.'
            continue
        target = candidates[0]
        if key in partial_english or target in partial_hebrew:
            reasons[key] = 'The source marks a partial verse boundary. Original-language alignment awaits review.'
        elif key in oshb and oshb[key] != [(target, 'full')]:
            reasons[key] = 'Pinned versification witnesses disagree or contain overlapping source mappings. Original-language alignment awaits review.'
        elif target not in hebrew:
            reasons[key] = 'No whole source verse exists for the mapped reference; alignment awaits review.'
        elif web[key]['omitted']:
            reasons[key] = 'WEB marks this reference omitted; a different witness is not silently substituted.'
        else:
            mapping[key] = target
    reverse = collections.defaultdict(list)
    for key, target in mapping.items():
        reverse[target].append(key)
    for target, keys in reverse.items():
        if len(keys) > 1:
            for key in keys:
                del mapping[key]
                reasons[key] = 'The mapping overlaps another English verse. Original-language alignment awaits review.'
    # These are real full/partial verse-boundary differences, independently visible
    # in the publisher's XML/text exports and the SIL Original/English inventories.
    # Never present a combined Greek verse as either one of its English components.
    unsafe_greek = {'ACT/19/40', 'ACT/19/41', '2CO/13/12', '2CO/13/13', '2CO/13/14'}
    check('καὶ ταῦτα εἰπὼν ἀπέλυσεν τὴν ἐκκλησίαν.' in greek['ACT/19/40'], 'Acts combined-verse sentinel differs')
    check('ἀσπάζονται ὑμᾶς οἱ ἅγιοι πάντες.' in greek['2CO/13/12'], 'Corinthians combined-verse sentinel differs')
    check(greek['2CO/13/13'].startswith('ἡ χάρις'), 'Corinthians renumbered-verse sentinel differs')
    for key in sorted(unsafe_greek):
        reasons[key] = 'The SBL Greek and WEB English editions use different combined-verse boundaries here. Whole-verse original/Roman alignment awaits review.'
    descriptors = source_descriptors()
    readings = {}
    totals = collections.Counter()
    for key, base in web.items():
        reading = {'interpretations': []}
        if key in mapping:
            target = mapping[key]
            language = languages[target]
            reading['original'] = {'text': hebrew[target], 'sourceId': 'oshb-wlc', 'language': language}
            reading['roman'] = {'text': hebrew_roman(hebrew[target]), 'sourceId': 'oshb-wlc-roman', 'language': language + '-Latn'}
            reading['note'] = f'Masoretic source reference: {target}. Whole-verse machine alignment; human review pending.'
            if target in mixtures:
                reading['note'] += ' The source word morphology identifies both Hebrew and Aramaic within this verse.'
            if target in qere:
                variant = qere[target]
                reading['variants'] = [{
                    'kind': 'qere', 'label': 'Qere — source-backed read witness', 'sourceReference': target,
                    'note': QERE_NOTE, 'substitutions': variant['substitutions'],
                    'original': {'text': variant['text'], 'sourceId': 'oshb-wlc-qere', 'language': language},
                    'roman': {'text': hebrew_roman(variant['text']), 'sourceId': 'oshb-wlc-qere-roman', 'language': language + '-Latn'}}]
                totals['qereVariants'] += 1
                totals['qereSourceNotes'] += len(variant['substitutions'])
            totals['hebrewOriginals'] += 1
            if language == 'arc':
                totals['aramaicOriginals'] += 1
            if key != target:
                totals['renumberedOriginals'] += 1
        elif key in greek and key not in unsafe_greek and not base['omitted']:
            reading['original'] = {'text': greek[key], 'sourceId': 'sblgnt-2010', 'language': 'grc'}
            reading['roman'] = {'text': greek_roman(greek[key]), 'sourceId': 'sblgnt-2010-roman', 'language': 'grc-Latn'}
            reading['note'] = 'SBLGNT is a separate Greek witness; the WEB English text is retained from its own edition.'
            totals['greekOriginals'] += 1
        else:
            reading['note'] = reasons.get(key, 'Original-language and Roman layers have not been imported and aligned for this reference. The WEB English reading remains available.')
            totals['withoutOriginal'] += 1
        if key in kjv:
            reading['interpretations'].append({'text': kjv[key], 'sourceId': 'kjv-1769', 'language': 'en', 'kind': 'translation'})
            totals['kjvTranslations'] += 1
        readings[key] = reading
    coverage = {**dict(totals), 'canonicalReferences': len(web), 'sourceHebrewVerses': len(hebrew), 'sourceGreekVerses': len(greek),
        'sourceKjvVerses': len(kjv), 'sourceQereInventory': qere_inventory, 'withheldMappings': reasons,
        'policy': 'No original or Roman text is fabricated. Deuterocanonical originals and unsupported verse mappings are explicitly unavailable. No imported commentary is represented as available.',
        'sourceReview': REVIEW}
    bible = {'schemaVersion': 1, 'work': 'bible', 'sources': descriptors, 'readings': readings, 'coverage': coverage}
    verify_outputs(bible, web, hebrew, greek, kjv, mapping, qere)
    headings = bible_heading_companions(hebrew, qere, explicit, oshb, descriptors)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'bible.json').write_text(json.dumps(bible, ensure_ascii=False, separators=(',', ':')) + '\n')
    (OUT / 'bible-headings.json').write_text(json.dumps(headings, ensure_ascii=False, separators=(',', ':')) + '\n')
    receipt = {'schemaVersion': 1, 'status': 'pass', 'verification': 'Pinned inputs, all whole-verse bodies, deterministic transliteration and withheld mapping checks; not human linguistic review.',
        'sources': sources(), 'bible': coverage, 'bibleHeadings': headings['coverage'],
        'artifacts': {p.name: {'sha256': digest(p.read_bytes()), 'bytes': p.stat().st_size} for p in [OUT / 'bible.json', OUT / 'bible-headings.json']},
        'checks': {'all104InputHashes': True, 'all7939GreekVersesAgainstPublisherPlainText': True,
            'allOriginalAndRomanPairsAgainstPinnedInputs': totals['hebrewOriginals'] + totals['greekOriginals'], 'all31100KjvParallelsAgainstPinnedInputs': True,
            'unsafePartialMappingsWithheld': True, 'hebrewAndGreekNoUntransliteratedScriptInRoman': True,
            'allQereVariantsTraceableToSourceCatchwordsAndReadings': totals['qereVariants'],
            'consonantalWawWithHolamHaserRetained': True, 'initialGreekDiphthongBreathingPrecedesWholeDiphthong': True},
        'sentinels': {key: readings[key] for key in ['GEN/1/1', 'GEN/31/55', 'PSA/3/1', 'DAN/2/5', 'JHN/1/1', 'SIR/11/15-16']}}
    target = ROOT / 'research/corpus-model/bible-reading-layers.json'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({'artifacts': receipt['artifacts'], 'bible': {k: v for k, v in coverage.items() if k != 'withheldMappings'}, 'withheldMappings': len(reasons)}, indent=2))


def verify_outputs(bible, web, hebrew, greek, kjv, mapping, qere):
    """Content assertions over every artifact entry, plus independently known boundaries."""
    known_sources = {s['id'] for s in bible['sources']}
    check(set(bible['readings']) == set(web), 'Canonical reference coverage differs')
    for key, reading in bible['readings'].items():
        check(bool(reading.get('original')) == bool(reading.get('roman')), 'Incomplete original/Roman pair')
        for slot in ['original', 'roman']:
            if slot in reading:
                check(reading[slot]['sourceId'] in known_sources and reading[slot]['text'], 'Unknown/empty source layer')
        if key in mapping:
            check(reading['original']['text'] == hebrew[mapping[key]], 'Changed Hebrew source text')
            check(reading['roman']['text'] == hebrew_roman(hebrew[mapping[key]]), 'Changed Hebrew derivation')
        elif 'original' in reading:
            check(reading['original']['text'] == greek[key], 'Changed Greek source text')
            check(reading['roman']['text'] == greek_roman(greek[key]), 'Changed Greek derivation')
        for interpretation in reading['interpretations']:
            check(interpretation['text'] == kjv[key], 'Changed KJV source text')
        for variant in reading.get('variants', []):
            target = mapping[key]
            check(variant['kind'] == 'qere' and variant['sourceReference'] == target, 'Unknown qere source reference')
            check(variant['original']['text'] == qere[target]['text'], 'Changed qere source projection')
            check(variant['roman']['text'] == hebrew_roman(qere[target]['text']), 'Qere Roman derives from a different witness')
            check(variant['substitutions'] == qere[target]['substitutions'], 'Qere edit trail differs')
            for slot in ['original', 'roman']:
                check(variant[slot]['sourceId'] in known_sources, 'Unknown qere source')
    check(mapping['GEN/31/55'] == 'GEN/32/1' and mapping['GEN/32/1'] == 'GEN/32/2', 'Genesis shifted references incorrectly mapped')
    check(mapping['PSA/3/1'] == 'PSA/3/2' and mapping['JOL/3/1'] == 'JOL/4/1', 'Psalm/Joel shifted references incorrectly mapped')
    for key in ['PSA/13/5', 'PSA/13/6', 'NUM/26/1', '1KI/18/33', '1KI/18/34', 'ISA/64/1']:
        check('original' not in bible['readings'][key], 'Unsafe partial source alignment asserted: ' + key)
    for key in ['ACT/19/40', 'ACT/19/41', '2CO/13/12', '2CO/13/13', '2CO/13/14']:
        check('original' not in bible['readings'][key], 'Unsafe combined Greek verse alignment asserted: ' + key)
    check(bible['readings']['DAN/2/5']['original']['language'] == 'arc', 'Aramaic mislabelled Hebrew')
    check(bible['readings']['JHN/1/1']['original']['text'] == 'Ἐν ἀρχῇ ἦν ὁ λόγος, καὶ ὁ λόγος ἦν πρὸς τὸν θεόν, καὶ θεὸς ἦν ὁ λόγος. ', 'Greek opening differs')
    check('original' not in bible['readings']['SIR/11/15-16'], 'Deuterocanonical original invented')
    check(hebrew_roman('בְּרֵאשִׁית') == 'bərēʾšîṯ', 'Hebrew reading aid opening differs')
    check(hebrew_roman('יְהוָה') == 'YHWH', 'Divine-name pronunciation invented')
    check(hebrew_roman('וַ/יהוָה׃') == 'waYHWH.', 'Prefixed divine-name pronunciation invented')
    check(hebrew_roman('וֺ') == 'wō' and hebrew_roman('וֹ') == 'ō', 'Consonantal and vowel-only waw conflated')
    check(greek_roman('ἐν ἀρχῇ') == 'en archēi', 'Greek reading aid differs')
    check(greek_roman('Οὕτως οἱ') == 'hoytōs hoi', 'Greek initial diphthong breathing misplaced')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['acquire', 'generate'])
    args = parser.parse_args()
    print(json.dumps({'acquired': acquire()})) if args.command == 'acquire' else generate()
