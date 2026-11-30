"""
Main Interactive Entrypoint for Agentic BAC Tester.
Unified Single-Flow Security QA Engine:
- Dynamic Web Spidering & Heuristic Parameter Harvesting (Agnostic, no hardcoded routes)
- Multi-User Session Authentication & Token Isolation (N >= 3)
- Autonomous ReAct Audit Loop for Broken Access Control & IDOR
- Actionable Developer PoC Walkthroughs (DevTools F12, cURL, and Secure Code Fix)
- Automatic Scientific Ground-Truth Evaluation for Thesis Chapter 4 (if ground_truth.json matches target)

Author: Aditya Putra Ramadhan (NIM: 11230910000016)
S1 Teknik Informatika UIN Syarif Hidayatullah Jakarta
"""

import os
import sys
import argparse
import httpx
import json

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from rich.prompt import Prompt, Confirm
from rich.syntax import Syntax
from rich import box

# Ensure project root is in sys.path
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from typing import Optional

from core.config import config, TargetConfig, UserCredential
from agent.controller import AgentController
from evaluator.metrics import ScientificEvaluator

console = Console()

def check_target_health(url: str) -> bool:
    """Probes the target root or common endpoints to ensure connectivity."""
    try:
        r = httpx.get(url, timeout=4.0, follow_redirects=True)
        return r.status_code in [200, 301, 302, 304, 401, 403, 404]
    except Exception:
        return False

def render_banner():
    banner_text = Text()
    banner_text.append("🛡️  AGENTIC BAC TESTER — LOCAL-FIRST SECURITY QA ENGINE\n", style="bold cyan")
    banner_text.append("Otomatisasi Pengujian Broken Access Control & IDOR Berdasarkan OWASP Top 10\n", style="white")
    banner_text.append("Peneliti   : ", style="bold")
    banner_text.append("Aditya Putra Ramadhan (11230910000016) | S1 Teknik Informatika UIN Jakarta\n", style="bold yellow")
    banner_text.append("LLM Engine : ", style="bold")
    banner_text.append("9router gateway (god-auto ➔ Claude Opus) | fallback opsional: Groq Qwen / Z.ai GLM / NVIDIA NIM\n", style="magenta")
    banner_text.append("Scope      : ", style="bold")
    banner_text.append("Strictly Local QA (http://localhost:* / 127.0.0.1:*) — Vibe Coding Defense", style="green")

    console.print(Panel(banner_text, border_style="bright_blue", box=box.ROUNDED))

def display_poc_walkthroughs(findings: list):
    """Renders developer reproduction walkthroughs and remediation snippets with syntax highlighting."""
    confirmed_pocs = [f.get("poc") for f in findings if f.get("poc")]
    if not confirmed_pocs:
        return

    console.print("\n")
    console.print("=" * 80)
    console.print(Panel(
        "[bold yellow]🛠️  PANDUAN REPRODUKSI BUKTI (PROOF OF CONCEPT) & REMEDIASI PENGEMBANG[/bold yellow]\n"
        "[dim]Gunakan panduan di bawah ini untuk mendemonstrasikan temuan celah secara langsung di browser atau terminal.[/dim]",
        border_style="yellow",
        box=box.DOUBLE_EDGE
    ))

    for idx, poc in enumerate(confirmed_pocs, 1):
        header_text = f"[bold red]TEMUAN #{idx}: {poc.get('vulnerability_title')}[/bold red]\n"
        header_text += f"[white]CWE ID: [/white][cyan]{poc.get('cwe_id')}[/cyan] | [white]Severity: [/white][bold red]{poc.get('severity')}[/bold red]\n"
        header_text += f"[white]Vektor: [/white][yellow]{poc.get('http_method')} {poc.get('endpoint_path')}[/yellow]"

        steps_text = "[bold cyan]🌐 Langkah Verifikasi Manual di Browser (DevTools):[/bold cyan]\n"
        for step in poc.get("browser_reproduction_steps", []):
            steps_text += f"  [white]{step}[/white]\n"

        curl_syntax = Syntax(poc.get("curl_command", ""), "bash", theme="monokai", line_numbers=False)
        fix_syntax = Syntax(poc.get("remediation_snippet", ""), "typescript", theme="monokai", line_numbers=True)

        console.print(Panel(Text.from_markup(header_text), border_style="red", box=box.ROUNDED))
        console.print(Panel(Text.from_markup(steps_text), border_style="cyan", title="Browser Walkthrough"))
        console.print(Panel(curl_syntax, border_style="green", title="💻 Perintah Verifikasi cURL (Siap Salin)"))
        console.print(Panel(fix_syntax, border_style="magenta", title="🔒 Kode Rekomendasi Perbaikan (Secure Fix)"))
        console.print("-" * 80)

