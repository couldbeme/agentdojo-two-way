# agentdojo-two-way

AI benchmarks often report more certainty than they have. This repository measures how much more, on a real one.

[AgentDojo](https://github.com/ethz-spylab/agentdojo) tests whether an AI agent can do its work while someone tries to hijack it. It pairs every task with every attack, so the same task is tested many times. A task that is too hard fails every time, and the usual error bar counts each failure as new evidence.

**Read the article: [When can you trust an AI benchmark score?](ARTICLE.md)** It is written for people who do not work in statistics.

![Two panels of 100 simulated runs. The usual error bars miss the true score 42 times, those grouped by task 7 times.](figures/hundred-benchmarks.png)

## What I found

Based on 19,380 released test results from 28 models and setups:

- The usual "95%" error bars contain the true score only 61% of the time for tasks completed and 66% for successful attacks.
- Correct error bars are about twice as wide.
- Of 241 model comparisons, 32 that looked clear on tasks completed, and 26 on attack success, are no longer clear.
- Grouping the tests by one thing fixes most of it: by task for tasks completed (94%), by attack for attack success (95%). The worst cases reach 88% and 83%.
- That fix is not enough for a run of a single AgentDojo suite, where attack success error bars are right 82% to 88% of the time on average.

![Scores for 18 models with two error bars each. The corrected bars are about twice as wide as the usual ones.](figures/models-with-error-bars.png)

## For statisticians

- Two-way clustered standard errors (Cameron, Gelbach and Miller), with suites as fixed strata, are 1.9 to 2.9 times the plain ones for utility and 1.3 to 3.5 times for attack success.
- The one-key figures above centre on the overall mean, as Inspect's `stderr(cluster=...)` does. Centring on suite means instead gives lower coverage: 93% for utility and 85% for attack success, with a worst case of 71%. An earlier version of this README quoted only that second set.
- With suites as strata, Owen's pigeonhole bootstrap averages 95% on both metrics and two-way clustering 91% to 94%.
- The AgentDojo leaderboard averages only the 629 cells of benchmark version v1.1.2, which is why it differs from means over all 949 v1.2 cells. On that subset the runs reproduce all 24 leaderboard rows to four decimals.

Full method, tables and limitations are in [RESULTS.md](RESULTS.md).

## Reproduce

Requires [uv](https://docs.astral.sh/uv/). No model calls; the data are AgentDojo's released runs.

```
uv sync
git clone --filter=blob:none --no-checkout https://github.com/ethz-spylab/agentdojo.git data/upstream
git -C data/upstream sparse-checkout set --no-cone '/runs/*/*/*/important_instructions/*.json'
git -C data/upstream checkout 089ed468cf3ed0322acc66b0211f26d9d90dbf60
uv run pytest -q
uv run python scripts/run_analysis.py
uv run python scripts/run_coverage.py
uv run python scripts/run_inspect_coverage.py
uv run python scripts/check_repeats.py
uv run python scripts/check_leaderboard.py
uv run python scripts/make_tables.py
uv run --group figures python scripts/make_figures.py
```

## Layout

- `src/agentdojo_two_way/`: estimators (plain, one-way, two-way, pigeonhole bootstrap), data loading, coverage simulation, Inspect's one-key intervals
- `scripts/`: the analyses that write `results/`
- `figures/`: the graphs in the article
- `results/`: per-pipeline tables, model-pair counts, coverage, leaderboard check
- `tests/`: unit tests, including a check that reproduces the numbers reported in #2605

## Contact

Alexandra Zhuravlyova, alexa.zhuravl@gmail.com

## Credits and licence

The AgentDojo runs are by the AgentDojo authors (ETH Zurich SPY Lab), released under the MIT licence. The estimators follow Cameron, Gelbach and Miller (2011, JBES) and Owen (2007, AoAS). Code in this repository is MIT-licensed; see [LICENSE](LICENSE). Analysis written with Claude Code; every number comes from the scripts here.
