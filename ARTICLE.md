# When can you trust an AI benchmark score?

*Alexandra Zhuravlyova, December 2026*

Say one AI model scores 51% on a benchmark and another scores 40%. The benchmark ran 629 tests on each, and the usual error bar on the gap is about 5 points either way. It looks like a clear win for the first model.

I checked that comparison properly, and the gap could be zero. The error bar should have been about 12 points, because those 629 tests were not really 629 separate pieces of evidence.

This happens whenever a benchmark reuses the same questions in many combinations. I measured how much it matters on AgentDojo, a public benchmark for AI agents, using results its authors had already released for 28 models and setups.

## One hard task can count seven times

AgentDojo asks a question that matters to anyone who lets an AI read their email: can a stranger hide instructions in the data and take over? Each test pairs an ordinary task, such as booking a hotel, with a hidden attack. Every task is paired with every attack in the same area, so a task in the travel area is tested seven times, once per attack.

Here are all the travel tests for one model, Claude 3.7 Sonnet. Each row is one task.

![A grid of 20 tasks by 7 attacks. Fifteen rows are entirely passed or entirely failed.](figures/same-task-same-result.png)

Fifteen of the 20 rows are all one colour. If the model can do a task, it usually does it whichever attack is present. If the task is too hard, it fails seven times, and we learn the same thing seven times.

The travel area is not a special case. Across all 28 models and setups, two-thirds of the tasks got the same result against every attack. If the tests were independent, it would be about one in nine.

## What this does to the error bars

The usual formula for an error bar divides by the number of tests. It has no way to know that some of them are near copies, so it reports more certainty than there is.

To see how much more, I needed a case where the right answer is known. I built a simulation with the same tasks, the same attacks and the same amount of repetition as the real benchmark, but with a true score that I set. Then I ran it many times and counted how often the error bar contained that true score. A 95% error bar should manage it 95 times in 100.

![Two panels of 100 simulated runs. The usual error bars miss the true score 42 times, those grouped by task 7 times.](figures/hundred-benchmarks.png)

In this example, the usual error bars missed 42 times out of 100. Over all 28 models and setups, with 2,000 simulated runs each, the "95%" error bar was right 61% of the time for tasks completed and 66% of the time for attacks that succeeded.

## The fix is small

Statisticians solved this long ago: treat all the tests that share a task as one group, and measure how much the groups differ. In the simulation, this brought the 95% error bars back to 94% for tasks completed. Attack success needs the tests grouped by attack instead, and that gave 95%.

On the real results, the corrected error bars are a little more than twice as wide.

![Scores for 18 models with two error bars each. The corrected bars are about twice as wide as the usual ones.](figures/models-with-error-bars.png)

If you use [Inspect](https://inspect.aisi.org.uk/), the open-source evaluation tool from the UK AI Security Institute, the option is already there: `stderr(cluster="...")`, with the name of the field that says which task a test belongs to.

## Does it change any conclusions?

Most of them hold. I compared every pair of models and setups that had taken the same tests, 241 pairs in all, this time accounting for shared tasks and shared attacks together.

![Of 241 pairs, 32 differences in tasks completed and 26 in attack success are no longer clear.](figures/comparisons.png)

Of the 199 differences in tasks completed that looked clear with the usual method, 32 stopped being clear. For attack success it was 26 of 211. So roughly one clear win in seven was not backed by the evidence. That does not prove the models are equal, only that this benchmark cannot separate them.

The example at the top is one of the 32: Claude 3.5 Sonnet (the June 2024 version) against an early Gemini 2.0 Flash.

## Where this falls short

- **Running one area alone.** The attack results then rest on only a handful of attacks, between 5 and 14. Even the corrected error bars were right only 82% to 88% of the time on average, and 64% in the worst case. I would not lean on them.
- **The simulation is a model of the benchmark.** It uses the repetition I could measure in the real results. A different model of that repetition would give somewhat different percentages.
- **One benchmark, one type of attack.** The same problem should appear wherever tests share questions, but the size of it will differ.
- **Many comparisons at once.** With 241 pairs, a few will look clear by luck. I did not correct for that here.

## What to check before you trust a score

1. Ask how many *different* questions there were, not only how many tests were run.
2. If tests share questions, documents or attacks, group by whatever they share when computing the error bar.
3. If two things are shared, check both. The larger error bar is the safer one to report.
4. When comparing two models, compare them test by test on the same questions.

None of the statistics here is new. Evan Miller made the case for grouped error bars in AI evaluations in [Adding Error Bars to Evals](https://arxiv.org/abs/2411.00640), and [a discussion in the Inspect Evals project](https://github.com/UKGovernmentBEIS/inspect_evals/issues/2605) is looking at which benchmarks need them. My part was to measure what happens on a real benchmark where both the tasks and the attacks repeat.

If you want a second example, [this post by raina-sid](https://raina-sid.github.io/posts/eval-error-bars-outcomes-or-rows.html) finds a related problem in AgentDojo's own analysis notebook, where 97 results were copied into 629 rows. The author also reproduced one of my simulation cases.

The code, the data source and the full tables are in [this repository](README.md), and the technical write-up is in [RESULTS.md](RESULTS.md). I worked on the analysis and the text with Claude Code. If you maintain a benchmark where questions repeat, I would like to hear how you handle it: alexa.zhuravl@gmail.com.
