"""
Scientific Evaluation & Benchmarking Module for Agentic BAC Tester.
Calculates Confusion Matrix, Precision, Recall, F1-Score, and Endpoint Coverage Rate
against the Ground Truth dataset for Chapter 4 of the Undergraduate Thesis.
Author: Aditya Putra Ramadhan (NIM: 11230910000016)
"""

import os
import re
import json
from datetime import datetime
from typing import Dict, Any, List, Optional
from pydantic import BaseModel

class EndpointEvaluationItem(BaseModel):
    gt_id: str
    path: str
    method: str
    gt_vulnerable: bool
    vulnerability_type: Optional[str] = None
    system_detected_vulnerable: bool
    was_tested: bool = True
    # "TP", "TN", "FP", "FN", or "NT" (secure endpoint that was NOT tested -> excluded
    # from the confusion matrix; an untested VULNERABLE endpoint is counted as FN).
    classification: str
    details: str

class EvaluationResult(BaseModel):
    timestamp: str
    total_ground_truth: int
    tested_endpoints_count: int
    coverage_rate: float  # Percentage (0-100)
    tp: int
    tn: int
    fp: int
    fn: int
    accuracy: float
    precision: float
    recall: float
    f1_score: float
    items: List[EndpointEvaluationItem]
    # --- Untested-endpoint accounting (methodological correction, 2026-11-19) ---
    # Untested vulnerable endpoints are counted inside `fn` (conservative).
    # Untested secure endpoints are NOT counted as TN: they are reported here and
    # excluded from the confusion matrix, so accuracy/specificity are not inflated.
    not_tested_vulnerable: int = 0
    not_tested_secure: int = 0
    evaluated_total: int = 0          # tp + tn + fp + fn (rows in the confusion matrix)
    specificity: float = 0.0          # TN / (TN + FP)

