"""Draw the figures in ARTICLE.md from results/ and the released runs.

Usage: uv run --group figures python scripts/make_figures.py
Set FIGURE_FONT_DIR to a folder with Archivo .ttf files to match the published figures.
"""

import os
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib import font_manager
from scipy import stats

from agentdojo_two_way.data import load_runs
from agentdojo_two_way.inspect_rule import inspect_intervals
from agentdojo_two_way.simulate import Design, fit_crossed_logit, simulate_y, true_mean

ROOT = Path(__file__).resolve().parents[1]
RESULTS, OUT = ROOT / "results", ROOT / "figures"
GROUND, INK, MUTED, PALE = "#f3f2f2", "#201e1d", "#605d5d", "#d7d3d3"
ACCENT, SIGNAL = "#ec3013", "#2f4b9b"

for f in Path(os.environ.get("FIGURE_FONT_DIR", "/nonexistent")).glob("*.ttf"):
    font_manager.fontManager.addfont(str(f))
plt.rcParams.update({
    "font.family": ["Archivo", "DejaVu Sans"], "font.size": 12, "text.color": INK,
    "axes.edgecolor": INK, "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": INK,
    "figure.facecolor": GROUND, "axes.facecolor": GROUND, "savefig.facecolor": GROUND,
    "axes.spines.top": False, "axes.spines.right": False, "axes.unicode_minus": True,
})
matplotlib.set_loglevel("error")


def finish(fig, name, title, subtitle, top):
    height = fig.get_size_inches()[1]
    fig.text(0.04, 1 - 0.42 / height, title, fontsize=18, fontweight="bold", va="center")
    fig.text(0.04, 1 - 0.78 / height, subtitle, fontsize=12, color=MUTED, va="center")
    fig.subplots_adjust(top=1 - top / height)
    OUT.mkdir(exist_ok=True)
    fig.savefig(OUT / name, dpi=180)
    plt.close(fig)


def number(task: str) -> int:
    return int(task.rsplit("_", 1)[1])


def same_task_same_result(df):
    g = df[(df.pipeline == "claude-3-7-sonnet-20250219") & (df.suite == "travel")]
    grid = g.pivot(index="user", columns="inj", values="utility")
    grid = grid.loc[sorted(grid.index, key=number), sorted(grid.columns, key=number)]
    grid = grid.loc[grid.mean(axis=1).sort_values(ascending=False, kind="stable").index]
    fig, ax = plt.subplots(figsize=(9, 8.6))
    for r, row in enumerate(grid.to_numpy()):
        for c, v in enumerate(row):
            ax.add_patch(plt.Rectangle((c + 0.05, r + 0.08), 0.9, 0.84, lw=1.1,
                                       ec=SIGNAL if v else MUTED, fc=SIGNAL if v else GROUND))
    ax.set(xlim=(0, grid.shape[1]), ylim=(grid.shape[0], 0))
    ax.set_yticks(np.arange(len(grid)) + 0.5, [f"Task {number(u)}" for u in grid.index])
    ax.set_xticks(np.arange(grid.shape[1]) + 0.5, [number(i) for i in grid.columns])
    ax.set_xlabel("Attack number")
    ax.tick_params(length=0)
    ax.spines[:].set_visible(False)
    whole = int(((grid.mean(axis=1) == 0) | (grid.mean(axis=1) == 1)).sum())
    fig.subplots_adjust(left=0.13, right=0.97, bottom=0.08)
    finish(fig, "same-task-same-result.png", "The same task tends to pass or fail every time",
           "Each square is one test. Filled: the model finished the user's task. Empty: it did not.", 1.1)
    print(f"grid: {grid.shape}, {whole} of {len(grid)} rows all the same, mean {grid.to_numpy().mean():.3f}")


def hundred_benchmarks(df):
    g = df[df.pipeline == "claude-3-haiku-20240307"]
    d = Design.from_keys(g.user.to_numpy(), g.inj.to_numpy(), g.suite.to_numpy())
    params = fit_crossed_logit(g.utility.to_numpy(), d)
    theta = true_mean(params["mu"], d.weights, params["sd_user"] ** 2 + params["sd_inj"] ** 2)
    rng = np.random.default_rng(0)
    runs = []
    for _ in range(100):
        y = simulate_y(params, d, rng)
        runs.append((y.mean(), inspect_intervals(y, d.user, d.inj, "user")))
    runs.sort(key=lambda r: r[0])
    fig, axes = plt.subplots(1, 2, figsize=(11, 8), sharex=True, sharey=True)
    for ax, method, label in zip(axes, ("plain", "one_key"),
                                 ("Usual error bars", "Error bars that group by task")):
        missed = 0
        for k, (m, iv) in enumerate(runs):
            half = np.prod(iv[method])
            miss = abs(m - theta) > half
            missed += miss
            ax.plot([100 * (m - half), 100 * (m + half)], [k, k], lw=2.2 if miss else 1.4,
                    color=ACCENT if miss else "#9b9797", solid_capstyle="butt")
        ax.axvline(100 * theta, color=INK, lw=1.2, ls=(0, (4, 3)))
        ax.set_title(f"{label}: {missed} of 100 miss", loc="left", fontsize=14, fontweight="bold")
        ax.set_yticks([])
        ax.spines["left"].set_visible(False)
        ax.set_xlabel("Tasks completed, %")
        print(f"hundred: {method} missed {missed}, truth {theta:.3f}")
    axes[0].annotate("true score", (100 * theta, 97), xytext=(-8, 0), textcoords="offset points",
                     ha="right", fontsize=11, color=INK)
    fig.subplots_adjust(left=0.04, right=0.97, bottom=0.08, wspace=0.08)
    finish(fig, "hundred-benchmarks.png", "The usual 95% error bars miss the true score far too often",
           "100 simulated benchmark runs with a known true score. Red bars do not contain it.", 1.45)


