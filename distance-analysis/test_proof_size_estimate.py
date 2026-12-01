"""Regression checks for independent ERA/output search floors and frozen caches."""

import importlib.util
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


MODEL = load('proof_size_estimate_regression', ROOT / 'proof-size-estimate.py')
BASEFOLD = load('proof_size_basefold_regression', ROOT / 'distance-analysis/basefold.py')
CACHE = ROOT / 'precomputed_distances.txt'


def arguments(*extra):
    return MODEL.build_parser().parse_args([
        '--optimize-k0', '--universal-message-exp', '24',
        '--distance-table-path', str(CACHE), *extra])


class SearchFloorTests(unittest.TestCase):
    def test_terminal_floor_does_not_lower_era_intermediates(self):
        self.assertEqual(MODEL.generate_k_exponent_sequences(1, 19, 19, 18), [(19, 18)])
        self.assertEqual(MODEL.generate_k_exponent_sequences(2, 20, 19, 18), [(20, 19, 18)])
        chains = MODEL.generate_k_exponent_sequences(3, 23, 20, 18)
        self.assertTrue(chains)
        for chain in chains:
            self.assertTrue(all(a > b for a, b in zip(chain, chain[1:])))
            self.assertTrue(all(exponent >= 20 for exponent in chain[:-1]))
            self.assertGreaterEqual(chain[-1], 18)
        self.assertEqual(MODEL.generate_k_exponent_sequences(2, 19, 19, 18), [])
        self.assertEqual(MODEL.generate_k_exponent_sequences(1, 18, 19, 17), [])

    def test_three_argument_helper_retains_previous_shared_floor(self):
        self.assertEqual(MODEL.generate_k_exponent_sequences(1, 19, 19), [])
        self.assertEqual(MODEL.generate_k_exponent_sequences(2, 21, 19), [(21, 20, 19)])

    def test_nonoptimized_input_can_equal_era_floor_with_smaller_output(self):
        args = MODEL.build_parser().parse_args(['--start-k-exp', '19', '--universal-message-exp', '24'])
        MODEL.validate_args(args)
        self.assertEqual(MODEL.candidate_start_k_eta_pairs(args), [(19, 32)])
        args.min_basefold_k_exp = 19
        with self.assertRaisesRegex(ValueError, 'No strictly decreasing chain'):
            MODEL.validate_args(args)

    def test_invalid_cli_ranges_fail_before_loading_distances(self):
        cases = [
            (['--min-k-exp', '18'], 'min-k-exp must be > 18'),
            (['--min-basefold-k-exp', '0'], 'min-basefold-k-exp must be positive'),
            (['--min-basefold-k-exp', '12'], 'below both ERA and BaseFold'),
            (['--final-message-exp', '-1'], 'final-message-exp must be non-negative'),
            (['--min-basefold-k-exp', '20'], 'No strictly decreasing chain'),
        ]
        for flags, message in cases:
            with self.subTest(flags=flags):
                result = subprocess.run([sys.executable, '-B', str(ROOT / 'proof-size-estimate.py'),
                                         '--optimize-k0', '--universal-message-exp', '24', *flags],
                                        cwd=ROOT, capture_output=True, text=True)
                self.assertEqual(result.returncode, 2)
                self.assertIn(message, result.stderr)


class DistanceCacheTests(unittest.TestCase):
    def test_missing_basefold18_is_computed_without_era_solves_or_cache_mutation(self):
        before = CACHE.read_bytes()
        with patch.object(MODEL, 'solve_era_params', side_effect=AssertionError('unnecessary ERA solve')):
            with patch.object(MODEL, 'load_module_from_path', wraps=MODEL.load_module_from_path) as loader:
                era, basefold = MODEL.get_or_build_distance_tables(arguments())
        self.assertEqual(CACHE.read_bytes(), before)
        self.assertTrue(all(log_k >= 19 for log_k, _ in era))
        self.assertIn((18, 4), basefold)
        self.assertAlmostEqual(basefold[(18, 4)].delta, .5773072101853065, places=14)
        self.assertEqual([call.args[0] for call in loader.call_args_list], ['basefold_distance_module'])

    def test_new_cache_era_requests_respect_input_floor(self):
        _, cached_era, _ = MODEL.read_distance_table(CACHE)
        with tempfile.TemporaryDirectory() as directory:
            args = arguments('--era-r-max', '4')
            args.distance_table_path = Path(directory) / 'new-cache.txt'
            def module(name, _path):
                return BASEFOLD if name == 'basefold_distance_module' else object()
            with patch.object(MODEL, 'load_module_from_path', side_effect=module):
                with patch.object(MODEL, 'solve_era_params',
                                  side_effect=lambda _module, k, r: cached_era[(k, r)]) as solve:
                    era, basefold = MODEL.get_or_build_distance_tables(args)
            self.assertEqual({call.args[1] for call in solve.call_args_list}, {19, 20})
            self.assertTrue(args.distance_table_path.exists())
            self.assertIn((18, 4), basefold)
            self.assertNotIn((18, 4), era)
            original = args.distance_table_path.read_bytes()
            # Even the supported old metadata migration is in memory only.
            args.distance_table_path.write_bytes(original.replace(b'distance_table_version=3',
                                                                  b'distance_table_version=2', 1))
            before = args.distance_table_path.read_bytes()
            with patch.object(MODEL, 'solve_era_params', side_effect=AssertionError('unexpected ERA solve')):
                MODEL.get_or_build_distance_tables(args)
            self.assertEqual(args.distance_table_path.read_bytes(), before)

    def test_separate_output_floor_recovers_small_strict_candidate(self):
        args = arguments()
        era, basefold = MODEL.get_or_build_distance_tables(args)
        budget = int((1 << 24) * MODEL.ERA_BLOCK_INV_RATE_HINT * MODEL.FIXED_ERA_STAGE0_R)
        best, _ = MODEL.optimize(args, era, basefold, [budget], conjecture=False)
        candidate = best[budget]
        self.assertEqual(candidate.k_exponents, (19, 18))
        self.assertAlmostEqual(MODEL.candidate_proof_size_kb(candidate), 2599.616, places=6)
        self.assertEqual(candidate.field_elements, 49719)
        self.assertEqual(candidate.hashes, 31519)
        self.assertLessEqual(candidate.total_oracle_length, budget)
        baseline = MODEL.optimize_baseline(args, basefold, budget, conjecture=False)
        self.assertAlmostEqual(MODEL.baseline_proof_size_kb(baseline), 3376.288, places=6)
        # The old restricted terminal search remains explicitly reproducible.
        args.min_basefold_k_exp = 19
        best, _ = MODEL.optimize(args, era, basefold, [budget], conjecture=False)
        self.assertEqual(best[budget].k_exponents, (20, 19))
        self.assertAlmostEqual(MODEL.candidate_proof_size_kb(best[budget]), 5362.784, places=6)


if __name__ == '__main__':
    unittest.main()
