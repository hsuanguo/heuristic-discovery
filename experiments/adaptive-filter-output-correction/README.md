# Causal output correction for adaptive filters with a cumulative squared-error guarantee

**Evidence level** — Independently Tested

[PDF](online/output/pdf/adaptive-filter-output-correction-en.pdf) · [Report](REPORT.md) · [Detailed research report](online/REPORT.md) · [Contract](CONTRACT.md) · [Reproduction guide](REPRODUCTION.md)

The [proposed rule](online/prefix.py) preserves an adaptive filter's
learning path and guarantees that cumulative savings cover correction
energy at every prefix under stated calibration and drift bounds.
On 512 fixed synthetic systems, it gained **16.57 dB over NLMS** and
**10.61 dB over a midpoint rule with the same guarantee**. For
full-sequence error, RLS performed best and led the proposed rule by
**3.23 dB**. The RLS and midpoint comparisons are retrospective.
An undeclared jump caused a mean loss of 14.13 dB relative to NLMS.

The [three-sample counterexample](REPORT.md#separation-between-detection-and-correction)
shows why a positive RMS lower bound alone cannot guarantee a beneficial change.

## Try it

From this directory, the first command needs only Python 3.10 or later.
The second needs NumPy. The JavaScript example runs independently.

```sh
python -B -X utf8 online/test_lattice.py
python -B -X utf8 online/demo.py
node online/demo.mjs
```

For a fresh replay on another platform, run
`python -B -X utf8 online/replay.py --primary --portable`.
The [reproduction guide](REPRODUCTION.md#cross-platform-replay-with-explicit-numerical-tolerances)
lists the numerical limits and separate paired checks. The complete P
panel failed to reproduce on some platforms, including changes in DCS
edit counts. The [primary-claim audit](REPRODUCTION.md#separate-audit-of-the-primary-claims)
runs all evaluators and reports both outcomes. The original exact command
remains `python -B -X utf8 online/replay.py --primary`.

| Available information | What to try |
|---|---|
| At most one channel switch | [Certify past output error](online/switches.py) |
| Bounded total variation and a buffered window | [Correct a completed block](online/variation.py) |
| Initial uncertainty set and a credible drift bound | [Correct each output](online/prefix.mjs) and bound cumulative loss |
| Integer design and one extra full-rank observation | [Find the first usable output precision](online/lattice.py) |

The proofs, usage examples and experimental records are in
[the original study directory](online/). All audio stays external.
