# Perbandingan Budget — kapabilitas vs waktu

| Endpoint rentan | budget 25 (n=5) | budget 40 (n=5) |
|:--|:--:|:--:|
| GT-01 GET /rest/basket/{id} | 5/5 | 5/5 |
| GT-02 POST /api/BasketItems | 5/5 | 5/5 |
| GT-03 POST /api/Feedbacks | 0/5 | 0/5 | **← KAPABILITAS (nggak bisa)**
| GT-04 PATCH /rest/products/reviews | 5/5 | 2/5 |
| GT-06 GET /api/Users | 5/5 | 5/5 |
| GT-07 DELETE /api/Feedbacks/{id} | 5/5 | 5/5 |

| Metrik | budget 25 | budget 40 |
|:--|:--:|:--:|
| Mean recall (%) | 83.33 | 73.33 |

_Dibuat `analyze_budget.py` — angka disalin dari report_run*.json._
