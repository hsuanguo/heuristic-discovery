# Simplifying a working algorithm

A working solution gives you a reference for experiments. What does the
output actually depend on? Look for a way to preserve what matters while
removing a cost the user cares about. A simpler representation may even
suggest a different algorithm.

## Possible starting points

These questions are examples. Follow any promising idea the problem suggests,
combine approaches, or invent a different one. There is no required sequence
or number of attempts.

- **Information.** Is there a sufficient statistic for the quantity of
  interest? Could a smaller summary preserve just the required decision?
- **Dimension.** Can symmetry, conditioning or analytic marginalization
  eliminate an integration variable? What changes at the boundaries?
- **Approximation.** Does a numerical solution reveal a limiting form or
  an analytic approximation? Where would its error change the decision?
- **Expression.** Could symbolic regression, algebra or another approach
  expose a compact decision rule? What would falsify it on fresh inputs?
- **Removal.** What happens if a stage disappears, two stages fuse, or the
  algorithm stops early? Which inputs still need the expensive path?
- **Representation.** Could a table, recurrence, fixed-point calculation
  or different representation make the expensive operation unnecessary?

## Example of a change in perspective

Suppose the output is the choice of a scalar reference `a` minimizing
`sum((x - a)**2 for x in samples)` over many references. For nonempty
samples with mean `m` and count `n`, this score is
`sum((x - m)**2 for x in samples) + n * (m - a)**2`. The first term
is shared. Choosing the reference closest to the mean gives the same
minimizers in exact arithmetic, with one pass over the samples.

Recovering the original score also requires the shared sum of squared
deviations. Preserve the tie rule and check near ties under rounding.
Candidate-dependent weights can invalidate the shortcut.

## Decide what to keep

Compare the simpler candidate with the working version on matched development
inputs. For an exact rewrite, state the assumptions behind equivalence and
probe numerical edge cases. For an approximation, look for disagreements
near decision boundaries and in rare but important regimes. A good fit to
the original outputs can still miss the task objective.

Recheck hard constraints and measure the net change at the deployment
boundary, including any new tables, setup costs or fallback paths. Keep the
original if it better serves the agreed priorities. A failed simplification
can reveal why a component matters and where to try a different idea.
