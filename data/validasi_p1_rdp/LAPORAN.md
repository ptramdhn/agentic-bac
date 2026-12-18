# Laporan Validasi Live (versi final) — branch `perbaikan-p1-retry-transien` (HEAD 6ac4993 + 2 perbaikan lokal)

Dijalankan di RDP, T=0.0, budget 25 langkah, 10 run, target Juice Shop 20.2.0 lewat
`restart_target.bat` (DB di-reset tiap run). Angka dari `summary.json`, `report_run*.json`,
`session_run*.json` di folder ini. Worktree: `C:\Users\Administrator\Documents\agentic-bac-p1`.

## 1. Ringkasan
1. **Program sekarang berjalan 10/10 run sampai akhir**, tanpa run yang di-exclude, tanpa `connection refused`, `target_alive=true` di semua run, satu model backend (`kr/claude-opus-5`, 25/25 langkah di tiap run).
2. **Hasil metrik: recall 75.00 +/- 8.78, F1 85.45 +/- 5.75.** Ini masih di bawah baseline `budget_rdp_s25` (recall 83.33, F1 90.91, SD 0). Penurunan berasal dari satu endpoint (GT-04), lihat bagian 5.
3. Dua masalah yang menghentikan/merusak run sudah ditemukan dan diperbaiki (bagian 3). **Perbaikan itu belum di-commit.**
4. Masalah GT-04 ditemukan dan didiagnosis, tetapi **tidak diperbaiki** atas keputusan Aditya ("cukup laporkan").

## 2. Riwayat percobaan (apa yang terjadi pada program)
| Percobaan | Hasil | Penyebab |
|---|---|---|
| 1 | 8 run di-exclude semua | Key upstream 9router expired (`API key expired 2026-11-30`). Data: `validasi_p1_rdp_GAGAL_key_expired/` |
| 2 | Run 1-2 crash; run 3-10 jalan tapi Juice Shop mati di tiap run | (a) satu request LLM menggantung ~124 dtk, semua fallback tanpa key -> `RuntimeError`; (b) Juice Shop mati di langkah 5-9 tiap run, 65-80% panggilan tool kena `connection refused`. Data: `validasi_p1_rdp_SEBELUM_FIX/` (n=8: recall 66.67, F1 79.09) |
| 3 (final) | 10/10 run valid | Setelah dua perbaikan di bawah. Data: folder ini |

## 3. Akar masalah dan perbaikan
**Crash Juice Shop.** Request `GET /rest/products/{id}/reviews` dengan `{id}` literal membuat proses Node Juice Shop mati: path reviews dievaluasi di `$where` (`this.product == {id}`), menghasilkan `ReferenceError: id is not defined` yang tidak tertangkap (tercatat di `/tmp/juice_restart.log`). Saya reproduksi langsung: PUT `{id}` literal menjawab 201 dan server tetap hidup, tetapi GET `{id}` literal mematikan server. Request pemicu tidak tercatat di log httpx karena server mati sebelum menjawab, sehingga **call-site pasti yang mengirimnya tidak teridentifikasi**; yang terbukti hanya bahwa placeholder mentah sampai ke target. Pemicu yang terlihat di log: sapuan enumerasi mengirim `PUT /rest/products/%7Bid%7D/reviews` (201) tepat sebelum server mati di setiap run.
- Perbaikan 1 (`core/runner.py`, `_RetryingHTTPClient`): setiap URL yang mengandung placeholder (`{x}` atau `%7Bx%7D`) diganti `1` sebelum dikirim, di semua jalur request. Guard terpusat, tidak mengubah logika verdict.
- Perbaikan 2 (`agent/llm_client.py`): jika seluruh hierarki LLM gagal karena error transien (timeout, koneksi, 429, 5xx), `chat_completion` mengulang 3x dengan backoff 15 dtk dan 30 dtk. Error permanen (mis. 401) tidak diulang.
- Test: `tests/test_retry_client.py::test_placeholder_literal_never_reaches_target`. Suite: **146 passed**.
- Sempat dicoba memperbaiki enumerasi langsung, tetapi mengubah semantik verdict dan memecahkan `test_readback_downgrades_write_when_reverted_to_own_value`, jadi dibatalkan.
- Bukti efektif: 0 `connection refused` di 10 run, 0 kegagalan hierarki LLM di `validasi_run.err`. Bukti kausal kuat tetapi bukan bukti call-site tunggal.

## 4. Jawaban poin a-h (10 run)
**a) Metrik (n=10)**
| Metrik | mean | SD | min | max |
|---|---|---|---|---|
| Coverage | 85.71 | 0.00 | 85.71 | 85.71 |
| Precision | 100.00 | 0.00 | 100 | 100 |
| Recall | 75.00 | 8.78 | 66.67 | 83.33 |
| Specificity | 100.00 | 0.00 | 100 | 100 |
| F1 | 85.45 | 5.75 | 80.00 | 90.91 |
| Accuracy | 87.50 | 4.40 | 83.33 | 91.67 |

Per run (run 1..10): TP 5,4,4,4,5,4,5,5,5,4 | FP 0 semua | FN 1,2,2,2,1,2,1,1,1,2 | TN 6 semua | NOT_TESTED_SECURE 2 semua.

Per endpoint: GT-01 TP 10/10, GT-02 TP 10/10, GT-03 **FN 10/10** (sama dengan baseline), GT-04 **TP 5/10, FN 5/10**, GT-06 TP 10/10, GT-07 TP 10/10; GT-05/08/10/11/12/14 TN 10/10; GT-09 dan GT-13 tidak pernah diuji (10/10, sama dengan baseline).

