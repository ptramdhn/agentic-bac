#!/usr/bin/env python
"""
Temperature sweep — controlled comparison of LLM sampling temperature.

WHY THIS EXISTS
---------------
A thesis reviewer will ask "why 0.2?" — a single number with no evidence is not a
scientific justification. This script runs the SAME audit at several temperature values
and reports the metrics side by side, so the chosen value is backed by data.

METHOD (fairness controls)
--------------------------
* The SAME target, the SAME ground truth, the SAME max-steps for every temperature.
* The target is RESET before every single run (--restart-cmd) so destructive probes do not
  let earlier runs contaminate later ones.
* Each temperature is repeated --runs times; we report mean/median/min/max (LLM output is
  stochastic even at low temperature, so a single run proves nothing).

USAGE
-----
    # 5 temperatures x 5 runs each (default). ~25 runs.
    python temperature_sweep.py

    # custom grid and repetitions
    python temperature_sweep.py --temps 0.0 0.2 0.5 0.7 1.0 --runs 3

    # with target reset between runs (recommended for destructive BAC probes)
    python temperature_sweep.py --restart-cmd "bash restart_target.sh"

Outputs: data/temperature_sweep/summary.json + a printed comparison table.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import shlex
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from evaluator.run_stats import fmt, row_from_files, summarize  # noqa: E402

REPORT = "data/evaluation_bab4_report.json"
SESSION = "data/audit_session_step3.json"
OUTDIR = "data/temperature_sweep"


def _wait_for_target(url: str, timeout: float = 90.0) -> bool:
    import httpx
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            if httpx.get(url, timeout=5).status_code < 400:
                return True
        except Exception:
            pass
        time.sleep(2)
    return False


def _restart(cmd: str, url: str) -> None:
    print(f"  [restart] reset target: {cmd}", flush=True)
    subprocess.run(cmd, shell=True, check=False)
    print("  target back up OK" if _wait_for_target(url) else "  [warn] target did not return", flush=True)


def _run_once(url: str, preset: str, max_steps: int, temperature: float, restart_cmd: str,
              extra_args: str, run: int, outdir: str):
    if restart_cmd:
        _restart(restart_cmd, url)
    for pth in (REPORT, SESSION):          # never reuse a previous run's numbers
        if os.path.exists(pth):
            os.remove(pth)
    env = dict(os.environ)
    env["TEMPERATURE"] = str(temperature)
    subprocess.run(
        [sys.executable, "main.py", "--url", url, "--preset", preset,
         "--max-steps", str(max_steps)] + shlex.split(extra_args),
        check=False, env=env,
    )
    row = row_from_files(REPORT, SESSION, run=run, temperature=temperature)
    if row is not None:
        shutil.copy(REPORT, f"{outdir}/report_T{temperature}_run{run}.json")
        if os.path.exists(SESSION):
            shutil.copy(SESSION, f"{outdir}/session_T{temperature}_run{run}.json")
    return row


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://localhost:3000")
    ap.add_argument("--preset", default="juice")
    ap.add_argument("--max-steps", type=int, default=25)
    ap.add_argument("--runs", type=int, default=5, help="runs per temperature")
    ap.add_argument("--temps", type=float, nargs="+", default=[0.0, 0.2, 0.5, 0.7, 1.0])
    ap.add_argument("--outdir", default=OUTDIR)
    ap.add_argument("--extra-args", default="", help="extra args for main.py")
    ap.add_argument("--restart-cmd", default=os.environ.get("RESTART_CMD", ""),
                    help="reset the target before each run (keeps runs comparable)")
    ap.add_argument("--shuffle", action="store_true",
                    help="randomise the order of ALL (temp,run) executions so temperature is "
                         "not correlated with run order / wall-clock (de-confounds the design)")
    ap.add_argument("--seed", type=int, default=20261127,
                    help="RNG seed for --shuffle (makes the random order reproducible)")
    args = ap.parse_args()

    os.makedirs(args.outdir, exist_ok=True)
    results = {}
    summary = {}

    def _save():   # written after every temperature so a long sweep is never lost
        with open(f"{args.outdir}/summary.json", "w", encoding="utf-8") as f:
            json.dump({"runs_per_temp": args.runs, "url": args.url, "preset": args.preset,
                       "max_steps": args.max_steps, "temps": args.temps,
                       "shuffle": args.shuffle, "seed": args.seed,
                       "exec_schedule": [[t, i] for t, i in schedule],
                       "restart_cmd": args.restart_cmd, "extra_args": args.extra_args,
                       "per_temp": summary, "raw": results}, f, indent=2)

    # Full execution schedule: every (temperature, run) pair. By default grouped by
    # temperature (legacy). With --shuffle the pairs are interleaved in a reproducible
    # random order, so temperature is NOT confounded with run order / wall-clock time.
    schedule = [(t, i) for t in args.temps for i in range(1, args.runs + 1)]
    if args.shuffle:
        import random
        random.Random(args.seed).shuffle(schedule)
        print(f"[shuffle] seed={args.seed} | urutan {len(schedule)} run diacak:", flush=True)
        print("[shuffle] " + " ".join(f"T{t}#{i}" for t, i in schedule), flush=True)

    rows_by_temp = {str(t): [] for t in args.temps}
    for pos, (t, i) in enumerate(schedule, 1):
        print(f"\n--- [{pos}/{len(schedule)}] T={t}  run {i}/{args.runs} ---", flush=True)
        row = _run_once(args.url, args.preset, args.max_steps, t, args.restart_cmd,
                        args.extra_args, i, args.outdir)
        if row is None:
            print("    no evaluation report -> run excluded", flush=True)
            continue
        row["exec_order"] = pos
        rows_by_temp[str(t)].append(row)
        print(f"    cov={row['coverage']}% P={row['precision']} R={row['recall']} "
              f"F1={row['f1']} TP={row['tp']} FP={row['fp']} FN={row['fn']} "
              f"TN={row['tn']} NT={row['not_tested_secure']} "
              f"backend={row['llm_backend_models']}", flush=True)
        results[str(t)] = rows_by_temp[str(t)]
        summary[str(t)] = summarize(rows_by_temp[str(t)])
        _save()

    print(f"\n{'='*86}\nPERBANDINGAN TEMPERATURE - mean +/- SD ({args.runs} run/suhu)\n{'='*86}")
    print(f"{'Temp':>5} | {'n':>2} | {'Coverage':>14} | {'Precision':>14} | {'Recall':>14} | {'F1':>14} | FP")
    for t in args.temps:
        s = summary[str(t)]
        if "f1" not in s:
            print(f"{t:>5} | {s['n_runs']:>2} | (no successful runs)")
            continue
        print(f"{t:>5} | {s['n_runs']:>2} | {fmt(s['coverage']):>14} | {fmt(s['precision']):>14} | "
              f"{fmt(s['recall']):>14} | {fmt(s['f1']):>14} | {sum(x or 0 for x in s['fp_per_run'])}")
    print(f"\nDetail tersimpan di {args.outdir}/")


if __name__ == "__main__":
    main()
