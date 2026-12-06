"""Generate PNGs from saved coalition, victim and random-stable experiment results.

Usage from the project root:
    python plot_results.py --strategy coalition --input-dir data/results/coalition
    python plot_results.py --strategy victim --input-dir data/results/victim
    python plot_results.py --strategy both --input-dir data/results

    python python/plot/plot_results.py --strategy random_stable
    python python/plot/plot_results.py --strategy all --input-dir data/results

Use 'both' for coalition + victim. Use 'all' to include random_stable.
An input root may contain flat files or one subdirectory per strategy.
"""
import argparse
import csv
import math
import json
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


def plot_coalition_results(input_dir, out):
    import matplotlib.pyplot as plt
    from matplotlib.ticker import PercentFormatter

    required = ('n', 'trials', 'trials_with_cabal', 'coalition_probability',
                'coalition_ci95_low', 'coalition_ci95_high', 'avg_hopeless_fraction',
                'mean_rank_before', 'mean_rank_after', 'mean_rank_improvement_all',
                'mean_rank_improvement_given_cabal', 'mean_cabal_improvement',
                'improved_fraction_given_cabal', 'same_fraction_given_cabal',
                'worse_fraction_given_cabal', 'avg_cabal_size_given_cabal',
                'avg_accomplices_given_cabal', 'avg_unrewarded_liars_given_cabal',
                'target_mismatches', 'theorem4_failures')
    rows = sorted(read_csv(input_dir / 'coalition_results.csv', required),
                  key=lambda r: int(r['n']))
    trials = read_csv(input_dir / 'coalition_trials.csv',
                      ('n', 'has_cabal', 'cabal_size', 'accomplices_count', 'hopeless_count'))
    # Validate that the two CSVs are from the same size/count configuration.
    counts = {}
    for r in trials:
        n = int(r['n'])
        total, selected = counts.get(n, (0, 0))
        counts[n] = (total + 1, selected + (r['has_cabal'].lower() == 'true'))
    expected = {int(r['n']): (int(r['trials']), int(r['trials_with_cabal'])) for r in rows}
    if len(expected) != len(rows) or counts != expected:
        raise ValueError('Summary and trial CSV counts disagree; rerun the experiment.')

    out.mkdir(parents=True, exist_ok=True)
    x = list(range(len(rows)))
    labels = [r['n'] for r in rows]
    def values(key):
        return [number(r, key) for r in rows]

    def start(title, ylabel):
        fig, ax = plt.subplots(figsize=(8, 4.8), layout='constrained')
        ax.set(title=title, xlabel='Market size n (per side)', ylabel=ylabel,
               xticks=x, xticklabels=labels)
        ax.set_xlim(-.5, len(x)-.5)  # Keep missing conditional points visible.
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


    # 9. Conditional analysis of hopeless men
    fig, ax = start(
        'Hopeless men: all vs coalition markets', 'Mean fraction of hopeless men')
    conditional_hopeless = []
    for row in rows:
        n = int(row['n'])
        selected = [t for t in trials if int(t['n']) == n and t['has_cabal'].lower() == 'true']
        if selected:
            fraction = sum(int(t['hopeless_count']) / n for t in selected) / len(selected)
        else:
            fraction = float('nan')
        conditional_hopeless.append(fraction)

    ax.plot( x, values('avg_hopeless_fraction'), marker='o', label='All markets')
    ax.plot(x, conditional_hopeless, marker='s', label='Markets with a cabal')
    pct(ax)
    ax.legend()
    save(fig, '09_conditional_hopeless')
    print(f'Generated 9 coalition figures in {out}')


