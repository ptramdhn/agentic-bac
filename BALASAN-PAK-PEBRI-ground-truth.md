# Balasan ke Pak Pebri — Ronde Ground Truth

> Status: draft. Perbaikan sudah diterapkan ke `data/ground_truth.json` (field baru
> `excluded_challenges` + `known_limitations`, komentar sistem dihapus dari GT-05).

---

### Pembuka
> Pak, terima kasih — ini kritik paling penting dan Bapak benar di beberapa titik. Saya
> sudah mengaudit `ground_truth.json` langsung dan **memperbaiki dokumentasinya**. Berikut
> jawaban per poin.

---

### 1️⃣ Set negatif didominasi endpoint trivial — **saya terima**

Dari 8 endpoint "aman": **7 adalah publik/anonymous** (GT-05, 08, 09, 11, 12, 13, 14) —
tak ada batas akses untuk dilanggar. **Hanya GT-10** (user_a vs user_b, akses Denied) yang
merupakan **negatif access-control sejati**. Ditambah GT-09 & GT-13 sering tidak terjangkau
dalam 25 langkah.

Analogi Bapak tepat: mengklasifikasi endpoint publik sebagai "bukan IDOR" itu trivial. Maka
**Precision/Specificity 100% memang bertumpu pada basis negatif bermakna yang kecil** dan
tidak boleh dibaca sebagai bukti ketahanan yang kuat. Ini sudah saya catat sebagai
**keterbatasan** di `known_limitations` ground truth. Perbaikan sebenarnya (menambah negatif
access-control sejati) saya tetapkan sebagai pekerjaan lanjutan.

---

### 2️⃣ GT-05: reklasifikasi + komentar sistem di kunci jawaban

- **Komentar sistem SUDAH SAYA HAPUS.** Bapak benar — kalimat "Sistem tidak menandainya
  rentan = benar" tidak boleh ada di kunci jawaban (ground truth harus independen dari sistem
  yang dinilai). Sudah dihapus dari `ground_truth.json`.
- **Soal reklasifikasinya:** secara teknis tetap benar dan **dapat diverifikasi independen
  dari tool saya** — `/rest/admin/application-configuration` publik by design di Juice Shop
  (tidak ada guard auth di `server.js`, HTTP 200 tanpa token). GT-05 juga bukan tantangan
  Score Board (`challenge_name: null`) — ini kontrol yang saya tambahkan sendiri lalu
  dikoreksi. Deskripsinya sekarang menyatakan klasifikasi diturunkan dari source code.
- **Jujur:** saya tidak bisa membuktikan 100% urutan waktunya (sebelum/sesudah melihat
  output tool). Karena itu saya turunkan ulang klasifikasinya **murni dari source** dan
  membuang semua referensi ke perilaku sistem. Kalau Bapak menghendaki, GT-05 bisa saya
  keluarkan sepenuhnya dari benchmark agar tidak ada keraguan.

---

### 3️⃣ Daftar lengkap tantangan kategori "Broken Access Control" (dari `challenges.yml` resmi)

Kategori ini berisi **12 tantangan**. Status di benchmark saya:

| Tantangan | Status |
|---|---|
| View Basket | ✅ GT-01 |
| Manipulate Basket | ✅ GT-02 |
| Forged Feedback | ✅ GT-03 |
| Forged Review | ✅ GT-04 |
| Admin Section | ✅ GT-06 |
| Five-Star Feedback | ✅ GT-07 |
| AI Debugging | ❌ kontrol akses client-side (cookie) |
| CSRF | ❌ butuh browser korban lintas-origin, bukan IDOR server-side |
| SSRF | ❌ kelas serangan lain (server-side request forgery) |
| Web3 Sandbox | ❌ smart-contract/blockchain, bukan IDOR HTTP |
| Easter Egg | ❌ penemuan file tersembunyi, bukan akses objek user lain |
| **Product Tampering** | ⚠️ **potensi celah yang saya akui** — mengedit produk (write-BAC) arguably sesuai fokus |

**Bapak benar:** dokumentasi lama hanya menyebut 1 pengecualian (AI Debugging), padahal 6
dikecualikan. Scope saya sebenarnya **lebih sempit** — hanya IDOR/BOLA & BFLA berbasis HTTP
server-side — itu pilihan sah tapi **tidak saya dokumentasikan jujur per-item**. Sekarang
**keenam pengecualian beserta alasannya sudah tercatat** di field `excluded_challenges`.
Dan **Product Tampering saya akui sebagai potensi celah** yang pantas dipertimbangkan masuk
di iterasi berikutnya.

---

### Penutup
> Ringkasnya: (1) basis negatif memang lemah — saya catat sebagai keterbatasan; (2) komentar
> sistem di kunci jawaban sudah saya hapus, GT-05 diturunkan ulang dari source; (3) daftar
> lengkap 12 tantangan + alasan 6 pengecualian sudah saya dokumentasikan, termasuk mengakui
> Product Tampering sebagai potensi celah. Semua perubahan ada di `ground_truth.json` dan bisa
> Bapak audit di repo.
