"""Regression checks for evidence comparison and the Figure 7 correction."""
import csv
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
import xml.etree.ElementTree as ET

import reproduce_paper as R


class MeasurementComparisonTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='era-paper-test-')
        self.directory = Path(self.temporary.name)
        self.payload = b'good-proof'
        self.expected = dict(code='era', message_log=22, eta=6, queries=836,
                             proof_bytes=len(self.payload),
                             proof_sha256=hashlib.sha256(self.payload).hexdigest(),
                             commit_ms=1., prove_ms=2., verify_ms=3.)

    def tearDown(self):
        self.temporary.cleanup()

    def write_sample(self, **changes):
        row = dict(protocol='interleaved-fs-v1', code='era', message_log=22, eta=6,
                   queries=836, proof_bytes=len(self.payload), accepted='true',
                   commit_ms=99., prove_ms=88., verify_ms=77.)
        row.update(changes)
        with (self.directory / 'interleaved-era.csv').open('w', newline='') as stream:
            writer = csv.DictWriter(stream, row.keys())
            writer.writeheader()
            writer.writerow(row)
        (self.directory / 'era.proof').write_bytes(self.payload)

    def compare(self, fresh=True):
        checks = R.Checks()
        result = R.compare_measurements([self.expected], self.directory, fresh, checks, 'Table test')
        return result, checks

    def test_fresh_timings_may_differ_while_exact_proof_and_counts_match(self):
        self.write_sample()
        result, checks = self.compare()
        self.assertTrue(checks.passed, checks.items)
        self.assertEqual(result['rows'][0]['timings_ms']['commit_ms']['ratio'], 99.)
        self.assertIn('recomputed', result['rows'][0]['hash_check'])

    def test_same_length_corrupted_proof_fails_sha256(self):
        self.write_sample()
        (self.directory / 'era.proof').write_bytes(b'evil-proof')
        _, checks = self.compare()
        failed = [item['check'] for item in checks.items if not item['passed']]
        self.assertEqual(failed, ['Table test era: proof SHA-256'])

    def test_wrong_query_count_and_rejected_proof_fail(self):
        self.write_sample(queries=837, accepted='false')
        _, checks = self.compare()
        failed = [item['check'] for item in checks.items if not item['passed']]
        self.assertIn('Table test era: queries', failed)
        self.assertIn('Table test era: accepted', failed)

    def test_missing_case_cannot_be_reported_as_success(self):
        result, checks = self.compare()
        self.assertFalse(checks.passed)
        self.assertEqual(result['rows'], [])

    def test_compact_evidence_is_labelled_as_recorded_not_rehashed(self):
        self.write_sample()
        (self.directory / 'era.proof').unlink()
        (self.directory / 'proof-validation.json').write_text(json.dumps([
            dict(bytes=len(self.payload), sha256=self.expected['proof_sha256'])]))
        result, checks = self.compare(fresh=False)
        self.assertTrue(checks.passed, checks.items)
        self.assertEqual(result['mode'], 'saved reference evidence')
        self.assertIn('omits proof payload', result['rows'][0]['hash_check'])


class FigureCorrectionTests(unittest.TestCase):
    def test_recovered_model_explains_all_five_points_but_violates_strict_shrink(self):
        reference = json.loads((R.ROOT / 'artifact/paper-reference.json').read_text())
        checks = R.Checks()
        result = R.analytical_results(reference, checks)
        self.assertTrue(checks.passed, checks.items)
        self.assertEqual(len(result['figure7']), 5)
        self.assertTrue(all(not row['historical_satisfies_strict_shrink'] for row in result['figure7']))
        first = result['figure7'][0]
        self.assertEqual(first['historical_chain'], [19, 19])
        self.assertEqual(first['corrected_chain'], [19, 18])
        self.assertEqual(first['restricted_chain'], [20, 19])
        self.assertEqual(first['corrected_era_kb'], 2599.616)
        self.assertEqual(first['restricted_era_kb'], 5362.784)
        self.assertLess(first['corrected_era_kb'], first['baseline_kb'])
        self.assertEqual(result['search_parameters']['min_k_exp'], 19)
        self.assertEqual(result['search_parameters']['min_basefold_k_exp'], 18)
        with tempfile.TemporaryDirectory(prefix='era-figure-test-') as temporary:
            directory = Path(temporary)
            R.write_figure(result['figure7'], directory)
            svg = ET.parse(directory / 'figure7.svg')
            points = svg.findall('.//{http://www.w3.org/2000/svg}circle')
            self.assertEqual(len(points), 10)
            self.assertTrue(all(88 <= float(point.attrib['cx']) <= 570 for point in points))


if __name__ == '__main__':
    unittest.main()
