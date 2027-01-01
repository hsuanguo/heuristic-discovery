"""Check the community index, task reports and archived evidence offline."""
import hashlib
from pathlib import Path
import re
import subprocess
import sys
import unittest
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
EXPERIMENTS = ROOT / "experiments"
TEMPLATE = ROOT / "skills/heuristic-discovery/assets/report.md"
LEVELS = {"Analytical", "Exploratory", "Evaluated", "Independently Tested", "Reproduced"}


def read(path):
    return path.read_text(encoding="utf-8")


def sections(markdown):
    parts = re.split(r"^## (.+)$", markdown, flags=re.MULTILINE)
    return dict(zip(parts[1::2], parts[2::2]))


class ExperimentReports(unittest.TestCase):
    def test_each_task_has_a_report_and_matching_index_entry(self):
        index = read(EXPERIMENTS / "README.md").splitlines()
        template = sections(read(TEMPLATE))
        self.assertEqual(len(template), 12)
        tasks = [p for p in EXPERIMENTS.iterdir()
                 if p.is_dir() and not p.name.startswith((".", "__"))]
        self.assertTrue(tasks)
        for task in tasks:
            with self.subTest(task=task.name):
                readme = read(task / "README.md")
                for name in ("CONTRACT.md", "REPORT.md", "REPRODUCTION.md"):
                    self.assertTrue(read(task / name).strip(), f"Empty {task.name}/{name}")
                    self.assertIn(f"({name})", readme)
                report = read(task / "REPORT.md")
                entries = [line for line in index if f"({task.name}/REPORT.md)" in line]
                self.assertEqual(len(entries), 1, "Link the task report once in the index")
                # Historical tasks and blocked exports may have only a Markdown edition.
                pdf = task / "REPORT.pdf"
                self.assertEqual("(REPORT.pdf)" in readme, pdf.is_file())
                self.assertEqual(f"({task.name}/REPORT.pdf)" in entries[0], pdf.is_file())
                if pdf.is_file():
                    data = pdf.read_bytes()
                    self.assertTrue(data.startswith(b"%PDF-") and data.rstrip().endswith(b"%%EOF"))
                level = entries[0].split("|")[2].strip()
                self.assertIn(level, LEVELS)
                for doc in (readme, report):
                    self.assertRegex(doc.replace("*", ""), rf"(?m)^Evidence level\s*[:—-]\s*{level}\s*$")
                body = sections(report)
                for section, prompt in template.items():
                    self.assertTrue(body.get(section, "").strip(), f"Missing content for {section}")
                    self.assertNotEqual(body[section].strip(), prompt.strip(), section)

    def test_homography_archives_match_published_scores(self):
        check = EXPERIMENTS / "homography/src/check_archive.py"
        subprocess.run([sys.executable, check], check=True, stdout=subprocess.DEVNULL)

    def test_iq_certificate_and_archived_artifacts(self):
        task = EXPERIMENTS / "iq-magnitude"
        for line in read(task / "results/SHA256SUMS").splitlines():
            digest, name = line.split()
            self.assertEqual(hashlib.sha256((task / name).read_bytes()).hexdigest(), digest, name)
        output = subprocess.check_output([sys.executable, task / "src/verify.py"], text=True)
        self.assertEqual(output, read(task / "results/certificate.txt"))

    def test_two_tone_source_locks_and_aggregates(self):
        task = EXPERIMENTS / "two-tone-super-resolution-estimation"
        for script in ("src/audit_results.py", "src/audit_samples.py", "paper-comparison/check_results.py"):
            with self.subTest(script=script):
                subprocess.run([sys.executable, task / script], check=True, stdout=subprocess.DEVNULL)

    def test_two_tone_abstract_compares_established_methods(self):
        task = EXPERIMENTS / "two-tone-super-resolution-estimation"
        report = read(task / "REPORT.md")
        abstract = sections(report)["Abstract"]
        for term in ("0.11", "DiskQ", "FB-ESPRIT", "Multistart NLS"):
            self.assertIn(term, abstract)
        self.assertNotRegex(abstract, r"\b(Coverage|Analytic|EqualAB|Vote)\b")
        # GitHub processes Markdown punctuation escapes before some $ displays.
        # Use fenced math so the indicator and its delimiters survive intact.
        self.assertNotIn("$$", report)
        formulas = re.findall(r"^```math\n(.*?)^```$", report, re.M | re.S)
        self.assertTrue(any(r"H_\tau" in f and r"\mathbf{1}[" in f for f in formulas))

    def test_published_figures_are_embedded_and_reproducible(self):
        renderer = EXPERIMENTS / "render_figures.py"
        subprocess.run([sys.executable, renderer, "--check"], check=True)
        for task, names in (("robust-location", ["error.svg"]),
                            ("homography", ["tradeoff.svg", "ablation.svg"]),
                            ("iq-magnitude", ["error.svg"]),
                            ("two-tone-super-resolution-estimation", ["hit-rates.svg", "sample-counts.svg", "resolution.svg"])):
            report = read(EXPERIMENTS / task / "REPORT.md")
            for name in names:
                with self.subTest(task=task, figure=name):
                    path = f"figures/{name}"
                    self.assertRegex(report, rf"!\[[^\]]+\]\({re.escape(path)}\)")
                    svg = ElementTree.parse(EXPERIMENTS / task / path).getroot()
                    self.assertEqual(svg.tag, "{http://www.w3.org/2000/svg}svg")
                    self.assertTrue(svg.findtext("{*}title"))
                    self.assertTrue(svg.findtext("{*}desc"))
