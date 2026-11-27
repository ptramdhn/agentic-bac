"""
Hermetic tests for the live web dashboard (Tahap 2 + 3).

These validate the *web plumbing* — route wiring, SSE framing, run registry, and the
late-join replay buffer — WITHOUT a live target or a real LLM. The audit itself is
replaced by a scripted emitter so the stream can be asserted deterministically.

The heavy ReAct logic is already covered by tests/test_step3_agent.py; here we only
prove the transport that carries it to the browser.

Author: Aditya Putra Ramadhan (NIM: 11230910000016)
"""

import json
import os
import sys

import pytest

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from fastapi.testclient import TestClient

from datetime import datetime
from web.app import app, AuditRun, _runs
from agent.controller import AuditEvent


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
def _fresh_run(run_id="test-run", url="http://localhost:3000", max_steps=3) -> AuditRun:
    run = AuditRun(run_id, url, max_steps)
    _runs[run_id] = run
    return run


def _sse_data_lines(raw: str):
    """Parse SSE text into the list of decoded JSON event payloads (ignoring the end marker)."""
    out = []
    for line in raw.splitlines():
        if line.startswith("data: "):
            body = line[len("data: "):].strip()
            if body:
                payload = json.loads(body)
                if payload:  # skip the empty {} that terminates the stream
                    out.append(payload)
    return out


# --------------------------------------------------------------------------- #
# Static UI
# --------------------------------------------------------------------------- #
def test_index_serves_dashboard_html():
    client = TestClient(app)
    r = client.get("/")
    assert r.status_code == 200
    assert "Agentic BAC Tester" in r.text
    assert "EventSource" in r.text, "dashboard must open an SSE stream"
    assert "/api/run" in r.text


def test_config_endpoint_returns_form_defaults():
    """The CLI flags (--url/--max-steps/--preset) pre-fill the dashboard form via /api/config."""
    client = TestClient(app)
    r = client.get("/api/config")
    assert r.status_code == 200
    cfg = r.json()
    assert set(cfg) >= {"url", "max_steps", "preset"}


# --------------------------------------------------------------------------- #
# Run registry & status
# --------------------------------------------------------------------------- #
def test_status_unknown_run_returns_404():
    client = TestClient(app)
    r = client.get("/api/status/does-not-exist")
    assert r.status_code == 404


def test_audit_run_emits_and_buffers_events():
    run = AuditRun("r1", "http://localhost:3000", 3)
    ev = AuditEvent(type="tool_call", timestamp=datetime.now().isoformat(), step=1, data={"tool": "x"})
    run.emit(ev)
    assert len(run.history) == 1
    assert run.history[0]["type"] == "tool_call"
    assert run.events.qsize() == 1


def test_audit_run_finish_pushes_sentinel():
    run = AuditRun("r2", "http://localhost:3000", 1)
    run.finish()
    assert run.status == "done"
    assert run.events.get() is None  # sentinel closes subscribers


# --------------------------------------------------------------------------- #
# SSE transport
# --------------------------------------------------------------------------- #
def test_stream_replays_history_then_closes():
    """
    A client that connects AFTER the run finished must still receive every event
    (replay buffer), then an 'end' marker — this is what makes late joins work.
    """
    run = _fresh_run("r3")
    for i in (1, 2):
        run.emit(AuditEvent(type="step_start", timestamp=datetime.now().isoformat(),
                            step=i, data={"max_steps": 3}))
    run.finish()

    client = TestClient(app)
    with client.stream("GET", "/stream/r3") as resp:
        assert resp.status_code == 200
        raw = "".join(resp.iter_text())

    payloads = _sse_data_lines(raw)
    types = [p.get("type") for p in payloads]
    assert types == ["step_start", "step_start"]
    assert "event: end" in raw, "stream must signal completion"


def test_stream_unknown_run_returns_404():
    client = TestClient(app)
    r = client.get("/stream/nope")
    assert r.status_code == 404


def test_run_endpoint_requires_valid_payload():
    client = TestClient(app)
    r = client.post("/api/run", json={"max_steps": "not-a-number"})
    assert r.status_code == 422, "malformed payload must be rejected by validation"
