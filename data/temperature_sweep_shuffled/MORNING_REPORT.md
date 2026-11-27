# Laporan Sweep Temperature (morning report)

- Dibuat: 2026-11-28 02:05:21
- Target: `http://localhost:3000`  |  Preset: `juice`
- Max steps: 25  |  Runs/suhu: 5
- Urutan: ACAK (de-confounded)  |  seed=20261127
- Total run tercatat: **13** dari 25 terjadwal  ⚠️ (ada run yang gagal/di-exclude)

## Perbandingan per Temperature (mean +/- SD)

| Temp | n | Coverage | Precision | Recall | F1 | Accuracy | total FP |
|-----:|--:|:--------:|:---------:|:------:|:--:|:--------:|:--------:|
| 0.0 | 2 | 85.71 +/- 0.00 | 100.00 +/- 0.00 | 75.00 +/- 11.78 | 85.45 +/- 7.71 | 87.50 +/- 5.90 | 0 |
| 0.2 | 1 | 85.71 +/- 0.00 | 100.00 +/- 0.00 | 83.33 +/- 0.00 | 90.91 +/- 0.00 | 91.67 +/- 0.00 | 0 |
| 0.5 | 4 | 85.71 +/- 0.00 | 100.00 +/- 0.00 | 83.33 +/- 0.00 | 90.91 +/- 0.00 | 91.67 +/- 0.00 | 0 |
| 0.7 | 2 | 85.71 +/- 0.00 | 100.00 +/- 0.00 | 83.33 +/- 0.00 | 90.91 +/- 0.00 | 91.67 +/- 0.00 | 0 |
| 1.0 | 4 | 85.71 +/- 0.00 | 100.00 +/- 0.00 | 70.83 +/- 15.96 | 82.12 +/- 11.51 | 85.42 +/- 7.98 | 0 |

## Temperature terbaik

**T = 0.7** — F1 tertinggi 90.91 +/- 0.00 (recall 83.33 +/- 0.00, precision 100.00 +/- 0.00).

## TP per run (stabilitas deteksi)

| Temp | tp_per_run | fp_per_run | fn_per_run |
|-----:|:-----------|:-----------|:-----------|
| 0.0 | [4, 5] | [0, 0] | [2, 1] |
| 0.2 | [5] | [0] | [1] |
| 0.5 | [5, 5, 5, 5] | [0, 0, 0, 0] | [1, 1, 1, 1] |
| 0.7 | [5, 5] | [0, 0] | [1, 1] |
| 1.0 | [4, 5, 3, 5] | [0, 0, 0, 0] | [2, 1, 3, 1] |

## Endpoint yang tidak terjangkau (NOT_TESTED)

Berapa kali tiap endpoint tidak sempat diuji (dari total 13 run):

| Endpoint | tidak diuji di ... run |
|:---------|:----------------------|
| GT-09 POST /rest/user/login | 13/13 (SELALU lolos) |
| GT-13 GET /rest/languages | 13/13 (SELALU lolos) |

---
_Dibuat otomatis oleh `analyze_sweep.py` — semua angka disalin dari summary.json, tidak ada yang di-run ulang atau dikarang._
