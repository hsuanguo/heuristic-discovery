"""Retrospective claim audit. Always paired with a full, unfiltered portable comparison."""
import math

from replay_checks import Comparison, EPS, decisions, prefix_flags


class Schema(Comparison):
    """Check every type, key, position and discrete field, even outside the claim."""

    def compare(self, ref, got, path=""):
        if type(ref) is float and type(got) is float and math.isfinite(ref) and math.isfinite(got):
            return
        super().compare(ref, got, path)


def unsafe(row):
    # Reconstruct the locked simultaneous failure bit. All in-scope auxiliary
    # paths still participate. The two negative controls retain their exclusions.
    return bool(
        row["test"]["miss"] > EPS or not row["test"]["in"]
        or any(max(r["proof"], r["error"]) > EPS
               for name, r in row["full"].items() if name != "surprise")
        or any(max(r["wrongBound"], r["miss"]) > EPS
               for name, r in row["extra"].items() if name != "bad")
        or any(r["bad"] for r in (row["integer"] or {}).values())
    )


def safety(row):
    # Per-case threshold classifications stay exact. Edit-frequency diagnostics
    # are checked for every case in full replay and for ordinary in both modes.
    flags = prefix_flags(row)
    for name, values in flags.items():
        if name.startswith(("extra.", "full.")) and name != "full.ordinary":
            for field in ("rate", "extra", "interior", "worse"):
                values.pop(field, None)
    return flags


def score(rows):
    """Independently aggregate the six P gates from fresh rows, without the stored panel."""
    import numpy as np
    from paired import cases

    # Reuse the locked bootstrap seed and resampling scheme on only the three contrasts.
    mse = np.array([row["full"]["ordinary"]["mse"] for row in rows])
    if not np.isfinite(mse).all() or np.any(mse <= 0):
        raise ValueError("Invalid ordinary MSE")
    gains = cases({"guard": 10 * np.log10(mse[:, 0] / mse[:, 4]),
                   "vs_clip": 10 * np.log10(mse[:, 1] / mse[:, 4]),
                   "cap": 10 * np.log10(mse[:, 0] / mse[:, 5])})
    return dict(bad=sum(map(unsafe, rows)) / len(rows),
                gain=gains["guard"]["mean"], gain_lcb=gains["guard"]["low"],
                clip_lcb=gains["vs_clip"]["low"], cap_lcb=gains["cap"]["low"],
                maximum=max(r["limit"] for row in rows for r in row["full"].values()),
                oracle=max(r["model"] for row in rows for r in row["full"].values()))


def check_prefix(ref, got, expected, actual):
    """Test ordinary plus shared obligations. Full diagnostics were already printed."""
    schema = Schema("headline.schema")
    schema.compare(ref, got, ".summary")
    schema.compare(expected, actual, ".rows")
    if len(actual) != 512:
        schema.reject(".rows", f"expected 512 groups, got {len(actual)}")
    if schema.errors:
        return schema.report()

    common = Comparison("headline.shared")
    ordinary = Comparison("headline.ordinary")
    for key in ref:
        if key != "panel":
            common.compare(ref[key], got[key], "." + key)
    ordinary.compare(ref["panel"]["full.ordinary"], got["panel"]["full.ordinary"], ".panel")
    for i, (a, b) in enumerate(zip(expected, actual)):
        path = f"[{i}]"
        for key in ("test", "integer", "bad"):
            common.compare(a[key], b[key], f"{path}.{key}")
        common.compare(safety(a), safety(b), f"{path}.classifications")
        common.compare(b["bad"], unsafe(b), f"{path}.recomputed_bad")
        ordinary.compare(a["full"]["ordinary"], b["full"]["ordinary"], path)

    gates = Comparison("headline.gates")
    original = ref["metrics"]
    rebuilt = score(actual)
    for key, value in rebuilt.items():
        gates.compare(original[key], value, "." + key)
    expected_gates = decisions("prefix-final", original)
    gates.compare(expected_gates, decisions("prefix-final", got["metrics"]), ".reported")
    gates.compare(expected_gates, decisions("prefix-final", rebuilt), ".recomputed")
    print("Recomputed P metrics", rebuilt)
    print("Recomputed P gates", decisions("prefix-final", rebuilt))
    return ordinary.report() + common.report() + gates.report()
