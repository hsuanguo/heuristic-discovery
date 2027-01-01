# Scope of the adaptive filter output correction study

This English reading guide was written for submission. The frozen
[research contract (English)](online/CONTRACT.en.md), [confirmation rules (English)](online/LOCK.en.md)
and individual [plans](online/experiments.jsonl) in Chinese and English
govern the measurements. They retain the original local-only execution
scope. The later submission covers the study and excludes source audio.

The user asked whether LMS can certify mismatch while it runs. The study
uses the realized error of predictions already made. Let $b$ be the
baseline prediction, $f$ the hidden clean response, and $d=f+v$ the measured
signal. An alarm requires a lower bound on $\|b-f\|_2/\sqrt n$ strictly
above 0.05. Abstentions count in the denominator. A zero bound says nothing
about convergence. Corrected predictions never feed back into the learner.

The study used 24 development and verification batches and two final batches.
Each final batch drew 512 new synthetic systems after locking the method,
scoring code and decision rules. The earlier motion study and all speech
examples were already exposed. No final group remains available for selection.

| Claim and trial | Information and delivery | Predeclared numeric conditions |
|---|---|---|
| General alarm, [D](online/results/dynamic.plan.json) | Stationary Gaussian AR(1) reference independent of the entire disturbance. No path bound. Score the last 4,096-sample window. | Group violation rate ≤7%, detection lower limit ≥60%, paired advantage lower limit ≥20 percentage points against each original clock. |
| Delayed correction, [D](online/results/dynamic.plan.json) | Total Euclidean variation of the FIR coefficients ≤2 within the window. Buffer the window. Use at most 64 search steps. | No applicable numerical bound failures, detection lower limit ≥70%, paired advantage lower limit ≥30 points over 256-row blocks. |
| Causal correction, [P](online/results/prefix-final.plan.json) | One 8,192-sample calibration of a fixed 32-tap system under the reference and independence assumptions. Declare drift and model error budgets in advance. Score 2,048 subsequent predictions. | In-model group violation rate ≤7%. Lower limits above 1 dB vs matched NLMS and 0.5 dB vs pointwise projection. Check the loss and cap bounds. The capped variant also needs a lower limit above 0.5 dB vs NLMS. |

All three decisions also require the applicable mathematical assumptions,
causality and implementation checks. Each statistical method has its own
5% error budget. Picking the largest certificate across methods does not
preserve that coverage. The P rule reuses a single calibration event.
All reported gains are paired within each system before averaging.
The main comparison uses unrounded numbers, 95% Wilson intervals for rates,
10,000 paired group resamples for mean differences and numerical tolerance
at most $10^{-8}(1+|\text{target}|)$.

A general alarm, a delayed correction and a causal correction answer
different questions. The [results](REPORT.md#results) give separate
decisions, including the rejected claim within trial `dynamic`.
The proofs about delay and precision were developed after confirmation.
They do not enter the selection rules.
