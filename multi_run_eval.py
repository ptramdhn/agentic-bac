#!/usr/bin/env python
"""
Reproducible multi-run evaluation for the BAC/IDOR audit.

WHY THIS EXISTS
---------------
The audit is driven by an LLM agent, so any single run's recall can swing (LLM variance).
A thesis needs a stable, defensible number — run the audit K times against a live target
and report mean/median/min/max, plus per-run TP/FP/FN and a target-liveness check.

USAGE
-----
    # ensure the target is running first, e.g.:
    #   cd ../juice-shop/juice-shop_20.2.0 && node build/app.js
    python multi_run_eval.py                 # 3 runs against Juice Shop
    RUNS=5 python multi_run_eval.py          # custom count
    python multi_run_eval.py --url http://localhost:5173 --preset gudangku

STATE-RESET BETWEEN RUNS (important for destructive tests)
---------------------------------------------------------
The audit performs DESTRUCTIVE probes (e.g. DELETE an object). After a few runs the target
may run out of deletable records, turning a true positive into a false negative. To keep
runs comparable, restart the target BEFORE each run:

    python multi_run_eval.py --restart-cmd "cd ../juice-shop/juice-shop_20.2.0 && node build/app.js &"

`--restart-cmd` is generic: it runs whatever shell command you give it (kill+start,
docker restart, etc.). It is NOT hardcoded to any particular app. The script waits for the
target URL to answer again before starting the audit.

Outputs per-run reports + a summary to data/eval_runs/.
"""
from __future__ import annotations

import argparse
import shlex
import json
import os
import shutil
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from evaluator.run_stats import METRIC_KEYS, fmt, row_from_files, summarize  # noqa: E402

REPORT = "data/evaluation_bab4_report.json"
SESSION = "data/audit_session_step3.json"
OUTDIR = "data/eval_runs"


from core.target_readiness import wait_for_ready


def _restart_target(cmd: str, url: str, ready_url=None, min_items: int = 0) -> bool:
    """Reset target lalu PASTIKAN benar-benar kembali (& ter-seed bila ready_url diberikan).

    Retry restart sekali bila belum siap. Return True HANYA bila target siap — RENCANA-PERBAIKAN
    P1: mencegah kontaminasi senyap (restart gagal diam-diam, run tetap jalan di state lama).
    """
    for attempt in (1, 2):
        print(f"\n[restart] Restarting target (percobaan {attempt}): {cmd}", flush=True)
        subprocess.run(cmd, shell=True, check=False)
        if wait_for_ready(url, ready_url=ready_url, min_items=min_items,
                          log=lambda m: print("   " + m, flush=True)):
            print("   target siap OK" + (" (DB ter-seed)" if ready_url else ""), flush=True)
            return True
        print(f"   [warn] target belum siap setelah percobaan {attempt}", flush=True)
    print("   [ABORT-RUN] target tidak siap setelah 2x restart -> run di-EXCLUDE "
          "(mencegah kontaminasi state senyap)", flush=True)
    return False


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://localhost:3000")
    ap.add_argument("--preset", default="juice")
    ap.add_argument("--max-steps", type=int, default=20)
    ap.add_argument("--runs", type=int, default=int(os.environ.get("RUNS", "3")))
    ap.add_argument("--temperature", type=float,
                    default=float(os.environ.get("TEMPERATURE", "0.2")),
                    help="LLM sampling temperature for EVERY run (always recorded in the summary)")
    ap.add_argument("--outdir", default=OUTDIR, help="where per-run reports + summary go")
    ap.add_argument("--extra-args", default="",
                    help='extra arguments passed to main.py, e.g. "--allow-external"')
    ap.add_argument("--restart-cmd", default=os.environ.get("RESTART_CMD", ""),
                    help="shell command to reset/restart the target before each run "
                         "(keeps destructive runs comparable). Empty = no restart.")
    ap.add_argument("--ready-url", default=os.environ.get("READY_URL", ""),
                    help="endpoint ber-data untuk memastikan DB ter-seed setelah restart "
                         "(mis. http://localhost:3000/api/Products). Kosong = cukup cek root hidup.")
    ap.add_argument("--ready-min-items", type=int, default=int(os.environ.get("READY_MIN_ITEMS", "0")),
                    help="minimal jumlah item di --ready-url agar dianggap ter-seed "
                         "(default 0 = cukup HTTP 200).")
    args = ap.parse_args()

    os.makedirs(args.outdir, exist_ok=True)
    env = dict(os.environ)
    env["TEMPERATURE"] = str(args.temperature)
    results = []
    for i in range(1, args.runs + 1):
        print(f"\n{'='*60}\nRUN {i}/{args.runs}  (T={args.temperature})\n{'='*60}", flush=True)
        if args.restart_cmd:
            if not _restart_target(args.restart_cmd, args.url,
                                   args.ready_url or None, args.ready_min_items):
                print(f"RUN {i}: target tidak siap -> run excluded", flush=True)
                continue   # jangan audit di atas state yang meragukan
        # Remove the previous run's outputs so a crashed run can never reuse stale numbers.
        for pth in (REPORT, SESSION):
            if os.path.exists(pth):
                os.remove(pth)
        subprocess.run(
            [sys.executable, "main.py", "--url", args.url,
             "--preset", args.preset, "--max-steps", str(args.max_steps)]
            + shlex.split(args.extra_args),
            check=False, env=env,
        )
        try:
            import httpx
            alive = httpx.get(args.url, timeout=10).status_code < 400
        except Exception:
            alive = False

        row = row_from_files(REPORT, SESSION, run=i, temperature=args.temperature)
        if row is None:
            print(f"RUN {i}: no evaluation report produced -> run excluded", flush=True)
            continue
        row["target_alive"] = alive
        results.append(row)
        shutil.copy(REPORT, f"{args.outdir}/report_run{i}.json")
        if os.path.exists(SESSION):
            shutil.copy(SESSION, f"{args.outdir}/session_run{i}.json")
        print(f"RUN {i}: cov={row['coverage']}% P={row['precision']}% R={row['recall']}% "
              f"Spec={row['specificity']}% F1={row['f1']}% TP={row['tp']} FP={row['fp']} "
              f"FN={row['fn']} TN={row['tn']} NT={row['not_tested_secure']} "
              f"backend={row['llm_backend_models']} alive={alive}", flush=True)

    summary = summarize(results)
    print(f"\n{'='*60}\nRINGKASAN {len(results)} RUN (T={args.temperature}) - mean +/- SD\n{'='*60}")
    for k in METRIC_KEYS:
        if k in summary:
            print(f"  {k:12s}: {fmt(summary[k])}  (min {summary[k]['min']}, max {summary[k]['max']})")
    for k in ("tp", "fp", "fn", "tn", "not_tested_secure"):
        print(f"  {k} per run: {summary[k + '_per_run']}")

    with open(f"{args.outdir}/summary.json", "w", encoding="utf-8") as f:
        json.dump({"url": args.url, "preset": args.preset, "temperature": args.temperature,
                   "max_steps": args.max_steps, "extra_args": args.extra_args,
                   "restart_cmd": args.restart_cmd, "runs_requested": args.runs,
                   "ready_url": args.ready_url, "ready_min_items": args.ready_min_items,
                   "summary": summary, "runs": results}, f, indent=2)
    print(f"\nDetail tersimpan di {args.outdir}/")


if __name__ == "__main__":
    main()
