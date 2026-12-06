# Coalition strategy in random stable matching

This extension implements Section 6 of Huang (2006). On each sampled market it enumerates every stable matching under truthful preferences and again after the coalition reports. Each stable matching in its own set is equally likely. Expected partner ranks and top-k probabilities use the men's true lists. Rank 1 is best.

## Files

| File | Purpose |
| --- | --- |
| `src/stable_matching/random_stable.py` | Section 6 reports, exact enumeration, rank lotteries and theorem checks |
| `python/run/run_random_stable_experiments.py` | Runs fixed examples and seeded independent markets |
| `data/random_stable_example.json` | Synthetic 4 × 4 example with a strictly rewarded helper |
| `python/tests/test_random_stable.py` | Regression, enumeration, CLI and plotting tests |
| `python/plot/plot_results.py` | Plots Section 6 and the existing coalition and victim results |

Extract the archive into the project root, next to your existing `src/`, `python/` and `data/` directories. The runner reuses `src/stable_matching/core.py`, `src/stable_matching/coalition.py` and `data/figure2.json`. The archive includes the updated plot script based on the supplied copy. If you have since edited it, merge the new function and the changes to `main()`. Use Python 3.10+ and the project's existing Matplotlib dependency.

## Run from the project root

```powershell
python -m pip install -r requirements.txt
python -m unittest discover -s python/tests -p "test_random_stable.py" -v
python python/run/run_random_stable_experiments.py --examples-only
python python/run/run_random_stable_experiments.py --trials 100 --sizes 3 4 5 6 7 --seed 42
python python/plot/plot_results.py --strategy random_stable
```

Results go to `outputs/random_stable/`. The runner writes trials and summary CSVs, diagnostic cases as JSONL, and both fixed examples with exact fractions as JSON. The plotter writes eight PNGs to `figures/` inside that directory. With just the examples JSON it produces the top-k figure. The runner accepts sizes 1–7 because full enumeration visits up to n! assignments per preference profile.

For the `data/results/` layout, append `--output-dir data/results/random_stable` to the runner command and use `--input-dir data/results` with the plotter. Use `--strategy all` when results for all three strategies are present. The existing `both` option selects coalition and victim.

## Reading the results

- The policy selects the first DFS cabal and preserves original order inside permutable report blocks. Helpers are accomplices outside the selected cabal.
- On markets with a cabal, the diagnostics check set inclusion and the order condition of Theorem 6, plus preservation of the women-optimal outcome. Rotation claims are outside this enumeration experiment.
- Theorem 7 and Corollary 2 are evaluated when the Section 3 run realizes the chosen target. For each coalition member, the checks compare every newly created outcome to that man's truthful men-optimal partner and compare the two lotteries at every true-rank cutoff. An unverified target gets its own diagnostic. The summary also counts eligible markets with at least one new outcome.
- Stable-set counts, expansion and true-stability probability are averages over markets with a cabal. The gain-by-role figure averages within each available role, then over eligible markets containing that role. Positive gain means a better expected rank. The individual helper plot pools helpers. The any/all helper plot weights each eligible market with helpers equally. Empty denominators appear as missing values.
- In Figure 2, B and D improve from expected rank 3 to 2 and both helpers keep their original rank. In the synthetic example, helper D improves from 5/2 to 7/3 and the probability of a top-2 partner rises from 1/2 to 2/3.
