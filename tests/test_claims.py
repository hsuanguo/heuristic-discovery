"""A trial can settle several questions without transferring results between them."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

SKILL = Path(__file__).resolve().parents[1] / "skills/heuristic-discovery"
sys.path.insert(0, str(SKILL / "scripts"))
from check_run import check, collect_metrics


class ClaimTests(unittest.TestCase):
    def setUp(self):
        source = (SKILL / "examples/claims.jsonl.example").read_text(encoding="utf-8")
        self.plan, self.result = map(json.loads, source.splitlines())
        self.claims = self.plan["claims"]
        self.records = self.result["claim_results"]

    def validate(self, **kwargs):
        lines = map(json.dumps, [self.plan, self.result])
        return check(lines, final=True, **kwargs)

    def test_examples_send_independent_signals(self):
        messages = []
        self.assertEqual(self.validate(gate_reports=messages, evidence_root=SKILL), (1, 1))
        self.assertIn("pair-index/all: reject (refuted)", messages)
        self.assertIn("pair-index/single: accept (supported)", messages)
        self.assertIn("pair-index/alarm: refuted (counterexample, record only)", messages)
        self.assertIn("pair-index/messages: proved (proof, record only)", messages)
        # Passing a numeric gate in the narrow claim never clears a broader one.
        self.records["all"]["decision"] = "accept"
        with self.assertRaisesRegex(ValueError, "claim all: cannot accept"):
            self.validate()

    def test_completeness_and_scope_are_frozen(self):
        original = self.records.pop("all")
        with self.assertRaisesRegex(ValueError, "exactly"):
            self.validate()
        self.records["different"] = original
        with self.assertRaisesRegex(ValueError, "exactly"):
            self.validate()
        self.records["all"] = self.records.pop("different")
        for field, value in (("metrics", {"x": 1}), ("decision", "accept"),
                             ("claims", {}), ("split", "fresh")):
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.result[field] = value
                self.validate()
            del self.result[field]
        self.records["single"]["assumptions"] = "all K"
        with self.assertRaisesRegex(ValueError, "unexpected fields"):
            self.validate()

    def test_definitions_require_exact_measurements(self):
        constraints = self.claims["all"]["constraints"]
        for value in ({}, [], {"index.max_bits": ""}, {"index.other": "unexpected"}):
            with self.subTest(definitions=value), self.assertRaisesRegex(ValueError, "line 1"):
                constraints["metric_definitions"] = value
                self.validate()
        constraints["metric_definitions"] = {"index.max_bits": "bits", "index.min_bits": "bits"}
        metrics = self.records["all"]["metrics"]
        with self.assertRaisesRegex(ValueError, "missing .*index.min_bits"):
            self.validate()
        metrics["index.min_bits"] = 1
        self.validate()
        metrics["other"] = 0
        with self.assertRaisesRegex(ValueError, "unexpected .*other"):
            self.validate()

    def test_strict_thresholds_reject_ties(self):
        g = self.claims["single"]["constraints"]["gates"][0]
        for op in (">", "<"):
            g["operator"] = op
            with self.subTest(op=op), self.assertRaisesRegex(ValueError, "cannot accept"):
                self.validate()
            g["threshold"] = 2 if op == "<" else 0
            self.validate()
            g["threshold"] = 1

    def test_exposure_and_adoption_are_distinct(self):
        claim, result = self.claims["single"], self.records["single"]
        claim["hypothesis_scope"] = "effect"
        with self.assertRaisesRegex(ValueError, "measured counts"):
            self.validate()
        result.update(opportunities=3, mechanism_activations=0)
        with self.assertRaisesRegex(ValueError, "zero measured exposure"):
            self.validate()
        result["hypothesis_verdict"] = "not_exercised"
        self.validate()
        claim["hypothesis_scope"] = "coverage"
        result["hypothesis_verdict"] = "refuted"
        self.validate()

    def test_standalone_theory_needs_no_experiment(self):
        self.plan = dict(trial_id="t", status="planned", claims={"x": self.claims["messages"]})
        self.result = dict(trial_id="t", status="completed", claim_results={"x": self.records["messages"]})
        self.validate()
        r = self.records["messages"]
        r.update(verdict="open", basis="partial")
        with self.assertRaisesRegex(ValueError, "failure_or_limitation"):
            self.validate()
        r.update(failure_or_limitation="one direction missing", next_experiment="bound it")
        self.validate()
        r["verdict"] = "proved"
        with self.assertRaisesRegex(ValueError, "inconsistent"):
            self.validate()

    def test_no_promotion_from_a_counterexample_or_sweep(self):
        for verd, basis in (("proved", "counterexample"), ("proved", "simulation"),
                            ("open", "proof"), ("refuted", "partial")):
            self.records["alarm"].update(verdict=verd, basis=basis)
            with self.subTest(basis=basis), self.assertRaisesRegex(ValueError, "inconsistent"):
                self.validate()
        r = self.records["alarm"]
        r.update(verdict="refuted", basis="exhaustion")
        with self.assertRaisesRegex(ValueError, "finite_domain"):
            self.validate()
        self.claims["alarm"]["finite_domain"] = "binary inputs of length three"
        with self.assertRaisesRegex(ValueError, "coverage"):
            self.validate()
        r["coverage"] = "Enumerated the 2**3 possibilities."
        self.validate()
        r["decision"] = "accept"
        with self.assertRaisesRegex(ValueError, "unexpected fields"):
            self.validate()

    def test_failure_is_per_claim_or_per_trial(self):
        self.records["single"] = dict(status="failed", evidence=["failure.log"],
                                      failure_or_limitation="out of memory")
        self.validate()
        self.records["single"]["metrics"] = {"index.max_bits": 1}
        self.validate()
        self.records["single"]["decision"] = "accept"
        with self.assertRaisesRegex(ValueError, "failed trial"):
            self.validate()
        self.result.update(status="failed", failure_or_limitation="aborted")
        with self.assertRaisesRegex(ValueError, "unexpected fields"):
            self.validate()
        del self.result["claim_results"]
        self.validate()

    def test_malformed_claims_fail_at_source(self):
        for key in ("kind", "assumptions", "falsifier", "mechanism", "predicted_observable"):
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "line 1"):
                val = self.claims["single"].pop(key)
                self.validate()
            self.claims["single"][key] = val
        self.claims["alarm"]["verdict"] = "proved"
        with self.assertRaisesRegex(ValueError, "unexpected fields"):
            self.validate()

    def test_evidence_is_scoped_to_the_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "evidence"
            root.mkdir()
            (root / "empty").touch()
            (root / "ok").write_text("record", encoding="utf-8")
            (root.parent / "external").write_text("elsewhere", encoding="utf-8")
            for r in self.records.values():
                r["evidence"] = ["ok"]
            self.validate(evidence_root=root)
            for name in ("empty", "missing", "../external", "..\\external",
                         str(root.resolve() / "ok"), ".", "C:/foo", ""):
                self.records["alarm"]["evidence"] = [name]
                with self.subTest(path=name), self.assertRaisesRegex(ValueError, "claim alarm"):
                    self.validate(evidence_root=root)

    def test_raw_duplicate_claim_ids_are_detected(self):
        for pair in (("claims", self.plan), ("claim_results", self.result)):
            key, row = pair
            duplicate = json.dumps(row).replace(f'"{key}": {{', f'"{key}": {{"single": null,')
            lines = [duplicate if r is row else json.dumps(r) for r in (self.plan, self.result)]
            with self.assertRaisesRegex(ValueError, "duplicate key single"):
                check(lines, final=True)


class MergeTests(unittest.TestCase):
    def test_narrower_namespace_and_exact_names(self):
        expected = {"window.bound": 0.04, "prefix.bound": 0.07}
        self.assertEqual(collect_metrics(("window", [("bound", 0.04)]),
                                         ("prefix", {"bound": 0.07}), expected=expected), expected)
        with self.assertRaisesRegex(ValueError, "metric names differ"):
            collect_metrics(("window", {"bound": 0.04}), expected=expected)

    def test_overwrites_rejected_before_serialization(self):
        with self.assertRaisesRegex(ValueError, "duplicate metric"):
            collect_metrics(("a", [("size", 1), ("size", 2)]))
        with self.assertRaisesRegex(ValueError, "duplicate metric"):
            collect_metrics(("a", {"size": 1}), ("a", {"size": 2}))
        for bad in (True, None, float("nan"), float("inf"), "7"):
            with self.subTest(value=bad), self.assertRaises(ValueError):
                collect_metrics(("a", {"size": bad}))
        for name in ("a.b", " a", "", 2):
            with self.subTest(name=name), self.assertRaises(ValueError):
                collect_metrics((name, {"b": 1}))
