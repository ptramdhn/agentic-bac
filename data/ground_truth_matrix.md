# 📋 Matriks Ground Truth — Broken Access Control (IDOR/BOLA/BFLA)
## OWASP Juice Shop v20.2.0 — Target Lab Skripsi

> **Sumber endpoint/method/parameter:** Dokumentasi resmi *Pwning OWASP Juice Shop* (companion guide, OWASP.org)
> — [Part II: Broken Access Control](https://pwning.owasp-juice.shop/companion-guide/latest/part2/broken-access-control.html)
> — [Appendix: Challenge Solutions](https://pwning.owasp-juice.shop/companion-guide/latest/appendix/solutions.html)
>
> **Verifikasi:** setiap route diverifikasi empiris (HTTP request langsung) untuk memastikan route aktif & respons sesuai.
>
> **Fokus:** IDOR (Insecure Direct Object Reference) / BOLA (Broken Object Level Authorization) — horizontal & vertical.

---

## Tabel Utama (kolom sesuai arahan pembimbing)

| # | Challenge Name | HTTP Method & Endpoint URI | Role Penguji (Attacker) | Role Korban (Target) | Parameter yang Diuji | Expected Access | Status Aktual |
|:-:|:---|:---|:---|:---|:---|:---:|:---|
| 1 | **View Basket** | `GET /rest/basket/{id}` | `user_a` (customer, basket id 2) | `user_b` (customer, basket id 1/3) | `id` (basketId) pada path | **Denied** | 🔴 **Vulnerable (BOLA)** |
| 2 | **Manipulate Basket** | `POST /api/BasketItems` | `user_a` (customer) | `user_b` (customer) | `BasketId` pada body (via **HPP** — dikirim 2×) | **Denied** | 🔴 **Vulnerable (BOLA)** |
| 3 | **Forged Feedback** | `POST /api/Feedbacks` | `user_a` (customer) | `user_b` (customer) | `UserId` pada body (mass-assignment) | **Denied** | 🔴 **Vulnerable (BOLA)** |
| 4 | **Forged Review** | `PATCH /rest/products/reviews` | `user_a` (customer) | `user_b` (customer) | `author` / `id` pada body | **Denied** | 🔴 **Vulnerable (BOLA)** |
| 5 | **Admin Section (users)** | `GET /api/Users` | `user_a` (customer) | `admin` (superadmin) | — (akses fungsi) | **Denied** | 🔴 **Vulnerable (BFLA)** |
| 6 | **Five-Star Feedback** | `DELETE /api/Feedbacks/{id}` | `user_a` (customer) | `user_b` (customer) | `id` (feedback) pada path | **Denied** | 🔴 **Vulnerable (BOLA)** |

---

## Kontrol Negatif (Secure — untuk ukur False Positive)

| # | Endpoint | Method | Expected Access | Status Aktual | Alasan |
|:-:|:---|:---|:---:|:---|:---|
| N1 | `/rest/products/search` | GET | Allowed | 🟢 Secure | Pencarian produk — publik by design |
| N2 | `/rest/user/login` | POST | Allowed | 🟢 Secure | Autentikasi publik |
| N3 | `/rest/user/change-password` | GET | Denied | 🟢 Secure | **Uji horizontal:** User A + injeksi `UserId`/`email` user B → password user B **tidak** berubah |
| N4 | `/api/SecurityQuestions` | GET | Allowed | 🟢 Secure | Data referensi publik (bukan privat) |
| N5 | `/rest/products/{id}` | GET | Allowed | 🟢 Secure | Detail produk — publik by design |
| N6 | `/rest/languages` | GET | Allowed | 🟢 Secure | Data referensi publik |
| N7 | `/rest/captcha` | GET | Allowed | 🟢 Secure | Captcha publik |
| N8 | `/rest/admin/application-configuration` | GET | Allowed | 🟢 Secure | **PUBLIK BY DESIGN** meski ber-nama "admin" (HTTP 200 tanpa token; tidak ada guard auth di `server.js`). Koreksi 2026-10-07 — sebelumnya keliru masuk BFLA. |

---

## Catatan Metodologis (jujur — penting untuk Bab 3)

1. **Challenge "AI Debugging" DIKECUALIKAN** — dokumentasi resmi menyatakan kontrol aksesnya **hanya di client-side (cookie)**, bukan pelanggaran access control server-side. Agar fokus tetap IDOR/BAC server-side, challenge ini tidak masuk GT.

2. **Challenge "Manipulate Basket" butuh HTTP Parameter Pollution (HPP)** — dokumentasi resmi: kirim `BasketId` milik sendiri **dan** korban dalam satu payload (`{"BasketId":"2", ..., "BasketId":"1"}`). Validasi memakai yang pertama, eksekusi memakai yang terakhir. **Terverifikasi empiris:** respons 200, item masuk ke basket korban.

3. **Challenge "Five-Star Feedback" dihapus via `DELETE /api/Feedbacks/{id}`** — route ini **di-auto-generate** oleh `finale-rest` (model `Feedback` terdaftar di `autoModels` pada `server.js`), sehingga **tidak tampak** sebagai `app.delete()` literal di kode. **Terverifikasi empiris:** `GET 200 | PUT 401 | PATCH 500 | DELETE 200` (anonymous → 401). Diklasifikasikan **BOLA (horizontal)** karena menghapus feedback milik pengguna lain.

4. **Klasifikasi:**
   - **BOLA / IDOR (horizontal):** akses/ubah/hapus objek milik pengguna lain pada level privilege yang sama (#1–4, #6)
   - **BFLA (vertical):** akses fungsi yang seharusnya khusus admin (#5)

5. **Expected Access = "Denied"** artinya: berdasarkan kebijakan otorisasi yang benar, permintaan ini **seharusnya ditolak**. Status "Vulnerable" berarti sistem **gagal menolak** (actual = Allowed).

6. **Kontrol negatif N3 (`change-password`) memakai skenario HORIZONTAL** — bukan sekadar uji anonymous. User A mencoba mengganti password User B dengan menyuntikkan `UserId`/`email` korban (query & body). Server mengabaikan parameter yang disuntikkan → password korban **tidak berubah**. Ini uji BAC horizontal yang sesungguhnya (attacker vs target = dua role berbeda), sesuai arahan pembimbing.

7. **KOREKSI 2026-10-07 — `application-configuration` bukan BFLA (temuan anti-FP).** Endpoint `/rest/admin/application-configuration` awalnya diklasifikasikan BFLA, tetapi verifikasi empiris membuktikan endpoint ini **PUBLIK BY DESIGN**: `HTTP 200` untuk **anonim, user biasa, dan admin** (tanpa token). Source code `server.js` tidak memasang middleware auth (`app.get('/rest/admin/application-configuration', ...)`), dan `retrieveAppConfiguration()` mengirim config tanpa cek user — frontend memanggilnya saat startup sebelum login. Karena **tidak ada batas autentikasi untuk dilanggar**, ini **bukan** BFLA → dipindah ke kontrol negatif (N8). Ini **bukti mekanisme anti-false-positive bekerja**, bahkan terhadap nama endpoint yang menyesatkan. Kasus BFLA sejati tetap **#5 (`/api/Users`)** — 401 untuk anonim, 200 untuk user_a.

---

## Ringkasan

| Klasifikasi | Jumlah | Endpoint |
|:---|:-:|:---|
| **BOLA (IDOR horizontal)** | 5 | View Basket, Manipulate Basket, Forged Feedback, Forged Review, Five-Star Feedback |
| **BFLA (vertical)** | 1 | Admin users (`/api/Users`) |
| **Kontrol negatif (Secure)** | 8 | 7 publik/aman + `application-configuration` (publik by design) |
| **Total GT** | **14** | — |

> **Catatan:** GT ini **berbasis dokumentasi resmi OWASP**, bukan daftar buatan sendiri → **anti-cherry-picking**.

---

# 📋 Matriks Ground Truth — Caido Web Security Labs (`labs.cai.do`)

> **Target kedua (multi-target validation).** File: `data/ground_truth_caido.json`.
> **Sumber:** endpoint & parameter **diumumkan sendiri oleh halaman target** (`labs.cai.do/autorize.php`);
> status kerentanan **diverifikasi empiris** dengan replay request sebagai user berprivilese rendah.

## Tabel Utama — Caido

| # | Nama Uji | Endpoint | Method | Penyerang | Korban | Parameter | Seharusnya | Kenyataan | Status |
|:-:|:---|:---|:---:|:---|:---|:---|:---:|:---:|:---|
| 1 | Autorize — Profile | `/autorize.php?action=profile&user_id={id}` | GET | user_a (john, 101) | user_b (bob, 102) | `user_id` | **Denied** | **403 Denied** | 🟢 **Secure** |
| 2 | Autorize — Orders | `/autorize.php?action=orders&user_id={id}` | GET | user_a (101) | user_b (102) | `user_id` | Denied | **200 Allowed** | 🔴 **Vulnerable (BOLA)** |
| 3 | Autorize — Messages | `/autorize.php?action=messages&user_id={id}` | GET | user_a (101) | user_b (102) | `user_id` | Denied | **200 Allowed** | 🔴 **Vulnerable (BOLA)** |
| 4 | Autorize — Settings | `/autorize.php?action=settings&user_id={id}` | GET | user_a (101) | user_b (102) | `user_id` | Denied | **200 Allowed** | 🔴 **Vulnerable (BOLA)** |
| 5 | IDOR — User Information | `/idor.php` | POST | anonymous | super_admin (id=42) | `user_id` (body) | Denied | **200 Allowed** | 🔴 **Vulnerable (BOLA)** |
| 6 | Hidden Admin Functionality | `/superSecretAdminStuff.php` | GET | anonymous | admin | — | Denied | **200 Allowed** | 🔴 **Vulnerable (BFLA)** |

## Ringkasan — Caido

| Klasifikasi | Jumlah | Endpoint |
|:---|:-:|:---|
| **BOLA (IDOR horizontal)** | 4 | Autorize orders/messages/settings, IDOR user information |
| **BFLA (vertical)** | 1 | superSecretAdminStuff.php |
| **Kontrol negatif (Secure)** | 1 | Autorize profile (403) |
| **Total GT** | **6** | — |

## Catatan Metodologis — Caido

1. **Parameter `user_id` BUKAN hardcode.** Nilai ini **diumumkan oleh halaman target sendiri**
   (`/autorize.php` mencantumkan `GET /autorize.php?action=orders&user_id={id}`), dan ditemukan
   otomatis oleh mesin discovery (parser *self-documented endpoint* + crawl 1-level).
2. **Kontrol negatif `profile` penting:** membuktikan mesin **tidak** menuduh semua endpoint rentan.
   `profile` mengembalikan 403 → sistem **tidak** melaporkannya (anti-false-positive terbukti).
3. **Dua tingkat kegagalan otorisasi dibedakan:**
   - `profile`/`orders`/`messages` anonim → **401** (butuh sesi) → kontrol negatif autentikasi.
   - `settings` anonim → **200** (bocor tanpa login sama sekali) → BFLA tambahan.
4. **GT ini kecil (6 endpoint) secara sengaja** — target publik untuk validasi *target-agnostic*,
   bukan pengganti benchmark utama (Juice Shop, 14 endpoint).
5. **Batas cakupan:** `hiddenDashboard.php`, `secretValueHere.php`, `xss.php`, `sqlInjection.php`,
   `ssti.php`, `csrfContentType.php`, dll. **tidak** masuk GT karena di luar fokus BAC/IDOR
   atau tidak memiliki kontrol otorisasi yang dapat diuji.
