# Reproducing the experiment

From the repository root, enter `experiments/minimum-modulation-classification/` before running the commands below. Use Python with assertions enabled. The reference system ran Windows 11 x64 on an Intel Core Ultra 7 265KF with CPython 3.12.14 and NumPy 2.3.5. Prediction, simulation and auditing require only NumPy. Plotting also requires Pillow 13.0.0 and a TrueType font. The [environment record](results/environment.json) lists versions and binary fingerprints. The repository base revision at the time of the study was `3601ff81c10ea91dc2c3ef1dda881e42ea4017a9`. The experiment manifests identify the actual files used.

## 1. Run a classifier

For a fresh virtual environment, install the reference packages with `python -m pip install numpy==2.3.5 pillow==13.0.0`. The original run used an existing installation. The following PowerShell commands set the reference environment variables and run two examples.

```powershell
$env:OPENBLAS_NUM_THREADS = '1'
$env:PYTHONUTF8 = '1'
python src/predict.py --explain
python src/predict.py --model tiny
```

Both demonstrations should return label 1, QPSK. Run `python src/predict.py frame.npy --model rmsn` for your own frame. The supported models are `rmsn`, `balanced`, `lag` and `tiny`. Supply one complex vector with 128 or 256 elements. The loader converts the input to `complex128`. It rejects all-zero and nonfinite inputs and requires the largest absolute real or imaginary component to be in the inclusive interval `[2**-450, 2**450]`. It performs no rescaling, synchronization, decimation or equalization. Direct callers must check this range before invoking the compact source. This is a numerical safety guard, not an accuracy guarantee beyond the simulated conditions.

See the [README](README.md) for label order and direct use. Inference needs only the chosen source file and NumPy. The helper for loading, validating and labeling frames is outside the scored implementation. The guard was added after evaluation without modifying frozen source, protocol, seed or predictions. Run `python src/test_predict.py` to exercise the CLI, including both accepted range endpoints and rejected extreme magnitudes.

## 2. Audit the saved results

```sh
python ../../skills/heuristic-discovery/scripts/freeze.py verify --manifest results/protocol.json
python ../../skills/heuristic-discovery/scripts/freeze.py verify --manifest results/shortlist.json
python ../../skills/heuristic-discovery/scripts/freeze.py verify --manifest results/manifest.json
python ../../skills/heuristic-discovery/scripts/check_run.py experiments.jsonl --final
python src/controls.py
python src/audit.py
python src/check_report.py
```

The manifests should cover 3, 14 and 29 files. All 16 planned trials have outcomes, including one early size failure. The controls cover invalid labels and frame counts, exceptions, oversized files, input mutation, execution order, direct DFT comparisons, gain changes and phase rotations.

The prediction audit covers 492 combinations of method and subgroup for the main test and 660 for the stress test. Expect 59,814 correct predictions from `rmsn`. Compared with `radial` it recovers 7,531 frames and loses 2,398. The report checker compares local links, the embedded classifier, numerical tables and headline counts with the source and measurements.

Both [main.npz](results/main.npz) and [stress.npz](results/stress.npz) are compressed NumPy archives readable with `allow_pickle=False`.

| Array | Contents |
|---|---|
| `names` | Method names in prediction order. |
| `keys` | Each row stores length, channel, SNR and true class as strings. |
| `pred` | Unsigned 8-bit labels indexed by method, condition and frame. Main shape is `(12, 144, 512)` and stress shape is `(12, 156, 256)`. |

In the JSON summaries, `accuracy`, `delta` and `vs_chosen` each contain the estimate, lower endpoint and upper endpoint. The differences subtract `radial` and `rmsn`, respectively.

### Provenance of the English release

The [original recorded contract](results/original/CONTRACT.md) is the exact historical text used during the search, verified against its archived manifest. The original submission is retained in the private development archive; the public release carries the experiment evidence instead of the development Git history. The English [contract](CONTRACT.md) is a translation made after evaluation. The archived [protocol](results/original/protocol.json), [shortlist](results/original/shortlist.json), [final manifest](results/original/manifest.json) and [seed record](results/original/seed.json) retain the exact bytes from the original run. The [trial ledger](experiments.jsonl) still refers to the original protocol digest.

