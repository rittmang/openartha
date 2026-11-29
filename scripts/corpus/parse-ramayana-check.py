"""Exact local structural projections; not a critical-edition adjudication."""
import collections
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
DIRECTORY = ROOT / 'work/corpus-model/sources/ramayana-check'
LOCK = json.loads((ROOT / 'research/corpus-model/ramayana-sources.lock.json').read_text())
NS = {'t': 'http://www.tei-c.org/ns/1.0'}
XML_ID = '{http://www.w3.org/XML/1998/namespace}id'


def source(filename):
    entry = next(item for item in LOCK if item['file'] == filename)
    return {**{key: entry[key] for key in ['url', 'sha256', 'revision', 'rights']},
            'localPath': str((DIRECTORY / filename).relative_to(ROOT))}


def offset(text, position):
    return len(text[:position].encode('utf-16-le')) // 2


def reference(system, path, **extra):
    return {'system': system, 'path': path, **extra}


tree = ET.parse(DIRECTORY / 'valmiki-gretil.xml').getroot()
body = tree.find('t:text/t:body', NS)
assert body is not None
assert {element.tag.rsplit('}', 1)[-1] for element in body.iter()} == {'body', 'div', 'lg', 'l', 'seg'}
records = []
kandas = collections.Counter()
sargas = set()
for division in body.findall('.//t:div[@type="kāṇḍa"]', NS):
    for group in division.findall('t:lg', NS):
        key = group.get(XML_ID)
        match = re.fullmatch(r'R_([1-7])\.(\d{3})\.(\d{3})', key)
        assert match and division.get('n') == match[1]
        path = [str(int(part)) for part in match.groups()]
        lines = group.findall('t:l', NS)
        assert lines and all(child.tag == '{' + NS['t'] + '}l' for child in group)
        text = '\n'.join(''.join(line.itertext()) for line in lines)
        extra = []
        start = 0
        for line_number, line in enumerate(lines, 1):
            value = ''.join(line.itertext())
            # Two raw line IDs repeat even within their parent group. Keep the
            # original ID and qualify by parent and source line order.
            extra.append(reference('valmiki-gretil-line', [key, str(line_number), line.get(XML_ID)], start=offset(text, start), end=offset(text, start + len(value))))
            start += len(value) + 1
        records.append({'key': key, 'order': len(records), 'kind': 'text', 'text': text,
                        'reference': reference('valmiki-gretil-critical', path), 'references': extra,
                        'metadata': {'sourceXml': ET.tostring(group, encoding='unicode'), 'kanda': path[0], 'sarga': path[1]}})
        kandas[path[0]] += 1
        sargas.add(tuple(path[:2]))
assert len(records) == 18761 and len(kandas) == 7
valmiki = {'id': 'valmiki-ramayana-gretil-check', 'workId': 'valmiki-ramayana', 'title': 'Valmiki Ramayana, GRETIL critical-edition e-text',
           'language': 'sa-Latn', 'kind': 'root', 'source': source('valmiki-gretil.xml'),
           'metadata': {'coverage': 'Complete supplied GRETIL TEI body; one critical-edition source, not all recensions or a 24,000-verse vulgate',
                        'kandaGroups': dict(kandas), 'sargas': len(sargas), 'sourceHeaderXml': ET.tostring(tree.find('t:teiHeader', NS), encoding='unicode')}, 'records': records}

names = ['balkanda', 'ayodhyakanda', 'aranyakanda', 'kishkindhakanda', 'sundarkanda', 'lankakanda', 'uttarakanda']
heading = re.compile(r'(?m)^[ \t]*(चौपाई|दोहा/सोरठा|श्लोक|छंद|सोरठा|दोहा)[ \t]*\r?$')
printed = re.compile(r'[।॥]([0-9०-९]+(?:\([^)\r\n]+\))?)[।॥]+')
datasets = [valmiki]
for kanda, name in enumerate(names, 1):
    filename = name + '.json'
    original = json.loads((DIRECTORY / filename).read_text())
    records = []
    meters = collections.Counter()
    duplicates = len(original) - len({item['verse-number'] for item in original})
    for index, item in enumerate(original):
        assert set(item) == {'verse-number', 'content'} and item['content']
        text = item['content']
        refs = []
        headers = list(heading.finditer(text))
        for number, match in enumerate(headers):
            meter = match[1]
            meters[meter] += 1
            start, end = match.end(), headers[number + 1].start() if number + 1 < len(headers) else len(text)
            refs.append(reference('manas-source-meter-block', [str(kanda), str(index + 1), meter, str(number + 1)],
                                  start=offset(text, start), end=offset(text, end)))
            if meter == 'दोहा/सोरठा':
                previous = start
                for label in printed.finditer(text, start, end):
                    refs.append(reference('manas-source-doha-or-soratha', [str(kanda), label[1]],
                                          start=offset(text, previous), end=offset(text, label.end())))
                    previous = label.end()
            if meter == 'चौपाई':
                # These are source line ordinals, never invented canonical verse numbers.
                for line_number, line in enumerate(re.finditer(r'[^\r\n]+', text[start:end]), 1):
                    if line[0].strip():
                        refs.append(reference('manas-source-chaupai-line', [str(kanda), str(index + 1), str(number + 1), str(line_number)],
                                              start=offset(text, start + line.start()), end=offset(text, start + line.end())))
        records.append({'key': f'{name}:source-block:{index + 1}', 'order': index, 'kind': 'text', 'text': text,
                        'reference': reference('manas-source-block', [str(kanda), str(index + 1)]), 'references': refs,
                        'metadata': {'original': {key: value for key, value in item.items() if key != 'content'}, 'kanda': str(kanda),
                                     'sourceIdIsAmbiguous': True, 'numberingPolicy': 'Use source order; upstream decimal verse-number values repeat and are not canonical citations.'}})
    datasets.append({'id': f'ramcharitmanas-{name}-check', 'workId': 'ramcharitmanas', 'title': f'Ramcharitmanas, supplied {name} JSON',
                     'language': 'mul', 'kind': 'root', 'source': source(filename),
                     'metadata': {'coverage': 'Every supplied source JSON block only; not an independently verified complete edition. Opening invocations and some structural labels are absent.',
                                  'languages': ['awa-Deva', 'sa-Deva'], 'languagePolicy': 'Mixed-language source; individual source spans are not reliably language-tagged.',
                                  'meters': dict(meters), 'repeatedNumericIds': duplicates, 'kanda': str(kanda),
                                  'labelPolicy': 'Source combined doha/soratha labels remain combined; no inferred metrical classification or cross-edition equivalence.'}, 'records': records})

print(json.dumps(datasets, ensure_ascii=False, separators=(',', ':')))
