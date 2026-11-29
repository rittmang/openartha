#!/usr/bin/env python3
"""Verify imported commentary against raw SWORD bytes and its own prose headings."""
import hashlib
import json
from pathlib import Path
import re
import struct
import unittest
import xml.etree.ElementTree as ET
import zipfile
import zlib

ROOT = Path(__file__).resolve().parents[2]
ARTIFACT = ROOT / 'corpus/works/bible/records/bible-commentary.json'
SOURCE = ROOT / 'work/reading-layers/commentary/mhcc.zip'


@unittest.skipUnless(ARTIFACT.exists() and SOURCE.exists(), 'Pinned commentary archive/artifact unavailable')
class IndependentCommentaryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.document = json.loads(ARTIFACT.read_text())
        cls.groups = cls.document['groups']
        cls.raw_blocks = {}
        cls.raw_indices = {}
        with zipfile.ZipFile(SOURCE) as archive:
            for testament in ['ot', 'nt']:
                prefix = 'modules/comments/zcom/mhcc/' + testament
                compressed = archive.read(prefix + '.bzz')
                descriptors = archive.read(prefix + '.bzs')
                blocks = []
                for offset in range(0, len(descriptors), 12):
                    start, length, expected = struct.unpack_from('<III', descriptors, offset)
                    raw = zlib.decompress(compressed[start:start + length])
                    if len(raw) != expected:
                        raise AssertionError('SWORD block decompression length changed')
                    blocks.append(raw)
                cls.raw_blocks[testament] = blocks
                cls.raw_indices[testament] = archive.read(prefix + '.bzv')

    def test_pinned_archive_bytes_and_all_shared_passages_are_exact_source(self):
        self.assertEqual(hashlib.sha256(SOURCE.read_bytes()).hexdigest(), '5599108faf01753864d51136a87f120d022e70867cc9df70206a0af3c3a5ef7d')
        self.assertEqual(len(self.groups), 4047)
        for group in self.groups:
            _, testament, block, start, length = group['id'].split('-')
            source = self.raw_blocks[testament][int(block)][int(start):int(start) + int(length)].decode()
            self.assertEqual(source, group['interpretation']['sourceOsis'])
            self.assertEqual(hashlib.sha256(source.encode()).hexdigest(), group['interpretation']['sourceOsisSha256'])

    def test_all_xml_words_punctuation_and_order_survive_text_projection(self):
        for group in self.groups:
            tree = ET.fromstring('<root>' + group['interpretation']['sourceOsis'] + '</root>')
            # Compare source text/tail sequence independently of any projection
            # helper; only the importer-declared whitespace normalization differs.
            source_text = ''.join(tree.itertext())
            self.assertEqual(''.join(source_text.split()), ''.join(group['interpretation']['text'].split()))

    def test_explicit_prose_range_headers_match_every_claimed_source_range(self):
        checked = 0
        for group in self.groups:
            value = group['interpretation']
            if value['scope'] == 'chapter-overview':
                continue
            tree = ET.fromstring('<root>' + value['sourceOsis'] + '</root>')
            headings = [re.fullmatch(r'Verses? (\d+)(?:-(\d+))?', ''.join(n.itertext()).strip())
                for n in tree.iter('hi') if n.attrib.get('type') == 'bold']
            headings = [match for match in headings if match]
            self.assertEqual(len(headings), 1, group['label'])
            match = headings[0]
            first, last = int(match[1]), int(match[2] or match[1])
            self.assertEqual([int(path[-1]) for path in value['sourceRange']], list(range(first, last + 1)), group['label'])
            checked += 1
        self.assertEqual(checked, 3928)

    def test_known_source_index_overextensions_are_evidence_not_public_scope(self):
        groups = {tuple(group['interpretation']['sourceRange'][0][:2]): group for group in self.groups
            if group['interpretation']['sourceRange'] != group['interpretation']['sourceIndexRange']
            and group['interpretation']['scope'] != 'chapter-overview'}
        self.assertEqual(set(groups), {('1SA', '25'), ('PSA', '95')})
        for chapter, expected_last, original_last in [(('1SA', '25'), '39', '44'), (('PSA', '95'), '7', '11')]:
            group = groups[chapter]
            self.assertEqual(group['interpretation']['sourceRange'][-1][-1], expected_last)
            self.assertEqual(group['interpretation']['sourceIndexRange'][-1][-1], original_last)
            self.assertEqual(group['paths'], group['interpretation']['sourceRange'])

    def test_chapter_overviews_are_one_shared_source_with_declared_chapter_scope(self):
        overviews = [group for group in self.groups if group['interpretation']['scope'] == 'chapter-overview']
        self.assertEqual(len(overviews), 119)
        for group in overviews:
            paths = group['interpretation']['sourceRange']
            self.assertIn('chapter overview', group['label'])
            self.assertEqual(len({tuple(path[:2]) for path in paths}), 1)
            self.assertEqual([int(path[-1]) for path in paths], list(range(1, len(paths) + 1)))
        amos, = [group for group in overviews if group['paths'][0][:2] == ['AMO', '1']]
        self.assertEqual(len(amos['interpretation']['sourceRange']), 15)
        self.assertIn('Judgments against the Syrians', amos['interpretation']['text'])

    def test_sword_group_ranges_exist_in_the_raw_verse_indices(self):
        entries = {testament: {struct.unpack_from('<IIH', raw, offset) for offset in range(0, len(raw), 10)}
            for testament, raw in self.raw_indices.items()}
        for group in self.groups:
            _, testament, block, start, length = group['id'].split('-')
            self.assertIn((int(block), int(start), int(length)), entries[testament])
        self.assertEqual(self.document['coverage']['commentaryReferences'], 30995)


if __name__ == '__main__':
    unittest.main()
