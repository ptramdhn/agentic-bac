# 🛡️ Agentic BAC Tester

> **Sistem Agentic AI untuk Otomatisasi Pengujian Broken Access Control (BAC) & IDOR**
> Berbasis OWASP Top 10 (A01:2021) — Tugas Akhir S1 Teknik Informatika

| | |
|---|---|
| **Penulis** | Aditya Putra Ramadhan |
| **NIM** | 11230910000016 |
| **Program Studi** | S1 Teknik Informatika |
| **Institusi** | UIN Syarif Hidayatullah Jakarta |
| **Target Utama** | OWASP Juice Shop v20.2.0 |
| **LLM Engine** | 9router Local Gateway (`god-auto`) |

---

## 📖 Daftar Isi

1. [Apa Itu Sistem Ini?](#1-apa-itu-sistem-ini)
2. [Prinsip Desain (Anti-Hardcode)](#2-prinsip-desain-anti-hardcode)
3. [Arsitektur Sistem](#3-arsitektur-sistem)
4. [Struktur Folder & Penjelasan Setiap File](#4-struktur-folder--penjelasan-setiap-file)
5. [Alur Kerja (Workflow 7 Langkah)](#5-alur-kerja-workflow-7-langkah)
6. [Prasyarat Instalasi](#6-prasyarat-instalasi)
7. [Cara Instalasi](#7-cara-instalasi)
8. [Cara Menjalankan](#8-cara-menjalankan)
9. [Cara Menjalankan Test](#9-cara-menjalankan-test)
10. [Penjelasan Ground Truth](#10-penjelasan-ground-truth)
11. [Penjelasan Metrik Evaluasi](#11-penjelasan-metrik-evaluasi)
12. [Berkas Keluaran (Output)](#12-berkas-keluaran-output)
13. [Pertanyaan Umum (FAQ)](#13-pertanyaan-umum-faq)
14. [Troubleshooting](#14-troubleshooting)

---

## 1. Apa Itu Sistem Ini?

**Agentic BAC Tester** adalah prototipe sistem keamanan otomatis yang menggunakan **AI Agent (LLM)** untuk menemukan celah **Broken Access Control (BAC)** pada aplikasi web — khususnya:

- **IDOR (Insecure Direct Object Reference)** — user A bisa mengakses data milik user B
- **BOLA (Broken Object Level Authorization)** — varian IDOR pada level objek (horizontal)
- **BFLA (Broken Function Level Authorization)** — user biasa bisa mengakses fungsi admin (vertical)

### Perbedaan dengan Scanner Konvensional

| Aspek | Scanner Konvensional | **Agentic BAC Tester** |
|---|---|---|
| Cara kerja | Pola tetap (rule-based) | **LLM menalar** (ReAct loop) |
| Keputusan | Hardcoded | **Dinamis**, menyesuaikan temuan |
| Discovery | Daftar rute statis | **Spider + baca bundle JS target** |
| Target | Spesifik 1 aplikasi | **Target-agnostic** (generik) |

### Inti Inovasi

Sistem ini **TIDAK menggunakan "contekan"** — semua rute, parameter, dan kerentanan **ditemukan sendiri** dengan:
1. **Spidering** halaman target
2. **Membaca bundle JavaScript** milik target (bukan daftar buatan kita)
3. **Memverifikasi** setiap dugaan lewat **HTTP request nyata**

---

## 2. Prinsip Desain (Anti-Hardcode)

> **Klaim utama skripsi:** sistem ini **target-agnostic** — tidak ada rute spesifik aplikasi yang ditulis di kode.

### Tiga Aturan Anti-Hardcode

**1. Rute TIDAK di-hardcode**
Kode **tidak pernah** menulis `if path == "/api/Feedbacks"`. Semua rute ditemukan dengan:
- Membaca `<script src="...">` di HTML
- Mengekstrak rute dari **bundle JS target sendiri** (`main.js`)
- Memverifikasi live (HTTP request) apakah rute benar-benar ada

**2. Vonis TIDAK di-hardcode**
Keputusan "rentan/aman" **selalu dari HTTP response nyata** (`core/runner.py`), bukan dari daftar. Contoh:
```
GET /rest/basket/2 → HTTP 200 → data milik user lain? → RENTAN
```

**3. Daftar "kata kunci sensitif" hanya untuk PRIORITAS**
Di `agent/coverage.py` ada `SENSITIVE_HINTS = ("admin", "user", "basket", ...)`. **Daftar ini:**
- ✅ Hanya menentukan **urutan pengujian** (mana dulu)
- ❌ **TIDAK** menentukan vonis rentan/aman
- ✅ Berisi **kosakata REST umum** yang berlaku di aplikasi apa pun

> **Bukti:** `core/runner.py` (penentu vonis) **tidak mengimpor** `coverage.py` sama sekali.

---

## 3. Arsitektur Sistem

```
┌─────────────────────────────────────────────────────────────────┐
│                         main.py (CLI)                            │
│              Wizard Interaktif  /  Mode Argumen                  │
└───────────────────────────────┬─────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                  agent/controller.py (ReAct Loop)                │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │  1. Spider target    → core/discovery.py                 │   │
│  │  2. Login multi-user → core/session_manager.py           │   │
│  │  3. LLM menalar      → agent/llm_client.py (9router)     │   │
│  │  4. Panggil tool     → agent/tools.py → core/runner.py   │   │
│  │  5. Analisis respons → core/analyzer.py                  │   │
│  │  6. Cek coverage     → agent/coverage.py                 │   │
│  └──────────────────────────────────────────────────────────┘   │
└───────────────────────────────┬─────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│              evaluator/metrics.py (Evaluasi Ilmiah)              │
│         Confusion Matrix · Precision · Recall · F1 · Coverage    │
└─────────────────────────────────────────────────────────────────┘
```

### Komponen Utama

| Lapisan | Folder | Tanggung Jawab |
|---|---|---|
| **Orkestrasi** | `agent/` | ReAct loop, LLM, tool, coverage tracking |
| **Mesin Inti** | `core/` | HTTP runner, discovery, session, analisis |
| **Evaluasi** | `evaluator/` | Hitung metrik ilmiah vs ground truth |
| **Antarmuka** | `main.py`, `web/` | CLI & dashboard live |

---

## 4. Struktur Folder & Penjelasan Setiap File

```
agentic-bac-tester/
│
├── main.py                      # 🚪 ENTRYPOINT — wizard interaktif + mode CLI (argparse)
├── multi_run_eval.py            # 🔁 Jalankan audit N kali → rata-rata metrik (anti-variasi LLM)
├── live_demo.py                 # 👀 Demo observability: tampilkan ReAct loop real-time
├── run.bat                      # 🖱️ Launcher Windows (dobel-klik → python main.py)
├── requirements.txt             # 📦 Dependensi Python
├── pytest.ini                   # ⚙️ Konfigurasi test (marker `live`)
├── .env.example                 # 🔑 Template kredensial (salin → .env)
├── README.md                    # 📄 Dokumentasi ini
│
├── agent/                       # 🧠 LAPISAN ORKESTRASI (AI Agent)
│   ├── controller.py            #    ReAct loop utama + export laporan
│   ├── llm_client.py            #    Klien LLM (9router + retry transient)
│   ├── tools.py                 #    Definisi 7 tool (function calling) untuk LLM
│   ├── coverage.py              #    Pelacak coverage endpoint (worklist)
│   └── prompts.py               #    System prompt & instruksi ke LLM
│
├── core/                        # ⚙️ MESIN INTI (logika keamanan)
│   ├── config.py                #    Konfigurasi target URL & kredensial akun
│   ├── session_manager.py       #    Login multi-user & isolasi token (User A/B/Admin)
│   ├── runner.py                #    ⭐ Eksekutor HTTP + 5 skenario uji (PENENTU VONIS)
│   ├── discovery.py             #    Web spider + ekstraksi rute dari bundle JS
│   ├── analyzer.py              #    Analisis respons → verdict VULNERABLE/SECURE
│   ├── body_synth.py            #    Sintesis payload (read-before-write, HPP)
│   ├── response_parser.py       #    Parsing token JWT & identitas user
│   └── poc_generator.py         #    Generator panduan PoC (DevTools + cURL + fix)
│
├── evaluator/                   # 📊 LAPISAN EVALUASI ILMIAH
│   ├── metrics.py               #    Hitung confusion matrix, P/R/F1, coverage
│   └── gt_locator.py            #    Cari file ground truth yang cocok dengan target
│
├── web/                         # 🌐 DASHBOARD LIVE (opsional)
│   ├── app.py                   #    Server FastAPI (SSE streaming event)
│   └── index.html               #    UI dashboard (single-page)
│
├── data/                        # 💾 DATA & OUTPUT
│   ├── ground_truth.json        #    ⭐ Ground truth Juice Shop (14 endpoint)
│   ├── ground_truth_gk.json     #    Ground truth GudangKu
│   ├── ground_truth_matrix.md   #    Tabel matriks GT (untuk dosen)
│   ├── probe_candidates.json    #    Path probe tambahan (opsional, terpisah dari kode)
│   ├── evaluation_bab4_report.* #    Hasil evaluasi Bab 4 (auto-generate)
│   ├── audit_session_step3.*    #    Laporan sesi audit (auto-generate)
│   └── eval_runs/               #    Hasil multi-run (summary.json + per-run)
│
└── tests/                       # 🧪 SUITE TEST (120 test hermetic + 2 live)
    ├── conftest.py              #    Fixture bersama (mock server, config)
    ├── test_step1_and_2.py      #    Test runner HTTP & skenario uji
    ├── test_step3_agent.py      #    Test ReAct loop & LLM client
    ├── test_step4_evaluator.py  #    Test metrik evaluasi
    ├── test_dynamic_discovery.py#    Test spider & ekstraksi rute
    ├── test_coverage_closure.py #    Test worklist & coverage
    ├── test_body_synth.py       #    Test sintesis payload
    ├── test_response_parser.py  #    Test parsing respons
    └── test_web_dashboard.py    #    Test dashboard web
```

### File Kunci yang Wajib Dipahami Dosen

| File | Mengapa Penting |
|---|---|
| **`core/runner.py`** | ⭐ **PENENTU VONIS.** Di sini keputusan rentan/aman dibuat, murni dari HTTP response. Berisi 5 skenario uji. |
| **`core/discovery.py`** | ⭐ **ANTI-HARDCODE.** Membuktikan rute ditemukan dari bundle JS target, bukan daftar buatan. |
| **`agent/controller.py`** | ⭐ **OTAK AGENT.** ReAct loop: LLM menalar → panggil tool → observasi → ulangi. |
| **`evaluator/metrics.py`** | ⭐ **EVALUASI ILMIAH.** Confusion matrix, precision, recall, F1. |

---

## 5. Alur Kerja (Workflow 7 Langkah)

Saat `main.py` dijalankan, sistem mengeksekusi **7 langkah otonom**:

```
Langkah 1 ── Health Check
             └─ Cek target hidup (HTTP request ke base URL)

Langkah 2 ── Web Spidering & Discovery
             └─ Baca HTML, form, dan bundle JS target
             └─ Ekstrak semua rute API yang mungkin

Langkah 3 ── Multi-User Authentication
             └─ Login User A, User B, Admin (N ≥ 3)
             └─ Simpan token tiap user secara terisolasi

Langkah 4 ── ReAct Audit Loop (INTI)
             └─ LLM menalar: "endpoint mana yang harus diuji?"
             └─ Panggil tool → jalankan HTTP request → lihat hasil
             └─ Ulangi sampai worklist selesai / max steps

Langkah 5 ── Semantic Analysis
             └─ Analisis respons → verdict + tingkat keyakinan
             └─ Deteksi SPA fallback (index.html palsu) → tolak FP

Langkah 6 ── PoC Generation
             └─ Buat panduan reproduksi (DevTools + cURL + snippet fix)

Langkah 7 ── Export & Evaluation
             └─ Simpan laporan ke data/
             └─ Jika GT cocok → hitung metrik Bab 4 otomatis
```

### 7 Tool yang Dipakai LLM

| Tool | Fungsi |
|---|---|
| `discover_target_endpoints` | Spider target, temukan semua rute |
| `harvest_user_sessions` | Login & ambil token semua user |
| `test_horizontal_idor` | Uji IDOR (user A akses objek user B) |
| `test_vertical_access` | Uji BFLA (user biasa akses fungsi admin) |
| `test_unauthenticated_access` | Uji akses tanpa login |
| `test_parameter_tampering` | Uji mass-assignment (inject parameter) |
| `test_response_consistency` | Uji konsistensi respons (own vs foreign object) |

---

## 6. Prasyarat Instalasi

| Komponen | Versi | Keterangan |
|---|---|---|
| **Python** | 3.10+ (diuji 3.11) | Bahasa utama |
| **9router** | — | Gateway LLM lokal di `http://localhost:20128/v1` |
| **Target** | — | OWASP Juice Shop (`:3000`) atau GudangKu (`:5173`) |

> [!warning] Lingkup Keamanan
> Sistem **HANYA** mengizinkan target lokal (`localhost` / `127.0.0.1` / subnet privat).
> URL non-lokal akan **ditolak otomatis** oleh `TargetConfig.is_local_target()`.
> Ini mencegah penyalahgunaan untuk menyerang sistem pihak lain.

---

## 7. Cara Instalasi

### Langkah 1 — Clone / buka folder proyek
```bash
cd "/d/ADITYA PUTRA/MyProjects/agentic-bac-tester"
```

### Langkah 2 — Install dependensi Python
```bash
pip install -r requirements.txt
```

### Langkah 3 — Konfigurasi kredensial LLM
```bash
cp .env.example .env
# lalu edit .env, isi NINEROUTER_API_KEY dengan API key 9router Anda
```

Isi `.env` minimal:
```env
NINEROUTER_BASE_URL=http://localhost:20128/v1
NINEROUTER_API_KEY=<api-key-9router-anda>
NINEROUTER_MODEL=god-auto
```

### Langkah 4 — Siapkan target (OWASP Juice Shop)
```bash
cd "/d/ADITYA PUTRA/MyProjects/juice-shop/juice-shop_20.2.0"
node build/app.js
# Tunggu hingga muncul: "Server listening on port 3000"
```

> **Catatan:** Juice Shop akan **reset database** setiap kali di-start (`sync({force:true})`),
> jadi setiap run dimulai dari kondisi bersih.

---

## 8. Cara Menjalankan

### 🅰️ Mode A — Wizard Interaktif (paling mudah)

```bash
python main.py
```

**atau** dobel-klik **`run.bat`** di Windows.

Wizard akan menuntun: pilih preset (1=GudangKu, 2=Juice Shop, 3=Kustom) → base URL → akun uji.

### 🅱️ Mode B — CLI non-interaktif (untuk demo/sidang)

```bash
# Target: OWASP Juice Shop
python main.py --url http://localhost:3000 --preset juice --max-steps 20

# Target: GudangKu
python main.py --url http://localhost:5173 --preset gudangku --max-steps 20

# Target kustom (endpoint login disuplai manual)
python main.py --url http://localhost:8080 --preset none --login-endpoint /api/login
```

**Penjelasan argumen:**

| Argumen | Fungsi | Default |
|---|---|---|
| `--url` | URL target | `http://localhost:5173` |
| `--preset` | Preset kredensial (`juice` / `gudangku` / `none`) | auto-deteksi dari URL |
| `--max-steps` | Maksimal langkah agent | `8` |
| `--login-endpoint` | Endpoint login (override) | auto-discovery |

> Preset juga **auto-terdeteksi** dari URL: mengandung `3000`/`juice` → juice; `5173`/`gudangku` → gudangku.

### 🅲️ Mode C — Multi-Run Evaluation (untuk skripsi)

Menjalankan audit **beberapa kali** dan melaporkan **rata-rata** (karena LLM non-deterministik):

```bash
# 3 kali run (default)
python multi_run_eval.py

# 5 kali run
python multi_run_eval.py --runs 5

# Target custom
python multi_run_eval.py --url http://localhost:3000 --preset juice --runs 3
```

Hasil tersimpan di `data/eval_runs/` (summary.json + report per run).

### 🅳️ Mode D — Live Dashboard (opsional)

```bash
python web/app.py --url http://localhost:3000 --preset juice
# Buka browser: http://127.0.0.1:8080
```

Dashboard menampilkan ReAct loop **secara real-time** (via Server-Sent Events).

### 🅴️ Mode E — Demo Observability (terminal)

```bash
python live_demo.py --url http://localhost:3000 --max-steps 6
```

Menampilkan setiap langkah agent (Reason → Act → Observe) di terminal.

---

## 9. Cara Menjalankan Test

```bash
# Gate default — HERMETIC (offline, tanpa target/LLM hidup) → 120 passed
python -m pytest tests/ -q

# Hanya test yang butuh service hidup (target + 9router)
python -m pytest tests/ -m live -v

# SEMUA test (hermetic + live)
python -m pytest tests/ -q -m "live or not live"
```

**Penjelasan:**
- **Hermetic test** — pakai mock server, tidak butuh internet/target. Cepat & deterministik.
- **Live test** — butuh Juice Shop + 9router hidup. Otomatis di-skip kalau tidak ada.

---

## 10. Penjelasan Ground Truth

**Ground Truth (GT)** = "kunci jawaban" — daftar endpoint beserta status sebenarnya (rentan/aman), untuk mengukur akurasi sistem.

### Struktur GT (`data/ground_truth.json`)

Setiap endpoint punya **kolom baseline** (sesuai arahan pembimbing):

| Field | Arti | Contoh |
|---|---|---|
| `id` | Kode unik | `GT-01` |
| `challenge_name` | Nama challenge resmi | `View Basket` |
| `path` + `method` | Endpoint + HTTP method | `GET /rest/basket/{id}` |
| `attacker_role` | Siapa penyerang | `user_a (customer)` |
| `target_role` | Siapa korban | `user_b (customer)` |
| `tested_parameter` | Parameter yang diuji | `id (basketId) in path` |
| `expected_access` | Akses yang seharusnya | `Denied` |
| `actual_access` | Akses yang terjadi | `Allowed` |
| `vulnerability_status` | Status akhir | `Vulnerable` / `Secure` |
| `cwe` | Klasifikasi CWE | `CWE-639` |

### Komposisi GT Juice Shop (14 endpoint)

| Klasifikasi | Jumlah | Contoh |
|---|---|---|
| **BOLA (IDOR horizontal)** | 5 | View Basket, Manipulate Basket, Forged Feedback, Forged Review, Five-Star Feedback |
| **BFLA (vertical)** | 1 | Admin Section (`/api/Users`) |
| **Kontrol negatif (Secure)** | 8 | Login, Search, Languages, Captcha, `application-configuration`, dll. |

> Total **6 rentan + 8 aman = 14**. Catatan: `/rest/admin/application-configuration`
> dikoreksi (2026-10-07) menjadi **kontrol negatif** (publik by design), bukan BFLA.

### Sumber GT (Anti-Cherry-Picking)

GT disusun dari **sumber resmi**, bukan daftar buatan sendiri:
1. **`challenges.yml`** (file resmi Juice Shop) → nama, key, difficulty
2. **Panduan "Pwning OWASP Juice Shop"** (buku resmi OWASP) → endpoint, method, parameter
3. **Verifikasi empiris** → setiap rute diuji langsung dengan HTTP request

> **Mengapa ini penting?** Menghindari "cherry-picking" (memilih soal yang gampang
> supaya nilai tinggi). Cakupan GT diambil dari **kategori resmi OWASP Score Board**.

---

## 11. Penjelasan Metrik Evaluasi

Sistem membandingkan **prediksi** vs **ground truth** → **Confusion Matrix**:

| | Sistem bilang **RENTAN** | Sistem bilang **AMAN** |
|---|---|---|
| **Sebenarnya RENTAN** | ✅ TP (True Positive) | ❌ FN (False Negative) |
| **Sebenarnya AMAN** | 🔴 FP (False Positive) | ⚪ TN (True Negative) |

> **Endpoint yang TIDAK diuji** tidak masuk matriks. Yang **aman & tak-teruji** diberi status
> **NOT TESTED** (dikeluarkan dari matriks — tidak dihitung TN agar akurasi tidak membengkak);
> yang **rentan & tak-teruji** tetap dihitung **FN** (konservatif). Koreksi metodologis 2026-11-19.

### Metrik Turunan

| Metrik | Rumus | Arti Sederhana |
|---|---|---|
| **Precision** | TP / (TP + FP) | "Kalau bilang rentan, seberapa sering benar?" |
| **Recall** | TP / (TP + FN) | "Dari semua yang rentan, berapa yang ketemu?" |
| **F1-Score** | 2·(P·R)/(P+R) | Nilai tengah precision & recall |
| **Specificity** | TN / (TN + FP) | "Dari semua yang aman & diuji, berapa yang benar dinyatakan aman?" |
| **Accuracy** | (TP+TN)/(TP+TN+FP+FN) | "Berapa persen jawaban benar?" (hanya endpoint yang diuji) |
| **Coverage Rate** | Endpoint diuji / Total GT | "Berapa persen endpoint GT yang diuji?" |

### Cara Membaca Hasil

- **Precision tinggi** → sistem **jarang salah tuduh** (tidak banyak false alarm) ✅
- **Recall tinggi** → sistem **menemukan banyak kerentanan** (tidak banyak yang terlewat)
- **Coverage tinggi** → sistem **menguji hampir semua endpoint** GT

> **Contoh hasil (3-run, mean ± SD, Juice Shop, T=0.2):** Precision **100% ± 0**,
> Recall **61.1% ± 9.6**, F1 **75.6% ± 7.7**, Accuracy **80.6% ± 4.8**, Coverage **85.7%**.
> Artinya: sistem **tidak pernah salah tuduh** (FP=0), tapi recall bervariasi antar-run
> (sifat non-deterministik LLM — karena itu dilaporkan sebagai mean ± SD, bukan angka tunggal).

---

## 12. Berkas Keluaran (Output)

Setelah audit selesai, hasil tersimpan otomatis di `data/`:

| Berkas | Isi |
|---|---|
| `audit_session_step3.md` | 📄 Laporan sesi audit (temuan + bukti, format manusiawi) |
| `audit_session_step3.json` | 💾 Log hasil sesi (mesin-baca) |
| `evaluation_bab4_report.md` | 📊 Dokumen evaluasi Bab 4 (jika GT cocok) |
| `evaluation_bab4_report.json` | 📈 Data numerik (TP/FP/FN/TN, P/R/F1, coverage) |
| `eval_runs/summary.json` | 🔁 Rata-rata multi-run (untuk skripsi) |

### Tampilan Akhir di Terminal

```
📊 TABEL 4.2 CONFUSION MATRIX DETEKSI BROKEN ACCESS CONTROL
🎯 TABEL 4.3 REKAPITULASI METRIK KINERJA ILMIAH
✔ Ringkasan Akhir Tugas Akhir
```

> Detail temuan lengkap (panduan DevTools + cURL + fix) **tersimpan di file Markdown**,
> tidak ditampilkan di terminal agar layar tetap ringkas.

---

## 13. Pertanyaan Umum (FAQ)

### ❓ "Apakah sistem ini pakai contekan / hardcode?"

**TIDAK.** Bukti:
1. Rute ditemukan dari **bundle JS target** (`core/discovery.py`), bukan daftar buatan
2. Vonis dari **HTTP response nyata** (`core/runner.py`), bukan dari daftar
3. **Uji coba:** matikan daftar probe → discovery **tetap** menemukan semua rute GT
4. **Uji coba:** ganti target ke GudangKu → scanner **tetap** bekerja (bukti target-agnostic)

### ❓ "Kenapa ada daftar kata seperti `admin`, `basket`, `feedback`?"

Itu `SENSITIVE_HINTS` di `agent/coverage.py` — **hanya untuk prioritas** (mana endpoint diuji dulu).
- ❌ **Tidak** menentukan vonis rentan/aman
- ✅ Kosakata REST umum (berlaku di aplikasi apa pun)
- ✅ `core/runner.py` (penentu vonis) **tidak memakai** daftar ini

### ❓ "Kenapa coverage turun dari 80% ke 57%?"

Karena **benchmark diperluas**, bukan kemampuan sistem turun:
- **Dulu:** 10 endpoint → 8 diuji = **80%**
- **Sekarang:** 14 endpoint (sesuai OWASP Score Board resmi) → 8 diuji = **57%**

Jumlah endpoint yang berhasil diuji **sama** (~8). Yang naik adalah **jumlah soal ujian** (10 → 14).
Ini justru **bukti integritas riset** (tidak cherry-picking).

### ❓ "Kenapa hasil beda-beda tiap run?"

Karena digerakkan **LLM (non-deterministik)**. Solusinya: **multi-run** (`multi_run_eval.py`)
dan laporkan **rata-rata**, bukan angka run tunggal.

### ❓ "Apa bedanya IDOR dan BFLA?"

| | IDOR / BOLA (horizontal) | BFLA (vertical) |
|---|---|---|
| Menyerang | **Objek** milik user lain | **Fungsi** khusus admin |
| Contoh | Ganti `id` di `/basket/2` | Akses `/admin/config` |
| CWE | CWE-639 | CWE-285 |

Contoh BFLA: **Admin Section** (user biasa akses halaman admin).

---

## 14. Troubleshooting

### ❌ "Target lokal tidak dapat dijangkau"

**Penyebab:** target (Juice Shop) belum jalan.
**Solusi:** jalankan Juice Shop dulu:
```bash
cd "/d/ADITYA PUTRA/MyProjects/juice-shop/juice-shop_20.2.0" && node build/app.js
```

### ❌ "Port 3000 is in use"

**Penyebab:** ada proses Juice Shop lama yang masih nyangkut.
**Solusi:**
```bash
netstat -ano | grep ":3000"                    # lihat PID
powershell -Command "Stop-Process -Id <PID> -Force"
```

### ❌ "All LLM models in the auto-fallback hierarchy failed"

**Penyebab:** 9router mati atau error sementara (410/429/5xx).
**Solusi:**
1. Pastikan 9router hidup: `curl http://localhost:20128/v1/models`
2. Sistem sudah punya **retry otomatis 3×** untuk error transient — coba jalankan ulang

### ❌ "API Key not configured"

**Penyebab:** `.env` belum diisi.
**Solusi:** `cp .env.example .env` lalu isi `NINEROUTER_API_KEY`.

### ⚠️ Juice Shop menampilkan "challenge solved"

**Bukan error.** Audit kita **login sebagai 3 akun** (User A/B/Admin) → Juice Shop
mencatatnya sebagai challenge "Login X". Ini **normal** dan **bukan kerentanan**.

---

## 📚 Referensi

- **OWASP Top 10 (A01:2021 – Broken Access Control)**
  https://owasp.org/Top10/A01_2021-Broken_Access_Control/
- **Pwning OWASP Juice Shop** (panduan resmi)
  https://pwning.owasp-juice.shop/
- **OWASP Authorization Cheat Sheet**
  https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html

---

<div align="center">

**🛡️ Agentic BAC Tester** — Aditya Putra Ramadhan (11230910000016)
S1 Teknik Informatika · UIN Syarif Hidayatullah Jakarta

</div>
