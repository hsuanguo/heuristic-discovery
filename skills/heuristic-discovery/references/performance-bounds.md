# Can one algorithm meet all the targets?

For a claim about all admissible algorithms, a proposed impossibility or
a boundary worth proving sharp, see [theory discovery](theory-discovery.md).
The [switching example](../examples/switching.md) pairs a lower bound with a
decoder attaining it, then changes the randomness model.

If the answer would change where to spend the next part of the budget,
look for a bound. Start with the exact claim. Which inputs, information,
algorithm class and operating conditions does it cover? Which targets
must the **same** deployed rule satisfy?

## Look for a useful limit

Choose an argument suited to the problem. For example, two inputs may be
indistinguishable to the algorithm yet demand different actions. Or a
relaxation may grant extra information or resources. For a score to maximize,
an upper bound on the relaxed optimum also bounds the original optimum
if every original solution is still allowed and scored the same way.
For a cost to minimize, the corresponding limit is a lower bound.
Running one privileged heuristic only tells you what that heuristic achieved.

With several score floors, a nonnegative weighted sum of the floors is a
necessary target for the same weighted sum of scores. An upper bound below
that target rules out simultaneous success. The weights serve this argument
only. Keep the user's objectives and aggregation intact, including overlap
between evaluation groups. Separately optimized winners do not establish
that one rule can attain all their scores.

## Example with conflicting observations

Suppose an identical observation occurs in 30% of cases in each of two
groups. The correct output there is always 0 in A and always 1 in B.
The rule has no way to tell the groups apart on those cases. If it returns
0 with probability `p`, even perfect answers elsewhere give
`accuracy_A <= 0.7 + 0.3p` and `accuracy_B <= 0.7 + 0.3(1 - p)`.
Their sum is at most 1.70. Requiring 0.90 in A leaves at most 0.80 in B,
so a simultaneous 0.85 in B is impossible under these assumptions.

If the group is observable, this argument breaks. If only a statistical
lower bound of 20% on the conflicting mass in each group is available,
the corresponding sum bound is 1.80 at the joint confidence level.
That leaves the 1.75 target open.

## Let the evidence guide the next move

- A bound on a fixed candidate set may motivate changing the set. A bound
  on a finite panel only covers that panel without a generalization argument.
- For statistical limits, account for selection, repeated looks and joint
  coverage. For numerical limits, include discretization and solver error
  in the conservative direction. An apparent gap smaller than the uncertainty
  leaves the question open.
- If a valid bound excludes the target, explain which assumptions drive it
  and what change might reopen the problem. Leave the contract intact.
  If the bound is loose, continue search or tighten it according to which
  experiment is more useful. Neither a loose bound nor a stalled search
  settles feasibility.
