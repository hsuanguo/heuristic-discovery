"""Check the published decisions against the frozen summaries and paired rows.

This is a retrospective regression check. Bootstrap endpoints come from the
locked evaluator. Use online/replay.py to recompute them and the predictions.
"""
import gzip
import hashlib
import json
import math
from pathlib import Path
from statistics import fmean

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "online" / "results"
N = 512
EPS = 1e-8


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate key {key}")
        result[key] = value
    return result


def read(path):
    return json.loads(path.read_bytes(), object_pairs_hook=unique)


def archive(name):
    with gzip.open(DATA / f"{name}.jsonl.gz", "rb") as stream:
        rows = [json.loads(line, object_pairs_hook=unique) for line in stream]
    assert len(rows) == N, name
    summary = read(DATA / f"{name}.json")
    ledger = (DATA.parent / "experiments.jsonl").read_text(encoding="utf8")
    entries = [json.loads(line, object_pairs_hook=unique) for line in ledger.splitlines()]
    outcomes = [e for e in entries if e["trial_id"] == name and e["status"] == "completed"]
    assert len(outcomes) == 1 and outcomes[0]["metrics"] == summary["metrics"]
    return summary, rows


def decisions(d, p):
    # The 'dynamic' ledger event bundles two claims with different assumptions.
    general = (d["general_bad"] <= .07 and d["general_lo"] >= .60
               and d["general_diff_lo"] >= .20)
    delayed = d["tv_bad"] == 0 and d["tv_lo"] >= .70 and d["tv_diff_lo"] >= .30
    causal = (p["bad"] <= .07 and p["gain_lcb"] > 1 and p["clip_lcb"] > .5
              and p["maximum"] <= .05 + EPS and p["oracle"] <= EPS)
    return {"general": general, "delayed": delayed, "causal": causal,
            "capped": causal and p["cap_lcb"] > .5}


def check_dynamic(summary, rows):
    for case, rates in summary["rates"].items():
        for key, rate in rates.items():
            count = sum(r[case][key] > .05 for r in rows)
            assert rate["n"] == N and count == rate["count"]
            assert count / N == rate["mean"]
        for row in rows:
            record = row[case]
            assert record["after"] ** 2 + record["tv"] ** 2 <= record["true"] ** 2 + EPS
            assert max(record["tvExcess"], record.get("kExcess", 0)) <= EPS
    rates = summary["rates"]
    assert rates["motion"]["true"]["count"] == N
    assert all(rates["motion"][f"C{size}"]["count"] == 0 for size in (256, 512, 1024, 4096))
    assert rates["motion"]["agnostic"]["count"] == 54
    assert rates["motion"]["tv"]["count"] == 462
    assert rates["random"]["tv"]["count"] == 31
    assert rates["random"]["one"]["count"] == N
    assert sum(r["random"]["approx"] <= .05 for r in rows) == 337
    assert round(fmean(r["motion"]["gain"] for r in rows), 2) == 1.87


def check_prefix(summary, rows):
    assert all(r["bad"] is False for r in rows)
    assert sum(r["integer"] is not None for r in rows) == 128
    # Frozen layout of mse and lost in online/prefix_holdout.py.
    methods = {"clip": 1, "center": 2, "guard": 4, "cap": 5}
    for case in ("ordinary", "declared", "surprise", "lowRate", "rls"):
        records = [r["full"][case] for r in rows]
        key = f"full.{case}"
        for name, i in methods.items():
            gain = fmean(10 * math.log10(r["mse"][0] / r["mse"][i]) for r in records)
            loss = sum(r["lost"][i] > EPS for r in records)
            expected = summary["panel"][key][name]
            assert expected["n"] == N
            assert math.isclose(gain, expected["mean"], abs_tol=1e-10, rel_tol=0)
            assert loss == summary["occurrence"][key][name]["count"]
    for row in rows:
        known, hidden = (row["full"][k] for k in ("declared", "surprise"))
        assert known["mse"][0] == hidden["mse"][0] == known["mse"][4]
        assert known["mse"][2:4] == hidden["mse"][2:4]
        assert hidden["lost"][4] > EPS
        for key, record in row["full"].items():
            assert record["limit"] <= .05 + EPS and record["model"] <= EPS
            if key != "surprise":
                assert record["lost"][4] <= EPS and record["lost"][5] <= EPS
                assert record["effort"] <= record["saving"] + EPS
    panel = summary["panel"]
    assert round(panel["full.ordinary"]["guard"]["mean"], 2) == 16.57
    assert round(panel["full.surprise"]["guard"]["mean"], 2) == -14.13
    assert summary["occurrence"]["full.ordinary"]["center"]["count"] == 39


