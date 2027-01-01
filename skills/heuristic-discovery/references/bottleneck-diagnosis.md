# Which change could improve the final result?

Start with a recurring development failure. Pick the cheapest comparison that
would change the next experiment. Keep inputs, budgets, and the objective fixed.

## Trace the failure

1. Define an opportunity independently of the proposed fix. For example,
   count all cases that need recovery, including cases the trigger missed.
2. Follow those cases through the system. How many had a usable observation,
   a feasible candidate, a surviving candidate, the right selection, and a
   better final outcome? For a continuous estimator, compare paired residuals
   before and after the relevant operation instead.
3. Count opportunities where the mechanism actually ran. Count each eligible
   case once even if it fires repeatedly. Record unknown counts as unknown.
   If it never ran, investigate coverage or construct a targeted development
   test before judging its effect. If the hypothesis concerns trigger coverage
   itself, zero activations **can** refute that prediction.

## Estimate potential gain

For a generator and a ranker, freeze a shared proposal bank on development
cases. Compare the best proposal under the true objective, the selected
proposal and the refined output, by failure regime.

| Observation | Next experiment |
|---|---|
| Even the best proposal is poor | Change representation or generation |
| Good proposals disappear | Measure losses at each filter and relax one |
| Good proposals survive but lose | Change scoring or test for ambiguous inputs |
| Refinement makes good selections worse | Bypass it or change its noise model |
| The proxy improves but decisions do not | Measure which decisions the proxy can change |

Use privileged substitutions only in offline development diagnostics.
Keep ground truth out of candidate inputs and deployment. Only the evaluator
may use final labels for scoring.
A best-of-bank score bounds selection **within that bank** under the same
objective. Local choices may change later states. Replay the full trajectory
to measure their effect and label this a diagnostic estimate. If a useful
bound is unavailable, report the uncertainty and run a matched ablation.

## Decide what the evidence supports

Judge adoption against the contract. Judge the hypothesis separately against
the predicted observation and its falsifier. Use `supported` or `refuted`
when the comparison discriminates, `not_exercised` for a downstream effect
that never had a chance to operate, and `inconclusive` for weak, missing or
confounded evidence. An aggregate win alone cannot identify its cause.
