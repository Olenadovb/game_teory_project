"""Unit, replication and regression tests for Huang's coalition strategy."""
import copy
import sys
import unittest
from itertools import permutations
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'src'))

from stable_matching.core import gale_shapley, generate_preferences, is_stable, partner_ranks
from stable_matching.coalition import (
    build_envy_graph, strongly_connected_components, classify_men,
    find_one_cabal, find_cabals, build_target_matching, find_accomplices,
    generate_coalition_reports, execute_coalition,
)

from python.run.run_coalition_experiments import (load_figure2, run_trial, summarize, wilson_interval)


def canonical(cycle):
    """Normalize cycle rotation, but preserve edge direction."""
    i = cycle.index(min(cycle))
    return tuple(cycle[i:] + cycle[:i])


def brute_cycles(graph):
    """Independent exhaustive oracle for small integer-ID graphs."""
    return {p for k in range(2, len(graph) + 1)
            for p in permutations(graph, k)
            if p[0] == min(p) and all(p[(i+1) % k] in graph[m]
                                      for i, m in enumerate(p))}


class GraphTests(unittest.TestCase):
    def test_envy_graph(self):
        men = {0: [0, 2, 1], 1: [1, 0, 2], 2: [2, 1, 0]}
        baseline = {0: 2, 1: 0, 2: 1}
        self.assertEqual(build_envy_graph(men, baseline), {0: [1], 1: [2], 2: [0]})

    def test_scc_and_classification(self):
        graph = {0: [1], 1: [2], 2: [0, 3], 3: [4], 4: []}
        components = {frozenset(c) for c in strongly_connected_components(graph)}
        self.assertEqual(components, {frozenset({0, 1, 2}), frozenset({3}), frozenset({4})})
        self.assertEqual(classify_men(graph), ({0, 1, 2}, {3, 4}))

    def test_cycles_and_direction(self):
        graph = {0: [1, 2], 1: [0, 2], 2: [0, 1]}
        expected = {(0, 1), (0, 2), (1, 2), (0, 1, 2), (0, 2, 1)}
        self.assertEqual({canonical(c) for c in find_cabals(graph)}, expected)
        self.assertIn(canonical(find_one_cabal(graph)), expected)
        self.assertEqual(len(find_cabals(graph, max_cycles=1)), 1)

    def test_no_cabals(self):
        for graph in ({0: []}, {0: [1], 1: [2], 2: []}):
            self.assertIsNone(find_one_cabal(graph))
            self.assertEqual(find_cabals(graph), [])
            self.assertEqual(classify_men(graph), (set(), set(graph)))

    def test_against_exhaustive_oracle(self):
        for n in range(2, 7):
            for seed in range(12):
                with self.subTest(n=n, seed=seed):
                    men, women = generate_preferences(n, seed)
                    graph = build_envy_graph(men, gale_shapley(men, women))
                    expected = brute_cycles(graph)
                    cycles = find_cabals(graph)
                    self.assertEqual(len(cycles), len(expected))
                    self.assertEqual({canonical(c) for c in cycles}, expected)
                    cabalists = {m for c in expected for m in c}
                    self.assertEqual(classify_men(graph), (cabalists, set(graph)-cabalists))
                    found = find_one_cabal(graph)
                    if expected:
                        self.assertIn(canonical(found), expected)
                    else:
                        self.assertIsNone(found)


