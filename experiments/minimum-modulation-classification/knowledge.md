# Search notes for six-class modulation classification

Trial IDs follow the [experiment ledger](experiments.jsonl). All comparisons use the same [synthetic channels and independent sampling rules](CONTRACT.md).

## B, B2, R, G — Fitting and development

- **B and B2.** The first inner-ring baseline took 262 bytes and failed the size check. After shortening an equivalent expression, we chose `radial` as the baseline. Across the 5 dB subset of the 18,432 development frames, it achieved only 16.44%. Most PSK frames took the wrong branch at the first decision.
- **R and G.** A larger model reached 81.72%, suggesting room for improvement within a much smaller representation. That model exceeded the source budget. Checking the second harmonic first corrected 512 BPSK errors on the development set. A small-radius fraction brought accuracy to 78.60%. Most remaining errors involved QAM order or PSK at low SNR.
- The amplitude standard deviation and fourth moment appeared to supply complementary information. We next tried ratios of standard deviations, low-order differences and nonlinear radial projections. Only `fit` and `dev` had been inspected.

## P, C, A, O — Fitting and development

- **P and C.** Inverse-radius weighting first showed a benefit in P. Writing the weighted sine as sinc produced a 254-byte classifier at 80.90% development accuracy. Replacing its two probes with sines while keeping the PSK rule fixed cost 107 correct predictions.
- **A and O.** A used the fourth harmonic to estimate alignment, then tested the grid along the I and Q axes. Keeping C's PSK rule gave a hybrid with 82.72% accuracy. It was useful for diagnosing QAM errors but exceeded the budget. The compressed `axis` variant achieved 76.64%. Class-specific offsets in O raised that to 78.63%.
- We next investigated noisy high-order QAM and the radial decision rule. Neither the selection set nor the final test had been used.

## I, D, F, L, H, M — Fitting and development

- **I.** A likelihood reference with known flat-channel parameters and noise level achieved 72.27% at 5 dB. This result describes the flat development channel. It gives no theoretical upper bound for other channels.
- **D, F and H.** Using the mean amplitude scale and length-dependent spectral thresholds gave a small gain at 5 dB but did not beat C overall. F incorporated the cosine rule from D into constellation alignment. H weighted angular harmonics with oscillating radial functions. Neither beat C.
- **M.** C had low 64QAM recall. Adjusting two thresholds raised the lowest class recall from 44.66% to 59.77%. We kept this alternative.
- **L.** Adjacent phase differences and radii gave two useful options. The 154-byte `tiny` minimizes size among the tested variants. The 211-byte `lag` avoids FFTs with a smaller accuracy loss. Neither beat C. We stopped fitting and proceeded to a single selection run on `check` under the prespecified rule.

## V, T — Selection and independent testing

- **V.** Across 27,648 selection frames, `rmsn` made 30 more correct predictions than `sinc`. The difference of 0.1085 percentage points just exceeded the 0.10-point margin for preferring shorter code. We selected `rmsn` and did no further fitting.
- **T.** We drew a fresh 64-bit seed after locking the final manifest. The main and stress tests contained 73,728 and 39,936 independent frames, respectively. We kept the selected classifier after seeing the results. A same-machine replay matched all four data-file hashes.
- The 256-byte `rmsn` reached 81.13%. Its advantage over the 254-byte `sinc` remained within sampling uncertainty. Relative to `radial`, the primary classifier gained 5,133 correct predictions, with 4,877 coming from 5 dB. The 251-byte alternative retained 61.78% recall on 64QAM.
- Receiver recordings, high-order QAM at low SNR and symbol timing remain open questions. Any further development using these results requires fresh independent evaluation data.