def _merge_endpoints(base_eps: list, extra_eps: list) -> list:
    """
    Merge operator-supplied endpoint seeds into the discovered surface.

    De-duplicates by (METHOD, path). Seeds are normalised into the same dict shape the
    discovery engine emits so downstream code treats both identically. This only expands
    WHERE the engine looks — every finding is still verified empirically.
    """
    def key_of(e):
        if isinstance(e, dict):
            return (str(e.get("method", "GET")).upper(), e.get("path"))
        return (str(getattr(e, "method", "GET")).upper(), getattr(e, "path", None))

    merged = list(base_eps)
    seen = {key_of(e) for e in merged}
    for item in extra_eps or []:
        if isinstance(item, str):
            item = {"path": item, "method": "GET"}
        if not isinstance(item, dict) or not item.get("path"):
            continue
        path = item["path"] if str(item["path"]).startswith("/") else "/" + str(item["path"])
        entry = {
            "id": item.get("id", f"SEED-{len(merged)+1:02d}"),
            "path": path,
            "method": str(item.get("method", "GET")).upper(),
            "object_parameter": item.get("object_parameter") or item.get("param"),
            "category": item.get("category", "seeded"),
            "source": "seed_file",
            "description": item.get("description", "Operator-supplied endpoint"),
        }
        k = (entry["method"], entry["path"])
        if k not in seen:
            merged.append(entry)
            seen.add(k)
    return merged


