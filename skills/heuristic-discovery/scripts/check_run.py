#!/usr/bin/env python3
"""Validate a two-event ledger, with optional claim-specific results and evidence files."""
import argparse
from collections.abc import Mapping
from decimal import Decimal, InvalidOperation
import json
import math
import operator
from pathlib import Path, PureWindowsPath


OUTCOME_KEYS = {"decision", "hypothesis_verdict", "metrics", "reason", "failure_or_limitation",
                "opportunities", "mechanism_activations", "next_experiment", "cost", "evidence"}
GATE_OPERATORS = {">=": operator.ge, "<=": operator.le, ">": operator.gt, "<": operator.lt}
PROTOCOL = {"split", "command", "candidate_revision", "evaluator_revision", "seed_or_group_ids"}
CLAIM_FIELDS = {"kind", "assumptions", "hypothesis", "falsifier"}
EMPIRICAL_FIELDS = {"mechanism", "predicted_observable", "hypothesis_scope", "constraints"}


def number(token):
    if not math.isfinite(float(token)):
        raise ValueError(f"non-finite number {token}")
    # Preserve the recorded digits when a measurement is close to a gate.
    try:
        return Decimal(token)
    except InvalidOperation as exc:
        raise ValueError(f"invalid number {token}") from exc


def same_value(a, b):
    """Compare JSON data without equating booleans, integers and decimal tokens."""
    if type(a) is not type(b):
        return False
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(same_value(a[k], b[k]) for k in a)
    if isinstance(a, list):
        return len(a) == len(b) and all(same_value(x, y) for x, y in zip(a, b))
    return a == b


def unique_object(pairs):
    row = {}
    for key, value in pairs:
        if key in row:
            raise ValueError(f"duplicate key {key}")
        row[key] = value
    return row


def collect_metrics(*blocks, expected=None):
    """Combine (source, mapping or pairs) before any lossy dict update.

    Each component is a single name. Repeated source names are fine as
    long as their fields are disjoint. Output is a flat JSON-ready mapping.
    """
    values = {}

    def component(name):
        if not isinstance(name, str) or not name or name != name.strip() or "." in name:
            raise ValueError("expected a source and field without dots or edge whitespace")

    for source, items in blocks:
        component(source)
        if isinstance(items, Mapping):
            items = items.items()
        for field, value in items:
            component(field)
            key = f"{source}.{field}"
            if key in values:
                raise ValueError(f"duplicate metric {key}")
            if type(value) is not int and not (type(value) is float and math.isfinite(value)):
                raise ValueError(f"expected a finite numeric metric {key}")
            values[key] = value
    if not values:
        raise ValueError("no measurements")
    if expected is not None:
        check_names(values, expected)
    return values


def check_names(metrics, expected, partial=False):
    required = set(expected)
    missing = [] if partial else sorted(required - metrics.keys())
    extra = sorted(metrics.keys() - required)
    if missing or extra:
        raise ValueError(f"metric names differ: missing {missing}, unexpected {extra}")


def require_text(row, *keys):
    for key in keys:
        if not isinstance(row.get(key), str) or not row[key].strip():
            raise ValueError(f"expected nonempty {key}")


def check_protocol(row):
    require_text(row, "split", "command", "candidate_revision", "evaluator_revision")
    groups = row.get("seed_or_group_ids")
    if not isinstance(groups, list) or not groups or any(
            not (type(g) is int or isinstance(g, str) and g.strip()) for g in groups):
        raise ValueError("expected nonempty seed_or_group_ids")


def check_empirical_plan(row):
    require_text(row, "hypothesis", "mechanism", "predicted_observable", "falsifier")
    if row.get("hypothesis_scope") not in ("general", "effect", "coverage"):
        raise ValueError("expected hypothesis_scope: general, effect or coverage")
    constraints = row.get("constraints")
    if not isinstance(constraints, dict):
        raise ValueError("expected constraints object")
    require_text(constraints, "adoption")
    definitions = constraints.get("metric_definitions")
    if "metric_definitions" in constraints:
        if not isinstance(definitions, dict) or not definitions or any(
                not k.strip() or k != k.strip() or not isinstance(v, str) or not v.strip()
                for k, v in definitions.items()):
            raise ValueError("expected metric_definitions mapping names to nonempty descriptions")
    if "gates" in constraints:
        gates = constraints["gates"]
        if not isinstance(gates, list) or not gates:
            raise ValueError("expected a nonempty list of gates")
        for gate in gates:
            if not isinstance(gate, dict) or gate.keys() != {"metric", "operator", "threshold"}:
                raise ValueError("each gate needs exactly metric, operator and threshold")
            require_text(gate, "metric", "operator")
            if gate["operator"] not in GATE_OPERATORS or type(gate["threshold"]) not in (int, Decimal):
                raise ValueError("expected >=, <=, > or < and a numeric threshold")
            if definitions is not None and gate["metric"] not in definitions:
                raise ValueError(f"undefined gate metric {gate['metric']}")


def only_fields(row, allowed):
    extra = row.keys() - allowed
    if extra:
        raise ValueError("unexpected fields: " + ", ".join(sorted(extra)))


