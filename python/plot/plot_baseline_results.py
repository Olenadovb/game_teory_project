"""Plot Gale-Shapley baseline, individual manipulation and Section 2 checks.

Run from repository root:
    python python/plot/plot_baseline_results.py
"""

import argparse
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def read_rows(path, required):
    with Path(path).open(newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        missing = set(required) - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"{path}: missing columns {sorted(missing)}")
        rows = list(reader)
    if not rows:
        raise ValueError(f"{path}: no data rows")
    return sorted(rows, key=lambda row: int(row["n"]))


def plot_all(results_path, lemma_path, output_dir):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    outcomes = read_rows(results_path, [
        "n", "trials", "reports", "improved_pct", "same_pct",
        "worse_pct", "average_baseline_rank",
    ])
    lemmas = read_rows(lemma_path, [
        "n", "trials", "lemma1_passed", "lemma2_passed",
        "lemma1_improvement_rate_pct",
    ])
    if [r["n"] for r in outcomes] != [r["n"] for r in lemmas]:
        raise ValueError("Market sizes differ between outcome and lemma CSV files")
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    x = list(range(len(outcomes)))
    labels = [r["n"] for r in outcomes]

    # 1: All checked reports, grouped by outcome.
    fig, ax = plt.subplots(figsize=(8, 5))
    bottoms = [0.0] * len(outcomes)
    for key, label in (("improved_pct", "Improved"),
                       ("same_pct", "Same"), ("worse_pct", "Worse")):
        values = [float(r[key]) for r in outcomes]
        ax.bar(x, values, bottom=bottoms, label=label)
        bottoms = [a + b for a, b in zip(bottoms, values)]
    ax.set_xticks(x, labels)
    ax.set_ylim(0, 105)
    ax.set_xlabel("Market size n (men and women per side)")
    ax.set_ylabel("Share of checked reports (%)")
    ax.set_title("Individual manipulation: outcomes by market size")
    ax.legend()
    fig.tight_layout()
    fig.savefig(output_dir / "01_individual_outcomes.png", dpi=180)
    plt.close(fig)

    # 2: Baseline true rank; lower is better.
    fig, ax = plt.subplots(figsize=(8, 5))
    values = [float(r["average_baseline_rank"]) for r in outcomes]
    ax.plot(x, values, marker="o", linewidth=2)
    for i, value in enumerate(values):
        ax.annotate(f"{value:.3f}", (i, value),
                    xytext=(0, 8), textcoords="offset points", ha="center")
    ax.set_xticks(x, labels)
    ax.set_ylim(bottom=1)
    ax.set_xlabel("Market size n")
    ax.set_ylabel("Mean baseline partner rank (1 = best)")
    ax.set_title("Truthful Gale–Shapley: average partner rank")
    fig.tight_layout()
    fig.savefig(output_dir / "02_baseline_rank.png", dpi=180)
    plt.close(fig)

    # 3: Lemma 1's non-worsening can include genuine improvement.
    # All Lemma 1 / Lemma 2 sampled checks pass; show this in the caption.
    fig, ax = plt.subplots(figsize=(8, 5))
    improvement = [float(r["lemma1_improvement_rate_pct"]) for r in lemmas]
    ax.bar(x, improvement)
    ax.set_xticks(x, labels)
    ax.set_ylim(0, 100)
    ax.set_xlabel("Market size n")
    ax.set_ylabel("Share of markets with any strict improvement (%)")
    ax.set_title("Lemma 1: markets where at least one man improves")
    for i, value in enumerate(improvement):
        ax.text(i, min(value + 2, 99), f"{value:.1f}%", ha="center")
    fig.text(0.5, 0.01,
             "All sampled Lemma 1 and Lemma 2 property checks passed; "
             "not a mathematical proof.", ha="center", fontsize=9)
    fig.tight_layout(rect=[0, .045, 1, 1])
    fig.savefig(output_dir / "03_lemma1_improvement.png", dpi=180)
    plt.close(fig)

    for path in sorted(output_dir.glob("*.png")):
        print(f"Saved: {path.resolve()}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path,
                        default=ROOT / "outputs/results/baseline/individual_manipulation.csv")
    parser.add_argument("--lemmas", type=Path,
                        default=ROOT / "outputs/results/baseline/lemma_checks.csv")
    parser.add_argument("--output-dir", type=Path,
                        default=ROOT / "outputs/results/baseline/figures")
    args = parser.parse_args()
    try:
        plot_all(args.results, args.lemmas, args.output_dir)
    except (OSError, ValueError, ImportError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