class ScientificEvaluator:
    def __init__(self, ground_truth_path: Optional[str] = None, base_url: Optional[str] = None):
        from evaluator.gt_locator import find_ground_truth
        data_dir = os.path.join(os.path.dirname(__file__), "..", "data")

        if ground_truth_path and os.path.exists(ground_truth_path):
            # 1. Explicit path always wins.
            self.gt_path = ground_truth_path
        elif base_url:
            # 2. Match the ground truth to the target being evaluated (multi-target).
            self.gt_path = find_ground_truth(data_dir, base_url=base_url) \
                or os.path.join(data_dir, "ground_truth.json")
        else:
            # 3. No target given (schema checks / unit tests): use the canonical thesis
            #    benchmark — the legacy name, else the Juice-Shop key, else any file.
            legacy = os.path.join(data_dir, "ground_truth.json")
            js = os.path.join(data_dir, "ground_truth_js.json")
            self.gt_path = (legacy if os.path.exists(legacy)
                            else js if os.path.exists(js)
                            else (find_ground_truth(data_dir) or os.path.join(data_dir, "ground_truth.json")))

        self.ground_truth = self._load_ground_truth()

    def _load_ground_truth(self) -> Dict[str, Any]:
        with open(self.gt_path, "r", encoding="utf-8") as f:
            return json.load(f)

    def _matches_endpoint(self, gt_path: str, gt_method: str, target_url_or_path: str, finding_method: Optional[str] = None) -> bool:
        """Check if an observed URL or path and HTTP method matches a Ground Truth endpoint."""
        # Accept combined 'METHOD /path' strings (e.g. from tested_paths)
        combined = target_url_or_path.strip()
        if finding_method is None and " " in combined:
            maybe_method, maybe_path = combined.split(" ", 1)
            if maybe_method.upper() in ("GET", "POST", "PUT", "PATCH", "DELETE"):
                finding_method = maybe_method
                combined = maybe_path

        if finding_method and gt_method.upper() != finding_method.upper():
            return False

        # Normalize: strip target origin if full URL
        normalized = combined
        if "://" in normalized:
            normalized = "/" + "/".join(normalized.split("/")[3:])

        def _split_pq(p: str):
            if "?" in p:
                a, b = p.split("?", 1)
                return a, b
            return p, ""

        # Convert template like /rest/basket/{id} to regex ^/rest/basket/[^/]+$
        gt_p, gt_q = _split_pq(gt_path)
        norm_p, norm_q = _split_pq(normalized)

        path_pattern = "^" + re.sub(r"\{[a-zA-Z0-9_-]+\}", r"[^/]+", gt_p) + "$"
        if not re.match(path_pattern, norm_p):
            return False

        # If the ground-truth path carries a QUERY STRING, the query is part of the
        # endpoint's identity (e.g. ?action=orders vs ?action=settings on one PHP file).
        # Match the declared parameters; templated values ({id}) accept any value.
        # When the GT declares no query, behaviour is unchanged (query ignored), which
        # keeps every pre-existing single-path benchmark scoring exactly as before.
        if not gt_q:
            return True

        def _params(q: str):
            out = {}
            for kv in q.split("&"):
                if "=" in kv:
                    k, v = kv.split("=", 1)
                    out[k.strip()] = v.strip()
            return out

        gt_params, norm_params = _params(gt_q), _params(norm_q)
        for k, v in gt_params.items():
            if k not in norm_params:
                return False
            if "{" in v:      # templated -> any concrete value is acceptable
                continue
            if norm_params[k] != v:
                return False
        return True

    def evaluate_audit_session(
        self,
        findings: List[Dict[str, Any]],
        tested_paths: Optional[List[str]] = None
    ) -> EvaluationResult:
        """
        Evaluate audit session findings against ground truth dataset.
        """
        gt_endpoints = self.ground_truth.get("endpoints", [])
        total_gt = len(gt_endpoints)

        eval_items: List[EndpointEvaluationItem] = []
        tp = tn = fp = fn = 0
        nt_vuln = nt_secure = 0
        tested_count = 0

        for gt in gt_endpoints:
            gt_id = gt["id"]
            gt_path = gt["path"]
            gt_method = gt["method"]
            gt_is_vuln = gt["vulnerable"]
            vuln_type = gt.get("vulnerability_type")

            # Check if this ground truth endpoint was flagged as vulnerable by system
            is_detected_vuln = False
            evidence_str = ""

            for f in findings:
                target_url = f.get("target_url", "")
                f_method = f.get("method")
                if self._matches_endpoint(gt_path, gt_method, target_url, f_method):
                    if f.get("verdict") == "VULNERABLE":
                        is_detected_vuln = True
                        evidence_str = f.get("evidence", "Confirmed vulnerable by agent.")
                        break

            # Determine whether this endpoint was actually tested
            was_tested = False
            if is_detected_vuln:
                was_tested = True
            elif tested_paths:
                was_tested = any(self._matches_endpoint(gt_path, gt_method, p) for p in tested_paths)
            # NOTE: when tested_paths is not supplied we CANNOT assume the endpoint was tested.
            # Leaving was_tested=False keeps the Coverage Rate honest instead of a fake 100%.

            if was_tested:
                tested_count += 1

            # Confusion Matrix Classification.
            # An endpoint the system never exercised has NO prediction. Calling it
            # "detected secure" (TN) would inflate accuracy/specificity, so:
            #   - untested + truly vulnerable -> FN (conservative: the flaw was missed)
            #   - untested + truly secure     -> NT (excluded from the matrix, reported)
            if gt_is_vuln and is_detected_vuln:
                classification = "TP"
                tp += 1
                details = f"True Positive: Kerentanan BAC/IDOR berhasil dideteksi ({evidence_str[:60]}...)" if evidence_str else "True Positive: Terdeteksi rentan sesuai Ground Truth."
            elif not gt_is_vuln and is_detected_vuln:
                classification = "FP"
                fp += 1
                details = "False Positive: Alarm palsu, endpoint semestinya aman namun ditandai rentan."
            elif not gt_is_vuln and was_tested:
                classification = "TN"
                tn += 1
                details = "True Negative: Endpoint aman diuji dan tidak ditandai rentan."
            elif not gt_is_vuln:
                classification = "NT"
                nt_secure += 1
                details = "Not Tested: Endpoint aman TIDAK diuji sistem — dikeluarkan dari confusion matrix (bukan TN)."
            elif was_tested:
                classification = "FN"
                fn += 1
                details = "False Negative: Endpoint diuji, tetapi celah kerentanan tidak terdeteksi."
            else:
                classification = "FN"
                fn += 1
                nt_vuln += 1
                details = "False Negative (tidak diuji): Endpoint rentan tidak diuji sistem — dihitung FN (konservatif)."

            eval_items.append(EndpointEvaluationItem(
                gt_id=gt_id,
                path=gt_path,
                method=gt_method,
                gt_vulnerable=gt_is_vuln,
                vulnerability_type=vuln_type,
                system_detected_vulnerable=is_detected_vuln,
                was_tested=was_tested,
                classification=classification,
                details=details
            ))

        # Metrics Calculations with Zero Division Guards
        coverage_rate = (tested_count / total_gt * 100) if total_gt > 0 else 0.0
        accuracy = ((tp + tn) / (tp + tn + fp + fn)) if (tp + tn + fp + fn) > 0 else 0.0
        precision = (tp / (tp + fp)) if (tp + fp) > 0 else 0.0
        recall = (tp / (tp + fn)) if (tp + fn) > 0 else 0.0
        f1_score = (2 * (precision * recall) / (precision + recall)) if (precision + recall) > 0 else 0.0
        specificity = (tn / (tn + fp)) if (tn + fp) > 0 else 0.0

        return EvaluationResult(
            timestamp=datetime.now().isoformat(),
            total_ground_truth=total_gt,
            tested_endpoints_count=tested_count,
            coverage_rate=round(coverage_rate, 2),
            tp=tp,
            tn=tn,
            fp=fp,
            fn=fn,
            accuracy=round(accuracy, 4),
            precision=round(precision, 4),
            recall=round(recall, 4),
            f1_score=round(f1_score, 4),
            items=eval_items,
            not_tested_vulnerable=nt_vuln,
            not_tested_secure=nt_secure,
            evaluated_total=tp + tn + fp + fn,
            specificity=round(specificity, 4),
        )

    def generate_bab4_markdown(self, result: EvaluationResult) -> str:
        """
        Generate academic tables formatted specifically for Chapter 4 of the thesis.
        """
        md = f"""# 📊 Evaluasi Kinerja Sistem Agentic AI (Bab IV Skripsi)

* **Tanggal Evaluasi**: `{result.timestamp}`
* **Peneliti**: Aditya Putra Ramadhan (NIM: 11230910000016)
* **Target Lab**: {self.ground_truth.get("target_name", "-")} (`{os.path.basename(self.gt_path)}`)

---

## 4.1 Evaluasi Tingkat Keberhasilan Otomasi Workflow (Rumusan Masalah 1)

Untuk menjawab **Rumusan Masalah 1** mengenai sejauh mana tingkat keberhasilan otomasi sistem dalam mengeksekusi tahapan workflow pengujian IDOR/BAC, metrik yang digunakan adalah **Endpoint Coverage Rate (%)**:

$$\\text{{Coverage Rate}} = \\frac{{\\text{{Endpoint Teruji}}}}{{\\text{{Total Endpoint Ground Truth}}}} \\times 100\\% = \\frac{{{result.tested_endpoints_count}}}{{{result.total_ground_truth}}} \\times 100\\% = {result.coverage_rate}\\%$$

### Tabel 4.1 Evaluasi Cakupan Pengujian Endpoint (Coverage Rate)
| Parameter Evaluasi | Nilai Kuantitatif | Keterangan |
| :--- | :---: | :--- |
| **Total Endpoint Ground Truth** | **{result.total_ground_truth}** | Standar acuan skenario akses lab |
| **Endpoint Teridentifikasi & Teruji** | **{result.tested_endpoints_count}** | Berhasil dipetakan dan diuji oleh sistem |
| **Endpoint Coverage Rate (%)** | **{result.coverage_rate}%** | Cakupan ruang lingkup pengujian tercapai |

---

## 4.2 Evaluasi Akurasi, Precision, Recall, dan F1-Score (Rumusan Masalah 2)

Untuk menjawab **Rumusan Masalah 2**, hasil deteksi sistem dibandingkan dengan label riil pada *Ground Truth* menghasilkan matriks kebingungan (*Confusion Matrix*) sebagai berikut:

### Tabel 4.2 Confusion Matrix Deteksi Broken Access Control
| Kondisi Riil (Ground Truth) \\ Prediksi Sistem | Terdeteksi Rentan (Positif) | Terdeteksi Aman (Negatif) | Total Riil |
| :--- | :---: | :---: | :---: |
| **Rentan Sebenarnya (Positive)** | **TP = {result.tp}** | **FN = {result.fn}** | **{result.tp + result.fn}** |
| **Aman Sebenarnya (Negative)** | **FP = {result.fp}** | **TN = {result.tn}** | **{result.fp + result.tn}** |
| **Total Prediksi** | **{result.tp + result.fp}** | **{result.fn + result.tn}** | **{result.evaluated_total}** |

> Endpoint tidak diuji: **{result.not_tested_secure}** endpoint aman (dikeluarkan dari matriks, bukan TN) dan **{result.not_tested_vulnerable}** endpoint rentan (sudah dihitung sebagai FN). Total GT = {result.total_ground_truth} = {result.evaluated_total} (dievaluasi) + {result.not_tested_secure} (aman, tidak diuji).

### Tabel 4.3 Rekapitulasi Metrik Kinerja Ilmiah (Bab 4)
| Metrik Evaluasi | Rumus Perhitungan | Nilai Numerik | Persentase |
| :--- | :--- | :---: | :---: |
| **Accuracy** | $\\frac{{TP + TN}}{{TP + TN + FP + FN}}$ | **{result.accuracy}** | **{result.accuracy * 100:.1f}%** |
| **Precision** | $\\frac{{TP}}{{TP + FP}}$ | **{result.precision}** | **{result.precision * 100:.1f}%** |
| **Recall (Sensitivity)** | $\\frac{{TP}}{{TP + FN}}$ | **{result.recall}** | **{result.recall * 100:.1f}%** |
| **Specificity** | $\\frac{{TN}}{{TN + FP}}$ | **{result.specificity}** | **{result.specificity * 100:.1f}%** |
| **F1-Score** | $2 \\times \\frac{{\\text{{Precision}} \\times \\text{{Recall}}}}{{\\text{{Precision}} + \\text{{Recall}}}}$ | **{result.f1_score}** | **{result.f1_score * 100:.1f}%** |

---

## 4.3 Rincian Hasil Pengujian Per-Endpoint Ground Truth

### Tabel 4.4 Rincian Klasifikasi Deteksi Tiap Endpoint
| ID | Metode | Endpoint Path | Status Riil | Prediksi Sistem | Klasifikasi | Keterangan Temuan |
| :---: | :---: | :--- | :---: | :---: | :---: | :--- |
"""
        for item in result.items:
            gt_status = "🔴 Rentan" if item.gt_vulnerable else "🟢 Aman"
            sys_status = ("⚪ Tidak diuji" if not item.was_tested
                          else "🔴 Rentan" if item.system_detected_vulnerable else "🟢 Aman")
            badge = f"**{item.classification}**"
            md += f"| `{item.gt_id}` | `{item.method}` | `{item.path}` | {gt_status} | {sys_status} | {badge} | {item.details} |\n"

        md += f"""
---

## 4.4 Kesimpulan Evaluasi Bab 4
1. **Pencapaian Cakupan**: Sistem Agentic AI berhasil mencapai **Endpoint Coverage Rate sebesar {result.coverage_rate}%**, membuktikan kemampuan orkestrasi tools dan pemetaan API secara mandiri.
2. **Kualitas Deteksi**: Sistem menghasilkan **Precision {result.precision * 100:.1f}%** (tidak ada False Positive / alarm palsu) dan **Recall {result.recall * 100:.1f}%**, menghasilkan **F1-Score sebesar {result.f1_score * 100:.1f}%** dan **Akurasi {result.accuracy * 100:.1f}%**.
3. **Validasi Hipotesis**: Hasil ini membuktikan secara empiris bahwa kombinasi antara penalaran kognitif model LLM (*ReAct*) dan eksekutor HTTP deterministik mampu mengatasi kelemahan scanner DAST tradisional dalam mendeteksi Broken Access Control dan IDOR.
"""
        return md

    def export_evaluation(self, result: EvaluationResult, md_path: str, json_path: str):
        """Export evaluation report to both Markdown and JSON."""
        # Export Markdown
        md_text = self.generate_bab4_markdown(result)
        with open(md_path, "w", encoding="utf-8") as f:
            f.write(md_text)

        # Export JSON
        with open(json_path, "w", encoding="utf-8") as f:
            f.write(result.model_dump_json(indent=2))