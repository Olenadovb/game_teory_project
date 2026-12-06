# Cheating by Men in the Gale–Shapley Stable Matching Algorithm

**Game Theory — Semester Project**  
**Paper:** Chien-Chung Huang (2006), *Cheating by Men in the Gale-Shapley Stable Matching Algorithm* ([PDF](https://www.di.ens.fr/~cchuang/work/marriage_cheating.pdf)).

## Overview

This project studies strategic preference reporting in the **men-proposing Gale–Shapley stable matching algorithm**. We implement the algorithm, reproduce selected constructions from Huang (2006), and use reproducible computational experiments to compare truthful and manipulated outcomes.

The study covers four components:

1. **Baseline and individual manipulation (Section 2):** the men-optimal stable matching, individual strategy-proofness, and empirical checks of Lemmas 1 and 2.
2. **Coalition manipulation (Sections 3–4, Appendix A):** cabals, accomplices, coalition preference reports, and Figure 2 replication.
3. **Victim and randomized strategies (Section 5):** victim–benefiter pairs, randomized alliances, expected partner ranks, and Figure 3 diagnostics.
4. **Random stable matching (Section 6):** exhaustive enumeration of stable matchings in small markets and comparisons of outcome distributions before and after reports.

**Important:** Computational tests of theoretical claims are empirical checks, not mathematical proofs. Some experiments record mismatches between computed outcomes and specific published claims; see the component documentation for the exact inputs, assumptions, and diagnostics. Do not interpret these flags as blanket refutations of the paper.

## Authors and contributions

| Contributor | Responsibilities |
| --- | --- |
| **Marharyta Paduchak** | Gale–Shapley implementation, preference generation, stability validation, partner-rank metrics, individual-misreport experiments, Section 2 Lemma 1/2 checks, baseline visualizations, and corresponding review/report/presentation material. |
| **Olena Dovbenchuk** | Coalition strategies and cabal/accomplice analysis, victim and randomized-strategy experiments, random stable matching, their diagnostics and visualizations, and corresponding review/report/presentation material. |


## Requirements

- **Python 3.10+** (recommended; the package metadata allows 3.9+).
- `matplotlib` for generating figures (listed in `requirements.txt`).
- Standard Python library for the matching algorithms, simulations, and unit tests other than plotting tests.

Run commands **from the repository root** (`game_teory_project/`).

### macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

### Windows PowerShell

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## Repository structure

```text
.
├── src/stable_matching/
│   ├── core.py                   # Deferred Acceptance, stability, preferences, ranks
│   ├── manipulation.py           # Individual misreports and Section 2 constructions
│   ├── coalition.py              # Cabals and coalition manipulation
│   ├── victim.py                 # Section 5 victim strategies
│   └── random_stable.py          # Section 6 exact stable-matching enumeration
├── python/
│   ├── run/                      # Experiment entry points
│   ├── plot/                     # Plot generators
│   ├── tests/                    # Unit and integration tests
│   └── analyze/                  # Additional coalition diagnostics
├── data/                         # Fixed examples from the paper and synthetic fixtures
├── outputs/results/
│   ├── baseline/
│   ├── coalition/
│   ├── victim/
│   └── random_stable/
├── requirements.txt
├── pyproject.toml
└── README.md
```

## Quick start: run tests

```bash
python -m unittest discover -s python/tests -v
```

To run only the baseline tests:

```bash
python -m unittest discover -s python/tests -p 'test_baseline_matching.py' -v
```

The plotting integration tests require `matplotlib` to be installed in the **same Python environment** used to run the tests.

## Run experiments

All commands below are run from the repository root. They generate/rewrite results in the specified output directories. Use the same seeds and settings when comparing experiments.

### 1. Baseline and individual manipulation

```bash
python python/run/run_baseline_experiments.py --trials 500 --sizes 3 4 5 10 --seed 42
python python/plot/plot_baseline_results.py
```

Outputs:

- `outputs/results/baseline/individual_manipulation.csv`
- `outputs/results/baseline/lemma_checks.csv`
- `outputs/results/baseline/figures/*.png`

For `n <= 6`, the runner tests every permutation of **one selected man's** reported preference list per sampled market (including the truthful report). For larger markets, it samples 100 reports per market by default. Comparisons always use the **true** preference lists.

### 2. Coalition manipulation (Sections 3–4)

Replicate Figure 2:

```bash
python python/run/run_coalition_experiments.py --figure2-only
```

Run reproducible simulations and plot results:

```bash
python python/run/run_coalition_experiments.py --trials 1000 --sizes 3 5 10 20 50 100 --seed 42 --output-dir outputs/results/coalition
python python/plot/plot_results.py --strategy coalition --input-dir outputs/results
```

Outputs: `outputs/results/coalition/` (trial-level CSV, summary CSV, plots, and optional diagnostics). The runner also supports `--diagnostics-only` for targeted diagnostic checks.

### 3. Victim and randomized strategies (Section 5)

Replicate the Figure 3 setup:

```bash
python python/run/run_victim_experiments.py --figure3-only --output-dir outputs/results/victim
```

Run reproducible simulations and plot results:

```bash
python python/run/run_victim_experiments.py --trials 1000 --sizes 3 5 10 20 50 100 --seed 42 --output-dir outputs/results/victim
python python/plot/plot_results.py --strategy victim --input-dir outputs/results
```

Outputs: `outputs/results/victim/` (example JSON, trial and pair CSVs, summary CSV, and plots).

### 4. Random stable matching (Section 6)

Run the fixed examples:

```bash
python python/run/run_random_stable_experiments.py --examples-only
```

Run small-market enumeration and plot results:

```bash
python python/run/run_random_stable_experiments.py --trials 100 --sizes 3 4 5 6 7 --seed 42
python python/plot/plot_results.py --strategy random_stable --input-dir outputs/results
```

Outputs: `outputs/results/random_stable/` (examples JSON, trial and summary CSVs, and plots). Exact enumeration scales factorially and is intentionally limited to **n <= 7** in the runner.

### Generate all non-baseline plots from existing CSVs

```bash
python python/plot/plot_results.py --strategy all --input-dir outputs/results
```

This plotting command does not rerun the underlying experiments.

## Key metrics and interpretation

- **Partner rank:** position of the assigned partner in a participant's **true** preference list; `1` is best.
- **Stable matching:** a matching with no blocking pair under the preferences being evaluated.
- **Improved / same / worse:** whether a participant's true partner rank decreases, stays constant, or increases after a reported-preference change.
- **Individual strategy-proofness:** a single proposing man cannot obtain a strictly better partner by misreporting while everyone else reports truthfully.
- **Lemma 1:** the selected Section 2 misreports do not make men worse off relative to the truthful men-optimal baseline.
- **Lemma 2:** selected within-block reorderings leave the entire men-proposing matching unchanged.
- **Coalition and randomized strategies:** outcomes may differ from individual manipulation; benefit and risk are evaluated with true preference rankings.

Recorded CSVs reflect their corresponding run parameters, not a universal performance guarantee. Some diagnostics explicitly distinguish stable matchings under **reported** preferences from stability under **true** preferences.

## Component documentation

- [Baseline and individual manipulation](README_baseline_matching.md)
- [Coalition strategy](README_coalition.md)
- [Victim and randomized strategy](README_victim.md)
- [Random stable matching](README_random_stable.md)

## Reference

Huang, C.-C. (2006). *Cheating by Men in the Gale-Shapley Stable Matching Algorithm*. Proceedings of the 14th Annual European Symposium on Algorithms (ESA 2006), pp. 418–431. [Paper PDF](https://www.di.ens.fr/~cchuang/work/marriage_cheating.pdf).
