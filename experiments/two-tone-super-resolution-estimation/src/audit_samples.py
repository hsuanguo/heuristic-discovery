"""Check archived sample-study counts and headline intervals without replaying signals."""
import csv
from hashlib import sha256
from math import exp, isclose, lgamma, log, log1p, sqrt
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "sample-study"


def rows(name):
    with (ROOT / f"{name}.csv").open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def total(blocks, key):
    return sum(int(b[key]) for b in blocks)


def check_tail(n, k, p, alpha):
    """At a lower confidence endpoint, P(Binomial(n, p) >= k) equals alpha."""
    assert 0 < p < k / n < 1
    term = exp(lgamma(n + 1) - lgamma(k + 1) - lgamma(n - k + 1) + k * log(p) + (n - k) * log1p(-p))
    tail = term
    while k < n and term > 1e-18:
        term *= (n - k) * p / ((k + 1) * (1 - p))
        tail += term
        k += 1
    assert isclose(tail, alpha, rel_tol=5e-7), (n, p, tail, alpha)


def main():
    if not __debug__:
        raise SystemExit("Run without -O to enable the archive assertions")
    for name in ("blind", "cal", "adaptive", "extra", "extra53", "bound/locked"):
        lock = ROOT / f"{name}.sha256"
        lines = lock.read_text(encoding="utf-8").splitlines()
        assert lines, lock
        for line in lines:
            digest, path = line.split()
            assert sha256((lock.parent / path).read_bytes()).hexdigest() == digest, path

    logs = {name: rows(name) for name in ("blind", "n53", "n54", "calibration", "adaptive")}
    blocks = [b for log in logs.values() for b in log]
    assert len({int(b["seed"]) for b in blocks}) == len(blocks) == 2210
    assert total(blocks, "n") == 11_050_000

    # Rebuild each fixed-length result separately. Never pool the two follow-ups.
    joint = rows("joint")
    assert len(joint) == 25
    status = {}
    for row in joint:
        length, source = int(row["N"]), row["source"]
        scan = source == "scan"
        fixed = logs["blind" if scan else f"n{length}"]
        group = [b for b in fixed if b["case"] == "200" and int(b["N"]) == length]
        n, k = total(group, "n"), total(group, "new")
        assert (n, k) == (int(row["n"]), int(row["hits"]))
        assert (k / n, total(group, "prev") / n) == (float(row["rate"]), float(row["previous"]))
        lo, hi = float(row["lo"]), float(row["hi"])
        alpha = .020 / (2 * 23) if scan else {53: .004, 54: .025}[length] / 2
        check_tail(n, k, lo, alpha)
        check_tail(n, n - k, 1 - hi, alpha)
        status[length, source] = "pass" if lo >= .99 else "below" if hi < .99 else "open"
        assert status[length, source] == row["status"]
    assert [status[i, "scan"] for i in [*range(36, 58), 64]] == ["below"] * 17 + ["open"] * 2 + ["pass"] * 4
    assert (status[53, "verify"], status[54, "verify"]) == ("below", "open")

    for name, summary, match in [
        ("calibration", "cal_rates", {"N": "48", "gain": "1.0"}),
        ("adaptive", "adaptive_rates", {"case": "200"}),
    ]:
        group = [b for b in logs[name] if match.items() <= b.items()]
        row, = [r for r in rows(summary) if match.items() <= r.items()]
        n, k = total(group, "n"), total(group, "hits")
        assert n == int(row["n"]) and k / n == float(row["rate"])
        check_tail(n, k, float(row["lower"]), .025)
        assert float(row["lower"]) > .99
        if name == "adaptive":
            stops = {i: total(group, f"n{i}") for i in range(24, 65, 8)}
            assert sum(stops.values()) == n and all(int(row[f"n{i}"]) == c for i, c in stops.items())
            assert sum(i * c for i, c in stops.items()) == total(group, "points")
            mean = total(group, "points") / n
            assert mean == float(row["meanN"]) and total(group, "fixed48") / n == float(row["rate48"])
            assert isclose(mean + 40 * sqrt(log(40) / (2 * n)), float(row["upperN"]))
        else:
            assert k == int(row["hits"])
            check_tail(n, n - k, 1 - float(row["upper"]), .025)

    # This comparison intentionally reuses the 48-sample scan seeds.
    blind = [b for b in logs["blind"] if (b["case"], b["N"]) == ("200", "48")]
    paired = rows("pair48")
    for b, c in zip(blind, paired, strict=True):
        assert all(b[key] == c[key] for key in ("case", "N", "seed", "n"))
    suffixes = {"100": "", "50": "_quarter", "20": "_tenth", "10": "_twentieth"}
    for row, khz in zip(rows("pair_rates"), suffixes, strict=True):
        assert row["kHz"] == khz
        suffix = suffixes[khz]
        n = int(row["n"])
        assert n == total(blind, "n") == 300_000
        assert total(blind, "prev" + suffix) / n == float(row["previous"])
        assert total(blind, "new" + suffix) / n == float(row["blind"])
        assert total(paired, suffix[1:] or "hits") / n == float(row["calibrated"])

    noise = rows("noise_counts")
    assert len(noise) == 20 and len(rows("noise")) == 2
    noise_seeds = set()
    for law in ("disk", "gaussian"):
        group = [b for b in noise if b["noise"] == law]
        row, = [r for r in rows("noise") if r["noise"] == law]
        assert len(group) == 10 and total(group, "trials") == 50_000
        keys = {(b["clean_and_disk_seed"], b["gaussian_seed"]) for b in group}
        assert len(keys) == 10 and (not noise_seeds or keys == noise_seeds)
        noise_seeds = keys
        for key in row.keys() - {"noise"}:
            assert total(group, key) == int(row[key]), (law, key)
    # Table 1 replays the same blocks with a continuous least-squares fit.
    follow_up = rows("nls_counts")
    for block, original in zip(follow_up, noise, strict=True):
        assert all(block[k] == original[k] for k in block.keys() & original.keys())
        for tol in ("100", "20"):
            wins, losses = (int(block[key + tol]) for key in ("q_win", "q_loss"))
            q, ls = (int(block[key + tol]) for key in ("diskq", "nls"))
            assert 0 <= wins <= q and 0 <= losses <= ls and wins - losses == q - ls
    for filename in ("REPORT.md", "README.md"):
        doc = (ROOT.parent / filename).read_text(encoding="utf-8")
        for law in ("disk", "gaussian"):
            group = [b for b in follow_up if b["noise"] == law]
            n = total(group, "trials")
            for tol in ("100", "20"):
                e, ls, q = [total(group, key + tol) for key in ("esprit", "nls", "diskq")]
                delta = f"{100*(q-ls)/n:+.3f}".replace("-", "−")
                row = (f"| {law.title()} | {tol} kHz | {100*e/n:.3f}% | {100*ls/n:.3f}% | "
                       f"**{100*q/n:.3f}%** | **{delta} pp** |")
                assert row in doc, (filename, law, tol)
    print("Sample study OK: source locks, 2,210 seeds, sampling, noise and paired NLS results.")


if __name__ == "__main__":
    main()
