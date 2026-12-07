"""Paired statistics over seed-paired trajectories. Standard library only.

The experimental unit is a pair of trajectories that share a seed (one per arm). Turns or
tasks inside a trajectory are not independent observations and are never tested as such.
"""
from __future__ import annotations

import itertools
import math
import random
import statistics


def sign_flip_test(diffs: list[float], alternative: str = "two-sided", max_exact: int = 1 << 16,
                   n_perm: int = 20000, seed: int = 0) -> dict:
    """Paired sign-flip (randomisation) test of mean(diffs) = 0. Exact when 2**n is small."""
    diffs = [d for d in diffs if d is not None]
    n = len(diffs)
    if n == 0:
        return {"n": 0, "mean": None, "p": None, "exact": None}
    observed = sum(diffs) / n
    if 2 ** n <= max_exact:
        signs_iter, exact = itertools.product((1, -1), repeat=n), True
    else:
        rng = random.Random(seed)
        signs_iter, exact = ([rng.choice((1, -1)) for _ in range(n)] for _ in range(n_perm)), False
    count = total = 0
    for signs in signs_iter:
        value = sum(s * d for s, d in zip(signs, diffs)) / n
        total += 1
        if alternative == "greater":
            count += value >= observed - 1e-12
        elif alternative == "less":
            count += value <= observed + 1e-12
        else:
            count += abs(value) >= abs(observed) - 1e-12
    return {"n": n, "mean": observed, "p": count / total, "exact": exact, "alternative": alternative}


def equivalence_test(diffs: list[float], margin: float, alpha: float = 0.05) -> dict:
    """TOST with sign-flip tests: equivalent if the mean difference is shown to be above -margin AND below +margin."""
    diffs = [d for d in diffs if d is not None]
    lower = sign_flip_test([d + margin for d in diffs], alternative="greater")
    upper = sign_flip_test([d - margin for d in diffs], alternative="less")
    ok = lower["p"] is not None and upper["p"] is not None and lower["p"] < alpha and upper["p"] < alpha
    return {"n": len(diffs), "margin": margin, "p_lower": lower["p"], "p_upper": upper["p"], "equivalent": ok}


def min_pairs(alpha: float = 0.05, two_sided: bool = True) -> int:
    """Smallest number of pairs for which the exact sign-flip test can reach p < alpha."""
    n = 1
    while (2 if two_sided else 1) / 2 ** n >= alpha:
        n += 1
    return n


def bootstrap_ci(diffs: list[float], level: float = 0.95, n_boot: int = 10000, seed: int = 0) -> dict:
    """Percentile bootstrap interval for the mean paired difference, resampling pairs."""
    diffs = [d for d in diffs if d is not None]
    if len(diffs) < 2:
        return {"low": None, "high": None, "n": len(diffs)}
    rng = random.Random(seed)
    means = sorted(sum(rng.choice(diffs) for _ in diffs) / len(diffs) for _ in range(n_boot))
    low = means[int((1 - level) / 2 * n_boot)]
    high = means[min(n_boot - 1, int((1 + level) / 2 * n_boot))]
    return {"low": low, "high": high, "n": len(diffs)}


def effect_size_dz(diffs: list[float]):
    """Standardised paired effect: mean difference divided by the SD of the differences."""
    diffs = [d for d in diffs if d is not None]
    if len(diffs) < 2:
        return None
    spread = statistics.stdev(diffs)
    return None if math.isclose(spread, 0.0) else statistics.mean(diffs) / spread
