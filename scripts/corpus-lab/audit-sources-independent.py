#!/usr/bin/env python3
"""Independent raw XML -> read-only SQLite audit; standard library only.

Does not invoke or import an adapter, model, export function, or adapter verifier.
Expected bodies/counts come directly from pinned upstream XML, not its projected
JSON. Use: python3 scripts/corpus-lab/audit-sources-independent.py [database]
"""
import collections
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import sys
import unicodedata
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
DATABASE = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'work/corpus-model/reading.sqlite'
DB = sqlite3.connect(f'file:{DATABASE.resolve()}?mode=ro', uri=True)
DB.row_factory = sqlite3.Row
N = {'t': 'http://www.tei-c.org/ns/1.0', 'o': 'http://www.bibletechnologies.net/2003/OSIS/namespace'}
XML_ID = '{http://www.w3.org/XML/1998/namespace}id'
RESULT = {'method': 'Independent stdlib XML parsing and direct read-only SQL; no adapter/model oracle', 'checks': 0, 'sources': {}}
LOCKED = {}


def check(condition, message):
    RESULT['checks'] += 1
    if not condition:
        raise AssertionError(message)


def compact(text):
    return ''.join(text.split())


def chars(element):
    return ''.join(element.itertext())


def substantive(element):
    return ''.join(t for t in element.itertext() if t.strip())


def local(element):
    return element.tag.rsplit('}', 1)[-1]


def sha(data):
    return hashlib.sha256(data if isinstance(data, bytes) else data.encode()).hexdigest()


def metadata(value):
    return json.loads(value)


def edition(name):
    revision = DB.execute('SELECT * FROM revisions WHERE edition_id=?', (name,)).fetchone()
    check(revision is not None, f'Missing edition {name}')
    records = [dict(row) for row in DB.execute('SELECT * FROM units WHERE revision_id=? ORDER BY ordinal', (revision['id'],))]
    for record in records:
        record['meta'] = metadata(record['metadata_json'])
    check(len(records) == revision['record_count'], f'Wrong declared record count {name}')
    source = json.loads(revision['source_json'])
    path = ROOT / source['localPath']
    check(sha(path.read_bytes()) == source['sha256'], f'Source checksum differs {name}')
    check(bool(source['rights']) and bool(source['rightsUrl']), f'Missing source rights {name}')
    locked = LOCKED[source['localPath']]
    for key in ['sha256', 'revision', 'rights', 'rightsUrl', 'url']:
        check(source[key] == locked[key], f'Revision lost locked source evidence {name}/{key}')
    meta = metadata(revision['metadata_json'])
    if 'sourceHeaderXml' in meta:
        original = ET.parse(path).getroot().find('t:teiHeader',N)
        check(semantic_xml(original) == semantic_xml(ET.fromstring(meta['sourceHeaderXml'])), f'Intact TEI source header {name}')
    return revision, records, source, meta


def slices(revision, system, path):
    rows = DB.execute('''SELECT u.text,z.start_offset,z.end_offset,z.state,u.kind,u.source_key
      FROM reference_entries r JOIN realizations z ON z.reference_id=r.id JOIN units u ON u.id=z.unit_id
      WHERE r.work_id=? AND r.system=? AND r.path_json=? AND z.revision_id=? ORDER BY u.ordinal,z.ref_ordinal''',
      (revision['work_id'], system, json.dumps(path, separators=(',', ':'), ensure_ascii=False), revision['id'])).fetchall()
    return [(row['text'].encode('utf-16-le')[2*row['start_offset']:2*row['end_offset']].decode('utf-16-le'), dict(row)) for row in rows]


def semantic_xml(element):
    return (element.tag, dict(element.attrib), element.text or '',
            [(semantic_xml(child), child.tail or '') for child in element])


