# Balasan ke Pak Pebri — Ronde Engine, Memorisasi & Pola GT-02/GT-03

> Perbaikan kode sudah diterapkan (tanpa run ulang): banner diperbaiki, flag mati
> `scan_mode` dihapus, auto-match `localhost:3000` digeneralisasi. 30 test tetap lolos.

---

### Pembuka
> Pak, terima kasih — audit kode ini yang paling tajam dan Bapak benar di titik-titik
> penting. Saya tidak membela diri; berikut jawaban per poin apa adanya.

---

### 1️⃣ Memorisasi ≠ kebocoran kunci jawaban — **argumen saya dulu cacat**
Benar: `main.py` membaca kunci jawaban **setelah** audit → itu hanya menutup **data
leakage**. Yang Bapak tanyakan adalah **isi kepala model** (hafalan dari data latih) — itu
ancaman berbeda. Dan logika saya "gagal di GT-03 berarti tidak hafal" memang **non-sequitur**
("saya tidak menyontek karena ada satu soal yang salah"). **Saya tarik argumen itu.**
**Memorisasi tetap tidak terbantahkan** dan saya catat sebagai **limitasi terbuka** — untuk
membantahnya butuh target yang pasti tidak ada di data latih (bukan Juice Shop).

### 2️⃣ GT-02 rumit selalu ketemu, GT-03 sederhana nol — **sebabnya runner, bukan kerumitan**
Dari kode + log:
- **GT-02 (Manipulate Basket) sukses karena runner punya handler HPP deterministik**
  (`core/body_synth.py::hpp_json` + fallback duplicate-key di `core/runner.py`). Saat write
  ditolak pada field ownership, runner **otomatis** retry dengan kunci ganda. Ini **bukan**
  penalaran LLM — ini teknik yang saya implementasikan di runner.
- **GT-03 (Forged Feedback) gagal karena runner tidak bisa menyusun body yang valid:** probe
  POST /api/Feedbacks → **HTTP 500** → INCONCLUSIVE (terbukti di session log). Endpoint ini
  butuh field/alur spesifik (indikasi: captcha) yang read-before-write generik tak hasilkan.

**Maka benar:** yang menentukan sukses **bukan tingkat kerumitan**, melainkan **apakah runner
punya teknik untuk pola itu**. Deteksi sistem **banyak digerakkan runner deterministik**,
bukan penalaran terbuka LLM (LLM memilih endpoint/metode; runner menyusun & menilai eksploit).
**Saya tidak bisa membuktikan handler HPP dibuat sebelum kunci jawaban** — kode belum di
bawah Git sebelum 28 Nov. Vocabulary ownership (`basket, cart, order, feedback, review…`)
memang generik, tetapi **jelas dikurasi dengan pengetahuan target**.

### 3️⃣ "Nggak bisa" di GT-03 itu yang mana → **nggak bisa MENYUSUN**
Bukan "tidak sampai" (endpoint terjangkau) dan bukan "tidak mengenali" (tidak pernah ada
respons sukses untuk dinilai). Agent **sampai** ke endpoint, tapi **body-nya ditolak server
(HTTP 500)** → runner tidak bisa membangun request valid.

### 4️⃣ GT-03 vs GT-05 (dua-duanya terbuka untuk semua)
Aturan pembeda **bukan** "terbuka untuk semua", melainkan **apakah ada batas lintas-user yang
dilanggar**:
- **GT-03** = menulis/memalsukan data **atas nama user lain** (melanggar kepemilikan/identitas) → rentan.
- **GT-05** = membaca **data publik** tanpa pemilik/korban → aman.
Aturan ini ada di **definisi BAC pada prompt agent** + logika "leaked indicator" di runner —
agent memakai **definisi umum** access-control, bukan aturan khusus Juice Shop. Jujurnya:
GT-03 toh **tidak** terdeteksi, jadi sistem **belum benar-benar mendemonstrasikan** pembedaan
ini pada GT-03.

### 5️⃣ Sisa kode spesifik-target — **semua benar, dan sudah saya tangani**
| Lokasi | Temuan | Tindakan |
|---|---|---|
| `scan_mode="benchmark"` | **flag mati** — di-set tapi tak pernah dibaca engine | **DIHAPUS** dari config & conftest (30 test tetap lolos) |
| `main.py` banner | tertulis "Groq Qwen/GLM/NVIDIA" padahal jalan opus via 9router | **DIPERBAIKI** → "9router gateway (god-auto → Claude Opus) | fallback opsional: …" |
| `main.py` auto-match `localhost:3000` | asumsi Juice Shop ter-hardcode di pemilihan GT | **DIGENERALISASI** → cocok hanya jika base_url GT = target |
| `config.py` default import = Juice | kenyamanan unit test | diakui sebagai scaffolding (bukan logika deteksi) |
| `main.py` preset auto-detect port 3000 | kenyamanan saat `--preset` kosong | diakui; pemilihan kredensial, bukan deteksi |

---

## Bottom line jujur
1. **Deteksi lebih banyak digerakkan runner deterministik** daripada "penalaran agentic":
   GT-02 sukses karena handler HPP; GT-03 gagal karena tak ada penyusun body valid.
2. **Memorisasi (hafalan data latih) tidak terbantahkan** → limitasi terbuka.
3. **Sisa kode spesifik-target & banner salah** sudah dibersihkan/dikoreksi; sisanya (default
   import, preset auto-detect) diakui sebagai scaffolding, bukan logika deteksi.
