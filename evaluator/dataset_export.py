"""
Dataset exporter — turns an audit session into a structured, labelled dataset.

WHY THIS EXISTS
---------------
The thesis benchmark (a 14-row ground truth) is an ANSWER KEY, not a dataset: it says
what is true, not what the tool observed. A reviewer asking "where is your data?" wants
the OBSERVATIONS: every request the agent made, its role, the object it touched, the
status it received, and whether that constituted a violation.

Each audit run already produces exactly that (one row per tool invocation). This module
projects those observations into a flat, ML-ready table with a stable schema, so runs can
be pooled into a corpus (e.g. 50 runs × ~45 observations ≈ 2,000+ labelled rows).

DESIGN NOTES
------------
* Target-agnostic: nothing here knows about Juice Shop, Caido, baskets or user ids.
* Every column is derived from data the runner already recorded — no fabrication.
* Labels come from the runner's verified verdict (`is_vulnerable`), not from the ground
  truth, so the dataset reflects what the SYSTEM observed (usable for ML training);
  ground truth is joined separately for evaluation.
"""

from __future__ import annotations

import csv
import json
import os
from datetime import datetime
from typing import Any, Dict, Iterable, List, Optional

# Stable column order — the "contract" of the exported corpus.
COLUMNS = [
    "record_id",
    "run_id",
    "target",
    "timestamp",
    "step",
    "scenario",
    "http_method",
    "endpoint_path",
    "acting_user",
    "target_owner",
    "object_parameter",
    "tampered_value",
    "own_object_id",
    "other_object_id",
    "response_status_code",
    "expected_access",
    "actual_access",
    "access_granted",
    "vulnerability_detected",
    "vulnerability_type",
    "cwe",
    "confidence_score",
    "leaked_indicator_count",
    "leaked_indicators",
    "evidence_summary",
    "reasoning",
]


def _path_of(url: str) -> str:
    """Reduce a full URL to its path+query so the corpus is host-independent."""
    if not url:
        return ""
    u = str(url)
    if "://" in u:
        rest = u.split("://", 1)[1]
        slash = rest.find("/")
        return rest[slash:] if slash >= 0 else "/"
    return u


def _expected_access(scenario: str, is_vuln: bool) -> str:
    """
    What SHOULD have happened for this scenario class.

    Denied for every cross-user / privilege / tamper probe (the whole point of a BAC
    test); Allowed only for the unauthenticated baseline, where reaching the resource is
    legitimate and the finding is about what it disclosed.
    """
    s = (scenario or "").lower()
    if "unauthenticated" in s:
        return "Allowed (public by design) if no private data"
    if "consistency" in s:
        return "Denied (no differential leak)"
    return "Denied"


def _actual_access(is_vuln: bool) -> str:
    return "Allowed" if is_vuln else "Denied"


def _iter_observations(session: Dict[str, Any]) -> Iterable[Dict[str, Any]]:
    """Yield one dict per tool invocation that produced an HTTP response."""
    for step in session.get("steps", []) or []:
        step_no = step.get("step_number")
        ts = step.get("timestamp")
        for tr in (step.get("tool_results") or []):
            out = tr.get("output")
            if not isinstance(out, dict):
                continue
            # Only observations that actually hit the target.
            if out.get("status") != "SUCCESS" or "response_status_code" not in out:
                continue
            yield {
                "step": step_no,
                "timestamp": ts,
                "tool": tr.get("tool_name"),
                **out,
            }


