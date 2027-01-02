# Method or result, task and defining condition

**Evidence level** — Choose the main claim's [evidence level](../references/reporting.md#evidence-levels)

**Independent audit** — Record the verdict (pass, qualified, fail, blocked or not run), scope and reviewer independence separately from the evidence level.

## Abstract

Replace the prompts with your findings. Keep all twelve sections and use the
same technical content in both editions. See [first-page examples](../references/reporting.md#example-openings)
and [PDF verification](../references/pdf-reports.md).

Write one short paragraph in the language of the audience. Name the
problem and constraint, the proposed method or result, the mechanism
that differs from the closest prior work, and the principal quantitative
comparison. Give a practical disadvantage or failure condition and state
when the incumbent remains preferable.

For measured results include a compact comparison under the abstract.
Use the same units, denominator, direction, inputs and reference across
rows. Replace the illustrative rows with actual methods. Name the split
and independent sample count, and label any post hoc comparison.

| Method | Primary outcome and uncertainty | Difference vs common reference | Main constraint or cost |
|---|---:|---:|---|
| Strongest matched alternative | | | |
| Proposed method | | | |

For theory compare the closest theorem or construction, its assumptions,
the new guarantee or counterexample and the price of the change.
When a comparison is unavailable, state exactly what remains unknown.

## Problem

Link the contract. Define inputs, outputs, allowed information, hard constraints, objectives, tolerances, budget and the rule for choosing among tradeoffs.

## Related Work

Cite primary sources for the closest and strongest existing methods. State
why each comparator qualifies, its strengths and what the proposed work
adds or gives up. Explain any material exclusions. Identify published
numbers and local reruns separately.

## Method

Describe the chosen algorithm with equations or pseudocode where useful. Link the implementation. Specify representation, training and inference, dependencies and what runs at deployment.

## Experimental Setup

Identify data sources, preprocessing, independent units, splits, selection history, seeds, metric direction and aggregation. Record frozen revisions, baseline settings, cost limits, failure handling, negative controls and any deviations.

## Results

For more than one claim give a row or short paragraph per ID.
Include assumptions, timing, criterion, observed value or proof location,
verdict, limits and any adoption decision. Report mixed outcomes separately.
For a minimum or optimum, identify both the bound and its attaining rule
under the same conditions. Label any remaining gap.

Embed the main comparison from `figures/` here with descriptive alt text.
Use a caption to explain the result, the evaluation split and the sample
unit. Label scales, units and which direction is better. Keep exact values
in a table or linked data. If a comparison could not be plotted, say why.

Compare matched measurements with units, sample counts, paired differences, appropriate uncertainty and breakdowns by regime. Identify preselected and best observed comparators. Cite raw outputs. Report each constraint, regressions and observed tradeoffs including any measured non-dominated set. Separate search costs from inference time, memory, code, parameters, assets and other deployment resources. State measurement boundaries and exclusions.

## Ablation Study

Compare variants that isolate the proposed mechanism. Give opportunities and activations when relevant, predicted and observed effects, competing explanations and untested components.
Include a figure when aggregate scores hide differences between regimes.

## Limitations

Identify exposure, uncertainty, weak controls, failed cases, unmeasured constraints and where the result may not transfer.

## Discovery Process

Trace the hypotheses and decisions to trial IDs or records. Include failed
branches, consequential assumptions challenged or retained, the evidence behind
failure diagnoses and changes of direction, and the stop reason. Distinguish retrospective
interpretations from plans recorded before a run.

## Human–AI Collaboration

Give a brief contribution statement covering framing, implementation,
analysis and validation. Identify people and tools when known. Omit chat
history and internal deliberations.

## Reproducibility

Identify the clean-copy checks, exact files, commands, expected output
and deviations. Mark exposed data, prior corrections, any omitted external
assets and the checks that depend on them.

Give exact setup, fit, evaluation and verification commands here or link the reproduction guide. Include versions, hardware, seeds, artifact identities and expected outputs. Distinguish what was rerun, by whom, and what remains unverified.
Link the plotting code and measurements. Record how to regenerate the figures and PDF from saved results, including renderer versions and any required fonts. Document any step that could not run.

Link the independent audit record, if performed. Identify the frozen revision,
reviewer/context and workspace separation, information disclosed before and
after initial findings, rerun scope, exact comparisons, tolerances,
discrepancies and follow-up verdicts. State why an audit was blocked, not run,
or only qualified; never imply third-party verification from an internal
agent review.

## Conclusion

For theory state what was proved, refuted or left open and what the result
changes for a design. State any additional information the proposed rule needs.

State whether to adopt, retain alternatives, reject or defer under the contract, including when no feasible candidate exists. Explain the recommended operating point, judge the hypothesis separately and name the next discriminating test.
