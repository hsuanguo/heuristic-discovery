# Independent execution audit

**Verdict: qualified.** Primary claims passed; complete cross-platform
replication failed. This review was performed by a separate agent from
the experiment author, on an independently reconstructed checkout. The
reviewer saw the original report and expected measurements, so it was
not a blind audit under the later Skill v0.6.0 protocol. It is an internal
execution audit, not external reproduction or a new holdout.

## Scope and method

Debian 13 x86-64, Python 3.12.16, NumPy 2.3.5, Node.js 24.24.0.
The reviewer verified all 717 blobs of the reviewed PR head and the
26 closed plans, including failure records. The frozen inputs are
identified by [portable.sha256](online/portable.sha256) and the original
manifests. No frozen inputs or records were changed.

With single-threaded BLAS:

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -m unittest discover -s tests -v
# From experiments/adaptive-filter-output-correction:
python -B -X utf8 online/paired_baselines.py --portable
python -B -X utf8 online/paired_baselines.py --from-archive --portable
python -B -X utf8 online/replay.py --primary --headline
```

The paired replay ran all 512 fixed-channel systems with the previous
revision of the unchanged paired evaluator and archive. The headline
command ran the frozen algebra, 512 dynamic and 512 prefix-final
systems anew. It printed the complete portable comparison, then
independently checked the primary claims and recomputed the P gates.

## Findings

- 48 repository tests passed on the reviewed PR head and the simulated
  merge with the latest main.
- Paired replay: all 4,608 MSEs, 3,584 original peak excesses, prefix
  diagnostics and 512 midpoint identities passed the declared checks;
  maximum relative MSE difference was 1.2128402949e-13.
- Algebra and all 512 dynamic groups passed the full portable comparison.
  The general detector still failed its adoption criteria.
- P ordinary and shared safety checks passed. The independently
  recomputed ordinary guard gain was 16.57343320527067 dB. All six
  individual P gate decisions agreed.
- Full portable P comparison failed: 56 summary and 73 row differences,
  totaling 129 reported comparisons (not 129 independent systems).
  These affect auxiliary coupled, leak and DCS results. The DCS
  edit-count difference is a genuine branch decision difference.
  No original tolerances or classification decisions were relaxed.
- The [unfiltered Debian audit output](online/DEBIAN_HEADLINE_AUDIT.txt)
  records both `FULL PORTABLE FAIL` and `HEADLINE PASS`.

## Limitations

The main conclusions reproduce within the declared claim scope, not the entire
prefix panel. This is the same exposed test population, not a new test.
Optional speech data, fixed-width guarantees, FPGA implementation and live
hardware behavior were not independently verified here.
