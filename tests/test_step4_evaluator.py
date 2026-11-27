"""
Pytest suite for Langkah 4 (Scientific Evaluator & Chapter 4 Benchmarking).

Converted from the original manual ``main()`` script into real pytest tests that
validate the *mathematics* of the evaluation — the numbers that go straight into
Chapter 4 of the thesis.

Key guarantees tested here:
  * Confusion-matrix arithmetic (TP/TN/FP/FN) is self-consistent.
  * Precision / Recall / F1 / Accuracy match hand-computed values.
  * **C2 regression guard**: Coverage Rate must be derived from *actually tested*
    endpoints, never an artificial 100%.
  * Chapter-4 Markdown/JSON export is produced and well-formed.

Author: Aditya Putra Ramadhan (NIM: 11230910000016)
"""

import json
import math
import os

import pytest

from evaluator.metrics import EvaluationResult, ScientificEvaluator


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
def _all_vuln_findings(evaluator):
    """Build findings that flag every vulnerable GT endpoint as VULNERABLE."""
    findings = []
    for ep in evaluator.ground_truth["endpoints"]:
        if ep["vulnerable"]:
            findings.append({
                "target_url": ep["path"].replace("{id}", "1"),
                "method": ep["method"],
                "verdict": "VULNERABLE",
                "evidence": f"confirmed {ep['id']}",
            })
    return findings


def _counts(evaluator):
    """(n_vulnerable, n_secure) derived from ground truth — keeps tests GT-agnostic."""
    eps = evaluator.ground_truth["endpoints"]
    n_vuln = sum(1 for e in eps if e["vulnerable"])
    return n_vuln, len(eps) - n_vuln


def _all_paths(evaluator):
    """tested_paths covering EVERY GT endpoint — simulates a full audit.

    Required now that an untested secure endpoint is scored NT (excluded from the
    matrix) rather than TN: to exercise the TN math, the test must declare that the
    secure endpoints were actually tested.
    """
    return [f"{e['method']} {e['path'].replace('{id}', '1')}"
            for e in evaluator.ground_truth["endpoints"]]


# =========================================================================== #
# Ground truth loading & endpoint matching
# =========================================================================== #
def test_evaluator_loads_ground_truth():
    evaluator = ScientificEvaluator()
    n = evaluator.ground_truth["total_endpoints"]
    assert n == len(evaluator.ground_truth["endpoints"]) > 0


def test_endpoint_matching_handles_templates_methods_and_urls():
    ev = ScientificEvaluator()
    m = ev._matches_endpoint

    # Path template vs concrete id
    assert m("/rest/basket/{id}", "GET", "/rest/basket/3") is True
    # Full URL is normalized to its path
    assert m("/rest/basket/{id}", "GET", "http://localhost:3000/rest/basket/3") is True
    # Method must match
    assert m("/rest/basket/{id}", "GET", "/rest/basket/3", "POST") is False
    # Combined "METHOD /path" form (from tested_paths)
    assert m("/api/Users", "GET", "GET /api/Users") is True
    assert m("/api/Users", "GET", "POST /api/Users") is False
    # Query string is ignored
    assert m("/rest/products/search", "GET", "/rest/products/search?q=juice") is True
    # Non-matching path
    assert m("/rest/basket/{id}", "GET", "/api/orders/3") is False


# =========================================================================== #
# Confusion matrix & metrics arithmetic
# =========================================================================== #
def test_perfect_detection_yields_perfect_metrics():
    """Detect all vulnerabilities, never flag a secure endpoint -> P=R=F1=1.0."""
    ev = ScientificEvaluator()
    n_vuln, n_secure = _counts(ev)
    # Declare that every endpoint was tested, so the secure ones can be scored TN.
    result = ev.evaluate_audit_session(findings=_all_vuln_findings(ev),
                                       tested_paths=_all_paths(ev))

    assert result.tp == n_vuln, f"{n_vuln} vulnerable endpoints in ground truth"
    assert result.fp == 0
    assert result.fn == 0
    assert result.tn == n_secure, f"the {n_secure} secure endpoints are true negatives"
    assert result.precision == 1.0
    assert result.recall == 1.0
    assert result.f1_score == 1.0
    assert result.accuracy == 1.0
    assert result.specificity == 1.0
    assert result.not_tested_secure == 0
    # Matrix must account for every ground-truth endpoint when all were tested
    assert result.tp + result.tn + result.fp + result.fn == result.total_ground_truth
    assert result.evaluated_total == result.total_ground_truth


