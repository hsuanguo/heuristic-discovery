"""Cross-check the recorded full-domain statistics without an HDL toolchain."""
from math import hypot, isclose, sqrt
from pathlib import Path
import re
from verify import OPT, REF, S, iq_magnitude

RECORD = Path(__file__).resolve().parents[1] / 'results' / 'exhaustive.txt'


def sign_count(v):
    # Zero and the magnitude of -2048 each occur only once.
    return 1 if v in (0, 2048) else 2


def main():
    if iq_magnitude(0, 0) != 0:
        raise ValueError("wrong result at the origin")
    count = 0
    stats = {name: [0., 0., 0.] for name in ('book', 'opt')}
    for x in range(1, 2049):
        for y in range(x + 1):
            weight = sign_count(x) * sign_count(y) * (1 if x == y else 2)
            count += weight
            scale = S * hypot(x, y)
            z = iq_magnitude(x, y)
            if z != max(a*x + b*y for a, b in OPT):
                raise ValueError(f"shift/add mismatch at {x}, {y}")
            ref = max(a*x + b*y for a, b in REF)
            for name, value in (('book', ref), ('opt', z)):
                e = value / scale - 1
                acc = stats[name]
                acc[0] = max(acc[0], abs(e))
                acc[1] += weight * e**2
                acc[2] += weight * e
    if count != 4096**2 - 1:
        raise ValueError("wrong multiplicity")
    lines = RECORD.read_text(encoding="utf-8").splitlines()
    for name, (peak, ss, total) in stats.items():
        line = next(s for s in lines if s.startswith(name + " "))
        recorded = [float(x) for x in re.findall(r'=([-0-9.]+)%', line)]
        computed = [100 * x for x in (peak, sqrt(ss/count), total/count)]
        if len(recorded) != 3 or not all(isclose(a, b, abs_tol=1e-9, rel_tol=0)
                                         for a, b in zip(computed, recorded)):
            raise ValueError(f"{name} differs from recorded statistics")
        print(name, *(f"{v:.10f}%" for v in computed))
    print(count, "nonzero pairs accounted for by symmetry")


if __name__ == '__main__':
    main()
