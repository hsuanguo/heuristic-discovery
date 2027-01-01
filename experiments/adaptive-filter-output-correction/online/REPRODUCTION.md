# Reproduction and evidence inventory

## Environment

Original measurements used Windows 11 10.0.26300, Intel Core Ultra 7 265KF, Python 3.12.14, NumPy 2.3.5, and Node.js v24.14.1, with single-threaded BLAS and six independent worker processes by default. Figures use Pillow 13.0.0, the brief uses ReportLab 4.4.9, and document verification uses pypdf 6.21.4 and Poppler. Dependencies are not bundled, and the research algorithms do not use the network. If `python` refers to another interpreter, replace it with the appropriate path in the commands below. Keep assertions enabled; do not use `-O`. Each step uses `experiments/adaptive-filter-output-correction/online` as its working directory. The two demos in the minimal archive run directly from the extracted directory.

```powershell
python -B -X utf8 demo.py
node demo.mjs
python -B -X utf8 test_lattice.py
python -B -X utf8 audit_locks.py
python -B -X utf8 accounting.py
python -B -X utf8 precision.py
python -B -X utf8 scale_check.py
```

Expect 1,800 exact scalar checks and 729 matrix checks. All 26 frozen plans are closed. From the original results, the counts of groups that cannot be reliably flagged under the total-variation budget are 4, 337, 421, 511, 337, and 512 for fixed-period switches, random switches, two moves, continuous ramps, correlated interference, and fully matched groups respectively.

## Fixed-channel comparison using a common reference

Both checks below use the original P-group inputs and initial values, without reselection of methods or generation of independent test groups.

```powershell
python -B -X utf8 paired_baselines.py --from-archive
python -B -X utf8 paired_baselines.py
```

The first command recalculates the [comparison summary](results/paired-baselines.json) from errors in `prefix-final.jsonl.gz` and the [per-group diagnostics](results/paired-baselines.jsonl.gz). The second regenerates each sequence using the frozen original seed, replays individual prefixes using [JavaScript](paired_baselines.mjs), checks against 512 × 9 original MSE values and 512 × 7 original maximum excess values, and verifies the squared-loss identity using individual-sample midpoint errors. Per-group diagnostic values follow the order of the `methods` list. `peak` is the maximum positive part of cumulative squared error in excess of NLMS (step size 0.35); `count` and `last` record the number of excesses over $10^{-8}$ and the last prefix length, with zero indicating none. `shortfall` is the maximum positive part of $E_t-G_t$, and `final` is the terminal value. The midpoint method averages the weakly constrained version and NLMS.

The mean gains for RLS without forgetting, the weakly constrained version, and the proposed method should be 19.81, 19.29, and 16.57 dB respectively. For RLS, cumulative error exceeds NLMS in 39 groups and 47 prefixes, with the last excess at sample 4. The midpoint method's mean gain is 5.960 dB. The original test decisions and all 26 plans are unchanged.

## Confirmation replay

Replaying only the two confirmation results and algebra checks takes several minutes. The script compares the original serialized per-row numbers and summaries; external audio is not necessary.

```powershell
python -B -X utf8 replay.py --primary
```

To replay either record separately, use the following commands. Supplying an experiment ID without `--verify` creates a new record and must not be used for replaying an existing plan.

```powershell
python -B -X utf8 study.py dynamic --verify
python -B -X utf8 study.py prefix-final --verify
```

| Record | Expected key output |
|---|---|
| [D](results/dynamic.json) | general 0.10546875, tv 0.90234375, one 1.0, action_db 1.867789919271289 |
| [P](results/prefix-final.json) | bad 0, gain 16.57343320527067, clip_lcb 14.349370699701002, cap_lcb 4.280657181520952, failure 1 |
| [Numerical checks](results/algebra.json) | 3,072 integer samples, 2,880 cross-language trajectory samples, 1,200 query checks, all assertions passed |

`failure` is the rate of degradation in the negative control where a large jump is deliberately undeclared. Failures in model-conforming groups are separately recorded as `bad`. Neither test was used for tuning. If small differences between platform implementations of BLAS, FFT, transcendental functions, or JSON serialization cause byte-for-byte replay to fail, it cannot be called bitwise identical. First check the [D test plan](results/dynamic.plan.json), [P test plan](results/prefix-final.plan.json), group-level tolerances, intervals, and conclusions. Do not automatically treat different numbers as a successful replay.

