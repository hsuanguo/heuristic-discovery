---
name: heuristic-discovery
description: Discover and evaluate algorithms, architectures, mathematical rules and heuristics under user constraints. Use for open-ended design, improving or simplifying a baseline, and proving or refuting algorithmic guarantees, feasibility limits and tradeoffs. Skip routine implementation of a prescribed method.
license: MIT
metadata:
  version: "0.7.1"
---
# Heuristic Discovery

Deliver an executable solution, a scoped mathematical result, or both, according to the user's goal. A counterexample or impossibility proof can settle a research question even when no candidate wins. Preserve requested engineering deliverables and report any unmet requirements. Experiments need authorized execution. The optional validation helpers use Python 3.10+.

## 1. Establish the contract

Use one task directory in the user's workspace. Community submissions go in `experiments/<short-name>/` with `src/` for new code and `results/` for measurements. Keep the installed skill and templates unchanged. Record human and agent contributions, assumptions and the observations that changed the search.

Before the first comparison, write `CONTRACT.md` from [task.md](assets/task.md). State the deliverable, observation and action API, timing, allowed methods and data, hard constraints, objectives, budget, adoption and stopping rules. Fix units, aggregation, tolerances, uncertainty and failure handling. Keep separate claims for distinct assumptions or delivery times. Infer reversible defaults and mark consequential defaults as assumptions. Ask only about constraints that materially affect the task or authorized cost.

For multiple objectives use agreed priorities, a scalar rule or a Pareto comparison. Preserve all hard constraints. Never invent weights. A simpler or more robust feasible rule can better serve the user than a leaderboard winner. Define the deployment boundary including code, fitted parameters, tables, assets, dependencies and exclusions. Separate discovery costs from use. Code-only, compact, online and continual constraints can be combined.

## 2. Test feasibility early when it matters

For guarantees, lower bounds, ambiguity, conflicting requirements or an unexplained limit that could change the search, read [theory discovery](references/theory-discovery.md). Ask this **before spending the search budget** and revisit after informative failures. Keep routine engineering work focused on the requested implementation.

- Write the claim with quantifiers. Which worlds look identical at the decision time? Could one action work in all of them? Seek a small counterexample or a [performance bound](references/performance-bounds.md).
- Challenge the result. Match a lower bound with a feasible construction under the same assumptions before claiming optimality. Price extra information or delay. A different assumption starts a separate claim.
- Save the proof, witness or precise gap in the report or a linked [theory note](assets/theory.md). Distinguish proved, refuted and open statements from measured performance and novelty. A failed search leaves feasibility open.

For a purely mathematical task, proceed with proof and adversarial checks, then report. A small executable witness or proof check can be documented with the argument and its command. It needs no experiment ledger. Omit inapplicable deployment, benchmark and holdout steps. In mixed work let the theory guide the next implementation or test. Keep both outcomes visible.

## 3. Search over structures

Identify the strongest relevant methods from primary sources within the permitted scope. Respect requests to skip external research or use only supplied comparators. Disclose resulting gaps. Match inputs, timing, quality constraints and budgets. Run the strongest feasible comparator and a simple engineering alternative when useful. Record versions, checkpoints, seeds, commands and environment. Keep the planned comparator and the strongest result actually observed. Explain missing comparisons.

Freeze evaluator and protocol before comparisons. Protect independent data and labels from selection. For split design, negative controls and logging read [experiment integrity](references/experiment-integrity.md). The [domain examples](examples/domain-checks.md) illustrate choices without imposing defaults.

Before an expensive search, [audit consequential assumptions](references/escaping-local-optima.md): identify inherited thresholds, representations, preprocessing and model assumptions, their rationale and whether they are requirements or replaceable choices. Prioritize inexpensive discriminating checks; do not relax the evaluation contract.

When hardware implementation is an objective, read [FPGA optimization](references/fpga-optimization.md) or [GPU optimization](references/gpu-optimization.md) for the target. Explore algorithm, representation and architecture together when allowed. Include fixed-point precision on applicable FPGA tasks. Verify correctness before accepting speed or cost gains.

[Diagnose the bottleneck](references/bottleneck-diagnosis.md) on development failures. Estimate how much it can move the final metric. Try structurally distinct hypotheses and controlled ablations. Look for invariants, priors and sufficient statistics. Numerical, symbolic, state-based, search, learned and hybrid methods are options under the contract. See [search strategies](references/search-strategies.md) when useful.

## 4. Close the learning loop

Repeat within the agreed budget.

