"""Gale-Shapley baseline, individual strategy-proofness, and Huang Section 2.

Run from the repository root:
    python python/run/run_baseline_experiments.py --trials 500 --sizes 3 4 5 10 --seed 42
"""

import argparse
import csv
from pathlib import Path
import random
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from stable_matching import (  # noqa: E402
    exhaustive_individual_search,
    gale_shapley,
    generate_preferences,
    is_stable,
    partner_ranks,
    sample_individual_search,
    section2_misreports,
)


def write_csv(path, rows):
    """Save summarized experiment results as UTF-8 CSV."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"Saved: {path.resolve()}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trials", type=int, default=500, help="Markets per n")
    parser.add_argument("--sizes", nargs="+", type=int, default=[3, 4, 5, 10])
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument(
        "--samples", type=int, default=100,
        help="Individual reports sampled per market when n > 6",
    )
    parser.add_argument("--output", type=Path, default=ROOT / "outputs/results/baseline/individual_manipulation.csv")
    parser.add_argument(
        "--lemma-output", type=Path,
        default=ROOT / "outputs/results/baseline/lemma_checks.csv",
    )
    args = parser.parse_args()
    if args.trials < 1 or args.samples < 1 or not args.sizes or any(n < 1 for n in args.sizes):
        parser.error("trials, samples, and each n must be positive")

    rng = random.Random(args.seed)
    outcome_rows = []
    lemma_rows = []

    for n in args.sizes:
        totals = {"improved": 0, "same": 0, "worse": 0, "reports": 0}
        baseline_rank_sum = 0.0
        lemma1_passed = 0
        lemma2_passed = 0
        lemma1_strict_improvement = 0  # At least one man improves (true rank).
        lemma1_no_change = 0
        lemma2_changed = 0

        for _ in range(args.trials):
            men, women = generate_preferences(n, seed=rng.randrange(2**32))
            baseline = gale_shapley(men, women)
            assert is_stable(baseline, men, women)
            true_before = partner_ranks(baseline, men)
            baseline_rank_sum += sum(true_before.values()) / n

            # Only one selected man misreports; all other participants are truthful.
            man = rng.choice(list(men))
            if n <= 6:
                result = exhaustive_individual_search(men, women, man, gale_shapley)
            else:
                result = sample_individual_search(
                    men, women, man, gale_shapley,
                    samples=args.samples, seed=rng.randrange(2**32),
                )
            for key in totals:
                totals[key] += result[key]

            # Huang Section 2: a random non-empty set of men may misreport.
            liars = rng.sample(list(men), rng.randint(1, n))
            for mode in ("lemma1", "lemma2"):
                reported = section2_misreports(men, baseline, liars, rng, mode)
                changed = gale_shapley(reported, women)
                assert is_stable(changed, reported, women)
                true_after = partner_ranks(changed, men)

                if mode == "lemma1":
                    assert all(true_after[m] <= true_before[m] for m in men), (
                        "Lemma 1 property violated: a man received a worse true rank"
                    )
                    lemma1_passed += 1
                    if any(true_after[m] < true_before[m] for m in men):
                        lemma1_strict_improvement += 1
                    else:
                        lemma1_no_change += 1
                else:
                    # Lemma 2 predicts the exact same matching.
                    assert changed == baseline, "Lemma 2 property violated"
                    lemma2_passed += 1
                    lemma2_changed += int(changed != baseline)

        assert totals["improved"] == 0, "Unexpected individual improvement"
        outcome_rows.append({
            "n": n,
            "trials": args.trials,
            "average_baseline_rank": round(baseline_rank_sum / args.trials, 4),
            **totals,
            "improved_pct": round(100 * totals["improved"] / totals["reports"], 2),
            "same_pct": round(100 * totals["same"] / totals["reports"], 2),
            "worse_pct": round(100 * totals["worse"] / totals["reports"], 2),
        })
        lemma_rows.append({
            "n": n,
            "trials": args.trials,
            "lemma1_passed": lemma1_passed,
            "lemma2_passed": lemma2_passed,
            "lemma1_strict_improvement": lemma1_strict_improvement,
            "lemma1_no_change": lemma1_no_change,
            "lemma2_changed": lemma2_changed,
            "lemma1_pass_rate_pct": round(100 * lemma1_passed / args.trials, 2),
            "lemma2_pass_rate_pct": round(100 * lemma2_passed / args.trials, 2),
            "lemma1_improvement_rate_pct": round(
                100 * lemma1_strict_improvement / args.trials, 2
            ),
        })
        row = outcome_rows[-1]
        print(
            f"n={n:2d} | markets={args.trials} | reports={row['reports']} | "
            f"improved={row['improved']} | same={row['same']} | "
            f"worse={row['worse']} | Lemma 1/2 checks OK | "
            f"Lemma 1 strict improvement in {lemma1_strict_improvement} markets"
        )

    write_csv(args.output, outcome_rows)
    write_csv(args.lemma_output, lemma_rows)


if __name__ == "__main__":
    main()
