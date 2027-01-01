"""Read-only, unscored replay. The ordinary commands still use exact comparisons."""
import gzip
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from audit_locks import verify
from replay_checks import (Comparison, DYNAMIC, DYNAMIC_DB, DEFAULT, MSE, decode, decisions,
                           dynamic_flags, prefix_flags, paired_flags)
from study import D, HERE, read, upstream

TRIALS = ("algebra", "dynamic", "prefix-final")
PINS = HERE / "portable.sha256"


def verify_inputs():
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    verify()
    pins = PINS.read_text("ascii").splitlines()
    if len(pins) != 12 or len({line[66:] for line in pins}) != 12:
        raise ValueError("Incomplete portable replay input list")
    for line in pins:
        expected, name = line.split("  ")
        if hashlib.sha256((HERE / name).read_bytes()).hexdigest() != expected:
            raise ValueError(f"Archived input changed: {name}")


def run_trial(root, trial):
    """Run the original evaluator in a new tree containing no prior outputs."""
    manifest = upstream.manifest(trial)
    task = root / "experiments" / "trial"
    online = task / "online"
    for item in read(manifest)["files"]:
        name = item["path"]
        dest = task / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(HERE.parent / name, dest)
    upstream.freeze.verify(task, manifest)
    scripts = Path("skills/heuristic-discovery/scripts")
    (root / scripts).mkdir(parents=True)
    for script in ("check_run.py", "freeze.py"):
        shutil.copyfile(HERE.parents[2] / scripts / script, root / scripts / script)
    seed = f"{trial}.seed.json"
    shutil.copyfile(D / seed, online / "results" / seed)
    plan = read(online / "results" / f"{trial}.plan.json")
    command = plan["command"].split()
    if command[:4] != ["python", "-B", "-X", "utf8"] or len(command) != 5:
        raise ValueError(f"Unexpected command for {trial}")
    print(f"Running {trial} ({plan['groups']} groups) in an empty output directory", flush=True)
    # Invoke the evaluator directly. study.dispatch would create new trial IDs and seeds.
    subprocess.run([sys.executable, *command[1:], trial], cwd=online, check=True)
    return online / "results"


def records(directory, trial):
    with gzip.open(directory / f"{trial}.jsonl.gz", "rb") as stream:
        return [decode(line) for line in stream]


def compare_trial(trial, fresh):
    tolerance = DYNAMIC if trial == "dynamic" else DEFAULT
    summary = Comparison(f"{trial}.summary", tolerance)
    name = trial + ".json"
    ref, got = (decode((directory / name).read_bytes()) for directory in (D, fresh))
    summary.compare(ref, got)
    if not summary.errors:
        gates = decisions(trial, got["metrics"])
        summary.compare(decisions(trial, ref["metrics"]), gates, ".gates")
        print(trial, "individual gates", gates)
    errors = summary.report()
    if trial != "algebra":
        flags = dynamic_flags if trial == "dynamic" else prefix_flags
        rows = Comparison(f"{trial}.rows", tolerance)
        expected, actual = records(D, trial), records(fresh, trial)
        print(trial, "groups", len(actual))
        rows.compare(expected, actual)
        for i, (a, b) in enumerate(zip(expected, actual)):
            try:
                rows.compare(flags(a), flags(b), f"[{i}].decisions")
            except (KeyError, IndexError, TypeError, ValueError, AttributeError) as exc:
                rows.reject(f"[{i}]", f"invalid record: {exc}")
        errors += rows.report()
    return errors


def headline_check(fresh):
    from headline import check_prefix
    name = "prefix-final"
    ref, got = (decode((folder / f"{name}.json").read_bytes()) for folder in (D, fresh))
    return check_prefix(ref, got, records(D, name), records(fresh, name))


