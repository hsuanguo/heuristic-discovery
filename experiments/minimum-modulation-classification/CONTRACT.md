# Experiment contract for six-class modulation classification

This is the English translation of the contract fixed before the search. The [reproduction guide](REPRODUCTION.md) explains how to compare the original records with the English release.

The proposer specified six modulations, 128 or 256 complex IQ samples per frame, a compact algorithm and possible channel impairments. A short MNIST example illustrated how to count source bytes. Codex used Heuristic Discovery to design and run the local experiment. The deliverables are executable functions, trial records and a [report](REPORT.md). External evaluation, hardware implementation and paid training are outside the study. The proposer supplied neither receiver recordings nor an accuracy target. The distributions, comparisons and stopping rules below are choices for this experiment.

## Interface and constraints

- Use compact mode. Each call to `f(x)` receives one finite, one-dimensional NumPy `complex128` array with 128 or 256 elements and at least one nonzero sample. Return a single integer from 0 to 5 for BPSK, QPSK, 8PSK, 16QAM, 64QAM or 256QAM, in that order. The classifier cannot access channel parameters, labels, other frames or simulator state.
- The same function must handle both lengths. The Python file can occupy at most 256 bytes, including imports, the function, normalization, every parameter and all line endings. Only Python built-ins and NumPy numerical operations are allowed. Exclude neural networks, helper files, external weights, cross-frame state and hidden preprocessing. The Python and NumPy runtimes, the input array and the display names of the output labels are outside the byte count. Offline search and fitting are allowed.
- Reject a method without partial credit if it exceeds the budget, raises an exception, modifies its input, omits any frame or returns an invalid shape, type or label. Vectorized screening is allowed during development. Run the actual source files for selection and final evaluation.
- Record warm-call latency and peak traced allocations. Neither latency nor power is an acceptance criterion. The reference environment uses CPython 3.12.14, NumPy 2.3.5 and single-threaded BLAS on 64-bit Windows. Claims about FPGA resources, firmware size or arbitrary raw ADC input fall outside the study.

## Data and baselines

Draw independent, equiprobable symbols, channel parameters, phase and noise for each frame. Never divide one long waveform across splits. The main task uses roughly synchronized single-carrier complex baseband at one sample per symbol. PSK lies on the unit circle. Normalize square QAM by its theoretical mean energy. Draw initial phase uniformly over one turn, frequency offset uniformly within ±0.08 cycles per symbol and gain as $10^u$ with $u$ uniform on $[-0.6,0.6]$.

Balance the Cartesian product of length, class, channel and SNR. Use 5, 10, 15, 20, 25 and 30 dB. Set complex white noise power relative to unit symbol energy before distortion, without rescaling by measured frame energy or class.

1. **Flat channel (`flat`).** Apply the gain, phase, offset and noise described above.
2. **Mixed impairments (`mix`).** Include smooth compression $x/\sqrt{1+a|x|^2}$ with $a$ uniform on $[0,0.08]$, a one-symbol delayed complex echo with magnitude uniform on $[0,0.12]$, and a raised-cosine pulse with roll-off 0.35. Vary initial timing within ±0.06 symbols and clock drift within ±100 ppm. Add a conjugate image at the receiver with magnitude uniform on $[0,0.04]$. Draw the phases of complex coefficients independently and uniformly.
3. **Stress tests.** Evaluate 0 dB, noiseless alignment, severe distortion, two samples per symbol, phase noise and shifted SNR values separately. Exclude these tests from model selection. The exact ranges and implementation are fixed in [channel.py](src/channel.py).

Implement three compact decision trees locally. Use power-spectrum peaks and envelope dispersion with one of three QAM rules based on the normalized fourth moment, the inner-ring fraction or a radial projection. Fit each on `fit` and measure it on `dev` before searching for new structures. Select the valid baseline with the highest development accuracy, breaking ties by source size. Use a larger statistical classifier for diagnosis only. Investigate confusion between 64QAM and 256QAM and between PSK and QAM at low SNR. Revise the hypotheses if the errors point elsewhere. See the [report](REPORT.md) for the relationship to prior work.

## Selection, budget and freeze order

- Generate 96 frames per cell for `fit` and 128 for `dev` with seeds 10703 and 21811. Repeated inspection of `dev` is allowed. Fix the shortlist before a single selection run on `check` with 192 frames per cell and seed 35933. Apply the rule below once, without refitting. Keep all development and selection data separate from the final test.
- Maximize the arithmetic mean of the 144 cell accuracies. Among eligible finalists within 0.10 percentage points of the top selection score, choose the shortest source, then the higher accuracy, then the name in alphabetical order. Retain useful alternatives with different accuracy, size or computational cost. Report class, length, channel and low-SNR results separately. Do not use subgroups to choose the winner. There is no 95% accuracy requirement.
- Record SHA-256 hashes for the final candidate, baseline, evaluator, simulator and rules. Only then draw a fresh seed from the operating system and record it. Generate 512 frames per main cell and 256 per stress cell. Estimate the variance of the paired correctness differences separately in each cell, weight cells equally and report a two-sided 95% normal-approximation interval. Include counts for perfect results. Claim an improvement only if the lower bound for the primary comparison exceeds zero. All other intervals are descriptive.
- Reveal the final results after evaluation. No independent referee or third-party replication is part of this experiment. Any algorithm change informed by these results requires a fresh test.
- Run the search on a local CPU, comparing multiple structures and ablations. Stop after two distinct mechanisms fail to yield meaningful gains or when diagnostics rule out the remaining feasible directions. Cap the search at 16 development batches or two hours of computation, with separate time for verification and writing. Keep oversized methods for diagnosis only and record failures.

Use the repository's `freeze.py` to lock the contract and evaluation files before comparisons. The [trial ledger](experiments.jsonl) and [reproduction guide](REPRODUCTION.md) record the commands.
