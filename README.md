<h1 align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/brand/wordmark-dark.png">
    <img src="docs/brand/wordmark-light.png" alt="Heuristic Discovery" width="540">
  </picture>
</h1>

<p align="center"><strong>English</strong> · <a href="README.zh-CN.md">简体中文</a></p>

**Discover new algorithms and architectures, push existing designs to their limits, and validate discoveries through reproducible experiments.**

An open, model-agnostic Agent Skill for algorithm and architecture discovery. Give an agent a problem, constraints and a resource budget. It can build and test an algorithm, derive a bound, find a counterexample or combine these approaches. A proof can rule out a search direction before expensive experiments begin.

The learning loop lives outside the deployed algorithm. A powerful coding agent can spend substantial compute discovering a solution once, then produce a compact and inexpensive program to run repeatedly.

[Explore community experiments](experiments/) or [share what you and your AI agent discovered](experiments/README.md#share-an-experiment). Replications and negative results are welcome. Consequential claims receive a [context-isolated independent audit](skills/heuristic-discovery/references/independent-audit.md) before endorsement.

```text
Problem + constraints → trusted evaluator → candidate algorithms
                                ↑                │
                                └── evidence ← experiments
                                           │
                                  freeze → independent test → isolated audit
```

## Why?

Traditional ML typically optimizes parameters within a chosen representation. Heuristic Discovery also searches the **representation itself**: numerical methods, features, decision rules, control policies, state machines, search algorithms, symbolic expressions and learned components.

**The objective is defined by the engineering problem, not by a leaderboard.** SOTA is one possible goal, not the default. Discover an algorithmic structure that meets hard constraints, then optimize what matters in deployment. For example:

- Minimize the complete classifier program, including fitted parameters, at a required accuracy on a specified test protocol.
- Discover a minimal control policy at an agreed success rate and robustness across initial conditions.
- Reduce DSP/LUT usage and power while meeting numeric accuracy, throughput and timing constraints.
- Explore the measured Pareto frontier of accuracy, latency, memory or other competing objectives when no single tradeoff is prescribed.

These are examples of task contracts, not results claimed by this project.

This is inspired by Jiayi Weng's [Heuristic Learning](https://trinkle23897.github.io/learning-beyond-gradients/), [Beating Neural Nets with Code](https://trinkle23897.github.io/beating-neural-nets/) and approaches such as [PySR](https://github.com/astroautomata/PySR). The goal is a reusable research workflow, not a claim to have invented these techniques.

## Install

**Any agent framework, any model.** Heuristic Discovery is a portable
[Agent Skill](https://agentskills.io/specification), not a Codex-only tool.
Use it with Claude Code, Codex, Pi, OpenCode, Cursor, Gemini CLI, or other
agents that support the Agent Skills standard. Custom agent frameworks can
use the same instructions and resources without a plugin.

### Install for your agent

Use the [Agent Skills CLI](https://github.com/vercel-labs/skills) to fetch
the skill directly from GitHub:

```bash
npx skills add hsuanguo/heuristic-discovery --skill heuristic-discovery
```

Choose your agent when prompted, or target it explicitly with `-a`, for
example `-a claude-code`, `-a codex`, `-a pi`, `-a opencode`,
`-a cursor`, or `-a gemini-cli`. See the
[full list of supported agents](https://github.com/vercel-labs/skills/blob/main/docs/agents.md).
Add `-g` for a user-wide installation. The skill is fetched from GitHub;
no npm publication of this repository is required. Private repositories
require Git access on the installing machine.

### Manual installation or custom agent framework

Copy the entire [skills/heuristic-discovery](skills/heuristic-discovery)
directory into your agent's configured skill directory. For frameworks
without native Skill support, give your agent the directory and instruct
it to read [SKILL.md](skills/heuristic-discovery/SKILL.md) and load its
linked resources as needed.

No specific model provider, MCP server, cloud API, or plugin is required.
For executable discovery, the agent needs access to source files and an
authorized execution environment.

### Codex plugin (optional)

Add this GitHub repository as a marketplace, then install the plugin:

```bash
codex plugin marketplace add https://github.com/hsuanguo/heuristic-discovery.git
codex plugin add heuristic-discovery@heuristic-discovery
```

In the Codex desktop app, select the **Heuristic Discovery** marketplace in the
Plugins Directory and install **Heuristic Discovery**. If the source is not yet
registered, run the marketplace-add command above first, then refresh or restart
the app. A private repository requires Git access on the installing machine.

Check your installation with `codex plugin list --json`. To refresh the Git
marketplace, run `codex plugin marketplace upgrade heuristic-discovery`; to
remove it, uninstall the plugin and remove the marketplace:

```bash
codex plugin remove heuristic-discovery@heuristic-discovery
codex plugin marketplace remove heuristic-discovery
```

For a reproducible installation, specify a reviewed Git ref with `--ref` in
the marketplace-add command. The repository ships a portable plugin manifest
and a Codex compatibility manifest, both using the same `skills/` directory.
There are no MCP servers, hooks, external services, or installation scripts.
No official Plugins Directory submission is needed.

## Use

Ask your agent:

> Use the heuristic-discovery skill. Develop an algorithm to estimate two closely spaced sinusoidal frequencies under noise. Match the observation budget and runtime constraints of established estimators. Freeze the evaluation protocol before exploring. Try structured numerical methods, symbolic rules and hybrids. Keep a reproducible experiment ledger. Do not assume we have beaten SOTA until independently verified.

Specify what may change, which constraints are non-negotiable, what to optimize, how to choose among tradeoffs, and the available time/evaluation budget. Compare against relevant strong baselines under the same constraints; preserve useful non-dominated alternatives rather than assuming a higher benchmark score is always better. The agent should run actual experiments when it can, not just propose an algorithm.

### What you get

The agent writes `CONTRACT.md` before comparing algorithms. By default,
every task produces a PDF for readers (`REPORT.pdf`) and an editable source
(`REPORT.md`), even when the search fails or hits its budget. The agent
checks the rendered pages and regenerates the PDF when the findings change.
You can request a single format. If PDF export is unavailable, the agent
delivers Markdown and explains the blocker. The
[PDF guide](skills/heuristic-discovery/references/pdf-reports.md) includes
an optional local exporter and a verification checklist.

The [report template](skills/heuristic-discovery/assets/report.md) puts
the problem, contribution, strongest relevant competitor, matched difference
and principal disadvantage on the first page. The [comparison guide](skills/heuristic-discovery/references/reporting.md)
explains how to distinguish published results, planned baselines and the
best alternative observed on the same inputs. The report also records
each contributor's role, changes of direction and reproduction steps.
When measurements support a comparison, the agent generates charts in
`figures/`, embeds them in the report and records how to regenerate them.

Read the [robust location report](experiments/robust-location/REPORT.md) for a
short study where a useful idea failed the adoption rule, or the
[homography report](experiments/homography/REPORT.md) for a two-round study.
Both use the same [evidence levels](experiments/README.md#evidence-levels).

### Theory and mixed studies

Ask for a guarantee, its assumptions and the least information or resources
needed to obtain it. The [theory guide](skills/heuristic-discovery/references/theory-discovery.md)
covers indistinguishable inputs, sharp bounds, counterexamples and checks
for hidden assumptions. A [worked example](skills/heuristic-discovery/examples/switching.md)
derives the number of messages needed to correct a prediction in a
switching model. Its executable checks use exact rational arithmetic.

Record [separate decisions](skills/heuristic-discovery/references/claims.md)
when a theorem, an implementation and a deployment constraint have
different outcomes. Preserve metric sources and units before merging
results. For a handoff, [test a clean copy](skills/heuristic-discovery/references/portability.md)
with only the declared files and an explicit replay command.

### Modes

- **Open discovery:** any authorized computational representation, including hybrid and learned models.
- **Code-only:** no neural inference at deployment; declare whether fitting or gradient training during discovery is permitted.
- **Compact discovery:** optimize complete deployment size at a required quality, optimize quality within a size budget, or explore both objectives.
- **Strict online:** output at frame or sample t may depend only on information available by t; no revision after emission.
- **Continual discovery:** preserve regression tests and consolidate useful rules rather than accumulating brittle exceptions.

Modes can be combined. They are task constraints, not separate agents.

When optimizing for a particular implementation target, use algorithm–architecture co-design: explore both the computational structure and how it maps to hardware. The optional [FPGA reference](skills/heuristic-discovery/references/fpga-optimization.md) covers hardware-native numeric algorithms, including joint search over fixed-point precision, algorithm structure and circuit architecture. The [GPU reference](skills/heuristic-discovery/references/gpu-optimization.md) covers GPU-oriented dataflow and computational structure. Both provide target-specific constraints, validation gates and comparable measurement protocols. They are not required for an ordinary algorithm-discovery task.

### Learning from a failed experiment

Before a costly search and after informative failures, [audit consequential assumptions and challenge inherited design choices](skills/heuristic-discovery/references/escaping-local-optima.md) without changing the frozen evaluation. [Trace where the failure occurs](skills/heuristic-discovery/references/bottleneck-diagnosis.md) and preserve the evidence, not just the winning runs. For multi-round work, start with a copy of the [research notes template](skills/heuristic-discovery/assets/knowledge.md) and keep updating the task's own `knowledge.md`.

Decide separately whether to use a candidate and whether the proposed mechanism worked. In the [example ledger](skills/heuristic-discovery/assets/experiments.jsonl.example), clipping lowers development error compared with the mean under heavy contamination. The median still wins, so the illustrative adoption rule rejects the candidate. The ledger reconstructs published demo results.

## What's included

| Path | Purpose |
|---|---|
| [SKILL.md](skills/heuristic-discovery/SKILL.md) | Discovery loop and decision rules |
| [references](skills/heuristic-discovery/references/) | Domain-independent experiment integrity and search strategies; optional FPGA and GPU implementation profiles |
| [Built-in examples](skills/heuristic-discovery/examples/domain-checks.md) | Optional illustrations of adapting evaluation contracts to different domains |
| [assets](skills/heuristic-discovery/assets/) | Task, ledger, research notes and report templates |
| [freeze.py](skills/heuristic-discovery/scripts/freeze.py) | Record and verify exact file hashes before evaluation |
| [check_run.py](skills/heuristic-discovery/scripts/check_run.py) | Check the [optional ledger format](skills/heuristic-discovery/references/experiment-integrity.md#checking-a-ledger) for inconsistent plans and outcomes |
| [check_portability.py](skills/heuristic-discovery/scripts/check_portability.py) | Verify a file manifest and optionally replay a trusted command in a temporary copy |
| [Skill evaluation pilot](docs/evaluating-the-skill.md) | Proposed paired comparison of agent workflows under equal budgets |
| [experiments](experiments/) | Community contributions, research reports and a [runnable demo](experiments/robust-location/) |

## Research case study: Robust homography estimation

The [homography case study](experiments/homography/) documents two actual research rounds, including disappointing results and a later cross-dataset improvement. On 112 HPatches sequences and 560 image pairs, the frozen adaptive estimator achieved **73.04% AUC@5**, compared with **69.05%** for the best locally evaluated PoseLib configuration and **68.79%** for SupeRANSAC. All used the same fixed RootSIFT correspondences. This is a local matched-input result, not a global leaderboard or end-to-end SOTA claim; the viewpoint subset and inference latency remain open challenges.

The candidate selects a simpler geometric model when the observations support it. The [task report](experiments/homography/REPORT.md) traces the change between rounds. The [second-round results](experiments/homography/round2/REPORT.md) give paired uncertainty, ablations and regressions for the HPatches comparison.

## Run the demonstration

Python 3.10+ is sufficient; no network or packages are required.

```bash
python experiments/robust-location/benchmark.py --split dev
python skills/heuristic-discovery/scripts/check_run.py skills/heuristic-discovery/assets/experiments.jsonl.example --final
python skills/heuristic-discovery/examples/switching.py
python skills/heuristic-discovery/scripts/check_run.py skills/heuristic-discovery/examples/claims.jsonl.example --final --evidence-root skills/heuristic-discovery
python -m unittest discover -s tests -v
```

The example illustrates the process on synthetic noisy scalar estimation, not a scientific advance. The demonstration's second seed split is public and **not** a secret test set. A genuine research project should isolate test data and labels from candidate selection; otherwise disclose that the split is public or exposed.

## Release principles

- Report the actual protocol, compute and input provenance; do not compare incomparable scores.
- Use development experiments to choose candidates, then freeze before independent evaluation.
- Keep negative results, per-scenario results, reproduced baselines and regression tests.
- Never silently weaken an evaluator, peek at a test split, leak future information or deploy hidden dependencies.
- Measure accuracy, generalization, latency, memory and artifact size as appropriate; no universal preference for neural or non-neural algorithms.

This initial repository is a workflow starter, not a universal optimizer or a SOTA claim. The [two-tone super-resolution estimation study](experiments/two-tone-super-resolution-estimation/REPORT.md) is available for review. Multi-object tracking remains a possible future experiment. No private datasets or third-party source imagery are distributed.

License: MIT.
