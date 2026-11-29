#!/usr/bin/env python3
"""Independent raw-publisher audit of Septuagint additional-book ranges.

Never imports the supplemental witness generator or its mapping helpers. Exact
ranges are checked against XML read separately; semantic tests protect reviewed
clauses and deliberately distinguish real source variants from alignment bugs.
"""
import collections
import hashlib
import importlib.util
import json
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET
import zipfile

ROOT = Path(__file__).resolve().parents[2]
ARTIFACT = ROOT / 'corpus/works/bible/records/bible-witnesses.json'
CACHE = ROOT / 'work/reading-layers/bible-witnesses'


def independently_read_archive(name):
    with zipfile.ZipFile(CACHE / (name + '_usfx.zip')) as archive:
        root = ET.fromstring(archive.read(name + '_usfx.xml'))
    out = {}
    for book in root.findall('book'):
        key, chapter = None, None

        def visit(node):
            nonlocal key, chapter
            if node.tag == 'c':
                chapter, key = node.attrib['id'], None
            elif node.tag == 'v':
                key = '/'.join([book.attrib['id'], chapter, node.attrib['id']])
                if key in out:
                    raise AssertionError('Duplicate publisher verse: ' + key)
                out[key] = []
            elif node.tag == 've':
                key = None
            elif node.tag not in {'f', 'x', 'vp', 'fig', 'periph'}:
                if node.text and key:
                    out[key].append(node.text)
                for child in node:
                    visit(child)
                    if child.tail and key:
                        out[key].append(child.tail)
        visit(book)
    return {key: ' '.join(''.join(pieces).split()) for key, pieces in out.items()}


class IndependentSeptuagintTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.document = json.loads(ARTIFACT.read_text())
        cls.readings = {key: value for key, value in cls.document['readings'].items()
                        if value.get('original', {}).get('sourceId') == 'brenton-greek'}
        cls.greek = independently_read_archive('grcbrent')
        cls.bridge = independently_read_archive('eng-Brenton')
        spec = importlib.util.spec_from_file_location('lxx_independent_base', Path(__file__).with_name('bible.py'))
        cls.base = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.base)
        cls.web = cls.base.frozen_readings('bible', 'bible-web')

    def body(self, key):
        return self.readings[key]['original']['text']

    def assert_moved_clause(self, recipient, donor, phrase, english):
        self.assertIn(english, self.web[recipient]['text'])
        self.assertIn(phrase, self.body(recipient))
        self.assertNotIn(phrase, self.body(donor))

    def test_all_seventeen_additional_books_have_expected_inventory(self):
        actual = dict(collections.Counter(key.split('/')[0] for key in self.readings))
        self.assertEqual(actual, {'TOB': 244, 'JDT': 339, 'ESG': 164, 'WIS': 436,
            'SIR': 1356, 'BAR': 140, 'SUS': 64, 'BEL': 42, '1MA': 924, '2MA': 555,
            '1ES': 448, 'MAN': 15, '3MA': 228, '4MA': 483, 'LJE': 73, 'PS2': 7, 'S3Y': 64})
        self.assertEqual(len(self.readings), 5582)
        for key in self.readings:
            self.assertFalse(self.web[key]['omitted'])

    def test_all_5582_bodies_and_roman_aids_match_exact_publisher_ranges(self):
        spans = collections.defaultdict(list)
        for key, value in self.readings.items():
            original = value['original']
            fragments = []
            self.assertEqual(original['sourceReferences'], [span['reference'] for span in original['sourceRanges']])
            for span in original['sourceRanges']:
                raw = self.greek[span['reference']]
                self.assertEqual(hashlib.sha256(raw.encode()).hexdigest(), span['sourceTextSha256'])
                self.assertGreater(span['end'], span['start'])
                self.assertGreaterEqual(span['start'], 0)
                self.assertLessEqual(span['end'], len(raw))
                fragments.append(raw[span['start']:span['end']].strip())
                spans[span['reference']].append((span['start'], span['end'], key))
            self.assertEqual(original['text'], ' '.join(fragments), key)
            self.assertEqual(value['roman']['text'], self.base.greek_roman(original['text']), key)
        for reference, values in spans.items():
            values.sort()
            for previous, following in zip(values, values[1:]):
                self.assertLessEqual(previous[1], following[0], (reference, previous, following))

    def test_used_source_bodies_conserve_every_nonspace_character_once(self):
        ownership = collections.defaultdict(collections.Counter)
        for key, value in self.readings.items():
            for span in value['original']['sourceRanges']:
                ownership[span['reference']].update(range(span['start'], span['end']))
        unused = {}
        for reference, counts in ownership.items():
            raw = self.greek[reference]
            missing = []
            for index, character in enumerate(raw):
                if character.isspace():
                    continue
                self.assertLessEqual(counts[index], 1, (reference, index, character))
                if counts[index] == 0:
                    missing.append(character)
            if missing:
                unused[reference] = ''.join(missing)
        # This publisher section heading follows the transposed source leaf.
        # It is retained as visible attributed note at the actual health section.
        self.assertEqual(unused, {'SIR/30/13b': 'ΠΕΡΙʼΥΓΙΕΙΑΣ.'})
        self.assertIn('ΠΕΡΙ ʼΥΓΙΕΙΑΣ', self.readings['SIR/30/14']['note'])

    def test_judith_and_esther_clauses_follow_web_boundaries(self):
        self.assert_moved_clause('JDT/1/1', 'JDT/1/2', 'ὃς ἐβασίλευσε Μήδων ἐν Ἐκβατάνοις', 'Medes in Ecbatana')
        self.assert_moved_clause('JDT/1/9', 'JDT/1/10', 'πᾶσαν γῆν Γεσὲμ', 'land of Goshen')
        self.assert_moved_clause('ESG/9/8', 'ESG/9/7', 'Φαραδαθὰ', 'Pharadatha')
        self.assert_moved_clause('ESG/9/10', 'ESG/9/11', 'ἐν αὐτῇ τῇ ἡμέρᾳ', 'same day')

    def test_tobit_cross_chapter_and_short_readings_retain_their_clauses(self):
        self.assert_moved_clause('TOB/1/16', 'TOB/1/17', 'τοὺς ἄρτους μου ἐδίδουν τοῖς πεινῶσι', 'bread to the hungry')
        self.assert_moved_clause('TOB/2/12', 'TOB/2/11', 'ἀπέστελλε τοῖς κυρίοις', 'sent the work back')
        self.assert_moved_clause('TOB/3/2', 'TOB/3/1', 'Δίκαιος εἶ Κύριε', 'you are righteous')
        self.assert_moved_clause('TOB/6/16', 'TOB/6/17', 'καὶ καπνίσεις', 'make smoke')
        self.assert_moved_clause('TOB/7/1', 'TOB/6/17', 'ἦλθεν εἰς Ἐκβάτανα', 'came to Ecbatana')
        self.assert_moved_clause('TOB/7/9', 'TOB/7/10', 'φάγε, πίε', 'Eat, drink')
        self.assert_moved_clause('TOB/8/8', 'TOB/8/9', 'ἐκοιμήθησαν ἀμφότεροι τὴν νύκτα', 'both slept that night')
        self.assert_moved_clause('TOB/14/2', 'TOB/14/1', 'ἦν ἐτῶν πεντηκονταοκτὼ', 'fifty-eight years old')

    def test_wisdom_half_verses_are_not_left_with_the_neighbour(self):
        self.assert_moved_clause('WIS/2/22', 'WIS/2/21', 'οὐκ ἔγνωσαν μυστήρια', 'knew not the mysteries')
        self.assert_moved_clause('WIS/3/2', 'WIS/3/3', 'ἐλογίσθη κάκωσις ἡ ἔξοδος', 'departure was accounted')
        self.assert_moved_clause('WIS/10/13', 'WIS/10/14', 'συγκατέβη αὐτῷ εἰς λάκκον', 'down with him into a dungeon')
        self.assert_moved_clause('WIS/14/16', 'WIS/14/17', 'τυράννων ἐπιταγαῖς', 'commandments of princes')
        self.assert_moved_clause('WIS/17/19', 'WIS/17/18', 'κτύπος ἀπηνῆς καταῤῥιπτομένων πετρῶν', 'crashing of rocks')
        self.assert_moved_clause('WIS/18/16', 'WIS/18/15', 'ξίφος ὀξὺ', 'sharp sword')

    def test_sirach_omitted_marker_is_joined_into_the_actual_web_reading(self):
        self.assertTrue(self.web['SIR/20/3']['omitted'])
        self.assertNotIn('SIR/20/3', self.readings)
        self.assertIn('makes confession', self.web['SIR/20/2']['text'])
        self.assertEqual(self.body('SIR/20/2'), self.greek['SIR/20/2'] + ' ' + self.greek['SIR/20/3'])
        self.assert_moved_clause('SIR/39/1', 'SIR/38/34', 'Πλὴν τοῦ ἐπιδόντος τὴν ψυχὴν', 'applied his soul')
        self.assert_moved_clause('SIR/34/17', 'SIR/34/16', 'ἀνυψῶν ψυχὴν', 'raises up the soul')
        self.assert_moved_clause('SIR/36/6', 'SIR/36/7', 'δόξασον χεῖρα', 'Glorify your hand')
        self.assert_moved_clause('SIR/41/19', 'SIR/41/18', 'τόπου οὗ παροικεῖς περὶ κλοπῆς', 'theft in regard of the place')

    def test_baruch_four_markers_are_not_wrong_whole_verses(self):
        self.assertEqual(self.body('BAR/4/17'), 'Ἐγὼ δὲ τί δυνατὴ βοηθῆσαι ὑμῖν;')
        self.assertTrue(self.body('BAR/4/18').startswith('Ὁ γὰρ ἐπαγαγὼν τὰ κακὰ'))
        self.assertEqual(self.body('BAR/4/19'), self.greek['BAR/4/18'])
        self.assertEqual(self.body('BAR/4/20'), self.greek['BAR/4/19'] + ' ' + self.greek['BAR/4/20'])
        self.assertIn('garment of peace', self.web['BAR/4/20']['text'])
        self.assertIn('στολὴν τῆς εἰρήνης', self.body('BAR/4/20'))

    def test_maccabees_and_bel_moved_clauses_have_single_reading_owner(self):
        for recipient, donor, phrase, english in [
            ('1MA/8/12', '1MA/8/11', 'μετὰ δὲ τῶν φίλων', 'with their friends'),
            ('1MA/9/13', '1MA/9/12', 'ἐσάλπισαν οἱ παρὰ Ἰούδα', 'men of Judas'),
            ('1MA/9/67', '1MA/9/66', 'ἐξήρξατο τύπτειν', 'began to strike'),
            ('1MA/10/76', '1MA/10/75', 'ἐπολέμησαν αὐτήν', 'fought against it'),
            ('2MA/7/8', '2MA/7/9', 'οὗτος τὴν ἑξῆς ἔλαβε βάσανον', 'next torture'),
            ('3MA/4/14', '3MA/4/13', 'Ἀπογραφῆναι δὲ πᾶν τὸ φῦλον', 'nation was now to be registered'),
            ('4MA/4/16', '4MA/4/17', 'Ἰάσονα τὸν ἀδελφὸν', 'brother Jason'),
            ('4MA/5/1', '4MA/5/2', 'ἐνόπλων κυκλόθεν παρεστηκότων', 'armed troops standing in a circle'),
            ('4MA/6/27', '4MA/6/26', 'σὺ οἶσθα, Θεὲ', 'You know, O God'),
            ('4MA/16/11', '4MA/16/12', 'ἱερὰ καὶ θεοσεβὴς μήτηρ', 'holy and God-fearing mother'),
            ('4MA/17/13', '4MA/17/14', 'ἀδελφοὶ ἠγωνίζοντο', 'kindred contended'),
            ('BEL/1/21', 'BEL/1/20', 'συνέλαβε τοὺς ἱερεῖς', 'took the priests'),
        ]:
            with self.subTest(recipient=recipient):
                self.assert_moved_clause(recipient, donor, phrase, english)

    def test_esdras_and_manasseh_clauses_retain_the_web_scope(self):
        for recipient, donor, phrase, english in [
            ('1ES/1/13', '1ES/1/12', 'ἀπήνεγκαν πᾶσι τοῖς ἐκ τοῦ λαοῦ', 'before all the people'),
            ('1ES/1/51', '1ES/1/52', 'ἐκπαίζοντες τοὺς προφήτας', 'scoffed at his prophets'),
            ('1ES/3/17', '1ES/3/18', 'ἤρξατο ὁ πρῶτος', 'began the first'),
            ('1ES/3/18', '1ES/3/19', 'πῶς ὑπερισχύει ὁ οἶνος', 'strong is wine'),
            ('1ES/5/59', '1ES/5/60', 'Λευῖται υἱοὶ Ἀσὰφ', 'Levites the sons of Asaph'),
            ('1ES/6/8', '1ES/6/7', 'βασιλεῖ Δαρείῳ χαίρειν', 'king Darius, greeting'),
            ('1ES/6/9', '1ES/6/8', 'οἰκοδομοῦντας οἶκον', 'building a house'),
            ('1ES/8/20', '1ES/8/19', 'ἕως ἀργυρίου ταλάντων ἑκατὸν', 'hundred talents of silver'),
            ('1ES/8/44', '1ES/8/43', 'Ἀλναθὰν', 'Elnathan'),
            ('MAN/1/8', 'MAN/1/7', 'ἐπηγγείλω μετάνοιαν καὶ ἄφεσιν', 'promised repentance and forgiveness'),
            ('MAN/1/12', 'MAN/1/11', 'ἡμάρτηκα,', 'I have sinned'),
            ('MAN/1/13', 'MAN/1/12', 'Ἀλλʼ αἰτοῦμαι δεόμενός σου', 'humbly beseech you'),
        ]:
            with self.subTest(recipient=recipient):
                self.assert_moved_clause(recipient, donor, phrase, english)

    def test_other_additional_books_keep_published_cross_book_boundaries(self):
        self.assertEqual(self.body('SUS/1/64'), self.greek['SUS/1/64'])
        self.assertIn('Δανιὴλ ἐγένετο μέγας', self.body('SUS/1/64'))
        self.assertEqual(self.body('LJE/6/73'), self.greek['LJE/1/73'])
        self.assertIn('δίκαιος οὐκ ἔχων εἴδωλα', self.body('LJE/6/73'))
        self.assertEqual(self.body('PS2/151/7'), self.greek['PSA/151/7'])
        self.assertIn('ἀπεκεφάλισα αὐτόν', self.body('PS2/151/7'))
        self.assertEqual(self.readings['S3Y/1/68']['original']['sourceReferences'], ['DAG/3/90'])
        self.assertIn('εἰς τὸν αἰῶνα τὸ ἔλεος αὐτοῦ', self.body('S3Y/1/68'))

    def test_genuine_source_omissions_and_included_titles_are_explicit(self):
        for key, absent, note in [
            ('1ES/8/18', 'χρείαν', 'contains only the instruction'),
            ('TOB/6/16', 'ἧπαρ', 'heart-and-liver-of-the-fish'),
            ('MAN/1/9', 'ἄμμον', 'sands of the sea'),
        ]:
            self.assertNotIn(absent, self.body(key))
            self.assertIn(note, self.readings[key]['note'])
        self.assertTrue(self.body('PS2/151/1').startswith('Οὗτος ὁ ψαλμὸς'))
        self.assertIn('included source title', self.readings['PS2/151/1']['note'])
        for key, phrase in {'SIR/18/29': 'ἘΓΚΡΑΤΕΙΑ ΨΥΧΗΣ', 'SIR/31/31': 'ΠΕΡΙ ἩΓΟΥΜΕΝΩΝ',
                            'SIR/33/23': 'ΠΕΡΙ ΔΟΥΛΩΝ', 'SIR/50/29': 'ΠΡΟΣΕΥΧΗ'}.items():
            self.assertIn(phrase, self.body(key))
            self.assertIn('Publisher section heading included', self.readings[key]['note'])


if __name__ == '__main__':
    unittest.main()
