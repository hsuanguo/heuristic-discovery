"""Offline tests for the optional report exporter and its failure modes."""
from importlib.util import find_spec
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills" / "heuristic-discovery" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import render_report


class ReportExport(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.output = self.root / "REPORT.pdf"

    @unittest.skipUnless(find_spec("typst") and find_spec("pypdf") and
                         (shutil.which("pandoc") or find_spec("pypandoc")),
                         "optional PDF toolchain is unavailable")
    def test_example_fits_the_first_page_with_the_stronger_competitor(self):
        from pypdf import PdfReader

        guide = (SCRIPTS.parent / "references/reporting.md").read_text(encoding="utf-8")
        example = guide.split("```markdown\n")[1].split("```")[0]
        (self.root / "REPORT.md").write_text(
            example + "\n## Problem\n\n" + "Further analysis. " * 600, encoding="utf-8")
        doc = PdfReader(render_report.build(self.root), strict=True)
        self.assertGreater(len(doc.pages), 1)
        first = doc.pages[0].extract_text()
        for phrase in ("contamination", "median", "adoption", "0.06043", "0.14450",
                       "0.95499", "0.08406", "0.81050", "0.06793", "independent data"):
            self.assertIn(phrase, first)

    def test_old_pdf_survives_failed_conversion(self):
        self.output.write_bytes(b"previous")
        with patch.object(render_report, "render", side_effect=RuntimeError("failed")) as render:
            with self.assertRaises(FileExistsError):
                render_report.build(self.root)
            render.assert_not_called()
            with self.assertRaises(RuntimeError):
                render_report.build(self.root, replace=True)
        self.assertEqual(self.output.read_bytes(), b"previous")

    def test_links_are_portable_and_images_stay_local(self):
        base = "https://example.org/repo/task/"
        (self.root / "a plot.svg").touch()

        def item(kind, href):
            return {"t": kind, "c": [["", [], []], [], [href, ""]]}

        nodes = [item("Link", "src/run.py#demo"), item("Link", "#results"),
                 item("Link", "https://example.org/paper"), item("Image", "a%20plot.svg")]
        render_report.prepare(nodes, self.root, base)
        self.assertEqual([node["c"][2][0] for node in nodes],
                         [base + "src/run.py#demo", "#results", "https://example.org/paper", "a plot.svg"])
        for path in ("missing.svg", "https://example.org/a.png", "/path/plot.png",
                     Path(__file__).resolve().as_uri(), "%2e%2e/plot.png"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                render_report.prepare(item("Image", path), self.root, base)

        for path in ("https://user:pass@example.org/doc", "file:///docs/private.txt",
                     "C:/Users/Example/doc.txt", "/home/example/private/doc.txt",
                     "/Users/example/doc.txt", "%2Fhome%2Fexample%2Fdoc.txt",
                     "%5C%5Cserver%5Cshare%5Cdoc.txt", "//server/share/doc.txt"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                render_report.prepare(item("Link", path), self.root, base)

    def test_credentials_do_not_enter_the_pdf(self):
        with self.assertRaises(ValueError):
            render_report.build(self.root, base_url="https://name:password@example.org/")
        self.assertFalse(self.output.exists())

    @unittest.skipUnless(find_spec("typst") and find_spec("pypdf") and
                         (shutil.which("pandoc") or find_spec("pypandoc")),
                         "optional PDF toolchain is unavailable")
    def test_render_report_with_math_plot_and_link(self):
        from pypdf import PdfReader

        test = self.root / "REPORT.md"
        test.write_text(
            "# Short study\n\n**Evidence level** - Evaluated\n\n"
            "## Results\n\nAccuracy reached 81.13%. See [code](src/example.py).\n\n"
            "$$\nH_k = \\frac{1}{\\sqrt{N}} \\sum_{i=1}^{N} x_i\n$$\n\n"
            "| Method | Hits |\n|---|---:|\n| Baseline | 41 |\n\n"
            "![Trial](trial.svg)\n", encoding="utf-8")
        plot = self.root / "trial.svg"
        plot.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="120" height="22">'
                        '<rect width="100" height="10" fill="blue"/></svg>', encoding="utf-8")
        source = test.read_bytes()
        base = "https://example.org/revision/task/"
        result = render_report.build(self.root, base)
        self.assertEqual(result, self.output)
        self.assertEqual(test.read_bytes(), source)
        original = result.read_bytes()
        reader = PdfReader(result, strict=True)
        self.assertEqual(reader.metadata.title, "Short study")
        content = " ".join(p.extract_text() for p in reader.pages)
        for label in ("Evaluated", "Results", "81.13%", "Baseline"):
            self.assertIn(label, content)
        self.assertNotIn(r"\frac", content)
        urls = [a.get_object().get("/A", {}).get("/URI")
                for p in reader.pages for a in p.get("/Annots", [])]
        self.assertIn(base + "src/example.py", urls)
        test.write_text(r"Bad math $\nosuchmacro{x}$", encoding="utf-8")
        with self.assertRaises(RuntimeError):
            render_report.build(self.root, base, replace=True)
        self.assertEqual(self.output.read_bytes(), original)
        test.write_bytes(source)
        plot.unlink()
        with self.assertRaises(ValueError):
            render_report.build(self.root, base, replace=True)
        self.assertEqual(self.output.read_bytes(), original)


if __name__ == "__main__":
    unittest.main()
