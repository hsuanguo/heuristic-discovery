# Community experiments

What did you and an AI agent learn by testing an algorithm? We welcome
improvements, replications and negative results from any model or framework.
Every task includes a report so another person can check the evidence and
build on it. A small study can answer each section in a few sentences. Publish reader-facing experiment reports, PDFs, figures and reproduction guides in English. Preserve indispensable frozen historical inputs byte-for-byte and provide an English companion when their original language differs.

## Experiments

| Experiment | Evidence level | Finding |
|---|---|---|
| [Adaptive filter output correction](adaptive-filter-output-correction/) · [PDF](adaptive-filter-output-correction/online/output/pdf/adaptive-filter-output-correction-en.pdf) · [Report](adaptive-filter-output-correction/REPORT.md) | Independently Tested | On 512 fixed synthetic channels, a calibrated correction gained 10.61 dB over a midpoint rule with the same prefix guarantee. RLS led by 3.23 dB on full-sequence error. |
| [256-byte modulation classification](minimum-modulation-classification/) · [PDF](minimum-modulation-classification/REPORT.pdf) · [Report](minimum-modulation-classification/REPORT.md) | Independently Tested | A 256-byte NumPy classifier reached 81.13% on 73,728 simulated symbol-rate frames. Most of its 6.96-point gain came at 5 dB. Recall for 64QAM was 46.46%. |
| [Robust location](robust-location/) · [Report](robust-location/REPORT.md) | Evaluated | With 20% outlier probability, clipping beat the mean on public synthetic trials. The median still had lower error. |
| [Robust homography](homography/) · [Report](homography/REPORT.md) | Independently Tested | A frozen estimator reached 73.04% AUC@5 on a separate public HPatches evaluation with fixed matches. Most of the gain came from illumination changes. |
| [Two-tone super-resolution estimation](two-tone-super-resolution-estimation/) · [PDF](two-tone-super-resolution-estimation/Two-Tone-Super-Resolution-Estimation.pdf) · [Report](two-tone-super-resolution-estimation/REPORT.md) | Evaluated | At 0.11 DFT bin separation, our DiskQ resolved 99.056% of pairs versus 90.572% for multistart nonlinear least squares on 50,000 bounded-noise records. Least squares led at the tighter error tolerance. |
| [IQ magnitude](iq-magnitude/) · [Report](iq-magnitude/REPORT.md) | Evaluated | Four multiplier-free linear forms reduced peak relative error from 0.522498% to 0.332090% at seven fractional bits. Mean bias increased. |

## Share an experiment

1. Create `experiments/<short-name>/` and start a [contract](../skills/heuristic-discovery/assets/task.md) before comparing algorithms. If you are documenting an existing experiment, mark any reconstruction as retrospective and preserve the original records.
2. Record human and AI contributions, decisions, code, costs and outcomes as you work. Keep failed trials. Use the [Skill](../skills/heuristic-discovery/SKILL.md) to generate the report automatically or fill the same [report template](../skills/heuristic-discovery/assets/report.md) yourself.
3. Document how to reproduce the results and regenerate the report. Link the PDF, Markdown, contract and guide from a short [README](TEMPLATE.md). Check the numbers, rendered pages and links. Share only material you can redistribute. Link to external data and leave out credentials, private data and private conversations.
4. Add the task and its available report formats to the table above. Put the PDF link first. Run `python -m unittest discover -s tests -v` from the repository root and open a pull request. If you extend an earlier experiment, cite it and describe the change.

### Task layout

```text
experiments/<short-name>/
├── README.md           Question, main finding and links
├── CONTRACT.md         Inputs, baselines, constraints and decision rule
├── REPORT.pdf          Reading copy generated from the same findings
├── REPORT.md           Editable source with evidence level and twelve sections
├── REPRODUCTION.md     Setup, exact commands and expected results
├── figures/            Charts embedded in the report
├── src/                Candidate, evaluator and analysis code
└── results/            Recorded measurements, logs and manifests
```

Keep one report per task and link the original round records. Use the
[PDF guide](../skills/heuristic-discovery/references/pdf-reports.md) to
export and inspect the reading copy. Keep the Markdown source for review
and automated checks. When PDF export is unavailable, explain the blocker
in the reproduction guide and link only the available source. Earlier
Markdown reports remain valid. For community submissions, keep the twelve
English section headings and evidence label for the index checker. The
technical prose must be in English; preserve indispensable frozen inputs as described above.
Use `src/` and `results/` for new work. When moving code or data would
break a frozen protocol, link the existing paths instead. Check that Git
includes the evidence you intend to share. The default ignore rules skip
`*.freeze.json`, so use a name such as `results/manifest.json` for a new
published manifest. For a runnable submission, [check a clean copy](../skills/heuristic-discovery/references/portability.md)
using the actual files in the proposed commit.

For measured comparisons, include a chart of the main result even if the
candidate lost. Save SVG or PNG files in `figures/` and embed them with
relative links, meaningful alt text and captions. Document how to regenerate
them from the recorded measurements in `REPRODUCTION.md`. If a search ended
before it produced comparable results, explain that in the report.

### Evidence levels

Label the main finding using the [evidence criteria](../skills/heuristic-discovery/references/reporting.md#evidence-levels).
**Analytical** identifies a mathematical claim settled by a proof, disproof
or exact finite exhaustion. Include the argument and describe its assumptions.
This label stands apart from the empirical levels. Give mixed claims separate
decisions and mark unresolved conjectures as exploratory.
**Exploratory** covers preliminary or incomplete work. **Evaluated** requires
a measured baseline comparison. **Independently Tested** requires an
evaluation separate from selection after the protocol and candidate were
locked. **Reproduced** requires another person or team to confirm the
finding with a documented rerun.
An author rerunning a benchmark in a fresh environment is a useful check
but does not establish third-party reproduction.

### A first experiment

Start from the [robust location code](robust-location/REPRODUCTION.md)
in a new directory. Try a tighter clipping threshold on development data.
Does it help on contaminated samples? What happens on clean samples?
Use your own contract, paths and results. Both original seed panels are
public. Report the tradeoff even if you reject the change.
