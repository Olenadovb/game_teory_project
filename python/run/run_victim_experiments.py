"""Reproduce Huang Section 5 and test victim actions and uniform alliances."""
import argparse
import csv
from itertools import permutations
import json
from pathlib import Path
import random
import statistics
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
from stable_matching.core import gale_shapley, generate_preferences, is_stable
from stable_matching.victim import (find_victim_pairs, execute_victim, find_one_alliance, evaluate_alliance)


def mean(values):
    values = list(values)
    return statistics.mean(values) if values else None


def write_csv(path, rows, fields=None):
    with path.open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fields or list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def blocking_pairs(matching, men, women):
    """Independent oracle: return all mutually preferred unmatched pairs."""
    owner = {w: m for m, w in matching.items()}
    return [(m, w) for m in men for w in women
            if men[m].index(w) < men[m].index(matching[m])
            and women[w].index(m) < women[w].index(owner[w])]


def check_small_outcome(result, women):
    """Brute-force all matchings for the five-person Figure 3."""
    reports = result['reported_preferences']
    ids = sorted(reports)
    stable = [dict(zip(ids, p)) for p in permutations(sorted(women))
               if not blocking_pairs(dict(zip(ids, p)), reports, women)]
    actual = result['new_matching']
    assert actual in stable
    assert all(reports[m].index(actual[m]) <= reports[m].index(s[m]) for s in stable for m in ids)
    return len(stable)


def run_figure3(output_dir):
    data = json.loads((ROOT / 'data' / 'figure3.json').read_text())
    for key in ('men_prefs', 'women_prefs', 'expected_baseline', 'expected_a_matching'):
        data[key] = {int(k): v for k, v in data[key].items()}
    men, women = data['men_prefs'], data['women_prefs']
    baseline = gale_shapley(men, women)
    assert baseline == data['expected_baseline']
    pairs = find_victim_pairs(men, women, baseline)
    assert all(tuple(pair) in pairs for pair in data['expected_pairs'])
    alliance = data['expected_alliance']
    evaluation = evaluate_alliance(men, women, baseline, alliance)
    a = evaluation['outcomes'][0]
    assert a['reported_preferences'][0] == [1, 3, 2, 0, 4]  # bdcae
    blockers = blocking_pairs(a['target_matching'], a['reported_preferences'], women)
    stable_counts = [check_small_outcome(r, women) for r in evaluation['outcomes']]
    # Check the discrepancy. Figure 3's prose says C receives a,
    # while its printed rank row even repeats c for A and C.
    assert a['target_matching'] == data['expected_a_matching']
    assert blockers == [(3, 0)]  # D and a block the claimed swap
    assert a['new_matching'] == {0: 2, 1: 0, 2: 1, 3: 4, 4: 3}
    assert not a['lemma4_holds']
    assert not evaluation['all_members_expected_improvement']
    print('Figure 3: baseline and paper reports reproduced; published outcome NOT reproduced.')
    print('  Valid candidate pairs:', [(chr(65+x), chr(65+y)) for x, y in pairs])
    print('  Victim A -> C: actual ranks:', a['ranks_after'])
    print('  Blocking pairs in intended swap:', [(chr(65+m), chr(97+w)) for m, w in blockers])
    print('  Victim   Benefiter   Actual ranks A/B/C/D/E   Lemma 4')
    for r in evaluation['outcomes']:
        print(f"  {chr(65+r['victim']):8} {chr(65+r['benefiter']):11} "
              f"{[r['ranks_after'][m] for m in sorted(men)]!s:24} {r['lemma4_holds']}")
    print('  Man    Baseline   Paper expected   Actual expected   Risk')
    for m in alliance:
        print(f"  {chr(65+m):3}    {evaluation['ranks_before'][m]:8}   "
              f"{8/3:14.4f}   {evaluation['expected_ranks'][m]:15.4f}   "
              f"{evaluation['risk_probability'][m]:.1%}")
    print('  Independent exhaustive stable/men-optimal checks: PASS')
    # All permutations of the promoted left portion also fail to
    # realize the published A->C result, not just the chosen ordering.
    alternatives = []
    for left in permutations([1, 3, 2]):
        reports = {**men, 0: list(left) + [0, 4]}
        new = gale_shapley(reports, women)
        alternatives.append({'report': reports[0], 'matching': new})
        assert new == a['new_matching']
    report = {'paper_data': data, 'valid_pairs': pairs, 'alliance': evaluation,
              'blocking_pairs_in_a_target': blockers,
              'stable_reported_matching_counts': stable_counts,
              'alternative_a_reports': alternatives,
              'published_expected_rank_ABC': 8/3}
    (output_dir / 'figure3_result.json').write_text(json.dumps(report, indent=2))
    return report


