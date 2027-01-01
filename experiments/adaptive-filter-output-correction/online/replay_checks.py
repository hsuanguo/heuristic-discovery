"""Strict comparison of the archived adaptive-filter measurements (standard library)."""
import json
import math
from dataclasses import dataclass

EPS = 1e-8
# Absolute floor, relative coefficient. Never used for thresholds or discrete data.
DEFAULT = (1e-12, 1e-11)
MSE = (1e-14, 1e-11)
DYNAMIC = (1e-10, 1e-10)
DYNAMIC_DB = (2e-9, 0.)


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Duplicate JSON key")
    return obj


def decode(data):
    return json.loads(data, object_pairs_hook=unique)


@dataclass
class Comparison:
    """Report every failure with a zero-based group and an ordered field path."""
    name: str
    tolerance: tuple = DEFAULT
    errors: int = 0
    scalars: int = 0
    floats: int = 0
    changed: int = 0
    max_abs: float = 0.
    max_rel: float = 0.
    abs_at: str = "-"
    rel_at: str = "-"

    def reject(self, path, reason):
        self.errors += 1
        print(f"FAIL {self.name}{path}: {reason}")

    def compare(self, ref, got, path=""):
        if not isinstance(ref, (dict, list)):
            self.scalars += 1
        if type(ref) is not type(got):
            self.reject(path, f"type {type(ref).__name__} -> {type(got).__name__}")
        elif isinstance(ref, dict):
            if list(ref) != list(got):
                self.reject(path, f"ordered keys {list(ref)} -> {list(got)}")
            for key in ref:
                if key in got:
                    self.compare(ref[key], got[key], f"{path}.{key}")
        elif isinstance(ref, list):
            if len(ref) != len(got):
                self.reject(path, f"length {len(ref)} -> {len(got)}")
            for i, (a, b) in enumerate(zip(ref, got)):
                self.compare(a, b, f"{path}[{i}]")
        elif isinstance(ref, float):
            if not (math.isfinite(ref) and math.isfinite(got)):
                self.reject(path, "nonfinite measurement")
                return
            self.floats += 1
            if ref == got:
                return
            self.changed += 1
            delta = abs(ref - got)
            relative = delta / max(abs(ref), abs(got))
            if delta > self.max_abs:
                self.max_abs, self.abs_at = delta, path
            if relative > self.max_rel:
                self.max_rel, self.rel_at = relative, path
            a, r = MSE if ".mse[" in path else self.tolerance
            if self.tolerance == DYNAMIC and path.endswith(".gain"):
                a, r = DYNAMIC_DB
            limit = a + r * abs(ref)
            if delta > limit:
                self.reject(path, f"{ref!r} -> {got!r}, abs={delta:.9g} limit={limit:.9g}")
        elif ref != got:
            self.reject(path, f"{ref!r} -> {got!r}")

    def report(self):
        print(f"{self.name}: scalars={self.scalars} floats={self.floats} changed={self.changed} "
              f"max_abs={self.max_abs:.12g} at {self.abs_at} "
              f"max_rel={self.max_rel:.12g} at {self.rel_at} failures={self.errors}", flush=True)
        return self.errors


def decisions(trial, m):
    """Compare individual gates even when the aggregate decision would not change."""
    if trial == "dynamic":
        return dict(general_bad=m["general_bad"] <= .07, general_lo=m["general_lo"] >= .60,
                    general_diff=m["general_diff_lo"] >= .20, tv_bad=m["tv_bad"] == 0,
                    tv_lo=m["tv_lo"] >= .70, tv_diff=m["tv_diff_lo"] >= .30)
    if trial == "prefix-final":
        return dict(bad=m["bad"] <= .07, gain=m["gain_lcb"] > 1, clip=m["clip_lcb"] > .5,
                    maximum=m["maximum"] <= .05 + EPS, oracle=m["oracle"] <= EPS,
                    cap=m["cap_lcb"] > .5)
    if trial == "algebra":
        return dict(matrix=m["matrixGap"] < 2e-9, envelope=m["envelopeExcess"] < EPS,
                    query=m["queryGap"] < EPS, query_excess=m["queryExcess"] < EPS,
                    languages=m["pythonJsGap"] < EPS, support=m["supportExcess"] <= EPS,
                    ellipsoid=m["ellipsoidRatio"] <= 1 + 1e-11)
    raise ValueError(trial)


def dynamic_flags(row):
    thresholds = ("tv", "tv16", "true", "local", "trim", "one", "fold", "history",
                  "agnostic", "k2", "k3", "k4", "C4096", "C1024", "C512", "C256", "approx")
    result = {}
    for case, r in row.items():
        flags = {k: r[k] > .05 for k in thresholds if k in r}
        flags.update({k: r[k] > EPS for k in ("tvExcess", "kExcess", "overshoot") if k in r})
        flags["energy"] = r["after"]**2 + r["tv"]**2 <= r["true"]**2 + EPS
        # Independently check the dB conversion on each platform's own linear measurements.
        gain = 20 * math.log10(r["true"] / r["after"]) if r["true"] and r["after"] else 0.
        flags["gain_consistent"] = abs(gain - r["gain"]) <= 1e-12
        result[case] = flags
    return result


def prefix_flags(row):
    result = {"miss": row["test"]["miss"] > EPS}
    for table in ("full", "extra"):
        for case, r in row[table].items():
            # These fractions encode event counts over fixed-length trials.
            flags = {k: r[k].as_integer_ratio() for k in ("rate", "worse", "extra", "interior")
                     if k in r}
            if table == "full":
                flags.update(lost=[x > EPS for x in r["lost"]], bound=r["bound"] > .05,
                             exceed=math.sqrt(r["mse"][0]) > .05, limit=r["limit"] <= .05 + EPS,
                             energy=r["effort"] <= r["saving"] + EPS,
                             model=r["model"] > EPS, error=r["error"] > EPS, proof=r["proof"] > EPS)
            else:
                flags.update({k: r[k] > EPS for k in ("loss", "miss", "wrongBound")})
            result[table + "." + case] = flags
    for bits, r in (row["integer"] or {}).items():
        result[bits] = r["rate"].as_integer_ratio()
    return result


def paired_flags(trace, mse):
    flags = {k: [v > EPS for v in trace[k]] for k in ("peak", "shortfall", "final")}
    flags["vs_guard"] = [(v > mse[6]) - (v < mse[6]) for v in mse]
    return flags
