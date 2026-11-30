# Posisi Inti Skripsi (Revisi) — Agentic BAC Tester

> Dokumen fondasi. Disusun agar seluruh klaim skripsi konsisten dengan hasil audit
> (ronde temperature, state, ground truth, engine) — bukan ditambal per-pesan.
> Tanggal: 2026-11-30.

---

## 1. Apa sistem ini SEBENARNYA
Sistem ini **hibrida**, bukan "penalaran agentic murni":
- **Agent LLM** = *orkestrator*: memilih endpoint, metode, urutan probe, dan memutuskan
  langkah berikutnya (ReAct).
- **Runner deterministik (Python)** = *mesin eksploit*: menyusun & menilai serangan —
  read-before-write, fallback HTTP Parameter Pollution, enumerasi object-id, dan
  pengecekan indikator akses lintas-user.

Kemampuan **deteksi inti ada di runner**. LLM mengarahkan; runner yang membuktikan.

## 2. Klaim yang DIPERTAHANKAN (ada buktinya)
- Pada benchmark Juice Shop (run dengan reset state berfungsi), sistem **mendeteksi 5 dari 6**
  kerentanan IDOR/BFLA server-side secara **andal**: baca keranjang, tulis keranjang (HPP),
  forged review, daftar user admin, hapus feedback.
- **POST /api/Feedbacks = batas kapabilitas** (gagal menyusun request valid) — diakui jujur,
  bukan disembunyikan.
- **Nol false positive** pada endpoint negatif yang diuji — DENGAN catatan di poin 4.

## 3. Klaim yang DITARIK (tidak lagi diklaim)
- Temperature berpengaruh pada kinerja (rentang 0.0–1.0) — **tidak terbukti**.
- "T=0.2 suhu terbaik" — **tidak cukup bukti statistik** (beda antar-suhu hanya 1 run).
- Precision/Specificity 100% sebagai bukti **ketahanan kuat** — basis negatifnya trivial.
- Sistem **bebas dari hafalan** data latih — **tidak terbukti**.

## 4. Limitasi yang DIAKUI (ancaman validitas)
1. **Manajemen state = ancaman utama.** Probe destruktif mengontaminasi state: antar-run (jika
   reset gagal) dan antar-langkah dalam satu run. Keandalan deteksi bergantung pada kontrol state.
2. **Basis negatif lemah** — didominasi endpoint publik; hanya **GT-10** yang merupakan negatif
   access-control sejati.
3. **Scope sempit** — hanya IDOR/BFLA server-side (6 dari 12 tantangan kategori BAC).
4. **Memorisasi tidak terbantahkan** — Juice Shop benchmark terkenal; perlu target non-publik
   untuk menguji ini (pekerjaan lanjutan).
5. **Deteksi banyak digerakkan runner deterministik**, bukan LLM.
6. **Reproducibility** — kode berada di bawah Git sejak 28 Nov 2026; kondisi sebelum itu tidak
   dapat ditelusuri ke commit.

## 5. Kontribusi ilmiah yang SEBENARNYA
Bukan "detektor sempurna", melainkan:
- **(a) Arsitektur hibrida** LLM-orkestrasi + runner eksploit **generik** (read-before-write &
  HPP yang tidak meng-hardcode rute/field target).
- **(b) Temuan metodologis** (nilai utama): **manajemen state adalah ancaman validitas kritis
  dan sering terlewat** pada pengujian keamanan **agentic yang bersifat destruktif** —
  ditunjukkan empiris (reset rusak→berfungsi mengubah hasil drastis; kontaminasi antar-langkah
  pada endpoint review).
- **(c) Protokol evaluasi jujur**: de-confounding urutan (acak), pemisahan kapabilitas-vs-budget,
  dan audit integritas ground truth (kunci jawaban independen dari sistem).

## 6. Rumusan masalah yang disarankan (jujur)
Alih-alih "berapa akurasi" atau "suhu terbaik", fokuskan pada:

> **"Sejauh mana agent LLM yang dipadukan dengan runner eksploit deterministik dapat
> mendeteksi kerentanan Broken Access Control / IDOR server-side pada aplikasi web lokal,
> dan ancaman validitas apa (kontaminasi state, trivialitas benchmark, memorisasi model)
> yang mengatur evaluasi pendekatan semacam ini?"**

Pertanyaan ini **bisa dijawab jujur** dengan data yang sudah ada — dan menjadikan setiap
"penarikan klaim" di atas sebagai **temuan**, bukan kegagalan.

---

## Kenapa reframe ini LEBIH KUAT
Skripsi yang mengklaim "detektor agentic 100% akurat" **rapuh** — satu run ulang bisa
meruntuhkannya (dan sudah terbukti demikian). Skripsi yang mengklaim "sistem hibrida yang
bekerja pada lingkup tertentu, **plus** temuan tentang ancaman validitas pengujian agentic
destruktif" **tahan uji** — karena kejujuran tentang batasannya justru menjadi kontribusinya.
