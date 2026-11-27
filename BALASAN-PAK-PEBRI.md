# Draf Balasan untuk Pak Pebri — Koreksi Metodologi

> Status: draf siap disunting Aditya. Semua angka sudah dihitung ulang dengan evaluator yang
> diperbaiki dan sweep final 5×5 (per 2026-11-25). Nada: mengakui semua koreksi, menjawab dengan data.

---

Waalaikumsalam Pak Pebri, terima kasih banyak koreksinya. Semua poin Bapak benar, dan saya sudah perbaiki langsung di kode + ground truth. Izin saya jelaskan satu per satu.

## 1. Gambar temperature salah tempel

Bapak benar, gambar `temperature_sweep.png` yang saya kirim **bukan** hasil sweep — isinya data 3-run (multi-run) dan nama file di codesnap tertulis `simulasi_ugd.py`. Itu kelalaian saya saat menempel gambar.

Sweep sudah saya jalankan ulang penuh: **5 temperature × 5 run = 25 run**, GT Juice Shop 14 endpoint (6 rentan + 8 aman), dengan **DB Juice Shop di-restart fresh tiap run** supaya kondisinya adil. Dilaporkan sebagai **mean ± standar deviasi**:

| Temperature | F1 (mean ± SD) | Recall (mean ± SD) | Precision | Specificity | FP |
|---|---|---|---|---|---|
| 0.0 | 82,18 ± 4,88 | 70,00 ± 7,45 | 100% | 100% | 0 |
| 0.2 | 80,00 ± 0,00 | 66,67 ± 0,00 | 100% | 100% | 0 |
| 0.5 | 80,00 ± 0,00 | 66,67 ± 0,00 | 100% | 100% | 0 |
| 0.7 | 77,33 ± 5,96 | 63,34 ± 7,46 | 100% | 100% | 0 |
| 1.0 | 66,67 ± 0,00 | 50,00 ± 0,00 | 100% | 100% | 0 |

Temuan dari sweep baru ini:
- **Precision 100% di semua 25 run (SD=0).** Tidak ada satu pun false positive sepanjang 25 pengujian. Ini bukti terkuat bahwa sistem tidak asal menuduh endpoint aman sebagai rentan.
- **Ada tren jelas sekarang:** F1 dan recall **turun monoton** seiring naiknya temperature (F1: 82 → 80 → 80 → 77 → 67). Jadi T=0,0 memang titik operasi terbaik, tapi karena *recall* lebih tinggi (lebih banyak kerentanan asli ketemu), **bukan** karena deterministik.
- **Penyebab penurunan recall dapat dilacak ke endpoint tertentu.** Tiga endpoint inti (`GET /api/Users`, `GET /rest/basket/{id}`, `PATCH /rest/products/reviews`) terdeteksi hampir 100% di semua suhu. Yang goyah adalah `POST /api/BasketItems`: terdeteksi 20/25 di T≤0,7 tapi **0/5 di T=1,0** — pada suhu tinggi agent sering berhenti sebelum menyelesaikan uji endpoint ini. Dua endpoint feedback (`POST /api/Feedbacks` 0/25, `DELETE /api/Feedbacks/{id}` 1/25) nyaris tak pernah ketemu → ini plafon recall sistem (~4/6), saya catat sebagai batasan jujur, bukan efek temperature.

Catatan statistik: n=5 per suhu sudah lebih kokoh dari n=3 sebelumnya, dan trennya konsisten. SD di beberapa suhu masih nol (hasil identik antar-run) atau kecil; perbedaan T=0,0 vs T=1,0 (F1 82 vs 67) di luar rentang SD, jadi efek temperature di sini **nyata**, bukan noise.

## 2. Multi-run 3× itu dijalankan di T=0,2, dan klaim "T=0 deterministik" saya tarik

- Multi-run 3× yang saya laporkan dijalankan pada **temperature default = 0,2** (bukan 0,0). Karena itu rata-ratanya sejajar dengan baris T=0,2 di tabel, bukan T=0,0. Ini tidak saya tulis eksplisit sebelumnya; sekarang temperature **selalu dicatat** di file hasil.
- Klaim "T=0 paling deterministik/reproducible" **saya tarik**, karena Bapak benar: di T=0 pun hasilnya tetap berbeda antar run. Di sweep 5-run yang baru, T=0,0 menghasilkan TP = **5, 4, 4, 4, 4** (satu run menemukan satu kerentanan ekstra). Jadi masih ada variasi run-to-run di T=0 — kecil, dan selalu ke arah "melewatkan yang sulit", **tidak pernah** ke arah false positive.
- Saya menemukan **penyebabnya**: engine LLM saya `god-auto` di 9router ternyata adalah **router** yang bisa meneruskan ke model berbeda-beda. Bukti dari 25 run sweep: dari seluruh langkah, **624 langkah** diteruskan ke `kr/claude-opus-5` dan **1 langkah** ke `kr/claude-opus-4.8`. Artinya model backend benar-benar bisa berganti di tengah eksperimen, jadi non-determinisme bukan semata dari sampling temperature. Sekarang model backend asli ikut dicatat di tiap langkah sebagai bukti.

