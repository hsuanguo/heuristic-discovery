# Six-class modulation classification in 256 bytes

Can a single NumPy function identify six modulation schemes from 128 or 256 complex IQ samples?

**Evidence level** — Independently Tested

On 73,728 fresh simulated frames, the [256-byte classifier](src/rmsn.py) reached **81.13% accuracy**. The preselected baseline reached **74.17%** on the same frames. Trials at 5 dB accounted for 95% of the net gain. The study sets a 256-byte limit and makes no claim that any implementation is the shortest possible.

[Report](REPORT.md) · [PDF (9 pages, 121 KB)](REPORT.pdf) · [Contract](CONTRACT.md) · [Reproduction guide](REPRODUCTION.md) · [Search notes](knowledge.md) · [Readable implementation](src/readable.py)

## Choose a classifier

All four files include the complete decision rule, NumPy import and parameters. The source size includes LF line endings. Python and NumPy are separate runtime dependencies. No model files or neural networks are required.

| Use case | Bytes | Overall accuracy | 64QAM recall |
|---|---:|---:|---:|
| [Highest mean accuracy](src/rmsn.py) | 256 | 81.13% | 46.46% |
| [Fewer missed 64QAM frames](src/balanced.py) | 251 | 80.00% | 61.78% |
| [Decision tree without FFTs](src/lag.py) | 211 | 79.29% | 46.23% |
| [Smallest phase-difference variant tested](src/tiny.py) | 154 | 75.74% | 22.26% |

The main test weights six SNR levels from 5 to 30 dB equally. It assumes roughly aligned samples at **one sample per symbol**. At two samples per symbol, the 256-byte classifier reached only 51.55% in a separate stress test. It has no timing recovery or unknown-class rejection. The experiment used simulated data throughout.

## Run a prediction

From this directory, run `python src/predict.py --explain` for a QPSK example or `python src/predict.py frame.npy --model rmsn` for your own frame. To call the function directly, copy `src/rmsn.py` beside your program.

```python
import numpy as np
from rmsn import f

x = np.load("frame.npy", allow_pickle=False)
if x.dtype != np.complex128 or x.shape not in ((128,), (256,)) or not np.isfinite(x).all():
    raise ValueError("Expected a finite complex128 IQ frame")
peak = max(np.max(np.abs(x.real)), np.max(np.abs(x.imag)))
if not 2.0**-450 <= peak <= 2.0**450:
    raise ValueError("IQ frame outside the safe numerical range")
classes = ("BPSK", "QPSK", "8PSK", "16QAM", "64QAM", "256QAM")
print(classes[f(x)])
```

Supply a one-dimensional array of 128 or 256 finite complex128 samples with at least one nonzero value. The numerical guard in the optional [CLI](src/predict.py) requires the largest absolute real or imaginary component to lie in the inclusive interval `[2**-450, 2**450]`. Direct callers must apply the same check before invoking the compact function; it does not contain input validation. This conservative range prevents overflow or loss of the entire RMS scale to underflow; it does not establish classification accuracy outside the simulated gain and channel distribution. The CLI rejects invalid inputs without rescaling them. The integer output indexes the six labels above, starting at zero.

The original experiment contract and the archived PDF describe the frozen study, including its narrower simulated gain range. The numerical guard is a post-evaluation interface clarification outside the measured 256-byte artifact, not a change to the protocol or results.

## Verify the results

Run `python src/audit.py` to recompute counts, accuracies and paired differences from the [main predictions](results/main.npz) and [stress predictions](results/stress.npz). Run `python src/check_report.py` to check the published tables, source and provenance. Neither command repeats the search.

## Contributors

The experiment proposer supplied the six-class problem and the source budget. Codex used Heuristic Discovery to design the simulator, search for classifiers and verify the results.
