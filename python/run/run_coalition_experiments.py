"""Run Huang coalition replication and reproducible Monte Carlo experiments.

No third-party dependencies. Run from the repository root, e.g.:
    python run_coalition_experiments.py --trials 100 --sizes 3 5 10 --seed 42
"""
import argparse
import csv
import json
from itertools import permutations
import math
from pathlib import Path
import random
import statistics
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))

from stable_matching.core import gale_shapley, generate_preferences, is_stable, partner_ranks
from stable_matching.coalition import (
    build_envy_graph, classify_men, find_cabals, find_one_cabal, execute_coalition,
)


def mean(values):
    values = list(values)
    return statistics.mean(values) if values else None


def wilson_interval(successes, total):
    """95% Wilson interval for a binomial proportion."""
    p, z = successes / total, 1.959963984540054
    denominator = 1 + z*z/total
    center = (p + z*z/(2*total)) / denominator
    radius = z * math.sqrt(p*(1-p)/total + z*z/(4*total*total)) / denominator
    return max(0, center-radius), min(1, center+radius)


def load_figure2():
    data = json.loads((ROOT / 'data' / 'figure2.json').read_text(encoding='utf-8'))
    for key in ('men_prefs', 'women_prefs', 'expected_baseline',
                'expected_matching', 'expected_accomplices'):
        data[key] = {int(k): v for k, v in data[key].items()}
    return data


def run_figure2():
    """Discover all cycles; check the paper's specific B-D example."""
    data = load_figure2()
    men, women = data['men_prefs'], data['women_prefs']
    baseline = gale_shapley(men, women)
    graph = build_envy_graph(men, baseline)
    cabals = find_cabals(graph)
    # B-D is not fed into the discovery algorithm. It is selected only
    # after discovery so we can compare against the published example.
    expected = set(data['expected_cabal'])
    cabal = next((c for c in cabals if set(c) == expected), None)
    if cabal is None:
        raise AssertionError('Figure 2: published cabal was not discovered')
    result = execute_coalition(men, women, baseline, cabal)
    checks = {
        'baseline': baseline == data['expected_baseline'],
        'accomplices': {m: set(x) for m, x in result['accomplices'].items()}
        == {m: set(x) for m, x in data['expected_accomplices'].items()},
        'matching': result['new_matching'] == data['expected_matching'],
        'stable_reported': result['stable_reported'],
        'no_man_worse': result['no_man_worse'],
    }
    if not all(checks.values()):
        raise AssertionError(f'Figure 2 checks failed: {checks}')
    print('Figure 2 replication: PASS')
    print('  Discovered cabals:', [[chr(65+m) for m in c] for c in cabals])
    print('  Selected cabal:', [chr(65+m) for m in cabal])
    print('  Accomplices:', {chr(65+m): [chr(97+w) for w in x]
                              for m, x in result['accomplices'].items()})
    print('  Man    Before    After')
    for m in sorted(men):
        print(f"  {chr(65+m):3}    {result['ranks_before'][m]:6}    {result['ranks_after'][m]:5}")
    print('  Stable under true preferences:', result['stable_true'])
    return result


def run_trial(n, trial_id, seed, master_seed):
    men, women = generate_preferences(n, seed=seed)
    baseline = gale_shapley(men, women)
    if not is_stable(baseline, men, women):
        raise AssertionError('Baseline is not stable')
    graph = build_envy_graph(men, baseline)
    cabalists, hopeless = classify_men(graph)
    cabal = find_one_cabal(graph)
    if bool(cabal) != bool(cabalists):
        raise AssertionError('Cycle discovery and SCC classification disagree')
    before = partner_ranks(baseline, men)
    before_mean = mean(before.values())
    row = {
        'n': n, 'trial_id': trial_id, 'seed': seed, 'master_seed': master_seed,
        'selection_policy': 'first_dfs_cycle', 'has_cabal': bool(cabal),
        'cabal_size': 0, 'cabalist_count': len(cabalists), 'hopeless_count': len(hopeless),
        'hopeless_fraction': len(hopeless)/n, 'lemma3_holds': bool(hopeless),
        'accomplices_count': 0, 'actual_liars_count': 0, 'hopeless_accomplices': 0,
        'unrewarded_liars': 0, 'improved_count': 0, 'same_count': n, 'worse_count': 0,
        'mean_rank_before': before_mean, 'mean_rank_after': before_mean,
        'mean_rank_improvement': 0.0, 'mean_cabal_improvement': None,
        'stable_reported': True, 'stable_true': True, 'target_stable_reported': None,
        'target_realized': None, 'all_cabal_improved': None, 'no_man_worse': True,
        'theorem4_holds': None, 'all_liars_improved': None,
    }
    result = None
    if cabal:
        result = execute_coalition(men, women, baseline, cabal)
        after, comparison = result['ranks_after'], result['comparison']
        row.update({
            'cabal_size': len(cabal), 'accomplices_count': len(result['accomplices']),
            'actual_liars_count': len(result['actual_liars']),
            'hopeless_accomplices': len(result['hopeless_accomplices']),
            'unrewarded_liars': sum(comparison[m] == 'same' for m in result['actual_liars']),
            'improved_count': sum(v == 'improved' for v in comparison.values()),
            'same_count': sum(v == 'same' for v in comparison.values()),
            'worse_count': sum(v == 'worse' for v in comparison.values()),
            'mean_rank_after': mean(after.values()),
            'mean_rank_improvement': mean(before[m]-after[m] for m in men),
            'mean_cabal_improvement': mean(before[m]-after[m] for m in cabal),
        })
        for key in ('stable_reported', 'stable_true', 'target_stable_reported',
                    'target_realized', 'all_cabal_improved', 'no_man_worse',
                    'theorem4_holds', 'all_liars_improved'):
            row[key] = result[key]
    diagnostic = None
    flags = [k for k in ('lemma3_holds', 'stable_reported', 'target_stable_reported',
                         'target_realized', 'all_cabal_improved', 'no_man_worse',
                         'theorem4_holds') if row[k] is False]
    if row['all_liars_improved']:
        flags.append('all_liars_improved')
    if flags:
        diagnostic = {'n': n, 'trial_id': trial_id, 'seed': seed,
                      'flags': flags, 'men_prefs': men, 'women_prefs': women,
                      'baseline': baseline, 'envy_graph': graph,
                      'cabalists': sorted(cabalists), 'hopeless': sorted(hopeless),
                      'result': result}
    return row, diagnostic