class CoalitionTests(unittest.TestCase):
    def setUp(self):
        data = load_figure2()
        self.men, self.women = data['men_prefs'], data['women_prefs']
        self.baseline = gale_shapley(self.men, self.women)
        self.data = data
        cycles = find_cabals(build_envy_graph(self.men, self.baseline))
        self.cabal = next(c for c in cycles if set(c) == set(data['expected_cabal']))

    def test_figure2_discovery(self):
        graph = build_envy_graph(self.men, self.baseline)
        self.assertEqual(self.baseline, self.data['expected_baseline'])
        self.assertEqual(len(find_cabals(graph)), 6)
        self.assertEqual(classify_men(graph), ({0, 1, 2, 3}, {4}))

    def test_accomplices(self):
        moves = find_accomplices(self.men, self.women, self.baseline, self.cabal)
        self.assertEqual({m: set(x) for m, x in moves.items()},
                         {m: set(x) for m, x in self.data['expected_accomplices'].items()})

    def test_reports(self):
        moves = find_accomplices(self.men, self.women, self.baseline, self.cabal)
        reports = generate_coalition_reports(self.men, self.baseline, moves)
        self.assertEqual(reports[0], [0, 4, 3, 2, 1])
        self.assertEqual(reports[4], [4, 2, 0, 3, 1])
        for m in self.men:
            self.assertCountEqual(reports[m], self.men[m])
            self.assertIsNot(reports[m], self.men[m])
            if m not in moves:
                self.assertEqual(reports[m], self.men[m])
            for w in moves.get(m, []):
                self.assertLess(self.men[m].index(w), self.men[m].index(self.baseline[m]))
                self.assertGreater(reports[m].index(w), reports[m].index(self.baseline[m]))

    def test_target_direction_and_invalid_cabals(self):
        men = {0: [0, 2, 1], 1: [1, 0, 2], 2: [2, 1, 0]}
        baseline = {0: 2, 1: 0, 2: 1}
        self.assertEqual(build_target_matching(men, baseline, [0, 1, 2]), {0: 0, 1: 1, 2: 2})
        for cycle in ([0], [0, 0], [0, 2, 1], [0, 99]):
            with self.subTest(cycle=cycle), self.assertRaises(ValueError):
                build_target_matching(men, baseline, cycle)
        with self.assertRaises(ValueError):
            generate_coalition_reports(men, baseline, {0: [1]})

    def test_figure2_outcome_and_stability(self):
        result = execute_coalition(self.men, self.women, self.baseline, self.cabal)
        self.assertEqual(result['target_matching'], self.data['expected_matching'])
        self.assertEqual(result['new_matching'], self.data['expected_matching'])
        self.assertEqual(result['ranks_before'], {0: 3, 1: 3, 2: 3, 3: 3, 4: 4})
        self.assertEqual(result['ranks_after'], {0: 3, 1: 1, 2: 3, 3: 1, 4: 4})
        self.assertTrue(result['target_realized'])
        self.assertTrue(result['stable_reported'])
        self.assertFalse(result['stable_true'])
        self.assertTrue(result['no_man_worse'])
        self.assertTrue(result['theorem4_holds'])
        self.assertFalse(result['all_liars_improved'])

    def test_input_not_mutated(self):
        original = copy.deepcopy((self.men, self.women, self.baseline))
        execute_coalition(self.men, self.women, self.baseline, self.cabal)
        self.assertEqual((self.men, self.women, self.baseline), original)

    def test_random_market_properties(self):
        found = 0
        for n in (3, 5, 10, 20):
            for seed in range(35):
                with self.subTest(n=n, seed=seed):
                    men, women = generate_preferences(n, seed)
                    baseline = gale_shapley(men, women)
                    graph = build_envy_graph(men, baseline)
                    cabalists, hopeless = classify_men(graph)
                    self.assertTrue(hopeless)  # Lemma 3
                    self.assertTrue(is_stable(baseline, men, women))
                    cycle = find_one_cabal(graph)
                    self.assertEqual(bool(cycle), bool(cabalists))
                    if not cycle:
                        continue
                    found += 1
                    result = execute_coalition(men, women, baseline, cycle)
                    self.assertTrue(result['stable_reported'])
                    self.assertTrue(result['target_stable_reported'])
                    self.assertTrue(result['no_man_worse'])  # Lemma 1
                    self.assertTrue(result['all_cabal_improved'])
                    self.assertFalse(result['all_liars_improved'])  # Theorem 1
                    self.assertFalse(result['stable_true'])
                    self.assertEqual(result['ranks_after'], partner_ranks(result['new_matching'], men))
        self.assertGreater(found, 0)


class ExperimentTests(unittest.TestCase):
    def test_no_cabal_trial(self):
        row, diagnostic = run_trial(1, 0, 0, 42)
        self.assertFalse(row['has_cabal'])
        self.assertEqual(row['same_count'], 1)
        self.assertEqual(row['mean_rank_improvement'], 0)
        self.assertIsNone(row['target_realized'])
        self.assertIsNone(diagnostic)
        summary = summarize([row])
        self.assertEqual(summary['coalition_probability'], 0)
        self.assertIsNone(summary['mean_cabal_improvement'])

    def test_reproducibility_and_summary(self):
        self.assertEqual(run_trial(10, 0, 42, 42), run_trial(10, 0, 42, 42))
        rows = [run_trial(10, i, i, 42)[0] for i in range(20)]
        summary = summarize(rows)
        count = sum(r['has_cabal'] for r in rows)
        self.assertEqual(summary['trials_with_cabal'], count)
        self.assertAlmostEqual(summary['coalition_probability'], count / len(rows))
        self.assertAlmostEqual(sum(summary[k] for k in ('improved_fraction_all', 'same_fraction_all', 'worse_fraction_all')), 1)
        self.assertEqual(summary['target_mismatches'], sum(r['target_realized'] is False for r in rows))
        self.assertEqual(summary['theorem4_failures'], sum(r['theorem4_holds'] is False for r in rows))

    def test_wilson_interval(self):
        for successes in (0, 50, 100):
            lo, hi = wilson_interval(successes, 100)
            self.assertGreaterEqual(lo, 0)
            self.assertLessEqual(hi, 1)
            self.assertLessEqual(lo, successes/100 + 1e-12)
            self.assertGreaterEqual(hi, successes/100 - 1e-12)

    def test_target_mismatch_regression(self):
        men, women = generate_preferences(7, 59)
        result = execute_coalition(men, women, gale_shapley(men, women), [5, 6])
        self.assertFalse(result['target_realized'])
        self.assertTrue(result['target_stable_reported'])
        self.assertTrue(result['stable_reported'])
        self.assertTrue(result['all_cabal_improved'])
        self.assertTrue(result['no_man_worse'])

    def test_theorem4_flag_regression(self):
        # Record a known diagnostic; do not force the theorem check to pass.
        row, diagnostic = run_trial(5, 0, 50, 42)
        self.assertFalse(row['theorem4_holds'])
        self.assertTrue(row['target_realized'])
        self.assertIn('theorem4_holds', diagnostic['flags'])
        self.assertEqual(diagnostic['result']['hopeless_accomplices'], [])


if __name__ == '__main__':
    unittest.main()