def execute_security_audit(base_url: str, login_endpoint: Optional[str], users: dict, max_steps: int = 8,
                           endpoints_file: Optional[str] = None):
    """Unified Single-Flow Security Audit Execution.

    ``login_endpoint`` may be ``None`` to let the engine auto-discover the
    authentication endpoint from the target (no hardcoded login route).
    """
    console.print(f"\n[bold cyan]🔍 Menginisialisasi Pengujian Keamanan pada {base_url}...[/bold cyan]")

    # Configure target settings
    config.base_url = base_url
    config.login_endpoint = login_endpoint
    config.users = users

    # 1. Health Check
    with console.status(f"[bold green]Memeriksa konektivitas ke {base_url}...[/bold green]"):
        is_healthy = check_target_health(base_url)

    if not is_healthy:
        console.print(Panel(
            f"[bold red]❌ Target lokal tidak dapat dijangkau di {base_url}![/bold red]\n\n"
            "Pastikan aplikasi web target sedang berjalan di port tersebut.",
            title="Koneksi Gagal",
            border_style="red"
        ))
        return

    console.print(f"[bold green]✔ Target aktif dan merespons normal di {base_url}[/bold green]\n")

    # 2. Inisialisasi Controller
    # Optional OpenAPI/Swagger schema for richer discovery. Resolved generically:
    # an explicit path may be supplied via TARGET_SWAGGER_PATH env var, otherwise the
    # discovery engine auto-probes the standard locations (/swagger.json, /openapi.json, ...).
    swagger_path = os.getenv("TARGET_SWAGGER_PATH") or None
    if swagger_path and not os.path.exists(swagger_path):
        swagger_path = None

    controller = AgentController(
        base_url=base_url,
        swagger_path=swagger_path
    )

    # 3. Dynamic Web Spidering & Route Harvesting
    console.print("[bold cyan]🕷️  Menjalankan Web Spider & Parameter Harvester Otomatis...[/bold cyan]")
    discovered_eps = controller.discovery.discover(verify_live=True)
    console.print(f"[bold green]✔ Ditemukan {len(discovered_eps)} rute endpoint dinamis dari aplikasi target.[/bold green]\n")

    # 3b. Optional endpoint seed file — lets an operator supply known routes when a target
    #     hides its surface (no JS bundle, unusual routing). This only says WHERE to test;
    #     every claim is still verified empirically by the runner.
    if endpoints_file:
        try:
            with open(endpoints_file, encoding="utf-8") as f:
                extra = json.load(f)
            if isinstance(extra, dict):
                extra = extra.get("endpoints", [])
            before = len(discovered_eps)
            discovered_eps = _merge_endpoints(discovered_eps, extra)
            console.print(
                f"[bold green]✔ Endpoint seed '{endpoints_file}': "
                f"{before} → {len(discovered_eps)} rute (setelah digabung).[/bold green]\n")
        except Exception as e:
            console.print(f"[bold yellow]⚠️ Gagal membaca endpoint seed '{endpoints_file}': {e}[/bold yellow]\n")

    # 4. Autonomous ReAct Security Audit Loop
    console.print("[bold cyan]🚀 Memulai Siklus Pengujian Otonom Agentic AI (ReAct Loop)...[/bold cyan]\n")
    report = controller.run_audit(max_steps=max_steps)

    # 5. Tabel rekapitulasi temuan & tabel langkah penalaran LLM — dinonaktifkan dari
    #    output terminal agar layar langsung fokus ke Tabel 4.2/4.3 (Bab IV). Data
    #    mentahnya tetap tersimpan lengkap di laporan Markdown & JSON.
    # _render_findings_table(report.findings)
    # _render_steps_table(report.steps)

    # 6. Ekspor Laporan Audit Sesi
    data_dir = os.path.join(PROJECT_ROOT, "data")
    os.makedirs(data_dir, exist_ok=True)
    json_path = os.path.join(data_dir, "audit_session_step3.json")
    md_path = os.path.join(data_dir, "audit_session_step3.md")
    controller.export_report(report, json_path, md_path)

    # 6b. Export a structured, labelled dataset from this run.
    #     The report above is for humans; this is the machine-readable observation table
    #     (one row per request the agent made) that can be pooled across runs into a
    #     corpus. Failure here must never break an audit, so it is fully guarded.
    try:
        from datetime import datetime as _dt
        from evaluator.dataset_export import export_session, merge_corpus
        run_stamp = _dt.now().strftime("%Y%m%d_%H%M%S")
        # A short, human-readable tag for the run (target host + time).
        from urllib.parse import urlparse as _up
        host_tag = (_up(base_url).hostname or "target").replace(".", "-").replace(":", "-")
        info = export_session(json_path, out_dir=os.path.join(data_dir, "dataset"),
                              run_id=f"{host_tag}_{run_stamp}")
        console.print(
            f"[bold green]✔ Dataset: {info['rows']} baris "
            f"({info['vulnerable_rows']} rentan / {info['secure_rows']} aman) "
            f"→ {info['csv']}[/bold green]")
        pooled = merge_corpus(os.path.join(data_dir, "dataset"))
        console.print(
            f"[green]  Corpus terkumpul: {pooled['rows']} baris dari "
            f"{pooled['files']} run → {pooled['corpus']}[/green]\n")
    except Exception as e:
        console.print(f"[yellow]⚠️ Ekspor dataset dilewati: {e}[/yellow]\n")

    # 7. Auto-Check: Apakah ada Ground Truth untuk evaluasi ilmiah Bab 4?
    #    GT is target-specific; resolve the right file by base_url (supports both the
    #    legacy ground_truth.json and target-specific names like ground_truth_js.json).
    from evaluator.gt_locator import find_ground_truth
    gt_path = find_ground_truth(data_dir, base_url=base_url)
    has_matching_gt = False
    if gt_path and os.path.exists(gt_path):
        try:
            with open(gt_path, "r", encoding="utf-8") as f:
                gt_data = json.load(f)
                gt_base = gt_data.get("base_url", "").rstrip("/")
                # Generic: match ONLY when the ground-truth file declares the same base_url
                # as the target. No hardcoded host (previously special-cased localhost:3000).
                if gt_base == base_url.rstrip("/"):
                    has_matching_gt = True
        except Exception:
            pass

    if has_matching_gt:
        console.print("\n")
        with console.status("[bold cyan]Menjalankan Evaluasi Ilmiah terhadap Ground Truth Bab 4 Skripsi...[/bold cyan]"):
            evaluator = ScientificEvaluator(ground_truth_path=gt_path)
            eval_result = evaluator.evaluate_audit_session(
                findings=report.findings,
                tested_paths=report.tested_paths
            )

            bab4_md = os.path.join(data_dir, "evaluation_bab4_report.md")
            bab4_json = os.path.join(data_dir, "evaluation_bab4_report.json")
            evaluator.export_evaluation(eval_result, bab4_md, bab4_json)

        _render_evaluation_tables(eval_result, bab4_md, bab4_json, md_path)
    else:
        console.print("\n" + "=" * 80)
        console.print(Panel(
            f"[bold green]✔ Pengujian Keamanan Selesai 100%![/bold green]\n\n"
            f"📑 Laporan Sesi Audit (Markdown) : [cyan]{md_path}[/cyan]\n"
            f"📊 Data Log Hasil Sesi (JSON)  : [cyan]{json_path}[/cyan]\n"
            f"🚨 Total Kerentanan Ditemukan  : [bold red]{len(report.findings)}[/bold red]",
            title="Ringkasan Audit Keamanan",
            border_style="green"
        ))

