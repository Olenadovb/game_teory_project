"""Section 3 and Appendix A: coalition manipulation.

An edge m -> other means m prefers other's baseline partner. A cabal
is stored in edge order, so each man targets the NEXT man's partner.
All welfare comparisons use the original, truthful preferences.
"""
from .core import gale_shapley, is_stable, partner_ranks, compare_ranks


def build_envy_graph(men_prefs, baseline):
    """Return adjacency lists of the directed envy graph."""
    owner = {w: m for m, w in baseline.items()}
    return {
        m: [owner[w] for w in prefs[:prefs.index(baseline[m])]]
        for m, prefs in men_prefs.items()
    }


def strongly_connected_components(graph):
    """Kosaraju's algorithm, iterative DFS, O(V + E)."""
    reverse = {m: [] for m in graph}
    for m, neighbors in graph.items():
        for other in neighbors:
            reverse[other].append(m)

    visited, finish = set(), []
    for start in graph:
        if start in visited:
            continue
        visited.add(start)
        stack = [(start, iter(graph[start]))]
        while stack:
            m, neighbors = stack[-1]
            other = next(neighbors, None)
            if other is None:
                finish.append(m)
                stack.pop()
            elif other not in visited:
                visited.add(other)
                stack.append((other, iter(graph[other])))

    visited.clear()
    components = []
    for start in reversed(finish):
        if start in visited:
            continue
        component, stack = [], [start]
        visited.add(start)
        while stack:
            m = stack.pop()
            component.append(m)
            for other in reverse[m]:
                if other not in visited:
                    visited.add(other)
                    stack.append(other)
        components.append(component)
    return components


def classify_men(graph):
    """Return (cabalists, hopeless men); envy graphs have no self-loops."""
    cabalists = {m for component in strongly_connected_components(graph)
                if len(component) > 1 for m in component}
    return cabalists, set(graph) - cabalists


def find_one_cabal(graph):
    """Return the first directed DFS cycle, or None, in O(V + E)."""
    finished = set()
    for start in graph:
        if start in finished:
            continue
        path = [start]
        active = {start: 0}
        stack = [iter(graph[start])]
        while stack:
            other = next(stack[-1], None)
            if other is None:
                m = path.pop()
                del active[m]
                finished.add(m)
                stack.pop()
            elif other in active:
                return path[active[other]:]
            elif other not in finished:
                active[other] = len(path)
                path.append(other)
                stack.append(iter(graph[other]))
    return None


def find_cabals(graph, max_cycles=None):
    """Enumerate simple cycles once, for small graphs only.

    Reverse cycles are distinct if they use different directed edges.
    A limit caps returned cycles, not worst-case search work.
    """
    if max_cycles is not None and max_cycles < 1:
        raise ValueError('max_cycles must be positive')
    order = {m: i for i, m in enumerate(graph)}
    cycles = []
    for component in strongly_connected_components(graph):
        if len(component) < 2:
            continue
        allowed = set(component)
        for start in sorted(component, key=order.get):
            path, used = [start], {start}
            stack = [iter(graph[start])]
            while stack:
                other = next(stack[-1], None)
                if other is None:
                    stack.pop()
                    used.remove(path.pop())
                elif other == start and len(path) > 1:
                    cycles.append(path.copy())
                    if max_cycles is not None and len(cycles) >= max_cycles:
                        return cycles
                elif (other in allowed and other not in used
                      and order[other] > order[start]):
                    used.add(other)
                    path.append(other)
                    stack.append(iter(graph[other]))
    return cycles


def build_target_matching(men_prefs, baseline, cabal):
    """Swap baseline partners along a valid envy cycle."""
    if len(cabal) < 2 or len(set(cabal)) != len(cabal):
        raise ValueError('A cabal must contain at least two distinct men')
    target = baseline.copy()
    for i, m in enumerate(cabal):
        if m not in men_prefs:
            raise ValueError('Unknown man in cabal')
        other = cabal[(i + 1) % len(cabal)]
        if other not in baseline:
            raise ValueError('Unknown man in cabal')
        w = baseline[other]
        if men_prefs[m].index(w) >= men_prefs[m].index(baseline[m]):
            raise ValueError('Cabal is not a directed envy cycle')
        target[m] = w
    return target


def find_accomplices(men_prefs, women_prefs, baseline, cabal):
    """Definition 2: return man -> women that must be demoted (X).

    Outside the cabal, compare with the baseline partner; inside the
    cabal, compare with the intended new partner. Only women allocated
    to cabal members can be blocking candidates for this construction.
    """
    target = build_target_matching(men_prefs, baseline, cabal)
    women_rank = {w: {m: i for i, m in enumerate(p)}
                  for w, p in women_prefs.items()}
    target_owner = {target[m]: m for m in cabal}
    moves = {}
    for m, prefs in men_prefs.items():
        cutoff = prefs.index(target[m])  # target equals baseline outside K
        x = [w for w in prefs[:cutoff] if w in target_owner
             and women_rank[w][m] < women_rank[w][target_owner[w]]]
        if x:
            moves[m] = x
    return moves


def generate_coalition_reports(men_prefs, baseline, accomplices):
    """Move X below the baseline partner, preserving other relative orders.

    This is one deterministic choice of permutations permitted by the
    Section 3 construction. Original preference lists are not mutated.
    """
    reports = {m: list(p) for m, p in men_prefs.items()}
    for m, women_to_move in accomplices.items():
        prefs = men_prefs[m]
        pivot = prefs.index(baseline[m])
        left, right = prefs[:pivot], prefs[pivot + 1:]
        x = set(women_to_move)
        if not x.issubset(left):
            raise ValueError('Only women above the baseline partner may be demoted')
        reports[m] = ([w for w in left if w not in x] + [baseline[m]]
                      + right + [w for w in left if w in x])
    return reports


def execute_coalition(men_prefs, women_prefs, baseline, cabal):
    """Apply the strategy and report both outcome and theorem diagnostics."""
    target = build_target_matching(men_prefs, baseline, cabal)
    accomplices = find_accomplices(men_prefs, women_prefs, baseline, cabal)
    reported = generate_coalition_reports(men_prefs, baseline, accomplices)
    new = gale_shapley(reported, women_prefs)
    before = partner_ranks(baseline, men_prefs)
    after = partner_ranks(new, men_prefs)
    comparison = compare_ranks(baseline, new, men_prefs)
    _, hopeless = classify_men(build_envy_graph(men_prefs, baseline))
    liars = {m for m in men_prefs if reported[m] != men_prefs[m]}
    return {
        'cabal': list(cabal), 'accomplices': accomplices,
        'actual_liars': sorted(liars), 'baseline': baseline.copy(),
        'target_matching': target, 'new_matching': new,
        'reported_preferences': reported,
        'ranks_before': before, 'ranks_after': after, 'comparison': comparison,
        'stable_reported': is_stable(new, reported, women_prefs),
        'stable_true': is_stable(new, men_prefs, women_prefs),
        'target_stable_reported': is_stable(target, reported, women_prefs),
        'target_realized': new == target,
        'all_cabal_improved': all(comparison[m] == 'improved' for m in cabal),
        'no_man_worse': all(v != 'worse' for v in comparison.values()),
        'hopeless_accomplices': sorted(set(accomplices) & hopeless),
        'theorem4_holds': bool(set(accomplices) & hopeless),
        'all_liars_improved': bool(liars) and all(comparison[m] == 'improved' for m in liars),
    }
