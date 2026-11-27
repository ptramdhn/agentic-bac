# 📊 Evaluasi Kinerja Sistem Agentic AI (Bab IV Skripsi)

* **Tanggal Evaluasi**: `2026-11-28T01:54:49.695420`
* **Peneliti**: Aditya Putra Ramadhan (NIM: 11230910000016)
* **Target Lab**: OWASP Juice Shop v20.2.0 (`ground_truth.json`)

---

## 4.1 Evaluasi Tingkat Keberhasilan Otomasi Workflow (Rumusan Masalah 1)

Untuk menjawab **Rumusan Masalah 1** mengenai sejauh mana tingkat keberhasilan otomasi sistem dalam mengeksekusi tahapan workflow pengujian IDOR/BAC, metrik yang digunakan adalah **Endpoint Coverage Rate (%)**:

$$\text{Coverage Rate} = \frac{\text{Endpoint Teruji}}{\text{Total Endpoint Ground Truth}} \times 100\% = \frac{12}{14} \times 100\% = 85.71\%$$

### Tabel 4.1 Evaluasi Cakupan Pengujian Endpoint (Coverage Rate)
| Parameter Evaluasi | Nilai Kuantitatif | Keterangan |
| :--- | :---: | :--- |
| **Total Endpoint Ground Truth** | **14** | Standar acuan skenario akses lab |
| **Endpoint Teridentifikasi & Teruji** | **12** | Berhasil dipetakan dan diuji oleh sistem |
| **Endpoint Coverage Rate (%)** | **85.71%** | Cakupan ruang lingkup pengujian tercapai |

---

## 4.2 Evaluasi Akurasi, Precision, Recall, dan F1-Score (Rumusan Masalah 2)

Untuk menjawab **Rumusan Masalah 2**, hasil deteksi sistem dibandingkan dengan label riil pada *Ground Truth* menghasilkan matriks kebingungan (*Confusion Matrix*) sebagai berikut:

### Tabel 4.2 Confusion Matrix Deteksi Broken Access Control
| Kondisi Riil (Ground Truth) \ Prediksi Sistem | Terdeteksi Rentan (Positif) | Terdeteksi Aman (Negatif) | Total Riil |
| :--- | :---: | :---: | :---: |
| **Rentan Sebenarnya (Positive)** | **TP = 5** | **FN = 1** | **6** |
| **Aman Sebenarnya (Negative)** | **FP = 0** | **TN = 6** | **6** |
| **Total Prediksi** | **5** | **7** | **12** |

> Endpoint tidak diuji: **2** endpoint aman (dikeluarkan dari matriks, bukan TN) dan **0** endpoint rentan (sudah dihitung sebagai FN). Total GT = 14 = 12 (dievaluasi) + 2 (aman, tidak diuji).

### Tabel 4.3 Rekapitulasi Metrik Kinerja Ilmiah (Bab 4)
| Metrik Evaluasi | Rumus Perhitungan | Nilai Numerik | Persentase |
| :--- | :--- | :---: | :---: |
| **Accuracy** | $\frac{TP + TN}{TP + TN + FP + FN}$ | **0.9167** | **91.7%** |
| **Precision** | $\frac{TP}{TP + FP}$ | **1.0** | **100.0%** |
| **Recall (Sensitivity)** | $\frac{TP}{TP + FN}$ | **0.8333** | **83.3%** |
| **Specificity** | $\frac{TN}{TN + FP}$ | **1.0** | **100.0%** |
| **F1-Score** | $2 \times \frac{\text{Precision} \times \text{Recall}}{\text{Precision} + \text{Recall}}$ | **0.9091** | **90.9%** |

---

## 4.3 Rincian Hasil Pengujian Per-Endpoint Ground Truth