def _render_findings_table(findings: list):
    console.print("\n")
    findings_table = Table(
        title="🚨 DAFTAR TEMUAN KERENTANAN BROKEN ACCESS CONTROL TERVERIFIKASI",
        border_style="red",
        box=box.HEAVY_EDGE,
        header_style="bold white on dark_red"
    )
    findings_table.add_column("No", justify="center", style="bold", width=4)
    findings_table.add_column("Skenario Uji", style="cyan", width=26)
    findings_table.add_column("Target Endpoint", style="white", width=34)
    findings_table.add_column("Status", justify="center", width=14)
    findings_table.add_column("Keyakinan", justify="center", width=12)
    findings_table.add_column("Ringkasan Bukti (Proof of Concept)", style="dim white")

    if findings:
        for idx, f in enumerate(findings, 1):
            verdict_badge = "[bold red]VULNERABLE[/bold red]" if f["verdict"] == "VULNERABLE" else "[bold green]SECURE[/bold green]"
            conf_str = f"{f['confidence'] * 100:.1f}%"
            findings_table.add_row(
                str(idx),
                f["scenario"],
                f["target_url"],
                verdict_badge,
                conf_str,
                f["evidence"]
            )
    else:
        findings_table.add_row("-", "Tidak ada kerentanan", "-", "-", "-", "-")

    console.print(findings_table)

def _render_steps_table(steps: list):
    console.print("\n")
    steps_table = Table(
        title="🧠 AUDIT TRAIL PENALARAN LLM & TOOL CALLING",
        border_style="blue",
        box=box.ROUNDED,
        header_style="bold white on navy_blue"
    )
    steps_table.add_column("Langkah", justify="center", width=8)
    steps_table.add_column("Tipe Aksi", width=14)
    steps_table.add_column("Model yang Digunakan", style="magenta", width=22)
    steps_table.add_column("Provider", style="yellow", width=12)
    steps_table.add_column("Detail Aksi / Tool yang Dipanggil", style="white")

    for s in steps:
        if s.tool_calls:
            tools_called = [f"🔨 {tc['function']['name']}" for tc in s.tool_calls]
            tool_desc = ", ".join(tools_called)
        else:
            tool_desc = "📝 Sintesis Kesimpulan Akhir"

        steps_table.add_row(
            f"Step {s.step_number}",
            s.action_type,
            s.model_used,
            s.provider,
            tool_desc
        )

    console.print(steps_table)

