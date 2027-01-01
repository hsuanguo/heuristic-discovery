# Four-form IQ magnitude contract

Reconstructed retrospectively from the original experiment and
[verification code](src/verify.py). No pre-run protocol timestamp is available.

- **Input.** One pair of signed 12-bit integers, each in [−2048, 2047].
  Let X be the larger absolute value and Y the smaller.
- **Output.** For each input choose one of four fixed expressions
  `(aX + bY) / 128` with integer coefficients, no offset and any selector.
  Return zero at the origin. The hardware supplies the numerator as a
  19-bit unsigned integer. Preserve all seven fractional bits.
- **Goal.** Minimize the largest absolute relative error against
  `hypot(I, Q)` over every nonzero pair. A separate mathematical claim
  extends to nonzero real inputs with exact arithmetic. Signed mean
  error and RMS use equal weight per nonzero ordered integer pair.
- **Comparator.** Implement the Chiueh–Tsai four-form rule on the same
  grid with its original thresholds. The search may move the thresholds.
- **Decision.** Prefer a lower peak subject to bit-exact, multiplier-free
  RTL. A single mismatch fails simulation. Claim optimality only when
  the upper and lower bounds meet. Break search ties with a signed-digit
  cost proxy, then lexicographically. Report bias and mapped logic separately.
- **Scope.** No training, test split, randomness, latency target or board
  measurements. The original discovery budget was unrecorded. Limit claims
  about mapped logic to the three measured styles per formula with DSPs,
  I/O pads and clock buffers disabled.
