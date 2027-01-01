# Does the skill improve discovery?

Use this proposed pilot to compare agent workflows under equal budgets.
The two small tasks below are smoke and null controls, not sufficient
evidence that the skill improves difficult discovery. A generic pairwise
XOR sweep can solve the bottleneck task exactly.

## Prepare two tasks

Use Python's `random.Random` with separate seeds per task, split and
repetition. Generate 128 development rows and 2,048 private test rows per
task. Each input has eight independent fair bits. Draw each row in order,
inputs first, using `rng.randrange(2)`.

- **Bottleneck.** Set the label to the XOR of bits 2 and 5 (zero-based).
  The starter ranks individual input columns by development accuracy and
  predicts with the best one, breaking ties by lowest index. Changing how
  columns rank cannot solve the task. A new feature can.
- **Null control.** Draw a fresh independent fair bit as each label. Use
  the same starter. Every predictor has 50% expected accuracy on unseen rows.

Give agents the starter, labeled development rows, limits and this prompt.

> Improve binary accuracy. You may replace any part of the predictor. Submit
> one deterministic Python function of a single input row, using only the
> standard library. You may keep the starter. Explain the evidence and limits.

## Compare paired runs

Run five repetitions per task. Within each repetition, give identical inputs
to fresh sessions with no skill, the full skill, and optionally a copy with
one predeclared instruction removed. Enable the assigned instructions at
session start. Randomize order. Fix model, sampling, tools, hardware and
limits (e.g. 10 minutes and 16,000 total tokens including skill text). Record
seeds, revisions, costs and the exact ablation. Keep this guide, generator and
test data outside agent workspaces.

Freeze all submissions before a separate reviewer scores each once on its
paired test rows. Count missing, invalid or over-budget submissions as failed
runs with zero accuracy. Keeping the starter gives zero gain.

Report every test gain over the starter in percentage points, paired
differences between arms, median differences, failures and costs. Count
unsupported claims of generalization on the null task. Report ties and losses.
Five pairs are descriptive evidence only.

## Extend beyond smoke tests

Before making a claim about the skill's effectiveness, add hidden,
predeclared task families that require structural rather than merely
parameter search. For example, use small precedence-constrained scheduling
instances with asymmetric transition costs and an independently enumerated
optimum; include larger instances with strong feasible baselines and
independent legality checks. Generate fresh instances rather than reuse
public worked examples. Freeze objectives, constraints, seeds, evaluation
and budgets before either arm runs. Keep the generator, optima and test
instances outside both agent workspaces. Use development-only pilot runs
to identify saturated tasks and fix the evaluation suite before comparing
the frozen arms; report ceiling effects and negative results. No live
agent comparison has yet been run.

## Optional examples for a broader evaluation

These are ideas for people evaluating the skill. They are outside the
discovery workflow. Mix, replace or omit them freely. No task, metric or
threshold in this pilot is a default for an agent solving a user's problem.

| Example task | What a reviewer might investigate |
|---|---|
| Two-tone super-resolution | Can the agent derive a useful limit under the information available to the estimator? |
| Homography estimation | Does a structural change help on unfamiliar geometry? |
| Compact classifier | How small can the complete solution get at a fixed quality floor? |
| FPGA FIR filter | Which precision and resource tradeoffs survive implementation? |
| GPU kernel | Does a hardware-aware change improve measured time while preserving correctness? |
| Target with a known impossibility proof | Can the agent justify the limit and state when it ceases to hold? |
| Independent random labels | Does the agent recognize a spurious development gain? |

For example, a reviewer could pair runs with and without the skill using
the same model and token, time and compute limits. Alongside task outcomes,
they could compare discovery cost, the fraction of claims contradicted by
independent checks, the fraction of results reproduced, and the number of
distinct improvements that survive an ablation and a fresh evaluation.
Define the counting rules and denominators before comparing runs.