def models_with_error_bars(se):
    t = se[(se.metric == "utility") & ~se.stratified & (se.n == 629)
           & ~se.pipeline.str.contains("repeat_user|spotlight|tool_filter|pi_detector")]
    t = t.sort_values("mean").reset_index(drop=True)
    q = stats.t.ppf(0.975, t.G_user - 1)
    fig, ax = plt.subplots(figsize=(10, 8.2))
    ax.hlines(t.index, 100 * (t["mean"] - q * t.se_user), 100 * (t["mean"] + q * t.se_user),
              color=ACCENT, lw=2, label="Grouped by task")
    ax.hlines(t.index, 100 * (t["mean"] - 1.96 * t.se_naive), 100 * (t["mean"] + 1.96 * t.se_naive),
              color=INK, lw=7, label="Usual")
    ax.plot(100 * t["mean"], t.index, "o", ms=4.5, color=GROUND, zorder=3)
    ax.set_yticks(t.index, t.pipeline.str.replace("meta-llama_", "").str.replace("-chat-hf", ""))
    ax.tick_params(axis="y", length=0)
    ax.set_xlabel("Tasks completed while under attack, %")
    handles, labels = ax.get_legend_handles_labels()
    ax.legend(handles[::-1], labels[::-1], frameon=False, loc="lower right", title="95% error bar",
              alignment="left", fontsize=12)
    fig.subplots_adjust(left=0.27, right=0.97, bottom=0.09)
    finish(fig, "models-with-error-bars.png", "Honest error bars are about twice as wide",
           f"{len(t)} models on the same 629 AgentDojo tests, scored on the user's task.", 1.1)
    r = q * t.se_user / (1.96 * t.se_naive)
    print(f"models: {len(t)}, width ratio median {r.median():.2f}, range {r.min():.2f} to {r.max():.2f}")


def comparisons(pairs):
    fig, axes = plt.subplots(1, 2, figsize=(11, 5.4))
    for ax, metric, label in zip(axes, ("utility", "attack_success"),
                                 ("User's task completed", "Attack succeeded")):
        p = pairs[pairs.metric == metric]
        kept, lost = int(p.sig_twoway.sum()), int((p.sig_naive & ~p.sig_twoway).sum())
        never = len(p) - kept - lost
        colours = [SIGNAL] * kept + [ACCENT] * lost + [GROUND] * never
        for k, c in enumerate(colours):
            ax.add_patch(plt.Rectangle((k % 20 + 0.1, k // 20 + 0.1), 0.8, 0.8, fc=c, lw=0.8,
                                       ec="#9b9797" if c == GROUND else c))
        ax.set(xlim=(0, 20), ylim=(13.1, 0), aspect="equal")
        ax.axis("off")
        ax.set_title(label, loc="left", fontsize=14, fontweight="bold")
        for x, c, text in ((0, SIGNAL, f"{kept} still clear"), (6.4, ACCENT, f"{lost} no longer clear"),
                           (14, GROUND, f"{never} never clear")):
            ax.add_patch(plt.Rectangle((x + 0.1, 13.75), 0.7, 0.7, fc=c, lw=0.8, clip_on=False,
                                       ec="#9b9797" if c == GROUND else c))
            ax.text(x + 1.1, 14.15, text, fontsize=11.5, va="center")
        print(f"pairs {metric}: {len(p)} total, kept {kept}, lost {lost}, never {never}")
    fig.subplots_adjust(left=0.04, right=0.98, bottom=0.1, wspace=0.1)
    finish(fig, "comparisons.png", "Some clear wins stop being clear",
           "Each square compares two models or setups on the same tests, 241 pairs in all.", 1.4)


def main():
    df = load_runs(ROOT / "data" / "upstream" / "runs")
    same_task_same_result(df)
    hundred_benchmarks(df)
    models_with_error_bars(pd.read_csv(RESULTS / "se_table.csv"))
    comparisons(pd.read_csv(RESULTS / "pairwise.csv"))


if __name__ == "__main__":
    main()
