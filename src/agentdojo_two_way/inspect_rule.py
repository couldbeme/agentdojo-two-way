"""Coverage of the intervals an Inspect eval can report with its built-in metrics.

Inspect's `stderr(cluster=key)` takes one key and centres on the overall mean, ignoring
suites. `estimators.py` with `strata=` centres on suite means instead, so its one-key
numbers differ from these. The two-way interval here uses the same overall-mean centring;
Inspect cannot compute it.
"""

from __future__ import annotations

import numpy as np
from scipy import stats

from .estimators import cluster_var, naive_var, two_way_var
from .simulate import Design, simulate_y, true_mean

METHODS = ("plain", "one_key", "two_key")


def inspect_intervals(y, user, inj, key: str) -> dict:
    """(standard error, critical value) per method. `key` is "user" or "inj"."""
    n_user, n_inj = len(np.unique(user)), len(np.unique(inj))
    one, groups = (user, n_user) if key == "user" else (inj, n_inj)
    return {
        "plain": (np.sqrt(naive_var(y)), stats.norm.ppf(0.975)),
        "one_key": (np.sqrt(cluster_var(y, one)), stats.t.ppf(0.975, groups - 1)),
        "two_key": (np.sqrt(two_way_var(y, user, inj)[0]),
                    stats.t.ppf(0.975, min(n_user, n_inj) - 1)),
    }


def one_suite(d: Design, params: dict, suite: int) -> tuple[Design, dict]:
    """The design and fitted effects for a run of a single suite."""
    keep = d.suite == suite
    sub = Design.from_keys(d.user[keep], d.inj[keep], d.suite[keep])
    return sub, {**params, "mu": np.asarray(params["mu"])[[suite]]}


def coverage(params: dict, d: Design, key: str, R: int, seed: int) -> dict:
    """Share of R simulated benchmarks whose 95% interval contains the true score."""
    rng = np.random.default_rng(seed)
    theta = true_mean(params["mu"], d.weights, params["sd_user"] ** 2 + params["sd_inj"] ** 2)
    hits = dict.fromkeys(METHODS, 0)
    for _ in range(R):
        y = simulate_y(params, d, rng)
        for m, (se, q) in inspect_intervals(y, d.user, d.inj, key).items():
            hits[m] += abs(y.mean() - theta) <= q * se
    return {m: h / R for m, h in hits.items()}