def build_rows(session: Dict[str, Any], run_id: str = "run-1") -> List[Dict[str, Any]]:
    """Project an audit session into dataset rows (one per observation)."""
    target = session.get("target_url") or session.get("target") or ""
    rows: List[Dict[str, Any]] = []

    for i, obs in enumerate(_iter_observations(session), start=1):
        scenario = obs.get("scenario") or obs.get("tool") or ""
        is_vuln = bool(obs.get("is_vulnerable"))
        leaked = obs.get("leaked_indicators") or []
        poc = obs.get("poc") or {}

        rows.append({
            "record_id": f"{run_id}-{i:04d}",
            "run_id": run_id,
            "target": target,
            "timestamp": obs.get("timestamp"),
            "step": obs.get("step"),
            "scenario": scenario,
            "http_method": (obs.get("method") or "").upper(),
            "endpoint_path": _path_of(obs.get("target_url", "")),
            "acting_user": obs.get("acting_user"),
            "target_owner": obs.get("target_owner"),
            "object_parameter": obs.get("param_name"),
            "tampered_value": obs.get("tampered_value"),
            "own_object_id": obs.get("own_object_id"),
            "other_object_id": obs.get("other_object_id"),
            "response_status_code": obs.get("response_status_code"),
            "expected_access": _expected_access(scenario, is_vuln),
            "actual_access": _actual_access(is_vuln),
            "access_granted": is_vuln,
            "vulnerability_detected": 1 if is_vuln else 0,
            "vulnerability_type": obs.get("vulnerability_type"),
            "cwe": obs.get("cwe") or poc.get("cwe_id"),
            "confidence_score": obs.get("confidence_score"),
            "leaked_indicator_count": len(leaked) if isinstance(leaked, list) else 0,
            "leaked_indicators": ";".join(map(str, leaked)) if isinstance(leaked, list) else str(leaked),
            "evidence_summary": obs.get("evidence_summary"),
            "reasoning": obs.get("reasoning"),
        })
    return rows


def export_session(session_path: str, out_dir: str = "data/dataset",
                   run_id: Optional[str] = None) -> Dict[str, Any]:
    """
    Export ONE audit session to CSV + JSONL. Returns a summary dict.
    """
    with open(session_path, encoding="utf-8") as f:
        session = json.load(f)

    if run_id is None:
        stamp = session.get("start_time") or datetime.now().isoformat()
        run_id = str(stamp).replace(":", "").replace("-", "")[:15]

    rows = build_rows(session, run_id=run_id)
    os.makedirs(out_dir, exist_ok=True)

    csv_path = os.path.join(out_dir, f"dataset_{run_id}.csv")
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        for r in rows:
            w.writerow(r)

    jsonl_path = os.path.join(out_dir, f"dataset_{run_id}.jsonl")
    with open(jsonl_path, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    vuln = sum(1 for r in rows if r["vulnerability_detected"] == 1)
    return {
        "run_id": run_id,
        "target": session.get("target_url"),
        "rows": len(rows),
        "vulnerable_rows": vuln,
        "secure_rows": len(rows) - vuln,
        "csv": csv_path,
        "jsonl": jsonl_path,
    }


def merge_corpus(dataset_dir: str = "data/dataset",
                 out_path: str = "data/dataset/corpus.csv") -> Dict[str, Any]:
    """
    Pool every per-run CSV into ONE corpus file (the artefact a reviewer/ML pipeline uses).
    """
    files = sorted(
        os.path.join(dataset_dir, f)
        for f in os.listdir(dataset_dir)
        if f.startswith("dataset_") and f.endswith(".csv")
    ) if os.path.isdir(dataset_dir) else []

    total = 0
    with open(out_path, "w", newline="", encoding="utf-8") as out:
        w = csv.DictWriter(out, fieldnames=COLUMNS)
        w.writeheader()
        for p in files:
            with open(p, newline="", encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    w.writerow(row)
                    total += 1

    return {"files": len(files), "rows": total, "corpus": out_path}


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="Export an audit session into a labelled dataset.")
    ap.add_argument("--session", default="data/audit_session_step3.json")
    ap.add_argument("--out-dir", default="data/dataset")
    ap.add_argument("--run-id", default=None)
    ap.add_argument("--merge", action="store_true", help="Also pool all runs into corpus.csv")
    a = ap.parse_args()

    info = export_session(a.session, out_dir=a.out_dir, run_id=a.run_id)
    print(f"✔ {info['rows']} baris → {info['csv']}")
    print(f"  rentan: {info['vulnerable_rows']} | aman: {info['secure_rows']}")
    if a.merge:
        m = merge_corpus(a.out_dir)
        print(f"✔ corpus: {m['rows']} baris dari {m['files']} run → {m['corpus']}")
