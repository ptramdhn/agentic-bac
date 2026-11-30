# Balasan ke Pak Pebri — Ronde Temperature & State

> Status: draft final, semua angka diverifikasi dari data run (lihat repo `ptramdhn/agentic-bac`).
> Catatan: dokumen ini **mengoreksi** sebagian klaim di draft balasan sebelumnya
> (khususnya "T=0.2 terbaik", "efek temperature nyata", "budget 25 lebih andal",
> dan "variansi antar-sesi terkuantifikasi via SD"). Semua koreksi dijelaskan di bawah.

---

## BAGIAN A — Balasan pesan "soal temperatur"

### A1. Run kolaps (exec_order 1): salah suhu atau awal sesi? → **Awal sesi**

Log run T=1.0 yang kolaps (exec_order 1) menunjukkan agent **nyangkut di loop pengintaian**:
dari 25 langkah → **20× `harvest_user_sessions` + 10× `discover_target_endpoints`**, hanya
**4× benar-benar menguji IDOR**. Coverage anjlok ke 28,57% karena mayoritas endpoint tak
pernah tersentuh.

Pemisah bukti (seluruh run T=1.0, urut exec_order):

| Run T=1.0 | exec_order | TP |
|---|---|---|
| run4 | **1 (pertama sesi)** | **1 (kolaps)** |
| run3 | 3 | 5 |
| run1 | 7 | 5 |
| run5 | 14 | 5 |
| run2 | 18 | 5 |

**Hanya run pertama sesi yang kolaps; 4 run T=1.0 lain sempurna.** Jadi kolaps = efek
**posisi run-pertama** (mekanisme: loop recon), **bukan** temperature.

### A2. Endpoint mana loss di tiap run anomali, dan kenapa

| Run | Endpoint loss | Sebab (dari log) |
|---|---|---|
| T=0.5 run1 (exec5) | POST /api/BasketItems | probe tunggal → HTTP 500 (error server, inconclusive), tak diulang |
| | PATCH /rest/products/reviews | kontaminasi state (record korban "no record affected") |
| T=0.7 run5 (exec15) | POST /api/BasketItems | HTTP 500 sama |
| | PATCH /rest/products/reviews | kontaminasi state sama |
| T=0.0 run2 (exec25) | GET /api/Users (list) | diuji tapi tak terkonfirmasi run itu (variasi reasoning) |
| (semua) | POST /api/Feedbacks | gap kapabilitas (konsisten di semua) |

Tiap loss punya **sebab konkret** — error server transien, kontaminasi state, variasi
reasoning, gap kapabilitas. **Tidak ada yang disebabkan temperature.** "Sifat alami AI"
saya tarik sebagai penjelasan — diganti mekanisme spesifik per-run di atas.

### A3. Bisakah bilang "T=0.2 juara"? → **Tidak. Klaim ditarik.**