def audit_web():
    revision, records, source, meta = edition('bible-web-usfx')
    root = ET.parse(ROOT / source['localPath']).getroot()
    books = root.findall('book')
    raw = ''.join(substantive(book) for book in books)
    check(raw == ''.join(row['text'] for row in records), 'WEB substantive source text lost/reordered')
    expected = collections.OrderedDict()
    notes = []
    printed = []
    for book in books:
        state = {'chapter': None, 'verse': None, 'printed': None}

        def text(value):
            if value and value.strip() and state['verse']:
                expected[(book.get('id'), state['chapter'], state['verse'])].append(value)

        def visit(node):
            tag = node.tag
            if tag == 'c':
                state.update(chapter=node.get('id'), verse=None, printed=None)
            elif tag == 'v':
                state.update(verse=node.get('id'), printed=None)
                key = (book.get('id'), state['chapter'], state['verse'])
                check(key not in expected, f'Duplicate raw WEB marker {key}')
                expected[key] = []
            elif tag == 've':
                state.update(verse=None, printed=None)
            elif tag in ('f', 'x'):
                notes.append((tag, tuple(sorted(node.attrib.items())), substantive(node)))
            elif tag == 'vp':
                state['printed'] = substantive(node)
                printed.append(((book.get('id'), state['chapter'], state['verse']), state['printed']))
            elif tag != 'cp':
                text(node.text)
                for child in node:
                    visit(child)
                    text(child.tail)
        visit(book)
    check(len(books) == 86 and sum(bool(list(book.iter('v'))) for book in books) == 84, 'WEB book scope')
    check(len(expected) == 37654, 'WEB verse marker count')
    omissions = []
    for path, values in expected.items():
        found = slices(revision, 'bible-web', list(path))
        check(bool(found), f'WEB verse marker not queryable {path}')
        check(''.join(value for value, _ in found) == ''.join(values), f'WEB verse body/citation mismatch {path}')
        if not values:
            omissions.append('.'.join(path))
            check(all(row['state'] == 'omitted' for _, row in found), f'WEB omitted verse confused {path}')
        if '-' in path[2]:
            first,last = map(int,path[2].split('-'))
            for number in range(first,last+1):
                grouped=slices(revision,'bible-web',[path[0],path[1],str(number)])
                check(''.join(value for value,_ in grouped)==''.join(values),f'WEB grouped verse body {path}/{number}')
                check(all(row['state']==('partial' if values else 'omitted') for _,row in grouped),f'WEB grouped verse state {path}/{number}')
    imported_notes = [(row['meta']['sourceElement'], tuple(sorted(row['meta']['attributes'].items())), row['text']) for row in records if row['kind'] == 'note']
    check(notes == imported_notes, 'WEB ordered note values or attributes differ')
    check(len(notes) == 2872 and len(printed) == 2, 'WEB notes/printed numbering count')
    check(len([r for r in records if r['meta'].get('isVerseNumberMarker')]) == 2, 'WEB printed markers absent')
    for path, label in printed:
        rows = slices(revision, 'bible-web-printed', [path[0], path[1], label])
        check(bool(rows) and all(row['kind'] != 'note' for _, row in rows), f'WEB printed text reference invalid {path}')
        check(''.join(value for value,_ in rows)==''.join(expected[path]),f'WEB printed reference body mismatch {path}')
    RESULT['sources']['web'] = {'bookContainers': len(books), 'scripturalBooks': 84, 'chapterMarkers': len(list(root.iter('c'))), 'verseMarkers': len(expected), 'noteCounts': dict(collections.Counter(n[0] for n in notes)), 'printedNumbers': printed, 'omissions': omissions, 'substantiveTextSha256': sha(raw), 'records': len(records), 'bodyAndNotesExactlyAccounted': True}