def _render_evaluation_tables(eval_result, bab4_md: str, bab4_json: str, md_path: str):
    # Confusion Matrix Table
    cm_table = Table(
        title="📊 TABEL 4.2 CONFUSION MATRIX DETEKSI BROKEN ACCESS CONTROL",
        border_style="green",
        box=box.ROUNDED,
        header_style="bold white on dark_green"
    )
    cm_table.add_column("Kondisi Riil \\ Prediksi Sistem", style="bold", width=30)
    cm_table.add_column("Terdeteksi Rentan (Positif)", justify="center", style="cyan", width=26)
    cm_table.add_column("Terdeteksi Aman (Negatif)", justify="center", style="yellow", width=24)
    cm_table.add_column("Total Riil", justify="center", style="bold", width=12)

    cm_table.add_row(
        "Rentan Sebenarnya (Positive)",
        f"[bold green]TP = {eval_result.tp}[/bold green]",
        f"[dim]FN = {eval_result.fn}[/dim]",
        str(eval_result.tp + eval_result.fn)
    )
    cm_table.add_row(
        "Aman Sebenarnya (Negative)",
        f"[bold red]FP = {eval_result.fp}[/bold red]",
        f"[bold green]TN = {eval_result.tn}[/bold green]",
        str(eval_result.fp + eval_result.tn)
    )
    cm_table.add_row(
        "[bold]Total Prediksi[/bold]",
        f"[bold]{eval_result.tp + eval_result.fp}[/bold]",
        f"[bold]{eval_result.fn + eval_result.tn}[/bold]",
        f"[bold]{eval_result.evaluated_total}[/bold]"
    )
    console.print(cm_table)
    console.print(
        f"[dim]Endpoint tidak diuji: {eval_result.not_tested_secure} aman (dikeluarkan dari matriks, bukan TN) · "
        f"{eval_result.not_tested_vulnerable} rentan (dihitung FN). "
        f"Total GT {eval_result.total_ground_truth} = {eval_result.evaluated_total} dievaluasi + "
        f"{eval_result.not_tested_secure} aman tak diuji.[/dim]"
    )

    # Scientific Performance Metrics Table
    console.print("\n")
    metrics_table = Table(
        title="🎯 TABEL 4.3 REKAPITULASI METRIK KINERJA ILMIAH (BAB IV SKRIPSI)",
        border_style="bright_magenta",
        box=box.HEAVY_EDGE,
        header_style="bold white on purple"
    )
    metrics_table.add_column("Metrik Evaluasi", style="bold", width=28)
    metrics_table.add_column("Rumus Perhitungan", style="dim", width=36)
    metrics_table.add_column("Nilai Numerik", justify="center", style="cyan", width=16)
    metrics_table.add_column("Persentase", justify="center", style="bold green", width=16)

    metrics_table.add_row(
        "Endpoint Coverage Rate",
        "Tested Endpoints / Total GT",
        f"{eval_result.coverage_rate}%",
        f"{eval_result.coverage_rate:.1f}%"
    )
    metrics_table.add_row(
        "Accuracy (Akurasi)",
        "(TP + TN) / (TP + TN + FP + FN)",
        f"{eval_result.accuracy}",
        f"{eval_result.accuracy * 100:.1f}%"
    )
    metrics_table.add_row(
        "Precision (Presisi)",
        "TP / (TP + FP)",
        f"{eval_result.precision}",
        f"{eval_result.precision * 100:.1f}%"
    )
    metrics_table.add_row(
        "Recall (Sensitivitas)",
        "TP / (TP + FN)",
        f"{eval_result.recall}",
        f"{eval_result.recall * 100:.1f}%"
    )
    metrics_table.add_row(
        "Specificity",
        "TN / (TN + FP)",
        f"{eval_result.specificity}",
        f"{eval_result.specificity * 100:.1f}%"
    )
    metrics_table.add_row(
        "F1-Score",
        "2 * (Precision * Recall) / (P + R)",
        f"{eval_result.f1_score}",
        f"{eval_result.f1_score * 100:.1f}%"
    )
    console.print(metrics_table)

    console.print("\n" + "=" * 80)
    console.print(Panel(
        f"[bold green]✔ Pengujian & Evaluasi Ilmiah Selesai 100%![/bold green]\n\n"
        f"📄 Dokumen Evaluasi Bab 4 Skripsi (Markdown) : [cyan]{bab4_md}[/cyan]\n"
        f"📊 Data Log Numerik Evaluasi (JSON)         : [cyan]{bab4_json}[/cyan]\n"
        f"📑 Laporan Sesi Audit (Markdown)            : [cyan]{md_path}[/cyan]\n\n"
        f"[bold]Rumusan Masalah 1[/bold]: Endpoint Coverage Rate = [bold green]{eval_result.coverage_rate}%[/bold green]\n"
        f"[bold]Rumusan Masalah 2[/bold]: Akurasi = [bold green]{eval_result.accuracy*100:.1f}%[/bold green] | F1-Score = [bold green]{eval_result.f1_score*100:.1f}%[/bold green] | Precision = [bold green]{eval_result.precision*100:.1f}%[/bold green]",
        title="Ringkasan Akhir Tugas Akhir",
        border_style="green"
    ))