def summarize(rows):
    selected = [r for r in rows if r['has_cabal']]
    total = len(rows)
    low, high = wilson_interval(len(selected), total)
    return {
        'n': rows[0]['n'], 'trials': total, 'trials_with_cabal': len(selected),
        'coalition_probability': len(selected)/total,
        'coalition_ci95_low': low, 'coalition_ci95_high': high,
        'avg_hopeless_fraction': mean(r['hopeless_fraction'] for r in rows),
        'avg_cabal_size_given_cabal': mean(r['cabal_size'] for r in selected),
        'avg_accomplices_given_cabal': mean(r['accomplices_count'] for r in selected),
        'avg_unrewarded_liars_given_cabal': mean(r['unrewarded_liars'] for r in selected),
        'mean_rank_before': mean(r['mean_rank_before'] for r in rows),
        'mean_rank_after': mean(r['mean_rank_after'] for r in rows),
        'mean_rank_improvement_all': mean(r['mean_rank_improvement'] for r in rows),
        'mean_rank_improvement_given_cabal': mean(r['mean_rank_improvement'] for r in selected),
        'mean_cabal_improvement': mean(r['mean_cabal_improvement'] for r in selected),
        'improved_fraction_all': mean(r['improved_count']/r['n'] for r in rows),
        'same_fraction_all': mean(r['same_count']/r['n'] for r in rows),
        'worse_fraction_all': mean(r['worse_count']/r['n'] for r in rows),
        'improved_fraction_given_cabal': mean(r['improved_count']/r['n'] for r in selected),
        'same_fraction_given_cabal': mean(r['same_count']/r['n'] for r in selected),
        'worse_fraction_given_cabal': mean(r['worse_count']/r['n'] for r in selected),
        'lemma3_failures': sum(not r['lemma3_holds'] for r in rows),
        'reported_stability_failures': sum(not r['stable_reported'] for r in selected),
        'target_mismatches': sum(not r['target_realized'] for r in selected),
        'cabal_improvement_failures': sum(not r['all_cabal_improved'] for r in selected),
        'no_worse_failures': sum(not r['no_man_worse'] for r in selected),
        'theorem4_failures': sum(not r['theorem4_holds'] for r in selected),
        'all_liars_improved_count': sum(r['all_liars_improved'] for r in selected),
        'true_stable_fraction_given_cabal': mean(r['stable_true'] for r in selected),
    }


