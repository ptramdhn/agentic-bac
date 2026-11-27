"""
Tests for the dataset exporter.

The exporter is the artefact that answers "where is your data?" — so its schema and
label mapping must be locked down by tests, not trusted by eye.
"""
import csv
import json
import os

from evaluator.dataset_export import COLUMNS, build_rows, export_session, merge_corpus


def _session():
    """A minimal audit session shaped exactly like the real one."""
    return {
        "target_url": "https://example.test",
        "steps": [
            {
                "step_number": 1,
                "timestamp": "2026-01-01T00:00:00",
                "tool_results": [
                    {"tool_name": "test_horizontal_idor", "output": {
                        "status": "SUCCESS", "scenario": "Horizontal IDOR",
                        "target_url": "https://example.test/api/orders/42",
                        "method": "get", "acting_user": "user_a", "target_owner": "user_b",
                        "param_name": "id", "other_object_id": 42,
                        "response_status_code": 200, "is_vulnerable": True,
                        "vulnerability_type": "Horizontal IDOR (BOLA) — Read",
                        "cwe": "CWE-639", "confidence_score": 0.95,
                        "leaked_indicators": ["order_id", "amount"],
                        "evidence_summary": "leaked", "reasoning": "leaked",
                        "poc": {"cwe_id": "CWE-639"},
                    }},
                    {"tool_name": "test_parameter_tampering", "output": {
                        "status": "SUCCESS", "scenario": "Parameter Tampering",
                        "target_url": "https://example.test/api/profile",
                        "method": "POST", "acting_user": "user_a",
                        "param_name": "role", "tampered_value": "admin",
                        "response_status_code": 200, "is_vulnerable": False,
                        "vulnerability_type": None, "cwe": None,
                        "confidence_score": 0.85, "leaked_indicators": [],
                        "evidence_summary": "ignored", "reasoning": "ignored",
                        "poc": None,
                    }},
                ],
            }
        ],
    }


def test_build_rows_one_per_observation_with_stable_schema():
    rows = build_rows(_session(), run_id="t1")
    assert len(rows) == 2
    for r in rows:
        assert list(r.keys()) == COLUMNS, "schema must match the published column contract"


def test_vulnerability_label_follows_runner_verdict():
    rows = build_rows(_session(), run_id="t1")
    vuln, safe = rows[0], rows[1]
    assert vuln["vulnerability_detected"] == 1 and vuln["access_granted"] is True
    assert vuln["actual_access"] == "Allowed"
    assert safe["vulnerability_detected"] == 0 and safe["access_granted"] is False
    assert safe["actual_access"] == "Denied"


def test_endpoint_path_is_host_independent():
    rows = build_rows(_session(), run_id="t1")
    assert rows[0]["endpoint_path"] == "/api/orders/42"
    assert "example.test" not in rows[0]["endpoint_path"]


def test_leaked_indicator_count_and_join():
    rows = build_rows(_session(), run_id="t1")
    assert rows[0]["leaked_indicator_count"] == 2
    assert rows[0]["leaked_indicators"] == "order_id;amount"
    assert rows[1]["leaked_indicator_count"] == 0


def test_export_and_merge_roundtrip(tmp_path):
    sess = tmp_path / "session.json"
    sess.write_text(json.dumps(_session()), encoding="utf-8")

    out = tmp_path / "dataset"
    info = export_session(str(sess), out_dir=str(out), run_id="r1")
    assert info["rows"] == 2 and info["vulnerable_rows"] == 1 and info["secure_rows"] == 1
    assert os.path.exists(info["csv"]) and os.path.exists(info["jsonl"])

    # A second run must pool into one corpus.
    export_session(str(sess), out_dir=str(out), run_id="r2")
    pooled = merge_corpus(str(out), out_path=str(out / "corpus.csv"))
    assert pooled["files"] == 2 and pooled["rows"] == 4

    with open(pooled["corpus"], newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        assert reader.fieldnames == COLUMNS
        assert len(list(reader)) == 4
