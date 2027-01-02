# Audit assumptions and reconsider the search space

Use a lightweight assumption audit before an expensive or materially
constrained search, after informative failures or repeated plateaus, and
before endorsing a consequential result. For a small exploratory task, a
few lines in the contract or research notes are enough. Respect the stopping
rule and remaining budget.

## Separate requirements from inherited choices

Identify the assumptions most likely to determine the outcome. Trace each
one to the user, the evaluation protocol, a physical or mathematical limit,
a source or a previous implementation. Distinguish:

- **Hard requirements:** the requested safety, correctness, quality,
  information, timing and resource constraints. Preserve them.
- **Evaluation choices:** metrics, data selection, preprocessing within the
  evaluator, thresholds for acceptance, missing-case rules and scoring.
  Freeze these for the comparison. A flaw requires an explicit correction
  and matched reruns, not silent tuning against the evaluator.
- **World assumptions:** noise, distributions, operating regimes, independence,
  input availability or a mathematical premise. Test plausibility or
  sensitivity where possible. A change of premise defines a separate claim.
- **Replaceable design choices:** algorithm thresholds, window sizes,
  feature representations, stages, initializations, numerical approximations
  or architecture choices. Their current use does not establish necessity.

For a consequential assumption record its origin or rationale (including
unknown or inherited), expected impact, status (fixed, testable, or
replaceable), and the evidence or affordable test that could change it.
Keep this in the contract or research notes and link trial IDs; no separate
mandatory artifact is needed. Prioritize uncertain, high-impact assumptions.

## Learn from failures

1. **Localize the failure.** Preserve the failed run, its setup and observed
   regime. Is it a candidate mechanism failure, a violated world assumption,
   a data or implementation problem, or an evaluator defect? If evidence is
   inconclusive, retain competing explanations. Do not call all negative
   outcomes crashes, and do not omit crashes from the declared denominator.
2. **Challenge one consequential choice.** Remove a stage, vary an inherited
   threshold or window, change the state, solve a different mathematical
   formulation or try a simpler model. State a prediction and falsifier
   before the run. Distinguish a parameter sensitivity probe from a new
   structural hypothesis.
3. **Choose a discriminating test.** Compare the incumbent and the smallest
   viable alternative on paired development cases, including cases where
   the incumbent works. Match resources and change no evaluation rules.
   If studying a changed world assumption, record a separate scoped claim;
   do not substitute that evidence for the original target. A targeted probe
   can justify a larger trial, never a generalization claim.
4. **Keep the learning.** Record which assumption survived within the tested
   scope, failed or remains unresolved, with trial IDs and the next decision.
   Return to the incumbent if needed. Reopen a rejected branch only when
   evidence, conditions or the mechanism change. Mark any retrospective
   explanation as such.

For example, if every candidate fits the same high-dimensional model,
improving the sampler may leave errors on simple cases unchanged. Compare
against a lower-dimensional fit selected from available observations. Check
both simple and complex cases without giving their regime labels to the solver.
If a detector uses an inherited threshold, test whether changing the
**algorithm's threshold** reduces a documented failure on development data.
Do not change the **evaluation's matching or acceptance threshold** to make
the result pass.

If a suspected evaluator defect is confirmed, preserve the original results,
document the correction independently of candidate rankings, version the
protocol and rerun the relevant comparisons under the corrected common protocol.
If final-test evidence informed the change, mark it exposed and obtain fresh
independent evaluation or qualify the claim. See [experiment integrity](experiment-integrity.md).

If no affordable experiment would change the decision, stop and document
the remaining uncertainty.
