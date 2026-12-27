"""Coverage of the plain, one-key and two-key 95% intervals, centred as Inspect centres them.

Usage: uv run python scripts/run_inspect_coverage.py [R]   (default 2000 replicates)
Writes results/coverage_inspect.csv, for all suites together and for each suite alone.
"""

import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd

from agentdojo_two_way.data import load_runs
from agentdojo_two_way.inspect_rule import coverage, one_suite
from agentdojo_two_way.simulate import Design, fit_crossed_logit

ROOT = Path(__file__).resolve().parents[1]
R = int(sys.argv[1]) if len(sys.argv) > 1 else 2000
METRICS = {"utility": ("utility", "user"), "security": ("attack_success", "inj")}


def job(args):
    k, pipeline, metric, y, user, inj, suite = args
    label, key = METRICS[metric]
    d = Design.from_keys(user, inj, suite)
    params = fit_crossed_logit(y, d)
    parts = [("all", d, params)]
    parts += [(name, *one_suite(d, params, s)) for s, name in enumerate(sorted(set(suite)))]
    return [{"pipeline": pipeline, "metric": label, "suite": name, "key": key,
             "n_user": sub.n_user, "n_inj": sub.n_inj, "R": R,
             **coverage(p, sub, key, R, seed=5000 + 10 * k + j)}
            for j, (name, sub, p) in enumerate(parts)]


def main():
    df = load_runs(ROOT / "data" / "upstream" / "runs")
    jobs = []
    for p, g in df.groupby("pipeline", sort=True):
        for m in METRICS:
            jobs.append((len(jobs), p, m, g[m].to_numpy(), g["user"].to_numpy(),
                         g["inj"].to_numpy(), g["suite"].to_numpy()))
    with ProcessPoolExecutor(max_workers=6) as ex:
        out = pd.DataFrame([r for rs in ex.map(job, jobs) for r in rs])
    out.to_csv(ROOT / "results" / "coverage_inspect.csv", index=False)
    print(out.groupby(["metric", "suite"])[["plain", "one_key", "two_key"]]
          .agg(["mean", "min"]).round(3).to_string())


if __name__ == "__main__":
    main()
