# Rencana Perbaikan (Iterasi Berikutnya) — Menanggapi Masukan Pak Pebri

> Dilampirkan bersama balasan. Menunjukkan bahwa masukan Pak Pebri **tidak hanya diakui,
> tetapi akan diperbaiki** — dengan ruang lingkup yang realistis terhadap tenggat.

## Prioritas 1 — Perkuat set negatif access-control (menjawab "7 daun 1 uang asli")
**Masalah:** 7 dari 8 endpoint negatif adalah publik/anonim (trivial); hanya GT-10 yang
merupakan negatif access-control sejati. Akibatnya Precision/Specificity 100% tidak bermakna.

**Rencana:**
1. Identifikasi & verifikasi empiris **3–5 endpoint Juice Shop yang akses lintas-user /
   vertikalnya BENAR ditolak** (HTTP 401/403) — mis. data pribadi terlindungi (kartu
   pembayaran, alamat, pesanan user lain yang memang dijaga).
2. Tambahkan sebagai **negatif sejati** ke ground truth (dengan bukti verifikasi).
3. Jalankan ulang evaluasi.

**Hasil yang diharapkan:** Specificity benar-benar menguji "tidak teriak serigala" pada
kasus yang menantang — angka jadi bermakna, bukan trivial.

## Prioritas 2 — Isolasi state (menjawab "kontaminasi state")
**Masalah:** probe destruktif (DELETE/PATCH/POST) mengubah state yang dibutuhkan probe
berikutnya dalam satu run → deteksi tidak stabil (mis. review 100% vs ~40%).

**Rencana:**
1. Ubah harness agar target di-**reset sebelum tiap tes endpoint destruktif** (atau jalankan
   semua tes non-destruktif lebih dulu, destruktif terakhir).
2. Jalankan ulang; bandingkan keandalan deteksi sebelum vs sesudah isolasi.

**Hasil yang diharapkan:** deteksi menjadi **andal & reproducible** — mengubah temuan
"manajemen state = ancaman validitas" dari sekadar diakui menjadi **diperbaiki & dibuktikan**.
Ini sekaligus memperkuat kontribusi metodologis skripsi.

## Dicatat sebagai lanjutan (bukan janji ronde ini)
- **Captcha handling** agar GT-03 (Forged Feedback) dapat diuji penuh.
- **Uji memorisasi** pada target yang pasti bukan data latih (bukan Juice Shop).

## Urutan & ekspektasi
Prioritas 1 & 2 dikerjakan lebih dulu karena paling berdampak pada kredibilitas hasil inti.
Keduanya berupa perubahan harness/benchmark + satu putaran run — bukan penulisan ulang engine.
Captcha & memorisasi menyusul bila waktu memungkinkan, dan tetap dilaporkan jujur sebagai
batas lingkup bila tidak sempat.
