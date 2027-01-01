# Six-class modulation classification in 256 bytes

**Evidence level** — Independently Tested

## Abstract

A [256-byte NumPy function](src/rmsn.py) classified **59,814 of 73,728** independently generated IQ frames correctly. Its accuracy was **81.13%**, compared with **74.17%** for the strongest preselected compact baseline on the same frames. The gain was **6.96 percentage points** with a paired 95% confidence interval of 6.76–7.16 points. We fixed the algorithms, evaluator and selection rule before drawing fresh symbols, channels and noise. The team that developed the classifier ran the test. Third-party replication remains open.

**Most of the gain came from PSK at 5 dB.** The main weakness was 64QAM. When missed 64QAM frames are especially costly, the [251-byte alternative](src/balanced.py) raises recall from 46.46% to 61.78% at 80.00% overall accuracy. All results come from simulation. The main test assumes one roughly aligned sample per symbol.

## Problem

The [contract](CONTRACT.md) requires one function to handle frames of 128 and 256 complex samples. Its only input is a finite, one-dimensional `complex128` array with at least one nonzero value, drawn from the specified gain and channel distribution. This is not a guarantee for arbitrary finite floating-point magnitudes. The output is an integer from 0 through 5 representing BPSK, QPSK, 8PSK, 16QAM, 64QAM or 256QAM, respectively. The six classes have equal weight. The classifier receives no gain, frequency offset, noise level, timing information, labels or other frames.

The 256-byte limit covers the entire source file, including imports, function body, constants and LF line endings. Neural networks, external tables and hidden preprocessing are excluded. The interpreter, NumPy and input buffer are outside the budget.

The objective is mean accuracy over 144 equally weighted conditions. During selection, implementations within 0.10 percentage points of the top score compete on size first, then accuracy, then name. There is no 95% accuracy target. A positive lower bound on the paired 95% interval against the preselected baseline is required to claim improvement on the independent main test.

## Related Work

