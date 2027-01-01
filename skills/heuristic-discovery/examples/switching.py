"""Exact witnesses for the switching example. Run with Python 3.10+, no packages."""
from fractions import Fraction as Q
from itertools import combinations, product


def jumps(seq):
    return tuple(y - x for x, y in zip(seq, seq[1:]))


def admissible(f, k):
    change = jumps(f)
    return (len(f) == k + 2 and sum(v != 0 for v in change) <= k
            and sum(map(abs, change)) <= k + 1)


def shortest_binary(k):
    """Small search to suggest a conjecture. The proof in switching.md covers all k."""
    for n in range(1, k + 3):
        for b in product((0, 1), repeat=n):
            if sum(v != 0 for v in jumps(b)) > k:
                return b


def baseline(k):
    if type(k) is not int or k < 1:
        raise ValueError("expected an integer k >= 1")
    return tuple(i % 2 for i in range(k + 2))


def output(b, pair):
    """Decoder sees only b and the zero-based index sent by an informed encoder."""
    if not 0 <= pair < len(b) - 1:
        raise ValueError("pair outside block")
    mid = Q(b[pair] + b[pair + 1], 2)
    return b[:pair] + (mid, mid) + b[pair + 2:]


def encode(f):
    return next(i for i, v in enumerate(jumps(f)) if v == 0)


def gain(b, z, f):
    return sum((x - y) ** 2 - (w - y) ** 2 for x, w, y in zip(b, z, f, strict=True))


def integrate(slopes):
    seq = [Q(0)]
    for i, slope in enumerate(slopes):
        seq.append(seq[-1] + (-1) ** i * slope)
    return tuple(seq)


def nonpositive_direction(matrix):
    """Rational nonzero x with A x <= 0 for 1 <= rows <= columns.

    Eliminate [A | -1]. If a free column exists, solve A x = 0 with
    one free variable set to 1. Otherwise the square matrix is invertible.
    """
    a = [[Q(v) for v in row] + [Q(-1)] for row in matrix]
    n = len(a[0]) - 1
    pivots = []
    for j in range(n):
        p = len(pivots)
        row = next((i for i in range(p, len(a)) if a[i][j]), None)
        if row is None:
            continue
        a[p], a[row] = a[row], a[p]
        a[p] = [v / a[p][j] for v in a[p]]
        for i in range(len(a)):
            if i != p:
                a[i] = [v - a[i][j] * w for v, w in zip(a[i], a[p])]
        pivots.append(j)
    x = [Q(0)] * n
    free = next((j for j in range(n) if j not in pivots), None)
    if free is not None:
        x[free] = Q(1)
    for i, j in enumerate(pivots):
        x[j] = a[i][-1] if free is None else -a[i][free]
    return x


def defeat(k, codebook):
    """Construct a single allowed f that defeats every proposed output in a small codebook."""
    b = baseline(k)
    if not 1 <= len(codebook) <= k or any(len(z) != len(b) for z in codebook):
        raise ValueError("supply between 1 and k full output blocks")
    # Columns of D restricted to the basis e_i - e_last of sum(v) = 0.
    basis = [integrate([int(i == j) for i in range(k)] + [-1]) for j in range(k)]
    matrix = [[sum((Q(w) - y) * d for w, y, d in zip(z, b, col)) for col in basis]
              for z in codebook]
    x = nonpositive_direction(matrix)
    v = x + [-sum(x)]
    t = min(-1 / s for s in v if s < 0)
    return integrate([1 + t * s for s in v])


def bounded_edit(k, variation):
    """A full-block edit requiring only the variation bound. Return output and savings floor."""
    b, r = baseline(k), k + 1
    limit = Q(variation)
    if limit < 0:
        raise ValueError("negative variation")
    q = [0] * len(b)
    for i in range(r):
        q[i] -= (-1) ** i
        q[i + 1] += (-1) ** i
    norm2 = sum(x * x for x in q)
    step = max(Q(0), r - limit) / norm2
    return tuple(x - step * y for x, y in zip(b, q)), step * step * norm2


def lotteries(k, budget):
    """All equally likely sets of pair indices for a shared draw."""
    r = len(baseline(k)) - 1
    if type(budget) is not int or budget < 1:
        raise ValueError("expected a positive integer message budget")
    return combinations(range(r), budget - 1 if budget < r else r)


def encode_shared(f, indices):
    """Send a position in the shared subset. Reserve its length for no change."""
    return next((j for j, i in enumerate(indices) if f[i] == f[i + 1]), len(indices))


def decode_shared(b, indices, message):
    """The decoder sees the shared subset and a message, never the clean signal."""
    if type(message) is not int or not 0 <= message <= len(indices):
        raise ValueError("invalid message")
    if message == len(indices):
        if len(indices) == len(b) - 1:
            raise ValueError("the full set of pairs needs no fallback message")
        return b
    return output(b, indices[message])


def full_saving_rate(k, budget, f):
    b = baseline(k)
    if not admissible(f, k):
        raise ValueError("signal outside switching model")
    hits = total = 0
    for indices in lotteries(k, budget):
        message = encode_shared(f, indices)
        if message >= budget:
            raise ArithmeticError("message exceeds budget")
        z = decode_shared(b, indices, message)
        saved = gain(b, z, f)
        if saved not in (0, Q(1, 2)):
            raise ArithmeticError("unexpected saving")
        total += 1
        hits += saved == Q(1, 2)
    return Q(hits, total)


def demonstrate(k):
    b = baseline(k)
    if shortest_binary(k) != b:
        raise ArithmeticError("unexpected shortest trace")
    messages = [output(b, i) for i in range(k + 1)]
    # These closest worlds also show why integral outputs cannot give strict gain.
    for f in messages:
        if not admissible(f, k) or gain(b, output(b, encode(f)), f) != Q(1, 2):
            raise ArithmeticError("constructive check failed")
    for count in range(1, k + 1):
        small = messages[:count]
        f = defeat(k, small)
        if not admissible(f, k) or any(gain(b, z, f) >= 0 for z in small):
            raise ArithmeticError("lower-bound witness failed")
    print(f"k={k} b={b} messages={len(messages)} bits={k.bit_length()} gain=1/2")
    rates = []
    for budget in range(1, k + 2):
        target = Q(budget - 1, k + 1) if budget <= k else Q(1)
        if any(full_saving_rate(k, budget, f) != target for f in messages):
            raise ArithmeticError("randomized construction failed")
        rates.append(str(target))
    print("  full-saving probabilities:", ", ".join(rates))
    _, floor = bounded_edit(k, k)
    print(f"  without a message, V={k}: whole-block saving >= {floor}")


if __name__ == "__main__":
    for switches in range(1, 6):
        demonstrate(switches)
