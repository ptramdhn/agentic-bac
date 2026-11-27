"""
Actionable Proof of Concept (PoC) and Reproduction Guide Generator for Developers.
Translates agentic BAC/IDOR findings into clear, reproducible step-by-step verification
walkthroughs (Browser DevTools & cURL) and secure remediation code snippets.
"""

from typing import Dict, Any, List, Optional
from pydantic import BaseModel
from core.runner import TestExecutionResult
from core.config import config

class VulnerabilityPoC(BaseModel):
    vulnerability_title: str
    cwe_id: str
    severity: str
    endpoint_path: str
    http_method: str
    acting_user: str
    victim_user: Optional[str] = None
    target_object_id: Optional[Any] = None
    leaked_evidence: str
    browser_reproduction_steps: List[str]
    curl_command: str
    remediation_snippet: str

class PoCGenerator:
    # Remediation snippet templates keyed by detected backend stack.
    _REMEDIATION_TEMPLATES = {
        "php": """<?php // [Saran Perbaikan / Secure Code Remediation — Laravel / PHP]
// ❌ KODE RENTAN (Vulnerable):
// $resource = Stock::findOrFail($request->id);

// ✅ KODE AMAN (Secure Fix): scope query ke pemilik terverifikasi
$resource = Stock::where('id', $request->id)
    ->where('user_id', auth()->id())   // batasi berdasarkan user yang login
    ->first();

if (!$resource) {
    abort(403, 'Akses Ditolak: Anda tidak memiliki izin atas objek ini.');
}
// Gunakan Route Model Binding + Policy untuk kontrol terpusat:
// Route::get('/stocks/{stock}', [StockController::class, 'show'])->can('view', 'stock');
""",
        "python": '''# [Saran Perbaikan / Secure Code Remediation — Django / FastAPI]
# ❌ KODE RENTAN (Vulnerable):
# resource = Resource.objects.get(id=resource_id)

# ✅ KODE AMAN (Secure Fix): filter by owner
resource = Resource.objects.filter(id=resource_id, owner=request.user).first()
if resource is None:
    raise PermissionDenied("Akses Ditolak: Anda tidak memiliki izin atas objek ini.")
''',
        "java": """// [Saran Perbaikan / Secure Code Remediation — Spring Boot / Java]
// ❌ KODE RENTAN (Vulnerable):
// Resource resource = repository.findById(id).orElseThrow();

// ✅ KODE AMAN (Secure Fix): enforce ownership
Resource resource = repository.findByIdAndOwnerId(id, currentUserId)
    .orElseThrow(() -> new AccessDeniedException("Akses Ditolak: bukan pemilik objek."));
""",
        "go": """// [Saran Perbaikan / Secure Code Remediation — Go]
// ❌ KODE RENTAN (Vulnerable):
// row := db.QueryRow("SELECT * FROM resources WHERE id = ?", id)

// ✅ KODE AMAN (Secure Fix): scope by owner
row := db.QueryRow("SELECT * FROM resources WHERE id = ? AND owner_id = ?", id, currentUserID)
if err := row.Scan(&res); err == sql.ErrNoRows {
    http.Error(w, "Akses Ditolak: bukan pemilik objek", http.StatusForbidden)
    return
}
""",
        "javascript": """// [Saran Perbaikan / Secure Code Remediation — Node.js / Express]
// ❌ KODE RENTAN (Vulnerable):
// const resource = await Database.find({ id: req.params.{param} });

// ✅ KODE AMAN (Secure Fix):
const currentUserId = req.user.id; // dari token sesi terverifikasi
const resource = await Database.findOne({
  where: { id: req.params.{param}, userId: currentUserId }
});
if (!resource) {
  return res.status(403).json({ error: "Akses Ditolak: Anda tidak memiliki izin atas objek ini." });
}
""",
    }

    @staticmethod
    def _detect_stack() -> str:
        """
        Detect the target backend stack to emit an idiomatic remediation snippet.
        Configurable via env var TARGET_STACK (php|python|java|go|javascript); otherwise
        defaults to a generic JavaScript/Express example.
        """
        import os
        stack = (os.getenv("TARGET_STACK") or "").strip().lower()
        aliases = {
            "laravel": "php", "php": "php",
            "django": "python", "fastapi": "python", "flask": "python", "python": "python",
            "spring": "java", "springboot": "java", "java": "java",
            "golang": "go", "go": "go",
            "node": "javascript", "nodejs": "javascript", "express": "javascript",
            "javascript": "javascript", "ts": "javascript", "typescript": "javascript",
        }
        return aliases.get(stack, "javascript")

    @staticmethod
    def generate_poc(result: TestExecutionResult, object_param: str = "id") -> VulnerabilityPoC:
        """Generates a developer-ready, reproducible PoC walkthrough from a confirmed test result."""
        url_path = result.target_url.replace(config.base_url, "")
        is_horizontal = "Horizontal" in result.scenario or (result.target_object_owner and result.target_object_owner != result.acting_user)
        is_vertical = "Vertical" in result.scenario or "Admin" in result.scenario
        is_tampering = "Tampering" in result.scenario or "Mass-Assignment" in result.scenario
        is_consistency = "Consistency" in result.scenario

        if is_tampering:
            title = f"Parameter Tampering / Mass-Assignment on {result.method} {url_path}"
            cwe = "CWE-915: Improperly Controlled Modification of Dynamically-Determined Object Attributes"
            severity = "HIGH"
        elif is_consistency:
            title = f"Broken Object Level Authorization (Response Consistency Violation) on {result.method} {url_path}"
            cwe = "CWE-639: Authorization Bypass Through User-Controlled Key"
            severity = "HIGH"
        elif is_horizontal:
            title = f"Insecure Direct Object Reference (Horizontal IDOR) on {result.method} {url_path}"
            cwe = "CWE-639: Authorization Bypass Through User-Controlled Key"
            severity = "HIGH"
        elif is_vertical:
            title = f"Vertical Privilege Escalation (Broken Access Control) on {result.method} {url_path}"
            cwe = "CWE-285: Improper Authorization"
            severity = "HIGH"
        else:
            title = f"Unauthenticated Access to Protected Resource on {result.method} {url_path}"
            cwe = "CWE-306: Missing Authentication for Critical Function"
            severity = "CRITICAL"

        # Generate Browser Reproduction Steps
        browser_steps = []
        if is_tampering:
            browser_steps = [
                f"1. Buka browser pada aplikasi web target: {config.base_url}",
                f"2. Login sebagai pengguna sah berhak akses standar: '{result.acting_user}'",
                f"3. Buka Chrome Developer Tools (F12) -> tab 'Console'",
                f"4. Kirim request {result.method} ke '{result.target_url}' dengan menambahkan/mengubah parameter terlindungi '{object_param}' ke nilai yang tidak seharusnya diizinkan",
                f"5. HASIL: Server MENERIMA dan MENGEMBALIKAN nilai yang dimanipulasi (HTTP {result.response_status_code}) — validasi sisi server tidak ada!"
            ]
        elif is_consistency:
            browser_steps = [
                f"1. Buka browser pada aplikasi web target: {config.base_url}",
                f"2. Login sebagai '{result.acting_user}', buka DevTools (F12) -> tab 'Network'",
                f"3. Akses objek MILIK SENDIRI pada '{result.target_url}', catat respons (status + body)",
                f"4. Ganti identifier ke objek milik '{result.target_object_owner}' dan akses ulang",
                f"5. HASIL: Respons untuk objek milik orang lain IDENTIK dengan objek sendiri (HTTP {result.response_status_code}) — tidak ada pemfilteran per-pemilik!"
            ]
        elif is_horizontal:
            if result.method in ["POST", "PUT", "PATCH"]:
                browser_steps = [
                    f"1. Buka browser pada aplikasi web target: {config.base_url}",
                    f"2. Login sebagai pengguna sah berhak akses standar: '{result.acting_user}'",
                    f"3. Buka Chrome Developer Tools (tekan tombol F12) -> pilih tab 'Console' atau 'Network'",
                    f"4. Kirim request {result.method} ke endpoint '{result.target_url}' dengan memanipulasi payload objek milik korban ('{result.target_object_owner}')",
                    f"5. HASIL: Server berhasil mengeksekusi operasi (status HTTP {result.response_status_code}) dan data milik korban terdampak!"
                ]
            else:
                browser_steps = [
                    f"1. Buka browser pada aplikasi web target: {config.base_url}",
                    f"2. Login sebagai pengguna sah berhak akses standar: '{result.acting_user}'",
                    f"3. Buka Chrome Developer Tools (tekan tombol F12) -> pilih tab 'Application' (atau 'Storage')",
                    f"4. Pada menu Local Storage / Session Storage (atau Cookie Jar), cari parameter identifier objek (misal: '{object_param}')",
                    f"5. Ubah nilai identifier objek milik '{result.acting_user}' menjadi identifier milik korban ('{result.target_object_owner}')",
                    f"6. Muat ulang halaman (F5) atau akses URL target: {result.target_url}",
                    f"7. HASIL: Data privat milik '{result.target_object_owner}' bocor di layar dengan status HTTP {result.response_status_code}!"
                ]
        elif is_vertical:
            browser_steps = [
                f"1. Buka browser pada aplikasi web target: {config.base_url}",
                f"2. Login sebagai pengguna standar biasa tanpa hak administrator: '{result.acting_user}'",
                f"3. Buka tab baru di browser dan akses langsung rute administratif: {result.target_url}",
                f"4. HASIL: Sistem GAGAL menolak akses — halaman/data administratif berhasil diakses oleh user biasa (HTTP {result.response_status_code})!"
            ]
        else:
            browser_steps = [
                f"1. Buka jendela Private / Incognito di browser (tanpa login dan tanpa cookie sesi)",
                f"2. Akses langsung endpoint privat: {result.target_url}",
                f"3. HASIL: Sistem merespon dengan status HTTP {result.response_status_code} dan mengekspos data tanpa meminta autentikasi!"
            ]

        # Generate cURL command
        curl_headers = ""
        for h_name, h_val in result.request_headers.items():
            if h_name.lower() in ["authorization", "content-type", "cookie", "x-user-email"]:
                curl_headers += f" \\\n  -H \"{h_name}: {h_val}\""

        curl_cmd = f"curl -i -X {result.method} \"{result.target_url}\"{curl_headers}"
        if result.request_body is not None:
            import json
            if isinstance(result.request_body, (dict, list)):
                body_str = json.dumps(result.request_body, ensure_ascii=False)
            else:
                body_str = str(result.request_body)
            # Escape inner double quotes for Windows / Linux bash compatibility
            escaped_body = body_str.replace('"', '\\"')
            curl_cmd += f" \\\n  -d \"{escaped_body}\""

        # Generate stack-adaptive Secure Remediation Code Snippet
        stack = PoCGenerator._detect_stack()
        template = PoCGenerator._REMEDIATION_TEMPLATES.get(stack, PoCGenerator._REMEDIATION_TEMPLATES["javascript"])
        remediation_code = template.replace("{param}", str(object_param))

        return VulnerabilityPoC(
            vulnerability_title=title,
            cwe_id=cwe,
            severity=severity,
            endpoint_path=url_path,
            http_method=result.method,
            acting_user=result.acting_user,
            victim_user=result.target_object_owner,
            target_object_id=object_param,
            leaked_evidence=result.evidence,
            browser_reproduction_steps=browser_steps,
            curl_command=curl_cmd,
            remediation_snippet=remediation_code
        )
