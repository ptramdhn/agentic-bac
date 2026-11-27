"""
Shared helpers for repeated-run experiments (multi_run_eval.py, temperature_sweep.py).

Every run row records the CONDITIONS it ran under (temperature, LLM backend models) next to
its metrics, and every summary reports mean ± sample standard deviation — so a reported
number can always be traced to how many runs produced it and under which configuration.
"""
from __future__ import annotations

import json
import os
from collections import Counter
from statistics import mean, stdev
from typing import Any, Dict, List, Optional

# Metric keys in a run row. Ratios are stored as percentages (0..100) for readability.
METRIC_KEYS = ("coverage", "precision", "recall", "specificity", "f1", "accuracy")


def row_from_files(report_path: str, session_path: Optional[str], *,
                   run: int, temperature: Optional[float]) -> Optional[Dict[str, Any]]:
    """Build one run row from the evaluation report (+ the session log, if present).

    Returns None when the report is missing (the run crashed before evaluating), so a
    stale report from an earlier run can never be silently reused.
    """
    if not os.path.exists(report_path):
        return None
    with open(report_path, encoding="utf-8") as f:
        r = json.load(f)

    backend_models: Dict[str, int] = {}
    configured_models: Dict[str, int] = {}
    session_temps: List[float] = []
    steps = 0
    if session_path and os.path.exists(session_path):
        with open(session_path, encoding="utf-8") as f:
            s = json.load(f)
        st = s.get("steps", [])
        steps = len(st)
        backend_models = dict(Counter(str(x.get("backend_model")) for x in st))
        configured_models = dict(Counter(str(x.get("model_used")) for x in st))
        session_temps = sorted({x.get("temperature") for x in st if x.get("temperature") is not None})

    pct = lambda k: round((r.get(k) or 0) * 100, 2)
    return {
        "run": run,
        "temperature_requested": temperature,
        "temperature_observed": session_temps,       # what the LLM client actually sent
        "llm_configured_models": configured_models,  # e.g. {"god-auto": 25}
        "llm_backend_models": backend_models,        # what the gateway really answered with
        "steps": steps,
        "coverage": r.get("coverage_rate"),
        "precision": pct("precision"),
        "recall": pct("recall"),
        "specificity": pct("specificity"),
        "f1": pct("f1_score"),
        "accuracy": pct("accuracy"),
        "tp": r.get("tp"), "fp": r.get("fp"), "fn": r.get("fn"), "tn": r.get("tn"),
        "not_tested_secure": r.get("not_tested_secure"),
        "not_tested_vulnerable": r.get("not_tested_vulnerable"),
        "evaluated_total": r.get("evaluated_total"),
        "total_ground_truth": r.get("total_ground_truth"),
        "untested_endpoints": [f"{i['gt_id']} {i['method']} {i['path']}"
                               for i in r.get("items", []) if not i.get("was_tested", True)],
    }


def summarize(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    """mean ± sample SD, min, max per metric, plus per-run TP/FP/FN/TN."""
    out: Dict[str, Any] = {"n_runs": len(rows)}
    for k in METRIC_KEYS:
        vals = [float(x[k]) for x in rows if x.get(k) is not None]
        if not vals:
            continue
        out[k] = {
            "mean": round(mean(vals), 2),
            "sd": round(stdev(vals), 2) if len(vals) > 1 else 0.0,
            "min": round(min(vals), 2),
            "max": round(max(vals), 2),
        }
    for k in ("tp", "fp", "fn", "tn", "not_tested_secure", "not_tested_vulnerable"):
        out[f"{k}_per_run"] = [x.get(k) for x in rows]
    return out


def fmt(stat: Dict[str, Any]) -> str:
    return f"{stat['mean']:.2f} ± {stat['sd']:.2f}"
