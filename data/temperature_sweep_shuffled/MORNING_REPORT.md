# Laporan Sweep Temperature (morning report)

- Dibuat: 2026-11-30 23:11:53
- Target: `http://localhost:3000`  |  Preset: `juice`
- Max steps: 25  |  Runs/suhu: 5
- Urutan: ACAK (de-confounded)  |  seed=20261127
- Total run tercatat: **25** dari 25 terjadwal

## Perbandingan per Temperature (mean +/- SD)

| Temp | n | Coverage | Precision | Recall | F1 | Accuracy | total FP |
|-----:|--:|:--------:|:---------:|:------:|:--:|:--------:|:--------:|
| 0.0 | 5 | 85.71 +/- 0.00 | 100.00 +/- 0.00 | 80.00 +/- 7.45 | 88.73 +/- 4.88 | 90.00 +/- 3.73 | 0 |
| 0.2 | 5 | 85.71 +/- 0.00 | 100.00 +/- 0.00 | 83.33 +/- 0.00 | 90.91 +/- 0.00 | 91.67 +/- 0.00 | 0 |
| 0.5 | 5 | 85.71 +/- 0.00 | 100.00 +/- 0.00 | 76.66 +/- 14.91 | 86.06 +/- 10.84 | 88.34 +/- 7.46 | 0 |
| 0.7 | 5 | 85.71 +/- 0.00 | 100.00 +/- 0.00 | 76.66 +/- 14.91 | 86.06 +/- 10.84 | 88.34 +/- 7.46 | 0 |
| 1.0 | 5 | 74.28 +/- 25.55 | 100.00 +/- 0.00 | 70.00 +/- 29.81 | 78.44 +/- 27.88 | 82.22 +/- 21.12 | 0 |

## Catatan: tidak ada klaim "suhu terbaik"

Perbedaan antar-suhu hanya ~1 run per suhu — tidak cukup untuk menyatakan suhu terbaik secara statistik. Pemeriksaan per-run menunjukkan setiap penurunan berasal dari sebab mekanis yang tidak berkaitan dengan temperature (loop recon, HTTP 500 transien, kontaminasi state antar-langkah, gap kapabilitas), bukan dari efek suhu.

## TP per run (stabilitas deteksi)

| Temp | tp_per_run | fp_per_run | fn_per_run |
|-----:|:-----------|:-----------|:-----------|
| 0.0 | [5, 5, 5, 5, 4] | [0, 0, 0, 0, 0] | [1, 1, 1, 1, 2] |
| 0.2 | [5, 5, 5, 5, 5] | [0, 0, 0, 0, 0] | [1, 1, 1, 1, 1] |
| 0.5 | [5, 3, 5, 5, 5] | [0, 0, 0, 0, 0] | [1, 3, 1, 1, 1] |
| 0.7 | [5, 5, 3, 5, 5] | [0, 0, 0, 0, 0] | [1, 1, 3, 1, 1] |
| 1.0 | [1, 5, 5, 5, 5] | [0, 0, 0, 0, 0] | [5, 1, 1, 1, 1] |

## Endpoint yang tidak terjangkau (NOT_TESTED)

Berapa kali tiap endpoint tidak sempat diuji (dari total 25 run):

| Endpoint | tidak diuji di ... run |
|:---------|:----------------------|
| GT-09 POST /rest/user/login | 25/25 (SELALU lolos) |
| GT-13 GET /rest/languages | 25/25 (SELALU lolos) |
| GT-01 GET /rest/basket/{id} | 1/25 |
| GT-03 POST /api/Feedbacks | 1/25 |
| GT-04 PATCH /rest/products/reviews | 1/25 |
| GT-05 GET /rest/admin/application-configuration | 1/25 |
| GT-06 GET /api/Users | 1/25 |
| GT-07 DELETE /api/Feedbacks/{id} | 1/25 |
| GT-10 GET /rest/user/change-password | 1/25 |
| GT-11 GET /api/SecurityQuestions | 1/25 |

---
_Dibuat otomatis oleh `analyze_sweep.py` — semua angka disalin dari summary.json, tidak ada yang di-run ulang atau dikarang._