def audit_quran():
    revision, records, source, meta = edition('quran-tanzil-uthmani')
    raw = (ROOT / source['localPath']).read_text()
    root = ET.fromstring(raw)
    divisions = ET.parse(ROOT / 'work/corpus-model/sources/abrahamic/quran-data.xml').getroot()
    by_key = {r['source_key']: r for r in records}
    ayahs, basmalas = [], []
    ordered = []
    for sura in root:
        for aya in sura:
            path = [sura.get('index'), aya.get('index')]
            key = ':'.join(path)
            check(by_key[key]['text'] == aya.get('text'), f'Quran exact attribute value {key}')
            check([v for v, _ in slices(revision, 'quran-kufan', path)] == [aya.get('text')], f'Quran citation {key}')
            ayahs.append(aya.get('text'))
            ordered.append(tuple(map(int, path)))
            if 'bismillah' in aya.attrib:
                basmala = by_key[f'{path[0]}:basmala']
                check(basmala['text'] == aya.get('bismillah') and basmala['kind'] == 'paratext', f'Quran basmala {key}')
                count = DB.execute('SELECT count(*) FROM realizations WHERE unit_id=?', (basmala['id'],)).fetchone()[0]
                check(count == 0, f'Basmala invented numbered citation {key}')
                basmalas.append(int(path[0]))
    check(len(root) == 114 and len(ayahs) == 6236 and len(basmalas) == 112, 'Quran raw counts')
    check(basmalas == [s for s in range(2, 115) if s != 9], 'Quran basmala distribution')
    for container, system in [('juzs','juz'), ('hizbs','hizb-quarter'), ('manzils','manzil'), ('rukus','ruku'), ('pages','madani-page')]:
        boundaries = list(divisions.find(container))
        for index, boundary in enumerate(boundaries):
            first = (int(boundary.get('sura')), int(boundary.get('aya')))
            last = (int(boundaries[index+1].get('sura')),int(boundaries[index+1].get('aya'))) if index+1 < len(boundaries) else (115,1)
            expected = [ayahs[i] for i, coordinate in enumerate(ordered) if first <= coordinate < last]
            got = [value for value, _ in slices(revision, f'quran-tanzil-{system}', [boundary.get('index')])]
            check(got == expected, f'Quran {system} membership {boundary.get("index")}')
    notice = re.search(r'<!--(.*?)-->', raw, re.S).group(1)
    check(meta['copyrightNotice'] == notice, 'Exact Tanzil notice absent')
    check(meta['surahs']==[dict(item.attrib) for item in divisions.find('suras')],'Quran surah metadata exact')
    check(meta['sourceDivisions']=={item.tag:[dict(e.attrib) for e in item] for item in divisions if item.tag!='suras'},'Quran all source metadata exact')
    RESULT['sources']['quran'] = {'surahs': len(root), 'ayahs':len(ayahs), 'basmalas':len(basmalas), 'exactTextSha256':sha('\n'.join(ayahs)), 'divisionMembershipsChecked': {s:len(divisions.find(s)) for s in ['juzs','hizbs','manzils','rukus','pages']}, 'noticeExact':True}


def audit_classical(name):
    revision, records, source, meta = edition(f'{name}-perseus-book1')
    root = ET.parse(ROOT / source['localPath']).getroot()
    body = root.find('t:text/t:body', N)
    books = [e for e in body.iter() if local(e)=='div' and e.get('subtype','').lower()=='book' and e.get('n')]
    book = next(e for e in books if e.get('n')=='1')
    lines = list(book.iter(f'{{{N["t"]}}}l'))
    check(len(lines) == len(records), f'{name} line count')
    for line, row in zip(lines, records):
        check(chars(line).strip() == row['text'], f'{name} exact line {line.get("n")}')
        check(semantic_xml(line) == semantic_xml(ET.fromstring(row['meta']['sourceXml'])), f'{name} line XML semantics')
        check([v for v,_ in slices(revision, f'{name}-book-line', ['1',line.get('n')])] == [row['text']], f'{name} citation')
    check(compact(chars(book)) == compact(''.join(r['text'] for r in records)), f'{name} unmodeled Book 1 text')
    RESULT['sources'][name] = {'scope':'complete Book 1 only', 'importedLines':len(lines), 'rawSourceBooks':len(books), 'rawSourceTotalLines':len(list(body.iter(f'{{{N["t"]}}}l'))), 'combiningCharactersRetained':sum(bool(unicodedata.combining(c)) for row in records for c in row['text']), 'precomposedDiacriticsRetained':sum(unicodedata.normalize('NFD',c)!=c for row in records for c in row['text']), 'deletedElementsRetained':sum(local(e)=='del' for e in book.iter())}


