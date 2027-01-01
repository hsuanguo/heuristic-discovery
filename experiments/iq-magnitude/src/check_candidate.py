"""Independent post-hoc comparison of two Q7 formulas on all ordered 12-bit pairs."""
from math import hypot, isclose, sqrt

# Percent error on the equally weighted nonzero domain. The keys are the
# coefficients of Y in the first form, with 8 denoting the frozen design.
# Columns are peak absolute error, RMS error and signed mean error.
EXPECTED = {
    8: (0.332090182117, 0.1986356646, 0.1030666147),
    7: (0.332090182117, 0.1985607153, 0.0935099336),
}


def measure():
    # Enumerate both signed coordinates directly, including -2048 on each axis.
    count = 0
    stats = {b: [0.0, 0.0, 0.0] for b in EXPECTED}
    for i in range(-2048, 2048):
        for q in range(-2048, 2048):
            if i == q == 0:
                continue
            count += 1
            x, y = abs(i), abs(q)
            if x < y:
                x, y = y, x
            shared = max(124*x + 33*y, 114*x + 59*y, 98*x + 83*y)
            reference = 128 * hypot(i, q)
            for b, acc in stats.items():
                error = max(128*x + b*y, shared) / reference - 1
                acc[0] = max(acc[0], abs(error))
                acc[1] += error * error
                acc[2] += error
    if count != 4096**2 - 1:
        raise ArithmeticError("incomplete 12-bit domain")
    print(f"{count:,} nonzero ordered pairs per rule")
    for b, (peak, squares, total) in stats.items():
        values = 100*peak, 100*sqrt(squares/count), 100*total/count
        print(f"(128, {b})  peak={values[0]:.12f}%  RMS={values[1]:.10f}%  "
              f"signed mean={values[2]:+.10f}%")
        for value, expected, tol in zip(values, EXPECTED[b], (5e-13, 5e-11, 5e-11)):
            if not isclose(value, expected, rel_tol=0, abs_tol=tol):
                raise ArithmeticError(f"unexpected error statistic for (128, {b})")


if __name__ == "__main__":
    measure()
