"""Audit the published aggregates with Python alone. Optional full replay comparison."""
import argparse
import csv
import hashlib
import math
from pathlib import Path
from statistics import NormalDist

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
STRATA = "ABD"
WEIGHTS = [math.log(r) / math.log(165) for r in (22, 2.5, 3)]
Z = NormalDist().inv_cdf(1 - .05 / 3)


def rows(name):
    with (RESULTS / name).open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def close(actual, expected):
    if not math.isclose(float(actual), float(expected), rel_tol=0, abs_tol=1e-12):
        raise ValueError(f"Expected {expected}, found {actual}")


def wilson(p, n):
    h = Z**2 / n
    return (p + h / 2 - math.sqrt(h * (p * (1 - p) + h / 4))) / (1 + h)


def audit_pairs(counts):
    # For a paired difference in {-1, 0, 1}, the nonzero count is the sum of squares.
    moments = {}
    for row in rows("pair_counts.csv"):
        method, tol, k = row["versus"], row["tol"], row["group"]
        wins, losses = int(row["wins"]), int(row["losses"])
        a, b = counts["Primary", tol, k], counts[method, tol, k]
        n = int(a["n"])
        close(wins - losses, int(a["hits"]) - int(b["hits"]))
        if not 0 <= int(a["hits"]) - wins <= n - wins - losses or min(wins, losses) < 0:
            raise ValueError("Impossible paired counts")
        mean = (wins - losses) / n
        variance = ((wins + losses) / n - mean**2) / (n - 1)
        moments[method, tol, k] = mean, variance
    contrasts = rows("paired.csv")
    if len(moments) != 84 or len(contrasts) != 112:
        raise ValueError("Incomplete paired comparison")
    for row in contrasts:
        method, tol, k = row["versus"], row["tol"], row["group"]
        if k == "C":
            parts = [moments[method, tol, s] for s in STRATA]
            delta = sum(w * x for w, (x, _) in zip(WEIGHTS, parts))
            variance = sum(w*w*v for w, (_, v) in zip(WEIGHTS, parts))
        else:
            delta, variance = moments[method, tol, k]
        se = math.sqrt(variance)
        close(row["delta"], delta)
        close(row["se"], se)
        close(row["lo95"], delta - 1.96 * se)
        close(row["hi95"], delta + 1.96 * se)


def audit():
    for path in ("est/lock.sha256", "check/lock.sha256", "check/fine/lock.sha256"):
        base = ROOT / "src" / path.split("/")[0]
        for line in (ROOT / "src" / path).read_text().splitlines():
            digest, name = line.split()
            if hashlib.sha256((base / name).read_bytes()).hexdigest() != digest:
                raise ValueError(f"Frozen source changed: {name}")

    counts = {(r["method"], r["tol"], r["group"]): r for r in rows("counts.csv")}
    scores = rows("scores.csv")
    if len(scores) != 28 or len(counts) != 196:
        raise ValueError("Incomplete comparison")
    for row in scores:
        c = {k: counts[row["method"], row["tol"], k] for k in
             ("A", "B", "D", "raw_A", "raw_B", "raw_D", "direct_C")}
        n = {k: int(v["n"]) for k, v in c.items()}
        hits = {k: int(v["hits"]) for k, v in c.items()}
        if [n[k] for k in c] != [129277, 122229, 68494, 105000, 115000, 60000, 40000]:
            raise ValueError("Unexpected sample sizes")
        close(sum(hits[k] for k in STRATA), sum(hits[k] for k in list(c)[3:]))
        p = {k: hits[k] / n[k] for k in c}
        for k in c:
            close(c[k]["hit"], p[k])
        for k in (*STRATA, "direct_C"):
            close(row[k], p[k])
        for k in "AB":
            close(row[k + "_lower"], wilson(p[k], n[k]))
        broad = sum(w * p[k] for w, k in zip(WEIGHTS, STRATA))
        se = math.sqrt(sum(w*w*p[k]*(1 - p[k])/(n[k] - 1) for w, k in zip(WEIGHTS, STRATA)))
        close(row["C"], broad)
        close(row["C_se"], se)
        close(row["C_lower"], broad - Z * se)

    audit_pairs(counts)
    # Check the conversion from a joint score limit to a conditional limit on A.
    first, = rows("bound.csv")
    joint, = rows("summary.csv")
    a, b, c = [float(first[k]) for k in ("w_mix", "w_sub", "w_broad")]
    close(a + b + c, 1)
    close(joint["necessary"], a*.84 + b*.35 + c*.61)
    close(joint["base_upper95"], first["upper95"])
    close(joint["max_A"], (float(joint["upper95"]) - b*.35 - c*.61) / a)
    print("Source locks, 28 score rows, 112 paired contrasts and limits agree.")


def compare_replay(replay):
    for name in ["scores", "counts", "paired", "slices", "bound", "summary"]:
        folder = {"bound": "check/out", "summary": "check/fine"}.get(name, "est/out")
        filename = name + ".csv"
        expected = (RESULTS / filename).read_text()
        if (replay / folder / filename).read_text() != expected:
            raise ValueError(f"Replay differs in {filename}. Inspect before reporting a match.")
    print("All six replay tables match after newline normalization.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replay", type=Path, help="directory containing regenerated est/ and check/")
    args = parser.parse_args()
    audit()
    if args.replay:
        compare_replay(args.replay)
