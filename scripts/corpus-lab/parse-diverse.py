#!/usr/bin/env python3
"""Pinned TEI reading projections, not a general TEI implementation.

Original bytes are authoritative. sourceXml is ElementTree's semantic serialization,
not a claim of byte-preserving XML reserialization. No Unicode normalization occurs.
"""
import copy
import hashlib
import json
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path
import xml.etree.ElementTree as ET

TEI = 'http://www.tei-c.org/ns/1.0'
XML_ID = '{http://www.w3.org/XML/1998/namespace}id'
N = {'t': TEI}


def local(element):
    return element.tag.rsplit('}', 1)[-1]


def xml(element):
    clone = copy.deepcopy(element)
    clone.tail = None
    return ET.tostring(clone, encoding='unicode')


def chars(element):
    return ''.join(element.itertext())


def require(condition, message):
    if not condition:
        raise ValueError(message)


def source_record(source):
    return {key: source[key] for key in ['url', 'revision', 'sha256', 'rights', 'rightsUrl', 'localPath']}


def base(source, root, edition_id, work, title, tradition, language):
    header = root.find('t:teiHeader', N)
    require(header is not None, 'Missing source header')
    return {
        'id': edition_id, 'workId': work, 'title': title,
        'tradition': tradition, 'language': language, 'kind': 'root',
        'source': source_record(source),
        'metadata': {
            'sourceHeaderXml': xml(header),
            'sourceXmlRootAttributes': dict(root.attrib),
            'sourceRepository': source['repository'],
            'rightsEvidence': source.get('rightsEvidence'),
            'normalization': 'none; source code points retained',
            'sourceMarkup': 'Original raw bytes retained; per-record sourceXml is XML-semantic serialization, not original byte slices.',
            'verification': 'Structural/source coverage only; no expert textual recension verification.',
        },
        'records': [],
    }


def emit(dataset, key, kind, text, reference=None, metadata=None, references=None):
    record = {'key': key, 'order': len(dataset['records']), 'kind': kind, 'text': text, 'metadata': metadata or {}}
    if reference:
        record['reference'] = reference
    if references:
        record['references'] = references
    dataset['records'].append(record)
    return record


def ref(system, path, label):
    return {'system': system, 'path': path, 'label': label}


def classical(source, root, greek):
    work = 'iliad' if greek else 'aeneid'
    urn = 'urn:cts:greekLit:tlg0012.tlg001.perseus-grc2' if greek else 'urn:cts:latinLit:phi0690.phi003.perseus-lat2'
    dataset = base(source, root, f'{work}-perseus-book1', work, f'{"Iliad" if greek else "Aeneid"} — Perseus complete Book 1', 'Ancient Greek' if greek else 'Ancient Latin', 'grc' if greek else 'la')
    body = root.find('t:text/t:body', N)
    require(body is not None, 'Missing classical body')
    books = [element for element in body.iter() if local(element) == 'div' and element.get('type') == 'textpart' and element.get('subtype', '').lower() == 'book']
    require(len(books) == (24 if greek else 12), 'Unexpected source book count')
    book = next((item for item in books if item.get('n') == '1'), None)
    require(book is not None, 'Missing complete first book')
    allowed = {'div', 'l', 'q', 'milestone', 'del'}
    require(set(local(item) for item in book.iter()) <= allowed, 'Unsupported classical first-book markup')
    lines = list(book.iter(f'{{{TEI}}}l'))
    count = 611 if greek else 756
    require([item.get('n') for item in lines] == [str(n) for n in range(1, count + 1)], 'Noncontinuous/missing/duplicate classical line numbers')
    parent = {child: item for item in book.iter() for child in item}
    card = None
    markers = []
    for item in book.iter():
        tag = local(item)
        if tag == 'milestone':
            ancestor = parent.get(item)
            inside_line = False
            while ancestor is not None and ancestor is not book:
                if local(ancestor) == 'l':
                    inside_line = True
                    break
                ancestor = parent.get(ancestor)
            if inside_line:
                continue
            if item.get('unit') == 'card':
                card = item.get('n')
            markers.append(dict(item.attrib))
        if tag != 'l':
            continue
        ancestors = []
        ancestor = parent.get(item)
        while ancestor is not None and ancestor is not book:
            ancestors.insert(0, {'tag': local(ancestor), 'attributes': dict(ancestor.attrib)})
            ancestor = parent.get(ancestor)
        number = item.get('n')
        for milestone in item.iter(f'{{{TEI}}}milestone'):
            if milestone.get('unit') == 'card':
                card = milestone.get('n')
            markers.append(dict(milestone.attrib))
        text = chars(item).strip()
        require(bool(text), 'Empty classical line')
        metadata = {'sourceXml': xml(item), 'sourceAttributes': dict(item.attrib), 'ancestorContexts': ancestors, 'sourceMilestonesBeforeOrWithinLine': markers}
        metadata['deletedReadingsRetained'] = len(list(item.iter(f'{{{TEI}}}del')))
        # Numbered lines deliberately include source-marked del text, with markup intact.
        extra = [ref(f'{work}-perseus-card', ['1', card], f'1:{card}')] if card is not None else []
        emit(dataset, f'{urn}:1.{number}', 'text', text, ref(f'{work}-book-line', ['1', number], f'1.{number}'), metadata, extra)
        markers = []
    compact = lambda value: ''.join(value.split())
    require(compact(chars(book)) == compact(''.join(record['text'] for record in dataset['records'])), 'Unaccounted classical book characters')
    dataset['metadata'].update({
        'coverage': {'scope': 'complete Book 1 only', 'book': '1', 'lines': count, 'sourceBooks': len(books), 'sourceTotalLines': len(list(body.iter(f'{{{TEI}}}l'))), 'sourceBookMarkupCounts': dict(Counter(local(item) for item in book.iter()))},
        'editionUrn': urn,
        'parsingLimitations': ['Full source XML is cached; only explicitly scoped Book 1 is semantically imported.', 'Reading text includes source-marked deletions; del markup and line-level deletion counts remain explicit. It is not a corrected critical reading.', 'Quotation contexts and milestone attributes are retained; no speaker identity or apparatus assertions are inferred.', 'Element-boundary XML formatting whitespace is trimmed; Greek combining characters and source spelling are unchanged.'],
    })
    return dataset