def audit_chinese():
    revision, records, source, meta = edition('diamond-cbeta-t235')
    root = ET.parse(ROOT / source['localPath']).getroot()
    body = root.find('t:text/t:body', N)
    back = root.find('t:text/t:back', N)
    expected = collections.OrderedDict()
    current = [None]
    anchors = {}

    def node_text(value):
        if current[0] is not None and value:
            expected[current[0]].append(value)
        elif value:
            check(not value.strip(), 'Chinese substantive text before first line')

    def visit(node):
        if local(node)=='lb':
            current[0]=node.get('n')
            expected[current[0]]=[]
        if local(node)=='anchor':
            anchors[node.get(XML_ID)]=current[0]
        node_text(node.text)
        for child in node:
            visit(child)
            node_text(child.tail)
    visit(body)
    body_records = [r for r in records if r['source_key'].startswith('T08n0235_')]
    check(len(expected)==342 and len(body_records)==342,'Chinese physical line count')
    for (coordinate,values),row in zip(expected.items(),body_records):
        value=''.join(values).replace('\n','').replace('\r','').strip()
        check(row['text']==value, f'Chinese exact line {coordinate}')
        path=['T','08','0235',coordinate[:4],coordinate[4],coordinate[5:]]
        check([v for v,_ in slices(revision,'taisho-collection-page-line',path)]==[value],f'Chinese line citation {coordinate}')
    source_entries = [item for section in back for paragraph in section for item in ([paragraph] if local(paragraph)=='head' else list(paragraph))]
    back_records = [r for r in records if r['source_key'].startswith('back-')]
    check(len(source_entries)==len(back_records),'Chinese back record count')
    for original,row in zip(source_entries,back_records):
        check(chars(original).strip()==row['text'],'Chinese apparatus text')
        check(semantic_xml(original)==semantic_xml(ET.fromstring(row['meta']['sourceXml'])),'Chinese apparatus XML semantics')
        anchor=original.get('from',original.get('target','')).removeprefix('#')
        if anchor in anchors:
            targets = list(DB.execute('SELECT * FROM relations WHERE unit_id=?',(row['id'],)))
            check(len(targets)==1,'Chinese anchored apparatus lacks queryable target')
            check(row['meta']['sourceTargetLine']==anchors[anchor],'Chinese apparatus target line wrong')
    original_header=root.find('t:teiHeader',N)
    check(semantic_xml(original_header)==semantic_xml(ET.fromstring(meta['sourceHeaderXml'])),'Chinese intact rights header not retained')
    _,derived,derived_source,derived_meta=edition('diamond-cbeta-t235-unpunctuated-derived')
    check(len(derived)==342,'Chinese derived count')
    for original,row in zip(body_records,derived):
        check(row['text']==''.join(c for c in original['text'] if not unicodedata.category(c).startswith('P')),'Chinese derived punctuation policy')
    RESULT['sources']['diamond']={'physicalLines':342,'firstLine':next(iter(expected)),'lastLine':next(reversed(expected)),'backRecords':len(back_records),'apparatusEntries':sum(local(e)=='app' for e in back.iter()),'notesIncludingNested':sum(local(e)=='note' for e in back.iter()),'bilingualEntries':sum(local(e)=='tt' for e in back.iter()),'gaijiOccurrences':sum(local(e)=='g' for e in back.iter()),'anchors':len(anchors),'completeHeaderRetained':True,'derivedUnpunctuatedProjection':342,'rights':'noncommercial; local research only'}


for lockfile in ['abrahamic/sources.lock.json','diverse/source-lock.json']:
    for source in json.loads((ROOT/'work/corpus-model/sources'/lockfile).read_text())['sources']:
        check(sha((ROOT/source['localPath']).read_bytes())==source['sha256'],f'Locked source/evidence bytes differ: {source["id"]}')
        LOCKED[source['localPath']]=source
RESULT['lockedSourceAndEvidenceFilesChecked']=len(LOCKED)
check(not DB.execute("SELECT id FROM works WHERE id IN ('hebrew-bible','ashtavakragita')").fetchall(),
      'Removed standalone works remain stored')
audit_web()
audit_quran()
audit_classical('iliad')
audit_classical('aeneid')
audit_chinese()
RESULT['databaseCounts']={table:DB.execute(f'SELECT count(*) FROM {table}').fetchone()[0] for table in ['works','revisions','units','reference_entries','realizations','relations']}
RESULT['status']='passed'
print(json.dumps(RESULT,ensure_ascii=False,indent=2))
