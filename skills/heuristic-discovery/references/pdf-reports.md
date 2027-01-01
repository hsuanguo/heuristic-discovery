# PDF reports

Use the task's `REPORT.md` and recorded figures as the source for `REPORT.pdf`.
Both editions describe one experiment, including negative findings and missing
evidence. Preserve the evidence level, units, denominators, uncertainty, adoption
decision and limitations. Rebuild after edits without repeating the search.

## Choose an export path

Use an existing local workflow when it handles the report well. For example,
a task-specific ReportLab script can draw plots directly from the measured
values. Save custom build code with the task. Keep text searchable, equations
typeset and charts sharp at high zoom. Prefer SVG for line plots and diagrams.
Use PNG for raster data. Check file size against the user's budget. Avoid
rasterizing entire pages to fix a formula.

The optional [local exporter](../scripts/render_report.py) reads GitHub
Flavored Markdown, including dollar-delimited math, pipe tables, code blocks
and local figures. Pandoc converts the source to Typst, which typesets it with
the [bundled print style](../assets/report.typ). No model or remote rendering
service is needed. Use an authorized environment with Python 3.10+, Pandoc
and the `typst` Python package. If Pandoc is absent, the `pypandoc-binary`
wheel includes it. These tools are optional for the rest of the skill.

Run the following from the repository root in a virtual environment. Replace
`experiments/my-task` with your task directory.

```sh
python -m pip install pypandoc-binary==1.17 typst==0.15.2
python skills/heuristic-discovery/scripts/render_report.py experiments/my-task
```

For an installed skill, use its actual script path and pass the task directory.
The exporter writes `REPORT.pdf` next to `REPORT.md`. It uses the first
level-one heading as the PDF title. It never edits the source
or fetches remote figures. Keep each image inside the task and use a relative
path. Add `--replace` only to update a known generated PDF. A failed conversion
leaves the prior copy intact. Treat it as stale until the new export passes.

For a PDF that will travel separately, pass `--base-url` with the published
directory containing `REPORT.md` so relative links to code and results resolve
online. Prefer a known revision containing those files. Without that option,
relative links depend on the viewer and the accompanying directory. Avoid
local absolute paths, credentials and unverified publication URLs.

## Review before delivery

Read the first page in isolation. Apply the [comparison guide](reporting.md).
The main contribution, strongest comparable alternative, measured gap or
theorem, and a practical limitation should all fit on that page. Keep
essential table headings and rows together. Put navigation and history later.

1. Check the source against the ledger and measurements. If GitHub will display
   it, inspect math there when possible. Prefer ordinary sums, fractions and
   defined symbols over `\operatorname`, which GitHub can reject. Avoid `\,`
   where Markdown would turn it into a comma. Verify signs and subscripts.
2. Open the PDF or render every page with a local viewer. For example, run
   `pdftoppm -scale-to 1400 -png REPORT.pdf page` in a temporary copy.
   Inspect math, minus signs, scripts, non-Latin glyphs, long code lines,
   page breaks, figure captions and table headers. Repair clipping, missing
   glyphs, or misleading axes and regenerate. Text extraction alone cannot
   establish that the layout works.
3. Check the title, evidence level, key numbers, tables, decision and limitations
   in both editions. Test the links to code, data and reproduction instructions.
   Record the export command, dependencies, versions and any custom fonts in
   the reproduction guide. For byte-identical exports, avoid path-dependent
   resource names and timestamps. Try a second output directory. Check all
   rendered pages even if two files have the same hash. Distinguish checks
   performed from those unavailable.
4. For community work, keep the editable source and link both files from the
   task README and the experiment index. Use relative paths such as
   `[PDF](REPORT.pdf) · [Markdown](REPORT.md)`. For a PDF-only handoff, share
   the verified PDF alone. Keep the research records available for later review.

If a renderer fails, inspect the error, correct the source or try another
available local renderer. If export remains blocked, give the verified Markdown
and explain what failed. Do not link a missing, stale or unreadable PDF.
