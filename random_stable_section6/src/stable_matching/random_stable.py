"""Uniform lotteries over stable matchings, Huang (2006), Section 6.

A matching tuple lists partners in sorted order of men's IDs. Rankings used
for welfare always come from the original profile. Enumeration is exact.
"""
from dataclasses import dataclass
from fractions import Fraction
from itertools import accumulate, permutations

from .coalition import build_envy_graph, execute_coalition, find_one_cabal
from .core import gale_shapley, validate_preferences


def enumerate_stable_matchings(men, women):
    """Return all stable bijections. Intended for small, complete markets."""
    validate_preferences(men, women)
    ids = sorted(men)
    # Precompute potential blocking partners once per profile.
    preferred = {m: {w: prefs[:i] for i, w in enumerate(prefs)}
                 for m, prefs in men.items()}
    ranks = {w: {m: i for i, m in enumerate(prefs)} for w, prefs in women.items()}
    stable = set()
    for partners in permutations(ids):
        owner = dict(zip(partners, ids))
        blocked = any(ranks[w][m] < ranks[w][owner[w]]
                      for m, partner in zip(ids, partners)
                      for w in preferred[m][partner])
        if not blocked:
            stable.add(partners)
    return stable


@dataclass
class RankLottery:
    mean: dict
    top_k: dict


def rank_lottery(matchings, true_men):
    """Exact E[rank] and P(rank <= k), k=1..n, under a uniform lottery."""
    if not matchings:
        raise ValueError('The lottery needs at least one matching')
    ids = sorted(true_men)
    ranks = {m: {w: i for i, w in enumerate(true_men[m])} for m in ids}
    counts = {m: [0] * len(ids) for m in ids}
    for partners in matchings:
        for m, w in zip(ids, partners, strict=True):
            counts[m][ranks[m][w]] += 1
    size = len(matchings)
    mean = {m: Fraction(sum(k * count for k, count in enumerate(row, 1)), size)
            for m, row in counts.items()}
    top_k = {m: tuple(Fraction(count, size) for count in accumulate(row))
             for m, row in counts.items()}
    return RankLottery(mean, top_k)


def section6_reports(men, baseline, target, cabal, accomplices):
    """Theorem 7 reports with original order inside every permutable block."""
    reports = {}
    for m, prefs in men.items():
        pivot = prefs.index(baseline[m])
        left, right = prefs[:pivot], prefs[pivot + 1:]
        if m in cabal:  # Cabal rule also applies to a cabalist in A(K).
            winner = target[m]
            if winner not in left:
                raise ValueError('Cabal target must be above the baseline partner')
            reports[m] = [winner, baseline[m]] + [w for w in left if w != winner] + right
        elif m in accomplices:
            moved = set(accomplices[m])
            if not moved.issubset(left):
                raise ValueError('Accomplices can demote only women above baseline')
            reports[m] = ([w for w in left if w not in moved] + [baseline[m]]
                          + [w for w in left if w in moved] + right)
        else:
            reports[m] = list(prefs)
    return reports


def analyze_market(men, women, cabal=None):
    """Select the first Section 3 DFS cabal unless an explicit cycle is given."""
    baseline = gale_shapley(men, women)
    if cabal is None:
        cabal = find_one_cabal(build_envy_graph(men, baseline))
    cabal = list(cabal or [])
    target, accomplices, realized = baseline, {}, None
    if cabal:
        section3 = execute_coalition(men, women, baseline, cabal)
        target = section3['target_matching']
        accomplices = section3['accomplices']
        realized = section3['target_realized']

    reports = section6_reports(men, baseline, target, cabal, accomplices)
    old = enumerate_stable_matchings(men, women)
    new = enumerate_stable_matchings(reports, women) if cabal else old
    added = new - old
    before = rank_lottery(old, men)
    after = rank_lottery(new, men) if cabal else before
    ids = sorted(men)
    helpers = sorted(set(accomplices) - set(cabal))
    members = set(cabal) | set(helpers)

    inclusion = order = women_optimal = target_reached = None
    new_outcomes_ok = dominance = None
    if cabal:
        inclusion = old <= new
        # In the new lattice, each new outcome must be better than M0 for
        # at least one man (strictly better overall or incomparable with M0).
        order = all(any(reports[m].index(w) < reports[m].index(baseline[m])
                        for m, w in zip(ids, outcome)) for outcome in added)
        # Both outputs below have orientation woman -> man.
        women_optimal = gale_shapley(women, men) == gale_shapley(women, reports)
        target_reached = gale_shapley(reports, women) == target
        if realized:  # Operational witness for the premise of Theorem 7.
            new_outcomes_ok = all(
                men[m].index(w) <= men[m].index(baseline[m])
                for outcome in added for m, w in zip(ids, outcome) if m in members)
            dominance = all(p_new >= p_old for m in members
                            for p_old, p_new in zip(before.top_k[m], after.top_k[m]))

    return {
        'baseline': baseline, 'target': target, 'cabal': cabal, 'helpers': helpers,
        'others': sorted(set(ids) - members), 'reports': reports,
        'old': old, 'new': new, 'before': before, 'after': after,
        'section3_realized': realized, 'section6_target_reached': target_reached,
        't6_inclusion': inclusion, 't6_order': order,
        'women_optimal_preserved': women_optimal,
        't7_new_outcomes': new_outcomes_ok, 'cor2_dominance': dominance,
    }