- The SHA-256 of D's [freeze manifest](results/dynamic.lock.json) is `4432a09d79b1b6032b7e1fea7e3cc38e3ea2267510d30a0570567d9e16bf9472`, and its random string is `48c0c3986427fcf0f344dab092f045c6`.
- The SHA-256 of P's [freeze manifest](results/prefix-final.lock.json) is `fed4acf03ad20b28cb8cb0f66788193a3936df005f49d1dd6f51f0017f14766e`, and its random string is `8bdcec64fe576a6194395408fb2a3d2f`.
- The random strings were generated after the candidates, evaluation procedure, and frozen [LOCK.md](LOCK.md) ([English translation](LOCK.en.md)) were entered into the manifests. Inputs, observation disturbances, taps, positions and other data are independently generated by group and purpose. JavaScript uses purpose-specific pseudorandom streams and Box–Muller in [sim.mjs](../round2/src/sim.mjs); Python uses a NumPy generator. See [simulation program](compare.mjs) for paired reuse across the two large-jump conditions, small step, and RLS. The grouped bootstrap seed is 411768. Program checksums identify artifacts; they do not prove independence.
- Each D record is a complete system and five variants; each P record is one calibration followed by several trajectories. Each decompressed `*.jsonl.gz` file contains one JSON object per line. In P's `full`, `mse` entries are baseline, pointwise, center, mix, strong, clipped, weak. The weak column is a placeholder for nonzero variation and must not be used in those cases. The entries under `extra` are baseline, pointwise, strong, center, and reverse-direction proposal. Sparse prefix trajectories are retained only for the prespecified group 0. The `path` columns are sample count; three RMS values (original, strong, clipped); baseline lower bound reported by the strong method; actual improvement; improvement lower bound; and correction energy.

## Full check and voice records

```powershell
python -B -X utf8 replay.py --synthetic
```

This replays the 22 successful records that do not require original WAV files. To replay all 23, also provide `CERT_AUDIO` pointing to a flat directory containing the 72 WAV files listed in [sources.json](../round3/results/sources.json), defaulting to repository `runs/echo-lms-data`. Each SHA-256 is verified before a file is read. Audio is not distributed in the research archive and is not downloaded automatically.

- The 60 spoken-digit samples come from [FSDD v1.0.10](https://github.com/Jakobovski/free-spoken-digit-dataset/tree/v1.0.10/recordings), with the naming pattern `digit_speaker_1.wav`, for digits 0–9 from six speakers.
- The 12 measured responses come from `RIRS_NOISES/real_rirs_isotropic_noises` in [OpenSLR 28](https://www.openslr.org/28/), with file names beginning `air_type1_air_binaural_`. Only the first channel is used, low-pass filtered with 63 points and downsampled by two, then 32 or 2,048 taps beginning eight points before the peak are selected and normalized. Each mixture starts with zero history. See the original sites for data licensing and attribution.

```powershell
$env:CERT_AUDIO = (Resolve-Path -LiteralPath '../../../runs/echo-lms-data').Path
python -B -X utf8 replay.py
python -B -X utf8 audit_voice.py
```

In full mode, `replay.py` automatically performs the voice field audit; running the last command separately merely repeats verification. Expect `Validated 23 successful records. Mismatches []`. The three failure logs are [closed](results/closed.log), [path](results/path.log), and [guard-smoke](results/guard-smoke.log). The invalid source of `closed` is preserved byte-for-byte in [closed.source.txt](results/closed.source.txt), so use `audit_locks.py` to verify the full set. The three failed records do not contribute to scoring. The overwritten same-named voice lower bounds have been reconciled using identical inputs, as described in the [correction record](VOICE_AUDIT.md), without changing original data.

## Timing, figures, and output

```powershell
python -B -X utf8 timing.py
python -B -X utf8 figures.py
python -B -X utf8 brief_en.py
python -B -X utf8 verify_release.py
```

The timing script warms up and repeatedly measures the two group-0 cases, verifies consistency with the frozen values, and does not replace the [original timing record](results/timing.json). The report figures and tables read `dynamic.json`, `prefix-final.json`, `prefix-final.jsonl.gz`, `paired-baselines.json`, `accounting.json`, `timing.json`, and `voice.accounting.json`; the three-sample example is independent of the recorded data. Candidate search need not be rerun. The English brief is rendered directly as vector graphics by `brief_en.py` using ReportLab's bundled Vera font. The generated publication file is the [English PDF](output/pdf/adaptive-filter-output-correction-en.pdf); see also the [full English report](REPORT.md).

`release.py` writes research archives only under the repository's `runs` directory and rebuilds ZIP files from the same files. Verify each archive's root `SHA256SUMS.txt` before extraction. The full archive includes scripts, data, and direct dependencies of the previous-generation program, preserving repository-relative paths but not copying every historical report attachment. The minimal archive contains only the algorithms, usage documentation, demos, and required accounting tables. All checks are local internal replays, not external independent reproductions.