def check_plan(row):
    if "claims" not in row:
        check_protocol(row)
        check_empirical_plan(row)
        return
    only_fields(row, PROTOCOL | {"trial_id", "parent_id", "status", "claims", "notes"})
    claims = row["claims"]
    if not isinstance(claims, dict) or not claims:
        raise ValueError("expected claims keyed by claim ID")
    for name, claim in claims.items():
        if not name or name != name.strip() or not isinstance(claim, dict):
            raise ValueError("expected a nonempty claim ID and object")
        try:
            require_text(claim, *sorted(CLAIM_FIELDS))
            if claim["kind"] == "empirical":
                only_fields(claim, CLAIM_FIELDS | EMPIRICAL_FIELDS)
                check_protocol(row)
                check_empirical_plan(claim)
            elif claim["kind"] == "theory":
                only_fields(claim, CLAIM_FIELDS | {"finite_domain"})
                if "finite_domain" in claim:
                    require_text(claim, "finite_domain")
            else:
                raise ValueError("expected theory or empirical kind")
        except ValueError as exc:
            raise ValueError(f"claim {name}: {exc}") from exc


def check_gates(gates, row):
    issues = []
    for gate in gates:
        name, op, limit = gate["metric"], gate["operator"], gate["threshold"]
        if name not in row["metrics"]:
            issues.append(f"missing {name}")
        else:
            value = row["metrics"][name]
            if not GATE_OPERATORS[op](value, limit):
                issues.append(f"missed {name} {op} {limit} (observed {value})")
    report = f'{row["trial_id"]} numeric gates: ' + (", ".join(issues) or "met")
    if issues and row["decision"] == "accept":
        raise ValueError("cannot accept: " + report)
    return report


def check_counts(row):
    if "opportunities" not in row and "mechanism_activations" not in row:
        return None, None
    n, active = row.get("opportunities"), row.get("mechanism_activations")
    if type(n) is not int or type(active) is not int or not 0 <= active <= n:
        raise ValueError("expected integer counts with 0 <= mechanism_activations <= opportunities")
    return n, active


def check_metrics(row, plan):
    metrics = row.get("metrics")
    if not isinstance(metrics, dict) or not metrics or any(
            not k.strip() or type(v) not in (int, Decimal) for k, v in metrics.items()):
        raise ValueError("expected named numeric metrics")
    definitions = plan["constraints"].get("metric_definitions")
    if definitions is not None:
        check_names(metrics, definitions, partial=row["status"] == "failed")


def check_result(row, plan):
    n, active = check_counts(row)
    scope = plan["hypothesis_scope"]
    if scope == "general" and n is not None:
        raise ValueError("use effect or coverage scope for activation counts")
    if row["status"] == "failed":
        require_text(row, "failure_or_limitation")
        if row.get("decision") not in (None, "reject") or row.get("hypothesis_verdict") not in (None, "inconclusive"):
            raise ValueError("failed trial cannot establish a verdict or promote a candidate")
        if "metrics" in row:
            check_metrics(row, plan)
        return
    require_text(row, "reason", "next_experiment")
    if row.get("decision") not in ("accept", "retain", "reject"):
        raise ValueError("invalid candidate decision")
    verdict = row.get("hypothesis_verdict")
    if verdict not in ("supported", "refuted", "inconclusive", "not_exercised"):
        raise ValueError("invalid hypothesis_verdict")
    check_metrics(row, plan)
    # Exposure depends on the predeclared hypothesis, not the candidate decision.
    # A coverage test can refute a predicted trigger even if it never fires.
    exposure = n if scope == "coverage" else active
    if verdict == "not_exercised" and exposure != 0:
        raise ValueError("not_exercised requires zero measured exposure")
    if exposure == 0 and verdict != "not_exercised":
        raise ValueError("zero measured exposure requires not_exercised")
    if scope == "coverage" and n is None and verdict in ("supported", "refuted"):
        raise ValueError("coverage verdict requires measured counts")


def check_evidence(result, root):
    paths = result.get("evidence")
    if not isinstance(paths, list) or not paths or any(
            not isinstance(p, str) or not p.strip() for p in paths):
        raise ValueError("expected a nonempty list of evidence paths")
    if root is not None:
        root = Path(root).resolve(strict=True)
        for name in paths:
            relative = Path(name)
            windows = PureWindowsPath(name)
            if relative.anchor or windows.anchor or ".." in windows.parts:
                raise ValueError(f"evidence must stay within root: {name}")
            path = (root / relative).resolve()
            if not path.is_relative_to(root) or not path.is_file() or path.stat().st_size == 0:
                raise ValueError(f"missing, external or empty evidence: {name}")