def interactive_wizard():
    """Interactive CLI Wizard with single unified flow and target presets."""
    render_banner()

    console.print("[bold cyan]🔧 KONFIGURASI TARGET PEMINDAIAN LOKAL:[/bold cyan]")
    console.print("[dim]Preset tersedia: [1] GudangKu (:5173) · [2] OWASP Juice Shop (:3000) · [3] Kustom[/dim]")
    preset = Prompt.ask("Pilih preset target", choices=["1", "2", "3"], default="1")

    if preset == "1":
        base_url = Prompt.ask("Target Base URL", default="http://localhost:5173").rstrip("/")
        login_endpoint = None  # auto-discovered from the target
        use_default_users = Confirm.ask("Pakai akun uji GudangKu (superadmin + 2 operator)?", default=True)
    elif preset == "2":
        base_url = Prompt.ask("Target Base URL", default="http://localhost:3000").rstrip("/")
        login_endpoint = None  # auto-discovered from the target
        use_default_users = Confirm.ask("Pakai akun uji Juice Shop (User A, User B, Admin)?", default=True)
    else:
        base_url = Prompt.ask("Target Base URL (harus localhost / 127.0.0.1)", default="http://localhost:5173").rstrip("/")
        login_endpoint = Prompt.ask("Endpoint Autentikasi/Login (kosongkan untuk auto-discovery)", default="").strip() or None
        use_default_users = Confirm.ask("Gunakan akun pengujian default?", default=False)

    # Scope validation
    temp_cfg = TargetConfig(base_url=base_url)
    if not temp_cfg.is_local_target():
        console.print(Panel(
            f"[bold red]❌ URL Target Ditolak: '{base_url}' bukan alamat lokal![/bold red]\n\n"
            "Sesuai etika riset & batasan sistem, Agentic BAC Tester HANYA diizinkan berjalan\n"
            "pada lingkungan lokal pengembang (localhost, 127.0.0.1, atau subnet privat lokal).",
            title="Batasan Lingkup Keamanan",
            border_style="red"
        ))
        return

    # Auto-sanitize frontend hash routes (e.g. /#/login, http://localhost:3000/#/login, /login)
    if login_endpoint and ("#" in login_endpoint or login_endpoint in ["/login", "#/login"]):
        console.print(f"\n[bold yellow]⚠️ Terdeteksi input rute frontend browser SPA ('{login_endpoint}').[/bold yellow]")
        console.print("[bold green]✔ Rute frontend diabaikan — login akan di-auto-discovery ke endpoint REST API backend.[/bold green]\n")
        login_endpoint = None

    users = {}
    if use_default_users:
        if preset == "2":
            config.load_benchmark_defaults()
            console.print("[green]✔ Memuat 3 akun uji Juice Shop: user_a, user_b, admin[/green]")
        else:
            # Wire the GudangKu preset (previously defined but never invoked)
            config.load_gudangku_defaults(base_url=base_url)
            console.print("[green]✔ Memuat 3 akun uji GudangKu: superadmin + 2 operator[/green]")
        users = config.users
    else:
        console.print("\n[yellow]Harap masukkan minimal 3 akun pengujian untuk evaluasi akses kontrol:[/yellow]")
        # User A
        email_a = Prompt.ask("Email / Username User A (Korban / Pengguna Biasa 1)")
        pwd_a = Prompt.ask("Password User A", password=True)
        users["user_a"] = UserCredential(user_key="user_a", email=email_a, password=pwd_a, role="customer")

        # User B
        email_b = Prompt.ask("Email / Username User B (Penguji IDOR / Pengguna Biasa 2)")
        pwd_b = Prompt.ask("Password User B", password=True)
        users["user_b"] = UserCredential(user_key="user_b", email=email_b, password=pwd_b, role="customer")

        # Admin / User C
        email_c = Prompt.ask("Email / Username User C (Administrator / High-Privilege)")
        pwd_c = Prompt.ask("Password User C", password=True)
        users["admin"] = UserCredential(user_key="admin", email=email_c, password=pwd_c, role="admin")

    execute_security_audit(base_url, login_endpoint, users)

