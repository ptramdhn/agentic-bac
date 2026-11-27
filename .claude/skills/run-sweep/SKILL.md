---
name: run-sweep
description: Jalankan temperature sweep semalaman (5 suhu x 5 run, ~4 jam) untuk agentic-bac-tester lalu buat laporan pagi otomatis. Pakai saat Aditya minta "jalankan sweep", "run sweep semalaman", "sweep temperature", atau mau validasi ulang metrik Bab 4. Juga untuk quick sweep (1 run/suhu, ~50 mnt) saat iterasi harian.
---

# Skill: run-sweep (overnight temperature sweep + laporan pagi)

Tujuan: sekali picu, sweep jalan ~4 jam tanpa ditungguin, paginya Aditya tinggal baca
`MORNING_REPORT.md`. Semua komponen portable — ikut folder project ini ke RDP.

## Komponen (semua di root project)
- `run_sweep_overnight.ps1` — orkestrator: pre-flight check → sweep → auto-analisa.
- `temperature_sweep.py` — engine sweep (punya `--shuffle`, `--seed`, `--restart-cmd`).
- `analyze_sweep.py` — ubah `summary.json` jadi `MORNING_REPORT.md` (tidak run ulang apa pun).
- `restart_target.bat` → `restart_target.sh` — reset Juice Shop (DB fresh) tiap run.

## PRASYARAT — cek dulu sebelum mulai (WAJIB)
1. **9router hidup** di `http://localhost:20128` (gateway LLM → `kr/claude-opus-5`). Sweep
   gagal total kalau ini mati. Pre-flight script akan STOP kalau router down.
2. **Juice Shop** terpasang & bisa dijalankan di `http://localhost:3000`. Script restart
   akan menyalakan ulang tiap run, tapi path Juice Shop di `restart_target.sh` harus benar
   untuk mesin ini (di laptop: `/d/ADITYA PUTRA/MyProjects/juice-shop/juice-shop_20.2.0`).
   **Di RDP path ini kemungkinan beda — konfirmasi & sesuaikan `restart_target.sh` dulu.**
3. **venv Python** ada di `.venv\Scripts\python.exe` dengan dependency terpasang
   (`pip install -r requirements.txt`). Kalau belum, buat dulu.

Kalau salah satu belum siap, beritahu Aditya apa yang kurang — jangan paksa mulai.

## Cara menjalankan

### Mode penuh (default, ~4 jam — untuk validasi/thesis)
Jalankan di **terminal background** supaya tidak memblok sesi dan tetap jalan walau Aditya
menutup/menjauh:

```powershell
powershell -ExecutionPolicy Bypass -File .\run_sweep_overnight.ps1
```

Default = 5 suhu (0.0 0.2 0.5 0.7 1.0) x 5 run, **shuffled** (seed 20261127, biar temperature
tidak confounded dengan urutan waktu), max-steps 25, output ke `data\temperature_sweep_shuffled\`.

### Mode cepat (iterasi harian, ~50 mnt)
```powershell
powershell -ExecutionPolicy Bypass -File .\run_sweep_overnight.ps1 -Runs 1 -OutDir data\quick_sweep
```

### Opsi lain
- `-NoShuffle` → urutan grouped per suhu (legacy).
- `-Temps 0.0 0.2` → subset suhu.
- `-MaxSteps 40` → naikkan budget langkah (cek capability-vs-budget).

## Yang harus dilakukan agent saat skill ini dipicu
1. Jalankan pre-flight (atau percayakan ke script) — pastikan 9router UP; kalau DOWN, stop
   dan minta Aditya nyalakan 9router.
2. Luncurkan `run_sweep_overnight.ps1` di **background terminal**. Catat jam mulai; estimasi
   selesai ≈ mulai + ~4 jam (mode penuh) atau + ~50 mnt (quick).
3. Pasang watcher yang menunggu file `MORNING_REPORT.md` muncul di OutDir (script menulisnya
   di akhir, bahkan untuk sweep parsial). JANGAN polling output log terus-menerus.
4. Saat laporan muncul: baca `MORNING_REPORT.md`, ringkas ke Aditya — suhu terbaik (F1),
   stabilitas (tp_per_run), endpoint yang selalu lolos, dan apakah ada run gagal/di-exclude.
5. Kalau sweep berhenti di tengah (mis. API timeout berulang), tetap buat laporan dari data
   parsial dan sebutkan berapa run yang tercatat vs terjadwal.

## Catatan penting
- **4 jam itu latency LLM (opus-5), bukan beban CPU.** RDP cepat tidak mempercepat; gunanya
  sweep jalan 24/7 tanpa menunggui.
- Bottleneck umum kegagalan: API `Request timed out` → 1 run di-exclude (sweep lanjut). Wajar.
- Hasil lama aman: tiap OutDir terpisah, `summary.json` ditulis ulang tiap run (crash-safe).
- Untuk membandingkan **acak vs urut**, jalankan sekali tanpa `-NoShuffle` (ke
  `temperature_sweep_shuffled`) dan sekali dengan `-NoShuffle` (ke `temperature_sweep`), lalu
  bandingkan kedua `MORNING_REPORT.md`.
