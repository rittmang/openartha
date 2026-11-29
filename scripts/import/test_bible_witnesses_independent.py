#!/usr/bin/env python3
"""Independent audit of the added Greek witness, using raw pinned publisher CSV.

Does not import bible_witnesses.py or use its mapping/projection implementation.
"""
import csv
import hashlib
import importlib.util
import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / 'work/reading-layers/bible-witnesses'
ARTIFACT = ROOT / 'corpus/works/bible/records/bible-witnesses.json'
FILENAMES = {'MAT': 'MAT', 'MRK': 'MAR', 'LUK': 'LUK', 'JHN': 'JOH', 'ACT': 'ACT', 'ROM': 'ROM',
    '1CO': '1CO', '2CO': '2CO', 'GAL': 'GAL', 'EPH': 'EPH', 'PHP': 'PHP', 'COL': 'COL', '1TH': '1TH',
    '2TH': '2TH', '1TI': '1TI', '2TI': '2TI', 'TIT': 'TIT', 'PHM': 'PHM', 'HEB': 'HEB', 'JAS': 'JAM',
    '1PE': '1PE', '2PE': '2PE', '1JN': '1JO', '2JN': '2JO', '3JN': '3JO', 'JUD': 'JUD', 'REV': 'REV'}


@unittest.skipUnless(ARTIFACT.exists(), 'Additional Bible witness artifact has not been generated')
class IndependentGreekWitnessTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.document = json.loads(ARTIFACT.read_text())
        cls.readings = cls.document['readings']
        cls.raw_greek = {}
        for book, filename in FILENAMES.items():
            with (CACHE / 'byz' / (filename + '.csv')).open(newline='') as source:
                for row in csv.DictReader(source):
                    if set(row) != {'chapter', 'verse', 'text'}:
                        raise AssertionError('Publisher CSV row is malformed')
                    key = '/'.join([book, row['chapter'], row['verse']])
                    if key in cls.raw_greek:
                        raise AssertionError('Duplicate publisher marker: ' + key)
                    cls.raw_greek[key] = row['text'].replace('¶', '').strip()
        spec = importlib.util.spec_from_file_location('bible_base_independent', Path(__file__).with_name('bible.py'))
        cls.base = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.base)
        cls.web = cls.base.frozen_readings('bible', 'bible-web')

    def original(self, key):
        return self.readings[key]['original']['text']

    def test_all_pinned_additional_inputs_retain_exact_bytes(self):
        lock = json.loads((ROOT / 'corpus/works/bible/sources/bible-witnesses.lock.json').read_text())
        for source in lock['sources']:
            with self.subTest(source=source['file']):
                raw = (CACHE / source['file']).read_bytes()
                self.assertEqual(hashlib.sha256(raw).hexdigest(), source['sha256'])

    def test_every_nonomitted_nt_reference_is_exact_publisher_body(self):
        expected = {key for key, value in self.web.items() if key.split('/')[0] in FILENAMES and not value['omitted']}
        actual = {key for key, value in self.readings.items() if value.get('original', {}).get('sourceId') == 'rp2018-byzantine'}
        self.assertEqual(actual, expected)
        self.assertEqual(len(actual), 7953)
        for key in actual:
            with self.subTest(reference=key):
                original = self.readings[key]['original']
                self.assertEqual(original['text'], self.raw_greek[key])
                self.assertEqual(original['sourceReferences'], [key])
                self.assertEqual(self.readings[key]['roman']['text'], self.base.greek_roman(self.raw_greek[key]))

    def test_known_web_matching_phrases_are_present(self):
        for key, phrases in {
            'MAT/6/13': ['ἡ βασιλεία καὶ ἡ δύναμις καὶ ἡ δόξα', 'Ἀμήν.'],
            'MAT/5/44': ['εὐλογεῖτε τοὺς καταρωμένους', 'καλῶς ποιεῖτε τοῖς μισοῦσιν'],
            'JHN/5/3': ['ἐκδεχομένων τὴν τοῦ ὕδατος κίνησιν'],
            'JHN/5/4': ['Ἄγγελος', 'ἐτάρασσεν τὸ ὕδωρ'],
        }.items():
            for phrase in phrases:
                with self.subTest(reference=key, phrase=phrase):
                    self.assertIn(phrase, self.original(key))

    def test_matthew_23_matches_this_frozen_web_numbering(self):
        # This WEB source numbers the widows saying 13, kingdom saying 14.
        # Applying another English edition's familiar numbering would swap them.
        self.assertIn('widows', self.web['MAT/23/13']['text'])
        self.assertIn('κατεσθίετε τὰς οἰκίας τῶν χηρῶν', self.original('MAT/23/13'))
        self.assertNotIn('κλείετε', self.original('MAT/23/13'))
        self.assertIn('shut up the Kingdom', self.web['MAT/23/14']['text'])
        self.assertIn('κλείετε τὴν βασιλείαν', self.original('MAT/23/14'))

    def test_acts_and_corinthians_boundaries_are_not_combined_or_duplicated(self):
        self.assertIn('κινδυνεύομεν', self.original('ACT/19/40'))
        self.assertNotIn('ἀπέλυσεν', self.original('ACT/19/40'))
        self.assertEqual(self.original('ACT/19/41'), 'Καὶ ταῦτα εἰπών, ἀπέλυσεν τὴν ἐκκλησίαν.')
        self.assertEqual(self.original('2CO/13/12'), 'Ἀσπάσασθε ἀλλήλους ἐν ἁγίῳ φιλήματι.')
        self.assertEqual(self.original('2CO/13/13'), 'Ἀσπάζονται ὑμᾶς οἱ ἅγιοι πάντες.')
        self.assertTrue(self.original('2CO/13/14').startswith('Ἡ χάρις τοῦ κυρίου'))
        self.assertNotIn('Ἀσπάζονται', self.original('2CO/13/14'))

    def test_romans_doxology_stays_at_source_backed_web_location(self):
        self.assertTrue(self.original('ROM/14/24').startswith('Τῷ δὲ δυναμένῳ'))
        self.assertTrue(self.original('ROM/14/25').startswith('φανερωθέντος δὲ νῦν'))
        self.assertTrue(self.original('ROM/14/26').startswith('μόνῳ σοφῷ θεῷ'))
        self.assertTrue(self.web['ROM/16/25']['omitted'])
        self.assertNotIn('original', self.readings['ROM/16/25'])

    def test_johannine_comma_is_not_copied_from_king_james(self):
        self.assertEqual(self.original('1JN/5/7'), 'Ὅτι τρεῖς εἰσὶν οἱ μαρτυροῦντες,')
        self.assertEqual(self.readings['1JN/5/7']['roman']['text'], 'hoti treis eisin hoi martyroyntes,')
        self.assertNotIn('οὐρανῷ', self.original('1JN/5/7'))

    def test_genuine_web_omissions_are_not_silently_filled(self):
        omissions = {key for key, value in self.web.items() if key.split('/')[0] in FILENAMES and value['omitted']}
        self.assertEqual(omissions, {'LUK/17/36', 'ACT/8/37', 'ACT/15/34', 'ACT/24/7', 'ROM/16/25'})
        for key in omissions:
            self.assertNotIn('original', self.readings[key])
            self.assertNotIn('roman', self.readings[key])

    def test_septuagint_reviewed_span_semantic_sentinels(self):
        # These literal clauses check the requested reading, independently of
        # the generator's reference-map implementation. They do not certify all LXX.
        self.assertIn('Don’t deceive me', self.web['TOB/10/7']['text'])
        self.assertIn('μὴ πλάνα με', self.original('TOB/10/7'))
        self.assertIn('ἐξαπόστειλόν με', self.original('TOB/10/7'))
        self.assertEqual(self.readings['TOB/10/7']['original']['sourceReferences'], ['TOB/10/7', 'TOB/10/8'])
        self.assertTrue(self.original('SIR/31/1').startswith('Ἀγρυπνία πλούτου'))
        self.assertEqual(self.readings['SIR/31/1']['original']['sourceReferences'], ['SIR/34/1'])
        self.assertTrue(self.original('SIR/33/16').startswith('Κᾀγὼ ἔσχατος ἠγρύπνησα'))
        self.assertIn('ἐπλήρωσα ληνόν', self.original('SIR/33/16'))
        self.assertEqual(self.readings['SIR/33/16']['original']['sourceReferences'], ['SIR/36/16', 'SIR/30/25', 'SIR/30/26'])
        self.assertIn('τῶν πατέρων ἡμῶν', self.original('S3Y/1/29'))
        self.assertNotIn('τὸ ὄνομα', self.original('S3Y/1/29'))
        self.assertIn('τὸ ὄνομα τῆς δόξης', self.original('S3Y/1/30'))
        a, = self.readings['S3Y/1/29']['original']['sourceRanges']
        b, = self.readings['S3Y/1/30']['original']['sourceRanges']
        self.assertEqual(a['reference'], b['reference'])
        self.assertLessEqual(a['end'], b['start'])


if __name__ == '__main__':
    unittest.main()