def plot_victim_results(input_dir, out):
    """Plot victim-pair experiments and randomized alliance outcomes."""
    import matplotlib.pyplot as plt
    from matplotlib.ticker import PercentFormatter

    required = (
        'n', 'trials', 'markets_with_candidate_pair',
        'candidate_pair_market_fraction', 'tested_pairs',
        'lemma4_pass_fraction', 'victim_gets_target_fraction',
        'benefiter_improved_fraction', 'others_no_worse_fraction',
        'mean_victim_loss', 'mean_benefiter_gain',
        'markets_with_candidate_alliance', 'candidate_alliance_market_fraction',
        'successful_selected_uniform_alliances',
        'mean_expected_gain_given_candidate', 'mean_risk_given_candidate',
    )
    rows = sorted(read_csv(input_dir / 'victim_results.csv', required),
                  key=lambda r: int(r['n']))
    if len({int(r['n']) for r in rows}) != len(rows):
        raise ValueError('Victim summary contains duplicate market sizes.')
    for r in rows:
        total = int(r['trials'])
        candidate_pairs = int(r['markets_with_candidate_pair'])
        candidate_alliances = int(r['markets_with_candidate_alliance'])
        successful = int(r['successful_selected_uniform_alliances'])
        if not (total > 0 and 0 <= successful <= candidate_alliances
                <= candidate_pairs <= total):
            raise ValueError(f"Invalid victim market counts for n={r['n']}")
        if not math.isclose(number(r, 'candidate_pair_market_fraction'),
                            candidate_pairs / total, abs_tol=1e-8):
            raise ValueError(f"Inconsistent victim pair frequency for n={r['n']}")
        if not math.isclose(number(r, 'candidate_alliance_market_fraction'),
                            candidate_alliances / total, abs_tol=1e-8):
            raise ValueError(f"Inconsistent alliance frequency for n={r['n']}")

    out.mkdir(parents=True, exist_ok=True)
    x = list(range(len(rows)))
    labels = [r['n'] for r in rows]
    tested = [int(r['tested_pairs']) for r in rows]
    alliances = [int(r['markets_with_candidate_alliance']) for r in rows]

    def values(key):
        return [number(r, key) for r in rows]

    def start(title, ylabel):
        fig, ax = plt.subplots(figsize=(8, 4.8), layout='constrained')
        ax.set(title=title, xlabel='Market size n (per side)', ylabel=ylabel,
               xticks=x, xticklabels=labels)
        ax.set_xlim(-.5, len(x)-.5)  # Keep missing conditional points visible.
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

    def mark_na(ax, counts):
        for i, count in enumerate(counts):
            if not count:
                ax.text(i, .05, 'N/A', ha='center',
                        transform=ax.get_xaxis_transform(), color='0.4')

    # 1. Frequency across ALL markets, not conditional on a victim pair.
    fig, ax = start('Probability of finding a candidate victim pair',
                    'Fraction of all markets')
    p = values('candidate_pair_market_fraction')
    ax.plot(x, p, 'o-', color='tab:blue', label='Candidate victim pair')
    for i, r in enumerate(rows):
        ax.annotate(f"{r['markets_with_candidate_pair']}/{r['trials']}", (i, p[i]),
                    xytext=(0, -17 if p[i] > .85 else 10),
                    textcoords='offset points', ha='center')
    pct(ax); ax.legend(); save(fig, '01_victim_availability')

    # 2. Verify each conclusion and their intersection among TESTED pairs.
    fig, ax = start('Verification of Lemma 4', 'Fraction of tested victim pairs')
    for key, label, marker in [
        ('victim_gets_target_fraction', 'Victim gets target', 'o'),
        ('benefiter_improved_fraction', 'Benefiter improves', 's'),
        ('others_no_worse_fraction', 'Other men no worse', '^'),
    ]:
        ax.plot(x, values(key), marker=marker, label=label)
    ax.plot(x, values('lemma4_pass_fraction'), 'D--', color='black',
            linewidth=2, label='All three conclusions hold')
    mark_na(ax, tested)
    pct(ax); ax.legend(); save(fig, '02_lemma4_verification')

    # 3. Positive loss = victim worsens; positive gain = benefiter improves.
    fig, ax = start('Victim loss vs benefiter gain', 'Mean change in true partner rank')
    ax.bar([i-.19 for i in x], values('mean_victim_loss'),
           width=.38, color='tab:red', label='Victim loss')
    ax.bar([i+.19 for i in x], values('mean_benefiter_gain'),
           width=.38, color='tab:green', label='Benefiter gain')
    ax.axhline(0, color='black', linewidth=.8)
    mark_na(ax, tested)
    ax.legend(); save(fig, '03_victim_loss_benefiter_gain')

    # 4. Use ALL markets as the denominator for BOTH series.
    # A success means every member of the selected uniform cycle improves.
    fig, ax = start('Candidate and successful uniform alliances',
                    'Fraction of all markets')
    successful = [int(r['successful_selected_uniform_alliances']) / int(r['trials'])
                  for r in rows]
    ax.bar([i-.19 for i in x], values('candidate_alliance_market_fraction'),
           width=.38, color='tab:blue', label='Candidate cycle found')
    ax.bar([i+.19 for i in x], successful,
           width=.38, color='tab:green', label='Successful selected alliance')
    for i, r in enumerate(rows):
        ax.annotate(str(r['successful_selected_uniform_alliances']),
                    (i+.19, successful[i]), xytext=(0, 3),
                    textcoords='offset points', ha='center', fontsize=8)
    pct(ax); ax.legend(); save(fig, '04_alliance_availability_success')

    # 5. Conditional on finding a candidate cycle; positive means better.
    fig, ax = start('Expected rank gain (selected candidate alliances)',
                    'Baseline rank − expected rank')
    ax.plot(x, values('mean_expected_gain_given_candidate'), 'o-',
            color='tab:purple', label='Mean expected gain')
    ax.axhline(0, color='black', linestyle='--', linewidth=1, label='No change')
    mark_na(ax, alliances)
    ax.legend(); save(fig, '05_alliance_expected_improvement')

    # 6. Mean probability of a worse TRUE rank under the uniform policy.
    fig, ax = start('Risk of receiving a worse partner (candidate alliances)',
                    'Mean individual probability of deterioration')
    ax.plot(x, values('mean_risk_given_candidate'), 'o-',
            color='tab:red', label='Mean individual risk')
    mark_na(ax, alliances)
    pct(ax); ax.legend(); save(fig, '06_alliance_risk')

    # 7. Figure 3 replication from actual JSON, no hardcoded outcomes.
    figure_count = 6
    figure3_path = input_dir / 'figure3_result.json'
    if figure3_path.exists():
        with figure3_path.open(encoding='utf-8') as f:
            data = json.load(f)

        alliance = data['alliance']
        members = sorted(alliance['alliance'])
        baseline = [alliance['ranks_before'][str(m)] for m in members]
        expected_paper = [data['published_expected_rank_ABC'] for m in members]
        expected_actual = [alliance['expected_ranks'][str(m)] for m in members]
        positions = list(range(len(members)))
        labels = [chr(65 + m) for m in members]

        fig, ax = plt.subplots(figsize=(8, 4.8), layout='constrained')
        width = .25
        ax.bar([i-width for i in positions], baseline, width=width,
               color='tab:gray', label='Truthful GS')
        ax.bar(positions, expected_paper, width=width,
               color='tab:blue', label='Paper expectation')
        ax.bar([i+width for i in positions], expected_actual, width=width,
               color='tab:orange', label='Actual expectation')
        ax.set(title='Figure 3: paper vs actual alliance outcome',
               xlabel='Alliance member', ylabel='Expected rank (1 = best)',
               xticks=positions, xticklabels=labels)
        ax.grid(axis='y', alpha=.25)
        ax.set_axisbelow(True)
        ax.legend()
        save(fig, '07_figure3_replication')
        figure_count += 1
    else:
        print('Skipped Figure 3: figure3_result.json not found')

    print(f'Generated {figure_count} victim figures in {out}')


