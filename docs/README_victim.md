# Victim strategy and combined coalition experiments

Replication of Chien-Chung Huang, *Cheating by Men in the Gale-Shapley Stable Matching Algorithm*, Section 5 (Lemma 4, Figure 3).

## Section 5 implementation

1. Compute truthful men-proposing Gale–Shapley baseline M0.
2. Find ordered victim -> benefiter pairs satisfying exactly Lemma 4's three
   hypotheses, using true ranking positions.
3. Promote the benefiter's baseline partner to the end of the victim's left
   portion (just before his baseline partner). Only the victim changes his list.
4. Run Gale–Shapley again; assess the matching under true and reported preferences.
5. Compare actual outcomes with the three conclusions of Lemma 4, separately
   from target-swap stability and target realization.
6. Build a directed graph of candidate actions. Find the first DFS cycle and
   evaluate the uniform choice of one victim per round. Compute exact expected
   true ranks and the probability of a strictly worse rank for each participant.
   A smaller numerical rank is better (first preference has rank 1).
   `evaluate_alliance` also supports explicitly supplied probabilities.

## Figure 3 discrepancy

The preference lists are transcribed literally. Baseline A-a, B-b, C-c,
D-e, E-d is reproduced. The specified A report bdcae satisfies the Lemma 4
hypotheses for A -> C, but the result is A-c, B-a, C-b, D-e, E-d, not the
claimed A-c, B-b, C-a, D-e, E-d. In the claimed target D and woman a form a
blocking pair: D prefers a to e, and a prefers D to C. The proof's assertion
that the intended swap is stable omits this possibility. The printed rank row
also assigns c to both A and C, which is not a matching.

## Run

From the root of the bundle:

```bash
python -m unittest discover -s python/tests -v

python python/run/run_victim_experiments.py --figure3-only
python python/run/run_victim_experiments.py --trials 1000 --sizes 3 5 10 20 50 100 --seed 42
# Exhaustively check all eligible victim pairs in each small market:
python python/run/run_victim_experiments.py --trials 100 --sizes 3 5 7 10 --pairs-per-trial 0

python python/run/run_coalition_experiments.py --trials 1000 --sizes 3 5 10 20 50 100 --seed 42
python python/run/run_coalition_experiments.py --diagnostics-only
# Optional: independently enumerate stable matchings for up to 3 newly flagged small cases.
python python/run/run_coalition_experiments.py --trials 100 --sizes 5 7 --inspect-flagged 3
```

`--skip-diagnostics` skips the known coalition regression cases only.
`--figure2-only` remains available.


## Output files

- `figure3_result.json`: original inputs, each action, all expectations, risks,
  blocking pairs, and independent verification.
- `victim_trials.csv`: one row per market, pair counts, candidate alliance,
  success flag, expected gains and risk.
- `victim_pairs.csv`: one row per tested action, actual result diagnostics.
- `victim_results.csv`: aggregates by market size. Pair success rates use
  tested pairs as denominator, not all markets. Alliance success is conditional
  on finding a candidate cycle. Missing denominators are stored as blank.
- `victim_diagnostics.jsonl`: detailed failed actions and selected alliances.
- Existing `coalition_trials.csv`, `coalition_results.csv`,
  `coalition_diagnostics.jsonl` remain intact. Independent known-case checks
  are printed by the combined runner.

`example_results/` contains summaries from a smoke run with 100 trials per
size, seed 42, one uniformly sampled pair per market. These are empirical
results, not theoretical proofs.
