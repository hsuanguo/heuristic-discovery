# Research notes

## Findings and limits
- The previous certificate found no live violation of a tolerance of .05 in 512 final motion windows, despite every true RMS exceeding it. These old observations are exposed. See [prior study](../mismatch/certificate/REPORT.md).

## Rejected or untested explanations
- A small signed mean can come from cancellation or the transient occupying only a small fraction of a window. The two possibilities imply different repairs.

## Open bottleneck
- Can an error lower bound have power for transient prediction errors without assuming a fixed unknown system?

## Next decision
- Matched probes of the original certificate and its shorter windows. Then remove one failing step per comparison.

## Evaluation history
- Development streams and any independent test used for selection must remain identified in the event ledger. No fresh group has yet been created at the time of this note.

## 2027-01-01 · Closing notes

- `probe` showed that the first 128 rows of each half-window account for about 86% of the error energy. `angular`, `pairs`, and `shape` did not recover sufficient detection power under the original assumptions. `neighbor`, `folds`, and `prior` showed that some outside or historical prediction information can be used at the cost of additional independence assumptions. None was treated as a replacement under the original conditions.
- The near-zero numerical errors in `path` were fixed through direct refitting in `switches`. `refine` splits only cells that can currently affect the lower bound. The single blockwise direction in `water` lost evidence; `exchange` improves the lower and upper bounds iteratively using single-jump atoms in the total-variation ball. `track-smoke` checks integration.
- `closed`, following `tube`, failed during generation, and its source was archived unchanged. `radius` uses a uniform spherical event on the true disturbance and a residual self-consistency equation. `prefix` and `box` exploit the common initial value to reduce the cost of cumulative correction. `algebra`, `counts`, and `stress` provide regression checks for cross-language behavior, integers, and undeclared jumps. The old `guard-smoke` driver omitted fields; `guard-io` fixed this using the same development seed.
- Both independent sets `dynamic` and `prefix-final` are fully exposed. New designs require a separate, untouched experiment. General alarms failed to meet the threshold. Delayed correction passed when a credible total-variation bound was available, but was sensitive to timing. The strong sample-by-sample rule after calibration also passed; undeclared jumps caused severe failures. `voice` used previously exposed speech; see [VOICE_AUDIT.md](VOICE_AUDIT.md) for the field correction.
- Post-hoc accounting using saved feasible paths showed 337 random-switch groups and 511 ramp groups cannot be reliably flagged under the present assumptions. Additional iterations cannot resolve this non-identifiability. Detection rates under switch-count assumptions do not directly translate into correction gains. See [BOUNDARY.md](BOUNDARY.md) for certifiable error, correctable error, first separation, and necessary precision.
- The next discriminating validation is to independently bound drift and tail output defects through physical measurement, then test coverage and action frequency on entirely new long-tail recordings. Do not default to zero variation without a reliable budget.