PAIR_FIELDS = [
    'n', 'trial_id', 'seed', 'victim', 'benefiter', 'victim_loss', 'benefiter_gain',
    'victim_gets_target', 'victim_worse', 'benefiter_improved', 'others_no_worse',
    'lemma4_holds', 'target_realized', 'target_stable_reported', 'stable_reported',
    'stable_true', 'improved_count', 'worse_count',
]


def run_trial(n, trial_id, seed, sample_count, selection_rng):
    men, women = generate_preferences(n, seed)
    baseline = gale_shapley(men, women)
    assert is_stable(baseline, men, women)
    pairs = find_victim_pairs(men, women, baseline)
    chosen = (pairs if sample_count == 0 or len(pairs) <= sample_count
              else selection_rng.sample(pairs, sample_count))
    pair_rows, diagnostics = [], []
    for victim, benefiter in chosen:
        result = execute_victim(men, women, baseline, victim, benefiter)
        if not result['stable_reported']:
            raise AssertionError('Gale–Shapley returned an unstable reported matching')
        row = {'n': n, 'trial_id': trial_id, 'seed': seed,
               **{key: result[key] for key in PAIR_FIELDS[3:-2]},
               'improved_count': sum(v == 'improved' for v in result['comparison'].values()),
               'worse_count': sum(v == 'worse' for v in result['comparison'].values())}
        pair_rows.append(row)
        if not result['lemma4_holds'] or not result['target_stable_reported']:
            diagnostics.append({'kind': 'victim', 'n': n, 'trial_id': trial_id, 'seed': seed,
                                'men_prefs': men, 'women_prefs': women, 'result': result,
                                'target_blocking_pairs': blocking_pairs(
                                    result['target_matching'], result['reported_preferences'], women)})
    alliance = find_one_alliance(men, pairs)
    trial = {'n': n, 'trial_id': trial_id, 'seed': seed,
             'candidate_pair_count': len(pairs), 'tested_pair_count': len(pair_rows),
             'lemma4_pass_count': sum(r['lemma4_holds'] for r in pair_rows),
             'has_candidate_alliance': bool(alliance), 'alliance_size': len(alliance or []),
             'successful_uniform_alliance': None, 'alliance_lemma4_holds': None,
             'mean_alliance_expected_gain': None, 'min_alliance_expected_gain': None,
             'mean_alliance_risk': None}
    if alliance:
        r = evaluate_alliance(men, women, baseline, alliance)
        gains = [r['expected_improvement'][m] for m in alliance]
        trial.update(successful_uniform_alliance=r['all_members_expected_improvement'],
                     alliance_lemma4_holds=r['all_lemma4_hold'],
                     mean_alliance_expected_gain=mean(gains),
                     min_alliance_expected_gain=min(gains),
                     mean_alliance_risk=mean(r['risk_probability'][m] for m in alliance))
        diagnostics.append({'kind': 'alliance', 'n': n, 'trial_id': trial_id, 'seed': seed,
                            'men_prefs': men, 'women_prefs': women, 'result': r})
    return trial, pair_rows, diagnostics


