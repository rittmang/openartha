#!/usr/bin/env python3
"""Independent, source-backed regressions for the audited reading-aid defects.

Run: python3 -m unittest discover -s scripts/reading-layers -p 'test_*.py'
The full-source tests use the checksum-pinned offline cache, never the network/DB.
"""
import importlib.util
import json
from pathlib import Path
import unicodedata
import unittest


SPEC = importlib.util.spec_from_file_location('bible_reading_layers', Path(__file__).with_name('bible.py'))
bible = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(bible)


class HebrewReadingAidTests(unittest.TestCase):
    def test_mixed_source_languages_are_identified_from_word_morphology(self):
        mixtures = {}
        _, languages = bible.hebrew_sources(mixtures)
        self.assertEqual(mixtures, {'GEN/31/47': ['he', 'arc'], 'DAN/2/4': ['he', 'arc']})
        self.assertEqual(languages['DAN/2/5'], 'arc')

    def test_consonantal_waw_retained_in_audited_words(self):
        self.assertEqual(bible.hebrew_roman('מֵ/עֲוֺנֹתֵ֑י/נוּ'), 'mēʿăwōnōṯênû')
        self.assertEqual(bible.hebrew_roman('מִצְוֺתָ֣י/ו'), 'miṣəwōṯāyw')

    def test_holam_haser_and_mater_have_different_readings(self):
        self.assertEqual(bible.hebrew_roman('וֺ'), 'wō')
        self.assertEqual(bible.hebrew_roman('וֹ'), 'ō')
        self.assertEqual(bible.hebrew_roman('וּ'), 'û')

    def test_existing_opening_and_divine_name_policy(self):
        self.assertEqual(bible.hebrew_roman('בְּרֵאשִׁית'), 'bərēʾšîṯ')
        self.assertEqual(bible.hebrew_roman('וַ/יהוָה׃'), 'waYHWH.')

    def test_unpointed_ketiv_is_not_given_invented_vowels(self):
        self.assertEqual(bible.hebrew_roman('ל/כשדי/א'), 'lḵšḏyʾ')
        self.assertEqual(bible.hebrew_roman('אם'), 'ʾm')

    def test_pointed_qere_uses_its_own_source_vowels(self):
        self.assertEqual(bible.hebrew_roman('לְ/כַשְׂדָּאֵ֔/י'), 'ləḵaśədāʾê')
        self.assertEqual(bible.hebrew_roman('לְ/עַבְדָ֖/ךְ'), 'ləʿaḇəḏāḵə')


class GreekReadingAidTests(unittest.TestCase):
    def test_audited_initial_rough_diphthongs(self):
        for original, expected in [('Οὕτως', 'hoytōs'), ('οἱ', 'hoi'), ('οὗ', 'hoy'),
                ('αὕτη', 'haytē'), ('εὑρίσκω', 'heyriskō'), ('εἷς', 'heis'), ('υἱός', 'hyios')]:
            with self.subTest(original=original):
                self.assertEqual(bible.greek_roman(original), expected)

    def test_punctuation_does_not_prevent_word_initial_breathing(self):
        self.assertEqual(bible.greek_roman('«οἱ», Οὕτως·'), '«hoi», hoytōs·')

    def test_other_breathing_and_iota_subscript_are_preserved(self):
        self.assertEqual(bible.greek_roman('ἁγία ῥῆμα τῷ'), 'hagia rhēma tōi')
        self.assertEqual(bible.greek_roman('ἐν ἀρχῇ'), 'en archēi')

    def test_unicode_normalization_does_not_change_output(self):
        text = 'Οὕτως οἱ ἁγία ῥῆμα τῷ'
        self.assertEqual(bible.greek_roman(unicodedata.normalize('NFD', text)), bible.greek_roman(text))


