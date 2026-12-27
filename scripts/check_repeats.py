"""How often does a user task get the same result against every attack?

Usage: uv run python scripts/check_repeats.py
Writes results/repeats.csv: per pipeline, the observed share of such tasks and the share
expected if every test in a suite were an independent draw at that suite's average score.
"""

from pathlib import Path

import pandas as pd

from agentdojo_two_way.data import load_runs

ROOT = Path(__file__).resolve().parents[1]


def main():
    df = load_runs(ROOT / "data" / "upstream" / "runs")
    suite_mean = df.groupby(["pipeline", "suite"]).utility.mean().rename("p")
    t = df.groupby(["pipeline", "suite", "user"]).utility.agg(["mean", "size"])
    t = t.join(suite_mean, on=["pipeline", "suite"])
    t["same_result"] = t["mean"].isin([0, 1])
    t["if_independent"] = t.p ** t["size"] + (1 - t.p) ** t["size"]
    out = t.groupby("pipeline")[["same_result", "if_independent"]].mean()
    out.to_csv(ROOT / "results" / "repeats.csv")
    print(out.agg(["mean", "min", "max"]).round(3))


if __name__ == "__main__":
    main()
