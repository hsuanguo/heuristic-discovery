# One run, several claims

Use one result per question when assumptions, scope, comparator, promised
property or decision rule differ. A useful conditional method can coexist
with a rejected general claim. A theorem can be true while an implementation
fails its budget. Avoid collapsing such outcomes into a trial-wide vote.
For a single empirical decision the [original ledger](experiment-integrity.md#checking-a-ledger)
continues to work unchanged.

## Record and check

The optional [worked ledger](../examples/claims.jsonl.example) reconstructs
a one-bit design exercise from the [switching example](../examples/switching.md).
Its thresholds are illustrative. From the installed skill directory run

```sh
python examples/switching.py
python scripts/check_run.py examples/claims.jsonl.example --final --evidence-root .
```

Expect one closed trial, two engineering decisions (reject the broad
one-bit claim, accept it at one switch) and two mathematical verdicts
(refuted implication, proved message bound).

Use a fresh file. Keep one `planned` and one `completed` or `failed` JSON
line per `trial_id`. A trial plan contains a `claims` object keyed by
stable IDs. A completed record contains `claim_results` with exactly the
same IDs. Put no aggregate decision or metrics at the top. Shared cost
and evidence can be recorded once. Log an unplanned finding separately
with its actual timing and exposure history. Never backdate a plan.

**Plan.** Each claim supplies `kind`, `hypothesis`, `assumptions` and
`falsifier`. The latter describes what would contradict the claim. Include
the quantifiers and information model in the first two text fields.

- For `empirical` claims also supply `hypothesis_scope`, `mechanism`,
  `predicted_observable` and `constraints` as in the original ledger.
  The trial supplies the shared `split`, `seed_or_group_ids`, `command`,
  `candidate_revision` and `evaluator_revision`. Identify any narrower
  subsets in the assumptions. Use separate trials for different protocols.
- A `theory` claim needs no artificial data split, seed, cost or comparator.
  To use finite exhaustion, define `finite_domain` in the plan.

**Result.** Each ID supplies an `evidence` list of paths. The optional
`--evidence-root` checks listed files under that directory. Without it
the checker inspects the records only.

- An empirical result uses the original fields, including `decision`,
  `hypothesis_verdict`, `metrics`, `reason`, `next_experiment` and exposure
  counts where applicable. In grouped records a decisive effect or
  coverage verdict requires both counts. Gates see only that claim's metrics. Check
  one matched candidate against all of its constraints.
- A theory result gives `verdict`, `basis` and `reason`. Allowed pairs are
  `proved` or `refuted` by `proof`, `refuted` by `counterexample`, and either
  conclusion by `exhaustion` with an explicit `coverage` argument about the
  planned finite domain. Use `open` with `partial`, `failure_or_limitation`
  and `next_experiment` for an unresolved gap. The checker cannot verify
  deductions, enumeration coverage or novelty.
- If only one check crashes, return `status` set to `failed` for that ID,
  `failure_or_limitation` and `evidence`. A failed claim carries no verdict.
  A failed empirical claim may retain partial metrics and measured counts.
  If the whole run aborts, close the trial as `failed` with a reason in
  `failure_or_limitation` and no claim results. Keep the original plan.
  Retry under a fresh trial ID.

## Protect metrics before merging

The checker rejects duplicate JSON keys. An earlier `dict.update` can
silently erase an entire estimate **before serialization**. At the
point where results meet, pass separate mappings or raw key-value pairs
to `collect_metrics` from [check_run.py](../scripts/check_run.py). For
example, with the scripts directory on the import path,

```python
from check_run import collect_metrics

definitions = {
    "window.bound": "RMS lower bound over all scored rows in this window",
    "prefix.bound": "RMS lower bound from startup through the current row",
}
metrics = collect_metrics(
    ("window", [("bound", 0.04)]),
    ("prefix", {"bound": 0.07}),
    expected=definitions,
)
```

Each source and field is one component without dots. Duplicate qualified
names, booleans and nonfinite measurements fail. Raw pairs allow duplicate
detection before the source itself becomes a dictionary. Pass a claim's
expected set to catch missing and surplus fields.

Optionally include `metric_definitions` inside any empirical `constraints`.
Map exact keys to nonempty descriptions of source, unit, time window,
denominator and aggregation. When present, all gate names must be defined
and completed metrics must match those names exactly. Failed trials can
keep a subset. Use `>` or `<` for strict thresholds and `>=` or `<=` for
inclusive ones. Compare unrounded limits when uncertainty is part of the
contract. A schema cannot establish that a value came from the right
window. Recompute the important scores from disaggregated records and
check paired inputs, counts and units.

If a collision already occurred, preserve the faulty artifact. Identify
every affected field and downstream conclusion. Recover values on the same
inputs if possible, verify unaffected columns and link a separate correction.
Mark unrecoverable measurements unavailable.
