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

### 6.1 Method

We implemented the coalition strategy from Section 3 and Appendix A of Huang (2006) in `src/stable_matching/coalition.py`.

After computing the truthful matching $M_0$, we built a directed **envy graph**. An edge from man $i$ to man $j$ means that $i$ prefers the partner of $j$ to his own partner in $M_0$.

- A **cabal** is a directed cycle in this graph. Each member would prefer the baseline partner of the next member in the cycle.
- **Accomplices** are men whose preferences could prevent the intended exchange. They may also belong to the cabal.
- **Hopeless men** are men who do not belong to any directed envy cycle.

We used DFS to select one cabal and strongly connected components to identify all cabalists and hopeless men.

For the selected cabal, we constructed a target matching by exchanging the partners along the cycle. We identified accomplices by checking which men could block this exchange. In their reported lists, we moved the relevant women below their original partners, preserving the order of the other women. Then ran Gale–Shapley and compared the actual matching $M_s$ with both $M_0$ and the target matching.

### 6.2 Experiments

First, we reproduced Figure 2 of the paper using the preferences stored in `data/figure2.json`.

```bash
python python/run/run_coalition_experiments.py --figure2-only
```

The selected cabal consists of men B and D, with A and E as accomplices. A demotes woman b, and E demotes women d and b. B and D improve from their third choice to their first choice; A, C and E keep their original partners. The resulting matching is stable under the reported preferences, but not under the true preferences.

Next, we generated 1,000 random preference profiles for each market size $n \in \{3,5,10,20,50,100\}$ (6,000 markets in total). Selected the first cabal found by DFS in each market, if no cabal was found, the baseline matching was kept.

```bash
python python/run/run_coalition_experiments.py --trials 1000 --sizes 3 5 10 20 50 100 --seed 42 --output-dir outputs/results/coalition
```

The runner saves per-market results in `coalition_trials.csv` and aggregated results in `coalition_results.csv`.

### 6.3 Results

| Market size $n$ | Markets with a cabal | Mean cabal size | Mean rank gain per cabal member | Men improved (cabal markets) |
| ---: | ---: | ---: | ---: | ---: |
| 3 | 29 (2.9%) | 2.00 | 1.00 | 66.7% |
| 5 | 144 (14.4%) | 2.16 | 1.34 | 43.2% |
| 10 | 479 (47.9%) | 2.56 | 2.09 | 26.1% |
| 20 | 847 (84.7%) | 3.22 | 2.84 | 17.0% |
| 50 | 995 (99.5%) | 4.86 | 3.98 | 11.6% |
| 100 | 1,000 (100%) | 6.61 | 4.95 | 8.4% |

In total, we found a cabal in **3,494 of 6,000 markets**. Every selected cabal member received a better partner, and no man became worse off in any trial.

![Probability of finding a cabal](outputs/results/coalition/figures/01_coalition_probability.png)

*Figure 4. Share of markets containing a cabal, with 95% Wilson confidence intervals.*

Cabals became more common as the market size increased. However, the selected cabal represented a smaller share of the whole market, so the proportion of men who improved in markets with a cabal decreased.

![Rank improvement by group](outputs/results/coalition/figures/06_rank_improvement.png)

*Figure 5. Mean true partner-rank gain for selected cabal members and for all men. Positive values indicate improvement.*

The main benefit was concentrated among cabal members. Their average gain increased from 1.00 rank position at $n=3$ to 4.95 at $n=100$. Many accomplices changed their lists without improving their own outcomes, which illustrates the motivation problem discussed in Section 4 of the paper.

### 6.4 Diagnostics and Limitations

We also checked the more specific claims of the paper.

- **Theorem 2:** In 417 of the 3,494 cabal markets (11.9%), the actual matching differed from the intended exchange. All selected cabal members still improved and no man became worse off, but the exact target was not always obtained.
- **Lemma 3:** Every tested market contained at least one hopeless man, as expected.
- **Theorem 4:** In 1,071 of the 3,494 cabal markets (30.7%), the selected coalition had no hopeless accomplice. This differs from the stated claim that every coalition requires one.

We independently checked two small examples by enumerating all possible matchings and envy cycles:

```bash
python python/run/run_coalition_experiments.py --diagnostics-only
```

## 7. Victim Strategy and Randomized Alliances

### 7.1 Method

We implemented the victim strategy from Section 5 of the paper in `src/stable_matching/victim.py`.

A **victim** is a man who is willing to receive a worse partner in order to help another man, called the **benefiter**. We first found ordered victim–benefiter pairs satisfying the conditions of Lemma 4:

- the victim prefers his own baseline partner to the benefiter's partner;
- the benefiter prefers the victim's baseline partner to his own;
- the benefiter's partner prefers the victim to any third man who ranks her above his own baseline partner.

