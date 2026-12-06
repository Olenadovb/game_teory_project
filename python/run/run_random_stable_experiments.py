"""Small-market replication of Huang (2006), Section 6. Run from any directory."""
import argparse
import csv
import json
import random
import sys
from fractions import Fraction
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
from stable_matching.core import generate_preferences
from stable_matching.random_stable import analyze_market

CHECKS = ('t6_inclusion', 't6_order', 'women_optimal_preserved',
          't7_new_outcomes', 'cor2_dominance')


def trial_record(result, n, trial, market_seed):
    old, new = result['old'], result['new']
    gain = {m: result['before'].mean[m] - result['after'].mean[m]
            for m in result['baseline']}
    eligible = result['section3_realized'] is True
    row = {
        'n': n, 'trial': trial, 'market_seed': market_seed,
        'has_cabal': bool(result['cabal']), 'section3_realized': result['section3_realized'],
        'section6_target_reached': result['section6_target_reached'],
        'eligible': eligible, 'old_count': len(old), 'new_count': len(new),
        'added_count': len(new - old), 'lost_count': len(old - new),
        'expansion_ratio': Fraction(len(new), len(old)),
        'true_stability': Fraction(len(old & new), len(new)),
        'cabal_size': len(result['cabal']), 'helper_count': len(result['helpers']),
    }
    row.update({key: result[key] for key in CHECKS})
    for role in ('cabal', 'helpers', 'others'):
        group = result[role]
        row['gain_' + role] = mean(gain[m] for m in group) if eligible and group else None
    helpers = result['helpers']
    rewarded = sum(gain[m] > 0 for m in helpers)
    flat = sum(gain[m] == 0 for m in helpers)
    for key, count in [('better', rewarded), ('same', flat), ('worse', len(helpers) - rewarded - flat)]:
        row['helpers_' + key] = count if eligible and helpers else None
    row['any_helper_gains'] = rewarded > 0 if eligible and helpers else None
    row['all_helpers_gain'] = rewarded == len(helpers) if eligible and helpers else None
    return row


def mean_defined(rows, key):
    values = [r[key] for r in rows if r[key] is not None]
    return mean(values) if values else None


def summarize(rows):
    selected = [r for r in rows if r['has_cabal']]
    eligible = [r for r in rows if r['eligible']]
    helper_markets = [r for r in eligible if r['helper_count']]
    helper_count = sum(r['helper_count'] for r in helper_markets)
    result = {
        'n': rows[0]['n'], 'trials': len(rows), 'with_cabal': len(selected),
        'eligible': len(eligible), 'eligible_with_new': sum(r['added_count'] > 0 for r in eligible),
        'unverified_targets': len(selected) - len(eligible),
        'section6_target_misses': sum(r['section6_target_reached'] is False for r in selected),
        'eligible_helper_markets': len(helper_markets), 'eligible_helpers': helper_count,
    }
    for key in ('old_count', 'new_count', 'added_count', 'lost_count',
                'expansion_ratio', 'true_stability'):
        result['mean_' + key] = mean_defined(selected, key)
    for role in ('cabal', 'helpers', 'others'):
        result['mean_gain_' + role] = mean_defined(eligible, 'gain_' + role)
    for key in ('better', 'same', 'worse'):
        result['helper_share_' + key] = (
            Fraction(sum(r['helpers_' + key] for r in helper_markets), helper_count)
            if helper_count else None)
    for key in ('any_helper_gains', 'all_helpers_gain'):
        result['share_' + key] = mean_defined(helper_markets, key)
    for key in CHECKS:
        result[key + '_tested'] = sum(r[key] is not None for r in rows)
        result[key + '_flags'] = sum(r[key] is False for r in rows)
    return result


