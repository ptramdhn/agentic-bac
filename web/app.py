"""
Live web dashboard for the Agentic BAC Tester.

Tahap 2 (server) + Tahap 3 (UI) of the observability work. This wraps the SAME
``AgentController.run_audit(on_event=...)`` pipe built in Tahap 1 and streams every
event to the browser over Server-Sent Events (SSE). Nothing about the audit logic
changes — the web layer is a pure observer.

Endpoints
---------
GET  /            -> the single-page live dashboard (static HTML)
GET  /stream      -> SSE stream of AuditEvent objects for a running audit
POST /api/run     -> start an audit; returns {run_id}
GET  /api/status  -> lightweight run status (for polling fallback / debugging)

Run
---
    python -m web.app --url http://localhost:3000 --max-steps 8
    # then open http://127.0.0.1:8080

Author: Aditya Putra Ramadhan (NIM: 11230910000016)
"""
from __future__ import annotations

import argparse
import json
import os
import queue
import sys
import threading
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi import FastAPI
from fastapi.responses import HTMLResponse, StreamingResponse, JSONResponse
from pydantic import BaseModel

from core.config import config
from agent.controller import AgentController, AuditEvent

HERE = os.path.dirname(os.path.abspath(__file__))

# --------------------------------------------------------------------------- #
# Run registry — a single in-memory audit run (thesis demo: one at a time).
# --------------------------------------------------------------------------- #
class AuditRun:
    """Holds the event history + a wakeup signal for one audit run."""

    def __init__(self, run_id: str, base_url: str, max_steps: int):
        self.run_id = run_id
        self.base_url = base_url
        self.max_steps = max_steps
        # The queue carries no payload — it only WAKES subscribers so they re-read
        # `history`. Keeping history as the single source of truth avoids double-send
        # for clients that join late (replay) while others are already streaming.
        self.events: "queue.Queue[None]" = queue.Queue()
        self.history: List[dict] = []   # authoritative, append-only event log
        self.status = "running"         # running | done | error
        self.error: Optional[str] = None
        self.summary: Dict[str, Any] = {}

    def emit(self, event: AuditEvent) -> None:
        self.history.append(event.model_dump())
        self.events.put(None)  # wake subscribers

    def finish(self) -> None:
        self.status = "done"
        self.events.put(None)  # wake subscribers so they can close out


class RunRequest(BaseModel):
    url: str = "http://localhost:3000"
    max_steps: int = 8
    preset: Optional[str] = "juice"


app = FastAPI(title="Agentic BAC Tester — Live Dashboard")
_runs: Dict[str, AuditRun] = {}
_lock = threading.Lock()

# Defaults that pre-fill the dashboard form; overridable via CLI flags.
_defaults: Dict[str, Any] = {"url": "http://localhost:3000", "max_steps": 8, "preset": "juice"}


# --------------------------------------------------------------------------- #
# Audit execution (background thread)
# --------------------------------------------------------------------------- #
def _coverage(base_url: str, tested_paths: List[str], findings: List[dict]) -> tuple:
    """
    Compute ground-truth coverage for the live UI (Rumusan Masalah 1).

    Uses the SAME evaluator the CLI/Bab-4 pipeline uses, so the number on the
    dashboard matches the thesis report exactly — no second, divergent definition.
    Returns (gt_total, gt_matched) or (0, 0) when no ground truth matches the target.
    """
    try:
        from evaluator.gt_locator import find_ground_truth
        data_dir = os.path.join(os.path.dirname(HERE), "data")
        gt_path = find_ground_truth(data_dir, base_url=base_url)
        if not gt_path or not os.path.exists(gt_path):
            return 0, 0
        with open(gt_path, "r", encoding="utf-8") as f:
            gt = json.load(f)
        if gt.get("base_url", "").rstrip("/") != base_url.rstrip("/"):
            return 0, 0  # ground truth is for a different target

        from evaluator.metrics import ScientificEvaluator
        ev = ScientificEvaluator(ground_truth_path=gt_path)
        result = ev.evaluate_audit_session(findings=findings, tested_paths=tested_paths)
        return result.total_ground_truth, result.tested_endpoints_count
    except Exception:
        return 0, 0


