# Reconsider the search space

Use this review when different trials repeat a failure, a proxy stops
predicting progress, or a bottleneck leaves too little room for improvement.
Respect the stopping rule and remaining budget.

1. **Separate requirements from inherited choices.** List the assumptions
   shared by the failed trials. Trace each to the user, evaluation protocol,
   physical limits or a previous implementation. Preserve the first three.
2. **Remove one inherited choice.** Sketch a solution from the observation
   and output contract alone. Try removing a stage, changing the state,
   solving a different mathematical formulation or using a simpler model.
   Name the failure this would address and what it might make worse.
3. **Choose a discriminating test.** Compare the incumbent and the smallest
   viable alternative on paired development cases. Include cases where the
   incumbent works. Match resources and change no evaluation rules. A tiny
   targeted probe can justify a larger trial, never a generalization claim.
4. **Keep the learning.** Record which assumption survived, failed or remains
   unresolved, with trial IDs. Return to the incumbent if needed. Reopen a
   rejected branch only when evidence, conditions or the mechanism change.

For example, if every candidate fits the same high-dimensional model,
improving the sampler may leave errors on simple cases unchanged. Compare
against a lower-dimensional fit selected from available observations. Check
both simple and complex cases without giving their regime labels to the solver.

If no affordable experiment would change the decision, stop and document
the remaining uncertainty.
