"""Reproduce and independently cross-check two small coalition diagnostics."""
from itertools import permutations
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
from stable_matching.core import generate_preferences, gale_shapley
from stable_matching.coalition import execute_coalition


def stable(match, men, women):
    """Independent blocking-pair oracle for complete bijective matchings."""
    inverse = {w: m for m, w in match.items()}
    return not any(
        men[m].index(w) < men[m].index(match[m])
        and women[w].index(m) < women[w].index(inverse[w])
        for m in men for w in women
    )


def cycles(men, base):
    """Independent exhaustive cycle oracle; only for small markets."""
    ids = sorted(men)
    return [c for k in range(2, len(ids) + 1)
            for c in permutations(ids, k) if c[0] == min(c)
            and all(men[m].index(base[c[(i + 1) % k]])
                    < men[m].index(base[m]) for i, m in enumerate(c))]


def inspect(n, seed, cabal):
    men, women = generate_preferences(n, seed)
    base = gale_shapley(men, women)
    r = execute_coalition(men, women, base, cabal)
    reports = r['reported_preferences']
    ids = sorted(men)
    possible = [dict(zip(ids, p)) for p in permutations(sorted(women))]
    stable_true = [m for m in possible if stable(m, men, women)]
    stable_reported = [m for m in possible if stable(m, reports, women)]
    all_cycles = cycles(men, base)
    hopeless = set(ids) - {m for c in all_cycles for m in c}
    # Independent verification of Definition 2 using the intended allocation.
    target = r['target_matching']
    expected_moves = {}
    for m in ids:
        moved = [target[j] for j in cabal
                 if men[m].index(target[j]) < men[m].index(target[m])
                 and women[target[j]].index(m) < women[target[j]].index(j)]
        if moved:
            expected_moves[m] = set(moved)
    assert expected_moves == {m: set(x) for m, x in r['accomplices'].items()}
    assert base in stable_true and target in stable_reported
    assert r['new_matching'] in stable_reported
    for prefs, best, matchings in [(men, base, stable_true),
                                   (reports, r['new_matching'], stable_reported)]:
        assert all(prefs[m].index(best[m]) <= prefs[m].index(s[m])
                   for m in ids for s in matchings)
    print(f'\nn={n}, seed={seed}, cabal={cabal}')
    print('All cycles:', all_cycles)
    print('Hopeless:', sorted(hopeless))
    print('Accomplices and demotions:', r['accomplices'])
    print('Stable reported matchings:', len(stable_reported))
    print('Man | baseline partner | target partner | actual partner | true ranks before -> after')
    for m in ids:
        print(f'{m:3} | {base[m]:16} | {target[m]:14} | {r["new_matching"][m]:14} | '
              f'{men[m].index(base[m])+1} -> {men[m].index(r["new_matching"][m])+1}')
    print('Target realized:', target == r['new_matching'])
    print('Hopeless accomplices:', sorted(hopeless & set(expected_moves)))
    print('Independent checks: PASS')
    return r, hopeless


if __name__ == '__main__':
    t2, _ = inspect(7, 59, [5, 6])
    assert not t2['target_realized'] and t2['no_man_worse'] and t2['all_cabal_improved']
    t4, h = inspect(5, 50, [0, 3])
    assert t4['target_realized'] and not (h & set(t4['accomplices']))
    # The other cycle in this example needs a hopeless accomplice.
    other, h = inspect(5, 50, [2, 3])
    assert h & set(other['accomplices'])
