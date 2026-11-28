#!/usr/bin/env python
"""
analyze_budget.py — bandingkan deteksi per-endpoint pada beberapa budget langkah.

TUJUAN
------
Menjawab "nggak bisa vs nggak sempat" (kritik step-budget). Untuk tiap endpoint RENTAN,
tampilkan berapa run yang mendeteksinya pada tiap budget. Pola yang dicari:
  * NAIK saat budget ditambah  -> keterbatasan BUDGET ("nggak sempat")
  * TETAP 0 walau budget ditambah -> keterbatasan KAPABILITAS ("nggak bisa")

Membaca report_run*.json yang ditulis multi_run_eval.py. TIDAK me-run ulang apa pun.

USAGE
-----
    python -I analyze_budget.py data/budget_rdp_s25 data/budget_rdp_s40
    # label diambil dari max_steps di tiap summary.json
"""
from __future__ import annotations

import glob
import json
import os
import sys
from collections import Counter

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass


def load_dir(d: str):
    """Return (label, n_runs, {endpoint: detections}, mean_recall) for one budget dir."""
    reports = sorted(glob.glob(os.path.join(d, "report_run*.json")))
    label = os.path.basename(d.rstrip("/\\"))
    steps = None
    sp = os.path.join(d, "summary.json")
    if os.path.exists(sp):
        try:
            steps = json.load(open(sp, encoding="utf-8")).get("max_steps")
        except Exception:
            pass
    if steps is not None:
        label = f"budget {steps}"
    det, seen = Counter(), Counter()
    recalls = []
    for f in reports:
        r = json.load(open(f, encoding="utf-8"))
        if r.get("recall") is not None:
            recalls.append(r["recall"] * 100 if r["recall"] <= 1 else r["recall"])
        for it in r.get("items", []):
            if it.get("gt_vulnerable"):
                key = f"{it['gt_id']} {it['method']} {it['path']}"
                seen[key] += 1
                if it.get("classification") == "TP":
                    det[key] += 1
    mean_recall = round(sum(recalls) / len(recalls), 2) if recalls else None
    return label, len(reports), det, seen, mean_recall


def main() -> None:
    dirs = sys.argv[1:]
    if not dirs:
        raise SystemExit("usage: python -I analyze_budget.py <dir_budget_A> <dir_budget_B> ...")

    cols = [load_dir(d) for d in dirs]
    all_eps = sorted({ep for _, _, _, seen, _ in cols for ep in seen})

    lines = ["# Perbandingan Budget — kapabilitas vs waktu\n"]
    header = "| Endpoint rentan | " + " | ".join(f"{lab} (n={n})" for lab, n, *_ in cols) + " |"
    sep = "|:--|" + "|".join([":--:"] * len(cols)) + "|"
    lines += [header, sep]
    for ep in all_eps:
        cells = []
        for _, n, det, seen, _ in cols:
            cells.append(f"{det.get(ep, 0)}/{seen.get(ep, n)}")
        verdict = ""
        vals = [det.get(ep, 0) for _, _, det, _, _ in cols]
        if vals and max(vals) == 0:
            verdict = " **← KAPABILITAS (nggak bisa)**"
        elif len(vals) > 1 and vals[-1] > vals[0]:
            verdict = " **← BUDGET (nggak sempat)**"
        lines.append(f"| {ep} | " + " | ".join(cells) + f" |{verdict}")
    lines.append("")
    lines.append("| Metrik | " + " | ".join(lab for lab, *_ in cols) + " |")
    lines.append("|:--|" + "|".join([":--:"] * len(cols)) + "|")
    lines.append("| Mean recall (%) | " + " | ".join(str(mr) for *_, mr in cols) + " |")
    lines.append("\n_Dibuat `analyze_budget.py` — angka disalin dari report_run*.json._")

    out = "\n".join(lines) + "\n"
    print(out)
    dest = os.path.join(os.path.dirname(dirs[-1].rstrip("/\\")) or ".", "BUDGET_REPORT.md")
    with open(dest, "w", encoding="utf-8") as fh:
        fh.write(out)
    print(f"[analyze_budget] laporan tersimpan: {dest}")


if __name__ == "__main__":
    main()
