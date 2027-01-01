"""Audit the text tables using the standard library. Run without python -O."""
from collections import Counter, defaultdict
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent / "out"


def read(name):
    with (ROOT / (name + ".csv")).open(encoding="utf8", newline="") as f:
        return list(csv.DictReader(f))


def check_pairs(name, cells, methods):
    rows = read(name)
    groups = defaultdict(dict)
    variant = name == "confirm"
    base = "NoBalance" if variant else "SoftBox"
    for r in rows:
        key = (r["angle"], r.get("sigma"), r["gap"], r.get("beta"), r["seed"])
        assert r["method"] not in groups[key]
        groups[key][r["method"]] = r
    assert len(groups) == cells
    for g in groups.values():
        assert len(g) == methods and len({r["sha256"] for r in g.values()}) == 1
        for r in g.values():
            n, k = int(r["n"]), int(r["misses"])
            assert n == 10000 and 0 <= k <= n
            if variant:
                assert int(r["hits"]) == n - k
                wins, losses = int(r["new_only"]), int(r["control_only"])
            else:
                assert abs(float(r["hit"]) - (n - k) / n) < 1e-12
                assert int(r["pass"]) == (k == 0)
                wins, losses = int(r["softbox_only"]), int(r["baseline_only"])
            assert 0 <= wins <= k and 0 <= losses <= n - k
            assert wins - losses == k - int(g[base]["misses"])
    return rows


def subset(rows, ref):
    return [r for r in rows if r["angle"] == ref["angle"] and r["sigma"] == ref["sigma"]]


def cut(rows, method):
    grid = sorted((float(r["gap"]), int(r["misses"])) for r in rows if r["method"] == method)
    failed = [i for i, (_, k) in enumerate(grid) if k]
    if not failed:
        return "≤" + str(grid[0][0])
    i = failed[-1] + 1
    return str(grid[i][0]) if i < len(grid) else ">" + str(grid[-1][0])


def main():
    sizes = dict(main=(113, 7), repeat=(18, 6), near=(132, 6), confirm=(18, 5),
                 rim=(32, 6), fine=(8, 6), holdout=(48, 4))
    data = {s: check_pairs(s, *dims) for s, dims in sizes.items()}
    totals = Counter(r["method"] for r in data["main"] if r["pass"] == "1")
    print("Passed cells out of 113", dict(totals))
    raw = read("transitions")
    assert len(raw) == 8
    for t in raw:
        rows = subset(data[t["law"]], t)
        for m in ("UE", "ML", "UE5", "SoftBox"):
            assert cut(rows, m) == t[m]
        if t["law"] == "main":
            assert cut(rows, "Soft") == t["Soft_native"]
        best = min(float(t["UE"]), float(t["ML"]))
        assert float(t["better_external"]) == best
        assert float(t["relative_percent"]) == round(100 * (float(t["SoftBox"]) / best - 1), 3)
    tests = read("retest")
    assert len(tests) == 24
    for t in tests:
        fresh = subset(data["repeat"], t)
        all_rows = fresh + subset(data["near"], t)
        lock = cut(subset(data["main"], t), "SoftBox")
        assert all(r["gap"] == lock for r in fresh)
        misses = [int(r["misses"]) for r in fresh if r["method"] == t["method"]]
        assert len(misses) == 3 and sum(misses) == int(t["misses_at_primary_SoftBox_30k"])
        assert misses.count(0) == int(t["batches_pass_at_primary_SoftBox"])
        for rep in "123":
            grid = [r for r in all_rows if r["rep"] == rep]
            assert cut(grid, t["method"]) == t["batch" + rep]
    print("Paired counts, transitions and fresh-batch summaries verified")
    misses = defaultdict(Counter)
    for r in data["confirm"]:
        misses[r["angle"], r["gap"], r["beta"]][r["method"]] += int(r["misses"])
    for key, results in misses.items():
        print("Phase, gap, ratio", *key, "misses per 30000", dict(results))


if __name__ == "__main__":
    main()