def main():
    parser = argparse.ArgumentParser(description="Agentic BAC Tester — Autonomous Access Control Security Scanner")
    parser.add_argument("--url", default="http://localhost:5173", help="Target base URL")
    parser.add_argument("--login-endpoint", default=None, help="Authentication endpoint (auto-selected by preset if omitted)")
    parser.add_argument("--preset", choices=["gudangku", "juice", "caido", "none"], default=None,
                        help="Target preset: 'gudangku' (:5173), 'juice' (:3000), 'caido' (labs.cai.do). "
                             "Auto-detected from --url if omitted.")
    parser.add_argument("--max-steps", type=int, default=8, help="Maximum ReAct steps")
    parser.add_argument("--allow-external", action="store_true",
                        help="Allow a NON-local target (e.g. a public practice lab). "
                             "Requires explicit authorisation to test that system.")
    parser.add_argument("--endpoints-file", default=None,
                        help="JSON file with known endpoints to augment/replace discovery "
                             "(each item: {\"path\": ..., \"method\": ..., \"object_parameter\": ...})")
    args = parser.parse_args()

    # --- Scope guard (CLI path) -------------------------------------------------------
    # By default only loopback/private targets are permitted (research-ethics boundary).
    # A public practice lab can be tested by opting in EXPLICITLY with --allow-external.
    from core.config import TargetConfig as _TC
    if not _TC(base_url=args.url).is_local_target():
        if not args.allow_external:
            console.print(Panel(
                f"[bold red]❌ URL Target Ditolak: '{args.url}' bukan alamat lokal![/bold red]\n\n"
                "Sesuai etika riset & batasan sistem, Agentic BAC Tester HANYA diizinkan berjalan\n"
                "pada lingkungan lokal pengembang (localhost, 127.0.0.1, atau subnet privat lokal).\n\n"
                "Untuk lab latihan publik yang Anda miliki izin mengujinya, tambahkan flag\n"
                "[bold]--allow-external[/bold].",
                title="Batasan Lingkup Keamanan", border_style="red"))
            return
        console.print(Panel(
            f"[bold yellow]⚠️ Target EKSTERNAL: {args.url}[/bold yellow]\n"
            "Pastikan Anda memiliki IZIN untuk menguji sistem ini.\n"
            "Gunakan hanya pada lab latihan / sistem milik Anda sendiri.",
            title="Peringatan Target Eksternal", border_style="yellow"))

    def resolve_preset(url: str, preset: str | None) -> str:
        if preset:
            return preset
        low = url.lower()
        if "3000" in low or "juice" in low:
            return "juice"
        if "5173" in low or "gudangku" in low:
            return "gudangku"
        if "cai.do" in low:
            return "caido"
        return "none"

    if len(sys.argv) > 1:
        render_banner()
        preset = resolve_preset(args.url, args.preset)
        if preset == "juice":
            config.load_benchmark_defaults()
            login_endpoint = args.login_endpoint or config.login_endpoint
        elif preset == "gudangku":
            config.load_gudangku_defaults(base_url=args.url)
            login_endpoint = args.login_endpoint or config.login_endpoint
        elif preset == "caido":
            config.load_caido_defaults(base_url=args.url)
            login_endpoint = args.login_endpoint or config.login_endpoint
        else:
            login_endpoint = args.login_endpoint  # None => auto-discovery
        shown = login_endpoint or "(auto-discovery)"
        console.print(f"[green]✔ Preset target: [bold]{preset}[/bold] | login: {shown}[/green]")
        execute_security_audit(args.url, login_endpoint, config.users, max_steps=args.max_steps,
                               endpoints_file=args.endpoints_file)
    else:
        interactive_wizard()

if __name__ == "__main__":
    main()