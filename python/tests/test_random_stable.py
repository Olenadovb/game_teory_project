"""Exact and integration checks for the Section 6 replication."""
import copy
import csv
import itertools
import json
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
sys.path.insert(0, str(ROOT / 'python' / 'run'))
from stable_matching.core import generate_preferences, is_stable
from stable_matching.random_stable import analyze_market, enumerate_stable_matchings, section6_reports
import run.run_random_stable_experiments as runner


def fixture(name):
    profile = json.loads((ROOT / 'data' / name).read_text(encoding='utf-8-sig'))
    return ({int(i): row for i, row in profile['men_prefs'].items()},
            {int(i): row for i, row in profile['women_prefs'].items()},
            profile['expected_cabal'])


class TestRandomStable(unittest.TestCase):
    def test_exact_set_agrees_with_independent_blocking_pair_check(self):
        for seed in range(12):
            men, women = generate_preferences(4, seed)
            ids = sorted(men)
            oracle = {p for p in itertools.permutations(ids)
                      if is_stable(dict(zip(ids, p)), men, women)}
            self.assertEqual(enumerate_stable_matchings(men, women), oracle)

    def test_reports_priority_and_original_order(self):
        # 1 belongs to both K and A(K), 2 is a helper, 3 is an outsider.
        men = {m: [4, 1, 0, 3, 2] for m in range(5)}
        men[0] = [3, 4, 1, 0, 2]
        baseline = {0: 0, 1: 3, 2: 2, 3: 4, 4: 1}
        target = {**baseline, 0: 3, 1: 0}
        original = copy.deepcopy(men)
        reports = section6_reports(men, baseline, target, [0, 1], {1: [4], 2: [3, 4]})
        self.assertEqual(reports[1], [0, 3, 4, 1, 2])
        self.assertEqual(reports[2], [1, 0, 2, 4, 3])
        self.assertEqual(reports[3], men[3])
        self.assertEqual(men, original)

    def test_figure2(self):
        result = analyze_market(*fixture('figure2.json'))
        self.assertEqual((len(result['old']), len(result['new'])), (1, 2))
        self.assertLess(result['old'], result['new'])
        self.assertEqual(result['helpers'], [0, 4])
        self.assertEqual(result['reports'][0], [0, 4, 1, 3, 2])
        for m in (1, 3):
            self.assertEqual((result['before'].mean[m], result['after'].mean[m]), (3, 2))
        for m in result['helpers']:
            self.assertEqual(result['before'].top_k[m], result['after'].top_k[m])
        for flag in (*runner.CHECKS, 'section3_realized', 'section6_target_reached'):
            self.assertIs(result[flag], True)

    def test_rewarded_helper(self):
        result = analyze_market(*fixture('random_stable_example.json'))
        self.assertEqual(result['helpers'], [3])
        self.assertEqual(result['old'], {(0, 1, 3, 2), (2, 1, 3, 0)})
        self.assertEqual(result['new'], result['old'] | {(1, 3, 0, 2)})
        self.assertEqual(result['before'].mean[3], Fraction(5, 2))
        self.assertEqual(result['after'].mean[3], Fraction(7, 3))
        self.assertEqual(result['before'].top_k[3][1], Fraction(1, 2))
        self.assertEqual(result['after'].top_k[3][1], Fraction(2, 3))
        row = runner.trial_record(result, 4, 1, 59)
        self.assertEqual(row['gain_helpers'], Fraction(1, 6))
        self.assertEqual(row['true_stability'], Fraction(2, 3))
        self.assertTrue(row['any_helper_gains'] and row['all_helpers_gain'])

    def test_no_cabal_has_no_conditional_observations(self):
        result = analyze_market({0: [0]}, {0: [0]})
        self.assertEqual(result['old'], result['new'])
        row = runner.trial_record(result, 1, 1, 0)
        summary = runner.summarize([row])
        self.assertIsNone(row['t7_new_outcomes'])
        self.assertEqual(summary['t7_new_outcomes_tested'], 0)
        self.assertEqual(summary['eligible_helpers'], 0)
        self.assertIsNone(summary['mean_expansion_ratio'])
        self.assertIsNone(summary['share_all_helpers_gain'])

    def test_unverified_section3_target_excluded_only_from_conditional_checks(self):
        result = analyze_market(*generate_preferences(5, 12552))
        self.assertIs(result['section3_realized'], False)
        summary = runner.summarize([runner.trial_record(result, 5, 1, 12552)])
        self.assertEqual(summary['unverified_targets'], 1)
        self.assertEqual(summary['t6_inclusion_tested'], 1)
        self.assertEqual(summary['cor2_dominance_tested'], 0)
        self.assertEqual(summary['t7_new_outcomes_flags'], 0)
        self.assertIsNone(summary['mean_gain_cabal'])

    def test_plot_dispatch_with_mixed_flat_and_nested_inputs(self):
        sys.path.insert(0, str(ROOT / 'python' / 'plot'))
        import plot_results as plots
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            nested = base / 'random_stable'
            nested.mkdir()
            (nested / 'random_stable_examples.json').touch()
            for mode, count in [('both', 0), ('all', 1), ('random_stable', 1)]:
                with self.subTest(mode=mode), patch.object(plots, 'plot_coalition_results') as coalition, \
                     patch.object(plots, 'plot_victim_results') as victim, \
                     patch.object(plots, 'plot_random_stable_results') as random_stable, \
                     patch.object(sys, 'argv', ['plot_results.py', '--strategy', mode, '--input-dir', str(base)]):
                    plots.main()
                    self.assertEqual(coalition.call_count, int(mode in ('both', 'all')))
                    self.assertEqual(victim.call_count, int(mode in ('both', 'all')))
                    self.assertEqual(random_stable.call_count, count)
                    if count:
                        random_stable.assert_called_with(nested, nested / 'figures')

    def test_runner_and_plot_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'random_stable'
            command = [sys.executable, str(ROOT / 'python/run/run_random_stable_experiments.py'),
                       '--output-dir', str(out), '--sizes', '1', '4', '--trials', '4', '--seed', '42']
            plot = [sys.executable, str(ROOT / 'python/plot/plot_results.py'),
                    '--strategy', 'random_stable', '--input-dir', tmp]
            subprocess.run(command + ['--examples-only'], check=True, capture_output=True)
            subprocess.run(plot, check=True, capture_output=True)
            self.assertEqual(len(list((out / 'figures').glob('*.png'))), 1)
            subprocess.run(command, check=True, capture_output=True)
            csv_path = out / 'random_stable_trials.csv'
            snapshot = csv_path.read_bytes()
            subprocess.run(command, check=True, capture_output=True)
            self.assertEqual(csv_path.read_bytes(), snapshot)
            with csv_path.open(newline='', encoding='utf-8') as handle:
                self.assertEqual(len(list(csv.DictReader(handle))), 8)
            subprocess.run(plot, check=True, capture_output=True)
            images = list((out / 'figures').glob('*.png'))
            self.assertEqual(len(images), 8)
            self.assertTrue(all(p.read_bytes().startswith(b'\x89PNG\r\n\x1a\n') for p in images))


if __name__ == '__main__':
    unittest.main()
