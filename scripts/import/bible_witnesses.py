#!/usr/bin/env python3
"""Pinned supplemental Bible witnesses with explicit, source-backed boundaries.

This module never writes to a database. ``generate`` is offline; ``acquire``
downloads only inputs enumerated and SHA-256 pinned in the adjacent lock file.
"""
import argparse
import collections
import concurrent.futures
import csv
import difflib
import hashlib
import html
import importlib.util
import io
import json
from pathlib import Path
import re
import urllib.request
import xml.etree.ElementTree as ET
import zipfile

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / 'work/reading-layers/bible-witnesses'
LOCK = (ROOT / 'corpus/works/bible/sources/bible-witnesses.lock.json')
OUT = ROOT / 'corpus/works/bible/records/bible-witnesses.json'
BYZ_PIN = 'cd06053d36d7add3761b0c8ee0bba3a33582666f'
BYZ_REPO = 'https://raw.githubusercontent.com/byztxt/byzantine-majority-text/' + BYZ_PIN + '/'
BYZ_BOOKS = dict(zip(
    'MAT MRK LUK JHN ACT ROM 1CO 2CO GAL EPH PHP COL 1TH 2TH 1TI 2TI TIT PHM HEB JAS 1PE 2PE 1JN 2JN 3JN JUD REV'.split(),
    'MAT MAR LUK JOH ACT ROM 1CO 2CO GAL EPH PHP COL 1TH 2TH 1TI 2TI TIT PHM HEB JAM 1PE 2PE 1JO 2JO 3JO JUD REV'.split()))


