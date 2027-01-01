"""Offline regression tests. No NumPy, Node, audio files or simulations required."""
import json
from pathlib import Path
import re
import runpy
import subprocess
import sys
import unittest


TASK = Path(__file__).resolve().parents[1] / "experiments" / "adaptive-filter-output-correction"


def check(relative_path):
    return subprocess.check_output(
        [sys.executable, "-B", "-X", "utf8", str(TASK / relative_path)],
        cwd=TASK, text=True, encoding="utf8",
    )


class AdaptiveFilterOutputCorrectionTests(unittest.TestCase):
    def test_only_english_pdf_is_published_and_linked(self):
        directory = TASK / "online/output/pdf"
        pdf = directory / f"{TASK.name}-en.pdf"
        self.assertEqual(sorted(directory.glob("*.pdf")), [pdf])
        with pdf.open("rb") as f:
            self.assertEqual(f.read(5), b"%PDF-")
        for parent in (TASK.parent, TASK, TASK / "online"):
            target = pdf.relative_to(parent).as_posix()
            index = (parent / "README.md").read_text(encoding="utf8")
            self.assertIn(f"]({target})", index)
            self.assertNotIn(f"{TASK.name}-zh.pdf", index)

    def test_sources_including_archived_failure(self):
        self.assertIn("Verified 26 closed plans", check("online/audit_locks.py"))

    def test_exact_precision_and_delay_examples(self):
        out = check("online/test_lattice.py")
        self.assertIn("exact scalar identities 1800", out)
        self.assertIn("cofactor matrices 729", out)

    def test_paired_measurements_and_conclusions(self):
        out = check("src/check_archive.py")
        self.assertEqual(out.splitlines()[-4:], [
            "general fail", "delayed pass", "causal pass", "capped pass",
        ])

    def test_both_abstracts_use_paired_comparisons(self):
        q = json.loads((TASK / "online/results/paired-baselines.json").read_bytes())
        for path in ("REPORT.md", "online/REPORT.md"):
            summary = (TASK / path).read_text(encoding="utf8").split("## Problem")[0]
            summary = summary.replace("**", "")
            for key in ("guard", "clip", "weak", "rls"):
                gain = q["gain_db"][key]
                cell = f"{gain['mean']:.2f} [{gain['low']:.2f}, {gain['high']:.2f}]"
                self.assertIn(cell, summary)
                self.assertIn(f"{q['mean_group_rms'][key]:.5f}", summary)
            for key in ("rls", "weak", "clip"):
                diff = q["guard_minus_method_db"][key]
                self.assertIn(f"{abs(diff['mean']):.2f} dB", summary)
            self.assertIn(f"{q['weak_midpoint']['guard_minus_db']['mean']:.2f} dB", summary)
            self.assertIn("14.13 dB", summary)

    def test_decisions_stay_separate_if_one_claim_fails(self):
        decisions = runpy.run_path(str(TASK / "src/check_archive.py"))["decisions"]

        def metrics(name):
            path = TASK / "online" / "results" / f"{name}.json"
            return json.loads(path.read_bytes())["metrics"]

        d, p = metrics("dynamic"), metrics("prefix-final")
        result = decisions(dict(d, tv_bad=1 / 512), dict(p, cap_lcb=.5))
        self.assertEqual(result, {
            "general": False, "delayed": False, "causal": True, "capped": False,
        })

    def test_study_has_no_broken_local_links(self):
        for doc in TASK.rglob("*.md"):
            for path in re.findall(r"\]\(([^)]+)\)", doc.read_text(encoding="utf8")):
                if path.startswith(("https://", "http://", "#")):
                    continue
                with self.subTest(doc=doc.name, path=path):
                    target = doc.parent / path.partition("#")[0]
                    self.assertTrue(target.exists(), f"Missing target in {doc}")
