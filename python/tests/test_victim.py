"""Independent tests using only the standard library."""
import json
from pathlib import Path
import sys
import unittest
from itertools import permutations

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
from stable_matching.core import gale_shapley, generate_preferences, is_stable
from stable_matching.victim import (
    find_victim_pairs, generate_victim_reports, execute_victim, evaluate_alliance,
)


def direct_pairs(men, women, base):
    """Direct translation of the three paper hypotheses, without optimization."""
    return set((m, b) for m, b in permutations(men, 2)
               if men[m].index(base[m]) < men[m].index(base[b])
               and men[b].index(base[m]) < men[b].index(base[b])
               and all(women[base[b]].index(m) < women[base[b]].index(other)
                       for other in men if other not in (m, b)
                       and men[other].index(base[b]) < men[other].index(base[other])))


class VictimTests(unittest.TestCase):
    def setUp(self):
        data = json.loads((ROOT / 'data/figure3.json').read_text())
        self.men, self.women = ({int(k): v for k, v in data[key].items()}
                                for key in ('men_prefs', 'women_prefs'))
        self.base = gale_shapley(self.men, self.women)

    def test_pair_discovery_matches_literal_definition(self):
        for n in range(1, 11):
            for seed in range(100):
                men, women = generate_preferences(n, seed)
                base = gale_shapley(men, women)
                self.assertEqual(set(find_victim_pairs(men, women, base)),
                                 direct_pairs(men, women, base))

    def test_report_changes_only_victim(self):
        original = {m: p.copy() for m, p in self.men.items()}
        r = generate_victim_reports(self.men, self.base, 0, 2)
        self.assertEqual(r[0], [1, 3, 2, 0, 4])
        self.assertEqual([m for m in r if r[m] != original[m]], [0])
        self.assertEqual(self.men, original)

    def test_published_counterexample(self):
        r = execute_victim(self.men, self.women, self.base, 0, 2)
        self.assertFalse(r['lemma4_holds'])
        self.assertFalse(r['target_stable_reported'])
        self.assertTrue(r['stable_reported'])
        self.assertEqual(r['new_matching'], {0: 2, 1: 0, 2: 1, 3: 4, 4: 3})

    def test_other_paper_actions_work(self):
        for pair in [(1, 0), (2, 1), (0, 3)]:
            r = execute_victim(self.men, self.women, self.base, *pair)
            self.assertTrue(r['lemma4_holds'])
            self.assertTrue(r['victim_worse'])
            self.assertGreater(r['benefiter_gain'], 0)

    def test_alliance_exact_expectation(self):
        a = evaluate_alliance(self.men, self.women, self.base, [0, 2, 1])
        self.assertAlmostEqual(a['expected_ranks'][0], 8/3)
        self.assertAlmostEqual(a['expected_ranks'][1], 3)
        self.assertAlmostEqual(a['expected_ranks'][2], 11/3)
        self.assertAlmostEqual(a['risk_probability'][0], 1/3)
        self.assertAlmostEqual(a['risk_probability'][1], 2/3)
        self.assertAlmostEqual(a['risk_probability'][2], 2/3)
        self.assertFalse(a['all_members_expected_improvement'])
        self.assertFalse(a['all_members_risk_free'])

    def test_bad_input(self):
        with self.assertRaises(ValueError):
            execute_victim(self.men, self.women, self.base, 0, 1)
        with self.assertRaises(ValueError):
            evaluate_alliance(self.men, self.women, self.base, [0, 2, 1], [1, 1, 1])


if __name__ == '__main__':
    unittest.main()
