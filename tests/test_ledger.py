"""Regression tests for the optional experiment log and its worked example."""
import hashlib
import json
from pathlib import Path
from statistics import mean, median, stdev
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/heuristic-discovery"
DEMO = ROOT / "experiments/robust-location"
sys.path.insert(0, str(SKILL / "scripts"))
sys.path.insert(0, str(DEMO))
from check_run import check
from benchmark import data, estimate, evaluate


class LedgerTests(unittest.TestCase):
    def setUp(self):
        lines = (SKILL / "assets/experiments.jsonl.example").read_text(encoding="utf-8").splitlines()
        self.plan, self.result = map(json.loads, lines)

    def validate(self, *rows, final=True):
        return check(map(json.dumps, rows), final=final)

    def test_worked_example_matches_the_demo(self):
        self.assertEqual(self.validate(self.plan, self.result), (1, 1))
        self.assertEqual(self.result["hypothesis_verdict"], "supported")
        self.assertEqual(self.result["decision"], "reject")
        for field, path in [("candidate_revision", "candidate.py"), ("evaluator_revision", "benchmark.py")]:
            # Compare with the LF source stored in Git, even on CRLF checkouts.
            source = (DEMO / path).read_text(encoding="utf-8").encode("utf-8")
            self.assertEqual(self.plan[field], hashlib.sha256(source).hexdigest())
        scores = evaluate("dev")["results"]["contaminated"]
        for method, score in scores.items():
            self.assertAlmostEqual(self.result["metrics"][method + "_mse"], score, places=5)
        cases = [data(seed, 0.2)[1] for seed in range(21000, 21300)]
        self.assertEqual(self.result["opportunities"], len(cases))
        self.assertEqual(self.result["mechanism_activations"],
                         sum(estimate(xs) != mean(xs) for xs in cases))

    def test_report_example_recomputes_unrounded_paired_differences(self):
        report = (SKILL / "references/reporting.md").read_text(encoding="utf-8")
        groups = [data(seed, 0.2) for seed in range(21000, 21300)]
        candidate = [(estimate(xs) - truth) ** 2 for truth, xs in groups]
        self.assertIn(f"| Clipped mean | {mean(candidate):.5f} |", report)
        for control, label in ((mean, "Arithmetic mean"), (median, "Median")):
            baseline = [(control(xs) - truth) ** 2 for truth, xs in groups]
            paired = [a - b for a, b in zip(candidate, baseline)]
            se = stdev(paired) / len(groups) ** 0.5
            diff = f"{mean(paired):+.5f}".replace("-", "−")
            self.assertIn(f"| {label} | {mean(baseline):.5f} | {diff} ({se:.5f}) |", report)

    def test_final_requires_closure_including_failed_runs(self):
        self.assertEqual(self.validate(self.plan, final=False), (1, 0))
        with self.assertRaisesRegex(ValueError, "unfinished"):
            self.validate(self.plan)
        failed = dict(trial_id=self.plan["trial_id"], status="failed", failure_or_limitation="timeout")
        self.assertEqual(self.validate(self.plan, failed), (1, 1))
        for row in [dict(failed, decision="accept"), dict(failed, failure_or_limitation="")]:
            with self.assertRaises(ValueError):
                self.validate(self.plan, row)

    def test_plan_and_outcome_order(self):
        p, r = self.plan, self.result
        for rows in [(), (r,), (p, p), (p, r, r), (dict(p, decision="accept"), r),
                     (p, dict(r, split="test")), (p, dict(r, falsifier="changed"))]:
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                self.validate(*rows)

    def test_counts_measure_exposure_not_adoption(self):
        idle = dict(self.result, mechanism_activations=0, hypothesis_verdict="not_exercised")
        self.assertEqual(self.validate(self.plan, idle), (1, 1))
        for changes in [dict(hypothesis_verdict="refuted"), dict(hypothesis_verdict="supported"),
                        dict(mechanism_activations=1), dict(mechanism_activations=-1),
                        dict(mechanism_activations=False), dict(opportunities=None),
                        dict(mechanism_activations=301, hypothesis_verdict="supported")]:
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.validate(self.plan, dict(idle, **changes))

    def test_plan_freezes_sample_scope_adoption_and_hypothesis_scope(self):
        p, r = self.plan, self.result
        for field in ("constraints", "seed_or_group_ids", "hypothesis_scope"):
            incomplete = {k: v for k, v in p.items() if k != field}
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "line 1"):
                self.validate(incomplete, dict(r, **{field: p[field]}))
        for changes in ({"constraints": {}}, {"constraints": {"adoption": " "}},
                        {"seed_or_group_ids": []}, {"seed_or_group_ids": [True]},
                        {"hypothesis_scope": "unknown"}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.validate(dict(p, **changes), r)
        for changes in ({"constraints": {"adoption": "accept now"}},
                        {"seed_or_group_ids": ["selected after scoring"]},
                        {"hypothesis_scope": "coverage"}, {"extra_plan_field": "late"}):
            with self.subTest(changes=changes), self.assertRaisesRegex(ValueError, "line 2"):
                self.validate(p, dict(r, **changes))
        self.assertEqual(self.validate(p, dict(r, constraints=p["constraints"])), (1, 1))

    def test_coverage_and_effect_have_distinct_exposure(self):
        p = dict(self.plan, hypothesis_scope="coverage",
                 predicted_observable="At least one eligible case fires.",
                 falsifier="Zero activations in 20 opportunities.")
        r = dict(self.result, opportunities=20, mechanism_activations=0,
                 hypothesis_verdict="refuted", decision="reject",
                 reason="The trigger did not fire in any eligible case.")
        self.assertEqual(self.validate(p, r), (1, 1))
        with self.assertRaises(ValueError):
            self.validate(self.plan, r)
        with self.assertRaises(ValueError):
            self.validate(p, dict(r, hypothesis_verdict="not_exercised"))
        with self.assertRaises(ValueError):
            self.validate(p, dict(r, opportunities=0))
        self.assertEqual(self.validate(p, dict(r, opportunities=0,
                                              hypothesis_verdict="not_exercised")), (1, 1))
        unknown = {k: v for k, v in r.items() if k not in
                   ("opportunities", "mechanism_activations")}
        with self.assertRaises(ValueError):
            self.validate(p, unknown)
        self.assertEqual(self.validate(p, dict(unknown, hypothesis_verdict="inconclusive")), (1, 1))
        self.assertEqual(self.validate(dict(p, hypothesis_scope="general"), unknown), (1, 1))
        with self.assertRaises(ValueError):
            self.validate(dict(p, hypothesis_scope="general"), r)

    def test_failed_trials_validate_partial_counts_and_metrics(self):
        p = self.plan
        failed = dict(trial_id=p["trial_id"], status="failed", failure_or_limitation="timeout")
        self.assertEqual(self.validate(p, dict(failed, opportunities=20,
                                              mechanism_activations=0)), (1, 1))
        for changes in ({"opportunities": 4, "mechanism_activations": 5},
                        {"opportunities": 20}, {"opportunities": None, "mechanism_activations": None},
                        {"metrics": {"m": True}}, {"extra_plan_field": "late"}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.validate(p, dict(failed, **changes))

    def test_bad_numbers_and_duplicate_keys_fail_with_line_number(self):
        for token in ["NaN", "Infinity", "-Infinity", "1e999", "true", '"NaN"', '1,"m":2']:
            result = dict(self.result, metrics={"m": "SENTINEL"})
            line = json.dumps(result).replace('"SENTINEL"', token)
            with self.subTest(token=token), self.assertRaisesRegex(ValueError, "line 2"):
                check([json.dumps(self.plan), line])

    def test_all_gates_apply_to_one_candidate_independently_of_verdict(self):
        gates = [{"metric": "quality_lcb", "operator": ">=", "threshold": 0.9},
                 {"metric": "peak_bytes", "operator": "<=", "threshold": 4096},
                 {"metric": "throughput", "operator": ">=", "threshold": 100}]
        p = dict(self.plan, constraints={"adoption": "Meet all limits.", "gates": gates})
        metrics = dict(quality_lcb=0.9, peak_bytes=4096, throughput=100)
        r = dict(self.result, decision="accept", metrics=metrics)
        reports = []
        self.assertEqual(check(map(json.dumps, (p, r)), final=True, gate_reports=reports), (1, 1))
        self.assertIn("numeric gates: met", reports[0])
        self.assertEqual(self.validate(p, dict(r, decision="reject")), (1, 1))
        for changes in (dict(quality=0.96, quality_lcb=0.89),
                        dict(peak_bytes=4097), dict(throughput=99)):
            with self.subTest(changes=changes), self.assertRaisesRegex(ValueError, "line 2: .*missed"):
                self.validate(p, dict(r, metrics=dict(metrics, **changes)))

        # A good point estimate cannot replace a missing bound. List every issue.
        partial = dict(r, metrics=dict(quality=0.96, peak_bytes=4100, throughput=100))
        with self.assertRaisesRegex(ValueError, "missing quality_lcb, missed peak_bytes"):
            self.validate(p, partial)
        for decision in ("retain", "reject"):
            reports = []
            rows = (p, dict(partial, decision=decision, hypothesis_verdict="supported"))
            self.assertEqual(check(map(json.dumps, rows), final=True, gate_reports=reports), (1, 1))
            self.assertIn("missing quality_lcb, missed peak_bytes", reports[0])

    def test_invalid_or_rewritten_gates(self):
        gate = {"metric": "cost", "operator": "<=", "threshold": 1}
        for gates in ([], None, gate, [False], [{}], [dict(gate, metric=" ")],
                      [dict(gate, operator="=>")], [dict(gate, operator=[])],
                      [dict(gate, threshold=True)], [dict(gate, threshold="1")],
                      [dict(gate, weight=0)]):
            p = dict(self.plan, constraints={"adoption": "Limit cost.", "gates": gates})
            with self.subTest(gates=gates), self.assertRaisesRegex(ValueError, "line 1"):
                self.validate(p, final=False)
        p = dict(self.plan, constraints={"adoption": "Limit cost.", "gates": [gate]})
        for threshold in (2, True, "1"):
            changed = dict(p["constraints"], gates=[dict(gate, threshold=threshold)])
            with self.assertRaisesRegex(ValueError, "changes planned constraints"):
                self.validate(p, dict(self.result, constraints=changed))

    def test_gate_compares_the_recorded_decimal_without_rounding(self):
        for op, limit, value in ((">=", 0.9, "0.89999999999999999"),
                                 ("<=", 0.9, "0.90000000000000001"),
                                 ("<=", 0, "1e-999")):
            gate = {"metric": "m", "operator": op, "threshold": limit}
            p = dict(self.plan, constraints={"adoption": "Meet limit.", "gates": [gate]})
            r = dict(self.result, decision="accept", metrics={"m": "SENTINEL"})
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "missed m"):
                check([json.dumps(p), json.dumps(r).replace('"SENTINEL"', value)])


if __name__ == "__main__":
    unittest.main()