**b) BasketItems dan reviews.** GT-02 (POST /api/BasketItems) TP 10/10. Payload hanya-anotasi/id-only tidak muncul di endpoint GT pada percobaan final. GT-04 lihat bagian 5.

**c) GET /api/Users.** GT-06 TP 10/10; tidak ada `connection refused`. (Sebelum perbaikan: FN 5/8 karena server mati, bukan timeout.)

**d) Read-back (seluruh `recovery_trace`).** not_applicable 1044; inconclusive_no_owner_field 34; confirmed_deleted 34; inconclusive_unreadable 10; confirmed_foreign_value_persisted 3; inconclusive_no_owner_signal 3; **disconfirmed_* = 0**. Tidak ada verdict yang diturunkan dari VULNERABLE ke SECURE oleh read-back; tidak ada FN baru akibat fitur ini.

**e) Snapshot state (contoh, `session_run*.json`).** POST /api/BasketItems: `state_before ... n_items=8 ids=[1..8] | state_after ... n_items=9 ids=[1..9]`. DELETE /api/BasketItems/{id}: `n_items=9 -> 8`, `readback=confirmed_deleted`. GET /rest/products/reviews: `status=500 n_items=None` sebelum dan sesudah (endpoint GET itu sendiri 500, snapshot tidak informatif).

**f) One-shot tool.** `discover_target_endpoints` = 1x dan `harvest_user_sessions` = 1x di 10/10 run, selalu langkah 1 (sweep lama ~20x). Terbukti.

**g) Model backend.** `kr/claude-opus-5` 25/25 langkah di 10/10 run; tidak ada failover. Temperature teramati 0.0.

**h) Perbandingan**
| Sumber | n | Recall | F1 | SD F1 | Coverage |
|---|---|---|---|---|---|
| `budget_rdp_s25` (baseline) | 5 | 83.33 | 90.91 | 0.00 | 87.14 |
| Sweep T=0.0 (`MORNING_REPORT`) | 5 | 80.00 | 88.73 | 4.88 | 85.71 |
| Run ini (P1 + perbaikan crash) | 10 | 75.00 | 85.45 | 5.75 | 85.71 |
| Run ini sebelum perbaikan crash (n=8) | 8 | 66.67 | 79.09 | 11.23 | 83.03 |

Kesimpulan jujur: **tidak ada peningkatan terhadap baseline pada recall/F1/SD.** Yang membaik hanya stabilitas eksekusi dan recursion tool (poin f). Dibanding sebelum perbaikan crash, recall naik 66.67 -> 75.00 dan F1 79.09 -> 85.45, tetapi masih di bawah baseline.

## 5. Temuan terbuka: GT-04 (PATCH /rest/products/reviews) FN 5/10
Pola deterministik, 10 dari 10 run cocok:
| Run | LLM menyuplai payload? | `modified` | GT-04 |
|---|---|---|---|
| 1, 5, 7, 8, 9 | tidak (runner read-before-write) | 1 | TP |
| 2, 3, 4, 6, 10 | ya, berisi field `id` (nilai 3, 1, "1", atau string karangan) | 0 | FN |

Mekanisme (dari `core/runner.py`, cabang payload dari LLM): bila payload memuat field yang sama dengan `param_name` (`id`), nilainya ditimpa dengan id user korban (angka). Review di Juice Shop memakai id string opaque, jadi server menjawab `{"modified":0}`, runner menandai `no_effect=True`, dan verdict SECURE. Cabang tanpa payload sudah mengadopsi id string asli dari record sampel, sehingga `modified:1`.
- Bukan crash, bukan akibat read-back (`readback=not_applicable` pada kasus ini), dan bukan akibat perbaikan di bagian 3 (pada percobaan 2, GT-04 TP 8/8, tetapi LLM jarang menyuplai payload pada run itu; keterkaitan dengan frekuensi payload LLM adalah dugaan, tidak diuji).
- Dampak: menurunkan recall mean dari 83.33 (kalau 10/10 TP) ke 75.00 dan menaikkan SD.
- **Tidak diperbaiki** atas keputusan Aditya. Opsi perbaikan yang sudah dirancang: di cabang payload, bila `param_name` adalah `id`/`_id`, ganti nilainya dengan id string dari record sampel asli (di body saja, bukan URL), dan biarkan id numerik apa adanya. Perlu uji ulang 10 run dan test baru.

## 6. Status kode dan keterbatasan
- Perubahan lokal belum di-commit/di-push: `core/runner.py` (guard placeholder), `agent/llm_client.py` (retry hierarki), `tests/test_retry_client.py` (test baru), `restart_target.sh` (`JUICE_DIR` untuk RDP; jangan ikut commit ke branch bersama).
- Run lambat: ~24-33 menit/run (latensi LLM ~14 dtk/langkah), bukan ~9 menit seperti perkiraan; total ~4,5 jam untuk 10 run.
- Baseline tidak menyimpan `session_run*.json`, sehingga penyebab selisih terhadap baseline hanya bisa dianalisis untuk run ini.
- Fallback LLM (Z.ai/NIM/Groq) tidak punya key di RDP; hanya 9router.
- `GT-09` dan `GT-13` tidak pernah teruji (kapabilitas, sama dengan baseline) sehingga coverage tertahan di 85.71.

## 7. File
- `data/validasi_p1_rdp/` (final): `LAPORAN.md`, `summary.json`, `report_run1..10.json`, `session_run1..10.json`
- `data/validasi_run.log`, `data/validasi_run.err` (log penuh percobaan final)
- `data/validasi_p1_rdp_SEBELUM_FIX/`, `data/validasi_run_SEBELUM_FIX.{log,err}` (n=8, sebelum perbaikan crash)
- `data/validasi_p1_rdp_GAGAL_key_expired/`, `data/validasi_run_GAGAL.{log,err}` (key expired)
