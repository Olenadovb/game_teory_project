from pathlib import Path
import csv

ROOT = Path(__file__).resolve().parents[2]
BASE_DIR = ROOT / "outputs" / "results" / "baseline"
FIG_DIR = BASE_DIR / "figures"

def read_csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))

def ensure_dirs():
    FIG_DIR.mkdir(parents=True, exist_ok=True)

def plot_individual_outcomes(plt, rows):
    n_vals = [int(r["n"]) for r in rows]
    same = [float(r["same_pct"]) for r in rows]
    worse = [float(r["worse_pct"]) for r in rows]
    improved = [float(r["improved_pct"]) for r in rows]

    fig, ax = plt.subplots(figsize=(10, 6))
    width = 0.6

    ax.bar(n_vals, same, width=width, label="Same")
    ax.bar(n_vals, worse, width=width, bottom=same, label="Worse")
    ax.bar(
        n_vals,
        improved,
        width=width,
        bottom=[s + w for s, w in zip(same, worse)],
        label="Improved",
    )

    ax.set_title("Individual manipulation outcomes")
    ax.set_xlabel("Market size n")
    ax.set_ylabel("Share of tested reports (%)")
    ax.set_ylim(0, 100)
    ax.legend()
    ax.grid(axis="y", linestyle="--", alpha=0.4)

    for x, s, w, imp in zip(n_vals, same, worse, improved):
        ax.text(x, s / 2, f"{s:.1f}%", ha="center", va="center", fontsize=10)
        ax.text(x, s + w / 2, f"{w:.1f}%", ha="center", va="center", fontsize=10)
        if imp > 0:
            ax.text(x, s + w + imp / 2, f"{imp:.1f}%", ha="center", va="center", fontsize=10)

    fig.tight_layout()
    out = FIG_DIR / "01_individual_outcomes.png"
    fig.savefig(out, dpi=200, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved: {out}")

def plot_baseline_rank(plt, rows):
    n_vals = [int(r["n"]) for r in rows]
    avg_rank = [float(r["average_baseline_rank"]) for r in rows]

    fig, ax = plt.subplots(figsize=(10, 6))
    ax.plot(n_vals, avg_rank, marker="o")

    ax.set_title("Average baseline partner rank")
    ax.set_xlabel("Market size n")
    ax.set_ylabel("Average true rank (lower is better)")
    ax.grid(True, linestyle="--", alpha=0.4)

    for x, y in zip(n_vals, avg_rank):
        ax.text(x, y + 0.03, f"{y:.3f}", ha="center", va="bottom", fontsize=10)

    fig.tight_layout()
    out = FIG_DIR / "02_baseline_rank.png"
    fig.savefig(out, dpi=200, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved: {out}")


def plot_lemma1_improvement(plt, rows):
    n_vals = [int(r["n"]) for r in rows]
    rates = [float(r["lemma1_improvement_rate_pct"]) for r in rows]

    x = list(range(len(n_vals)))

    fig, ax = plt.subplots(figsize=(9, 5))
    bars = ax.bar(x, rates, width=0.55)

    ax.set_title("Lemma 1: Markets Where at Least One Man Improves")
    ax.set_xlabel("Market size n")
    ax.set_ylabel("Markets with strict improvement (%)")

    # Show only tested market sizes
    ax.set_xticks(x)
    ax.set_xticklabels(n_vals)

    # Better visible scale
    ax.set_ylim(0, max(7, max(rates) + 1))
    ax.set_yticks(range(0, 8))
    ax.grid(axis="y", linestyle="--", alpha=0.3)
    ax.set_axisbelow(True)

    for bar, rate in zip(bars, rates):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 0.12,
            f"{rate:.1f}%",
            ha="center",
            fontsize=11
        )

    fig.tight_layout()

    out = FIG_DIR / "03_lemma1_improvement.png"
    fig.savefig(out, dpi=200)
    plt.close(fig)

    print(f"Saved: {out}")


def main():
    try:
        import matplotlib.pyplot as plt
    except ImportError:
        raise SystemExit("Install matplotlib first: python -m pip install matplotlib")

    ensure_dirs()

    individual_path = BASE_DIR / "individual_manipulation.csv"
    lemma_path = BASE_DIR / "lemma_checks.csv"

    individual_rows = read_csv(individual_path)
    lemma_rows = read_csv(lemma_path)

    plot_individual_outcomes(plt, individual_rows)
    plot_baseline_rank(plt, individual_rows)
    plot_lemma1_improvement(plt, lemma_rows)

if __name__ == "__main__":
    main()