def example_record(path, focus=None):
    profile = json.loads(path.read_text(encoding='utf-8-sig'))
    men = {int(m): prefs for m, prefs in profile['men_prefs'].items()}
    women = {int(w): prefs for w, prefs in profile['women_prefs'].items()}
    result = analyze_market(men, women, profile['expected_cabal'])
    return {
        'source': profile['source'], 'men_order': sorted(men), 'cabal': result['cabal'],
        'helpers': result['helpers'], 'focus_man': profile.get('focus_man', focus),
        'old_matchings': sorted(result['old']), 'new_matchings': sorted(result['new']),
        'mean_before': result['before'].mean, 'mean_after': result['after'].mean,
        'top_k_before': result['before'].top_k, 'top_k_after': result['after'].top_k,
        'section3_realized': result['section3_realized'],
        **{key: result[key] for key in CHECKS},
    }


def write_csv(path, rows):
    with path.open('w', encoding='utf-8', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=rows[0].keys())
        writer.writeheader()
        for row in rows:
            writer.writerow({k: float(v) if isinstance(v, Fraction) else v for k, v in row.items()})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--trials', type=int, default=100, help='Independent profiles per size')
    parser.add_argument('--sizes', type=int, nargs='+', default=[3, 4, 5, 6])
    parser.add_argument('--seed', type=int, default=42)
    parser.add_argument('--output-dir', type=Path, default=ROOT / 'outputs' / 'results'/ 'random_stable')
    parser.add_argument('--examples-only', action='store_true', help='Write the two exact examples only')
    args = parser.parse_args()
    if args.trials < 1 or any(n < 1 or n > 7 for n in args.sizes):
        parser.error('Use positive --trials and sizes 1..7 (exact enumeration takes factorial time).')
    if len(set(args.sizes)) != len(args.sizes):
        parser.error('Enter each size once.')

    examples = {
        'figure2': example_record(ROOT / 'data' / 'figure2.json', focus=1),
        'helper_reward': example_record(ROOT / 'data' / 'random_stable_example.json'),
    }
    out = args.output_dir
    out.mkdir(parents=True, exist_ok=True)
    # Fractions in example JSON use strings such as "5/2" to preserve exact values.
    (out / 'random_stable_examples.json').write_text(
        json.dumps(examples, default=str, indent=2) + '\n', encoding='utf-8')
    for name, case in examples.items():
        m = case['focus_man']
        print(f"{name}: {len(case['old_matchings'])} -> {len(case['new_matchings'])} matchings; "
              f"man {m}: E[rank] {case['mean_before'][m]} -> {case['mean_after'][m]}")
    if args.examples_only:
        print(f'Examples saved in {out}')
        return

    trials, summaries, diagnostics = [], [], []
    for n in args.sizes:
        rng = random.Random(f'{args.seed}:{n}')
        rows = []
        for trial in range(1, args.trials + 1):
            market_seed = rng.getrandbits(64)
            men, women = generate_preferences(n, market_seed)
            result = analyze_market(men, women)
            row = trial_record(result, n, trial, market_seed)
            rows.append(row)
            flags = [key for key in CHECKS if row[key] is False]
            if row['section3_realized'] is False:
                flags.append('section3_target_unverified')
            if row['section6_target_reached'] is False:
                flags.append('section6_target_missed')
            if flags:
                diagnostics.append({
                    'n': n, 'trial': trial, 'market_seed': market_seed, 'flags': flags,
                    'men': men, 'women': women, 'cabal': result['cabal'], 'helpers': result['helpers'],
                    'reports': result['reports'], 'old': sorted(result['old']), 'new': sorted(result['new']),
                })
        summary = summarize(rows)
        summaries.append(summary)
        trials.extend(rows)
        print(f"n={n}: {summary['with_cabal']}/{args.trials} with cabal; "
              f"{summary['eligible']} eligible for T7; {summary['unverified_targets']} unverified")
    write_csv(out / 'random_stable_trials.csv', trials)
    write_csv(out / 'random_stable_results.csv', summaries)
    with (out / 'random_stable_diagnostics.jsonl').open('w', encoding='utf-8') as handle:
        for case in diagnostics:
            handle.write(json.dumps(case) + '\n')
    print(f'Saved {len(trials)} trials and {len(diagnostics)} diagnostic cases to {out}')


if __name__ == '__main__':
    main()
