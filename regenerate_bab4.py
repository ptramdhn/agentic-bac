"""Regenerate the Bab 4 evaluation report + Tabel 4.2 / 4.3 from a chosen sweep run.

Why: the Bab 4 tables that shipped were produced by the LAST sweep run (T=1.0, the
worst temperature: TP=3, F1 66.7%). This rebuilds them from the representative T=0.0
run (TP=4, F1 80%, Acc 83.3%) WITHOUT re-running the agent — it just re-reads the data
already saved under data/temperature_sweep/ and re-renders.

Usage:
    python regenerate_bab4.py                      # default: T0.0 run2 (representative)
    python regenerate_bab4.py --run report_T0.0_run2.json
"""
import argparse
import json
import os

from evaluator.metrics import EvaluationResult, ScientificEvaluator
from main import _render_evaluation_tables

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
SWEEP = os.path.join(DATA, "temperature_sweep")
GT_JUICE = os.path.join(DATA, "ground_truth.json")  # Juice Shop (primary benchmark)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="report_T0.0_run2.json",
                    help="file in data/temperature_sweep/ to render (default: representative T=0.0 run)")
    args = ap.parse_args()

    src = os.path.join(SWEEP, args.run)
    with open(src, encoding="utf-8") as fh:
        result = EvaluationResult(**json.load(fh))

    bab4_md = os.path.join(DATA, "evaluation_bab4_report.md")
    bab4_json = os.path.join(DATA, "evaluation_bab4_report.json")
    audit_md = os.path.join(DATA, "audit_session_step3.md")

    evaluator = ScientificEvaluator(ground_truth_path=GT_JUICE)
    evaluator.export_evaluation(result, bab4_md, bab4_json)

    print(f"[regen] Sumber run : {args.run}  (T=0.0 representatif, GT Juice Shop)")
    print(f"[regen] Ditulis    : {bab4_md}")
    print(f"[regen] Ditulis    : {bab4_json}\n")

    _render_evaluation_tables(result, bab4_md, bab4_json, audit_md)


if __name__ == "__main__":
    main()
