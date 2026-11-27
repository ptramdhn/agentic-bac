"""
Live observer demo — renders the agent's ReAct loop in the terminal, step by step.

This proves the observability pipe works end-to-end BEFORE we attach a browser UI.
Every event emitted by AgentController.run_audit(on_event=...) is printed as it happens,
so you can watch the agent Reason -> Act -> Observe in real time.

Usage:
    python live_demo.py --url http://localhost:3000 --max-steps 6
"""
from __future__ import annotations

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

from rich.console import Console
from rich.panel import Panel
from rich.text import Text

from core.config import config
from agent.controller import AgentController, AuditEvent

console = Console()

# One accent colour per event type, so the stream reads like a story.
STYLE = {
    "audit_start": "bold cyan",
    "step_start":  "bold white",
    "reasoning":   "magenta",
    "tool_call":   "yellow",
    "tool_result": "green",
    "finding":     "bold red",
    "step_end":    "dim",
    "audit_end":   "bold cyan",
}


def render(event: AuditEvent) -> None:
    """Pretty-print a single agent event."""
    d = event.data
    t = event.type

    if t == "audit_start":
        cov = d.get("coverage")
        extra = (f"\n[bold]Worklist:[/bold] {cov['discovered']} endpoints "
                 f"({cov['remaining']} to test)") if cov else ""
        console.print(Panel(
            f"[bold]Target:[/bold] {d.get('target_url')}\n"
            f"[bold]Max steps:[/bold] {d.get('max_steps')}{extra}",
            title="🛡️  Agentic BAC Tester — LIVE", border_style="cyan"))

    elif t == "step_start":
        console.rule(f"[bold white]STEP {event.step}/{d.get('max_steps')}", style="white")

    elif t == "reasoning":
        text = (d.get("reasoning") or d.get("content") or "").strip()
        if text:
            console.print(Panel(text[:1200], title=f"🧠 REASONING (step {event.step})",
                                border_style="magenta", padding=(0, 1)))

    elif t == "tool_call":
        console.print(f"[yellow]⚙️  ACTION[/yellow] [dim]step {event.step}[/dim]  "
                      f"[bold]{d.get('tool')}[/bold]  {d.get('args')}")

    elif t == "tool_result":
        vuln = d.get("is_vulnerable")
        tag = "[bold red]VULNERABLE[/bold red]" if vuln else "[green]SECURE[/green]"
        console.print(
            f"   [green]📊 RESULT[/green]  HTTP {d.get('status_code')}  {tag}"
            f"  [dim]{d.get('target_url')}[/dim]")
        if d.get("evidence"):
            console.print(f"      [dim]{str(d['evidence'])[:160]}[/dim]")
        remaining = d.get("remaining")
        rem_txt = f"  |  remaining in worklist: {remaining}" if remaining is not None else ""
        console.print(f"      [dim]endpoints tested: {d.get('tested_count')}{rem_txt}[/dim]")

    elif t == "closure_nudge":
        console.print(Panel(
            f"Agent tried to stop with [bold]{d.get('remaining')}[/bold] endpoint(s) still untested.\n"
            f"Pushing back to close the coverage worklist (nudge {d.get('nudge')}).",
            title="🔁 COVERAGE-CLOSURE NUDGE", border_style="yellow"))

    elif t == "finding":
        console.print(Panel(
            f"[bold]{d.get('scenario')}[/bold]\n"
            f"{d.get('target_url')}\n"
            f"confidence: {d.get('confidence')}  |  total findings: {d.get('findings_total')}",
            title="🚨 VULNERABILITY CONFIRMED", border_style="red"))

    elif t == "audit_end":
        console.print(Panel(
            f"[bold]Steps:[/bold] {d.get('total_steps')}\n"
            f"[bold]Endpoints tested:[/bold] {d.get('tested_count')}\n"
            f"[bold]Findings:[/bold] {d.get('findings_total')}",
            title="✔ AUDIT COMPLETE", border_style="cyan"))


def _gt_coverage(base_url: str, tested_paths, findings):
    """Ground-truth coverage via the SAME evaluator the Bab-4 pipeline uses.

    Resolves the correct ground-truth file for the target (multi-target aware), so
    GudangKu uses ground_truth_gk.json and Juice Shop uses ground_truth_js.json.
    """
    import os
    try:
        from evaluator.gt_locator import find_ground_truth
        data_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
        gt_path = find_ground_truth(data_dir, base_url=base_url)
        if not gt_path:
            return None  # no ground truth exists for this target
        from evaluator.metrics import ScientificEvaluator
        ev = ScientificEvaluator(ground_truth_path=gt_path)
        return ev.evaluate_audit_session(findings=findings, tested_paths=tested_paths)
    except Exception:
        return None


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://localhost:3000")
    ap.add_argument("--max-steps", type=int, default=12)
    args = ap.parse_args()

    config.base_url = args.url
    config.load_benchmark_defaults()
    config.login_endpoint = None  # force auto-discovery

    controller = AgentController(base_url=args.url)

    console.print("[bold cyan]🕷️  Discovering endpoints...[/bold cyan]")
    discovered = controller.discovery.discover(verify_live=True)
    console.print(f"[green]✔ {len(discovered)} routes discovered[/green]\n")

    report = controller.run_audit(max_steps=args.max_steps, on_event=render)

    console.print(f"\n[bold]Selesai.[/bold] {len(report.findings)} temuan, "
                  f"{len(report.tested_paths)} endpoint diuji.")

    # --- Endpoint Coverage Rate (Rumusan Masalah 1) ---------------------------
    result = _gt_coverage(args.url, report.tested_paths, report.findings)
    if result is None:
        console.print("[dim]Coverage rate: tidak dihitung (tidak ada ground truth untuk target ini).[/dim]")
        return
    console.print(Panel(
        f"[bold cyan]Endpoint Coverage Rate : {result.coverage_rate:.1f}%[/bold cyan]  "
        f"({result.tested_endpoints_count}/{result.total_ground_truth} GT endpoints)\n"
        f"Precision: {result.precision*100:.1f}%   "
        f"Recall: {result.recall*100:.1f}%   "
        f"F1: {result.f1_score*100:.1f}%   "
        f"FP: {result.fp}   TP: {result.tp}",
        title="🎯 EVALUASI (Bab IV)", border_style="cyan"))


if __name__ == "__main__":
    main()