def check(value, message):
    if not value:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def base_module():
    spec = importlib.util.spec_from_file_location('reading_bible', Path(__file__).with_name('bible.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def locked_sources():
    return json.loads(LOCK.read_text())['sources']


def acquire():
    def one(source):
        path = CACHE / source['file']
        raw = path.read_bytes() if path.exists() else urllib.request.urlopen(
            urllib.request.Request(source['url'], headers={'User-Agent': 'Mozilla/5.0 (OpenArtha source acquisition)'}), timeout=90).read()
        check(sha(raw) == source['sha256'], 'Pinned input differs: ' + source['file'])
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
        return source['file']
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        return list(pool.map(one, locked_sources()))


def verify_inputs():
    for source in locked_sources():
        check(sha((CACHE / source['file']).read_bytes()) == source['sha256'], 'Pinned input differs: ' + source['file'])


def usfx_bytes(raw):
    """Project declared verse bodies, preserving lettered markers and excluding notes.

    XML indentation is normalized to one word separator; no words, punctuation,
    letters or source verse markers are changed. Footnotes are separate evidence.
    """
    result = {}
    root = ET.fromstring(raw)
    for book in root.findall('book'):
        code, chapter, key = book.attrib['id'], None, None
        pieces = []

        def flush():
            nonlocal key, pieces
            if key:
                check(key not in result, 'Duplicate source verse ' + key)
                result[key] = ' '.join(''.join(pieces).split())
            key, pieces = None, []

        def append(text):
            if key and text:
                pieces.append(text)

        def walk(node):
            nonlocal chapter, key
            if node.tag == 'c':
                flush()
                chapter = node.attrib['id']
                return
            if node.tag == 'v':
                flush()
                check(chapter, 'Verse before chapter')
                key = '/'.join([code, chapter, node.attrib['id']])
                return
            if node.tag == 've':
                flush()
                return
            if node.tag in {'f', 'x', 'vp', 'fig', 'periph'}:
                return
            append(node.text)
            for child in node:
                walk(child)
                append(child.tail)

        walk(book)
        flush()
    return result


def usfx(name):
    with zipfile.ZipFile(CACHE / (name + '_usfx.zip')) as archive:
        return usfx_bytes(archive.read(name + '_usfx.xml'))


def byzantine():
    readings = {}
    for code, filename in BYZ_BOOKS.items():
        raw = (CACHE / ('byz/' + filename + '.csv')).read_text()
        for row in csv.DictReader(io.StringIO(raw)):
            key = '/'.join([code, row['chapter'], row['verse']])
            check(key not in readings, 'Duplicate Byzantine marker: ' + key)
            # Paragraph mark is publisher layout, not Greek text or pronunciation.
            readings[key] = row['text'].replace('¶', '').strip()
    return readings


def latin_esdras():
    document = json.loads((CACHE / 'esdras-wikisource.json').read_text())
    revision = next(iter(document['query']['pages'].values()))['revisions'][0]
    check(revision['revid'] == 148869, 'Wikisource revision changed')
    sections = re.split(r'==Caput (\d+)==', revision['*'])[1:]
    readings = {}
    for chapter, content in zip(sections[::2], sections[1::2]):
        verses = re.split(r'<sup>(\d+)</sup>', content)[1:]
        for verse, text in zip(verses[::2], verses[1::2]):
            key = f'2ES/{chapter}/{verse}'
            text = ' '.join(html.unescape(text).split())
            check('<' not in text and '{{' not in text and text, 'Unexpected Latin markup: ' + key)
            readings[key] = text
    check(len(readings) == 872, 'Latin IV Esdras inventory differs')
    return readings


def piece(source, key, start=None, end=None):
    text = source[key]
    begin = text.index(start) if start is not None else 0
    finish = text.index(end, begin) if end is not None else len(text)
    check(begin < finish, 'Empty/reversed source segment: ' + key)
    return {'reference': key, 'start': begin, 'end': finish, 'sourceTextSha256': sha(text.encode())}


def joined(source, segments):
    return ' '.join(source[s['reference']][s['start']:s['end']].strip() for s in segments)


# Concrete edition differences independently inspected against the frozen WEB
# and exact pinned Greek archive. These are not gaps filled by guessed Greek.
GREEK_VARIANT_NOTES = {
    '4MA/11/12': 'The publisher embeds the parenthetical “ἔλεγεν” (he said) inside the start of this Greek speech. It remains with the quoted source span, whereas WEB places the reporting verb at the end of verse 11.',
    'TOB/6/16': 'The pinned Greek witness has the incense and smoking clauses, but not WEB’s intervening heart-and-liver-of-the-fish clause. That absent clause is not reconstructed.',
    'TOB/7/4': 'The pinned Greek witness has the question about knowing Tobit, but not WEB’s reply “We know him” and subsequent health question. The next verse retains the Greek health reply.',
    'SIR/1/19': 'The pinned Greek witness lacks WEB’s opening “He both saw and counted her” clause; no Greek is fabricated for it.',
    'SIR/4/23': 'The pinned Greek witness lacks WEB’s final clause about not hiding wisdom for fair-seeming; no Greek is fabricated for it.',
    'SIR/7/26': 'The pinned Greek witness lacks WEB’s final clause about not trusting a hateful wife; no Greek is fabricated for it.',
    'SIR/30/12': 'The pinned Greek witness lacks WEB’s final “sorrow to your soul” clause; no Greek is fabricated for it.',
    'SIR/30/14': 'Publisher section heading: ΠΕΡΙ ʼΥΓΙΕΙΑΣ. (On health), printed at the end of displaced source SIR/30/13b. It is retained here as title context for the health section, separate from the numbered verse body.',
    'SIR/38/33': 'The pinned Greek witness lacks WEB’s opening council-of-the-people clause; the Greek assembly clause and subsequent words remain intact.',
    'SIR/39/17': 'The pinned Greek witness lacks WEB’s opening “What is this? wherefore is that?” questions. The remaining Greek reading is retained without reconstructed wording.',
    'BAR/3/2': 'The pinned Greek witness has the plea for mercy and confession of sin, but not WEB’s intervening merciful-God clause.',
    '1ES/8/2': 'The pinned Greek genealogy lacks WEB’s Memeroth and Zaraias names; the Greek source is retained without inserting names from the English edition.',
    '1ES/8/17': 'The pinned Greek witness lacks WEB’s final Jerusalem location clause.',
    '1ES/8/18': 'The pinned Greek witness contains only the instruction to give from the royal treasury. WEB’s preceding “whatever thing else … use of the temple” wording is absent from this Greek archive and is not reconstructed.',
    '1ES/8/20': 'The silver-talent clause is mapped from the end of Greek 8:19. The pinned Greek 8:20 does not contain WEB’s salt-in-abundance clause; the next source verse reads “καὶ ἄλλα”, not an unambiguously identical salt clause.',
    'MAN/1/1': 'The pinned Greek witness lacks WEB’s “that are in heaven” phrase.',
    'MAN/1/8': 'The promise-of-repentance paragraph is mapped from Greek 1:7. This Greek witness lacks WEB’s final “but … to me that am a sinner” clause.',
    'MAN/1/9': 'The pinned Greek witness lacks WEB’s opening comparison to the sands of the sea.',
    'PS2/151/1': 'The publisher includes the Greek Psalm 151 superscription inside source verse 1, before “Μικρὸς ἤμην”. It is retained explicitly as included source title material; WEB verse 1 contains the psalm body alone.',
}
GREEK_INCLUDED_HEADINGS = {
    'SIR/18/29': 'ἘΓΚΡΑΤΕΙΑ ΨΥΧΗΣ', 'SIR/20/26': 'ΛΟΓΟΙ ΠΑΡΑΒΟΛΩΝ',
    'SIR/23/6': 'ΠΑΙΔΕΙΑ ΣΤΟΜΑΤΟΣ', 'SIR/23/27': 'ΑΙΝΕΣΙΣ ΣΟΦΙΑΣ',
    'SIR/29/28': 'ΠΕΡΙ ΤΕΚΝΩΝ', 'SIR/43/33': 'ΠΑΤΕΡΩΝ ὝΜΝΟΣ',
    'SIR/50/29': 'ΠΡΟΣΕΥΧΗ ἸΗΣΟΥ ΥΙΟΥ ΣΕΙΡΑΧ',
    'SIR/31/31': 'ΠΕΡΙ ἩΓΟΥΜΕΝΩΝ', 'SIR/33/23': 'ΠΕΡΙ ΔΟΥΛΩΝ',
}


def additional_map(web, greek):
    """Published markers plus explicitly inspected English/Greek boundary exceptions.

    All returned ranges refer to exact source character offsets, including
    transposed Sirach sections and lettered Brenton subverses. Identity markers
    remain a parallel-reference association, not a semantic-identity assertion.
    """
    books = set(k.split('/')[0] for k in web) - set(base_module().BOOKS)
    mapping = {k: [piece(greek, k)] for k, v in web.items()
               if k.split('/')[0] in books and k in greek and not v['omitted']}

    def set_refs(target, refs):
        mapping[target] = [piece(greek, ref) for ref in refs]

    def suffixes(key):
        return [q for q in greek if q.startswith(key) and re.fullmatch(r'[a-z]?', q[len(key):])]

    # Brenton preserves additional Esther passages with lettered local markers;
    # WEB embeds those passages inside its published whole-verse records.
    for key in ['ESG/1/1', 'ESG/3/13', 'ESG/4/17', 'ESG/5/1', 'ESG/5/2', 'ESG/10/3']:
        set_refs(key, suffixes(key))
    set_refs('ESG/8/13', ['ESG/8/13'] + [k for k in suffixes('ESG/8/12') if k != 'ESG/8/12'])
    for verse, letter in zip(range(8, 19), 'abcdefghikl'):
        set_refs(f'TOB/4/{verse}', [f'TOB/4/7{letter}'])
    for verse, letter in zip(range(8, 11), 'abc'):
        set_refs(f'TOB/13/{verse}', [f'TOB/13/7{letter}'])
    set_refs('TOB/10/7', ['TOB/10/7', 'TOB/10/8'])
    for verse in range(8, 13):
        set_refs(f'TOB/10/{verse}', [f'TOB/10/{verse + 1}'])
    for target, ref in {'4MA/10/4': '4MA/10/3a', '4MA/11/7': '4MA/11/6a',
                        '4MA/11/8': '4MA/11/6b'}.items():
        set_refs(target, [ref])
    for key in web:
        book, chapter, verse = key.split('/')
        if book == 'LJE':
            set_refs(key, [f'LJE/1/{verse}'])
        elif book == 'PS2':
            set_refs(key, [f'PSA/151/{verse}'])

    # Sirach's Brenton printing has transposed leaves and split markers. The
    # English bridge independently exposes the same displacement; this is not
    # an assumed chapter-number correspondence.
    for target, refs in {
        'SIR/1/1': ['SIR/1/1h'], 'SIR/6/1': ['SIR/6/2a'], 'SIR/6/2': ['SIR/6/2b'],
        'SIR/7/16': ['SIR/7/16', 'SIR/7/17a'], 'SIR/7/17': ['SIR/7/17', 'SIR/7/17b'],
        'SIR/22/7': ['SIR/22/9'], 'SIR/22/8': ['SIR/22/10'],
        'SIR/30/11': ['SIR/30/11', 'SIR/30/13a'], 'SIR/30/25': ['SIR/33/12'],
    }.items():
        set_refs(target, refs)
    mapping['SIR/30/12'] = [piece(greek, 'SIR/30/13b', end=' ΠΕΡΙ'), piece(greek, 'SIR/30/12')]
    for key in list(mapping):
        if not key.startswith('SIR/'):
            continue
        _, c, v = key.split('/')
        chapter, verse = int(c), int(v.split('-')[0])
        if chapter in {31, 32}:
            set_refs(key, [f'SIR/{chapter + 3}/{v}'])
        elif chapter == 33 and verse <= 15:
            set_refs(key, [f'SIR/36/{v}'])
        elif chapter in {34, 35}:
            set_refs(key, [f'SIR/{chapter - 3}/{v}'])
        elif chapter == 36 and verse <= 11:
            set_refs(key, [f'SIR/33/{v}'])
        elif chapter == 36 and verse >= 12:
            set_refs(key, [f'SIR/36/{verse + 5}'])
    # References absent in the raw Brenton chapter must also be added explicitly.
    for key, base in web.items():
        if not key.startswith('SIR/') or base['omitted']:
            continue
        _, c, v = key.split('/')
        chapter, verse = int(c), int(v.split('-')[0])
        if chapter in {31, 32}:
            set_refs(key, [f'SIR/{chapter + 3}/{v}'])
        elif chapter == 33 and verse <= 15:
            set_refs(key, [f'SIR/36/{v}'])
        elif chapter == 33 and verse >= 18:
            set_refs(key, [f'SIR/30/{verse + 9}'])
    mapping['SIR/33/16'] = [piece(greek, 'SIR/36/16', end=' καὶ κατεκληρονόμησα'),
                            piece(greek, 'SIR/30/25'), piece(greek, 'SIR/30/26', end=' Κατανοήσατε')]
    mapping['SIR/33/17'] = [piece(greek, 'SIR/30/26', start='Κατανοήσατε')]
    mapping['SIR/36/11'] = [piece(greek, 'SIR/33/11'), piece(greek, 'SIR/36/16', start='καὶ κατεκληρονόμησα')]

    # Song of the Three: embedded Greek Daniel chapter 3, whose combined verse
    # boundaries require real substring ranges at six places.
    for key in web:
        if not key.startswith('S3Y/'):
            continue
        verse = int(key.split('/')[-1])
        if verse <= 5:
            set_refs(key, [f'DAG/3/{verse + 23}'])
        elif 8 <= verse <= 15 or 22 <= verse <= 28:
            set_refs(key, [f'DAG/3/{verse + 23}'])
        elif 31 <= verse <= 44 or 51 <= verse <= 68:
            set_refs(key, [f'DAG/3/{verse + 22}'])
    mapping['S3Y/1/6'] = [piece(greek, 'DAG/3/29', end=' καὶ ἐξημάρτομεν')]
    mapping['S3Y/1/7'] = [piece(greek, 'DAG/3/29', start='καὶ ἐξημάρτομεν'), piece(greek, 'DAG/3/30')]
    mapping['S3Y/1/16'] = [piece(greek, 'DAG/3/39', end=' ὡς ἐν ὁλοκαυτώσει')]
    mapping['S3Y/1/17'] = [piece(greek, 'DAG/3/39', start='ὡς ἐν ὁλοκαυτώσει'), piece(greek, 'DAG/3/40')]
    mapping['S3Y/1/18'] = [piece(greek, 'DAG/3/41'), piece(greek, 'DAG/3/42')]
    mapping['S3Y/1/20'] = [piece(greek, 'DAG/3/43'), piece(greek, 'DAG/3/44', end=' καὶ καταισχυνθείησαν')]
    mapping['S3Y/1/21'] = [piece(greek, 'DAG/3/44', start='καὶ καταισχυνθείησαν')]
    mapping['S3Y/1/29'] = [piece(greek, 'DAG/3/52', end=' Καὶ εὐλογημένον')]
    mapping['S3Y/1/30'] = [piece(greek, 'DAG/3/52', start='Καὶ εὐλογημένον')]
    set_refs('S3Y/1/47', ['DAG/3/71'])
    set_refs('S3Y/1/48', ['DAG/3/72', 'DAG/3/72a'])
    set_refs('S3Y/1/50', ['DAG/3/72b'])
    # The WEB combined Sirach label is one canonical passage, not two copies.
    for key in web:
        if key.startswith('SIR/') and '-' in key.split('/')[-1] and not web[key]['omitted']:
            book, chapter, verses = key.split('/')
            first, last = map(int, verses.split('-'))
            set_refs(key, [f'{book}/{chapter}/{v}' for v in range(first, last + 1) if f'{book}/{chapter}/{v}' in greek])
    # Independently read against both the frozen WEB and publisher Greek. The
    # English Brenton bridge alone cannot reveal these: its verse markers often
    # agree with WEB while the Greek archive cuts a clause one marker earlier
    # or later. Move exact ranges, never duplicate an entire neighbouring verse.
    def boundary(previous, following, source_reference, anchor):
        offset = greek[source_reference].index(anchor)
        matches = [(target, index, segment) for target in [previous, following]
                   for index, segment in enumerate(mapping[target])
                   if segment['reference'] == source_reference
                   and segment['start'] < offset < segment['end']]
        check(len(matches) == 1, 'Ambiguous reviewed Greek boundary: ' + source_reference)
        target, index, segment = matches[0]
        head, tail = {**segment, 'end': offset}, {**segment, 'start': offset}
        if target == previous:
            mapping[previous][index] = head
            mapping[following].insert(0, tail)
        else:
            mapping[following][index] = tail
            mapping[previous].append(head)

    for previous, following, source_reference, anchor in [
        ('JDT/1/1', 'JDT/1/2', 'JDT/1/2', 'καὶ ᾠκοδόμησεν'),
        ('JDT/1/9', 'JDT/1/10', 'JDT/1/10', 'ἕως τοῦ ἐλθεῖν'),
        ('ESG/9/7', 'ESG/9/8', 'ESG/9/7', 'καὶ Φαραδαθὰ'),
        ('ESG/9/10', 'ESG/9/11', 'ESG/9/11', 'ἐπεδόθη'),
        ('TOB/1/16', 'TOB/1/17', 'TOB/1/17', 'καὶ ἱμάτια τοῖς γυμνοῖς'),
        ('TOB/2/11', 'TOB/2/12', 'TOB/2/11', 'καὶ ἀπέστελλε'),
        ('TOB/3/1', 'TOB/3/2', 'TOB/3/1', 'Δίκαιος εἶ Κύριε'),
        ('TOB/6/16', 'TOB/6/17', 'TOB/6/17', 'καὶ ὀσφρανθήσεται'),
        ('TOB/6/17', 'TOB/7/1', 'TOB/6/17', 'καὶ ἦλθεν εἰς Ἐκβάτανα'),
        ('TOB/7/9', 'TOB/7/10', 'TOB/7/10', 'σοὶ γὰρ καθήκει'),
        ('TOB/8/8', 'TOB/8/9', 'TOB/8/9', 'καὶ ἀναστὰς Ῥαγουὴλ'),
        ('TOB/14/1', 'TOB/14/2', 'TOB/14/1', 'Καὶ ἦν ἐτῶν'),
        ('WIS/2/21', 'WIS/2/22', 'WIS/2/21', 'καὶ οὐκ ἔγνωσαν μυστήρια'),
        ('WIS/3/2', 'WIS/3/3', 'WIS/3/3', 'καὶ ἡ ἀφʼ ἡμῶν'),
        ('WIS/10/13', 'WIS/10/14', 'WIS/10/14', 'καὶ ἐν δεσμοῖς'),
        ('WIS/14/16', 'WIS/14/17', 'WIS/14/17', 'οὓς ἐν ὄψει'),
        ('WIS/17/18', 'WIS/17/19', 'WIS/17/18', 'ἢ κτύπος'),
        ('WIS/18/15', 'WIS/18/16', 'WIS/18/15', 'ξίφος ὀξὺ'),
        ('SIR/34/16', 'SIR/34/17', 'SIR/31/16', 'ἀνυψῶν ψυχὴν'),
        ('SIR/36/6', 'SIR/36/7', 'SIR/33/7', 'ἔγειρον θυμὸν'),
        ('SIR/38/34', 'SIR/39/1', 'SIR/38/34', 'Πλὴν τοῦ ἐπιδόντος'),
        ('SIR/41/18', 'SIR/41/19', 'SIR/41/18', 'καὶ ἀπὸ τόπου'),
        ('BEL/1/20', 'BEL/1/21', 'BEL/1/20', 'συνέλαβε τοὺς ἱερεῖς'),
        ('1MA/8/11', '1MA/8/12', '1MA/8/11', 'μετὰ δὲ τῶν φίλων'),
        ('1MA/9/12', '1MA/9/13', '1MA/9/12', 'Καὶ ἐσάλπισαν οἱ παρὰ Ἰούδα'),
        ('1MA/9/66', '1MA/9/67', '1MA/9/66', 'καὶ ἐξήρξατο τύπτειν'),
        ('1MA/10/75', '1MA/10/76', '1MA/10/75', 'καὶ ἐπολέμησαν αὐτήν'),
        ('2MA/4/27', '2MA/4/28', '2MA/4/28', 'πρὸς τοῦτον'),
        ('2MA/7/8', '2MA/7/9', '2MA/7/9', 'Ἐν ἐσχάτῇ'),
        ('2MA/13/7', '2MA/13/8', '2MA/13/8', 'Ἐπεὶ γὰρ'),
        ('1ES/1/10', '1ES/1/11', '1ES/1/11', 'καὶ κατὰ τὰς μεριδαρχίας'),
        ('1ES/1/12', '1ES/1/13', '1ES/1/12', 'καὶ ἀπήνεγκαν'),
        ('1ES/1/51', '1ES/1/52', '1ES/1/52', 'ἕως οὗ'),
        ('1ES/3/17', '1ES/3/18', '1ES/3/18', 'καὶ ἔφη οὕτως'),
        ('1ES/3/18', '1ES/3/19', '1ES/3/19', 'τὴν διάνοιαν τοῦ τε βασιλέως'),
        ('1ES/5/59', '1ES/5/60', '1ES/5/60', 'ὑμνοῦντες'),
        ('1ES/6/7', '1ES/6/8', '1ES/6/7', 'βασιλεῖ Δαρείῳ χαίρειν'),
        ('1ES/6/8', '1ES/6/9', '1ES/6/8', 'οἰκοδομοῦντας οἶκον'),
        ('1ES/8/19', '1ES/8/20', '1ES/8/19', 'ἕως ἀργυρίου ταλάντων'),
        ('1ES/8/43', '1ES/8/44', '1ES/8/43', 'καὶ Ἀλναθὰν'),
        ('MAN/1/7', 'MAN/1/8', 'MAN/1/7', 'Σὺ, Κύριε,'),
        ('MAN/1/11', 'MAN/1/12', 'MAN/1/11', 'ἡμάρτηκα,'),
        ('MAN/1/12', 'MAN/1/13', 'MAN/1/12', 'Ἀλλʼ αἰτοῦμαι'),
        ('3MA/1/9', '3MA/1/10', '3MA/1/9', 'καὶ τῇ σπουδαιότητι'),
        ('3MA/4/13', '3MA/4/14', '3MA/4/13', 'Ἀπογραφῆναι δὲ'),
        ('3MA/4/17', '3MA/4/18', '3MA/4/17', 'καί περ ὄντων'),
        ('4MA/3/17', '4MA/3/18', '4MA/3/17', 'καὶ τὰς τῶν σωμάτων'),
        ('4MA/4/16', '4MA/4/17', '4MA/4/17', 'συνθέμενον δώσειν'),
        ('4MA/5/1', '4MA/5/2', '4MA/5/2', 'παρεκέλευεν'),
        ('4MA/5/10', '4MA/5/11', '4MA/5/10', 'οὐκ ἐξυπνώσεις'),
        ('4MA/6/12', '4MA/6/13', '4MA/6/12', 'τὰ δὲ ἐν συμπαθείᾳ'),
        ('4MA/6/20', '4MA/6/21', '4MA/6/21', 'καὶ ὑπὸ μὲν τοῦ τυράννου'),
        ('4MA/6/26', '4MA/6/27', '4MA/6/26', 'σὺ οἶσθα, Θεὲ,'),
        ('4MA/8/12', '4MA/8/13', '4MA/8/12', 'μειράκια φοβήθητε'),
        ('4MA/10/9', '4MA/10/10', '4MA/10/10', 'ἡμεῖς μὲν'),
        ('4MA/11/11', '4MA/11/12', '4MA/11/11', 'καλὰς,'),
        ('4MA/12/2', '4MA/12/3', '4MA/12/2', 'ὁρῶν ἤση'),
        ('4MA/16/11', '4MA/16/12', '4MA/16/12', 'Οὐδʼ ἵνα'),
        ('4MA/17/13', '4MA/17/14', '4MA/17/14', 'ὁ τύραννος'),
    ]:
        boundary(previous, following, source_reference, anchor)
    set_refs('SIR/20/2', ['SIR/20/2', 'SIR/20/3'])
    # Four Baruch markers split three Greek bodies; no Greek verse is reused.
    mapping['BAR/4/17'] = [piece(greek, 'BAR/4/17', end=' Ὁ γὰρ')]
    mapping['BAR/4/18'] = [piece(greek, 'BAR/4/17', start='Ὁ γὰρ')]
    set_refs('BAR/4/19', ['BAR/4/18'])
    set_refs('BAR/4/20', ['BAR/4/19', 'BAR/4/20'])
    check(all(k in web and not web[k]['omitted'] for k in mapping), 'Additional mapping fills an omission')
    return mapping


def hebrew_map(hebrew):
    mapping = {}
    mapping['NUM/26/1'] = [piece(hebrew, 'NUM/25/19'), piece(hebrew, 'NUM/26/1')]
    for left, right, anchor in [
        ('1KI/18/33', '1KI/18/34', 'וַ/יֹּ֤אמֶר שְׁנוּ֙'),
        ('1KI/20/2', '1KI/20/3', 'כַּסְפְּ/ךָ֥'),
    ]:
        mapping[left] = [piece(hebrew, left), piece(hebrew, right, end=anchor)]
        mapping[right] = [piece(hebrew, right, start=anchor)]
    anchor = 'וַ/יֹּ֧אמֶר יְהוָ֛ה'
    mapping['1KI/22/21'] = [piece(hebrew, '1KI/22/21', end=anchor)]
    mapping['1KI/22/22'] = [piece(hebrew, '1KI/22/21', start=anchor), piece(hebrew, '1KI/22/22')]
    mapping['1KI/22/43'] = [piece(hebrew, '1KI/22/43'), piece(hebrew, '1KI/22/44')]
    mapping['NEH/7/69'] = [piece(hebrew, 'NEH/7/68')]
    anchor = 'אָשִׁ֥ירָה'
    mapping['PSA/13/5'] = [piece(hebrew, 'PSA/13/6', end=anchor)]
    mapping['PSA/13/6'] = [piece(hebrew, 'PSA/13/6', start=anchor)]
    for psalm in [51, 52, 54, 60]:
        mapping[f'PSA/{psalm}/1'] = [piece(hebrew, f'PSA/{psalm}/3')]
    anchor = 'לוּא־קָרַ֤עְתָּ'
    mapping['ISA/63/19'] = [piece(hebrew, 'ISA/63/19', end=anchor)]
    mapping['ISA/64/1'] = [piece(hebrew, 'ISA/63/19', start=anchor)]
    check(len(mapping) == 17, 'Reviewed Hebrew boundary inventory differs')
    return mapping


def latin_map(web, latin):
    mapping = {}
    for key in web:
        if not key.startswith('2ES/'):
            continue
        _, chapter, verse = key.split('/')
        n = int(verse)
        if chapter == '7' and 36 <= n <= 105:
            continue
        target = f'2ES/7/{n - 70}' if chapter == '7' and n >= 106 else key
        if target in latin:
            mapping[key] = [piece(latin, target)]
    for chapter, first, second, anchor in [
        ('5', '55', '56', 'Et dixi, Rogo Domine,'),
        ('7', '139', '140', 'non fortassis'),
        ('14', '47', '48', 'Et feci sic.'),
    ]:
        source = f'2ES/{chapter}/' + ('69' if chapter == '7' else first)
        mapping[f'2ES/{chapter}/{first}'] = [piece(latin, source, end=anchor)]
        mapping[f'2ES/{chapter}/{second}'] = [piece(latin, source, start=anchor)]
    mapping['2ES/10/59'] = [piece(latin, '2ES/10/59'), piece(latin, '2ES/10/60')]
    for previous, following, anchor in [
        ('2ES/10/7', '2ES/10/8', 'et luget validissime.'),
        ('2ES/10/11', '2ES/10/12', 'Si autem dicis mihi,'),
    ]:
        mapping[previous] = [piece(latin, previous, end=anchor)]
        mapping[following] = [piece(latin, previous, start=anchor), piece(latin, following)]
    mapping['2ES/14/42'] = [piece(latin, '2ES/14/42'), piece(latin, '2ES/14/43', end='ego autem')]
    mapping['2ES/14/43'] = [piece(latin, '2ES/14/43', start='ego autem')]
    check(len(mapping) == 874, 'Mapped Latin IV Esdras inventory differs')
    return mapping


def source_descriptors():
    locked = {s['file']: s for s in locked_sources()}
    review = 'Source-backed parallel-reference alignment with explicit boundary ranges; human linguistic review pending.'
    byz_hash = sha('\n'.join(s['sha256'] for s in locked_sources() if s['file'].startswith('byz/') and s['file'].endswith('.csv')).encode())
    common = {'review': review, 'kind': 'original'}
    greek_nt = {**common, 'id': 'rp2018-byzantine', 'title': 'Robinson–Pierpont Byzantine Greek New Testament (2018)',
        'author': 'Maurice A. Robinson and William G. Pierpont; official ByzTxt repository', 'language': 'grc',
        'url': 'https://github.com/byztxt/byzantine-majority-text/tree/' + BYZ_PIN,
        'rights': 'Public Domain; official source text and code released under CC0 1.0 Universal.',
        'rightsUrl': BYZ_REPO + 'LICENSE', 'sha256': byz_hash,
        'notices': ['Official RP2018 Byzantine witness, updated 20 July 2023. WEB declares a Majority Text basis; RP2018 is a closely related separate edition, not a claim to be the exact historical source of every WEB word.',
                    'Publisher paragraph marks are omitted from the derived reading body. Greek letters, accents, breathings, punctuation and word order remain unchanged.',
                    'SBLGNT is retained as a separate critical witness. WEB omissions remain omissions; the KJV Comma Johanneum is not added to 1 John 5:7–8.']}
    zip_pin = locked['grcbrent_usfx.zip']
    septuagint = {**common, 'id': 'brenton-greek', 'title': 'Brenton Greek Septuagint — surviving textual witness',
        'author': 'Greek Septuagint; compiled by Sir Lancelot C. L. Brenton; eBible.org transcription',
        'language': 'grc', 'url': 'https://ebible.org/grcbrent/', 'rights': 'Public Domain, as explicitly declared in the source archive copr.htm.',
        'rightsUrl': 'https://ebible.org/grcbrent/copyright.htm', 'sha256': zip_pin['sha256'],
        'notices': ['A surviving Greek Septuagint witness, not a reconstructed unique original. Books such as Tobit and Sirach had earlier Semitic forms; the complete Greek transmitted witness is displayed without calling it the lost original.',
                    'Brenton Greek and WEB are separate editions. Corresponding passages can differ in wording, numbers and phrase coverage. A matching reference is not a claim that WEB translates this exact Greek edition.',
                    'Mappings retain exact publisher references and character ranges. Esther additions, Tobit shifts, Sirach displaced sections and the embedded Daniel song are explicitly mapped; no original verse is copied into two English components wholesale.',
                    'USFX verse-body whitespace is normalized to single separators. Footnotes and headings outside verse markers are excluded. Headings included by the publisher inside a verse body remain in the exact source reading and are explicitly noted, including Psalm 151 and nine Sirach section titles; pinned archive bytes remain unchanged.']}
    latin = {**common, 'id': 'clementine-iv-esdras', 'title': 'Latin transmitted IV Esdras — Clementine Vulgate appendix',
        'author': 'Anonymous Latin transmission; Clementine Vulgate appendix; Latin Wikisource contributors',
        'language': 'la', 'url': 'https://la.wikisource.org/w/index.php?title=Vulgata_Clementina/Liber_Quartus_Esdrae&oldid=148869',
        'rights': 'Historical Latin text Public Domain. Wikisource transcription and contributor adaptations available under CC BY-SA; attribution and share-alike retained.',
        'rightsUrl': 'https://creativecommons.org/licenses/by-sa/4.0/', 'sha256': locked['esdras-wikisource.json']['sha256'],
        'notices': ['Surviving Latin textual witness; original-language form does not survive. IV Esdras in this appendix corresponds to the WEB book called 2 Esdras, with explicit boundary and numbering differences.',
                    'This older Clementine witness lacks the restored passage WEB 7:36–105. No Latin is fabricated for those 70 references. The remainder resumes at source 7:36 = WEB 7:106.',
                    'This is a separate transmitted Latin edition with textual variants: for example source 14:44 reads 204 books, where WEB reads 94. It is not presented as the exact Latin underlying WEB.',
                    'Pinned Latin Wikisource revision 148869, dated 23 April 2021. Verse numbers and HTML superscripts are projection markers, not text; internal historical orthography and punctuation are retained.']}
    base = base_module()
    hebrew = next(s for s in base.source_descriptors() if s['id'] == 'oshb-wlc')
    hebrew = {**hebrew, 'id': 'oshb-wlc-boundaries', 'title': 'OSHB/WLC — explicitly mapped Hebrew boundary readings',
        'notices': [*hebrew['notices'], 'These 17 readings use explicitly inspected source-reference character ranges. Psalm superscriptions stay separate; neighbouring source words are not silently copied into both target verses.']}
    originals = [greek_nt, septuagint, latin, hebrew]
    roman = []
    for source in originals:
        latin_script = source['language'] == 'la'
        roman.append({**source, 'id': source['id'] + '-roman', 'kind': 'transliteration',
            'title': ('Latin — already in Roman characters' if latin_script else source['title'] + ' — graphemic Roman aid'),
            'author': 'OpenArtha deterministic derivation; underlying text: ' + source['author'],
            'language': source['language'] + '-Latn', 'sha256': sha(Path(__file__).read_bytes() + Path(__file__).with_name('bible.py').read_bytes()),
            'notices': [('Latin already uses Roman characters; this layer preserves the same source text and does not invent a pronunciation.' if latin_script else base.GREEK_ROMAN_NOTE if source['language'] == 'grc' else base.ROMAN_NOTE), *source['notices']]})
    return originals + roman


def generate():
    verify_inputs()
    base = base_module()
    web = base.frozen_readings('bible', 'bible-web')
    nt, greek, bridge, latin = byzantine(), usfx('grcbrent'), usfx('eng-Brenton'), latin_esdras()
    hebrew, _ = base.hebrew_sources()
    check(len(web) == 37654 and len(nt) == 7953, 'Canonical or Majority Greek inventory differs')
    mappings = {
        'rp2018-byzantine': {k: [piece(nt, k)] for k in web if k in nt and not web[k]['omitted']},
        'brenton-greek': additional_map(web, greek),
        'clementine-iv-esdras': latin_map(web, latin),
        'oshb-wlc-boundaries': hebrew_map(hebrew),
    }
    bodies = {'rp2018-byzantine': nt, 'brenton-greek': greek, 'clementine-iv-esdras': latin,
              'oshb-wlc-boundaries': hebrew}
    languages = {'rp2018-byzantine': 'grc', 'brenton-greek': 'grc', 'clementine-iv-esdras': 'la', 'oshb-wlc-boundaries': 'he'}
    readings, evidence = {}, {}
    for source_id, mapping in mappings.items():
        source, language = bodies[source_id], languages[source_id]
        for key, segments in mapping.items():
            check(key not in readings and key in web and not web[key]['omitted'], 'Duplicate/omitted target: ' + key)
            text = joined(source, segments)
            roman = base.greek_roman(text) if language == 'grc' else base.hebrew_roman(text) if language == 'he' else text
            references = [s['reference'] for s in segments]
            if source_id == 'rp2018-byzantine':
                note = ('Robinson–Pierpont 2018 is a Byzantine/Majority Greek witness, the textual family declared by WEB. '
                        'It is a separate edition; correspondence does not establish an exact word-for-word source relationship. '
                        'The SBL critical Greek witness remains available separately.')
            elif source_id == 'brenton-greek':
                note = ('Surviving Brenton Greek Septuagint witness; earlier Semitic forms of some books do not survive completely. '
                        'This separate Greek edition can differ from WEB in wording, numbers and phrase coverage. '
                        'Explicit mapped source reference(s): ' + ', '.join(references) + '.')
                if key == 'ESG/8/13':
                    note += ' WEB repeats the copy-posting clause; the Greek witness contains it once. The letter and clause are retained without inventing a second Greek copy.'
                if key in GREEK_VARIANT_NOTES:
                    note += ' ' + GREEK_VARIANT_NOTES[key]
                if key in GREEK_INCLUDED_HEADINGS:
                    note += ' Publisher section heading included inside this source verse body: ' + GREEK_INCLUDED_HEADINGS[key] + '. It is retained as source title material, not claimed as matching WEB verse wording.'
            elif source_id == 'clementine-iv-esdras':
                note = ('Surviving Latin textual witness; original-language form does not survive. '
                        'Clementine appendix IV Esdras corresponds to WEB 2 Esdras with edition-specific variants. '
                        'Mapped source reference(s): ' + ', '.join(references) + '. Latin already uses Roman characters.')
                if key == '2ES/14/44':
                    note += ' Textual variant: Latin reads 204 books; WEB reads 94. Neither witness is changed to match the other.'
            else:
                note = ('Explicit Hebrew source boundary mapping: ' + ', '.join(references) + '. '
                        'Only the corresponding source character ranges are joined; no neighbouring clause is presented twice. '
                        'Psalm superscriptions remain separately numbered in the source.')
            metadata = {'language': language, 'sourceReferences': references, 'sourceRanges': segments,
                        'priority': 'preferred', 'alignment': 'explicit-source-range', 'alignmentNote': note}
            readings[key] = {'original': {'text': text, 'sourceId': source_id, **metadata},
                'roman': {'text': roman, 'sourceId': source_id + '-roman', **metadata, 'language': language + '-Latn'},
                'interpretations': [], 'note': note}
            evidence[key] = {'sourceId': source_id, 'sourceRanges': segments,
                'webTextSha256': sha(web[key]['text'].encode()), 'projectedTextSha256': sha(text.encode())}
            # Record the independent publisher English bridge as evidence only.
            # Its verse boundaries sometimes differ from Greek; it is not used
            # to fabricate missing Greek or automatically choose a mapping.
            parallel = [bridge[r] for r in references if r in bridge]
            if parallel:
                evidence[key]['publisherEnglishReferences'] = [r for r in references if r in bridge]
                evidence[key]['publisherEnglishTextSha256'] = sha(' '.join(parallel).encode())
    missing = {}
    primary = json.loads((ROOT / 'corpus/works/bible/records/bible.json').read_text())
    for key, value in web.items():
        if key in readings or primary['readings'][key].get('original'):
            continue
        if value['omitted']:
            reason = 'WEB explicitly marks this verse omitted; no different edition is substituted as its missing body.'
        elif key.startswith('2ES/7/') and 36 <= int(key.split('/')[-1]) <= 105:
            reason = 'The Clementine Latin witness lacks this restored 70-verse passage (WEB 7:36–105). An earlier-language original does not survive. A complete attributable Latin witness remains to be acquired; no text is reconstructed.'
        elif key == 'NEH/7/68':
            reason = 'The selected WLC Hebrew witness has no horses-and-mules verse here. Its Nehemiah 7:68 is WEB 7:69 (camels/donkeys). No Hebrew is copied from the parallel Ezra passage to fabricate this witness.'
        else:
            reason = 'No securely mapped source reading has been acquired for this passage.'
        missing[key] = reason
        readings[key] = {'interpretations': [], 'note': reason}
    # Explicit semantic regression sentinels go beyond equal hashes/inventories.
    sentinels = {'MAT/6/13': 'ἡ βασιλεία καὶ ἡ δύναμις καὶ ἡ δόξα',
        'MAT/5/44': 'εὐλογεῖτε τοὺς καταρωμένους', 'JHN/5/3': 'τὴν τοῦ ὕδατος κίνησιν',
        'MAT/23/13': 'τῶν χηρῶν', 'MAT/23/14': 'κλείετε τὴν βασιλείαν',
        'ACT/19/41': 'ἀπέλυσεν τὴν ἐκκλησίαν', '2CO/13/13': 'Ἀσπάζονται',
        'ROM/14/24': 'Τῷ δὲ δυναμένῳ', '1JN/5/7': 'τρεῖς εἰσὶν οἱ μαρτυροῦντες',
        'TOB/7/1': 'καὶ ἦλθεν εἰς Ἐκβάτανα', 'JDT/1/1': 'ὃς ἐβασίλευσε Μήδων ἐν Ἐκβατάνοις',
        'ESG/9/8': 'Φαραδαθὰ', 'WIS/18/16': 'ξίφος ὀξὺ',
        'SIR/39/1': 'Πλὴν τοῦ ἐπιδόντος τὴν ψυχὴν', 'BAR/4/18': 'Ὁ γὰρ ἐπαγαγὼν τὰ κακὰ',
        'SUS/1/64': 'Δανιὴλ ἐγένετο μέγας', 'BEL/1/21': 'συνέλαβε τοὺς ἱερεῖς',
        '1MA/9/13': 'ἐσάλπισαν οἱ παρὰ Ἰούδα', '2MA/7/8': 'οὗτος τὴν ἑξῆς ἔλαβε βάσανον',
        '1ES/8/20': 'ἕως ἀργυρίου ταλάντων ἑκατὸν', 'MAN/1/8': 'ἐπηγγείλω μετάνοιαν καὶ ἄφεσιν',
        '3MA/4/14': 'Ἀπογραφῆναι δὲ πᾶν τὸ φῦλον', '4MA/6/27': 'σὺ οἶσθα, Θεὲ',
        'LJE/6/73': 'δίκαιος οὐκ ἔχων εἴδωλα', 'PS2/151/1': 'Μικρὸς ἤμην',
        'S3Y/1/30': 'τὸ ὄνομα τῆς δόξης'}
    for key, phrase in sentinels.items():
        check(phrase in readings[key]['original']['text'], 'Semantic transmitted witness sentinel: ' + key)
    check('ἐν τῷ οὐρανῷ' not in readings['1JN/5/7']['original']['text'], 'Comma Johanneum silently added')
    check(set(k for k,v in web.items() if k.split('/')[0] in BYZ_BOOKS and not v['omitted']) == set(mappings['rp2018-byzantine']), 'Non-omitted NT coverage differs')
    source_ids = {s['id'] for s in source_descriptors()}
    for key, reading in readings.items():
        check(bool(reading.get('original')) == bool(reading.get('roman')), 'Unpaired witness: ' + key)
        for layer in ['original', 'roman']:
            if layer in reading:
                check(reading[layer]['sourceId'] in source_ids and reading[layer]['text'].strip(), 'Invalid source layer: ' + key)
    totals = {source_id: len(mapping) for source_id, mapping in mappings.items()}
    coverage = {'canonicalReferences': len(web), 'importedWitnessPairs': sum(totals.values()), 'witnessPairsBySource': totals,
        'remainingWithoutWitness': len(missing), 'genuineWebOmissions': sum(web[k]['omitted'] for k in missing),
        'unacquiredRestoredLatinReferences': sum(k.startswith('2ES/7/') and not web[k]['omitted'] for k in missing),
        'selectedHebrewWitnessOmissions': int('NEH/7/68' in missing), 'withheldMappings': missing,
        'policy': 'Separate attributed transmitted witnesses, no reconstructed lost originals; exact source ranges and edition variants retained. Pinned inputs and semantic boundary sentinels verified; human linguistic review remains pending.'}
    document = {'schemaVersion': 1, 'work': 'bible', 'sources': source_descriptors(), 'readings': readings, 'coverage': coverage}
    OUT.write_text(json.dumps(document, ensure_ascii=False, separators=(',', ':')) + '\n')
    evidence_path = ROOT / 'research/corpus-model/bible-witness-alignment.json'
    evidence_path.write_text(json.dumps({'schemaVersion': 1, 'coverage': coverage, 'mappings': evidence}, ensure_ascii=False, separators=(',', ':')) + '\n')
    report = {'schemaVersion': 1, 'status': 'passed', 'scope': 'offline pinned-source, source-range, semantic sentinel and inventory verification; not blanket linguistic certification',
        'coverage': coverage, 'artifactSha256': sha(OUT.read_bytes()), 'alignmentSha256': sha(evidence_path.read_bytes()),
        'sources': locked_sources(), 'semanticSentinels': sentinels, 'databaseWrites': False}
    (ROOT / 'research/corpus-model/bible-witness-verification.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({k:v for k,v in coverage.items() if k != 'withheldMappings'}, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['acquire', 'generate'])
    args = parser.parse_args()
    if args.command == 'acquire':
        print(json.dumps({'acquired': acquire()}))
    else:
        generate()