def write_csv(path, rows):
    with path.open('w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def independent_stable(match, men, women):
    """Independent blocking-pair oracle for complete bijective matchings."""
    inverse = {w: m for m, w in match.items()}
    return not any(
        men[m].index(w) < men[m].index(match[m])
        and women[w].index(m) < women[w].index(inverse[w])
        for m in men for w in women
    )


def independent_cycles(men, base):
    """Independent exhaustive cycle oracle; only for small markets."""
    ids = sorted(men)
    return [c for k in range(2, len(ids) + 1)
            for c in permutations(ids, k) if c[0] == min(c)
            and all(men[m].index(base[c[(i + 1) % k]])
                    < men[m].index(base[m]) for i, m in enumerate(c))]


def inspect_diagnostic(n, seed, cabal):
    if n > 7:
        raise ValueError("Exhaustive diagnostics limited to n <= 7")
    men, women = generate_preferences(n, seed)
    base = gale_shapley(men, women)
    r = execute_coalition(men, women, base, cabal)
    reports = r['reported_preferences']
    ids = sorted(men)
    possible = [dict(zip(ids, p)) for p in permutations(sorted(women))]
    stable_true = [m for m in possible if independent_stable(m, men, women)]
    stable_reported = [m for m in possible if independent_stable(m, reports, women)]
    all_cycles = independent_cycles(men, base)
    hopeless = set(ids) - {m for c in all_cycles for m in c}
    # Independent verification of Definition 2 using the intended allocation.
    target = r['target_matching']
    expected_moves = {}
    for m in ids:
        moved = [target[j] for j in cabal
                 if men[m].index(target[j]) < men[m].index(target[m])
                 and women[target[j]].index(m) < women[target[j]].index(j)]
        if moved:
            expected_moves[m] = set(moved)
    assert expected_moves == {m: set(x) for m, x in r['accomplices'].items()}
    assert base in stable_true and target in stable_reported
    assert r['new_matching'] in stable_reported
    for prefs, best, matchings in [(men, base, stable_true),
                                   (reports, r['new_matching'], stable_reported)]:
        assert all(prefs[m].index(best[m]) <= prefs[m].index(s[m])
                   for m in ids for s in matchings)
    print(f'\nn={n}, seed={seed}, cabal={cabal}')
    print('All cycles:', all_cycles)
    print('Hopeless:', sorted(hopeless))
    print('Accomplices and demotions:', r['accomplices'])
    print('Stable reported matchings:', len(stable_reported))
    print('Man | baseline partner | target partner | actual partner | true ranks before -> after')
    for m in ids:
        print(f'{m:3} | {base[m]:16} | {target[m]:14} | {r["new_matching"][m]:14} | '
              f'{men[m].index(base[m])+1} -> {men[m].index(r["new_matching"][m])+1}')
    print('Target realized:', target == r['new_matching'])
    print('Hopeless accomplices:', sorted(hopeless & set(expected_moves)))
    print('Independent checks: PASS')
    return r, hopeless



def run_known_diagnostics():
    """Reproduce two previously observed deviations from the paper."""
    t2, _ = inspect_diagnostic(7, 59, [5, 6])
    assert not t2['target_realized'] and t2['no_man_worse'] and t2['all_cabal_improved']
    t4, h = inspect_diagnostic(5, 50, [0, 3])
    assert t4['target_realized'] and not (h & set(t4['accomplices']))
    other, h = inspect_diagnostic(5, 50, [2, 3])
    assert h & set(other['accomplices'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sizes', nargs='+', type=int, default=[3, 5, 10, 20, 50, 100])
    parser.add_argument('--trials', type=int, default=1000, help='trials per size')
    parser.add_argument('--seed', type=int, default=42, help='master RNG seed')
    parser.add_argument('--output-dir', type=Path, default=ROOT / 'outputs')
    parser.add_argument('--figure2-only', action='store_true')
    parser.add_argument('--diagnostics-only', action='store_true',
                        help='Run the independent exhaustive regression cases only')
    parser.add_argument('--skip-diagnostics', action='store_true',
                        help='Skip exhaustive checks of the known small cases')
    parser.add_argument('--inspect-flagged', type=int, default=0,
                        help='Independently inspect up to this many new flagged cases with n <= 7')
    args = parser.parse_args()
    if args.inspect_flagged < 0:
        parser.error('inspect-flagged must be nonnegative')
    if args.diagnostics_only:
        run_known_diagnostics()
        return
    if args.trials < 1 or any(n < 1 for n in args.sizes):
        parser.error('sizes and trials must be positive')
    if len(set(args.sizes)) != len(args.sizes):
        parser.error('sizes must be unique')
    run_figure2()
    if args.figure2_only:
        return
    if not args.skip_diagnostics:
        run_known_diagnostics()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    all_rows, summaries = [], []
    diagnostic_count = 0
    inspected_count = 0
    with (args.output_dir / 'coalition_diagnostics.jsonl').open('w', encoding='utf-8') as f:
        for n in args.sizes:
            # Independent stream per n
            rng = random.Random(f'{args.seed}:{n}')
            rows = []
            for trial_id in range(args.trials):
                seed = rng.getrandbits(64)
                row, diagnostic = run_trial(n, trial_id, seed, args.seed)
                rows.append(row)
                if diagnostic is not None:
                    f.write(json.dumps(diagnostic, sort_keys=True) + '\n')
                    diagnostic_count += 1
                    if (inspected_count < args.inspect_flagged and n <= 7
                            and diagnostic['result'] is not None):
                        inspect_diagnostic(n, seed, diagnostic['result']['cabal'])
                        inspected_count += 1
            summary = summarize(rows)
            summaries.append(summary)
            all_rows.extend(rows)
            print(f"n={n:3} | cabals={summary['trials_with_cabal']}/{args.trials} "
                  f"({summary['coalition_probability']:.1%}) | "
                  f"target mismatches={summary['target_mismatches']} | "
                  f"Theorem 4 flags={summary['theorem4_failures']}")
    write_csv(args.output_dir / 'coalition_trials.csv', all_rows)
    write_csv(args.output_dir / 'coalition_results.csv', summaries)
    print(f'Saved {len(all_rows)} trials and {diagnostic_count} diagnostic cases to {args.output_dir}')


if __name__ == '__main__':
    main()
