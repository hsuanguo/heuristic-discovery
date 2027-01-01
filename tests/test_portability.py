"""Validate the publishable subset, including what Git actually stores."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

SKILL = Path(__file__).resolve().parents[1] / "skills/heuristic-discovery"
sys.path.insert(0, str(SKILL / "scripts"))
import check_portability as portable
import freeze


class PortabilityTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve() / "nested study"
        self.root.mkdir()
        self.path = self.root / "release.json"
        self.file = self.root / "source.py"
        self.file.write_bytes(b"print(1)\n")

    def export(self, *files):
        return freeze.create(self.root, self.path, list(files or ["source.py"]))

    def verify(self, **opts):
        return portable.audit(self.root, self.path.name, **opts)

    def test_no_implicit_replay_and_lf_manifest(self):
        command = self.root / "instruction"
        command.write_text("python source.py", encoding="utf-8")
        self.export("source.py", "instruction")
        self.assertNotIn(b"\r", self.path.read_bytes())
        with mock.patch.object(subprocess, "run") as run:
            self.assertEqual(self.verify(), 2)
            run.assert_not_called()
        with self.assertRaises(FileExistsError):
            self.export()

    def test_only_declared_files_are_present_for_replay(self):
        self.export()
        (self.root / "undeclared").touch()
        probe = ("import os, pathlib, sys\n"
                 "assert not any(k in os.environ for k in ('PYTHONPATH','PYTHONHOME','NODE_PATH'))\n"
                 "assert pathlib.Path('source.py').is_file()\n"
                 "assert not pathlib.Path('undeclared').exists()\n"
                 "pathlib.Path('scratch').touch()\n")
        self.assertEqual(self.verify(run=[sys.executable, "-c", probe]), 1)
        self.assertFalse((self.root / "scratch").exists())
        needs = "import pathlib,sys; sys.exit(0 if pathlib.Path('undeclared').exists() else 4)"
        with self.assertRaises(subprocess.CalledProcessError) as ctx:
            self.verify(run=[sys.executable, "-c", needs])
        self.assertEqual(ctx.exception.returncode, 4)

    def test_replay_cannot_change_frozen_inputs_silently(self):
        self.export()
        for name in ("source.py", "release.json"):
            before = (self.root / name).read_bytes()
            cmd = f"from pathlib import Path; Path({name!r}).write_text('modified')"
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "changed"):
                self.verify(run=[sys.executable, "-c", cmd])
            self.assertEqual((self.root / name).read_bytes(), before)
        with self.assertRaises(ValueError):
            self.verify(run=[])
        with self.assertRaises(subprocess.TimeoutExpired):
            self.verify(run=[sys.executable, "-c", "import time; time.sleep(1)"], timeout=.05)

    def test_cli_and_claim_example_in_a_clean_tree(self):
        files = ["examples/" + name for name in ("switching.py", "switching.md", "claims.jsonl.example")]
        (self.root / "examples").mkdir()
        for p in files:
            shutil.copyfile(SKILL / p, self.root / p)
        self.export(*files)
        check = SKILL / "scripts/check_portability.py"
        out = subprocess.check_output([sys.executable, "-B", str(check), "--root", str(self.root),
                                       "--manifest", self.path.name, "--ledger", files[-1],
                                       "--run", sys.executable, "-B", files[0]], text=True)
        self.assertIn("messages=6 bits=3", out)
        self.assertIn("Verified 3 listed files", out)
        self.assertIn("command succeeded", out)

    def test_missing_evidence_does_not_leak_from_original_tree(self):
        claim = "examples/claims.jsonl.example"
        (self.root / "examples").mkdir()
        shutil.copyfile(SKILL / claim, self.root / claim)
        shutil.copyfile(SKILL / "examples/switching.py", self.root / "examples/switching.py")
        self.export(claim)
        with self.assertRaisesRegex(ValueError, "missing, external or empty"):
            self.verify(ledger=claim)
        with self.assertRaisesRegex(ValueError, "include the ledger"):
            self.verify(ledger="other")

    def test_invalid_paths_aliases_and_devices(self):
        for name in ("x/../y", "/root", "a\\b", "a//b", ".git/config", "C:/x", "nul.txt",
                     "aux", "foo/COM1.log", "dir/LPT²", "trailing.", "file ", "d/fi?le", "a:b"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                portable.portable_paths([name])
        for names in (["Data/F", "data/g"], ["a", "A"], ["café", "cafe\u0301"]):
            with self.subTest(names=names), self.assertRaisesRegex(ValueError, "collision"):
                portable.portable_paths(names)
        portable.portable_paths(["Data/a", "Data/b", "a.b", "脚本/参数.json"])
        for name in ("..\\source.py", "/x", "../x", "C:foo", str(self.file)):
            with self.subTest(name=name), self.assertRaises(ValueError):
                freeze.record(self.root, name)

    def test_duplicate_json_keys_and_implicit_boolean_coercion(self):
        self.file.write_bytes(b"x")
        data = self.export()
        for bad in (dict(data, schema=True), dict(data, files=[dict(data["files"][0], size=True)]),
                    dict(data, files=data["files"] * 2), dict(data, files=[None])):
            self.path.write_text(json.dumps(bad), encoding="utf-8")
            with self.assertRaises(ValueError):
                self.verify()
        self.path.write_text('{"schema":2,' + json.dumps(data)[1:], encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Duplicate manifest key"):
            self.verify()

    def test_hash_includes_exact_line_endings(self):
        self.export()
        self.file.write_bytes(b"print(1)\r\n")
        with self.assertRaisesRegex(ValueError, "File changed"):
            self.verify()

    @unittest.skipUnless(shutil.which("git"), "optional Git check")
    def test_raw_commit_under_subdirectory(self):
        def git(*args):
            return subprocess.check_output(["git", "-C", str(self.root.parent),
                                            "-c", "user.name=Local test",
                                            "-c", "user.email=test@example.invalid",
                                            "-c", "core.autocrlf=false",
                                            "-c", "commit.gpgsign=false",
                                            "-c", "core.hooksPath=disabled-hooks",
                                            *args], stderr=subprocess.STDOUT)
        git("init", "-q")
        (self.root / ".gitattributes").write_bytes(b"source.py text eol=lf\nrelease.json -text\n")
        self.file.write_bytes(b"print(1)\r\n")
        self.export()
        git("add", "nested study/.gitattributes", "nested study/release.json")
        git("commit", "-qm", "Missing dependency")
        with self.assertRaisesRegex(ValueError, "missing regular file in Git HEAD"):
            self.verify(git_head=True)
        git("add", "nested study/source.py")
        git("commit", "-qm", "Git normalizes CRLF")
        with self.assertRaisesRegex(ValueError, "File changed"):
            self.verify(git_head=True)
        (self.root / ".gitattributes").write_bytes(b"* -text\n")
        git("add", "nested study/.gitattributes")
        git("add", "--renormalize", "nested study/source.py")
        git("commit", "-qm", "Preserve original bytes")
        self.assertEqual(self.verify(git_head=True), 1)
        self.path.write_bytes(self.path.read_bytes() + b"\n")
        with self.assertRaisesRegex(ValueError, "manifest bytes changed"):
            self.verify(git_head=True)