def check_common_reference(rows):
    """Recompute the descriptive comparisons separately from locked decisions."""
    q = read(DATA / "paired-baselines.json")
    assert hashlib.sha256((DATA / "prefix-final.jsonl.gz").read_bytes()).hexdigest() == q["sha256"]
    trace_file = DATA / "paired-baselines.jsonl.gz"
    assert hashlib.sha256(trace_file.read_bytes()).hexdigest() == q["diagnostics_sha256"]
    with gzip.open(trace_file, "rb") as stream:
        diagnostics = [json.loads(line, object_pairs_hook=unique) for line in stream]
    assert len(diagnostics) == len(rows) == N
    order = ["nlms035", "nlms002", "rls", "center", "clip", "mix", "guard", "cap", "weak"]
    assert q["methods"] == order
    errors = {k: [] for k in order}
    midpoint = []
    for row, diag in zip(rows, diagnostics):
        f = row["full"]
        mse = f["ordinary"]["mse"]
        assert f["lowRate"]["mse"][2] == f["rls"]["mse"][2] == mse[2]
        for k, v in zip(order, [mse[0], f["lowRate"]["mse"][0], f["rls"]["mse"][0],
                                 mse[2], mse[1], *mse[3:]]):
            errors[k].append(v)
        assert mse[4] > f["rls"]["mse"][0]
        for index, j in enumerate((0, None, None, 2, 1, 3, 4, 5, 6)):
            if j is not None:
                assert diag["peak"][index] == f["ordinary"]["lost"][j]
        energy = mse[0] - mse[6] + diag["final"][8] / 2048
        midpoint.append((mse[0] + mse[6]) / 2 - energy / 4)

    def gain(a, b):
        return fmean(10 * math.log10(x / y) for x, y in zip(a, b))

    for i, (key, vals) in enumerate(errors.items()):
        assert abs(gain(errors["nlms035"], vals) - q["gain_db"][key]["mean"]) < 1e-10
        assert abs(gain(vals, errors["guard"]) - q["guard_minus_method_db"][key]["mean"]) < 1e-10
        assert abs(fmean(map(math.sqrt, vals)) - q["mean_group_rms"][key]) < 1e-10
        count = sum(r["peak"][i] > EPS for r in diagnostics)
        assert count == q["any_losing_prefix"][key]["count"]
        details = q["prefix_details"][key]
        assert details["losing_prefixes"] == sum(r["count"][i] for r in diagnostics)
        assert details["last_losing_prefix"] == max(r["last"][i] for r in diagnostics)
        assert details["peak_excess_max"] == max(r["peak"][i] for r in diagnostics)
        assert details["any_energy_shortfall"] == sum(r["shortfall"][i] > EPS for r in diagnostics)
        assert details["final_energy_shortfall"] == sum(r["final"][i] > EPS for r in diagnostics)
    assert round(gain(midpoint, errors["guard"]), 2) == 10.61
    assert abs(gain(midpoint, errors["guard"]) - q["weak_midpoint"]["guard_minus_db"]["mean"]) < 1e-10
    assert abs(gain(errors["nlms035"], midpoint) - q["weak_midpoint"]["gain_db"]["mean"]) < 1e-10
    assert q["any_losing_prefix"]["weak"]["count"] == q["any_losing_prefix"]["guard"]["count"] == 0
    assert q["prefix_details"]["weak"]["any_energy_shortfall"] == 511
    assert q["prefix_details"]["guard"]["any_energy_shortfall"] == 0
    assert q["any_losing_prefix"]["rls"]["count"] == 39
    rls = q["prefix_details"]["rls"]
    assert (rls["losing_prefixes"], rls["last_losing_prefix"]) == (47, 4)
    assert round(rls["peak_excess_max"], 8) == 0.00004321
    return q


def main():
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    d, motion = archive("dynamic")
    p, calibrated = archive("prefix-final")
    check_dynamic(d, motion)
    check_prefix(p, calibrated)
    check_common_reference(calibrated)
    correction = read(DATA / "voice.accounting.json")
    for key, path in (("origin", DATA / "voice.jsonl.gz"), ("audit", DATA.parent / "audit_voice.py")):
        assert hashlib.sha256(path.read_bytes()).hexdigest() == correction[key]
    assert len(correction["restore"]) == 36
    assert correction["cases"]["tail"]["overshoot"] == 12
    accepted = decisions(d["metrics"], p["metrics"])
    assert accepted == {"general": False, "delayed": True, "causal": True, "capped": True}
    print("Numeric criteria only. See CONTRACT.md for assumptions and non-numeric requirements.")
    for name, keep in accepted.items():
        print(name, "pass" if keep else "fail")


if __name__ == "__main__":
    main()