Bapak benar: beda antar-suhu cuma **satu run**, dan tiap run jelek punya sebab mekanis yang
tidak berkaitan dengan suhu. Jadi "Temperature terbaik T=0.2" di MORNING_REPORT adalah
**overclaim**. Akan saya ganti menjadi deskripsi netral ("suhu dengan sampel paling sedikit
terkena gangguan"), bukan "terbaik".

### A4. Status klaim "efek temperature nyata" (26 Nov) → **DITARIK**

Setelah de-confound **dan** membedah tiap anomali: **tidak ada bukti efek temperature yang
dapat dibuktikan di rentang 0.0–1.0.** Yang dulu tampak seperti "efek suhu" adalah kumpulan
kegagalan single-run yang sebab-sebabnya lain, kebetulan dikelompokkan per suhu.

---

## BAGIAN B — Balasan pesan "soal state dan bajet"

### B1. Bukti log (bukan sekadar angka 5 lawan 5)

Potongan log, request IDENTIK (PATCH /rest/products/reviews, user_a → user_b, id=3),
HTTP 200 di kedua kasus, tapi hasil berbeda:

```
RUN TP  (record korban masih ada):
  PATCH /rest/products/reviews  id=3  -> VULNERABLE (HTTP 200)
  runner: "VULNERABILITY CONFIRMED: user_a successfully executed state mutation (PATCH)
           targeting victim user_b (HTTP 200)."

RUN FN  (record korban sudah hilang):
  PATCH /rest/products/reviews  id=3  -> SECURE (HTTP 200)
  runner: "HTTP 200 but the server reported NO RECORD was affected — the targeted object
           does not exist or is not writable by this user."
```

### B2. GT-04 vulnerable=true — pantaskah disebut "SECURE"? → **Tidak. Saya salah.**

Bapak benar. GT-04 **memang rentan**. Ketika tool membalas SECURE karena "no record
affected", itu **FALSE NEGATIVE** — kegagalan *mengamati* kerentanan karena harness merusak
prasyaratnya sendiri, **bukan** bukti endpoint itu aman. Kalimat saya sebelumnya ("benar
dinilai SECURE") **saya tarik**: yang benar, itu kesalahan pengukuran, bukan properti
keamanan.

### B3. Solusinya "budget kecil" atau mengendalikan KEADAAN (state)? → **State.**

Bapak benar. Mengecilkan budget hanya menutupi gejala. Akar masalahnya **state**. Perbaikan
yang benar: **isolasi state** — reset target sebelum tiap probe destruktif / per-endpoint
(atau snapshot-restore, atau urutkan tes non-destruktif dulu). Klaim saya "budget 25 lebih
andal" **saya tarik** sebagai solusi; itu gejala, bukan perbaikan.

### B4. Agent berhenti karena selesai atau di-stop? → **Di-stop (mentok ceiling).**

Benar. Budget-40 field `steps` = **40, 32, 40, 40, 40** → **4 dari 5 mentok batas.** Agent
hampir selalu menghabiskan budget → **di-potong di ceiling, bukan selesai sendiri.** Maka
klaim "budget 25 sudah cukup" tidak terdukung; agent akan memakai lebih kalau diberi lebih.

### B5. Apa yang berubah 26→27 Nov? → **Mekanisme restart (yang rusak jadi berfungsi)**

Ini temuan terbesar. Perbandingan T=0.0, 25 langkah, tiga sesi:

| Sesi | restart_cmd | TP_per_run | TP=5 |
|---|---|---|---|
| sweep 26 Nov | `bash restart_target.sh` **(RUSAK)** | 5,4,4,4,4 | 1/5 |
| sweep acak 27 Nov | `.\restart_target.bat` (berfungsi) | 5,5,5,5,4 | 4/5 |
| budget 25 (RDP) | `.\restart_target.bat` (berfungsi) | 5,5,5,5,5 | 5/5 |

**Penyebabnya restart yang gagal diam-diam.** Di Windows, `bash restart_target.sh`
ter-resolve ke WSL yang error → **target TIDAK pernah di-reset antar-run.** Buktinya kuat:
- Sweep 26 Nov T=0.0: **run1 (DB fresh) TP=5; run2–5 (tak ter-reset) TP=4.**
- Endpoint yang hilang di run2–5 = **DELETE /api/Feedbacks/{id}** — endpoint **destruktif**:
  run1 menghapus record-nya, restart gagal → record tetap terhapus → run2–5 tak bisa
  mengujinya → FN.

Jadi lonjakan 26→27 Nov (TP=5 dari 1/25 jadi 21/25) **bukan temperature**, melainkan
**perbaikan mekanisme reset state.**

**Soal commit hash:** saya jujur — **kode belum di bawah Git sebelum 28 Nov** (commit pertama
`cdae002`). Jadi saya **tidak bisa** memberi commit hash untuk kondisi kode 26/27 Nov, dan
**tidak bisa sepenuhnya menutup kemungkinan ada perubahan kode lain** di antaranya. Ini
keterbatasan reproducibility yang saya akui. Perubahan yang bisa saya identifikasi &
buktikan efeknya adalah mekanisme restart. Mulai 28 Nov semuanya version-controlled.

### B6. "variansi antar-sesi terkuantifikasi (mean ± SD)" → **Salah. Ditarik.**

Bapak benar: **SD mengukur variasi DI DALAM satu sesi**, bukan antar-sesi. Perbedaan
antar-sesi (26 vs 27 Nov) tidak tertangkap SD — dan sekarang terbukti itu **confound
manajemen state** (restart rusak), bukan stokastisitas yang terkuantifikasi. Klaim itu
saya tarik.

---

## KESIMPULAN JUJUR (gabungan)

Variabel dominan yang **tidak terkontrol** di seluruh eksperimen saya adalah **MANAJEMEN
STATE**, bukan temperature:
- **Antar-run:** restart rusak (26 Nov) → kontaminasi lintas-run → kinerja anjlok; setelah
  restart berfungsi (27 Nov+) → kinerja melonjak.
- **Dalam satu run:** probe destruktif mengubah state untuk probe berikutnya.
- **Temperature:** tidak menunjukkan efek yang dapat dibuktikan.

Perbaikan yang benar = **kontrol state yang ketat** (reset per-probe/per-endpoint), bukan
menyetel budget. Ini justru menjadi **kontribusi metodologis** skripsi: *manajemen state
adalah ancaman validitas utama pada pengujian keamanan agentic yang bersifat destruktif.*
