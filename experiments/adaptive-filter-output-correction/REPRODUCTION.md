# Reproduce the adaptive filter output correction experiment

Run the commands below from `experiments/adaptive-filter-output-correction/`
with assertions enabled. They verify existing trials. No command needs credentials, a
network connection or new training data.

## Quick checks

Python 3.10+ and the standard library suffice for the following commands.

```sh
python -B -X utf8 online/audit_locks.py
python -B -X utf8 online/test_lattice.py
python -B -X utf8 src/check_archive.py
```

Expect 26 closed plans, including three failed runs, 1,800 scalar cases,
729 matrix cases and the four decisions from [the report](REPORT.md#results).
The checker reads the two 512-row archives. It verifies the published
rates, gains, paired jump control, loss counts and numeric decision rules.
It cannot verify data independence or prove the mathematical assumptions.

The original machine ran Windows 11 on a Core Ultra 7 265KF, Python 3.12.14,
NumPy 2.3.5 and Node.js 24.14.1. Use a Python environment with NumPy for
the Python demo. The separate Node demo requires no npm packages.

```sh
python -B -X utf8 online/demo.py
node online/demo.mjs
```

Expected Python output includes an RMS floor of 0.408248 with zero
guaranteed improvement, then savings of at least 2.25 to display precision.
The integer example needs 7 fractional bits for strict gain and 8 for the
stronger energy guarantee. The Node demo reproduces the two causal steps.

## Cross-platform replay with explicit numerical tolerances

The original commands retain their exact checks. Exact primary replay compares
decompressed JSON Lines byte for byte. Both primary and paired replay
require equal parsed summaries. Numerical libraries can change both the
last digits and the discrete steps selected by a recursive algorithm. To compare another
platform, explicitly select the unscored audit below. No command retries
a failed exact run with a looser rule.

```sh
python -B -X utf8 online/replay.py --primary --portable
python -B -X utf8 online/paired_baselines.py --portable
python -B -X utf8 online/paired_baselines.py --from-archive --portable
```

1. The first command runs the frozen algebra fixtures and both 512-group
   evaluators, including the Node programs. Each runs in a fresh directory
   with the original plan, seed and verified sources. The evaluator writes
   new outputs there. The audit compares every ordered row and the new
   summaries with the archive and reruns the exact lattice tests.
2. The second regenerates the fixed-channel trajectories for all 512 groups.
   It checks 4,608 MSEs, 3,584 original peak excesses, the complete prefix
   diagnostics and 512 midpoint identities. It then recomputes the summary
   from the new measurements.
3. The last command only recomputes the paired summary from stored data.
   It does not run a candidate. It needs Python and NumPy. The first two
   commands also need Node on the executable path.

The [audit](online/portable.py) verifies all 26 closed plans and checks
[SHA-256 digests](online/portable.sha256) before and after a successful run.
The additional digests bind the existing ledger, primary seeds and outputs,
paired JavaScript and paired outputs as of `73c8a86`. They were recorded
retrospectively. All replay decisions and original evidence remain frozen.
Portable primary replay is limited to these three trials. The synthetic,
speech and document checks retain their original exact behavior.

### Acceptance rules

For a continuous value `x` with archived reference `r`, the
[comparator](online/replay_checks.py) requires
`abs(x - r) <= a + b * abs(r)`. The limits below are fixed in code.

| Measurement | Absolute a | Relative b |
|---|---:|---:|
| Algebra, P, paired diagnostics and summaries unless specified below | 1e-12 | 1e-11 |
| Per-group MSEs and the paired midpoint identity | 1e-14 | 1e-11 |
| D rows and summaries, except per-group gain | 1e-10 | 1e-10 |
| D per-group gain in dB | 2e-9 | 0 |

D denotes the dynamic panel and P the calibrated panel. D uses an
iterative solver. The dB conversion amplifies small differences
in linear RMS. Both RMS values must pass the linear test. Each gain must
also agree with `20 log10(true / after)` within 1e-12 dB on its own platform.
The evaluator returns zero if either RMS is zero. These are retrospective
replay limits. They never modify the inequalities in the original evaluators.

The audit rejects missing, extra, duplicate or reordered keys, changes in
array length or order, type changes, nonfinite values and differences in
discrete fields such as group flags, counters, sample indices and bit widths.
It compares event fractions and the per-group sides of the 0.05 and 1e-8
thresholds exactly, including prefix losses and energy shortfalls. Each
adoption gate is compared separately, even if another gate already failed.

Each section prints the maximum absolute difference, the maximum relative
difference `abs(x - r) / max(abs(x), abs(r))` for unequal values, and their
zero-based field paths. A relative difference near one can occur when both
values are near zero. Field differences print a `FAIL` line. Failed checks
exit nonzero. Preserve that output with the runtime versions when reporting
a discrepancy. No numerical agreement establishes external validity.

### Separate audit of the primary claims

**Full P replay is platform-sensitive.** The Windows archive and one Linux
configuration agree under the portable rule. A Debian review and a controlled
Linux kernel change both produced differences in actual edit counts.
For a full reproduction claim, use the complete checks above and report
any failures. To test the narrower question independently, run

```sh
python -B -X utf8 online/replay.py --primary --headline
```

This command runs all three original evaluators, including all 512 groups
of D and all 512 groups of P. It first applies the same complete portable
comparison to the new results, printing each discrepancy with its field
path, group index where applicable, and old and new values. It then applies
the [claim audit](online/headline.py) to those same new outputs.

| Check | Required for `HEADLINE PASS` |
|---|---|
| Input integrity | All locks, pinned inputs, original evaluator assertions and lattice checks |
| Algebra and D | Complete portable agreement, including every gate and group classification |
| P ordinary NLMS | All methods, MSEs, coverage and loss flags, edit counts, retained paths and the entire `full.ordinary` panel |
| P shared evidence | All metrics, calibration and integer results, rates, occurrence counts, row failure bits and per-case safety classifications, including auxiliary cases |
| Structure | All ordered keys, row positions, types, finite measurements and discrete integer or Boolean fields |

The audit independently reconstructs each P group's failure bit from the
calibration, integer and applicable safety checks, including the auxiliary
paths. It recomputes the mean gain, the three lower confidence limits and
the two worst-case diagnostics from fresh rows. It reuses the frozen
bootstrap routine and seed. Both the reported and recomputed values must
preserve each individual gate, including the strict inequality at 1 dB.

Only secondary P measurements outside `full.ordinary`, their descriptive
panel statistics and auxiliary edit frequencies can differ without failing
this narrower audit. For example, a DCS edit count change is a full replay
failure. A changed DCS safety classification fails both checks. The same
applies to a changed ordinary edit count. The original full-panel tolerances
and exact comparisons remain unchanged.

The command's exit code covers the claim audit. `FULL PORTABLE FAIL` and
`HEADLINE PASS` can coexist with exit code zero. In that case, report both
outcomes. The full `--portable` command still exits nonzero for the same
measurements. This additional audit was defined **after** observing the
discrepancies. It cannot change the original study decisions or establish
exact replication. The retrospective paired comparison has its own commands
above.

### Backend sensitivity and a controlled intervention

| Environment | Exact primary | Complete portable | Primary claims |
|---|---|---|---|
| Original Windows setup | Pass | Pass | See the exact replay |
| Ubuntu 26.04, OpenBLAS Haswell | Unequal algebra metrics | Pass | All gates agree |
| Ubuntu 26.04, OpenBLAS Nehalem | Fail | Fail, 78 summary and 46 row differences | Pass |
| Debian x86-64, reviewer run | Fail | Fail, 56 summary and 73 row differences | **Pass**, all ordinary and shared gates agree ([audit record](AUDIT.md)) |

The Debian reviewer used NumPy 2.3.5 and Node 24.24.0. The 129 reported
differences involved `full.coupled`, `extra.leak` and `extra.dcs`. Five DCS
groups had different edit frequencies. Group 219 changed from 2,032 to
2,035 edits out of 2,048. The ordinary guard gain was 16.57343320527067 dB.
Both paired checks passed. These counts refer to reported comparisons,
including derived flags. They are not counts of independent systems.

We held the Ubuntu environment fixed at Python 3.14.4, NumPy 2.3.5,
scipy-openblas 0.3.30, Node 24.24.0 and V8 13.6.233.17-node.66 on a
Core Ultra 7 265KF under WSL 2. Only the OpenBLAS kernel selection changed.
The Nehalem run reproduced the two example discrepancies but had a
different overall pattern. There were 124 failed comparisons in P, with
row differences across 14 groups. Additional affected paths included
`extra.blue`, `extra.same`, `extra.bad` and `full.lowRate`. The largest
summary change was 9.51e-6 in `extra.blue.worse.low`. All ordinary rows
and P gates still agreed. The Debian kernel is unknown.

The [unfiltered Nehalem audit log](online/NEHALEM_AUDIT.txt) contains
all 124 failures and the independent P calculations. Two fresh runs
produced identical `FAIL` lines. Complete portable replay exited 1 and
the separate claim audit exited 0 with both outcomes printed. The exact
command also exited 1. No frozen input, decision or archive was replaced.

On an x86-64 CPU and a dynamic OpenBLAS build supporting both kernels,
the following commands reproduce the intervention. Check the reported
`Core:` lines. Other BLAS builds can ignore the selector. Run each command
separately and keep failed output.

```sh
python -B -X utf8 online/kernel_probe.py Haswell Nehalem
OPENBLAS_CORETYPE=Haswell OPENBLAS_VERBOSE=2 python -B -X utf8 online/replay.py --primary --portable
OPENBLAS_CORETYPE=Nehalem python -B -X utf8 online/replay.py --primary
OPENBLAS_CORETYPE=Nehalem python -B -X utf8 online/replay.py --primary --portable
OPENBLAS_CORETYPE=Nehalem python -B -X utf8 online/replay.py --primary --headline
```

The [probe](online/kernel_probe.py) starts one Python process per kernel
and passes both calibrations to a [single Node process](online/kernel_probe.mjs).
Calibration uses QR factorization, matrix products and spectral bounds.
Differences in floating-point evaluation can perturb the center, inverse
factor and confidence radius. We swapped these three inputs one at a
time while keeping each seed and signal fixed.

| Group and response | Haswell | Nehalem | Haswell with only the Nehalem radius |
|---|---:|---:|---:|
| 341, coupled guard MSE | 0.000563483728 | 0.000563457113 | 0.000563457113 |
| 219, DCS edit count | 2,032 | 2,035 | 2,035 |

Swapping only the center or inverse factor did not switch either result
at the displayed precision. In group 219, a radius increase of 5.31e-14
changed the first selected bisection index at sample 280 from 119 to 118
on a grid of 16,384 steps. Baseline predictions, reference inputs, observed
targets, center predictions and clean responses matched exactly in the
radius-only comparison. The guard carries the chosen displacement into
later tests. Nine later edit decisions differed, for a net increase of three.
This demonstrates a sufficient cause for the two examples on this host.
It does not identify every difference on Debian or imply that specifying
a Node version alone ensures reproducibility.

### Measured differences with the Haswell kernel

The following measurements apply only to the Haswell run on Ubuntu 26.04
x86-64 under WSL 2
(Python 3.14.4, NumPy 2.3.5, Node 24.24.0). The reference Windows setup
above also passed the original exact primary and paired checks. The table
gives the largest absolute Linux differences against the same frozen
Windows archive. Group numbers start at zero.

| Check | Maximum absolute difference | Location |
|---|---:|---|
| Algebra | 3.56e-16 | `matrixGap` |
| D, 512 groups | 8.25e-10 dB | Group 226, motion gain |
| D summary | 4.83e-13 dB | Motion gain, lower endpoint |
| P, 512 groups | 1.59e-12 | Group 96, extra negative control, `miss` |
| P summary | 3.20e-14 dB | `extra.blue.vs_center`, upper endpoint |
| 4,608 paired MSEs | 2.08e-17 | Group 24, NLMS |
| 3,584 original peak excesses | 1.39e-17 | Group 495, mixture |
| Paired prefix diagnostics | 9.06e-14 | Group 413, fixed center shortfall |
| 512 midpoint identities | 2.17e-17 | Group 385 |
| Paired summary from new trajectories | 2.49e-14 dB | RLS, upper endpoint |
| Paired summary from archived rows | 7.11e-15 dB | RLS, lower endpoint |

An initial diagnostic applied the linear D tolerance to dB values too.
Motion gains in groups 208, 226 and 382 exceeded it. The largest change in
corrected RMS was about 2.27e-11. Applying the logarithm to each pair
of RMS values explained all three differences. We therefore specified the
separate dB limit and the within-platform conversion check above, then
reran the candidates. On Haswell, no discrete field, group classification
or individual decision changed. The general detector still failed its adoption criteria.
The delayed, causal and capped alternatives still passed their own criteria.
This is a portability check on the same exposed trials.

## Match all fixed-channel methods to NLMS at step 0.35

With NumPy, the first command recalculates gains and intervals from the
archived rows and [prefix diagnostics](online/results/paired-baselines.jsonl.gz).
The second also needs Node and replays the trajectories. It checks nine
archived MSEs and seven peak excesses per system. It computes the midpoint
error both sample by sample and from the final correction energy.

```sh
python -B -X utf8 online/paired_baselines.py --from-archive
python -B -X utf8 online/paired_baselines.py
```

Expect 19.81 dB for RLS, 19.29 dB for the weaker rule and 16.57 dB
for the proposed rule. RLS exceeds NLMS on 47 prefixes in 39 systems,
all by sample four. These are retrospective checks on the original P
streams. They leave the planned decisions unchanged.

## Recompute the primary measurements

With Python, NumPy and Node on the executable path, run

```sh
python -B -X utf8 online/replay.py --primary
```

This verifies the algebra checks and both locked 512-group comparisons,
including the per-group serialized measurements. Expect `Validated 3
successful records. Mismatches []`. Default execution uses six worker
processes and single-threaded BLAS. Allow several minutes. The algebra
checks cover 2,880 Python/JavaScript steps, 1,200 queries and 3,072 integer
steps. The primary estimates are in [D](online/results/dynamic.json) and
[P](online/results/prefix-final.json). For the field order, seed identifiers,
file hashes and original commands see [the lab guide](online/REPRODUCTION.md).

Use `python -B -X utf8 online/replay.py --synthetic` for all 22 successful
runs without external recordings. Exact comparisons can fail with a
different BLAS, FFT, math library or serializer. Inspect any differences
before asserting agreement. Never regenerate seeds or overwrite the archive
to fix a mismatch. All final panels are now exposed.

## Optional speech stress test

The 23rd successful run needs 60 FSDD v1.0.10 utterances and 12 measured
AIR responses. See the [names and hashes](round3/results/sources.json)
and the instructions in [the lab guide](online/REPRODUCTION.md).
Obtain them separately from [FSDD](https://github.com/Jakobovski/free-spoken-digit-dataset/tree/v1.0.10/recordings)
and [OpenSLR 28](https://www.openslr.org/28/). Set `CERT_AUDIO` to the
directory containing those WAV files, then run

```sh
python -B -X utf8 online/replay.py
```

Expect `Validated 23 successful records. Mismatches []`, followed by the
[speech accounting checks](online/VOICE_AUDIT.md) and exact arithmetic
tests. The original [failure logs](online/experiments.jsonl) remain separate
from successful runs. The archive contains no audio.

## Rebuild the figures

The [English comparison](src/render_results.py) reads `rates` from
[dynamic.json](online/results/dynamic.json), `panel` and `occurrence`
from [prefix-final.json](online/results/prefix-final.json) and paired metrics
from [paired-baselines.json](online/results/paired-baselines.json). Use Pillow
13.0.0 to reproduce the chart with its bundled font.

```sh
python -B -X utf8 src/render_results.py
```

## Rebuild the English publication

Run the following commands to regenerate the English research figures and
[PDF](online/output/pdf/adaptive-filter-output-correction-en.pdf):

```sh
python -B -X utf8 online/figures.py
python -B -X utf8 online/brief_en.py
```

Use Pillow 13.0.0 and ReportLab 4.4.9. The PDF draws vector figures from the
archived results using the bundled Vera fonts; it does not require the PNG
figures. The English PNG renderer also uses bundled Vera fonts. Optional
`DCS_FONT` and `DCS_FONT_BOLD` overrides can affect layout.
The [lab reproduction guide](online/REPRODUCTION.md) lists all plot inputs.
To audit report arithmetic, the PDF, links and executable examples, install
pypdf 6.21.4 alongside Pillow, ReportLab, NumPy and Node, then run
`python -B -X utf8 online/verify_release.py`. The reference-environment
exact checks are distinct from the portable replay modes above.

## Archive layout

The original study files keep their paths relative to the task directory.
Renaming the outer folder leaves the 26 manuscript and code manifests
valid. The [original contract](online/CONTRACT.md) ([English translation](online/CONTRACT.en.md)) and [confirmation rules](online/LOCK.md) ([English translation](online/LOCK.en.md)),
source inputs and original result numbers are byte-preserved. The
[earlier study](mismatch/certificate/REPORT.md) is represented by a short
context extract and only the dependencies needed by this experiment.
Machine-specific paths are redacted in three tracebacks and log whitespace
is normalized. The invalid loader is preserved verbatim as
[archived text](online/results/closed.source.txt). The current repository's
`freeze.py` and `check_run.py` validate the original ledger.

From the repository root run `python -m unittest discover -s tests -v`
for the offline regression suite. These are local author checks. Only a
separate team can establish external reproduction.