@unittest.skipUnless((bible.CACHE / 'wlc/Dan.xml').exists(), 'Pinned offline Bible source cache is unavailable')
class SourceWitnessTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        bible.verify_inputs()
        cls.ketiv, cls.languages = bible.hebrew_sources()
        cls.qere, cls.inventory = bible.hebrew_qere_sources()

    def test_all_qere_source_inventory_including_additions_and_omissions(self):
        self.assertEqual(len(self.qere), 1108)
        self.assertEqual(self.inventory, {'qereNotes': 1260, 'substitutions': 1245, 'additions': 9, 'omissions': 6})

    def test_daniel_ketiv_and_qere_remain_distinct_attributed_witnesses(self):
        self.assertIn('ל/כשדי/א', self.ketiv['DAN/2/5'])
        self.assertNotIn('לְ/כַשְׂדָּאֵ֔/י', self.ketiv['DAN/2/5'])
        self.assertIn('לְ/כַשְׂדָּאֵ֔/י', self.qere['DAN/2/5']['text'])
        edit, = self.qere['DAN/2/5']['substitutions']
        self.assertEqual(edit['ketivWordIds'], ['27MEz'])
        self.assertEqual(edit['qereWordIds'], ['27Q2u'])
        self.assertEqual(edit['sourceLeafStart'], 3)
        self.assertEqual(edit['sourceLeafCount'], 1)

    def test_empty_qere_omits_word_rather_than_inventing_vowels(self):
        edit, = self.qere['RUT/3/12']['substitutions']
        self.assertEqual((edit['kind'], edit['ketiv'], edit['qere']), ('omission', 'אם', ''))
        self.assertIn(' אם ', self.ketiv['RUT/3/12'])
        self.assertNotIn(' אם ', self.qere['RUT/3/12']['text'])

    def test_qere_without_ketiv_adds_only_explicit_source_words(self):
        edit, = self.qere['RUT/3/5']['substitutions']
        self.assertEqual((edit['kind'], edit['ketiv'], edit['qere']), ('addition', '', 'אֵלַ֖/י'))
        self.assertNotIn('אֵלַ֖/י', self.ketiv['RUT/3/5'])
        self.assertIn('אֵלַ֖/י', self.qere['RUT/3/5']['text'])

    def test_multiword_and_joined_qere_do_not_duplicate_source_words(self):
        edit, = self.qere['1SA/20/2']['substitutions']
        self.assertEqual((edit['ketiv'], edit['qere']), ('ל/ו־עשה', 'לֹֽא־יַעֲשֶׂ֨ה'))
        self.assertEqual(edit['ketivWordIds'], ['09UFD', '09atM'])
        self.assertEqual(edit['qereWordIds'], ['09uGu', '09dRu'])
        self.assertEqual(self.qere['1SA/20/2']['text'].count('לֹֽא־יַעֲשֶׂ֨ה'), 1)

    def test_generated_pairs_match_their_displayed_qere_not_ketiv(self):
        artifact = json.loads((bible.OUT / 'bible.json').read_text())
        count = 0
        for reading in artifact['readings'].values():
            for variant in reading.get('variants', []):
                source = self.qere[variant['sourceReference']]
                self.assertEqual(variant['original']['text'], source['text'])
                self.assertEqual(variant['roman']['text'], bible.hebrew_roman(source['text']))
                self.assertEqual(variant['substitutions'], source['substitutions'])
                self.assertEqual(variant['original']['sourceId'], 'oshb-wlc-qere')
                self.assertEqual(variant['roman']['sourceId'], 'oshb-wlc-qere-roman')
                count += 1
        # Two remaining source qere witnesses belong to Psalm superscriptions,
        # which are not silently attached to neighbouring numbered references.
        self.assertEqual(count, 1106)

    def test_psalm_heading_pairs_use_only_complete_source_verses(self):
        artifact = json.loads((bible.OUT / 'bible-headings.json').read_text())
        self.assertEqual(len(artifact['headings']), 63)
        source_ids = {source['id'] for source in artifact['sources']}
        for heading in artifact['headings']:
            self.assertEqual(heading['referencePath'][0], 'PSA')
            self.assertEqual(heading['referencePath'][2], '1')
            self.assertEqual(heading['original']['text'], '\n'.join(self.ketiv[ref] for ref in heading['sourceReferences']))
            self.assertEqual(heading['roman']['text'], bible.hebrew_roman(heading['original']['text']))
            self.assertIn(heading['original']['sourceId'], source_ids)
            self.assertIn(heading['roman']['sourceId'], source_ids)
        self.assertEqual(artifact['coverage']['englishSuperscriptions'], 116)
        self.assertEqual(artifact['coverage']['englishAlphabeticHeadings'], 22)
        self.assertEqual(len(artifact['coverage']['embeddedHebrewTitleSplitsWithheld']), 53)

    def test_double_verse_historical_titles_do_not_consume_main_verse(self):
        artifact = json.loads((bible.OUT / 'bible-headings.json').read_text())
        double = {heading['referencePath'][1]: heading for heading in artifact['headings'] if len(heading['sourceReferences']) == 2}
        self.assertEqual(set(double), {'51', '52', '54', '60'})
        for chapter, heading in double.items():
            self.assertEqual(heading['sourceReferences'], [f'PSA/{chapter}/1', f'PSA/{chapter}/2'])
            self.assertNotIn(self.ketiv[f'PSA/{chapter}/3'], heading['original']['text'])
            self.assertIn('OSHB also associates WLC verse 2', heading['mappingEvidence'])

    def test_two_qere_superscriptions_are_exposed_separately(self):
        artifact = json.loads((bible.OUT / 'bible-headings.json').read_text())
        variants = {heading['referencePath'][1]: heading['variants'][0]
            for heading in artifact['headings'] if heading.get('variants')}
        self.assertEqual(set(variants), {'39', '77'})
        for chapter, variant in variants.items():
            self.assertEqual(variant['original']['text'], self.qere[f'PSA/{chapter}/1']['text'])
            self.assertEqual(variant['roman']['text'], bible.hebrew_roman(variant['original']['text']))


if __name__ == '__main__':
    unittest.main()
