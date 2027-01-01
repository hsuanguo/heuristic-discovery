"""Post hoc comparison on the original P streams. No new trials or selection.

The original 'lost' values compare each rule with its own base. Rebuild the
missing prefix comparisons against ordinary NLMS. Require exact agreement
with all nine archived MSEs and seven existing peak excesses per system.
"""
from study import HERE, D, read, save, upstream
import gzip
import hashlib
import json
import subprocess

from arena import cal
from paired import cases, wilson
from replay_checks import decode
import numpy as np

SOURCE = D / "prefix-final.jsonl.gz"
RESULT = D / "paired-baselines.json"
TRACES = D / "paired-baselines.jsonl.gz"
METHODS = {
    "nlms035": ("ordinary", 0),
    "nlms002": ("lowRate", 0),
    "rls": ("rls", 0),
    "center": ("ordinary", 2),
    "clip": ("ordinary", 1),
    "mix": ("ordinary", 3),
    "guard": ("ordinary", 4),
    "cap": ("ordinary", 5),
    "weak": ("ordinary", 6),
}


def get_rows():
    return [json.loads(line)["full"] for line in gzip.decompress(SOURCE.read_bytes()).splitlines()]


def get_diagnostics():
    return [json.loads(line) for line in gzip.decompress(TRACES.read_bytes()).splitlines()]


def regenerate(rows):
    upstream.freeze.verify(upstream.ECHO, upstream.manifest("prefix-final"))
    seed = read(D / "prefix-final.seed.json")["seed"]
    for start in range(0, len(rows), 16):
        batch = [cal(seed, i)[0] for i in range(start, start + 16)]
        data = subprocess.check_output(["node", "paired_baselines.mjs"], cwd=HERE,
                                       input=json.dumps(batch).encode())
        result = decode(data)
        if not isinstance(result, list) or len(result) != len(batch):
            raise ValueError(f"Malformed batch starting at group {start}")
        yield from result


def recover(rows):
    diagnostics = []
    for i, row in enumerate(regenerate(rows)):
        truth = rows[i]
        expected = [truth[k]["mse"][j] for k, j in METHODS.values()]
        assert row.pop("mse") == expected, i
        weak = expected[list(METHODS).index("weak")]
        displacement = row["final"][list(METHODS).index("weak")] / 2048 + expected[0] - weak
        implied = (expected[0] + weak) / 2 - displacement / 4
        assert abs(implied - row.pop("midpoint")) < 1e-12
        diagnostics.append(row)
    assert len(diagnostics) == len(rows)
    return diagnostics


def summarize(rows, diagnostics):
    assert len(rows) == len(diagnostics) == 512
    for truth, row in zip(rows, diagnostics):
        for index, (k, j) in enumerate(METHODS.values()):
            if k == "ordinary":
                assert row["peak"][index] == truth[k]["lost"][j]
    for r in rows:
        assert r["ordinary"]["mse"][2] == r["lowRate"]["mse"][2] == r["rls"]["mse"][2]
    mse = {name: np.array([r[k]["mse"][j] for r in rows]) for name, (k, j) in METHODS.items()}
    return summarize_measurements(mse, diagnostics)


def summarize_measurements(mse, diagnostics):
    gain = {key: 10 * np.log10(mse["nlms035"] / v) for key, v in mse.items()}
    diff = {key: 10 * np.log10(v / mse["guard"]) for key, v in mse.items()}
    timing = {}
    rates = {}
    for i, name in enumerate(METHODS):
        raw = np.array([[r[k][i] for k in ("peak", "last", "count", "shortfall", "final")]
                        for r in diagnostics])
        peak, last, count, shortfall, final = raw.T
        lost = peak > 1e-8
        assert np.all(np.isfinite(raw)) and np.all(peak >= 0)
        assert np.all((count > 0) == lost) and np.all((last > 0) == lost)
        assert np.all((count >= 0) & (count <= last) & (last <= 2048))
        assert np.all((shortfall >= peak) & (shortfall >= final))
        rates[name] = wilson(lost)
        timing[name] = {
            "losing_prefixes": int(count.sum()),
            "last_losing_prefix": int(last.max()),
            "peak_excess_max": float(peak.max()),
            "peak_excess_median_if_lost": float(np.median(peak[lost])) if lost.any() else None,
            "any_energy_shortfall": int((shortfall > 1e-8).sum()),
            "final_energy_shortfall": int((final > 1e-8).sum()),
        }
    # Squared loss at the midpoint equals half the sum minus a quarter
    # of the squared output displacement. Recover it from the last prefix.
    idx = list(METHODS).index("weak")
    short = np.asarray([r["final"][idx] for r in diagnostics]) / 2048
    displacement = short + mse["nlms035"] - mse["weak"]
    midpoint = (mse["nlms035"] + mse["weak"]) / 2 - displacement / 4
    assert np.all(midpoint > 0) and np.all(displacement >= 0)
    assert np.all(midpoint <= mse["nlms035"] - displacement / 4 + 1e-12)
    halfway = cases({"gain_db": 10 * np.log10(mse["nlms035"] / midpoint),
                     "guard_minus_db": 10 * np.log10(midpoint / mse["guard"])})
    halfway["mean_group_rms"] = float(np.sqrt(midpoint).mean())
    return {
        "scope": "Retrospective P only, same 512 fixed systems, gains and losses vs NLMS 0.35",
        "sha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
        "gain_db": cases(gain),
        "guard_minus_method_db": cases(diff),
        "guard_lower_mse_count": {k: int(np.count_nonzero(v > 0)) for k, v in diff.items()},
        "mean_group_rms": {k: float(np.sqrt(v).mean()) for k, v in mse.items()},
        "any_losing_prefix": rates,
        "guard_higher_mse_count": {k: int(np.count_nonzero(v < 0)) for k, v in diff.items()},
        "prefix_details": timing,
        "weak_midpoint": halfway,
        "methods": list(METHODS),
        "diagnostics_sha256": hashlib.sha256(TRACES.read_bytes()).hexdigest(),
    }


if __name__ == "__main__":
    import sys
    if not __debug__:
        raise RuntimeError("Assertions must be enabled")
    if "--portable" in sys.argv:
        if sorted(sys.argv[1:]) not in (["--portable"], ["--from-archive", "--portable"]):
            raise SystemExit("Expected --portable with optional --from-archive")
        from portable import paired
        paired(sys.modules[__name__], "--from-archive" in sys.argv)
        raise SystemExit(0)
    rows = get_rows()
    assert len(rows) == 512
    check_only = sys.argv[1:] == ["--from-archive"]
    if sys.argv[1:] and not check_only:
        raise SystemExit("Expected no arguments or --from-archive")
    diagnostics = get_diagnostics() if check_only else recover(rows)
    if not TRACES.exists():
        raw = "".join(json.dumps(row, separators=(",", ":"), allow_nan=False) + "\n"
                      for row in diagnostics)
        with TRACES.open("xb") as stream:
            stream.write(gzip.compress(raw.encode("utf-8"), mtime=0))
    assert get_diagnostics() == diagnostics
    summary = summarize(rows, diagnostics)
    if not RESULT.exists():
        save(RESULT, summary)
    assert read(RESULT) == summary
    for key in METHODS:
        delta = summary["guard_minus_method_db"][key]
        print(key, summary["mean_group_rms"][key], summary["gain_db"][key],
              delta, summary["any_losing_prefix"][key]["count"])
