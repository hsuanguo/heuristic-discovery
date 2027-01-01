# Choosing useful search strategies

| Observation | Promising search |
|---|---|
| Errors have clear structure | Derive invariants, improve representation and residual model; inspect counterexamples |
| Few continuous parameters | Grid/coarse-to-fine or local optimization; random restarts; uncertainty bounds |
| Compact expression desired | Symbolic regression; constrained operator search; prune redundancies |
| Many combinatorial alternatives | Diversity-preserving evolutionary or beam search, recombine compatible mechanisms |
| Decisions have delayed effects | Sequential policy search or reinforcement learning using task-level metrics; compare against simple control |
| Near ties between several hypotheses | Retain uncertainty in state, evaluate candidate actions; commit outputs within timing constraints |
| Generalization poor | Vary regimes, simplify, share parameters, decompose stable factors; do not merely add patches |
| Multi-objective goals | Filter by hard constraints; maintain measured non-dominated candidates across declared objectives; prioritize under the agreed decision rule |

Search methods are optional. An analytical solution or well-chosen classical estimator can be the best candidate. Do not replace a generalizable algorithm with hundreds of narrow rules to win examples.

In a constrained search, progress can mean making a previously infeasible candidate feasible, improving an objective while preserving feasibility, or finding a new useful tradeoff. When measurements overlap, repeat paired trials where affordable instead of claiming dominance.

A productive loop uses exploration and exploitation: vary whole mechanisms in separate branches early, then isolate the contribution of each accepted mechanism. Record rejected approaches to avoid repeating identical experiments. Consider reconstructing the incumbent at checkpoints without obsolete code, running all regression tests.

Report the search budget and the cost of the winning solution. A compact policy produced by a large agent is not evidence of cheap discovery, but may still make deployment substantially cheaper.

When progress stalls, [locate the bottleneck](bottleneck-diagnosis.md) and [reconsider inherited assumptions](escaping-local-optima.md) before spending more budget.
