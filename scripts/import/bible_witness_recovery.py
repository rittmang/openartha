#!/usr/bin/env python3
"""Recover securely attributed surviving Latin witness gaps, offline.

The work's source lock pins the 19 source-page scans and the reviewed transcription.
This creates a separate supplemental artifact and never touches a database.
"""
import argparse
import concurrent.futures
import csv
import hashlib
import html
import importlib.util
import io
import json
from pathlib import Path
import re
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / 'work/reading-layers/bible-witnesses'
LOCK = (ROOT / 'corpus/works/bible/sources/bible-witness-recovery.lock.json')
# The lock retains its original transcription file name as provenance; the work
# inventory records the current physical location without changing pinned bytes.
TRANSCRIPT = LOCK.parent / 'bensly-1875-fragment.tsv'
OUT = ROOT / 'corpus/works/bible/records/bible-witness-recovery.json'
REPORT = ROOT / 'research/corpus-model/bible-witness-recovery-verification.json'
IDENTIFIER = 'missingfragmento00bensuoft'
SOURCE_URL = 'https://archive.org/details/' + IDENTIFIER
SOURCE_ID = 'bensly-1875-iv-esdras-fragment'
NEHEMIAH_ID = 'clementine-nehemiah-transmitted-latin'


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
            urllib.request.Request(source['url'], headers={'User-Agent': 'OpenArtha pinned-source acquisition'}), timeout=90).read()
        check(sha(raw) == source['sha256'], 'Pinned source changed: ' + source['file'])
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
        return source['file']
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        return list(pool.map(one, lock()['sources']))


