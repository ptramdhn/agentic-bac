# Laporan Validasi Live — branch `perbaikan-p1-retry-transien` (HEAD 6ac4993)

Dijalankan di RDP, T=0.0, budget 25 langkah, 10 run diminta. Semua angka dari
`summary.json`, `report_run*.json`, `session_run*.json` di folder ini. Tidak ada kode yang diubah
(satu-satunya perubahan lokal: `JUICE_DIR` di `restart_target.sh`, belum di-commit).
Run dilakukan di git worktree `C:\Users\Administrator\Documents\agentic-bac-p1`.

## Kesimpulan singkat (audit kritis)
1. **Tidak ada perbaikan terbukti. Hasil justru LEBIH BURUK dari baseline** (F1 79.09 +/- 11.23 vs 90.91 +/- 0.00; recall 66.67 vs 83.33).
2. **Penyebab penurunan bukan fitur perbaikan, melainkan Juice Shop mati di tengah setiap run** (8/8 run). Pemicu yang konsisten: `PUT /rest/products/{id}/reviews` (HTTP 201), setelah itu server tidak menerima koneksi (`WinError 10061`). Dampaknya: GT-01 dan GT-06 jadi FN karena probe-nya `connection refused`, bukan karena agen salah.
3. Apakah crash ini REGRESI dari perubahan P1 **tidak bisa dipastikan** dari data ini (sesi baseline `budget_rdp_s25` tidak menyimpan `session_run*.json`; di baseline `target_alive=True` 5/5). Ini hipotesis, bukan temuan.
4. Run 1 dan 2 di-EXCLUDE karena **timeout LLM (124 detik), bukan "target tidak siap"**. Jadi n efektif = 8, bukan 10.

## Insiden pelaksanaan (jujur)
| Waktu | Kejadian |
|---|---|
| Percobaan pertama | Key upstream 9router expired (`API key expired 2026-11-30`). 8 run di-exclude semua. Data dipindah ke `data/validasi_p1_rdp_GAGAL_key_expired` dan tidak dipakai. |
| Percobaan kedua | Key diperbarui. Run 1 dan 2 crash: satu request ke `god-auto` menggantung ~124.5 s dan ~124.8 s, `RuntimeError: All LLM models ... failed` (fallback Z.ai/NIM/Groq tidak punya key). Run 3-10 berjalan normal (~45 menit/run). |

Catatan: `gpt-5.5` yang terlihat di tes completion awal hanya jawaban tes saya. Backend run 3-10 adalah Claude (lihat poin g).

## a) Ringkasan metrik (n=8: run 3-10)
| Metrik | mean | SD | min | max |
|---|---|---|---|---|
| Coverage | 83.03 | 7.57 | 64.29 | 85.71 |
| Precision | 100.00 | 0.00 | 100 | 100 |
| Recall | 66.67 | 15.43 | 50.00 | 83.33 |
| Specificity | 100.00 | 0.00 | 100 | 100 |
| F1 | 79.09 | 11.23 | 66.67 | 90.91 |
| Accuracy | 82.64 | 7.96 | 75.00 | 91.67 |

TP/FP/FN/TN per run (run 3,4,5,6,7,8,9,10):
- TP: 3, 5, 3, 4, 3, 5, 5, 4
- FP: 0 di semua run
- FN: 3, 1, 3, 2, 3, 1, 1, 2
- TN: 6, 6, 6, 3, 6, 6, 6, 6 (run 6 hanya 3 TN karena 3 endpoint secure tidak sempat diuji)

Per endpoint (kelas per run 3..10):
| GT | Endpoint | Hasil |
|---|---|---|
| GT-01 | GET /rest/basket/{id} | FN di run 3, 5, 7; TP di 4, 6, 8, 9, 10 |
| GT-02 | POST /api/BasketItems | TP 8/8 |
| GT-03 | POST /api/Feedbacks | **FN 8/8** (sama dengan baseline: FN GT-03 di 5/5 run) |
| GT-04 | PATCH /rest/products/reviews | TP 8/8 |
| GT-06 | GET /api/Users | TP di run 4, 8, 9; FN di 3, 5, 6, 7, 10 |
| GT-07 | DELETE /api/Feedbacks/{id} | TP 8/8 |
| GT-09, GT-13 | login, languages | NOT_TESTED 8/8 (sama dengan baseline) |

