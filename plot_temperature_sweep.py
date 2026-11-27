"""Regenerate temperature_sweep.png from the real sweep data (data/temperature_sweep/summary.json).

Replaces the mislabeled figure (which showed multi-run data under filename simulasi_ugd.py).
Plots F1 and Recall vs temperature with +/- SD error bars, plus a flat Precision line,
and annotates each point with mean +/- SD. Source: 5 temperatures x 5 runs = 25 runs,
Juice Shop GT (14 endpoints), fresh DB per run.
"""
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
SUMMARY = os.path.join(HERE, "data", "temperature_sweep", "summary.json")
OUT = os.path.join(HERE, "data", "temperature_sweep", "temperature_sweep.png")


def main():
    with open(SUMMARY, encoding="utf-8") as fh:
        data = json.load(fh)

    temps = sorted(float(t) for t in data["per_temp"].keys())
    pt = data["per_temp"]

    def series(metric):
        means = [pt[_key(t)][metric]["mean"] for t in temps]
        sds = [pt[_key(t)][metric]["sd"] for t in temps]
        return means, sds

    def _key(t):
        # keys in json are like "0.0", "0.2", ... match the stored repr
        for k in pt:
            if abs(float(k) - t) < 1e-9:
                return k
        raise KeyError(t)

    f1_m, f1_sd = series("f1")
    rec_m, rec_sd = series("recall")
    prec_m, prec_sd = series("precision")
    n_runs = data.get("runs_per_temp", "?")

    plt.rcParams.update({"font.size": 11, "axes.grid": True,
                         "grid.alpha": 0.3, "figure.dpi": 150})
    fig, ax = plt.subplots(figsize=(8.5, 5.2))

    ax.errorbar(temps, f1_m, yerr=f1_sd, marker="o", capsize=4, linewidth=2,
                color="#2563eb", label="F1-Score")
    ax.errorbar(temps, rec_m, yerr=rec_sd, marker="s", capsize=4, linewidth=2,
                color="#dc2626", label="Recall")
    ax.plot(temps, prec_m, marker="^", linewidth=2, linestyle="--",
            color="#16a34a", label="Precision (100%, SD=0)")

    # annotate F1 points
    for x, m, sd in zip(temps, f1_m, f1_sd):
        ax.annotate(f"{m:.1f}" + (f"±{sd:.1f}" if sd else ""),
                    (x, m), textcoords="offset points", xytext=(0, 10),
                    ha="center", fontsize=9, color="#2563eb")

    ax.set_xlabel("Temperature (sampling)")
    ax.set_ylabel("Skor (%)")
    ax.set_title(f"Kinerja Deteksi BAC vs Temperature\n"
                 f"(mean ± SD, {n_runs} run/suhu, GT Juice Shop 14 endpoint)")
    ax.set_xticks(temps)
    ax.set_ylim(40, 105)
    ax.legend(loc="lower left", framealpha=0.9)
    fig.tight_layout()
    fig.savefig(OUT)
    print("Saved:", OUT)


if __name__ == "__main__":
    main()
