# Research contract

Keep the fields relevant to the request. For a mathematical question define
the statement and its disproof conditions before trying to settle it. For
measured comparisons freeze the applicable protocol before execution.

## Scope and claims

- Deliverable and primary question. Name the algorithm, theory or both.
- Claim IDs. Give each assumption set, permitted information, decision time, comparator and success criterion its own scope. State which decisions a single run can support.
- For theory, state quantifiers, allowed rules, adversary and randomness, disputed implication, possible witness, and what a matching construction would cost. See [theory notes](theory.md).
- Initial feasibility check. Could indistinguishable inputs, resource limits or conflicting objectives change the search? Which short test or bound would resolve it?
- Task directory and report formats (default `REPORT.md` source and `REPORT.pdf` reading copy). Record any user preference, size budget or font requirement.
- Contributors, AI tools and responsibility for decisions and validation
- Budget, stopping rule and authorization to share. Local work only unless authorized.

## Empirical and implementation details when applicable

- Discovery mode (open / code-only / compact / strict online / continual):
- Input and output API, available information and timing
- Strongest relevant published or deployed alternative, planned comparator and feasible controls. Include versions, sources, selection rule and any differences in information, cost or objective.
- Consequential assumptions and inherited design choices: origin/rationale, fixed requirement vs evaluation rule vs world assumption vs replaceable design choice, expected impact, evidence or planned development check. See [assumption audit](../references/escaping-local-optima.md).
- Data/simulator provenance and preprocessing:
- Fit/development/independent evaluation isolation and independent units:
- Hard feasibility constraints and thresholds (quality, correctness, robustness, deployment limits; required regimes):
- Optimization objective(s), units, direction and aggregation (SOTA only when requested or justified):
- Multi-objective decision rule, if applicable (priorities, explicit weights or measured Pareto set); comparison tolerances and uncertainty:
- Acceptance criteria, feasibility checks, failure handling and baseline comparison rule:
- Initial failure regime and observable that would change the search direction:
- Allowed algorithm classes, dependencies and training:
- Metric definitions by claim. Include source, time window, units, direction, independent unit, denominator, aggregation, missing cases and any confidence limits. Define the expected keys before merging records.
- Deployment measurement boundary (code, parameters, assets, dependencies, memory, latency, energy or hardware resources as applicable):
- Target implementation (if applicable): hardware, toolchain, numeric/interface constraints, performance measurement boundary and verification stages:
- Numeric implementation (if applicable): required arithmetic semantics, permitted representations and precision search, range/overflow rules, trusted reference and error bounds:
- Reproduction command, hardware and seeds:
- Evaluator version and hash, candidate freeze and independent reviewer if applicable
- For consequential claims, specify the audit scope, authorized reviewer, context and workspace isolation, blind handoff, budget, tolerances and verdict rule.
- Document authorization for publication or submission. Default to no external release.

## Verification

- Evidence for each claim, preserved failures, relative paths and required external inputs
- Fastest useful check from an exported copy, expected output, toolchain and comparison tolerance