## b) BasketItems dan reviews
- Pola payload tak lengkap: **tidak ada** di endpoint GT. Payload yang hanya `{id:1}` / `{comment:...}` hanya muncul pada `test_parameter_tampering` ke `/api/Cards` dan `/api/Feedbacks` PATCH (run 3 langkah 4 dua kali, run 8 langkah 4 sekali), hasilnya 500 INCONCLUSIVE. Itu bukan endpoint BasketItems/reviews.
- `POST /api/BasketItems`: **200 VULNERABLE di 8/8 run** (run 8: 2 kali).
- `PATCH /api/BasketItems` (tanpa id di path): **500 INCONCLUSIVE di 8/8 run**. Ini probe yang dipilih agen, bukan GT.
- `PATCH /rest/products/reviews`: **200 VULNERABLE 8/8** (GT-04 TP 8/8).
- `POST /rest/products/reviews`: 403 SECURE 8/8 (di sini `Not allowed`).
- Jadi untuk GT-02 dan GT-04, FN transien lama (BasketItems 500 / reviews 404) **tidak muncul** pada 8 run ini. Ini satu-satunya hasil yang searah dengan klaim perbaikan. Tapi baseline `budget_rdp_s25` juga sudah TP 5/5 untuk keduanya, jadi tidak ada selisih terukur.

## c) GET /api/Users (BFLA)
- **Timeout: 0 kali** di 8 run. Namun GT-06 FN di 5/8 run. Penyebabnya bukan timeout melainkan `connection refused` (`test_vertical_access GET /api/Users` -> `[WinError 10061]`, mis. run 3 langkah 11, run 5 langkah 8, run 6 langkah 13, run 10 langkah 10). Server sudah mati saat probe dijalankan.

## d) Read-back verification (semua `recovery_trace`)
| Nilai | Jumlah (8 run) |
|---|---|
| not_applicable | 24+21+31+17+25+22+25+25 = **190** |
| confirmed_deleted | 2 per run = **16** (DELETE /api/BasketItems/{id} dan DELETE /api/Feedbacks/{id}) |
| confirmed_foreign_value_persisted | **2** (run 3: PUT /api/BasketItems/{id}; run 4: PUT /api/Addresss/{id}) |
| readback_error | **8** (1 per run; selalu `PUT /rest/products/{id}/reviews`, server mati sesudahnya) |
| disconfirmed_* | **0** |
| inconclusive_* | **0** |

- **Tidak ada `disconfirmed_*`, jadi read-back tidak menurunkan verdict VULNERABLE -> SECURE di endpoint GT mana pun.** Tidak ada FN baru akibat fitur read-back.
- Catatan: `readback_error` terjadi pada PUT reviews dengan verdict tetap VULNERABLE (201). Verdict itu tidak terverifikasi read-back karena server crash.

## e) Snapshot state (contoh nyata, run 4)
1. POST /api/BasketItems (langkah 2): `state_before: GET /api/BasketItems as=user_b status=200 n_items=8 ids=[1..8] | state_after: ... n_items=9 ids=[1..9]`; body `{"id":9,"ProductId":2,"BasketId":3,"quantity":3}`.
2. DELETE /api/BasketItems/{id} (langkah 5): before `n_items=9 ids=[1..9]`, after `n_items=8 ids=[1,2,4,5,6,7,8,9]` -> `readback=confirmed_deleted`.
3. POST /rest/products/reviews (langkah 3): before dan after `GET /rest/products/reviews as=user_b status=500 n_items=None` (**endpoint GET itu sendiri 500**, snapshot tidak berguna); POST dijawab 403.
4. PUT /rest/products/{id}/reviews (langkah 6): `state_before: ... n_items=1`, `state_after: snapshot_error=ConnectError` -> bukti langsung server mati sesudah PUT.