def check_theory(result, claim):
    """Only check the stated basis and record, never the truth of a proof."""
    only_fields(result, {"status", "verdict", "basis", "reason", "evidence", "coverage",
                         "failure_or_limitation", "next_experiment"})
    require_text(result, "verdict", "basis", "reason")
    basis = result["basis"]
    supported = {
        "proof": ("proved", "refuted"),
        "counterexample": ("refuted",),
        "exhaustion": ("proved", "refuted"),
        "partial": ("open",),
    }
    if result["verdict"] not in supported.get(basis, ()):
        raise ValueError("theory verdict inconsistent with basis")
    if basis == "exhaustion":
        require_text(claim, "finite_domain")
        require_text(result, "coverage")
    elif "coverage" in result:
        raise ValueError("coverage is reserved for finite exhaustion")
    if result["verdict"] == "open":
        require_text(result, "failure_or_limitation", "next_experiment")


def check_empirical_result(row, plan, reports):
    check_result(row, plan)
    if row["status"] == "completed" and "gates" in plan["constraints"]:
        reports.append(check_gates(plan["constraints"]["gates"], row))


def check_claim_results(row, plan, reports, root):
    common = {"trial_id", "status", "cost", "evidence", "failure_or_limitation", "next_experiment"}
    if row["status"] == "failed":
        only_fields(row, common)
        require_text(row, "failure_or_limitation")
        return
    only_fields(row, common | {"claim_results"})
    results = row.get("claim_results")
    if not isinstance(results, dict) or results.keys() != plan["claims"].keys():
        raise ValueError("claim_results must cover exactly the planned claim IDs")
    for name, claim in plan["claims"].items():
        result = results[name]
        label = f"{row['trial_id']}/{name}"
        try:
            if not isinstance(result, dict):
                raise ValueError("expected a result object")
            check_evidence(result, root)
            if result.get("status") == "failed":
                fields = {"status", "failure_or_limitation", "evidence", "next_experiment"}
                if claim["kind"] == "empirical":
                    fields.update({"metrics", "opportunities", "mechanism_activations"})
                    check_result(result, claim)
                else:
                    require_text(result, "failure_or_limitation")
                only_fields(result, fields)
                reports.append(f"{label}: failed")
            elif result.get("status", "completed") != "completed":
                raise ValueError("expected completed or failed claim")
            elif claim["kind"] == "theory":
                check_theory(result, claim)
                reports.append(f"{label}: {result['verdict']} ({result['basis']}, record only)")
            else:
                only_fields(result, OUTCOME_KEYS | {"status"})
                if (claim["hypothesis_scope"] == "effect"
                        and result.get("hypothesis_verdict") in ("supported", "refuted")
                        and "mechanism_activations" not in result):
                    raise ValueError("effect verdict requires measured counts")
                check_empirical_result(dict(result, trial_id=label, status="completed"), claim, reports)
                reports.append(f"{label}: {result['decision']} ({result['hypothesis_verdict']})")
        except ValueError as exc:
            raise ValueError(f"claim {name}: {exc}") from exc


def check(lines, final=False, *, gate_reports=None, evidence_root=None):
    plans, closed = {}, set()
    reports = []
    for index, line in enumerate(lines, 1):
        try:
            row = json.loads(line, parse_constant=number, parse_float=number, object_pairs_hook=unique_object)
            if not isinstance(row, dict):
                raise ValueError("expected an object")
            require_text(row, "trial_id", "status")
            trial, status = row["trial_id"], row["status"]
            if status == "planned":
                if trial in plans:
                    raise ValueError(f"duplicate plan for {trial}")
                if (OUTCOME_KEYS | {"claim_results", "verdict", "basis"}).intersection(row):
                    raise ValueError("plan contains outcome fields")
                check_plan(row)
                plans[trial] = row
            elif status in ("completed", "failed"):
                if trial not in plans or trial in closed:
                    raise ValueError(f"no open plan for {trial}")
                plan = plans[trial]
                for key, value in row.items():
                    if key == "status" or key in OUTCOME_KEYS or (key == "claim_results" and "claims" in plan):
                        continue
                    if key not in plan:
                        raise ValueError(f"result adds unplanned field {key}")
                    if not same_value(value, plan[key]):
                        raise ValueError(f"result changes planned {key}")
                if evidence_root is not None and "evidence" in row:
                    check_evidence(row, evidence_root)
                if "claims" in plan:
                    check_claim_results(row, plan, reports, evidence_root)
                else:
                    check_empirical_result(row, plan, reports)
                closed.add(trial)
            else:
                raise ValueError(f"unknown status {status}")
        except ValueError as exc:
            raise ValueError(f"line {index}: {exc}") from exc
    if not plans:
        raise ValueError("empty ledger")
    if final and len(closed) != len(plans):
        raise ValueError("unfinished trials: " + ", ".join(sorted(plans.keys() - closed)))
    if gate_reports is not None:
        gate_reports.extend(reports)
    return len(plans), len(closed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ledger", type=Path)
    parser.add_argument("--final", action="store_true", help="require an outcome for every plan")
    parser.add_argument("--evidence-root", type=Path, help="verify that listed evidence files exist under this root")
    args = parser.parse_args()
    reports = []
    try:
        with args.ledger.open(encoding="utf-8") as lines:
            planned, closed = check(lines, args.final, gate_reports=reports, evidence_root=args.evidence_root)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    for report in reports:
        print(report)
    print(f"{planned} planned, {closed} closed")


if __name__ == "__main__":
    main()
