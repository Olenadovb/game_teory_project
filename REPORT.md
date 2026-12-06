# Replication Report: Cheating by Men in the Gale–Shapley Stable Matching Algorithm

**Game Theory — Semester Project**  
**Authors:** Marharyta Paduchak, Olena Dovbenchuk  
**Paper:** Huang, C.-C. (2006), *Cheating by Men in the Gale-Shapley Stable Matching Algorithm* ([PDF](https://www.di.ens.fr/~cchuang/work/marriage_cheating.pdf))  
**Code:** [GitHub repository](https://github.com/Olenadovb/game_teory_project)

## 1. Project Goal

We studied how false preference lists can change the result of the Gale–Shapley stable matching algorithm. We implemented the men-proposing algorithm in Python and used it as the starting point for our experiments.

We focused on the results from Huang (2006). First, we checked whether one man can get a better partner by changing his preferences. We also tested Lemmas 1 and 2 from Section 2 of the paper. Next, we studied more complex strategies, including coalition manipulation, victim strategies, and random stable matching.

We compared the matchings before and after changes in the reported preferences. We used the participants' **true preferences** to measure whether an outcome was better or worse.

## 2. Implementation of Gale–Shapley

We implemented the men-proposing Gale–Shapley algorithm in `src/stable_matching/core.py`.

Each man and woman has a complete preference list. At the start, all men are free. Each free man proposes to the next woman on his list. A woman keeps the man she prefers and rejects the other one. The process ends when all men have partners.

The function `gale_shapley()` returns a mapping from each man to his assigned woman. We also implemented:

- `generate_preferences()` to create random preference lists;
- `is_stable()` to check that the matching has no blocking pairs;
- `partner_ranks()` to measure the position of each man's partner in his true preference list.

We used the result with truthful preferences as our **baseline matching**, denoted by $M_0$. After changing reported preferences, we ran the algorithm again and obtained a new matching, $M_s$.

We checked the baseline matching for stability in every trial. For manipulated matchings, we checked stability against the **reported** preferences. We used the **true** preferences when comparing partner ranks.

## 3. Individual Manipulation

We first tested whether one man can improve his result by reporting a different preference list. For each random market, we chose one man and changed only his list. All other participants kept their true preferences.

We implemented two ways to test reported lists in `src/stable_matching/manipulation.py`:

- **Exhaustive search:** for $n \leq 6$, we tested all $n!$ possible lists for the selected man.
- **Random sampling:** for larger markets, we tested 100 randomly generated lists for the selected man.

The truthful list is included in the exhaustive search, so we count **tested reports**, not only false reports.

For each report, we ran Gale–Shapley again. We then compared the man's new partner rank with his baseline rank. A rank of 1 means his first choice.

- **Improved:** the new rank is lower.
- **Same:** the rank does not change.
- **Worse:** the new rank is higher.

### 3.1 Experimental Setup

We used 500 randomly generated preference profiles for each market size $n \in \{3,4,5,10\}$. Here, $n$ is the number of men and also the number of women. We used random seed `42` so the results can be reproduced.

We ran:

```bash
python python/run/run_baseline_experiments.py --trials 500 --sizes 3 4 5 10 --seed 42
```

### 3.2 Results

| Market size $n$ | Tested reports | Improved | Same | Worse | Average baseline rank |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 3 | 3,000 | 0 | 1,831 | 1,169 | 1.457 |
| 4 | 12,000 | 0 | 6,466 | 5,534 | 1.649 |
| 5 | 60,000 | 0 | 27,118 | 32,882 | 1.803 |
| 10 | 50,000 | 0 | 14,837 | 35,163 | 2.386 |

In total, we tested **125,000 reported preference lists** across 2,000 random markets. We did not find a single case where the selected man improved his result.

This agrees with the known **individual strategy-proofness** of men-proposing Gale–Shapley. A man cannot get a better partner by changing only his own list when everyone else reports truthfully. Our experiment checks this property on the generated examples; it is not a mathematical proof.

![Outcomes of individual preference reports](outputs/results/baseline/figures/01_individual_outcomes.png)

*Figure 1. Share of improved, unchanged, and worse results for the tested reports.*

![Average baseline partner rank](outputs/results/baseline/figures/02_baseline_rank.png)

*Figure 2. Average partner rank in the truthful matching. A lower rank means a more preferred partner.*

## 4. Checks of Lemmas 1 and 2

We also tested two results from Section 2 of Huang's paper. Unlike the previous experiment, these checks allowed **several men** to change their lists at the same time.

For each random market, we chose a nonempty random group of men. We used `section2_misreports()` to build new preference lists and ran Gale–Shapley again.

### 4.1 Lemma 1

For this check, we moved some women who were originally above a man's baseline partner to positions below that partner. We then checked whether any man received a worse partner under his true preferences.

The expected property is that **no man becomes worse off**. The matching may stay the same, or some men may get better partners.

We compared every man's true partner rank before and after the changes. We also counted how many markets had at least one strict improvement.

### 4.2 Lemma 2

For this check, we only changed the order of women **within** the group above the baseline partner and **within** the group below the baseline partner. We did not move anyone from one group to the other.

The expected property is that **the matching does not change**, or $M_s=M_0$.

We tested this by comparing the complete matching dictionaries returned by the two runs of Gale–Shapley.

### 4.3 Results

| Market size $n$ | Lemma 1 checks passed | Lemma 2 checks passed | Markets with a strict improvement under Lemma 1 |
| ---: | ---: | ---: | ---: |
| 3 | 500/500 | 500/500 | 2 (0.4%) |
| 4 | 500/500 | 500/500 | 6 (1.2%) |
| 5 | 500/500 | 500/500 | 12 (2.4%) |
| 10 | 500/500 | 500/500 | 27 (5.4%) |

All **2,000 checks of each lemma** passed. For Lemma 2, the new matching was identical to the baseline in every tested market. For Lemma 1, no man became worse off, and in some markets at least one man improved.

We tested one randomly generated valid report for each lemma per market. These are experimental checks, not exhaustive proofs.

![Markets with a strict improvement under Lemma 1](outputs/results/baseline/figures/03_lemma1_improvement.png)

*Figure 3. Share of sampled markets where at least one man received a better partner after the Lemma 1 report changes.*

## 5. Testing and Reproducibility

We wrote unit tests in `python/tests/test_baseline_matching.py`. They check:

- a small Gale–Shapley example and stability;
- individual strategy-proofness on small random markets;
- the two Section 2 lemmas;
- the matching example from Figure 2 of Huang's paper.

We used Python's `unittest` library. The full project test suite can be run with:

```bash
python -m unittest discover -s python/tests -v
```

The experiment saves its data in:

- `outputs/results/baseline/individual_manipulation.csv`
- `outputs/results/baseline/lemma_checks.csv`

We generated the figures from these CSV files with:

```bash
python python/plot/plot_baseline_results.py
```

The plotting script reads the saved results and does not rerun the experiments.

---

## 6. Coalition Manipulation

<!-- Olena: complete this section using the actual coalition implementation and saved results. -->

### 6.1 Method

<!-- Describe the envy graph, cabals, accomplices, how reported lists are constructed, and the target matching. Mention the relevant results from Sections 3–4 and Appendix A of Huang (2006). -->

### 6.2 Experiments

<!-- State market sizes, trials, seed, and the exact command used to generate coalition results. Explain how the code reproduces Figure 2. -->

### 6.3 Results

<!-- Add a concise table with the main coalition statistics and 1–2 useful figures from outputs/results/coalition/figures/. Explain the main finding in plain English. -->

### 6.4 Diagnostics and Limitations

<!-- Explain any recorded mismatches with the paper carefully: which claim or example, what was checked, and what the code actually found. Do not present diagnostic flags as proofs that the whole paper is wrong. -->

## 7. Victim Strategy and Randomized Alliances

<!-- Olena: complete this section using the victim implementation and the saved results. -->

### 7.1 Method

<!-- Explain victim–benefiter pairs, the modified preference report, and the idea of randomized alliances from Section 5. -->

### 7.2 Experiments and Results

<!-- Describe Figure 3 reproduction, random-market setup, main metrics, a results table, and selected figures from outputs/results/victim/figures/. -->

### 7.3 Limitations

<!-- Explain the observed Figure 3 discrepancy, including the exact matching/stability check, if this is part of the final analysis. -->

## 8. Random Stable Matching

<!-- Olena: complete this section using the Section 6 implementation and saved results. -->

### 8.1 Method

<!-- Explain how stable matchings are enumerated, how the random outcome is defined, and which probabilities/expected ranks are compared. -->

### 8.2 Experiments and Results

<!-- Add market sizes, trial count, exact execution command, key table, and selected figures from outputs/results/random_stable/figures/. -->

### 8.3 Checks and Limitations

<!-- Explain which theoretical statements were checked and any qualifications in the diagnostics. -->

## 9. Overall Discussion and Conclusion

<!-- Complete together after Sections 6–8 are ready. Compare individual manipulation with coordinated strategies. State what the replication supports, what differs from the paper, and the main limitations. Keep this section short. -->

## Contributions

| Contributor | Responsibilities |
| --- | --- |
| **Marharyta Paduchak** | Gale–Shapley implementation, preference generation, stability validation, partner-rank metrics, individual-misreport experiments, Section 2 Lemma 1/2 checks, baseline visualizations, and corresponding review/report/presentation material. |
| **Olena Dovbenchuk** | Coalition strategies and cabal/accomplice analysis, victim and randomized-strategy experiments, random stable matching, their diagnostics and visualizations, and corresponding review/report/presentation material. |


## References

1. Huang, C.-C. (2006). *Cheating by Men in the Gale-Shapley Stable Matching Algorithm*. Proceedings of ESA 2006. [Paper](https://www.di.ens.fr/~cchuang/work/marriage_cheating.pdf).
2. Gale, D., & Shapley, L. S. (1962). *College Admissions and the Stability of Marriage*. The American Mathematical Monthly, 69(1), 9–15.
