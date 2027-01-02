# Independent audit

An audit is an independent attempt to falsify or reproduce a frozen claim,
not a second agent asked to agree with a report. It reduces confirmation
bias; it cannot establish that bias, correlated model errors or hidden
information leakage are absent.

## When and who

- Require an audit before endorsing a breakthrough, SOTA, a proven optimum,
  or deployment readiness. Reserve budget and scope up front. It is optional
  for ordinary exploratory iterations and other low-stakes findings.
- Prefer a fresh subagent with no inherited discovery conversation, private
  memory or previous conclusions. Give it a separate workspace and a
  read-only, allowlisted export of the frozen inputs; permit writes only to its own outputs. Do not give the reviewer the full discovery repository, Git history, shared memory, report directory or unscoped file/search access that could reveal prior results.
  If a framework cannot provide such isolation, use a new session or human
  reviewer and disclose what isolation was actually achieved. If none is
  available, label the audit not run or blocked; do not manufacture a
  second identity. A different model or provider is neither required nor
  sufficient for independence.
- The auditor uses only authorized data and tools, within the declared
  budget. No publication, secret transfer, or modification of the original
  experiment is implicit in this workflow. Never reveal sealed test labels
  to a discovery agent merely to perform an audit.

## Two-stage handoff

1. **Freeze.** Record the contract, candidate(s), baseline/evaluator,
   selection rule, required dependencies and exact artifact identities.
   Agree on the audit scope, success thresholds/tolerances, permitted
   inputs and cost limits before running.
2. **Blind review.** Provide a minimal packet: the contract, frozen
   implementations, data-access instructions, frozen evaluation commands,
   manifests, and the neutral question to verify. Omit discovery transcripts,
   accepted hypotheses, expected measurements, leaderboard claims, prior
   verdicts, and report summaries. Do not include a target answer where the
   contract does not itself require it. If code or necessary inputs expose
   outcomes, document that exposure. Instruct the auditor to measure and
   investigate without trying to reproduce a particular expected number.
3. **Commit initial evidence.** In its own workspace, the auditor records
   commands, artifact identities, environment, observed raw results,
   failures, and its initial assessment before seeing the original claimed
   numbers. If a replay script automatically compares against archived answers, run its evaluator alone first and compare that saved receipt after the reveal. Where a claim is mathematical, construct an independent check,
   proof attempt or counterexample rather than rerunning only the author's
   verification script.
4. **Reveal and reconcile.** Reveal the original report and raw results,
   compare like with like, and explain discrepancies. Never discard the
   first-pass findings. Keep the original frozen evidence unchanged. Do not
   loosen a comparison tolerance after a disagreement merely to make the
   audit pass. Platform differences that alter branch/decision counts are
   not simply rounding noise; report materially changed or unverified cases.

## Minimum checks, adapted to the claim

- Verify manifest and source identities, and that evaluation actually runs the
  frozen implementation on the declared inputs instead of replaying stored
  metrics. Check that every eligible record, including failures, is counted.
- Check evaluation independence, split exposure, future leakage, tuning
  budget and baseline strength/semantics. Reproduce relevant baselines on
  comparable inputs and constraints. A published score alone is not a local
  matched baseline.
- Independently recompute the claimed measurements and uncertainty; compare
  categorical results, counts, gates and relevant floating-point errors with
  predeclared comparison rules. Challenge with valid negative controls and
  task-specific counterexamples (including boundary cases).
- For hardware or engineering conclusions, include the relevant target
  correctness, arithmetic/overflow and resource measurements; distinguish
  simulation, synthesis and measured deployment.
- Independently check consequential assumed defaults (such as algorithm thresholds,
  data exclusions and noise models), their provenance and claim scope. Distinguish
  replaceable choices from frozen scoring and hard constraints. Examine failed and
  excluded runs after the blind measurements; flag unsupported diagnoses and
  post-hoc changes to the evaluation or acceptance rules.
- Look for unsupported novelty/optimality claims and unmeasured costs. Verify
  proofs' assumptions and domain rather than extrapolating a restricted
  optimum.

## Record and act

Record an audit artifact (e.g. `AUDIT.md`) with:

- Reviewer identity or role, model/version if known, actual isolation and
  shared artifacts, frozen revision and scope, prior exposure, and budget.
- Initial blind commands, measurements and findings; evidence paths, hashes,
  environment, baselines, and what could not be exercised.
- Post-reveal comparisons, deviations from protocol, discrepancies, observed
  counterexamples, and recommended corrections.
- A verdict **per claim**: `pass` for the verified scope; `qualified` for a
  narrower supported claim; `fail` for contradicted or materially unmet
  criteria; `blocked` / `not run` if evidence or resources are unavailable.

Return defects to the discovery agent. Preserve both records; if the candidate,
evaluator, contract or selection changes, freeze the new revision and request
an independent recheck. If held-out results informed the change, obtain fresh
independent evaluation rather than reusing them as confirmation. Do not loop
indefinitely: stop at the agreed budget or when the reviewer cannot proceed.
A qualified or failed audit can still be a valuable reported discovery; do not
present a broader claim as verified.

Review independence, held-out evaluation independence, and third-party
reproduction are different. The audit status and scope are separate from the
report's [evidence level](../assets/report.md). An internal agent audit, even
in a clean environment, does not by itself establish external replication.