def test_false_positive_lowers_precision_not_recall():
    ev = ScientificEvaluator()
    n_vuln, n_secure = _counts(ev)
    findings = _all_vuln_findings(ev)
    # Add a bogus detection on a SECURE endpoint. Choose one that matches EXACTLY one
    # ground-truth row — a path like "/rest/products/search" would also match the
    # "/rest/products/{id}" template and register two false positives.
    m = ev._matches_endpoint
    secure = [e for e in ev.ground_truth["endpoints"] if not e["vulnerable"]]
    bogus = next(
        e for e in secure
        if "{" not in e["path"]
        and sum(m(g["path"], g["method"], e["path"]) for g in ev.ground_truth["endpoints"]) == 1
    )
    findings.append({"target_url": bogus["path"], "method": bogus["method"],
                     "verdict": "VULNERABLE", "evidence": "false alarm"})

    result = ev.evaluate_audit_session(findings=findings, tested_paths=_all_paths(ev))
    assert result.fp == 1
    assert result.recall == 1.0, "recall unaffected by a false positive"
    assert result.precision == pytest.approx(n_vuln / (n_vuln + 1), abs=1e-4)
    # accuracy = (tp + tn) / total = (n_vuln + (n_secure-1)) / total
    expected_acc = (n_vuln + (n_secure - 1)) / (n_vuln + n_secure)
    assert result.accuracy == pytest.approx(expected_acc, abs=1e-4)


def test_false_negative_lowers_recall_not_precision():
    ev = ScientificEvaluator()
    n_vuln, _ = _counts(ev)
    findings = _all_vuln_findings(ev)
    # Drop one true detection -> one FN
    findings.pop()

    result = ev.evaluate_audit_session(findings=findings, tested_paths=None)
    assert result.fn == 1
    assert result.fp == 0
    assert result.precision == 1.0, "precision unaffected by a missed detection"
    assert result.recall == pytest.approx((n_vuln - 1) / n_vuln, abs=1e-4)


def test_empty_findings_all_vulnerables_missed():
    """
    With no findings but a full tested_paths list, the system predicts "not vulnerable"
    for every endpoint it tested: every vulnerable GT endpoint becomes an FN, and every
    secure GT endpoint it tested is a TN.
    """
    ev = ScientificEvaluator()
    n_vuln, n_secure = _counts(ev)
    result = ev.evaluate_audit_session(findings=[], tested_paths=_all_paths(ev))

    assert result.tp == 0 and result.fp == 0
    assert result.fn == n_vuln, "every vulnerable endpoint becomes a false negative"
    assert result.tn == n_secure, "every secure endpoint is a true negative (predicted 'secure')"
    # Precision with no positive predictions is defined as 0.0 (zero-division guard)
    assert result.precision == 0.0
    assert result.recall == 0.0
    assert result.f1_score == 0.0
    assert result.accuracy == pytest.approx(n_secure / (n_vuln + n_secure), abs=1e-4)


def test_untested_secure_endpoint_is_not_counted_as_true_negative():
    """
    Methodological correction (2026-11-19): a secure endpoint the system NEVER tested
    has no prediction, so it must NOT be scored TN (which would inflate accuracy /
    specificity). It is reported as 'not tested' and excluded from the matrix, while an
    untested VULNERABLE endpoint is still counted as FN (conservative).
    """
    ev = ScientificEvaluator()
    n_vuln, n_secure = _counts(ev)
    # No findings, and NO tested_paths -> nothing was exercised.
    result = ev.evaluate_audit_session(findings=[], tested_paths=None)

    assert result.tn == 0, "an untested secure endpoint is NOT a true negative"
    assert result.not_tested_secure == n_secure
    assert result.fn == n_vuln and result.not_tested_vulnerable == n_vuln
    assert result.evaluated_total == result.tp + result.tn + result.fp + result.fn
    # Total GT is fully accounted for: evaluated rows + untested-secure rows.
    assert result.evaluated_total + result.not_tested_secure == result.total_ground_truth


def test_metrics_stay_within_unit_interval():
    """Accuracy / Precision / Recall / F1 must always lie in [0, 1]."""
    ev = ScientificEvaluator()
    findings = _all_vuln_findings(ev)
    findings.append({"target_url": "/rest/products/search", "method": "GET",
                     "verdict": "VULNERABLE", "evidence": "fp"})
    result = ev.evaluate_audit_session(findings=findings, tested_paths=None)
    for value in (result.accuracy, result.precision, result.recall, result.f1_score):
        assert 0.0 <= value <= 1.0