def summarize(trials, pairs):
    candidates = [r for r in trials if r['candidate_pair_count']]
    alliances = [r for r in trials if r['has_candidate_alliance']]
    successes = [r for r in alliances if r['successful_uniform_alliance']]
    return {'n': trials[0]['n'], 'trials': len(trials),
            'markets_with_candidate_pair': len(candidates),
            'candidate_pair_market_fraction': len(candidates)/len(trials),
            'avg_candidate_pairs': mean(r['candidate_pair_count'] for r in trials),
            'tested_pairs': len(pairs),
            'lemma4_passes': sum(r['lemma4_holds'] for r in pairs),
            'lemma4_failures': sum(not r['lemma4_holds'] for r in pairs),
            'lemma4_pass_fraction': mean(r['lemma4_holds'] for r in pairs),
            'victim_gets_target_fraction': mean(r['victim_gets_target'] for r in pairs),
            'benefiter_improved_fraction': mean(r['benefiter_improved'] for r in pairs),
            'others_no_worse_fraction': mean(r['others_no_worse'] for r in pairs),
            'target_stable_fraction': mean(r['target_stable_reported'] for r in pairs),
            'target_realized_fraction': mean(r['target_realized'] for r in pairs),
            'mean_victim_loss': mean(r['victim_loss'] for r in pairs),
            'mean_benefiter_gain': mean(r['benefiter_gain'] for r in pairs),
            'markets_with_candidate_alliance': len(alliances),
            'candidate_alliance_market_fraction': len(alliances)/len(trials),
            'successful_selected_uniform_alliances': len(successes),
            'successful_fraction_given_candidate': mean(r['successful_uniform_alliance'] for r in alliances),
            'mean_expected_gain_given_candidate': mean(r['mean_alliance_expected_gain'] for r in alliances),
            'mean_risk_given_candidate': mean(r['mean_alliance_risk'] for r in alliances)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sizes', type=int, nargs='+', default=[3, 5, 10, 20, 50, 100])
    parser.add_argument('--trials', type=int, default=1000)
    parser.add_argument('--seed', type=int, default=42)
    parser.add_argument('--pairs-per-trial', type=int, default=1,
                        help='Uniformly sample up to this many candidate pairs; 0 tests all')
    parser.add_argument('--output-dir', type=Path, default=ROOT / 'outputs')
    parser.add_argument('--figure3-only', action='store_true')
    args = parser.parse_args()
    if (args.trials < 1 or args.pairs_per_trial < 0 or any(n < 1 for n in args.sizes)
            or len(set(args.sizes)) != len(args.sizes)):
        parser.error('Use positive unique sizes, positive trials, and nonnegative pairs-per-trial')
    args.output_dir.mkdir(parents=True, exist_ok=True)
    run_figure3(args.output_dir)
    if args.figure3_only:
        return
    trials, pairs, summaries = [], [], []
    with (args.output_dir / 'victim_diagnostics.jsonl').open('w') as f:
        for n in args.sizes:
            rng = random.Random(f'{args.seed}:{n}')  # same markets as coalition runner
            selection_rng = random.Random(f'victim-selection:{args.seed}:{n}')
            n_trials, n_pairs = [], []
            for trial_id in range(args.trials):
                trial, pair_rows, diagnostics = run_trial(
                    n, trial_id, rng.getrandbits(64), args.pairs_per_trial, selection_rng)
                n_trials.append(trial)
                n_pairs.extend(pair_rows)
                for diagnostic in diagnostics:
                    f.write(json.dumps(diagnostic) + '\n')
            trials.extend(n_trials)
            pairs.extend(n_pairs)
            summary = summarize(n_trials, n_pairs)
            summaries.append(summary)
            print(f"n={n:3} | candidate markets={summary['markets_with_candidate_pair']}/{args.trials}"
                  f" | Lemma 4 passes={summary['lemma4_passes']}/{summary['tested_pairs']}"
                  f" | successful selected alliances={summary['successful_selected_uniform_alliances']}/"
                  f"{summary['markets_with_candidate_alliance']}")
    write_csv(args.output_dir / 'victim_trials.csv', trials)
    write_csv(args.output_dir / 'victim_pairs.csv', pairs, PAIR_FIELDS)
    write_csv(args.output_dir / 'victim_results.csv', summaries)
    print('Saved experiment outputs to', args.output_dir)


if __name__ == '__main__':
    main()
