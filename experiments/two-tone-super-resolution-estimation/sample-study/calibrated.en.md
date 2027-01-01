# Supplementary experiment: known weaker-tone amplitude

English translation of the [frozen original protocol](calibrated.md). The original bytes and hash remain authoritative.

Provide the additional calibration information that the weaker-tone amplitude is fixed at 1. The algorithm does not use the true frequencies or gap and does not normalize the signal. Separate this from the gain-invariant blind test. Use a fixed 48 points and 200 kHz as the sole primary test, one million new waveforms, and a two-sided exact 95% interval. Other lengths and mismatch tests multiplying the entire IQ record by a specified gain are supplementary descriptions, with intervals computed separately for each group. The mismatch makes the nominal weaker-tone amplitude used by the receiver differ from its actual amplitude; the signal-to-noise ratio is unchanged.