The current [protocol](results/protocol.json), [shortlist](results/shortlist.json) and [final manifest](results/manifest.json) verify the translated checkout. Only the contract entry and references to the affected manifests changed. The [current seed record](results/seed.json) binds the same seed to the translated manifest. The [report checker](src/check_report.py) verifies the original seed file by its recorded SHA-256, follows the original nested hashes and checks that every other file record agrees. The translation preserved the original selection, parameters and test frames.

## 3. Replay the final test

```sh
python src/final.py --out ../../runs/minimum-modulation-classification-replay
python src/audit.py ../../runs/minimum-modulation-classification-replay
```

Use a fresh output directory to keep the published results intact. Only the first evaluation used `python src/final.py --new`. That command created the seed file exclusively after the original manifest was locked. Omit `--new` for a replay and retain seed `14111536668472049106`. Each condition derives an independent pseudorandom stream from the seed, frame length, channel ID, SNR and class. The simulator draws fresh symbols, channel parameters and noise for each frame. Changing the number of frames per cell changes the samples.

On the reference machine, the replay reproduced the following SHA-256 digests. Across platforms, small numerical differences in FFTs and transcendental functions can change near-threshold predictions. Compressor versions can also change the archive bytes. If a digest differs, compare the arrays and counts first.

| File | SHA-256 |
|---|---|
| main.npz | `4605c6ea438d2c9e6554a8cd57ec722cc9159dddb15827c0d074a0d7dcc19f53` |
| stress.npz | `28024c1696506e2ecbb97ea0dd784d05edc1d46ebbb2413cf04ad3247c798e66` |
| main.json | `b7673a28f1d9fae885c6320340bc56b97ad76377114a9702a60a8e317e6f5e1b` |
| stress.json | `72c3f1db4975354b0450678c5e3d56b545688fba2ed976afddd6acde4b2bdd2f` |

## 4. Replay the search and selection

```sh
python src/replay_search.py ../../runs/minimum-modulation-classification-dev-replay
```

Choose a new destination. The script refuses to overwrite an existing directory. It copies the search scripts and dependencies, runs every successful branch in isolation, compares 23 generated classifiers byte for byte and checks 25 JSON measurements after removing elapsed times. This replay verifies the recorded decision. Any selection informed by published test errors needs a new independent evaluation.

The fitting, development and selection seeds are 10703, 21811 and 35933. The [replay script](src/replay_search.py) lists the commands in order. The automated replay skips the intentional reconstruction of [trial B's 262-byte failure](results/B-failure.txt). The [trial ledger](experiments.jsonl) gives the hypotheses, commands and falsification criteria. The [simulator](src/channel.py), [evaluator](src/evaluate.py), [selection rule](src/select_model.py) and [candidate identities](results/decision.json) are fixed. The search scripts screen proposed algorithm families locally. No model service is required.

## 5. Regenerate figures, diagnostics and timings

```sh
python src/breakdown.py
python src/diagnose.py
python src/figures.py
python src/benchmark.py
python src/interleaved.py
```

Run the timing scripts in a copy of the experiment if you want to keep the reference timings. They write to [timing.json](results/timing.json) and [interleaved.json](results/interleaved.json). The input seed is 48225 and the interleaving seed is 7103. Both scripts warm up before timing the per-frame average for each batch. System load affects the measurements.

The [subgroup analysis](src/breakdown.py) reads `main.npz` and writes [breakdown.json](results/breakdown.json). The [last-stage diagnostic](src/diagnose.py) reconstructs high-order QAM frames from the original seed. For frames that reached the final comparison, it checks that `C(7)` reproduces the archived decision.

The [plotting script](src/figures.py) reads only [main.json](results/main.json) and [last_stage.json](results/last_stage.json). It writes four PNGs to `figures/`. It looks for Segoe UI, DejaVu Sans or Arial. Set `IQ_FONT` and `IQ_FONT_BOLD` to regular and bold TrueType font paths to override the defaults.

Run `python -m unittest discover -s tests -v` from the repository root for the repository tests. The team that ran the study also performed the replays. Independent third-party replication remains open.