[Su and Kosinski (2003), Figure 17](https://its.ntia.gov/umbraco/surface/download/publication?reportNumber=2003+ISART+03-401+Su.pdf#page=5) discuss combining spectral peaks of squared and fourth-power signals with envelope statistics. Here we search all frequency bins at complex baseband and use the same squared-magnitude weight for both phase harmonics.

[Aslam, Zhu and Nandi (EUSIPCO 2011)](https://www.eurasip.org/Proceedings/Eusipco/Eusipco2011/papers/1569422149.pdf) studied genetic programming and the Fisher criterion for distinguishing 16QAM from 64QAM in equalized signals with white noise. Their feature-combination approach motivated our local search. We implemented all baselines locally and compare only methods evaluated on our own frames.

## Human–AI Collaboration

The proposer supplied the six-class IQ task, possible operations, channel impairments and a compact-code example. Codex used Heuristic Discovery 0.4.0 to specify the simulator and data splits, propose features, implement the search, verify measurements and prepare this report using the repository template. The work ran locally without MNIST weights, external training data or paid services.

## Discovery Process

The [trial ledger](experiments.jsonl) and [search notes](knowledge.md) record hypotheses, commands, failures and decisions. The development set contained 18,432 frames. None contributed to the final score.

| Trials | Evidence and decision |
|---|---|
| B, B2 | The evaluator rejected the [first inner-ring tree](results/B-failure.txt) at 262 bytes before scoring. Shortening the PSK branch without changing its decisions yielded [three valid baselines](results/base_dev.json). The fourth moment scored 65.16%, the inner-ring fraction 69.48% and the radial cosine 74.30%. We chose the radial cosine as the primary baseline. |
| R, G | A [larger diagnostic model](results/reference.json) with 38 statistics and 53,388 floating-point coefficients reached 81.72% but exceeded the budget. At 5 dB the compact envelope test rejected almost every PSK frame too early. [Checking the second harmonic first](results/gates_dev.json) raised accuracy to 77.08%. Using the fraction of small radii raised it to 78.60%. |
| P, C | A [search over frequencies, powers and weights](results/projections.json) highlighted small-radius samples. Expressing a sine weighted by inverse radius as a sinc and combining two standard deviations produced a [254-byte classifier](results/combine_dev.json) at 80.90%. |
| A, O, F, H | An [axis-based detector after frequency and phase correction](results/alignment.json) reached 82.72% in an oversized hybrid. The compact version fell to 76.64%. [Class offsets](results/bias_dev.json) reached 78.63%, [restoring a radial term](results/fold_dev.json) reached 79.60% and [weighted angular harmonics](results/angular_dev.json) peaked at 80.24%. None of these compact variants beat C. |
| I | A [likelihood reference](src/ideal.py) used the true phase, gain, frequency offset and SNR for a flat-channel diagnostic. Its [development accuracy](results/ideal_dev.json) was 72.27% at 5 dB. Even with those parameters available, short frames were often ambiguous. |
| D, L, M | [Length and scale adjustments](results/adapt_dev.json) helped in some low-SNR conditions but did not beat C overall. [Phase differences](results/compact_dev.json) yielded 154- and 211-byte options. [Adjusting two thresholds](results/balance_dev.json) improved the lowest class recall from 44.66% to 59.77% on development data. |
| V | The [nine finalists](results/shortlist.json) underwent one selection run. [`rmsn` classified 30 more frames correctly than `sinc`](results/check.json), a difference of 0.1085 percentage points. This just exceeded the preference margin for smaller files. We [selected `rmsn`](results/decision.json) and kept it fixed. |

Trial G screened 1,181,040 combinations using cached features, including proxy scores used only for diagnosis. The shortest branch of L scored 6,328 candidates, with some duplicates. These counts describe search effort, not independent observations. We stopped when several new structures failed to improve consistently on C and we had useful alternatives for size and class recall.

## Method

For a frame of $N$ complex samples, let $\theta_n = \arg(x_n)$ be the phase of sample $n$. Divide each magnitude by the root mean square magnitude of the frame.

$$
r_n = \frac{|x_n|}{\sqrt{\frac{1}{N}\sum_{m=0}^{N-1}|x_m|^2}}.
$$

For each harmonic $k = 2, 4$, compute a 512-point FFT of the sequence $r_n^2 e^{ik\theta_n}$, padding it with zeros. Take the largest magnitude over the 512 frequency bins and divide by $\sqrt{N}$. In expanded form, the peak is

$$
H_k = \frac{1}{\sqrt{N}}\max_{0 \leq j < 512}
\left|\sum_{n=0}^{N-1} r_n^2 e^{i(k\theta_n - 2\pi jn/512)}\right|.
$$

Doubling the phase maps the two BPSK phases to the same angle. Multiplying by four does the same for QPSK. A constant frequency offset shifts the spectral line. Searching all bins accommodates that shift. The fourth harmonic still uses the weight $r^2$, so its spectrum differs from that of $x^4$.

Let $\sigma$ denote the population standard deviation over the frame. The spread statistic $D$ helps distinguish PSK from QAM.

$$
D = \sigma(r^2) - 2.7 \sigma(r).
$$

To distinguish QAM orders, average a sinc function of the normalized radii. Use 1 for the ratio wherever its denominator is zero.

$$
C(a) = \frac{1}{N}\sum_{n=0}^{N-1}\frac{\sin(\pi a r_n)}{\pi a r_n}.
$$

Apply the following rules in order.

1. Return BPSK if $H_2 > 6$.
2. If $D > -0.256$, return 8PSK when $H_4 < 3.5$ and QPSK otherwise.
3. Return 16QAM if $C(3.7) < -0.01$.
4. Return 64QAM if $C(7) < -0.0035$ and 256QAM otherwise.

The two sinc averages probe different parts of the constellation's radial distribution. Phase rotations leave the radius unchanged, even when the rotation varies by sample. Noise, uncertainty in the amplitude scale and distortion blur the differences between classes. The search chose the frequencies and thresholds empirically.

The [complete primary classifier](src/rmsn.py) follows. The file ends with a single LF. Converting to CRLF increases its byte count.

```python
from numpy import*
def f(x):
 m=mean;r=abs(x);r/=sqrt(m(r*r))
 h=lambda k:abs(fft.fft(exp(k*angle(x))*r*r,512)).max()/len(x)**.5
 return 0 if h(2j)>6 else 1+(h(4j)<3.5)if std(r*r)-2.7*std(r)>-.256 else 3 if m(sinc(3.7*r))<-.01 else 5-(m(sinc(7*r))<-.0035)
```

The [readable implementation](src/readable.py) returns all five statistics. The [154-byte variant](src/tiny.py) avoids FFTs. It computes the magnitudes of the second and fourth circular moments of adjacent phase differences, then three negative mean cosines of the radius normalized by mean amplitude. It appends a constant score of 0.16 and returns the index of the largest of the six scores.

## Experimental Setup

The [simulator](src/channel.py) draws equiprobable symbols, channel parameters, phase and noise independently for every frame. All constellations have unit theoretical mean energy. Both channels include random gain and initial phase, complex white noise and an unknown frequency offset uniform within ±0.08 cycles per symbol. The mixed channel also includes nonlinear compression, a one-symbol echo, timing error and clock drift under a finite raised-cosine pulse, and a conjugate image at the receiver. See the [contract](CONTRACT.md) for ranges. SNR specifies noise power relative to unit symbol energy before distortion. Actual signal quality varies across frames.

Two lengths, two channels, six SNR levels and six classes give 144 equally weighted cells. Each cell contains 96 fitting frames, 128 development frames and 192 selection frames. We [fixed the protocol](results/original/protocol.json) before screening and selection. We then locked 29 files in the [final manifest](results/original/manifest.json) before drawing a [new seed](results/original/seed.json). The main test used 512 frames per cell. The separate stress test used 256 per cell. No splits share a source sequence. Every method sees the same frames within a split. The search had access to the simulator and development labels. The final seed was generated locally after the freeze, without an external custodian.

The [evaluator](src/evaluate.py) checks single-frame outputs, input mutation, file size and missing predictions. For absolute accuracy, each observation is a correctness indicator. For a paired difference, it is the difference between two indicators on the same frame. We average the cell means with equal weight. With $n$ frames per cell and unbiased within-cell sample variances $s_i^2$, the standard error across $K$ cells is $\sqrt{\sum_i s_i^2/n}/K$. Each interval extends 1.96 standard errors on either side of the estimate. It captures sampling variation under the specified simulator. Only the preselected baseline comparison is confirmatory. Other intervals are descriptive, without adjustment for multiple comparisons. For cells with zero errors, the normal approximation gives zero width, so we also report counts.

## Results

**The primary classifier got 5,133 more frames right than the baseline.** It corrected 7,531 baseline errors and introduced 2,398 new errors. The 5 dB group alone contributed 4,877 of the additional correct predictions, about 95% of the net gain. The [frame-level predictions](results/main.npz) and [group summaries](results/main.json) preserve the paired results for all 12 methods.

![Accuracy by SNR for the primary classifier and the radial baseline. The gain at 5 dB was 39.69 percentage points.](figures/accuracy.png)

**Figure 1.** Each SNR level contains 12,288 frames. The last column gives paired differences and 95% confidence intervals in percentage points.

| SNR | 128 samples | 256 samples | Primary, pooled | Baseline | Difference [95% CI] |
|---:|---:|---:|---:|---:|---:|
| 5 dB | 53.26% | 59.16% | 56.21% | 16.52% | +39.69 [39.05, 40.32] |
| 10 dB | 66.41% | 66.70% | 66.55% | 66.63% | −0.08 [−0.56, 0.39] |
| 15 dB | 80.86% | 83.27% | 82.06% | 80.47% | +1.60 [1.07, 2.12] |
| 20 dB | 89.63% | 92.97% | 91.30% | 91.13% | +0.17 [−0.31, 0.65] |
| 25 dB | 93.10% | 96.40% | 94.75% | 94.56% | +0.19 [−0.21, 0.59] |
| 30 dB | 94.95% | 96.83% | 95.89% | 95.68% | +0.21 [−0.16, 0.59] |
| Overall | **79.70%** | **82.55%** | **81.13%** | **74.17%** | **+6.96 [6.76, 7.16]** |

Accuracy was 82.90% on the flat channel and 79.35% with mixed impairments. A [post hoc sensitivity analysis](results/breakdown.json) found that excluding 5 dB reduced the gain to 0.42 percentage points across 61,440 frames (95% CI 0.21–0.62). At 20–30 dB the primary classifier reached 93.98%, a gain of 0.19 points (95% CI −0.05 to 0.43). The interval includes zero, so a consistent advantage at high SNR remains uncertain.

At 5 dB, the three PSK classes gained 4,998 correct predictions in total. The three QAM classes lost 121. This split explains why the overall gain says little about individual QAM classes.

### Choosing an implementation

| Method | Source bytes | Main accuracy [95% CI] | 64QAM recall |
|---|---:|---:|---:|
| [Fourth moment](src/moment.py) | 227 | 65.00% [64.81, 65.19] | 17.61% |
| [Inner-ring fraction](src/rings.py) | 255 | 69.99% [69.78, 70.19] | 36.74% |
| [Preselected radial baseline](src/radial.py) | 248 | 74.17% [74.02, 74.32] | 43.55% |
| [Compact phase differences](src/tiny.py) | 154 | 75.74% [75.59, 75.88] | 22.26% |
| [Phase-difference tree](src/lag.py) | 211 | 79.29% [79.13, 79.45] | 46.23% |
| [Balanced thresholds](src/balanced.py) | 251 | 80.00% [79.79, 80.20] | **61.78%** |
| [Fixed-scale sinc](src/sinc.py) | 254 | 81.05% [80.89, 81.22] | 45.53% |
| [Primary classifier](src/rmsn.py) | 256 | **81.13% [80.95, 81.30]** | 46.46% |

Every implementation in the table fits the budget. All 12 final methods classified every frame. The closest alternative was the 254-byte `sinc` classifier. The primary classifier made only 54 more correct predictions, with a paired difference interval of −0.025 to +0.171 percentage points. This leaves the two implementations statistically difficult to distinguish. The confusion matrix shows which errors the average hides.

![Row-normalized confusion matrix. The primary classifier labeled 49.06% of 64QAM frames as 256QAM.](figures/confusion.png)

**Figure 2.** The primary classifier got all 12,288 BPSK frames right. It correctly identified 5,709 frames of 64QAM and labeled 6,028 as 256QAM. The balanced variant improved 64QAM recall by 15.32 percentage points (paired 95% CI 14.70–15.94), while 256QAM recall fell from 83.22% to 64.69%. Even the primary classifier had 3.96 points lower 256QAM recall than the preselected baseline.

### Why 64QAM is hard to detect

![The two high-order QAM classes overlap almost completely at 10 dB. At 25 dB most 64QAM frames fall below the decision threshold.](figures/last-stage.png)

**Figure 3.** The [post hoc diagnostic](src/diagnose.py) covers only true 64QAM and 256QAM frames that reached the last comparison. At 10 dB, 243 of 1,923 64QAM frames and 244 of 1,915 256QAM frames fell below the threshold. Those proportions are almost identical. At 25 dB the counts were 1,714 of 2,008 and 228 of 1,977, respectively. The area under the ROC curve (AUC) rose from 0.507 to 0.933.

At low SNR, moving the last threshold alone can easily shift errors from one class to the other. These [conditional distributions](results/last_stage.json) describe the limitations of this particular statistic. They do not bound the accuracy of other algorithms. The diagnostic left all parameters unchanged.

### Stress tests and runtime

The [stress test](results/stress.json) contained 39,936 frames. The rows cover different SNR ranges, so row-to-row differences cannot isolate the effect of a single impairment. The [prediction archive](results/stress.npz) supports comparisons at individual SNR levels.

| Condition | Frames | Primary accuracy |
|---|---:|---:|
| No noise or frequency offset, random initial phase | 3,072 | 98.11% |
| Mixed impairments at 0 dB | 3,072 | 27.25% |
| Strong echo and distortion at 15 and 25 dB | 6,144 | 66.29% |
| Two samples per symbol at 15 and 25 dB | 6,144 | 51.55% |
| Phase random walk at 15 and 25 dB | 6,144 | 87.34% |
| Wider offsets, different pulse and impairment levels at five SNRs from 8 to 28 dB | 15,360 | 79.02% |

The development and selection commands in the ledger took about 273 seconds, including the first failed size check and excluding coding and replays. The 12 methods made 1,363,968 predictions in [108.399 seconds](results/elapsed.json), including simulation and scoring.

The primary classifier uses one or two 512-point FFTs and vector operations linear in frame length. All parameters appear in the source. The table gives [median per-frame time](results/interleaved.json) across 21 interleaved batches of 432 frames and the [largest traced allocation peak](results/timing.json) across 72 calls. We kept the first sequential timing record despite substantial scheduling variation.

| Method | 128 samples (µs) | 256 samples (µs) | Peak bytes, 128 | Peak bytes, 256 |
|---|---:|---:|---:|---:|
| Radial baseline | 31.09 | 34.85 | 15,944 | 20,320 |
| Primary classifier | 56.20 | 65.99 | 13,840 | 16,168 |
| Balanced thresholds | 57.11 | 65.26 | 13,840 | 16,168 |
| Tree without FFTs | 32.01 | 41.07 | 8,904 | 17,096 |
| 154-byte variant | 37.36 | 47.94 | 15,104 | 28,416 |

Timings include warm function calls and loop overhead. They exclude imports, input preparation, disk access and evaluation. Python's `tracemalloc` misses some native library allocations. We did not measure total process memory, power, firmware size or hardware area.

## Ablation Study

![The primary classifier and three variants. Restricting the spectral search to zero frequency caused the largest loss.](figures/ablation.png)

**Figure 4.** The [ablation script](src/ablate.py) replaces one decision rule at a time. Each row uses the same 73,728 frames. Differences in the figure are variant accuracy minus primary accuracy.

- [Checking only zero frequency](src/dc.py) reduced accuracy to 49.40%, a loss of 31.73 percentage points. Searching for the spectral line mattered most under unknown frequency offset.
- [Using only the standard deviation of amplitude](src/spread.py) achieved 77.83%, down 3.30 points. At 5 dB accuracy fell from 56.21% to 33.85%. At 30 dB it rose slightly to 96.37%. Combining both measures of dispersion helped mainly at low SNR.
- [Fixed spectral thresholds](src/fixed.py) also restored normalization by $N$. This variant reached 81.07%, a change of −0.062 points (95% CI −0.110 to −0.014). The effect is too small to explain the main gain.
- The [sine](src/sine.py) and [sinc](src/sinc.py) variants use the same PSK rule. The sinc variant led by 0.77 points (95% CI 0.61–0.93). The QAM frequencies and thresholds were also refitted, so the comparison cannot isolate the contribution of weighting.
- The [balanced classifier](src/balanced.py) changed only the two QAM thresholds in the 254-byte sinc variant. Mean accuracy fell by 1.06 points relative to that variant. A comparison with the primary classifier also includes differences in the PSK peak rule and probe frequencies.

## Limitations

The study contains no over-the-air recordings. It covers independent equiprobable symbols, square QAM, a particular raised-cosine approximation and frequency offsets that remain constant within a frame. The simulator models multipath as a single delayed echo, IQ imbalance as a conjugate image and nonlinearity as smooth compression. Interference, time-varying channels, coding bias, pulse shaping, loss of synchronization and unknown signals can all change the error rates.

At two samples per symbol, a fixed-length frame also contains fewer independent symbols. This stress test cannot separate the two effects. The classifier provides no symbol-rate estimation, timing recovery or unknown-class rejection. Applications must screen all-zero frames, nonfinite values and extreme magnitudes before calling the compact function. The optional [CLI](src/predict.py) rejects frames whose largest absolute real or imaginary component is outside the inclusive interval `[2**-450, 2**450]`, preventing overflow or loss of the entire RMS scale to underflow. Direct callers must apply the same guard. This is a conservative numerical boundary, not a validated accuracy range; the CLI does not rescale the input. The guard was added after evaluation and is outside the scored source budget. The frozen contract, classifier, evaluation code, seed, and numerical evidence are unchanged.

The same team controlled the protocol, implementation and evaluation. The final random seed was generated after the freeze and is now public. Further tuning based on these errors requires a new independent test. The search covered a subset of compact classifiers and establishes no minimum possible source size or global optimum.

## Reproducibility

See the [reproduction guide](REPRODUCTION.md), [environment record](results/environment.json) and [prediction audit](src/audit.py). Run `python src/figures.py` to regenerate the four plots from saved measurements. The original manifests and seed record remain available alongside the English release. The [report checker](src/check_report.py) verifies both sets of records and checks the embedded code and tables against the files.

Negative controls cover oversized implementations, out-of-range labels, input writes, exceptions, nonfinite outputs, missing frames and invalid shapes. On 288 development frames we compared the fast implementation with a direct DFT, checked the independent formula for the shortest variant, changed execution order and tested transformations including phase rotations. Replaying every successful search branch in a new directory yielded 23 byte-identical classifier files and 25 matching JSON measurements after excluding elapsed times. A full evaluation replay reproduced both prediction archives and both summaries byte for byte.

## Conclusion

Choose the 256-byte classifier for mean accuracy, the 251-byte alternative when missed 64QAM frames are costly, or the 211-byte phase-difference tree when FFTs are unavailable. Searching spectral peaks helped under frequency offset, and combining envelope statistics improved low-SNR recognition. High-order QAM remains the main weakness.

A useful next test would collect labeled short frames from several transmitters and receivers. Separate devices and recording sessions across splits, then compare the same waveforms before and after timing recovery.