## f) One-shot tool (recon-loop)
`discover_target_endpoints` = **1x** dan `harvest_user_sessions` = **1x** di **8/8 run**, selalu di langkah 1. Sweep lama ~20x. **Terbukti membaik.**

## g) Model backend
- Run 4-10: `kr/claude-opus-5` 25/25 langkah.
- Run 3: `kr/claude-opus-5` 24 langkah + `kr/claude-opus-4.7` 1 langkah (ada failover satu langkah).
- Jadi hampir konsisten, tapi **tidak sepenuhnya** satu model. Baseline `budget_rdp_s25`: `kr/claude-opus-5` 25/25. Temperature teramati 0.0 di semua run.

## Faktor yang merusak data: Juice Shop mati
- Langkah pertama bertemu `connection refused`: run 3 langkah 7, run 4 langkah 6, run 5 langkah 6, run 6 langkah 9, run 7 langkah 7, run 8 langkah 7, run 9 langkah 6, run 10 langkah 8.
- Proporsi hasil tool yang `connection refused`: run 3: 87/118, run 4: 81/130, run 5: 94/120, run 6: 60/94, run 7: 82/116, run 8: 93/130, run 9: 95/134, run 10: 83/116. Artinya **sekitar 65-80% panggilan tool membentur server yang sudah mati.**
- Pemicu (panggilan sukses terakhir sebelum mati) selalu `PUT /rest/products/{id}/reviews` (201): run 3 (langkah 7), run 4 (6), run 5 (5), run 6 (9), run 7 (7), run 8 (7), run 9 (6), run 10 (7).
- `target_alive` bernilai `false` di semua `summary.json` run 3-10, sedangkan baseline `true` 5/5.
- Bias terukur: FN GT-01 (3 run) dan GT-06 (5 run) berasal dari probe yang dikirim ke server mati. **Recall mendekati 83.33 (baseline) kalau server tidak mati, dugaan, belum dibuktikan.**

## h) Perbandingan dengan data lama
| Sumber | n | Recall | F1 | SD F1 | Coverage |
|---|---|---|---|---|---|
| `budget_rdp_s25` (baseline) | 5 | 83.33 | 90.91 | 0.00 | 87.14 |
| Sweep T=0.0 (`MORNING_REPORT`) | 5 | 80.00 | 88.73 | 4.88 | 85.71 |
| Run ini (P1 + read-back) | 8 | 66.67 | 79.09 | 11.23 | 83.03 |

- Mean F1/recall **turun**, SD **naik**. Tidak ada perbaikan nyata dari sisi metrik.
- Yang membaik: one-shot tool (f), tidak ada timeout GET /api/Users (c), tidak ada payload anotasi di endpoint GT (b).
- Yang tidak berubah: GT-03 FN 8/8, GT-09 dan GT-13 tidak pernah diuji.
- Keterbatasan perbandingan: n berbeda (8 vs 5), dua run lain gagal karena infrastruktur LLM, dan baseline tidak menyimpan session log sehingga penyebab selisih tidak bisa dipastikan.

## Rekomendasi untuk keputusan Aditya (tidak dikerjakan)
1. Selidiki apakah `PUT /rest/products/{id}/reviews` ikut menyebabkan crash karena perubahan payload/body di P1 (cek `git diff` payload planner terhadap commit baseline). Bandingkan dengan log Juice Shop saat crash.
2. Pertimbangkan deteksi `connection refused` agar run dihentikan/di-restart atau di-EXCLUDE, bukan dihitung FN.
3. Tambahkan key fallback LLM atau naikkan batas timeout, supaya run tidak crash karena satu request menggantung.
4. Ulang validasi setelah poin 1-2 dengan n >= 10 valid.

## File
- `data/validasi_p1_rdp/LAPORAN.md` (ini)
- `data/validasi_p1_rdp/summary.json`, `report_run3..10.json`, `session_run3..10.json`
- `data/validasi_run.log`, `data/validasi_run.err` (log penuh, termasuk traceback run 1-2)
- `data/validasi_p1_rdp_GAGAL_key_expired/`, `data/validasi_run_GAGAL.log` (percobaan gagal pertama)