def _execute(run: AuditRun, preset: Optional[str]) -> None:
    """Run the full audit, forwarding every event into the run's queue."""
    controller: Optional[AgentController] = None
    try:
        # Configure target + credentials (same defaults as the CLI).
        config.base_url = run.base_url
        if preset == "juice":
            config.load_benchmark_defaults()
        config.login_endpoint = None  # auto-discover the auth endpoint (no hardcode)

        controller = AgentController(base_url=run.base_url)

        run.emit(AuditEvent(type="phase", timestamp=datetime.now().isoformat(),
                            data={"phase": "discovery", "message": "Discovering target endpoints..."}))
        discovered = controller.discovery.discover(verify_live=True)
        run.emit(AuditEvent(type="discovery_done", timestamp=datetime.now().isoformat(),
                            data={"count": len(discovered)}))

        report = controller.run_audit(max_steps=run.max_steps, on_event=run.emit)

        # Ground-truth coverage (Rumusan Masalah 1): tested endpoints / total GT endpoints.
        gt_total, gt_matched = _coverage(run.base_url, report.tested_paths, report.findings)
        run.emit(AuditEvent(type="evaluation", timestamp=datetime.now().isoformat(),
                            data={"tested_count": len(report.tested_paths),
                                  "gt_total": gt_total, "gt_matched": gt_matched,
                                  "coverage_pct": round(gt_matched / gt_total * 100, 1) if gt_total else 0.0}))

        run.summary = {
            "total_steps": report.total_steps,
            "tested_count": len(report.tested_paths),
            "findings_total": len(report.findings),
            "coverage_pct": round(gt_matched / gt_total * 100, 1) if gt_total else 0.0,
            "findings": [
                {
                    "scenario": f.get("scenario"),
                    "target_url": f.get("target_url"),
                    "verdict": f.get("verdict"),
                    "evidence": f.get("evidence"),
                    "confidence": f.get("confidence"),
                    "poc": f.get("poc"),
                }
                for f in report.findings
            ],
        }
        run.finish()
    except Exception as exc:  # surface the failure to the UI, never hang the stream
        run.status = "error"
        run.error = str(exc)
        run.emit(AuditEvent(type="error", timestamp=datetime.now().isoformat(),
                            data={"message": str(exc)}))
        run.finish()
    finally:
        if controller is not None:
            try:
                controller.session_manager.close()
                controller.runner.close()
            except Exception:
                pass


# --------------------------------------------------------------------------- #
# Routes
# --------------------------------------------------------------------------- #
@app.get("/", response_class=HTMLResponse)
def index() -> str:
    with open(os.path.join(HERE, "index.html"), "r", encoding="utf-8") as f:
        return f.read()


@app.get("/api/config")
def get_config() -> JSONResponse:
    """Defaults for the dashboard form (set from CLI flags in main())."""
    return JSONResponse(_defaults)


@app.post("/api/run")
def start_run(req: RunRequest) -> JSONResponse:
    run_id = uuid.uuid4().hex[:12]
    run = AuditRun(run_id, req.url, req.max_steps)
    with _lock:
        _runs[run_id] = run
    threading.Thread(target=_execute, args=(run, req.preset), daemon=True).start()
    return JSONResponse({"run_id": run_id, "status": "running"})


@app.get("/api/status/{run_id}")
def status(run_id: str) -> JSONResponse:
    run = _runs.get(run_id)
    if run is None:
        return JSONResponse({"error": "unknown run_id"}, status_code=404)
    return JSONResponse({
        "run_id": run_id, "status": run.status, "error": run.error,
        "events_seen": len(run.history), "summary": run.summary,
    })


@app.get("/stream/{run_id}")
def stream(run_id: str) -> StreamingResponse:
    """SSE endpoint: stream events from the run's history, then live ones until it ends."""
    run = _runs.get(run_id)
    if run is None:
        return JSONResponse({"error": "unknown run_id"}, status_code=404)

    def event_generator():
        cursor = 0
        while True:
            # Drain everything appended since we last looked.
            while cursor < len(run.history):
                yield f"data: {json.dumps(run.history[cursor])}\n\n"
                cursor += 1
            # Nothing new: if the run is over, close; otherwise wait for a wakeup.
            if run.status != "running" and cursor >= len(run.history):
                yield "event: end\ndata: {}\n\n"
                break
            run.events.get()  # block until emit()/finish() wakes us

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


def main() -> None:
    ap = argparse.ArgumentParser(description="Agentic BAC Tester — live web dashboard")
    ap.add_argument("--host", default="127.0.0.1", help="dashboard bind host")
    ap.add_argument("--port", type=int, default=8080, help="dashboard port")
    ap.add_argument("--url", default="http://localhost:3000", help="default target URL shown in the form")
    ap.add_argument("--max-steps", type=int, default=8, help="default max steps shown in the form")
    ap.add_argument("--preset", default="juice", help="default credential preset (juice | none)")
    args = ap.parse_args()

    # Pre-fill the dashboard form with these values (the UI can still change them).
    _defaults.update(url=args.url, max_steps=args.max_steps, preset=args.preset)

    import uvicorn
    print(f"\n  🛡️  Live dashboard : http://{args.host}:{args.port}")
    print(f"  🎯 Default target : {args.url}  (preset: {args.preset}, max steps: {args.max_steps})\n")
    uvicorn.run(app, host=args.host, port=args.port, log_level="warning")


if __name__ == "__main__":
    main()
