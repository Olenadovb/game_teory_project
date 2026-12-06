# Coalition Manipulation and Monte Carlo Experiments

## Overview

This part of the project replicates the coalition strategy from **Section 3 and Appendix A** of Huang (2006), [*Cheating by Men in the Gale-Shapley Stable Matching Algorithm*](https://www.di.ens.fr/~cchuang/work/marriage_cheating.pdf), including Figure 2. It also investigates the motivation problem and hopeless accomplices discussed in Section 4.

The goal is to determine whether coordinated changes to men's preference lists can improve their partner ranks without making other men worse off. The implementation constructs an envy graph, finds cabals (cycles of mutually beneficial exchanges), identifies accomplices and modifies their reported preferences. The resulting Gale–Shapley matching is evaluated using the original, truthful preferences.

The Monte Carlo experiment uses 1,000 randomly generated preference profiles for each market size (`n = 3, 5, 10, 20, 50, 100`), for a total of 6,000 trials. One cabal is selected per market using deterministic DFS. Markets without cabals are also included. We measure coalition frequency, partner rank improvement, the proportion of cabalists and hopeless men, and the number of required accomplices.

## Files

| File | Description |
|---|---|
| `src/stable_matching/coalition.py` | Envy graph, cycle detection, SCC classification and coalition manipulation. |
| `data/figure2.json` | Fixed preference lists and expected results from Figure 2. |
| `python/run/run_coalition_experiments.py` | Figure 2 replication and Monte Carlo experiments. |
| `python/tests/test_coalition.py` | Tests for graphs, coalition strategies and experimental results. |
| `python/plot/plot_results.py` | Generates plots from existing experiment CSV files, including conditional analysis of hopeless men. |
| `python/analyze/analyze_coalition_diagnostics.py` | Optional independent checks of two theorem-related examples. |
| `requirements.txt` | Shared project dependencies (Matplotlib for plots). |
| `outputs/coalition_trials.csv` | Individual trial results and seeds. |
| `outputs/coalition_results.csv` | Aggregated statistics by market size. |
| `outputs/coalition_diagnostics.jsonl` | Full data for flagged theorem-related cases. |
| `outputs/figures/` | Generated plots. |


## How to run

Run all commands from the repository root. Python 3.9+ is sufficient for the algorithms and tests. Matplotlib is required only for plotting.

### 1. Environment setup

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

macOS/Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Skip environment creation if one is already configured. Install dependencies only once for both parts of the project.

### 2. Run tests

```bash
python -m unittest discover -s python/tests -p python/test/test_person2.py -v
```

To run all project tests:
```bash
python -m unittest discover -s python/tests -v
```

### 3. Replicate Figure 2

```bash
python python/run/run_coalition_experiments.py --figure2-only
```

Expected result: `Figure 2 replication: PASS`. The algorithm discovers the cabal B–D and its accomplices A and E. B and D improve their ranks from 3 to 1, while the other men retain their original partners.

### 4. Run Monte Carlo experiments

Quick test (30 trials):

```bash
python python/run/run_coalition_experiments.py --trials 10 --sizes 3 5 10 --seed 42 --output-dir outputs/pilot
```

Full experiment (6,000 trials):

```bash
python python/run/run_coalition_experiments.py --trials 1000 --sizes 3 5 10 20 50 100 --seed 42
```

`--trials` specifies the number of trials per market size. The default output directory is `outputs/`. Rerunning with the same output directory overwrites the coalition result files.

### 5. Generate plots

```bash
python python/plot/plot_results.py
```

The script reads the existing CSV files and saves figures in `outputs/figures/` without rerunning the experiments. The conditional hopeless-men plot compares all markets with markets containing at least one cabal. For pilot results, use `python plot_results.py --input-dir outputs/pilot`.

### 6. Inspect theorem diagnostics

```bash
python python/analyze/analyze_coalition_diagnostics.py
```

This reproduces two small cases and independently checks stable matchings and envy cycles by exhaustive enumeration.

## Main results

In the 6,000-trial experiment, 3,494 markets contained a cabal. The observed coalition frequency increased from 2.9% at `n = 3` to 100% at `n = 100`. All selected cabal members improved their true partner ranks, no man became worse off, and every market contained at least one hopeless man.

The implementation records 417 target mismatches (Theorem 2) and 1,071 cases without a hopeless accomplice (Theorem 4). Small examples are independently cross-checked by exhaustive enumeration; these diagnostics concern the stated claims and implemented assumptions, not a refutation of all the paper’s results. Sections 5 and 6 are outside the scope of this implementation.
