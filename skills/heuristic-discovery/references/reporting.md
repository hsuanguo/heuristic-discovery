# Writing a comparative research report

A reader should be able to decide whether to use the result from the title,
abstract and first comparison. Write the technical content first. Put the
trial history, attribution, navigation links and reproduction details later.

## Identify the strongest comparison before running the study

Use primary papers, reference implementations, benchmarks or a documented
incumbent to identify relevant alternatives. Record the source, version,
settings and why each is competitive under the user's objective. If access
is limited, describe the gap. When methods trade objectives, compare the
best feasible alternatives at the relevant operating points.

Distinguish three roles. They can coincide.

- **Strongest known alternative** for the same problem. If inputs, latency,
  loss, calibration, implementation budget or permitted training differ,
  describe the difference and avoid a numerical ranking across protocols.
- **Preselected comparator** used in the decision rule. Keep it visible
  even if another method later wins.
- **Best observed alternative** on matched inputs, including simple policies
  such as retaining an estimate. If selected after inspecting results, label
  the comparison descriptive. An interval for a selected comparison can
  understate uncertainty. Disclose the search and any selection adjustment.

Use “best among the methods tested under [conditions]” when that is all
the evidence covers. A global ranking requires defensible coverage of
current competitors and a common protocol. Do not assign a paper a zero
score for an unavailable implementation.

## Write the first screen

- **Title.** Name the method or result, task and defining condition. Prefer
  a declarative technical title over a rhetorical question or a project name.
- **Abstract.** Explain what was missing, what the work specifically adds
  and how it changes a decision. Define the observable outcome and time
  horizon. Avoid slogans, dialogue, priority language and unqualified
  adjectives. Use a concise, impersonal research style in the reader's language.
- **First comparison.** Give both absolute values and a signed, matched
  difference in named units where available. State sample count, comparison
  direction and uncertainty. Put the strongest competitor, the proposed rule
  and the limiting cost or failure in view. Move secondary rows to Results.
  Do not make the reader follow a link for the main finding.
- **Boundary.** State when the alternative wins, the missing evidence and
  which additional assumptions, resources or risks the proposed rule incurs.

For a theoretical contribution compare the nearest established statement,
the revised hypotheses and quantifiers, conclusion, attainable value and
remaining gap. If a prior theorem already yields the result by substitution,
credit it and describe the narrower application. A counterexample should
identify the exact implication it refutes.

## Reconcile the numbers

Choose one reference per comparison. For positive squared error or power $L$ and common
baseline $B$, compute a system's gain as $10\log_{10}(L_B/L_A)$, then
average across systems if that is the contract. To compare $A$ and $C$,
recompute $10\log_{10}(L_C/L_A)$ on those same systems. Pair before
resampling and rounding. A zero gain for a wrapper over $C$ says nothing
about $C$ versus $B$. Never rank percentages or dB scores against different
references without recovering the underlying values.

For protected predictions, compare final error, any prefix violation and
the guarantee actually required. Quantify the size, duration and tolerance
of any excess. Compare with
an alternative that satisfies the same constraint, even a simple derived
rule. A count of zero in a sample cannot certify a universal guarantee.
Compare resource measurements on the same boundary. State when a timing
excludes calibration, a base learner or I/O.

## Example openings

The first example uses public development results from the
[clipping demonstration](../assets/experiments.jsonl.example). It names
the stronger competitor even though the candidate improved on its parent.

```markdown
# Clipping for scalar location estimation under 20% contamination

**Evidence level** — Evaluated

## Abstract

We evaluated a mean estimator that clips observations around the sample
median. On 300 paired public development trials of 41 observations each,
clipping reduced mean squared error (MSE) relative to the arithmetic mean.
The median alone achieved lower MSE, so the candidate failed the adoption
criterion. These trials do not establish performance on independent data.

| Estimator | MSE ↓ | Clipped mean minus estimator (paired standard error) |
|---|---:|---:|
| Median | 0.06043 | +0.08406 (0.01225) |
| Clipped mean | 0.14450 | Reference |
| Arithmetic mean | 0.95499 | −0.81050 (0.06793) |
```

For an analytical study use the strongest competing statement or
construction. This opening summarizes the [switching example](../examples/switching.md).

> **Message complexity of guaranteed correction under bounded switching**
>
> With at most $K$ changes on $K+2$ alternating samples, observing an
> error lower bound leaves some signals with no common improving edit.
> An encoder that sees the clean signal can guarantee a squared-error
> reduction of $1/2$ by identifying a constant pair. Exactly $K+1$
> messages are necessary for any deterministic strict guarantee in this
> model. With shared randomness a single bit suffices for positive
> expected savings, but some draws leave the prediction unchanged.
> The encoder's access to the clean response is essential to the construction.

## Evidence levels

| Evidence level | What the record supports |
|---|---|
| Analytical | A scoped mathematical claim settled by a checkable proof, disproof or exact exhaustive argument over an explicitly finite domain. This is a separate kind of evidence, independent of experimental maturity. |
| Exploratory | A proposal, pilot or incomplete comparison. Say exactly what ran and what blocked further evaluation. |
| Evaluated | The candidate and a baseline were measured under a documented, comparable protocol. Development or exposed results qualify at this level. |
| Independently Tested | After locking the candidate, evaluator and decision rule, the team tested on separate data or trials that did not guide selection. Document the independent units and exposure history. |
| Reproduced | An independent person or team reran the comparison and confirmed the stated finding within a declared tolerance. Cite their record, scope and discrepancies. Retain the original evaluation level. |

Classify the main finding, including a negative one. Qualify other claims
separately. A public dataset requires an explicit account of access and
possible overlap. A different seed or file hash alone cannot establish
independence. An internal rerun does not qualify as third-party reproduction.
Report any verified official evaluation separately.

Record the [independent audit](independent-audit.md) verdict, scope and
reviewer independence separately from the evidence label. An internal
context-isolated review does not establish external reproduction. Endorse
consequential claims only for the scope that passed the audit.

For a mixed study choose the label for the primary question. Give every
other claim its own scope and evidence. A proof of a bound cannot validate
a particular implementation. Use **Exploratory** for an open conjecture
and identify the exact gap. Testing more examples alone cannot earn the
Analytical label.

For a theory-led report, use the [template](../assets/report.md) headings.
Use **Method** for the
argument, **Experimental Setup** for the information model and scope of
any checks, **Results** for the theorem or counterexample, and **Ablation
Study** to challenge an assumption or explain why that step is inapplicable.
In **Reproducibility** show how to re-derive the key step or check the
witness. Omit invented baselines, samples and plots. A proof may stand alone.

## Final read

Hide everything below the first screen or first PDF page. Can a new reader
name the contribution, strongest alternative, difference and deciding
drawback? Check all four against the data, including signs, losses, ties
and missing comparisons. Compare the abstract, tables, figures and final
recommendation. Inspect the rendered PDF and ensure the first comparison
fits without shrinking text to an unreadable size.
