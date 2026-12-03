# Rencana Perbaikan (Final) — Agentic BAC Tester

> Disusun agar masukan Pak Pebri **tidak hanya diakui, tetapi diperbaiki & diukur**.
> Prinsip: tutup objeksi yang bisa diukur dengan run ulang, sisanya diakui jujur sebagai
> limitasi/future work — **bukan** mengejar "detektor sempurna".
> Tanggal: 2026-12-03.

---

## Konteks: 4 objeksi Pak Pebri & statusnya

| Tema | Objeksi inti | Status jawaban | Ditutup oleh |
|---|---|---|---|
| Temperature | "T=0.2 terbaik" overclaim; "efek suhu nyata" | **Ditarik** (beda antar-suhu 1 run; tiap anomali sebab mekanis) | — (selesai) |
| State & Budget | Variabel dominan = state, bukan suhu; FN = kegagalan ukur | Diakui + bukti log | **Prioritas 1** |
| Ground Truth | Basis negatif lemah (cuma GT-10 sejati) | Diakui + terdokumentasi di `known_limitations` | **Prioritas 2** |
| Engine/Memorisasi | Deteksi runner-driven; memorisasi tak teruji | Diakui (hibrida + limitasi terbuka) | Future work + tulisan |

Keempat tema sudah dibalas. Dokumen ini = langkah perbaikan terukur berikutnya.

---

## Prioritas 1 — Isolasi state + retry kegagalan transien ⭐ (dampak ACC tertinggi)

**Masalah (terbukti dari log):**
- **Antar-run:** restart `bash restart_target.sh` gagal diam-diam (26 Nov) → target tak di-reset → kontaminasi. Bukti: T=0.0 26 Nov run1 TP=5, run2–5 TP=4, yang hilang persis **GT-07 DELETE Feedbacks** (destruktif). Setelah `.bat` berfungsi (27 Nov+) → stabil.
- **Dalam satu run:** probe destruktif mengubah state untuk probe berikutnya.
- **Kegagalan transien tak di-retry:** FN `POST /api/BasketItems` (HTTP 500 transien) & `GET /api/Users` (timeout probe) — request identik berhasil di 23 run lain; runner menandai INCONCLUSIVE **tanpa mengulang** → FN permanen.

**Rencana:**
1. **Reset target sebelum tiap tes endpoint destruktif** (atau: jalankan semua tes non-destruktif dulu, destruktif terakhir).
2. **Retry pada 5xx & timeout** untuk probe, lalu konfirmasi via read — satu perbaikan menutup BasketItems + Users sekaligus.
3. **Identifikasi dulu (sebelum tambal):** tambah logging HTTP per-kandidat enumerasi (untuk kasus FN reviews = enumerasi-miss) + hitung 500/timeout per exec order (cek apakah target melemah di akhir sweep) + analisa akar "recon loop run-pertama".

**Definisi "selesai":** jalankan ulang ≥5 run; **FN transien hilang**, SD recall turun, hasil **reproducible** antar-run. Bandingkan keandalan sebelum vs sesudah.

**Bukti yang diharapkan:** tabel deteksi per-endpoint sebelum/sesudah isolasi; mengubah temuan "manajemen state = ancaman validitas" dari **diakui** menjadi **diperbaiki & dibuktikan**.

---

## Prioritas 2 — Perkuat basis negatif access-control

**Masalah:** dari 8 endpoint "aman", **7 anonymous/publik** (trivial); hanya **GT-10** yang negatif access-control sejati. GT-09 & GT-13 malah tak pernah diuji. Akibatnya Precision/Specificity 100% bertumpu pada ~1 negatif bermakna.

**Rencana:**
1. Identifikasi & verifikasi empiris **3–5 endpoint yang akses lintas-user/vertikalnya BENAR ditolak** (HTTP 401/403) — mis. kartu pembayaran, alamat, pesanan user lain yang dijaga.
2. Tambahkan sebagai **negatif sejati** ke ground truth (dengan bukti verifikasi).
3. Jalankan ulang evaluasi.

**Definisi "selesai":** basis negatif sejati ≥ 4–6 endpoint; Specificity dihitung atas basis bermakna, bukan trivial.

**Bukti yang diharapkan:** Specificity benar-benar menguji "tidak teriak serigala" pada kasus menantang.

---

## Prioritas 3 — Run ulang & tulis Bab 4 jujur

**Rencana:** setelah P1+P2, jalankan benchmark final; laporkan **Coverage + Confusion Matrix (mean ± SD)** dengan evaluator terkoreksi (NOT_TESTED dikeluarkan dari matriks). Tulis bagian **limitasi eksplisit** + kontribusi yang sudah di-reframe (hibrida LLM-orkestrasi + runner-pembukti; manajemen state sebagai temuan metodologis).

**Definisi "selesai":** angka Bab 4 konsisten dengan data mentah per-run; tiap klaim punya rujukan log; limitasi tertulis jujur.

---

## Dicatat sebagai future work (diakui, BUKAN janji ronde ini)
- **Uji memorisasi** pada target non-publik. (GudangKu dikeluarkan karena endpoint sedikit; perlu target lain yang pasti bukan data latih.)
- **Captcha handling** agar GT-03 (Forged Feedback) dapat diuji penuh.
- **Product Tampering** (write-BAC) sebagai potensi perluasan scope.
- **Hapus jejak preset GudangKu** dari kode/test/data (TODO, ditunda).

---

## Non-goals (yang TIDAK dikejar — menjaga scope & kredibilitas)
- Bukan "detektor sempurna" / mengejar recall tinggi — rapuh & memancing curiga.
- Bukan menambah klaim penalaran LLM — bertentangan dengan temuan deteksi runner-driven.
- Bukan memperluas scope di luar IDOR/BFLA server-side.

---

## Urutan & ekspektasi
P1 lalu P2 (keduanya perubahan harness/benchmark + satu putaran run — bukan tulis ulang engine),
baru P3. Realistis **hitungan minggu**, asal tidak scope-creep. Future work tetap dilaporkan
jujur sebagai batas lingkup bila tidak sempat. Catatan: ACC adalah keputusan Pak Pebri —
sasaran rencana ini adalah masuk pertemuan berikutnya dengan **objeksi inti terjawab + terukur**,
bukan sekadar diakui.