## 3. Endpoint tidak diuji tidak lagi dihitung sebagai TN

Bapak benar sekali. Sebelumnya coverage 85,71% (12/14) tapi matriks menghitung TP 4 + FN 2 + TN 8 = 14 — artinya 2 endpoint yang **tidak diuji** (`POST /rest/user/login`, `GET /rest/languages`, keduanya aman) ikut dihitung TN, sehingga akurasi membengkak.

Saya perbaiki evaluator:
- Endpoint rentan yang tidak diuji → tetap dihitung **FN** (konservatif).
- Endpoint aman yang tidak diuji → status **NOT TESTED**, **dikeluarkan dari confusion matrix** (bukan TN).
- Ditambahkan **Specificity** dan rincian endpoint tak-teruji di laporan.

Dampak pada satu run representatif (T=0,2 dari sweep baru; TP=4, FN=2):

| Metrik | Sebelum (keliru, NT dihitung TN) | Sesudah (terkoreksi) |
|---|---|---|
| Akurasi | 85,71% (12/14) | **83,33%** (10/12) |
| TN | 8 | **6** (+ 2 NT, dikeluarkan dari matriks) |
| Precision | 100% | 100% (tetap) |
| Recall | 66,67% | 66,67% (tetap) |
| F1 | 80,0% | 80,0% (tetap) |

Precision/Recall/F1 tidak berubah (tidak memakai TN); hanya akurasi yang turun jadi lebih jujur. Dua endpoint tak-teruji itu (`POST /rest/user/login`, `GET /rest/languages`, keduanya aman) sekarang berstatus **NOT_TESTED** dan tidak ikut dihitung di manapun.

## 4. Ground Truth Caido — saya rapikan dan akui keterbatasannya

- **Sampel kecil (n=6, 1 negatif):** saya akui angka 100% di n=6 lemah secara statistik dan **tidak membuktikan "tidak ada false positive"** secara umum. Benchmark utama untuk klaim precision tetap **Juice Shop** (14 endpoint, 8 negatif). Keterbatasan ini saya tulis eksplisit di ground truth.
- **Metodologi tidak konsisten (CA-05/06 anonymous):** benar, dua endpoint itu memakai penyerang anonim, bukan multi-role. Sekarang ada kolom `scenario` eksplisit: CA-01..04 = horizontal multi-role (john vs bob), CA-05..06 = unauthenticated. Tidak lagi dicampur.
- **2 endpoint HMAC/proxy:** saya koreksi — keduanya (`shaSigned.php`, `matchAndReplace.php`) **belum diverifikasi aman**, hanya **di luar kemampuan tool** (butuh HMAC signature / proxy MITM). Jadi saya tandai sebagai *out-of-scope (unverified)*, **bukan** kontrol negatif. Alasannya ditulis di ground truth.
- **`user_id=42` — ini yang paling penting:** Bapak benar untuk curiga. Setelah saya periksa, angka 42 **ada di dalam kode** engine (daftar enumerasi `[42, 50, 100, 999, 1000, 1337]` di `core/runner.py`). Jadi sistem **tidak menemukan** 42 secara mandiri — angka itu memang sudah ditanam. Ini persis bocoran yang Bapak khawatirkan.
  - **Perbaikan:** saya **hapus** 42 dan 1337 (dan semua nilai spesifik lab) dari kode. Enumerasi sekarang murni generik: rentang padat 1..20 + checkpoint kelipatan bulat (100, 1000, 10000) yang dihitung dari parameter, bukan nilai lab.
  - Konsekuensinya jujur: kelas IDOR di Caido tetap terbukti pada id rendah (mis. id=2 = admin, masih dalam jangkauan), tapi kebocoran super_admin di id=42 **di luar jangkauan enumerasi buta** dan menuntut petunjuk manual lab. Ini saya catat sebagai **batasan**, bukan kemampuan sistem.

## Ringkasan perbaikan kode

- `evaluator/metrics.py` — status NOT_TESTED + Specificity; endpoint aman tak-teruji dikeluarkan dari matriks.
- `core/runner.py` — hapus nilai id spesifik lab (42/1337); enumerasi generik; evidence mencatat id mana yang ditemukan.
- `agent/llm_client.py`, `agent/controller.py` — catat model backend asli + temperature per langkah.
- `multi_run_eval.py`, `temperature_sweep.py` — catat kondisi (temperature, model) + laporkan mean ± SD; 5 run/suhu.
- `data/ground_truth_caido.json` — kolom scenario, catatan pengecualian, keterbatasan n kecil.
- Test suite: 120 test hijau.

Sweep final (5 temperature × 5 run, evaluator terkoreksi, DB restart fresh tiap run) **sudah selesai** — angkanya ada di tabel bagian 1 di atas, dan semua data mentah per-run tersimpan di `data/temperature_sweep/` (report_T*_run*.json + summary.json). Gambar `temperature_sweep.png` yang keliru **sudah saya ganti** dengan grafik baru dari data ini (F1 & recall vs temperature dengan error bar ± SD, plus garis Precision 100%): `data/temperature_sweep/temperature_sweep.png` — dibuat ulang oleh skrip `plot_temperature_sweep.py` langsung dari `summary.json`.
