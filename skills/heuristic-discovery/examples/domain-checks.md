# Examples of domain-specific evaluation contracts

These optional examples illustrate how to apply the general discovery workflow
to different problems. They are proposed evaluation patterns, not required
checks, a complete list of domains, or pre-verified benchmark results.
Derive a new contract from the actual problem and its literature rather than
copying an example's metrics, assumptions, or baselines.

## Online tracking and streaming signals
- Specify detector/input provenance and feature extraction, frame availability, lookahead (zero for strict online), initialization, output commitment and latency. Historical state and causal re-identification are allowed; future-derived calibration and offline interpolation are not.
- For identical raw prefixes with differing suffixes, regenerate every upstream observation, compare emitted outputs on the identical prefix, including discrete identities; declare numeric tolerance first. Include a deliberately acausal negative control. Changing only a cached tail cannot prove the cache was generated causally.
- Separate fixed-input association comparisons from end-to-end tracking. Measure HOTA, IDF1, identity switches, runtime, and results by scene. No official benchmark submission without explicit authorization.

## Two-tone super-resolution and numerical estimation
- Declare signal model, sample budget, sampling interval, frequency range, complex/real observations, phase/amplitude distribution, noise model and SNR convention. Do not grant the candidate true tone count or nuisance parameters unless allowed to all baselines.
- Compare estimators under identical observations and resource limits; include appropriate periodogram, parametric/subspace and likelihood-based baselines where supported by the model.
- Report frequency-matching error (permutation invariant), resolution probability under a predeclared definition, bias/variance, outliers, runtime, and stratified results across separation/amplitude ratio/SNR. If a resolution threshold is specified, report both detected and missed cases.
- Distinguish a CRLB for a specified locally unbiased model from global performance under model mismatch or low-SNR ambiguity.
- Use independent test noise realizations and stress tests outside the tuning grid. No universal SOTA claim from one favorable synthetic condition.

## Compact vision classifiers
- Freeze preprocessing and train/development/test split. Declare allowable libraries and weights. Evaluate source bytes and encoded parameters with the same accounting boundaries for all candidates; report external dependencies separately.
- Compare generalization to shifts/noise, accuracy and latency. Compression and accuracy are separate objectives; do not turn test examples into fitting data.
- Symbolic regression can search expressions; numerical optimizers can fit coefficients. A no-neural-at-runtime constraint is distinct from no neural network or gradient fitting during discovery.

## Robot and control policies
- Declare simulator, allowed observations, actuators, bounds, timing, initialization, task success criteria and exact baseline conditions.
- An agent can derive its own discovery score while keeping the official evaluation objective unchanged. Explicitly state which feedback is used and whether observations are measured or privileged.
- Compare on matched initial states, and test unseen disturbances, contact/friction/mass variation and model mismatch.
- Open-loop control may be adequate for a constrained simulation but does not demonstrate disturbance rejection. Do not claim real-hardware safety or sim-to-real transfer without authorized physical tests.