1. Inspect prior results, failures and regime differences. Predict an observable effect, tradeoff and falsifier.
2. Keep the evaluator and comparators intact. Before execution record the plan, adoption rule and scope. Use an [ordinary ledger](assets/experiments.jsonl.example) for one hypothesis. When a run supports several decisions, [record one result per claim](references/claims.md), including negative and unresolved outcomes.
3. Evaluate with matched inputs and budgets. Keep method, window, unit and denominator attached to each measurement. [Reject colliding fields before merging](references/claims.md#protect-metrics-before-merging). Preserve commands, revisions, costs, raw evidence and failed runs.
4. Judge the hypothesis separately from adoption. Record exposure and observed effects. Apply each claim's own criteria. Retain meaningful non-dominated feasible alternatives, keep uncertain comparisons open and identify infeasible diagnostics. Append the result and next discriminating test. Preserve real failures as regressions.

Maintain a simple tested incumbent when available. Try [simplification](references/algorithm-simplification.md) when it could improve the user's objectives. Revisit the [assumption audit](references/escaping-local-optima.md) after informative failures, repeated plateaus or unexplained wins. Separate design failure from setup or measurement failure; record the evidence and the next discriminating test, not just the failed score. Revisit feasibility. For multi-round searches keep task-local [research notes](assets/knowledge.md) with trial IDs, scope, limits, open questions and split exposure history. Stop at the agreed budget or target, a persistent stall or a real blocker. Never extend costly runs or publish results without authorization.

## 5. Challenge the result and its reproducibility

For an empirical recommendation, lock the candidate set, rule and evaluator before testing on untouched data or fresh independent trials. Recheck all constraints, per-regime performance, distribution shifts, ablations and negative controls. For online work vary unavailable future raw inputs through the full pipeline and verify that committed outputs stay unchanged. If a final result guides selection or revision, mark it as exposed and obtain a fresh test or disclose the gap.

For a mathematical claim, check the proof against the exact information model, edge cases and the strongest plausible counterargument. Link runnable witnesses when useful. Distinguish a theorem from its implementation and a finite check from a general proof.

For a reproducible handoff, [verify a clean copy](references/portability.md) with the files actually being shared. Preserve exact frozen bytes and failure archives. Record missing dependencies and any checks that could not run. A hash checks file identity. An internal replay cannot establish independence or third-party reproduction.

## 6. Independently audit consequential claims

Reserve an audit budget in the contract for claims of a breakthrough, SOTA, a proven optimum, or deployment readiness. Before endorsing such a claim, run an independent audit in a fresh, context-isolated subagent if supported, or a separate session or reviewer. For exploratory work, make the audit optional in proportion to its cost and risk. Do not claim independence merely because the discovering agent reran a command.

Read [independent audit](references/independent-audit.md) for the two-stage handoff. Freeze the candidate, evaluator, protocol and selection; give the reviewer only the task contract, necessary executable artifacts and authorized data, without the discovery conversation, expected scores or persuasive conclusions. Have the reviewer commit their initial measurements and findings before revealing the original report for reconciliation. Use a separate workspace; keep frozen evidence read-only. A different model is optional, not a substitute for context and data isolation.

Require the auditor to independently reproduce the relevant claims, challenge baselines, leakage, correctness, assumptions and constraints, and record verified scope, discrepancies and limitations. Save the audit record (such as `AUDIT.md`) and link it from the task report. The discovery agent cannot silently override an adverse or incomplete audit. Correct and freeze a new revision, then seek an independent recheck; if new findings influence selection, use a fresh holdout. Record any unavailable reviewer, execution or budget as blocked or not run and qualify the claim instead of inventing an audit. An internal isolated agent audit is not third-party reproduction.

## 7. Automatically produce the task report

For every discovery task, automatically produce **one report in two formats** before the final response. By default, write `REPORT.md` in the task directory and generate `REPORT.pdf` from that editable source. Include negative, open and blocked results. Honor explicit format choices. If the user only wants a PDF, deliver that file alone and preserve existing sources and evidence. Publication requires separate authorization.

1. Follow the [report template](assets/report.md) and [comparison guide](references/reporting.md). Use a descriptive academic title. On the first screen and the first PDF page state the problem, specific contribution, strongest comparable prior method, matched difference with units, main disadvantage and scope. For theory compare the exact statements and assumptions. Show any stronger rival up front.
2. Keep all twelve sections. For private work, localize headings for the audience. For this repository’s community submissions, use the twelve English headings and English reader-facing text, figures and reproduction guides; preserve indispensable frozen inputs verbatim with English companions. Move process notes behind the technical findings. Justify each claim's scope, evidence, verdict and limits. Report independent audit status and scope separately from the evidence level. Separate adoption from mechanism, original comparisons from retrospective analyses, and locally measured results from published ones. Never invent numbers, prior plans, citations or collaborators.
3. **Automatically generate charts from recorded data** whenever comparable measurements exist, including negative results. Plot the main comparison and important tradeoffs or ablations. Prefer vector SVG for plots and PNG where appropriate. Embed task-local `figures/` files in `REPORT.md` beside the findings using relative paths, meaningful alt text and captions. Label units, scale, split, sample counts and the direction of improvement. Show uncertainty when supported. Explain missing comparisons.
4. Link executable code, results and exact reproduction steps. Save plotting code and record commands, inputs and dependencies to rebuild the figures and PDF without repeating the search. For multiple rounds, update the same report, preserve and link the original records and disclose changes to protocol or test exposure.
5. Follow [PDF export and verification](references/pdf-reports.md). Render the final source, compare both editions against the evidence and inspect every page, especially equations, code, figures and tables. Regenerate after changes. If export is blocked, deliver the verified Markdown with the specific blocker. If writing is unavailable, provide the Markdown inline and explain why.
6. For community submissions, write `REPRODUCTION.md` with commands and expected outputs and a short `README.md` with the same evidence level. Link the PDF first, followed by the Markdown, contract and guide. Include both report links and the level in the community index. Check all links and omit unavailable formats.
7. In the final response, link the verified deliverables, lead with the PDF when available and summarize the decision, key result and strongest limitation. Identify any checks that could not run.
