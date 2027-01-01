"""Recompute primary metrics from saved errors without running the estimators."""
from collections import Counter, defaultdict
import json
from math import isclose, log1p
from pathlib import Path
from statistics import mean
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
HIERARCHY = "eiv-pose-nestedTrue-balance0"


def load_round(folder, filename):
    data = ROOT / folder / "results"
    with ZipFile(data / "raw-results.zip") as archive:
        run = json.loads(archive.read(filename))
    summary = json.loads((data / "summary.json").read_text(encoding="utf-8"))
    return run, summary["results"]


def check_panel(rows_by_method, expected, unit, count, metric):
    if rows_by_method.keys() != expected.keys():
        raise ValueError("Archive and summary have different methods")
    panel = None
    for name, rows in rows_by_method.items():
        cases = {(r["scene"], r[unit]) for r in rows}
        if len(rows) != count or len(cases) != count or (panel is not None and cases != panel):
            raise ValueError(f"{name} has duplicate, missing or unmatched cases")
        panel = cases
        value = mean(metric(r) for r in rows)
        if not isclose(value, expected[name], abs_tol=1e-10, rel_tol=0):
            raise ValueError(f"{name} computed {value}, expected {expected[name]}")
        print(f"{name:34} {value:.8f}")


def main():
    evd, first = load_round("lab", "final_test.json")
    hp, second = load_round("round2", "combined_hpatches.json")
    if len(first) != 10 or len(second) != 14:
        raise ValueError("Expected 10 EVD and 14 HPatches configurations")

    print("EVD mean log(1 + RMSE)")
    check_panel({n: v["rows"] for n, v in evd["results"].items()},
                {n: v["mean_log1p"] for n, v in first.items()},
                "seed", 160, lambda r: log1p(r["rmse"]))

    print("HPatches AUC@5 (fraction)")
    groups = defaultdict(list)
    for row in hp["rows"]:
        groups[row["method"]].append(row)
    check_panel(groups, {n: v["all"]["auc@5"] for n, v in second.items()},
                "pair", 560, lambda r: max(1 - r["corner_error"] / 5, 0))

    for prefix, subset in (("i_", "illumination"), ("v_", "viewpoint")):
        kinds = Counter(r["kind"] for r in groups[HIERARCHY] if r["scene"].startswith(prefix))
        if dict(kinds) != second[HIERARCHY][subset]["kind_counts"]:
            raise ValueError(f"Model counts differ for {subset}")
        simple = sum(kinds[k] for k in ("identity", "translation", "similarity", "affine"))
        print(f"{subset}: {simple}/{kinds.total()} simpler models, {dict(kinds)}")


if __name__ == "__main__":
    main()
