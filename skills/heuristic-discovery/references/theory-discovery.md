# Theory discovery for algorithm design

Use this path when the user wants a theorem, a guarantee, a limit or an
explanation that could change the design. Also try it **before** an
expensive search if observations may be ambiguous or requirements may
conflict. For a routine benchmark, keep the check proportional to the
decision. Stop a theoretical detour when it no longer helps the request.

## Turn an observation into a claim

Write one sentence that could be false. Identify the information available
at the moment of commitment, the comparator, the action, the feasible
worlds, the cost and what is quantified. For a randomized rule specify
who sees each random draw and when the world is chosen. Distinguish

- $\forall w\ \exists a$ from $\exists a\ \forall w$ when worlds look identical,
- an expected guarantee from a pathwise one,
- a bound at a fixed time from one shared across all prefixes,
- a single candidate from the class of all admissible procedures.

Keep the original claim when adding a hypothesis. Tag discoveries made
after inspecting an evaluation as retrospective. Save a proof or obstruction
with a stable claim ID in the report or [a short note](../assets/theory.md).

## Choose the cheapest discriminating attack

| Signal | First move | What would settle the question? |
|---|---|---|
| The same input seems to need opposite answers | Construct admissible worlds with identical visible histories, including any allowed side channel. Intersect their sets of successful actions. | An empty intersection defeats every deterministic decision for that observation. For randomized claims analyze distributions over actions or a shared adversarial mixture. |
| A limit on memory, messages, latency or precision appears binding | Consider indistinguishable prefixes, state counts, a lattice, or a dimension bound. Search for the smallest failing budget. | A lower bound **and** a construction at the same budget establish a minimum. |
| Several targets compete | Enlarge the feasible class in a controlled way or derive a dual certificate. Try to attain the bound with one feasible rule. | [Check the direction](performance-bounds.md) and the residual gap using the same loss, information and units. |
| A pattern survives a sweep | Shrink to small exact instances. Look for an invariant, symmetry, exchange argument, recurrence or conserved quantity. Vary scale, signs, ties, rank, dimension and endpoints. | Derive the general step, find a counterexample, or keep a conjecture with its tested domain. |
| A proof fails at a particular line | Negate that step and test feasibility under the original assumptions. Remove one assumption at a time. | A counterexample to an intermediate lemma may leave the main claim open. |

When a witness is found, minimize its size or complexity while rerunning
every premise and the strict violation. Preserve the original witness too.
Use exact integers or rationals when applicable. For interval or solver
bounds report rounding direction, residuals and tolerance. An optimizer's
failure to find a point leaves existence open.

## Go from a limit to an algorithm

1. Identify the obstruction. What additional observation, delay, resource
   or structural assumption would eliminate it? Check that the proposed
   signal could actually be obtained. Price its acquisition at deployment.
2. Exhibit a rule using just that change. Prove feasibility and achieved
   value under its stated assumptions. Give an example where removing the
   change breaks the guarantee. This shows dependence of that construction.
   Calling the change minimal needs a lower bound over all cheaper rules
   under a defined ordering.
3. Try to defeat the strongest wording. Does the adversary depend on a
   hidden draw or a later action? Does the result survive equality cases,
   degenerate inputs, shared randomness, a different time horizon and
   finite precision? Bound unavoidable loss separately from solver error.
4. Feed the result back into design. Eliminate only the ruled-out branch.
   If a feasible construction exists and the user requested code, implement
   and evaluate it. Keep the original objective visible when a conditional
   success is all that survives.

## Decide what the evidence licenses

- **Proved** requires a checkable deduction covering the stated domain.
  **Refuted** requires a valid disproof, often one exact counterexample to
  a universal assertion. A failed candidate alone cannot refute existence.
  **Open** includes gaps, promising patterns and inconclusive searches.
- Exhaustion establishes a finite claim only when the domain, enumeration,
  coverage argument and exact decision procedure are explicit. A finite
  counterexample can refute a universal statement over an infinite domain.
  A passing sweep cannot establish it.
- Re-derive a critical step independently when feasible, e.g. by exhaustive
  enumeration on a tiny domain, a second derivation or a proof assistant.
  Report which checks actually ran and what they can miss. A ledger entry
  records a verdict. Its validator cannot certify the mathematics.
- A correct theorem, a useful deployed algorithm and a priority claim need
  separate evidence. For novelty questions compare primary sources under
  equivalent notation, assumptions and quantifiers. State search limits.
  A missing match leaves priority unresolved.

## Worked example

[Switching signals](../examples/switching.md) starts with three predictions.
The alarm is correct, yet every edit harms some compatible signal. Counting
the messages needed for repair produces a matching lower bound and decoder.
A one-bit protocol then breaks a tempting extension to shared randomness.
Changing the objective from expected savings to the probability of full
savings gives another exact tradeoff. Its proof uses the original lower
bound to count the outputs that must be reserved for safety. Replacing
the informed encoder with a variation bound then identifies the precise
point where the side channel can be removed, and why the resulting
whole-block guarantee fails at a prefix.
The [executable witness](../examples/switching.py) takes any small rational
codebook and constructs one admissible response that defeats it.
