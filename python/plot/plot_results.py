"""Generate PNG figures from the coalition Monte Carlo CSV files.

Usage: python plot_results.py [--input-dir outputs] [--output-dir outputs/figures]
Requires matplotlib; no pandas or experiment rerun is necessary.
"""
import argparse
import csv
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

def read_csv(path, required):
    with path.open(encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f)
        missing = set(required) - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f'{path}: missing columns {sorted(missing)}')
        rows = list(reader)
    if not rows:
        raise ValueError(f'{path}: no data rows')
    return rows


def number(row, key):
    value = row[key].strip()
    # Undefined conditional statistics must remain missing, not zero.
    return float(value) if value else math.nan


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input-dir', type=Path, default=ROOT / 'outputs')
    parser.add_argument('--output-dir', type=Path, default=None)
    args = parser.parse_args()
    out = args.output_dir or args.input_dir / 'figures'
    try:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        from matplotlib.ticker import PercentFormatter
    except ImportError:
        parser.exit(1, 'Install matplotlib first: python -m pip install matplotlib\n')

    required = ('n', 'trials', 'trials_with_cabal', 'coalition_probability',
                'coalition_ci95_low', 'coalition_ci95_high', 'avg_hopeless_fraction',
                'mean_rank_before', 'mean_rank_after', 'mean_rank_improvement_all',
                'mean_rank_improvement_given_cabal', 'mean_cabal_improvement',
                'improved_fraction_given_cabal', 'same_fraction_given_cabal',
                'worse_fraction_given_cabal', 'avg_cabal_size_given_cabal',
                'avg_accomplices_given_cabal', 'avg_unrewarded_liars_given_cabal',
                'target_mismatches', 'theorem4_failures')
    try:
        rows = sorted(read_csv(args.input_dir / 'coalition_results.csv', required),
                      key=lambda r: int(r['n']))
        trials = read_csv(args.input_dir / 'coalition_trials.csv',
                          ('n', 'has_cabal', 'cabal_size', 'accomplices_count'))
        # Validate that the two CSVs are from the same size/count configuration.
        counts = {}
        for r in trials:
            n = int(r['n'])
            total, selected = counts.get(n, (0, 0))
            counts[n] = (total + 1, selected + (r['has_cabal'].lower() == 'true'))
        expected = {int(r['n']): (int(r['trials']), int(r['trials_with_cabal'])) for r in rows}
        if len(expected) != len(rows) or counts != expected:
            raise ValueError('Summary and trial CSV counts disagree; rerun the experiment.')
    except (OSError, ValueError) as exc:
        parser.exit(1, f'{exc}\nRun run_coalition_experiments.py first.\n')

    out.mkdir(parents=True, exist_ok=True)
    x = list(range(len(rows)))
    labels = [r['n'] for r in rows]
    def values(key):
        return [number(r, key) for r in rows]

    def start(title, ylabel):
        fig, ax = plt.subplots(figsize=(8, 4.8), layout='constrained')
        ax.set(title=title, xlabel='Market size n (per side)', ylabel=ylabel,
               xticks=x, xticklabels=labels)
        ax.grid(axis='y', alpha=.25)
        ax.set_axisbelow(True)
        return fig, ax

    def save(fig, name):
        path = out / (name + '.png')
        fig.savefig(path, dpi=180, bbox_inches='tight')
        plt.close(fig)
        print(f'Saved {path}')

    def pct(ax):
        ax.yaxis.set_major_formatter(PercentFormatter(1))
        ax.set_ylim(0, 1.06)

    # 1. Frequency across ALL markets, with Wilson confidence intervals.
    fig, ax = start('Probability of finding a cabal', 'Fraction of markets')
    p, lo, hi = (values(k) for k in ('coalition_probability', 'coalition_ci95_low', 'coalition_ci95_high'))
    ax.errorbar(x, p, yerr=[[max(0, a-b) for a, b in zip(p, lo)],
                           [max(0, b-a) for a, b in zip(p, hi)]],
                fmt='o-', capsize=4, label='95% Wilson CI')
    for i, r in enumerate(rows):
        ax.annotate(f"{r['trials_with_cabal']}/{r['trials']}", (i, p[i]),
                    xytext=(0, -17 if p[i] > .85 else 10), textcoords='offset points', ha='center')
    pct(ax); ax.legend(loc='best'); save(fig, '01_coalition_probability')

    # 2. Baseline and manipulated rank, including no-cabal trials.
    fig, ax = start('Mean true partner rank (all markets)', 'Rank (1 = best)')
    ax.bar([i-.19 for i in x], values('mean_rank_before'), width=.38, label='Truthful GS')
    ax.bar([i+.19 for i in x], values('mean_rank_after'), width=.38, label='After coalition policy')
    ax.legend(); save(fig, '02_mean_partner_rank')

    # 3. SCC classification, not limited to the selected cabal.
    fig, ax = start('Cabalists and hopeless men (all markets)', 'Mean fraction of men')
    hopeless = values('avg_hopeless_fraction')
    cabalists = [1-v for v in hopeless]
    ax.bar(x, cabalists, label='Cabalists')
    ax.bar(x, hopeless, bottom=cabalists, label='Hopeless men')
    pct(ax); ax.legend(); save(fig, '03_cabalists_hopeless')

    # 4. Conditional outcomes; explicitly exclude markets without a cabal.
    fig, ax = start('Individual outcomes (markets with a cabal)', 'Mean fraction of men')
    bottom = [0.0] * len(rows)
    for key, label in [('improved_fraction_given_cabal', 'Improved'),
                       ('same_fraction_given_cabal', 'Same'),
                       ('worse_fraction_given_cabal', 'Worse')]:
        v = values(key)
        ax.bar(x, v, bottom=bottom, label=label)
        bottom = [a+b for a, b in zip(bottom, v)]
    for i, r in enumerate(rows):
        if int(r['trials_with_cabal']) == 0:
            ax.text(i, .05, 'N/A', ha='center')
    pct(ax); ax.legend(); save(fig, '04_individual_outcomes')

    # 5. Selected cycle structure: distinct groups can overlap.
    fig, ax = start('Coalition structure (markets with a cabal)', 'Mean number of men')
    for key, label, offset in [('avg_cabal_size_given_cabal', 'Cabal size', -.25),
                               ('avg_accomplices_given_cabal', 'Accomplices', 0),
                               ('avg_unrewarded_liars_given_cabal', 'Unrewarded liars', .25)]:
        ax.bar([i+offset for i in x], values(key), width=.25, label=label)
    ax.legend(); save(fig, '05_coalition_structure')

    # 6. Compare population-level and cabal-level benefits.
    fig, ax = start('Mean rank gain from manipulation', 'Rank before − rank after')
    for key, label in [('mean_rank_improvement_all', 'All men, all markets'),
                       ('mean_rank_improvement_given_cabal', 'All men, cabal markets'),
                       ('mean_cabal_improvement', 'Selected cabal members')]:
        ax.plot(x, values(key), 'o-', label=label)
    ax.axhline(0, linewidth=.8); ax.legend(); save(fig, '06_rank_improvement')

    # 7. Conditional diagnostic rates, not proof/disproof of theorems.
    fig, ax = start('Theorem diagnostics (markets with a cabal)', 'Fraction of selected cabals')
    den = values('trials_with_cabal')
    for key, label, offset in [('target_mismatches', 'Target mismatch (Thm. 2)', -.19),
                               ('theorem4_failures', 'No hopeless accomplice (Thm. 4)', .19)]:
        rate = [a/b if b else math.nan for a, b in zip(values(key), den)]
        ax.bar([i+offset for i in x], rate, width=.38, label=label)
    for i, d in enumerate(den):
        if not d:
            ax.text(i, .05, 'N/A', ha='center')
    pct(ax); ax.legend(); save(fig, '07_theorem_diagnostics')

    # 8. Actual joint distribution; marker area encodes repeated pairs.
    frequencies = {}
    for r in trials:
        if r['has_cabal'].lower() == 'true':
            pair = (int(r['cabal_size']), int(r['accomplices_count']))
            frequencies[pair] = frequencies.get(pair, 0) + 1
    fig, ax = plt.subplots(figsize=(8, 4.8), layout='constrained')
    if frequencies:
        pairs = sorted(frequencies)
        max_count = max(frequencies.values())
        ax.scatter([p[0] for p in pairs], [p[1] for p in pairs],
                   s=[20+220*math.sqrt(frequencies[p]/max_count) for p in pairs], alpha=.55)
        ax.text(.98, .02, 'Larger markers = more trials', transform=ax.transAxes, ha='right')
    else:
        ax.text(.5, .5, 'No cabals found', transform=ax.transAxes, ha='center')
    ax.set(title='Cabal size vs accomplices (all tested sizes pooled)',
           xlabel='Selected cabal size', ylabel='Number of accomplices')
    ax.grid(alpha=.25); save(fig, '08_cabal_vs_accomplices')
    print(f'Generated 8 figures in {out}')


    # 9. Conditional analysis of hopeless men
    fig, ax = start(
        'Hopeless men: all vs coalition markets',
        'Mean fraction of hopeless men'
    )

    conditional_hopeless = []

    for row in rows:
        n = int(row['n'])

        selected = [
            t for t in trials
            if int(t['n']) == n
            and t['has_cabal'].lower() == 'true'
        ]

        if selected:
            fraction = sum(
                int(t['hopeless_count']) / n
                for t in selected
            ) / len(selected)
        else:
            fraction = float('nan')

        conditional_hopeless.append(fraction)

    ax.plot(
        x,
        values('avg_hopeless_fraction'), marker='o', label='All markets')
    ax.plot(x, conditional_hopeless, marker='s', label='Markets with a cabal')
    pct(ax)
    ax.legend()
    save(fig, '09_conditional_hopeless')


if __name__ == '__main__':
    main()