def chinese(source, root):
    dataset = base(source, root, 'diamond-cbeta-t235', 'diamond-sutra-kumarajiva', 'Diamond Sutra — CBETA T08 no. 235, complete', 'Buddhist/Chinese', 'lzh-Hant')
    body = root.find('t:text/t:body', N)
    back = root.find('t:text/t:back', N)
    require(body is not None and back is not None, 'Missing Chinese body or apparatus')
    require(root.get(XML_ID) == 'T08n0235', 'Unexpected Chinese edition identity')
    allowed = {'body', 'milestone', 'lb', 'docNumber', 'juan', 'mulu', 'jhead', 'title', 'anchor', 'byline', 'div', 'p', 'head', 'pb', 'lg', 'l', 'caesura'}
    require(set(local(item) for item in body.iter()) <= allowed, 'Unsupported Chinese body markup')
    current = None
    buffers = []
    events = []
    all_characters = []
    contexts = []
    line_contexts = []
    line_records = []
    anchors = {}

    def finish():
        nonlocal buffers, events, line_contexts
        if current is None:
            require(not ''.join(buffers).strip(), 'Chinese text before first reliable line coordinate')
            buffers = []
            events = []
            return
        text = ''.join(buffers).replace('\n', '').replace('\r', '').strip()
        match = re.fullmatch(r'(\d{4})([abc])(\d{2})', current)
        require(match is not None, 'Malformed Taishō physical line')
        page, column, line = match.groups()
        kinds = {context['tag'] for context in line_contexts}
        kind = 'heading' if kinds & {'jhead', 'title', 'head'} else 'paratext' if kinds & {'docNumber', 'byline'} else 'text'
        record = emit(dataset, f'T08n0235_{current}', kind, text, ref('taisho-collection-page-line', ['T', '08', '0235', page, column, line], f'T08n0235_p{current}'), {
            'sourceLine': current, 'xmlEvents': events, 'sourceContexts': line_contexts,
            'emptyPhysicalLine': not bool(text), 'allowEmpty': not bool(text), 'projection': 'source-punctuated',
        })
        line_records.append(record)
        buffers, events, line_contexts = [], [], []

    def add_text(text):
        if text:
            buffers.append(text)
            all_characters.append(text)

    def walk(element):
        nonlocal current, line_contexts
        tag = local(element)
        if tag == 'lb':
            require(element.get('ed') == 'T', 'Unsupported Chinese line-number edition')
            finish()
            current = element.get('n')
            line_contexts = copy.deepcopy(contexts)
        events.append({'event': 'start', 'tag': element.tag, 'attributes': dict(element.attrib)})
        if tag == 'anchor':
            identity = element.get(XML_ID)
            require(identity and identity not in anchors, 'Missing/duplicate Chinese source anchor')
            anchors[identity] = current
        context = {'tag': tag, 'attributes': dict(element.attrib)}
        contexts.append(context)
        if current and tag not in {'lb', 'anchor', 'pb', 'milestone'}:
            line_contexts.append(context)
        add_text(element.text)
        for child in element:
            walk(child)
            add_text(child.tail)
        events.append({'event': 'end', 'tag': element.tag})
        contexts.pop()

    walk(body)
    finish()
    expected_lines = [item.get('n') for item in body.iter(f'{{{TEI}}}lb')]
    require(len(expected_lines) == 342 and len(set(expected_lines)) == 342, 'Chinese physical-line coverage changed')
    require([record['metadata']['sourceLine'] for record in line_records] == expected_lines, 'Chinese line order changed')
    require(expected_lines[0] == '0748c15' and expected_lines[-1] == '0752c07', 'Chinese complete text endpoints changed')
    require(chars(body) == ''.join(all_characters), 'Unaccounted Chinese source character data')
    gaiji = {}
    for char in root.findall('.//t:charDecl/t:char', N):
        gaiji[char.get(XML_ID)] = {'attributes': dict(char.attrib), 'sourceXml': xml(char), 'mappings': [dict(mapping.attrib, text=chars(mapping)) for mapping in char.findall('t:mapping', N)]}
    back_counts = Counter(local(element) for element in back.iter())
    require(back_counts['app'] == 30 and back_counts['note'] == 75 and back_counts['tt'] == 5, 'Chinese apparatus/note coverage changed')
    represented = []
    for section_no, section in enumerate(back):
        require(local(section) == 'div', 'Unsupported Chinese back section')
        for child_no, child in enumerate(section):
            if local(child) == 'head':
                emit(dataset, f'back-{section_no}-heading-{child_no}', 'heading', chars(child).strip(), metadata={'sourceXml': xml(child), 'backSectionType': section.get('type')})
                represented.append(child)
                continue
            require(local(child) == 'p' and not (child.text or '').strip(), 'Unsupported Chinese back paragraph')
            for item_no, item in enumerate(child):
                tag = local(item)
                require(tag in {'app', 'tt', 'note'}, f'Unsupported Chinese back record: {tag}')
                require(not (item.tail or '').strip(), 'Unaccounted Chinese back inter-record text')
                source_attrs = dict(item.attrib)
                anchor = source_attrs.get('from', source_attrs.get('target', '')).removeprefix('#')
                line = anchors.get(anchor)
                metadata = {'sourceXml': xml(item), 'sourceAttributes': source_attrs, 'backSectionType': section.get('type'), 'sourceElement': tag}
                if anchor:
                    metadata['sourceTargetAnchor'] = anchor
                    metadata['sourceTargetLine'] = line
                    metadata['sourceTargetEndLine'] = anchors.get(source_attrs.get('to', '').removeprefix('#'))
                if tag == 'app':
                    metadata['readings'] = [{'role': local(reading), 'attributes': dict(reading.attrib), 'sourceXml': xml(reading)} for reading in item]
                glyphs = [{'ref': glyph.get('ref'), 'sourceCodepoints': [f'U+{ord(char):04X}' for char in chars(glyph)]} for glyph in item.iter(f'{{{TEI}}}g')]
                if glyphs:
                    require(all(glyph['ref'].removeprefix('#') in gaiji for glyph in glyphs), 'Unresolved Chinese gaiji')
                    metadata['gaiji'] = glyphs
                reference = ref('cbeta-source-annotation', [section.get('type'), item.get(XML_ID) or str(item_no)], f'{section.get("type")}:{item.get(XML_ID) or item_no}')
                targets = []
                if line:
                    match = re.fullmatch(r'(\d{4})([abc])(\d{2})', line)
                    targets.append(dict(ref('taisho-collection-page-line', ['T', '08', '0235', *match.groups()], f'T08n0235_p{line}'), workId=dataset['workId'], relation='comments_on', coverage='line-containing-source-start-anchor'))
                record = emit(dataset, f'back-{section_no}-{item.get(XML_ID) or item_no}', 'note', chars(item).strip(), reference, metadata)
                if targets:
                    record['targets'] = targets
                represented.append(item)
    compact = lambda value: ''.join(value.split())
    require(compact(chars(back)) == compact(''.join(chars(item) for item in represented)), 'Unaccounted Chinese apparatus characters')
    dataset['metadata'].update({
        'coverage': {'scope': 'complete work T08n0235, including complete back apparatus', 'juan': 1, 'bodyPhysicalLines': 342, 'firstLine': expected_lines[0], 'lastLine': expected_lines[-1], 'bodyAnchors': len(anchors), 'apparatusEntries': 30, 'sourceNotesIncludingNested': 75, 'bilingualEntries': 5, 'gaijiOccurrences': back_counts['g'], 'gaijiDefinitions': len(gaiji), 'bodyParagraphs': 125, 'sourceBackMarkupCounts': dict(back_counts)},
        'gaijiDefinitions': gaiji,
        'sourceAnchorLines': anchors,
        'parsingLimitations': ['Taishō body line addresses are imported independently of logical paragraphs; ordered XML events preserve crossing paragraph/line structure.', 'This source is punctuated. The separate unpunctuated edition is an explicitly derived search/reading projection, not an unpunctuated historical witness.', 'Apparatus entries preserve grouped readings, witness/resp/from/to attributes and gaiji. They are not promoted into independently verified scholarly assertions.', 'Back-note text concatenates source descendants for discovery; sourceXml and structured readings preserve the exact reading alternatives. The display string is not a chosen critical reading.', 'Gaiji PUA code points are preserved without substituting the header normalized form; no IVS occurs in this source.', 'Headers retain CBETA noncommercial restrictions. All generated content is local research only.'],
    })
    derived = base(source, root, 'diamond-cbeta-t235-unpunctuated-derived', 'diamond-sutra-kumarajiva', 'Diamond Sutra — derived unpunctuated body reading (not a historical witness)', 'Buddhist/Chinese', 'lzh-Hant')
    derived['metadata'].update({
        'coverage': {'scope': 'complete 342-line body projection only; apparatus retained in source-punctuated edition', 'bodyPhysicalLines': 342},
        'derivedFromEdition': dataset['id'],
        'derivation': {'policy': 'Remove Unicode punctuation-category code points only; retain letters, symbols, whitespace, numbers and all other code points. No traditional/simplified conversion.', 'unicodeVersion': unicodedata.unidata_version},
        'parsingLimitations': ['A deterministic modern projection, not an imported unpunctuated historical witness.', 'Punctuation removal cannot be inverted from this projection alone; source-punctuated edition and exact XML remain authoritative.'],
    })
    for original in line_records:
        text = ''.join(char for char in original['text'] if not unicodedata.category(char).startswith('P'))
        emit(derived, original['key'], original['kind'], text, copy.deepcopy(original['reference']), {'sourceRecordKey': original['key'], 'removedPunctuationCount': len(original['text']) - len(text), 'projection': 'derived-unpunctuated', 'emptyPhysicalLine': not bool(text), 'allowEmpty': not bool(text)})
    require(any(record['metadata']['removedPunctuationCount'] > 0 for record in derived['records']), 'Unpunctuated projection did not exercise punctuation')
    require(any(record['metadata'].get('gaiji') for record in dataset['records']), 'Gaiji were not imported into note records')
    return [dataset, derived]


def main():
    lock = json.loads(Path(sys.argv[1]).read_text())
    sources = {source['id']: source for source in lock['sources']}
    roots = {}
    for name in ['iliad', 'aeneid', 'diamond']:
        source = sources[name]
        data = Path(source['localPath']).read_bytes()
        require(hashlib.sha256(data).hexdigest() == source['sha256'], f'Integrity failure: {name}')
        roots[name] = ET.fromstring(data)
    datasets = [classical(sources['iliad'], roots['iliad'], True), classical(sources['aeneid'], roots['aeneid'], False), *chinese(sources['diamond'], roots['diamond'])]
    for dataset in datasets:
        keys = [record['key'] for record in dataset['records']]
        require(len(set(keys)) == len(keys), f'Duplicate record keys in {dataset["id"]}')
    print(json.dumps(datasets, ensure_ascii=False, separators=(',', ':')))


if __name__ == '__main__':
    main()
