"""Offline tests of the unscored portable replay. No numerical runtime needed."""
from contextlib import redirect_stdout
import copy
import gzip
import io
import json
import math
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

ONLINE = Path(__file__).resolve().parents[1] / "experiments" / "adaptive-filter-output-correction" / "online"

# The historical runner sets BLAS variables and prepends two import paths.
# Keep an in-memory copy so restoring the test never clears empty-valued Git
# settings in the Windows process environment used by later subprocesses.
with patch.object(os, "environ", os.environ.copy()), patch.dict(sys.modules), patch.object(sys, "path", [str(ONLINE), *sys.path]):
    import headline
    import portable
    from replay_checks import Comparison, DYNAMIC, decode, dynamic_flags, paired_flags, prefix_flags


class PortableReplayTests(unittest.TestCase):
    def setUp(self):
        self.log = io.StringIO()
        capture = redirect_stdout(self.log)
        capture.__enter__()
        self.addCleanup(capture.__exit__, None, None, None)

    def test_insignificant_noise_and_float_limits(self):
        c = Comparison("sample")
        c.compare([0., 1., 100.], [1e-14, 1. + 1e-12, 100. + 1e-10])
        self.assertEqual(c.report(), 0)
        self.assertEqual(c.changed, 3)
        self.assertIn("max_abs=", self.log.getvalue())
        self.assertIn("max_rel=", self.log.getvalue())
        for nonfinite in (math.nan, math.inf, -math.inf):
            c.compare(nonfinite, nonfinite)
        self.assertEqual(c.errors, 3)

    def test_discrete_types_counts_structure_and_order(self):
        for a, b in [(True, 1), (0, False), (7, 7.), (7, 8), ("pass", "fail"),
                     (None, 0), ({"i": 0}, {}), ({}, {"extra": 0}),
                     ({"a": 1, "b": 2}, {"b": 2, "a": 1}),
                     ([{}, {}], [{}]), ([1, 2], [2, 1])]:
            with self.subTest(a=a, b=b):
                c = Comparison("strict")
                c.compare(a, b)
                self.assertGreater(c.errors, 0)
        with self.assertRaises(ValueError):
            decode('{"x":1,"x":2}')

    def test_dynamic_group_and_individual_gate_cannot_cross_even_by_one_ulp(self):
        row = {"motion": {"tv": .05, "after": 1., "true": 1., "gain": 0.}}
        stats = decode((ONLINE / "results/dynamic.json").read_bytes())
        stats["metrics"]["general_lo"] = .60
        # General already fails another gate. Its overall result alone cannot catch this.
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            for directory in (root / "archive", root / "new"):
                directory.mkdir()
                (directory / "dynamic.json").write_text(json.dumps(stats), encoding="utf8")
                (directory / "dynamic.jsonl.gz").write_bytes(gzip.compress(json.dumps(row).encode()))
                stats["metrics"]["general_lo"] = math.nextafter(.60, 0.)
                row["motion"]["tv"] = math.nextafter(.05, 1.)
            with patch.object(portable, "D", root / "archive"):
                self.assertEqual(portable.compare_trial("dynamic", root / "new"), 2)
        self.assertIn(".gates.general_lo", self.log.getvalue())
        self.assertIn("[0].decisions.motion.tv", self.log.getvalue())

    def test_db_conversion_is_checked_even_inside_the_db_tolerance(self):
        r = {"motion": {"tv": 0., "after": .25, "true": .25, "gain": 0.}}
        other = copy.deepcopy(r)
        other["motion"]["gain"] = 8e-10
        c = Comparison("dynamic", DYNAMIC)
        c.compare(r, other)
        self.assertEqual(c.errors, 0)
        c.compare(dynamic_flags(r), dynamic_flags(other))
        self.assertEqual(c.errors, 1)
        self.assertIn("gain_consistent", self.log.getvalue())

    def test_prefix_and_paired_classifications_are_per_group(self):
        row = portable.records(ONLINE / "results", "prefix-final")[1]
        full = row["full"]["ordinary"]
        full["lost"][1] = 1e-8
        original = prefix_flags(row)
        full["lost"][1] = math.nextafter(1e-8, 1.)
        self.assertNotEqual(original, prefix_flags(row))
        full["lost"][1] = 1e-8
        full["rate"] = math.nextafter(full["rate"], 0.)
        self.assertNotEqual(original, prefix_flags(row))
        mse = [1.] * 9
        trace = {"peak": [1e-8], "shortfall": [0], "final": [0]}
        for key in ("peak", "shortfall", "final"):
            trace[key][0] = 1e-8
            other = copy.deepcopy(trace)
            other[key][0] = math.nextafter(1e-8, 1.)
            self.assertNotEqual(paired_flags(trace, mse), paired_flags(other, mse))
        other = mse.copy()
        other[1] = math.nextafter(1., 2.)
        self.assertNotEqual(paired_flags(trace, mse), paired_flags(trace, other))

    def test_real_summary_noise_passes_but_drift_or_missing_data_fail(self):
        ref = decode((ONLINE / "results/algebra.json").read_bytes())
        with TemporaryDirectory() as tmp:
            for step, ok in [(1e-15, True), (1e-4, False), (None, False)]:
                data = copy.deepcopy(ref)
                if step is None:
                    del data["metrics"]["ticks"]
                else:
                    data["metrics"]["queryGap"] += step
                (Path(tmp) / "algebra.json").write_text(json.dumps(data), encoding="utf8")
                self.assertEqual(portable.compare_trial("algebra", Path(tmp)) == 0, ok)
        self.assertIn("FAIL algebra.summary.metrics.queryGap", self.log.getvalue())

    def test_primary_stages_frozen_code_and_seed_without_old_results(self):
        with TemporaryDirectory() as tmp, patch.object(portable.subprocess, "run") as execute:
            target = portable.run_trial(Path(tmp), "dynamic")
            self.assertEqual(execute.call_args.args[0][-2:], ["dynamic.py", "dynamic"])
            self.assertEqual(execute.call_args.kwargs["cwd"], target.parent)
            self.assertTrue(execute.call_args.kwargs["check"])
            self.assertEqual(sorted(p.name for p in target.iterdir()),
                             ["dynamic.plan.json", "dynamic.seed.json"])
            for name in ("dynamic.py", "results/dynamic.seed.json"):
                self.assertEqual((target.parent / name).read_bytes(), (ONLINE / name).read_bytes())

    def test_primary_cli_uses_fresh_evaluators_and_propagates_failures(self):
        import runpy
        with patch.dict(sys.modules), patch.object(os, "environ", os.environ.copy()), patch.object(sys, "path", [str(ONLINE), *sys.path]):
            main = runpy.run_path(str(ONLINE / "replay.py"))["main"]
        with patch.dict(sys.modules, {"portable": portable}), \
                patch.object(sys, "argv", ["replay.py", "--primary", "--portable"]), \
                patch.object(portable, "verify_inputs"), \
                patch.object(portable, "run_trial") as run, \
                patch.object(portable, "compare_trial", side_effect=[0, 1, 0]), \
                patch.object(portable.subprocess, "run"):
            with self.assertRaisesRegex(SystemExit, "failed"):
                main()
            self.assertEqual([call.args[1] for call in run.call_args_list], list(portable.TRIALS))

    @staticmethod
    def panel():
        metrics = dict(bad=0., gain=16., gain_lcb=math.nextafter(1., 2.),
                       clip_lcb=2., cap_lcb=2., maximum=.05, oracle=0.)
        summary = {"metrics": metrics, "panel": {"full.ordinary": {"gain": 16.},
                                                "extra.dcs": {"rate": .5}},
                   "occurrence": {"full.ordinary": {"count": 512}}}
        ordinary = dict(mse=[.01] * 7, lost=[0.] * 7, bound=.1, limit=.05,
                        effort=.01, saving=.01, model=0., error=0., proof=0.,
                        rate=.5, worse=.25, extra=.25)
        dcs = dict(loss=0., miss=1e-8, wrongBound=0., rate=2032/2048,
                   extra=.25, interior=.5, worse=.5)
        row = {"full": {"ordinary": ordinary}, "extra": {"dcs": dcs},
               "test": {"in": 1, "miss": 0.}, "integer": None, "bad": False}
        return summary, [row] * 512

    def test_auxiliary_changes_are_reported_and_fail_full_only(self):
        ref, expected = self.panel()
        got, actual = copy.deepcopy(ref), list(expected)
        actual[219] = copy.deepcopy(expected[219])
        actual[219]["extra"]["dcs"]["rate"] = 2035 / 2048
        got["panel"]["extra.dcs"]["rate"] += 3 / (2048 * 512)
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name, summary, rows in (("archive", ref, expected), ("new", got, actual)):
                target = root / name
                target.mkdir()
                (target / "prefix-final.json").write_text(json.dumps(summary), encoding="utf8")
                lines = "\n".join(map(json.dumps, rows)).encode()
                (target / "prefix-final.jsonl.gz").write_bytes(gzip.compress(lines))
            with patch.object(portable, "D", root / "archive"), \
                    patch.object(portable, "TRIALS", ("prefix-final",)), \
                    patch.object(portable, "verify_inputs"), \
                    patch.object(portable, "run_trial", return_value=root / "new"), \
                    patch.object(portable.subprocess, "run"), \
                    patch.dict(sys.modules, {"headline": headline}), \
                    patch.object(headline, "score", return_value=ref["metrics"]) as score:
                with self.assertRaisesRegex(SystemExit, "Portable primary replay failed"):
                    portable.primary()
                self.log.truncate(0)
                self.log.seek(0)
                portable.primary(headline=True)
                score.assert_called_once_with(actual)
        for phrase in ("FAIL prefix-final.rows[219].extra.dcs.rate",
                       "FAIL prefix-final.summary.panel.extra.dcs.rate",
                       "FULL PORTABLE FAIL", "HEADLINE PASS", "did NOT reproduce"):
            self.assertIn(phrase, self.log.getvalue())

    def test_headline_refuses_changes_to_gates_ordinary_counts_or_safety(self):
        ref, expected = self.panel()
        for kind in ("reported", "recomputed", "ordinary", "count", "auxiliary safety", "schema"):
            with self.subTest(kind=kind):
                got, actual = copy.deepcopy(ref), list(expected)
                actual[219] = copy.deepcopy(expected[219])
                rebuilt = dict(ref["metrics"])
                if kind == "reported":
                    got["metrics"]["gain_lcb"] = 1.
                elif kind == "recomputed":
                    rebuilt["gain_lcb"] = 1.
                elif kind == "ordinary":
                    actual[219]["full"]["ordinary"]["rate"] = math.nextafter(.5, 0.)
                elif kind == "count":
                    got["occurrence"]["full.ordinary"]["count"] -= 1
                elif kind == "auxiliary safety":
                    actual[219]["extra"]["dcs"]["miss"] = math.nextafter(1e-8, 1.)
                else:
                    del actual[219]["extra"]["dcs"]["rate"]
                with patch.object(headline, "score", return_value=rebuilt):
                    self.assertGreater(headline.check_prefix(ref, got, expected, actual), 0)

    def test_changed_reference_digest_fails_before_replay(self):
        with TemporaryDirectory() as tmp:
            pins = Path(tmp) / "portable.sha256"
            pins.write_text("0" * 64 + portable.PINS.read_text("ascii")[64:], encoding="ascii")
            with patch.object(portable, "PINS", pins), self.assertRaisesRegex(ValueError, "input changed"):
                portable.verify_inputs()