def plot_random_stable_results(input_dir, out):
    """Draw Section 6 figures from the runner's saved CSV and exact examples."""
    from fractions import Fraction
    import matplotlib.pyplot as plt
    from matplotlib.ticker import PercentFormatter

    out.mkdir(parents=True, exist_ok=True)

    def save(fig, name):
        path = out / (name + '.png')
        fig.savefig(path, dpi=180, bbox_inches='tight')
        plt.close(fig)
        print(f'Saved {path}')

    examples_path = input_dir / 'random_stable_examples.json'
    summary_path = input_dir / 'random_stable_results.csv'
    if examples_path.is_file():
        examples = json.loads(examples_path.read_text(encoding='utf-8'))
        case = examples['helper_reward']
        m = str(case['focus_man'])
        before, after = [[float(Fraction(s)) for s in case[key][m]]
                         for key in ('top_k_before', 'top_k_after')]
        k = list(range(1, len(before) + 1))
        fig, ax = plt.subplots(figsize=(7.2, 4.4), layout='constrained')
        ax.step([0] + k, [0] + before, where='post', marker='o', label='Truthful')
        ax.step([0] + k, [0] + after, where='post', marker='s', linestyle='--', label='After reports')
        ax.set(title='A rewarded helper in the 4 × 4 example', xlabel='Top k on the true preference list',
               ylabel='Probability of receiving a top-k partner', xticks=k, ylim=(0, 1.06))
        ax.yaxis.set_major_formatter(PercentFormatter(1))
        ax.legend()
        save(fig, '08_helper_top_k_example')
        if not summary_path.is_file():
            print('Only the example plot is available. Run the trials to generate figures 01–07.')
            return

    checks = [('t6_inclusion', 'T6 · inclusion'), ('t6_order', 'T6 · order'),
              ('women_optimal_preserved', 'Women-optimal'),
              ('t7_new_outcomes', 'T7 · new outcomes'), ('cor2_dominance', 'Cor. 2 · top-k')]
    groups = [('cabal', 'Cabal'), ('helpers', 'Helpers outside cabal'), ('others', 'Others')]
    required = ['n', 'with_cabal', 'eligible', 'eligible_helper_markets', 'eligible_helpers',
                'mean_old_count', 'mean_new_count', 'mean_expansion_ratio', 'mean_true_stability',
                'share_any_helper_gains', 'share_all_helpers_gain']
    required += ['mean_gain_' + group for group, _ in groups]
    required += ['helper_share_' + outcome for outcome in ('better', 'same', 'worse')]
    required += [key + suffix for key, _ in checks for suffix in ('_flags', '_tested')]
    rows = sorted(read_csv(summary_path, required), key=lambda r: int(r['n']))
    x = list(range(len(rows)))

    def values(key):
        return [number(r, key) for r in rows]

    def axes(title, ylabel, denominator, unit='markets', percent=False):
        fig, ax = plt.subplots(figsize=(8, 4.8), layout='constrained')
        labels = [f"{r['n']}\n({r[denominator]})" for r in rows]
        ax.set(title=title, xlabel=f'Market size n ({unit} in parentheses)', ylabel=ylabel,
               xticks=x, xticklabels=labels, xlim=(-.5, len(x) - .5))
        ax.grid(axis='y', alpha=.25)
        ax.set_axisbelow(True)
        if percent:
            ax.set_ylim(0, 1.06)
            ax.yaxis.set_major_formatter(PercentFormatter(1))
        for i, r in enumerate(rows):
            if int(r[denominator]) == 0:
                ax.text(i, .05, 'N/A', ha='center', transform=ax.get_xaxis_transform())
        return fig, ax

    fig, ax = axes('Stable matchings on markets with a selected cabal', 'Mean number of matchings', 'with_cabal')
    ax.bar([i - .18 for i in x], values('mean_old_count'), .36, label='Truthful lists')
    ax.bar([i + .18 for i in x], values('mean_new_count'), .36, label='Reported lists')
    ax.legend()
    save(fig, '01_stable_matching_counts')

    fig, ax = axes('How much does the stable set expand?', 'Mean of |L′| / |L| per market', 'with_cabal')
    ax.axhline(1, linestyle=':', color='gray', label='Same number of matchings')
    ax.plot(x, values('mean_expansion_ratio'), 'o-', label='Markets with a cabal')
    ax.legend()
    save(fig, '02_expansion_ratio')

    fig, ax = plt.subplots(figsize=(8, 4.8), layout='constrained')
    for j, (key, _) in enumerate(checks):
        for i, row in enumerate(rows):
            tested, flags = int(row[key + '_tested']), int(row[key + '_flags'])
            label = f'{flags}/{tested}' if tested else 'N/A'
            color = 'darkred' if flags else ('black' if tested else 'gray')
            ax.text(i, j, label, ha='center', va='center', color=color)
    ax.set(title='Diagnostic flags / markets tested', xlabel='Market size n',
           xticks=x, xticklabels=[r['n'] for r in rows], xlim=(-.5, len(x) - .5),
           yticks=range(len(checks)), yticklabels=[label for _, label in checks],
           ylim=(len(checks) - .5, -.5))
    save(fig, '03_theorem_diagnostics')

    fig, ax = axes('Expected true-rank gain in eligible markets', 'Mean gain (before − after)', 'eligible')
    ax.axhline(0, color='gray', linewidth=.8)
    for (group, label), marker in zip(groups, ('o', 's', '^')):
        ax.plot(x, values('mean_gain_' + group), marker=marker, label=label)
    ax.legend()
    save(fig, '04_gain_by_role')

    fig, ax = axes('Individual helpers in eligible markets', 'Share of helper observations',
                   'eligible_helpers', unit='helpers', percent=True)
    bottom = [0.] * len(rows)
    for key, label in [('better', 'Improved'), ('same', 'Unchanged'), ('worse', 'Worsened')]:
        share = values('helper_share_' + key)
        ax.bar(x, share, bottom=bottom, label=label)
        bottom = [a + b for a, b in zip(bottom, share)]
    ax.legend()
    save(fig, '05_helper_outcomes')

    fig, ax = axes('How often do helpers strictly gain?', 'Share of eligible markets with helpers',
                   'eligible_helper_markets', percent=True)
    ax.bar([i - .18 for i in x], values('share_any_helper_gains'), .36, label='At least one helper')
    ax.bar([i + .18 for i in x], values('share_all_helpers_gain'), .36, label='All helpers')
    ax.legend()
    save(fig, '06_markets_with_rewarded_helpers')

    fig, ax = axes('Stability under true preferences after the reports', 'Mean P(true-stable outcome)',
                   'with_cabal', percent=True)
    ax.plot(x, values('mean_true_stability'), 'o-')
    save(fig, '07_true_stability_probability')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--strategy', choices=['coalition', 'victim', 'random_stable', 'both', 'all'],
                        default='coalition', help='Strategy to visualize')
    parser.add_argument('--input-dir', type=Path, default=ROOT / 'outputs')
    parser.add_argument('--output-dir', type=Path, default=None)
    args = parser.parse_args()

    try:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot  # check the plotting dependency at startup
    except ImportError:
        parser.exit(1, 'Install matplotlib first: python -m pip install matplotlib\n')

    plotters = {'coalition': plot_coalition_results, 'victim': plot_victim_results,
               'random_stable': plot_random_stable_results}
    modes = {'both': ('coalition', 'victim'), 'all': tuple(plotters)}
    strategies = modes.get(args.strategy, (args.strategy,))
    combined = len(strategies) > 1
    for strategy in strategies:
        input_dir = args.input_dir
        nested = input_dir / strategy
        inputs = [f'{strategy}_results.csv']
        if strategy == 'random_stable':
            inputs.append('random_stable_examples.json')
        # Combined modes prefer per-strategy directories. A direct single-mode
        # input wins over nested files when it already contains the summary.
        if (combined or not (input_dir / inputs[0]).is_file()) and any(
                (nested / name).is_file() for name in inputs):
            input_dir = nested
        if args.output_dir is not None:
            out = args.output_dir / strategy if combined else args.output_dir
        elif combined and input_dir == args.input_dir:
            out = input_dir / 'figures' / strategy
        else:
            out = input_dir / 'figures'

        try:
            plotters[strategy](input_dir, out)
        except (OSError, ValueError, KeyError, TypeError) as exc:
            parser.exit(1, f'{exc}\nCheck or run run_{strategy}_experiments.py first.\n')


if __name__ == '__main__':
    main()
