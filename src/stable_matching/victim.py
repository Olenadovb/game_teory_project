"""Huang, Section 5: Victim Strategy (Lemma 4) and randomized alliances.

A directed edge victim -> benefiter means a single permitted misreport.
Ranks are 1-based costs, so a smaller expected rank is better.
"""
import math
from .core import gale_shapley, is_stable, partner_ranks, compare_ranks
from .coalition import find_one_cabal


def find_victim_pairs(men_prefs, women_prefs, baseline):
    """All ordered (victim, benefiter) pairs satisfying Lemma 4.

    The best third-party competitor for each woman is precomputed among
    men who prefer her to their baseline partner. A valid victim never
    belongs to that set, and neither does the woman's baseline partner.
    """
    n = len(men_prefs)
    men_rank = {m: {w: i for i, w in enumerate(p)} for m, p in men_prefs.items()}
    women_rank = {w: {m: i for i, m in enumerate(p)} for w, p in women_prefs.items()}
    best_competitor = {w: n for w in women_prefs}
    for m, prefs in men_prefs.items():
        for w in prefs[:men_rank[m][baseline[m]]]:
            best_competitor[w] = min(best_competitor[w], women_rank[w][m])

    pairs = []
    for victim, own in baseline.items():
        for benefiter, desired in baseline.items():
            if victim == benefiter:
                continue
            # Victim prefers his own partner; benefiter prefers victim's.
            if (men_rank[victim][own] < men_rank[victim][desired]
                    and men_rank[benefiter][own] < men_rank[benefiter][desired]
                    and women_rank[desired][victim] < best_competitor[desired]):
                pairs.append((victim, benefiter))
    return sorted(pairs)


def generate_victim_reports(men_prefs, baseline, victim, benefiter):
    """Move M0(benefiter) from the right to the end of the left portion"""
    if victim == benefiter:
        raise ValueError('Victim and benefiter must be distinct')
    own, desired = baseline[victim], baseline[benefiter]
    prefs = men_prefs[victim]
    pivot, position = prefs.index(own), prefs.index(desired)
    if position <= pivot:
        raise ValueError('Victim must truly prefer his baseline partner')
    reports = {m: list(p) for m, p in men_prefs.items()}
    reports[victim] = (prefs[:pivot] + [desired, own] + [w for w in prefs[pivot+1:] if w != desired])
    return reports


def execute_victim(men_prefs, women_prefs, baseline, victim, benefiter):
    """Check Lemma 4 conditions, execute one misreport, and verify claims."""
    if (victim, benefiter) not in find_victim_pairs(men_prefs, women_prefs, baseline):
        raise ValueError('Pair does not satisfy Lemma 4')
    return _execute_valid_pair(men_prefs, women_prefs, baseline, victim, benefiter)


def _execute_valid_pair(men_prefs, women_prefs, baseline, victim, benefiter):
    reports = generate_victim_reports(men_prefs, baseline, victim, benefiter)
    target = baseline.copy()
    target[victim], target[benefiter] = baseline[benefiter], baseline[victim]
    new = gale_shapley(reports, women_prefs)
    before = partner_ranks(baseline, men_prefs)
    after = partner_ranks(new, men_prefs)
    comparison = compare_ranks(baseline, new, men_prefs)
    victim_gets_target = new[victim] == baseline[benefiter]
    benefiter_improved = comparison[benefiter] == 'improved'
    others_no_worse = all(comparison[m] != 'worse' for m in men_prefs if m not in (victim, benefiter))
    return {
        'victim': victim, 'benefiter': benefiter,
        'baseline': baseline.copy(), 'target_matching': target,
        'new_matching': new, 'reported_preferences': reports,
        'ranks_before': before, 'ranks_after': after,
        'comparison': comparison,
        'victim_gets_target': victim_gets_target,
        'victim_worse': comparison[victim] == 'worse',
        'benefiter_improved': benefiter_improved,
        'others_no_worse': others_no_worse,
        'lemma4_holds': victim_gets_target and benefiter_improved and others_no_worse,
        'target_realized': new == target,
        'target_stable_reported': is_stable(target, reports, women_prefs),
        'stable_reported': is_stable(new, reports, women_prefs),
        'stable_true': is_stable(new, men_prefs, women_prefs),
        'victim_loss': after[victim] - before[victim],
        'benefiter_gain': before[benefiter] - after[benefiter],
    }


def build_victim_graph(men_prefs, pairs):
    """Graph of valid victim -> benefiter actions, NOT the envy graph."""
    graph = {m: [] for m in sorted(men_prefs)}
    for victim, benefiter in pairs:
        graph[victim].append(benefiter)
    return graph


def find_one_alliance(men_prefs, pairs):
    """Find one candidate cycle; existence alone does not imply positive gain."""
    return find_one_cabal(build_victim_graph(men_prefs, pairs))


def evaluate_alliance(men_prefs, women_prefs, baseline, alliance, probabilities=None):
    """Randomly choose exactly ONE victim action along a directed cycle.

    Compute the exact expected ranks and risk from the actual GS outcomes.
    Default probabilities are uniform as in Figure 3. A cycle is successful
    only if every member strictly improves expected true rank.
    """
    members = list(alliance)
    k = len(members)
    if k < 2 or len(set(members)) != k:
        raise ValueError('Alliance must contain distinct members')
    actions = [(m, members[(i + 1) % k]) for i, m in enumerate(members)]
    valid = set(find_victim_pairs(men_prefs, women_prefs, baseline))
    if not set(actions).issubset(valid):
        raise ValueError('Alliance is not a cycle of valid victim actions')
    weights = [1/k] * k if probabilities is None else list(probabilities)
    if (len(weights) != k or any(not math.isfinite(p) or p < 0 for p in weights)
            or not math.isclose(sum(weights), 1.0, abs_tol=1e-9)):
        raise ValueError('Supply one nonnegative probability per action summing to one')

    outcomes = [_execute_valid_pair(men_prefs, women_prefs, baseline, *pair) for pair in actions]
    before = partner_ranks(baseline, men_prefs)
    expected = {m: math.fsum(p*r['ranks_after'][m] for p, r in zip(weights, outcomes)) for m in men_prefs}
    risk = {m: math.fsum(p for p, r in zip(weights, outcomes) if r['ranks_after'][m] > before[m]) for m in men_prefs}
    improvement = {m: before[m] - expected[m] for m in men_prefs}
    return {
        'alliance': members, 'actions': actions, 'probabilities': weights,
        'outcomes': outcomes, 'ranks_before': before, 'expected_ranks': expected,
        'expected_improvement': improvement, 'risk_probability': risk,
        'all_members_expected_improvement': all(improvement[m] > 1e-9 for m in members),
        'all_members_risk_free': all(risk[m] <= 1e-9 for m in members),
        'all_lemma4_hold': all(r['lemma4_holds'] for r in outcomes),
        'all_reported_stable': all(r['stable_reported'] for r in outcomes),
    }