def primary(headline=False):
    verify_inputs()
    print(f"Portable primary replay: (absolute, relative) default={DEFAULT} D={DYNAMIC} "
          f"D_gain_dB={DYNAMIC_DB} MSE={MSE}", flush=True)
    if headline:
        print("HEADLINE ONLY: exit status covers algebra, D, ordinary P and shared safety gates.")
        print("Full portable failures are reported separately. All row indices are zero-based.")
    errors = 0
    claim_errors = 0
    for trial in TRIALS:
        with tempfile.TemporaryDirectory(prefix="fir-replay-") as tmp:
            fresh = run_trial(Path(tmp), trial)
            count = compare_trial(trial, fresh)
            errors += count
            if headline:
                claim_errors += headline_check(fresh) if trial == "prefix-final" else count
    verify_inputs()
    subprocess.run([sys.executable, "-B", "-X", "utf8", "test_lattice.py"], cwd=HERE, check=True)
    if headline:
        print("FULL PORTABLE", "FAIL" if errors else "PASS", f"({errors} differences)", flush=True)
        if claim_errors:
            raise SystemExit(f"HEADLINE FAIL ({claim_errors} differences)")
        print("HEADLINE PASS (original gates, ordinary P and shared checks reproduced)")
        if errors:
            print("Auxiliary results differ. The complete prefix panel did NOT reproduce.")
        return
    if errors:
        raise SystemExit(f"Portable primary replay failed: {errors} differences")
    print("Portable replay passed: algebra, dynamic (512), prefix-final (512).")


def paired(module, archive_only):
    """Check the comparison separately, without invoking its archive writer."""
    verify_inputs()
    print(f"Portable paired check: (absolute, relative) default={DEFAULT} MSE={MSE}", flush=True)
    rows = module.get_rows()
    traces = module.get_diagnostics()
    if archive_only:
        result = module.summarize(rows, traces)
    else:
        result = replay_pairs(module, rows, traces)
    trial = Comparison("paired.summary")
    # Normalize NumPy scalars through the same JSON representation as the archive.
    summary = decode(json.dumps(result, allow_nan=False))
    trial.compare(decode(module.RESULT.read_bytes()), summary)
    verify_inputs()
    if trial.report():
        raise SystemExit("Portable paired summary failed")
    print("Portable paired check passed:", "archive only" if archive_only else "512 fresh groups")


def replay_pairs(module, rows, traces):
    if len(rows) != 512 or len(traces) != 512:
        raise ValueError("Expected 512 paired groups")
    mse = Comparison("paired.mse", MSE)
    peaks = Comparison("paired.original_peaks")
    prefix = Comparison("paired.diagnostics")
    mid = Comparison("paired.midpoint", MSE)
    fresh, measured = [], []
    for i, item in enumerate(module.regenerate(rows)):
        path = f"[{i}]"
        truth = rows[i]
        expected = [truth[k]["mse"][j] for k, j in module.METHODS.values()]
        if not isinstance(item, dict) or list(item) != ["mse", *traces[i], "midpoint"]:
            prefix.reject(path, "missing, extra or reordered fields")
            continue
        values = item.pop("mse")
        midpoint = item.pop("midpoint")
        before = prefix.errors + mse.errors
        mse.compare(expected, values, path)
        prefix.compare(traces[i], item, path)
        if prefix.errors + mse.errors != before:
            continue
        prefix.compare(paired_flags(traces[i], expected), paired_flags(item, values),
                       path + ".decisions")
        weak = values[-1]
        displacement = item["final"][-1] / 2048 + values[0] - weak
        mid.compare((values[0] + weak) / 2 - displacement / 4, midpoint, path)
        for j, (case, index) in enumerate(module.METHODS.values()):
            if case == "ordinary":
                peaks.compare(truth[case]["lost"][index], item["peak"][j], f"{path}[{index}]")
        measured.append(values)
        fresh.append(item)
    errors = sum(c.report() for c in (mse, peaks, prefix, mid))
    if errors or len(fresh) != 512:
        raise SystemExit(f"Portable paired replay failed: {errors} differences, {len(fresh)} valid rows")
    import numpy as np
    # Recompute all paired statistics from the freshly measured columns.
    return module.summarize_measurements(dict(zip(module.METHODS, np.array(measured).T)), fresh)
