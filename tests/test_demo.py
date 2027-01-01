from io import StringIO
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = Path("skills/heuristic-discovery/scripts")
DEMO = Path("experiments/robust-location")
sys.path.insert(0, str(ROOT / SCRIPTS))
sys.path.insert(0, str(ROOT / DEMO))
from freeze import create, verify
from candidate import estimate
from benchmark import evaluate, main


class FreezeTests(unittest.TestCase):
    def test_modified_candidate_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            f = root / "candidate.py"
            f.write_text("def policy(x): return x\n")
            manifest = root / "m.json"
            create(root, manifest, ["candidate.py"])
            self.assertEqual(len(verify(root, manifest)["files"]), 1)
            f.write_text("def policy(x): return 0\n")
            with self.assertRaisesRegex(ValueError, "File changed"):
                verify(root, manifest)

    def test_manifest_cannot_be_overwritten(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "candidate.py").write_text("pass")
            m = root / "m.json"
            create(root, m, ["candidate.py"])
            with self.assertRaises(FileExistsError):
                create(root, m, ["candidate.py"])

    def test_parent_path_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            with self.assertRaises(ValueError):
                create(root, root / "m.json", ["../outside"])


class DemoTests(unittest.TestCase):
    def assert_matches_archive(self, actual, split):
        path = ROOT / DEMO / "results" / f"{split}.json"
        saved = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(actual["split"], split)
        # Compare all metrics at the precision published in the smoke table.
        for result in (actual, saved):
            for values in result["results"].values():
                for method in values:
                    values[method] = round(values[method], 5)
        self.assertEqual(actual, saved)

    def test_reported_development_scores(self):
        self.assert_matches_archive(evaluate("dev"), "dev")

    def test_copied_experiment_accepts_its_own_holdout_manifest(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            experiment = Path("experiments/tighter-clip")
            helper = SCRIPTS / "freeze.py"
            (root / experiment).mkdir(parents=True)
            (root / SCRIPTS).mkdir(parents=True)
            shutil.copy(ROOT / helper, root / helper)
            for name in ("benchmark.py", "candidate.py"):
                shutil.copy(ROOT / DEMO / name, root / experiment / name)
            manifest = root / "demo.freeze.json"
            files = [experiment / "benchmark.py", experiment / "candidate.py", helper]
            create(root, manifest, [p.as_posix() for p in files])
            run = subprocess.run(
                [sys.executable, experiment / "benchmark.py", "--split", "holdout", "--manifest", manifest],
                cwd=root, capture_output=True, text=True, check=True,
            )
            self.assert_matches_archive(json.loads(run.stdout), "holdout")

    def test_constant_samples(self):
        self.assertEqual(estimate([3] * 41), 3)

    def test_invalid_estimates_and_overflow_fail_the_trial(self):
        for value in (float("nan"), float("inf"), -float("inf"), 1e300, True, "1", [1]):
            with self.subTest(value=value), patch("benchmark.estimate", return_value=value):
                with self.assertRaisesRegex(ValueError, "clipped_mean failed on clean trial 1"):
                    evaluate("dev")

    def test_cli_rejects_nan_without_emitting_results(self):
        with (patch("benchmark.estimate", return_value=float("nan")),
              patch.object(sys, "argv", ["benchmark.py", "--split", "dev"]),
              patch.object(sys, "stdout", new_callable=StringIO) as out,
              patch.object(sys, "stderr", new_callable=StringIO) as err,
              self.assertRaises(SystemExit) as exit_status):
            main()
        self.assertEqual(exit_status.exception.code, 2)
        self.assertEqual(out.getvalue(), "")
        self.assertIn("expected a finite real estimate", err.getvalue())

    def test_each_method_gets_its_own_samples(self):
        def mutating_median(samples):
            samples.clear()
            return 0

        with (patch("benchmark.TRIALS", 1), patch("benchmark.median", mutating_median),
              patch("benchmark.data", return_value=(1.0, [1.0, 1.0, 1.0]))):
            result = evaluate("dev")
        self.assertEqual(result["results"]["clean"]["clipped_mean"], 0)

    def test_reproducible_and_robust_on_development(self):
        result = evaluate("dev")
        self.assertEqual(result, evaluate("dev"))
        self.assertFalse(result["test_is_secret"])
        self.assertLess(result["results"]["contaminated"]["clipped_mean"],
                        result["results"]["contaminated"]["mean"])
        self.assertEqual(set(result["results"]), {"clean", "mild", "contaminated"})


if __name__ == "__main__":
    unittest.main()