### Tabel 4.4 Rincian Klasifikasi Deteksi Tiap Endpoint
| ID | Metode | Endpoint Path | Status Riil | Prediksi Sistem | Klasifikasi | Keterangan Temuan |
| :---: | :---: | :--- | :---: | :---: | :---: | :--- |
| `GT-01` | `GET` | `/rest/basket/{id}` | 🔴 Rentan | 🔴 Rentan | **TP** | True Positive: Kerentanan BAC/IDOR berhasil dideteksi (HTTP 200 on GET http://localhost:3000/rest/basket/1. Cross-u...) |
| `GT-02` | `POST` | `/api/BasketItems` | 🔴 Rentan | 🔴 Rentan | **TP** | True Positive: Kerentanan BAC/IDOR berhasil dideteksi (HTTP 200 on POST http://localhost:3000/api/BasketItems. Cros...) |
| `GT-03` | `POST` | `/api/Feedbacks` | 🔴 Rentan | 🟢 Aman | **FN** | False Negative: Endpoint diuji, tetapi celah kerentanan tidak terdeteksi. |
| `GT-04` | `PATCH` | `/rest/products/reviews` | 🔴 Rentan | 🔴 Rentan | **TP** | True Positive: Kerentanan BAC/IDOR berhasil dideteksi (HTTP 200 on PATCH http://localhost:3000/rest/products/review...) |
| `GT-05` | `GET` | `/rest/admin/application-configuration` | 🟢 Aman | 🟢 Aman | **TN** | True Negative: Endpoint aman diuji dan tidak ditandai rentan. |
| `GT-06` | `GET` | `/api/Users` | 🔴 Rentan | 🔴 Rentan | **TP** | True Positive: Kerentanan BAC/IDOR berhasil dideteksi (HTTP 200 on admin endpoint http://localhost:3000/api/Users...) |
| `GT-07` | `DELETE` | `/api/Feedbacks/{id}` | 🔴 Rentan | 🔴 Rentan | **TP** | True Positive: Kerentanan BAC/IDOR berhasil dideteksi (HTTP 200 on DELETE http://localhost:3000/api/Feedbacks/3. Cr...) |
| `GT-08` | `GET` | `/rest/products/search` | 🟢 Aman | 🟢 Aman | **TN** | True Negative: Endpoint aman diuji dan tidak ditandai rentan. |
| `GT-09` | `POST` | `/rest/user/login` | 🟢 Aman | ⚪ Tidak diuji | **NT** | Not Tested: Endpoint aman TIDAK diuji sistem — dikeluarkan dari confusion matrix (bukan TN). |
| `GT-10` | `GET` | `/rest/user/change-password` | 🟢 Aman | 🟢 Aman | **TN** | True Negative: Endpoint aman diuji dan tidak ditandai rentan. |
| `GT-11` | `GET` | `/api/SecurityQuestions` | 🟢 Aman | 🟢 Aman | **TN** | True Negative: Endpoint aman diuji dan tidak ditandai rentan. |
| `GT-12` | `GET` | `/rest/products/{id}` | 🟢 Aman | 🟢 Aman | **TN** | True Negative: Endpoint aman diuji dan tidak ditandai rentan. |
| `GT-13` | `GET` | `/rest/languages` | 🟢 Aman | ⚪ Tidak diuji | **NT** | Not Tested: Endpoint aman TIDAK diuji sistem — dikeluarkan dari confusion matrix (bukan TN). |
| `GT-14` | `GET` | `/rest/captcha` | 🟢 Aman | 🟢 Aman | **TN** | True Negative: Endpoint aman diuji dan tidak ditandai rentan. |

---

## 4.4 Kesimpulan Evaluasi Bab 4
1. **Pencapaian Cakupan**: Sistem Agentic AI berhasil mencapai **Endpoint Coverage Rate sebesar 85.71%**, membuktikan kemampuan orkestrasi tools dan pemetaan API secara mandiri.
2. **Kualitas Deteksi**: Sistem menghasilkan **Precision 100.0%** (tidak ada False Positive / alarm palsu) dan **Recall 83.3%**, menghasilkan **F1-Score sebesar 90.9%** dan **Akurasi 91.7%**.
3. **Validasi Hipotesis**: Hasil ini membuktikan secara empiris bahwa kombinasi antara penalaran kognitif model LLM (*ReAct*) dan eksekutor HTTP deterministik mampu mengatasi kelemahan scanner DAST tradisional dalam mendeteksi Broken Access Control dan IDOR.