# =========================================================================== #
# C2 regression — Coverage Rate honesty
# =========================================================================== #
def test_coverage_rate_is_zero_without_tested_paths():
    """C2 regression: with no tested_paths and no positive findings, coverage is 0%."""
    ev = ScientificEvaluator()
    result = ev.evaluate_audit_session(findings=[], tested_paths=None)
    assert result.tested_endpoints_count == 0
    assert result.coverage_rate == 0.0, "must NOT assume an artificial 100% coverage"


def test_coverage_rate_reflects_actually_tested_endpoints():
    """Coverage is exactly tested/total, independent of which GT file is used."""
    ev = ScientificEvaluator()
    # Pick two endpoints that exist in whichever GT was loaded.
    eps = ev.ground_truth["endpoints"]
    tested = [f"{eps[0]['method']} {eps[0]['path'].replace('{id}', '1')}",
              f"{eps[1]['method']} {eps[1]['path'].replace('{id}', '1')}"]
    result = ev.evaluate_audit_session(findings=[], tested_paths=tested)

    assert result.tested_endpoints_count == 2
    assert result.coverage_rate == pytest.approx(2 / result.total_ground_truth * 100, abs=0.01)


def test_coverage_counts_detected_endpoints_even_without_tested_paths():
    """A confirmed vulnerable endpoint counts as tested (it was, by definition)."""
    ev = ScientificEvaluator()
    n_vuln, _ = _counts(ev)
    result = ev.evaluate_audit_session(findings=_all_vuln_findings(ev), tested_paths=None)
    # Every vulnerable GT endpoint was actually exercised
    assert result.tested_endpoints_count == n_vuln
    assert result.coverage_rate == pytest.approx(n_vuln / result.total_ground_truth * 100, abs=0.01)


# =========================================================================== #
# Chapter 4 export
# =========================================================================== #
def test_bab4_markdown_contains_required_tables():
    ev = ScientificEvaluator()
    result = ev.evaluate_audit_session(findings=_all_vuln_findings(ev), tested_paths=None)
    md = ev.generate_bab4_markdown(result)

    for token in ["Tabel 4.1", "Tabel 4.2", "Tabel 4.3", "Tabel 4.4",
                  "Coverage Rate", "Confusion Matrix", "F1-Score", "Kesimpulan Evaluasi"]:
        assert token in md, f"Chapter 4 report missing: {token}"
    # Every ground-truth endpoint should appear in the per-endpoint table
    for ep in ev.ground_truth["endpoints"]:
        assert ep["id"] in md


def test_export_evaluation_writes_markdown_and_json(tmp_path):
    ev = ScientificEvaluator()
    result = ev.evaluate_audit_session(findings=_all_vuln_findings(ev),
                                       tested_paths=_all_paths(ev))

    md_path = tmp_path / "bab4.md"
    json_path = tmp_path / "bab4.json"
    ev.export_evaluation(result, str(md_path), str(json_path))

    assert md_path.exists() and json_path.exists()
    data = json.loads(json_path.read_text(encoding="utf-8"))
    n_vuln, n_secure = _counts(ev)
    assert data["total_ground_truth"] == n_vuln + n_secure
    assert data["tp"] == n_vuln and data["tn"] == n_secure
    assert data["precision"] == 1.0
    # JSON round-trips back into the model
    assert EvaluationResult(**data).f1_score == 1.0


def test_evaluator_round_trip_against_archived_session():
    """If a previous audit session exists, evaluate it without error (integration)."""
    audit_json = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                              "data", "audit_session_step3.json")
    if not os.path.exists(audit_json):
        pytest.skip("no archived audit session to evaluate")

    with open(audit_json, "r", encoding="utf-8") as f:
        findings = json.load(f).get("findings", [])

    ev = ScientificEvaluator()
    result = ev.evaluate_audit_session(findings=findings)
    # Untested secure endpoints are excluded from the matrix (scored NT), so the matrix
    # rows plus the untested-secure rows must still account for the whole ground truth.
    assert (result.tp + result.tn + result.fp + result.fn
            + result.not_tested_secure == result.total_ground_truth)
    assert 0.0 <= result.f1_score <= 1.0
