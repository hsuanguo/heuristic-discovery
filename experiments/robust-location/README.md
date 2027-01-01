# Robust location with synthetic outliers

**Evidence level** — Evaluated

Does clipping help estimate one scalar from 41 noisy observations? Under
heavy contamination it beat the mean but lost to the median. The candidate
failed the illustrative adoption rule. Both splits have public seeds.

[Report](REPORT.md) · [Retrospective contract](CONTRACT.md) · [Reproduction guide](REPRODUCTION.md) · [Results](results/)

Run the development split from the repository root with Python 3.10+.
```bash
python experiments/robust-location/benchmark.py --split dev
```

The [candidate](candidate.py) and [benchmark](benchmark.py) retain their
original paths for existing commands and the example ledger. The
[paired analysis](src/paired.py) measures uncertainty on development trials.

## Recorded smoke run

Python 3.12, 300 trials per regime, 41 samples per trial. Lower mean squared error is better.

| Split | Regime | Mean | Median | Clipped mean |
|---|---|---:|---:|---:|
| dev | clean | 0.02294 | 0.03978 | 0.02282 |
| dev | mild | 0.27295 | 0.03603 | 0.03678 |
| dev | contaminated | 0.95499 | 0.06043 | 0.14450 |
| public holdout | clean | 0.02442 | 0.03763 | 0.02450 |
| public holdout | mild | 0.24530 | 0.03855 | 0.03541 |
| public holdout | contaminated | 1.12510 | 0.05739 | 0.13332 |

The [development](results/dev.json) and [public holdout](results/holdout.json)
reruns on CPython 3.14.3 match all 18 entries at the precision shown.
