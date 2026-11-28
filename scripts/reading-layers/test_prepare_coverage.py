"""Canonical coverage must reflect recovered content, not acquisition receipts."""
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('prepare_layers', Path(__file__).with_name('prepare.py'))
prepare = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prepare)


class MergedCoverage(unittest.TestCase):
    def test_recovery_clears_stale_gaps_without_counting_alternative_witnesses(self):
        info = {'inputs': {'bible.json': 'base', 'bible-witness-recovery.json': 'recovery'},
                'coverage': {'remainingWithoutWitness': 71, 'withoutOriginal': 6593,
                             'unacquiredRestoredLatinReferences': 70,
                             'withheldMappings': {'2ES/7/36': 'unacquired', 'SIR/1/5': 'omitted'}},
                'inputCoverage': {'bible.json': {'withoutOriginal': 6593}}}
        prepare.complete_coverage(info, {'2ES/7/36', 'SIR/1/5'}, {'2ES/7/36'}, set())
        self.assertEqual(info['readingCount'], 2)
        self.assertEqual(info['coverage']['pairedSurvivingWitnessReferences'], 1)
        self.assertEqual(info['coverage']['remainingWithoutWitness'], 1)
        self.assertEqual(info['coverage']['withoutOriginal'], 1)
        self.assertEqual(info['coverage']['withheldMappings'], {'SIR/1/5': 'omitted'})
        self.assertNotIn('unacquiredRestoredLatinReferences', info['coverage'])
        self.assertEqual(info['inputCoverage']['bible.json']['withoutOriginal'], 6593)

    def test_alias_cannot_inflate_canonical_inventory(self):
        info = {'inputs': {'bible.json': 'base'}, 'coverage': {}}
        with self.assertRaisesRegex(ValueError, 'noncanonical'):
            prepare.complete_coverage(info, {'SIR/1/1'}, {'SIR/1/1', 'alias'}, set())