The victim moves the benefiter's partner directly above his own baseline partner in his reported list. All other preferences remain truthful. After running Gale–Shapley, we checked whether the victim received the intended partner, the benefiter improved, and all other men were no worse off.

For an alliance of $k$ men, we selected one victim action with probability $1/k$. Using the actual matching from each action, we calculated each member's expected true partner rank and the probability of receiving a worse partner than in $M_0$. An alliance was considered successful only if **every member** strictly improved his expected rank.

### 7.2 Experiments and Results

We first tested Figure 3 from Huang's paper using the original preference lists in `data/figure3.json`.

```bash
python python/run/run_victim_experiments.py --figure3-only --output-dir outputs/results/victim
```

The truthful baseline matching was reproduced, but one of the three proposed victim actions gave a different outcome. For the uniform alliance involving A, B and C, the expected ranks were:

| Man | Baseline rank | Expected rank in paper | Expected rank in our implementation |
| --- | ---: | ---: | ---: |
| A | 3 | 2.67 | 2.67 |
| B | 3 | 2.67 | 3.00 |
| C | 3 | 2.67 | 3.67 |

Only A improved in expectation. B remained unchanged and C became worse off.

We also ran Monte Carlo experiments using the same market sizes, 1,000 trials per size and seed `42` as in the coalition experiment. We tested one randomly sampled candidate pair per market, where available, and evaluated the first candidate alliance found by DFS.

```bash
python python/run/run_victim_experiments.py --trials 1000 --sizes 3 5 10 20 50 100 --seed 42 --pairs-per-trial 1 --output-dir outputs/results/victim
```

| Market size $n$ | Markets with a candidate pair | Lemma 4 passed (tested pairs) | Candidate alliances | Successful selected alliances |
| ---: | ---: | ---: | ---: | ---: |
| 3 | 770 | 730/770 (94.8%) | 0 | 0 |
| 5 | 955 | 824/955 (86.3%) | 0 | 0 |
| 10 | 1,000 | 722/1,000 (72.2%) | 19 | 0 |
| 20 | 1,000 | 580/1,000 (58.0%) | 104 | 0 |
| 50 | 1,000 | 454/1,000 (45.4%) | 353 | 0 |
| 100 | 1,000 | 375/1,000 (37.5%) | 604 | 0 |

Of 5,725 tested pairs, 3,685 satisfied all three conclusions of Lemma 4. The availability of candidate pairs increased with market size, but the proportion satisfying all conclusions decreased.

![Verification of Lemma 4](outputs/results/victim/figures/02_lemma4_verification.png)

*Figure 6. Share of tested victim pairs satisfying the individual conclusions of Lemma 4 and all three together.*

![Victim loss and benefiter gain](outputs/results/victim/figures/03_victim_loss_benefiter_gain.png)

*Figure 7. Average rank loss of the victim and average rank gain of the benefiter across tested pairs.*

In larger markets the victim's average loss increased substantially, while the benefiter's average gain remained smaller.None of the selected uniform alliances gave every member a strictly better expected rank. 

The results are saved in `victim_trials.csv`, `victim_pairs.csv`, `victim_results.csv` and `figure3_result.json`.

### 7.3 Limitations

In Figure 3, the action A → C uses A's reported list `bdcae`, the intended exchange gives  creates a blocking pair. We verified its reported stability and men-optimality by independently enumerating all stable matchings for this example. That is why the published expected ranks were not reproduced.

Our randomized experiment evaluated only one selected cycle per market and uniform probabilities, expected rank is also a particular numerical measure of preference.

## 8. Random Stable Matching

### 8.1 Method

We implemented the strategy from Section 6 of Huang's paper in `src/stable_matching/random_stable.py`.

Instead of always using the men-optimal Gale–Shapley matching, this mechanism selects one of the stable matchings with equal probability.

We applied the modified coalition strategy of Theorem 7: cabal members place their intended partner first and their baseline partner second, while accomplices outside the cabal place the women to be demoted immediately below their baseline partner. We preserve the original order within the remaining preference blocks.

We enumerated the stable matchings under truthful and modified reports, and compared:

- the number of stable matchings before and after manipulation;
- whether the original stable matchings were preserved;
- each man's expected true partner rank;
- the probability of receiving a partner ranked among his first $k$ choices (top-$k$ probability).

For each lottery, every stable matching in that set has equal probability. This allows us to calculate expected ranks and top-$k$ probabilities exactly, without repeatedly sampling random outcomes.

### 8.2 Experiments and Results

We used Figure 2 from the paper and a generated $4 \times 4$ example in `data/random_stable_example.json`.

In Figure 2, the number of stable matchings increased from one to two. B and D improved their expected ranks from 3 to 2, while accomplices A and E remained unchanged.