def base_module():
    spec = importlib.util.spec_from_file_location('reading_bible', Path(__file__).with_name('bible.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def transcribed_readings():
    raw = TRANSCRIPT.read_bytes()
    check(sha(raw) == lock()['transcription']['sha256'], 'Reviewed transcription changed; explicit source review and repinning required')
    values = {}
    for row in csv.DictReader(io.StringIO(raw.decode()), delimiter='\t'):
        key, text = row['reference'], row['text']
        check(key not in values, 'Duplicate restored fragment reading: ' + key)
        check(text and text == ' '.join(text.split()), 'Unexpected empty/body whitespace: ' + key)
        pages = [int(n) for n in row['printedPages'].split(',')]
        check(all(55 <= n <= 73 for n in pages), 'Invalid source page: ' + key)
        values[key] = {'text': text, 'printedPages': pages}
    check(set(values) == {f'2ES/7/{n}' for n in range(36, 106)}, 'Restored fragment inventory differs')
    return values


def nehemiah_reading():
    document = json.loads((CACHE / 'clementine-nehemiah-wikisource.json').read_text())
    revision = next(iter(document['query']['pages'].values()))['revisions'][0]
    check(revision['revid'] == 146839, 'Nehemiah Latin revision changed')
    sections = re.split(r'==Caput (\d+)==', revision['*'])[1:]
    chapter = next(content for number, content in zip(sections[::2], sections[1::2]) if number == '7')
    verses = re.split(r'<sup>(\d+)</sup>', chapter)[1:]
    text = next(text for number, text in zip(verses[::2], verses[1::2]) if number == '68')
    text = ' '.join(html.unescape(text).split())
    check(text == 'Equi eorum, septingenti triginta sex : muli eorum, ducenti quadraginta quinque :', 'Nehemiah horses/mules source body differs')
    return text


def source_descriptors():
    review = ('Every verse transcribed against the pinned 1875 printed-page scans and compared with WEB for clause boundaries. '
              'This is a source projection, not a reconstruction or an exact identity assertion between Latin and WEB.')
    original = {'id': SOURCE_ID, 'kind': 'original', 'language': 'la',
        'title': 'Latin transmitted IV Esdras — Bensly 1875 restored fragment',
        'author': 'Robert Lubbock Bensly (editor); Latin text of the Codex Ambianensis; OpenArtha scan transcription',
        'url': SOURCE_URL + '/page/n64/mode/1up',
        'rights': 'Public Domain. Cambridge University Press, 1875; editor Robert Lubbock Bensly died 1893. OpenArtha source transcription released under CC0 1.0.',
        'rightsUrl': 'https://creativecommons.org/publicdomain/zero/1.0/',
        'sha256': lock()['transcription']['sha256'], 'review': review,
        'notices': ['Surviving Latin textual witness; original-language form does not survive. Latin IV Esdras corresponds to the WEB book called 2 Esdras.',
            'Source: R. L. Bensly, The missing fragment of the Latin translation of the fourth book of Ezra (Cambridge, 1875), printed pages 55–73. This is the restored 7:36–105 fragment absent from the older Clementine Vulgate appendix.',
            'A separate transmitted Latin witness, not an invented Hebrew or Greek original and not a claim to be the exact text underlying every WEB phrase. Genuine edition differences remain.',
            'Verse body only: line-wrap hyphens and margin verse numerals are removed; line spaces are joined. Historical wordforms, punctuation, editorial square brackets and daggers remain. Apparatus and English notes stay outside the verse body.',
            'At 7:87 the source prints honoribus with superscript (rr), and its apparatus explicitly records correction to horroribus. The readable body expands the printed correction to horroribus†; the pre-correction reading and source apparatus are retained in the reading metadata.',
            'All 19 printed-page source images and the reviewed transcription are SHA-256 pinned. OCR is retained as source-discovery evidence only; it is not imported as trusted body text.']}
    roman = {**original, 'id': SOURCE_ID + '-roman', 'kind': 'transliteration', 'language': 'la-Latn',
        'title': 'Latin — already in Roman characters (Bensly 1875 fragment)',
        'notices': ['Latin already uses Roman characters; this layer retains the exact same Latin body and does not invent a pronunciation.', *original['notices']]}
    nehemiah = {'id': NEHEMIAH_ID, 'kind': 'original', 'language': 'la',
        'title': 'Latin transmitted Nehemiah 7:68 — Clementine Vulgate II Esdras',
        'author': 'Clementine Vulgate Latin transmission; Latin Wikisource contributors',
        'url': 'https://la.wikisource.org/w/index.php?title=Vulgata_Clementina/Liber_II_Esdrae&oldid=146839',
        'rights': 'Historical Latin text Public Domain. Wikisource transcription and contributor adaptations available under CC BY-SA; attribution and share-alike retained.',
        'rightsUrl': 'https://creativecommons.org/licenses/by-sa/4.0/',
        'sha256': next(s['sha256'] for s in lock()['sources'] if s['file'] == 'clementine-nehemiah-wikisource.json'),
        'review': 'Pinned source marker and complete Latin horses/mules clause independently inspected against WEB Nehemiah 7:68.',
        'notices': ['A surviving Latin textual witness, explicitly displayed as Latin. The selected WLC Hebrew and Brenton Greek witnesses lack the horses-and-mules verse here. No Hebrew or Greek is invented or copied from the parallel in Ezra.',
            'The source title II Esdras denotes Nehemiah; it is distinct from Latin IV Esdras, which WEB calls 2 Esdras.',
            'Clementine II Esdras 7:68 explicitly reads 736 horses and 245 mules, matching this WEB reference. The following Latin 7:69 concerns camels/donkeys and is not substituted.',
            'Pinned Latin Wikisource revision 146839, dated 2 March 2021. Source verse markers are omitted and source whitespace normalized; historical orthography and punctuation are retained.']}
    nehemiah_roman = {**nehemiah, 'id': NEHEMIAH_ID + '-roman', 'kind': 'transliteration', 'language': 'la-Latn',
        'title': 'Latin — already in Roman characters (Nehemiah 7:68)',
        'notices': ['Latin already uses Roman characters; this layer retains the exact same Latin body and does not invent a pronunciation.', *nehemiah['notices']]}
    return [original, roman, nehemiah, nehemiah_roman]


def generate():
    for source in lock()['sources']:
        check(sha((CACHE / source['file']).read_bytes()) == source['sha256'], 'Pinned input differs: ' + source['file'])
    values, web = transcribed_readings(), base_module().frozen_readings('bible', 'bible-web')
    readings = {}
    critical = {
        '2ES/7/39': 'The source supplies [habeat] in editorial square brackets; those brackets are retained.',
        '2ES/7/46': 'The source supplies [de] in editorial square brackets; those brackets are retained.',
        '2ES/7/59': 'The printed dagger before stant is retained as a source critical mark; no unsupported emendation is made.',
        '2ES/7/80': 'This Latin witness ends dolentes semper et tristes, while WEB adds in seven ways before the following enumerated list; that phrase is not back-translated into Latin.',
        '2ES/7/87': 'Printed honoribus with superscript (rr) is expanded to the source-corrected horroribus, explicitly confirmed in Bensly’s apparatus; the dagger is retained. This is a printed manuscript correction, not an OpenArtha conjecture.',
        '2ES/7/95': 'The source’s dagger-enclosed phrase is retained, including its punctuation.',
        '2ES/7/96': 'The source’s editorial supplies [labore] and [quod incipient] and its historical form fruniscentes are retained.',
        '2ES/7/98': 'The source supplies [eius] in editorial square brackets; those brackets are retained.',
        '2ES/7/101': 'This Latin witness states septem diebus once; WEB repeats the seven-day wording in its next clause. No Latin is added to force phrase identity.',
        '2ES/7/104': 'Bensly prints the initial response through vel dominus servum in editorial brackets (historical u-orthography in the body). The bracketed passage is retained as part of this explicitly attributed edition.',
        '2ES/7/105': 'This Latin witness lacks WEB’s in that day, neither shall one lay a burden on another clause. The genuine difference is retained, without invented Latin.'}
    source_inventory = {s.get('printedPage'): s for s in lock()['sources'] if 'printedPage' in s}
    for key, row in values.items():
        check(key in web and not web[key]['omitted'], 'Fragment does not map to non-omitted WEB reading: ' + key)
        text, pages = row['text'], row['printedPages']
        source_reference = key.replace('2ES/', 'Bensly1875-IVEsdras/')
        note = ('Surviving Latin textual witness; original-language form does not survive. '
                f'Bensly 1875 IV Esdras 7:{key.rsplit("/", 1)[1]}, printed pages ' + ', '.join(str(p) for p in pages) + '. '
                'The original-language slot shows this explicitly attributed transmitted Latin witness. '
                'Latin and WEB English are separate witnesses; genuine textual variants and critical marks remain.')
        if key in critical:
            note += ' ' + critical[key]
        metadata = {'priority': 'preferred', 'alignment': 'explicit-source-range', 'alignmentNote': note,
            'sourceReferences': [source_reference], 'printedPages': pages,
            'sourceRanges': [{'reference': source_reference, 'start': 0, 'end': len(text), 'sourceTextSha256': sha(text.encode())}],
            'sourceImages': [{'printedPage': p, 'sha256': source_inventory[p]['sha256'], 'url': source_inventory[p]['url']} for p in pages]}
        if key == '2ES/7/87':
            metadata['printedCorrections'] = [{'before': 'honoribus', 'supralinear': '(rr)', 'after': 'horroribus',
                'apparatus': 'honoribus altered to horroribus', 'printedPage': 65}]
        readings[key] = {'original': {'text': text, 'language': 'la', 'sourceId': SOURCE_ID, **metadata},
            'roman': {'text': text, 'language': 'la-Latn', 'sourceId': SOURCE_ID + '-roman', **metadata},
            'interpretations': [], 'note': note}
    latin_neh = nehemiah_reading()
    note = ('Surviving Latin textual witness, shown as Latin. The selected WLC Hebrew and Brenton Greek witnesses lack the horses-and-mules verse at this location. '
        'Clementine Vulgate II Esdras (Nehemiah) 7:68 preserves the complete 736-horses/245-mules clause. '
        'No Hebrew or Greek is reconstructed or copied from the parallel Ezra passage; Latin already uses Roman characters.')
    metadata = {'priority': 'preferred', 'alignment': 'explicit-source-range', 'alignmentNote': note,
        'sourceReferences': ['Clementine-IIEsdras/7/68'],
        'sourceRanges': [{'reference': 'Clementine-IIEsdras/7/68', 'start': 0, 'end': len(latin_neh), 'sourceTextSha256': sha(latin_neh.encode())}]}
    check('seven hundred thirty-six' in web['NEH/7/68']['text'] and 'two hundred forty-five' in web['NEH/7/68']['text'], 'Nehemiah WEB semantic sentinel differs')
    readings['NEH/7/68'] = {'original': {'text': latin_neh, 'language': 'la', 'sourceId': NEHEMIAH_ID, **metadata},
        'roman': {'text': latin_neh, 'language': 'la-Latn', 'sourceId': NEHEMIAH_ID + '-roman', **metadata},
        'interpretations': [], 'note': note}
    # Independently chosen phrase/boundary checks guard against the bad OCR and
    # the source margin numerals, which appear before the actual verse start.
    checks = {'2ES/7/36': ('Et apparebit lacus tormenti', 'iocunditatis paradisus.'),
        '2ES/7/39': ('Hic talis', 'neque stellas,'), '2ES/7/42': ('Neque meridiem', 'anteposita sunt.'),
        '2ES/7/52': ('Lapides electos', 'fictile abundat.'), '2ES/7/60': ('Sic et a me repromissa creatura', 'nominatum est;'),
        '2ES/7/69': ('Et si non essemus', 'melius fortassis nobis uenisset.'),
        '2ES/7/87': ('Septima uia', 'temporibus iudicari.'), '2ES/7/88': ('Nam eorum', 'uaso corruptibili.'),
        '2ES/7/98': ('Septimus ordo', 'gloriosi mercedem recipere.'), '2ES/7/99': ('Hic ordo', 'qui neglexerint.'),
        '2ES/7/104': ('[Et respondit', 'aut curetur;'), '2ES/7/105': ('Sic numquam nemo', 'iniustitias suas aut iustitias.')}
    for key, (start, end) in checks.items():
        text = readings[key]['original']['text']
        check(text.startswith(start) and text.endswith(end), 'Fragment semantic/boundary sentinel: ' + key)
    check('horroribus†' in readings['2ES/7/87']['original']['text'], 'Printed Latin correction not retained')
    check(len(readings) == 71 and len({r['original']['text'] for r in readings.values()}) == 71, 'Unexpected recovery inventory/duplicates')
    coverage = {'restoredLatinReferences': len(values), 'additionalLatinNehemiahReferences': 1, 'pairedRomanReadings': len(readings),
        'range': 'WEB 2 Esdras 7:36–105 and Nehemiah 7:68', 'originalLanguageReconstruction': False,
        'criticalEditionProjection': True, 'pinnedPrintedPages': len(source_inventory),
        'databaseWrites': False, 'review': 'Every source-page main text scanned visually and all clause boundaries compared with WEB; independent spot review requested.'}
    document = {'schemaVersion': 1, 'work': 'bible', 'sources': source_descriptors(), 'readings': readings, 'coverage': coverage}
    OUT.write_text(json.dumps(document, ensure_ascii=False, separators=(',', ':')) + '\n')
    REPORT.write_text(json.dumps({'schemaVersion': 1, 'status': 'passed', 'coverage': coverage,
        'artifactSha256': sha(OUT.read_bytes()), 'sourceLockSha256': sha(LOCK.read_bytes()),
        'transcription': lock()['transcription'], 'semanticBoundarySentinels': checks,
        'limitations': ['A transmitted Latin critical edition, with original-language form lost.',
            'Latin and WEB preserve genuine differences; filling a reading layer does not assert word-for-word edition identity.',
            'This is a scan-based source projection with recorded editorial marks; not blanket scholarly certification.']}, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(coverage, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['acquire', 'generate'])
    command = parser.parse_args().command
    if command == 'acquire':
        print(json.dumps({'acquired': acquire()}))
    else:
        generate()
