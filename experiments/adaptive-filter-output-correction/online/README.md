# Online output correction for adaptive filtering with cumulative squared-error guarantees

**Evidence level** — Independently Tested

[English PDF](output/pdf/adaptive-filter-output-correction-en.pdf) · [Full report](REPORT.md) · [Research contract](CONTRACT.en.md) · [Reproduction instructions](REPRODUCTION.md)

Without changing the baseline update rule, the proposed method provides a lower bound on cumulative squared-error improvement from startup to any time. This requires the initial value to belong to a calibration confidence region and the true drift and modeling error to remain within specified budgets. Across 512 fixed synthetic channels, the proposed method improved on NLMS with step size 0.35 by 16.57 dB, and exceeded the midpoint method subject to the same energy constraint by 10.61 dB. On whole-segment error alone, RLS without forgetting outperformed the proposed method by 3.23 dB. The common-reference comparison is post-hoc; see the [paired recalculation](results/paired-baselines.json).

- [Statistical calibration](CALIBRATION.md) · [Sample-by-sample proof](THEORY.md) · [Scaling and rounding](PRECISION.md) · [Dynamic proof](DYNAMIC.md) · [Prior-art review](PRIOR_ART.md)
- [Research contract](CONTRACT.en.md) · [Confirmation rules](LOCK.en.md) · [Research notes](knowledge.md) · [Experiment ledger](experiments.jsonl)
- [Reproduction steps](REPRODUCTION.md) · [Voice summary correction](VOICE_AUDIT.md) · [Figure script](figures.py)
- [Demonstration code](GUIDE.md) · [Theoretical boundaries for switching, delay, and precision](BOUNDARY.md)

The experiment retains the previous generation's detector, data sources, and evaluator from the original workspace. Run the full archive from `experiments/adaptive-filter-output-correction/online`; for the minimal archive, run `demo.py` directly in the extracted directory.