In the generated example, the number of stable matchings increased from two to three. Accomplice D improved his expected rank from $5/2$ to $7/3$, and his probability of receiving a top-2 partner increased from $1/2$ to $2/3$. This illustrates how an accomplice can benefit even when he does not gain under the deterministic coalition strategy.

We generated 100 random preference profiles per market size $n \in \{3,4,5,6,7\}$ using seed `42`. We chose small markets because exact enumeration has factorial complexity.

```bash
python python/run/run_random_stable_experiments.py --trials 100 --sizes 3 4 5 6 7 --seed 42
```

| Market size $n$ | Markets with a cabal | Mean stable matchings before | Mean stable matchings after | Helpers improved |
| ---: | ---: | ---: | ---: | ---: |
| 3 | 3 | 1.00 | 2.00 | 0/3 |
| 4 | 7 | 1.43 | 2.43 | 3/7 |
| 5 | 15 | 1.47 | 2.47 | 3/17 |
| 6 | 30 | 1.50 | 2.53 | 6/36 |
| 7 | 29 | 2.00 | 3.07 | 15/39 |

The averages in the table are calculated over markets containing a cabal. We found a cabal in **84 of 500 markets**. In all 84 markets, the original stable matchings were preserved and at least one new stable matching was created.

![Number of stable matchings](outputs/results/random_stable/figures/01_stable_matching_counts.png)

*Figure 8. Mean number of stable matchings under truthful and modified preferences in markets with a selected cabal.*

![Expected rank outcomes of helpers](outputs/results/random_stable/figures/05_helper_outcomes.png)

*Figure 9. Share of accomplices outside the cabal whose expected true partner rank improved, stayed the same or became worse.*

Of 102 helper observations, **27 improved their expected ranks**, 75 remained unchanged and none became worse off. Thus, random stable matching provides a possible additional incentive for accomplices.

The experiment results are saved in `random_stable_trials.csv`, `random_stable_results.csv` and `random_stable_examples.json`.

### 8.3 Checks and Limitations

We checked the following properties in the 84 markets with a selected cabal:

- **Theorem 6:** preservation of the original stable set and the order condition on newly created matchings;
- preservation of the women-optimal matching;
- **Theorem 7:** every coalition member obtains a partner at least as preferred as his truthful men-optimal partner in every newly created stable matching;
- **Corollary 2:** the new top-$k$ probabilities are at least as high as the original probabilities for each coalition member and every rank cutoff $k$.

Theorem 7 and Corollary 2 were checked only when the Section 3 strategy realized the selected target matching. All 84 markets met this condition and passed the implemented checks. We did not implement the full rotation-based proof of Theorem 6.

New matchings are stable with respect to the reported preferences but may be unstable with respect to the true preferences. Moreover, the results depend on the uniform selection of stable matchings and on the particular coalition construction. Exact enumeration also limits the experiments to small markets.

The coalition, victim and random stable matching plots can all be reproduced from the saved result files without rerunning the experiments:

```bash
python python/plot/plot_results.py --strategy all --input-dir outputs/results
```

## 9. Overall Discussion and Conclusion

Our experiments supported the main distinction between individual and coordinated manipulation in the men-proposing Gale–Shapley algorithm. None of the 125,000 individual preference reports improved the selected man's partner, and all experimental checks of Lemmas 1 and 2 passed.

The coalition experiments showed that cooperation can improve the partners of selected cabal members without making other men worse off. However, accomplices may need to change their preferences without receiving a direct benefit. Identified cases where the exact target matching or the claimed requirement of a hopeless accomplice did not hold.

The victim strategy introduced a possible way to reward cooperation through randomization, but it also introduced risk. Our reproduction of Figure 3 differed from the published outcome, and none of the selected uniform alliances in the random-market experiment improved every member's expected rank.

Random stable matching offered another approach: changing the preference lists expanded the set of stable matchings and sometimes improved the expected outcomes of accomplices. All implemented checks of the relevant Section 6 properties passed on the eligible markets.

## Contributions

| Contributor | Responsibilities |
| --- | --- |
| **Marharyta Paduchak** | Gale–Shapley implementation, preference generation, stability validation, partner-rank metrics, individual-misreport experiments, Section 2 Lemma 1/2 checks, baseline visualizations, and corresponding review/report/presentation material. |
| **Olena Dovbenchuk** | Coalition strategies and cabal/accomplice analysis, victim and randomized-strategy experiments, random stable matching, their diagnostics and visualizations, and corresponding review/report/presentation material. |


## References

1. Huang, C.-C. (2006). *Cheating by Men in the Gale-Shapley Stable Matching Algorithm*. Proceedings of ESA 2006. [Paper](https://www.di.ens.fr/~cchuang/work/marriage_cheating.pdf).
2. Gale, D., & Shapley, L. S. (1962). *College Admissions and the Stability of Marriage*. The American Mathematical Monthly, 69(1), 9–15.
