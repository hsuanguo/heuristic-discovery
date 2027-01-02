# Experiment integrity

For multiple decisions in one run, analytical claims or namespaced metrics,
use [separate claim records](claims.md). To check a shareable subset of
files and its archived evidence, see [clean-copy verification](portability.md).

## Split and freeze
- Separate fitting, development selection, and final evaluation by independent unit. For correlated samples, split by original sequence, subject, source match, device, scene, or relevant group rather than adjacent frames.
- Keep the final split/labels/seeds in an independent evaluator or with a reviewer. If the same agent can see them, label the test as exposed, not sealed. Do not infer independence from a different seed alone.
- The candidate may inspect development errors; never optimize based on held-out labels or scores. A previous final split becomes development data if it steers subsequent search.
- Lock evaluator, splits, dependency/checkpoint hashes, data preparation and candidate code. Run the baseline and candidate under the same protocol. Use the freeze helper with an explicit, complete relative file list; external assets need their own hashes. Code hashes do not enforce isolation.
- If the evaluator has a real bug, save the original evidence, document the correction independently of candidate rankings and rerun every candidate and baseline under the new version. Do not select only favorable results. Mark any final split used to diagnose or select the correction as exposed; use fresh independent evaluation or qualify the claim.
- Keep an algorithm's tunable parameters distinct from evaluation thresholds, exclusions and acceptance rules. Test sensitivity to replaceable design choices on development data; never redefine success based on observed candidate results. See [assumption audit](escaping-local-optima.md).

## Comparable measurement
- Record all training data and precomputed-cache provenance, box/feature definitions, missing-data rules, I/O boundary and permitted observations. Record sample count and failure modes. Match tuning/compute budgets or disclose differences.
- Use paired trials and report the distribution of paired differences, not only averages. Choose uncertainty estimates appropriate to independent units, e.g. sequence-level bootstrap for grouped observations.
- Before claiming SOTA, verify dataset split, scoring version, online/offline protocol, hardware and resource constraints, competing method versions, and whether the comparison uses official or local results.
- Use repeated seeds where variability matters. Do not claim a particular deployment footprint before accounting for external libraries, lookup tables, compressed weights, preprocessing, execution time, peak memory and hardware.
- Distinguish search/training costs (model tokens, simulation calls, evaluation time, fitting) from deployed inference costs.

## Negative controls and failure modes
- Test malformed and non-finite outputs, crashes and missing cases. Fail the run or apply the declared penalty. Compare expected and scored counts. Isolate mutable inputs and check whether reversing method order changes results.
- When outputs must be causal, vary unavailable future inputs while preserving the available prefix. Regenerate every upstream observation from the raw inputs; changing cached outputs alone does not establish causality. A deliberately noncausal control should fail.
- Test whether an apparent improvement shifts cost outside the declared metric or relies on excluded dependencies, privileged information, or evaluator artifacts.
- Challenge task-specific assumptions, initial conditions, and distribution shifts. Evidence from one environment does not establish performance in another without suitable evaluation.
- Any result from an unavailable dataset or unexecuted baseline remains an unverified proposal, even if mathematically plausible.

## Independent audit

For consequential claims, separate discovery from verification using a
[context-isolated audit](independent-audit.md). Test independence and reviewer
independence are distinct: a blind agent may replay exposed data, while a
sealed test may be executed by the discovering agent. Record both. Preserve
frozen protocols and raw results even when an independent rerun disagrees.

## Checking a ledger

The optional [JSONL example](../assets/experiments.jsonl.example) reconstructs
the public robust-location demo for illustration. Its prediction and adoption
rule are retrospective. It counts a case as active when clipping changes
the estimate relative to the ordinary mean. The two revision fields contain
SHA-256 digests of the example source files. Use a **new file** for real trials.

- Before execution, append one `planned` line with a unique trial ID, mechanism,
  prediction and falsifier, command, revisions and split. Include
  `hypothesis_scope` (`general`, `effect`, or `coverage`),
  a nonempty `seed_or_group_ids` list identifying the preselected cases
  (or a frozen panel identifier), and a `constraints` object with a nonempty
  `adoption` rule. Keep the original plan when the run fails. If the plan
  changes, create a new trial. Outcomes may repeat a plan field unchanged,
  but cannot add new plan fields or rewrite existing ones.
- Append one `completed` line under the same ID with named numeric metrics,
  `decision` (`accept`, `retain` as an alternative, or `reject`), a separate
  [hypothesis verdict](bottleneck-diagnosis.md#decide-what-the-evidence-supports),
  `reason`, evidence, cost and `next_experiment` (or why to stop).
  Use `failed` with `failure_or_limitation` for an aborted run. Start a new
  trial for a retry. The result inherits its plan.
- For conditional hypotheses, record both `opportunities` and
  `mechanism_activations` as counts of distinct eligible cases. Define the
  eligible cases before evaluation. Use scope `effect` for the downstream
  effect: zero activations require `not_exercised`. Use scope `coverage`
  when testing the trigger itself: 20 eligible cases and zero activations
  may **refute** a predicted positive firing rate (or support a predicted
  zero rate). Zero opportunities require `not_exercised` for either scope.
  Unknown counts must be omitted together, not represented as zero.
  A decisive coverage verdict requires measured counts. Use `general`
  for hypotheses without conditional exposure; omit the activation counts.
  Failed trials can record partial counts, but cannot establish a verdict.
  Counts describe exposure, not causation or adoption.

From the skill directory, run
`python scripts/check_run.py assets/experiments.jsonl.example --final`.
Omit `--final` to allow pending trials. This checks event order, plan
consistency, numeric metrics and verdict/count conflicts. It cannot prove
that the log was written before execution; preserve a versioned or externally
recorded plan when that matters. Verify evidence,
costs, split independence and file identities separately. Historical case
studies and custom ledgers may use other formats.

### Optional numeric gates

When a hard adoption condition can be expressed as a numeric floor or
ceiling, you can add `gates` to the plan's `constraints`. For example,
this trial requires both a quality lower bound and a memory limit.

```json
{
  "adoption": "Meet both limits and improve on the incumbent's latency.",
  "gates": [
    {"metric": "quality_lcb", "operator": ">=", "threshold": 0.90},
    {"metric": "peak_bytes", "operator": "<=", "threshold": 4096}
  ]
}
```

If present, `gates` is a nonempty list. Each entry names the exact key in
the completed event's `metrics`, a comparison (`>=`, `<=`, `>` or `<`) and
a numeric threshold. Record unrounded values in the agreed units. For a
confidence requirement, specify the method and coverage in the contract
and report the computed bound itself. A point estimate cannot fill in for
a missing `quality_lcb`.

The checker reports missed and missing gates and blocks `accept` for either.
You can still `retain` a useful experiment or `reject` it, independently of
the hypothesis verdict. Meeting every numeric gate leaves the rest of the
adoption rule to verify, including the latency improvement in this example.
The checker does not interpret prose, compute confidence bounds or certify
final feasibility. Plans without `gates` continue to work unchanged.
