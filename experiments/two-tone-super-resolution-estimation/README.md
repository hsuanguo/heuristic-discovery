# Two-tone super-resolution estimation

**Evidence level** — Evaluated

[Full paper](REPORT.md) · [English PDF](Two-Tone-Super-Resolution-Estimation.pdf) · [Experiment contracts](CONTRACT.md) · [Reproduction](REPRODUCTION.md)

**We propose DiskQ to resolve two tones only 0.11 DFT bin apart.**
At 100 MHz, one Fourier bin spans 1.818 MHz with 55 samples.
The two frequencies are 200 kHz apart. DiskQ integrates over plausible
signals under a bounded-noise model and chooses a pair of frequency estimates
to maximize the weight of joint hits.

**DiskQ resolved 99.0896% of pairs** on 550,000 independent simulated records
with uniform disk noise. Both errors had to be below 100 kHz. The shortest
fixed length confirmed to reach 99% was 55 samples. The result at 54 samples
remains open.

### How does DiskQ compare with established methods?

| Noise | Both errors below | FB-ESPRIT | Multistart NLS | **DiskQ (ours)** | DiskQ − NLS |
|---|---:|---:|---:|---:|---:|
| Disk | 100 kHz | 88.340% | 90.572% | **99.056%** | **+8.484 pp** |
| Gaussian | 100 kHz | 88.254% | 90.604% | **93.590%** | **+2.986 pp** |
| Disk | 20 kHz | 59.864% | 61.830% | **60.442%** | **−1.388 pp** |
| Gaussian | 20 kHz | 59.742% | 62.050% | **50.136%** | **−11.914 pp** |

These [matched comparisons](sample-study/nls.md) use a separate set of
50,000 simulated signals per noise law. Multistart nonlinear least squares
(NLS) and forward-backward ESPRIT are local implementations. DiskQ
leads at half the tone separation, while NLS leads at the stricter
20 kHz tolerance. A published SOTA ranking remains unverified.

![The first paired waveform has one broad Fourier peak. DiskQ estimates both frequencies inside it.](figures/resolution.svg)

- [Fixed, adaptive and calibrated sampling](sample-study/README.md) includes raw counts, replication commands and the necessary sample bound.
- [Ten-sample mixture](src/est/plan.md) includes a frozen primary rule and a [statistical upper bound](src/check/theorem.md).
- [Selected conditions from He et al.](paper-comparison/README.md) include independent reruns of the earlier SoftBox rule and classical controls.

## Deployment and reproduction

Use the [checked deployment wrapper](deploy.py) for new inputs. It rejects
unsafe waveforms before normalization. For the blind estimators, each record's
largest absolute I or Q component must be between `2**-450` and `2**450`
inclusive. The [build and examples](REPRODUCTION.md#checked-deployment)
cover shapes, units, calibration and prefix checks.

The wrapper was added after evaluation. All reported results use the
frozen code. The original study plans remain unmodified in the archive as
historical evidence. [English protocol translations](sample-study/README.md#study-protocols)
and the derivations are available alongside the English paper and PDF.

From this directory, check the archived results and figures with Python 3.10+.

```sh
python src/audit_results.py
python src/audit_samples.py
python paper-comparison/check_results.py
python src/figure.py --check
```
