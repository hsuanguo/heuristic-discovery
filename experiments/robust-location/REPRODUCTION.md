# Reproduce the robust location experiment

Use Python 3.10+ from the repository root. The scripts use only the standard
library. The [original table](README.md#recorded-smoke-run) used Python 3.12.
The JSON reruns used CPython 3.14.3 on Windows AMD64.

## Run the benchmark

Start with an unused manifest name. The freeze helper refuses to overwrite
an existing manifest. Keep the same name in the freeze and holdout commands.

```bash
python experiments/robust-location/benchmark.py --split dev
python skills/heuristic-discovery/scripts/freeze.py freeze --manifest demo.freeze.json experiments/robust-location/benchmark.py experiments/robust-location/candidate.py skills/heuristic-discovery/scripts/freeze.py
python experiments/robust-location/benchmark.py --split holdout --manifest demo.freeze.json
```

Compare the two JSON outputs with [dev.json](results/dev.json) and
[holdout.json](results/holdout.json). Check that each reports 300 trials
per regime, 41 observations per trial and `test_is_secret: false`. Compare
all scores to five decimal places for the historical smoke check.

The [ledger](../../skills/heuristic-discovery/assets/experiments.jsonl.example)
records SHA-256 digests for the candidate and evaluator with Git's LF line
endings. The local manifest hashes the actual checkout bytes, including
line endings. A change after freezing should stop the holdout run.

## Regenerate the figure

The [plotting script](../render_figures.py) reads [dev.json](results/dev.json)
and [holdout.json](results/holdout.json) directly. It writes
[error.svg](figures/error.svg) without running the estimators. Add `--check`
to compare the saved figure with a fresh rendering without writing files.

```bash
python experiments/render_figures.py robust-location
```

## Check the analysis

```bash
python experiments/robust-location/src/paired.py
python skills/heuristic-discovery/scripts/check_run.py skills/heuristic-discovery/assets/experiments.jsonl.example --final
python -m unittest discover -s tests -v
```

The first command regenerates the development trials, prints the number
of estimates changed from the mean and the paired differences and standard
errors in the [report](REPORT.md#results). The ledger checker expects one
closed trial. The [demo tests](../../tests/test_demo.py) exercise failure
handling, input isolation and manifest checks.

For a new candidate, use fresh output files and a new manifest. Both seed
panels here are public, even after a successful freeze check.
