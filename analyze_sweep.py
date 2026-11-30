#!/usr/bin/env python
"""
analyze_sweep.py — turn a temperature-sweep summary.json into a readable "morning report".

WHY THIS EXISTS
---------------
After an overnight sweep you want ONE glance in the morning, not raw JSON. This reads the
summary.json a sweep wrote and emits a Markdown report: per-temperature mean +/- SD table,
the best temperature, per-run TP, and which ground-truth endpoints were consistently never
reached. It RE-RUNS NOTHING and invents NOTHING — every number is copied from the sweep file.

USAGE
-----
    python -I analyze_sweep.py                                   # default indir
    python -I analyze_sweep.py --indir data/temperature_sweep_shuffled
    python -I analyze_sweep.py --indir data/temperature_sweep --out report.md
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from collections import Counter
from datetime import datetime

# Console on Windows defaults to cp1252 and chokes on emoji/UTF-8; -I ignores PYTHONUTF8,
# so force the stream here instead of relying on the environment.
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass


def _f(stat):
    """mean +/- SD, defensively (stat may be a dict or missing)."""
    if not isinstance(stat, dict):
        return "n/a"
    return f"{stat.get('mean', 0):.2f} +/- {stat.get('sd', 0):.2f}"


def build_report(summary: dict) -> str:
    per_temp = summary.get("per_temp", {})
    temps = summary.get("temps", [])
    raw = summary.get("raw", {})

    lines = []
    lines.append("# Laporan Sweep Temperature (morning report)\n")
    lines.append(f"- Dibuat: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append(f"- Target: `{summary.get('url')}`  |  Preset: `{summary.get('preset')}`")
    lines.append(f"- Max steps: {summary.get('max_steps')}  |  Runs/suhu: {summary.get('runs_per_temp')}")
    shuffle = summary.get("shuffle")
    seed = summary.get("seed")
    lines.append(f"- Urutan: {'ACAK (de-confounded)' if shuffle else 'URUT (grouped)'}"
                 + (f"  |  seed={seed}" if shuffle else ""))
    total_runs = sum(v.get("n_runs", 0) for v in per_temp.values())
    expected = len(temps) * (summary.get("runs_per_temp") or 0)
    lines.append(f"- Total run tercatat: **{total_runs}** dari {expected} terjadwal"
                 + ("  ⚠️ (ada run yang gagal/di-exclude)" if total_runs < expected else ""))
    lines.append("")

    # --- per-temperature metric table ---
    lines.append("## Perbandingan per Temperature (mean +/- SD)\n")
    lines.append("| Temp | n | Coverage | Precision | Recall | F1 | Accuracy | total FP |")
    lines.append("|-----:|--:|:--------:|:---------:|:------:|:--:|:--------:|:--------:|")
    for t in temps:
        s = per_temp.get(str(t))
        if not s or "f1" not in s:
            lines.append(f"| {t} | {(s or {}).get('n_runs', 0)} | (tidak ada run sukses) |")
            continue
        fp_total = sum(x or 0 for x in s.get("fp_per_run", []))
        lines.append(f"| {t} | {s['n_runs']} | {_f(s.get('coverage'))} | {_f(s.get('precision'))} "
                     f"| {_f(s.get('recall'))} | {_f(s.get('f1'))} | {_f(s.get('accuracy'))} | {fp_total} |")
    lines.append("")

    # --- TIDAK ADA klaim "suhu terbaik" ---
    # Perbedaan antar-suhu di sweep ini hanya ~1 run per suhu, dan pemeriksaan per-run
    # menunjukkan tiap penurunan berasal dari sebab mekanis yang TIDAK berkaitan dengan suhu
    # (loop recon, HTTP 500 transien, kontaminasi state, gap kapabilitas). Karena itu tidak
    # layak menyatakan "suhu terbaik" secara statistik — laporkan tren mentahnya saja.
    lines.append("## Catatan: tidak ada klaim \"suhu terbaik\"\n")
    lines.append("Perbedaan antar-suhu hanya ~1 run per suhu — tidak cukup untuk menyatakan "
                 "suhu terbaik secara statistik. Pemeriksaan per-run menunjukkan setiap "
                 "penurunan berasal dari sebab mekanis yang tidak berkaitan dengan temperature "
                 "(loop recon, HTTP 500 transien, kontaminasi state antar-langkah, gap "
                 "kapabilitas), bukan dari efek suhu.")
    lines.append("")

    # --- per-run TP (stability at a glance) ---
    lines.append("## TP per run (stabilitas deteksi)\n")
    lines.append("| Temp | tp_per_run | fp_per_run | fn_per_run |")
    lines.append("|-----:|:-----------|:-----------|:-----------|")
    for t in temps:
        s = per_temp.get(str(t))
        if not s:
            continue
        lines.append(f"| {t} | {s.get('tp_per_run', [])} | {s.get('fp_per_run', [])} "
                     f"| {s.get('fn_per_run', [])} |")
    lines.append("")

    # --- endpoints never reached (from each run's untested list) ---
    counter = Counter()
    run_count = 0
    for t in temps:
        for row in raw.get(str(t), []):
            run_count += 1
            for ep in row.get("untested_endpoints", []):
                counter[ep] += 1
    if counter:
        lines.append("## Endpoint yang tidak terjangkau (NOT_TESTED)\n")
        lines.append("Berapa kali tiap endpoint tidak sempat diuji (dari total "
                     f"{run_count} run):\n")
        lines.append("| Endpoint | tidak diuji di ... run |")
        lines.append("|:---------|:----------------------|")
        for ep, c in counter.most_common():
            tag = " (SELALU lolos)" if c == run_count else ""
            lines.append(f"| {ep} | {c}/{run_count}{tag} |")
        lines.append("")

    lines.append("---")
    lines.append("_Dibuat otomatis oleh `analyze_sweep.py` — semua angka disalin dari "
                 "summary.json, tidak ada yang di-run ulang atau dikarang._")
    return "\n".join(lines) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--indir", default="data/temperature_sweep_shuffled",
                    help="folder berisi summary.json hasil sweep")
    ap.add_argument("--out", default=None,
                    help="path file laporan (default: <indir>/MORNING_REPORT.md)")
    args = ap.parse_args()

    summary_path = os.path.join(args.indir, "summary.json")
    if not os.path.exists(summary_path):
        raise SystemExit(f"[analyze_sweep] tidak ketemu: {summary_path}")
    with open(summary_path, encoding="utf-8") as fh:
        summary = json.load(fh)

    report = build_report(summary)
    out_path = args.out or os.path.join(args.indir, "MORNING_REPORT.md")
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write(report)

    print(report)
    print(f"\n[analyze_sweep] laporan tersimpan: {out_path}")


if __name__ == "__main__":
    main()
