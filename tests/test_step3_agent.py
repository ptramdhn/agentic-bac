"""
Pytest suite for Langkah 3 (Agentic AI Brain & Planner).

Converted from the original manual ``main()`` end-to-end script into real pytest tests.

Strategy for hermetic, deterministic testing of an *agentic* loop:
  * The **LLM is scripted** (a fake client returns pre-built ``LLMResponse`` objects),
    so the ReAct reasoning is reproducible and costs zero tokens offline.
  * The **tools are real**: every tool the scripted agent invokes runs the genuine
    ``ToolExecutor`` -> deterministic runner -> semantic analyzer -> PoC generator
    against an in-process mock HTTP server.

This proves the *orchestration* logic (tool dispatch, finding capture, coverage
accounting, report export) without depending on a live LLM or lab.

An opt-in `@pytest.mark.live` test exercises the real 9router gateway end-to-end
(run with: ``pytest tests/ -m live``).

Author: Aditya Putra Ramadhan (NIM: 11230910000016)
"""

import json
import os
import types

import pytest

from agent.llm_client import LLMClient, LLMResponse


# --------------------------------------------------------------------------- #
# Scripted LLM double
# --------------------------------------------------------------------------- #
class ScriptedLLM:
    """Returns pre-built LLMResponse objects in order; ignores inputs."""

    def __init__(self, responses):
        self._responses = list(responses)
        self.calls = 0
        self.seen_message_counts = []
        self.seen_tools = []   # set nama tool yang ditawarkan tiap panggilan

    def chat_completion(self, messages, tools=None, temperature=0.2):
        self.seen_message_counts.append(len(messages))
        self.seen_tools.append({(t.get("function") or {}).get("name") for t in (tools or [])})
        idx = min(self.calls, len(self._responses) - 1)
        self.calls += 1
        return self._responses[idx]


def _tool_call(call_id, name, arguments):
    return {
        "id": call_id,
        "type": "function",
        "function": {"name": name, "arguments": json.dumps(arguments)},
    }


def _resp(content=None, tool_calls=None, reasoning=None, provider="9router", model="god-auto"):
    return LLMResponse(
        content=content,
        reasoning_content=reasoning,
        model_used=model,
        provider=provider,
        tool_calls=tool_calls,
        finish_reason="tool_calls" if tool_calls else "stop",
        timestamp="2026-01-01T00:00:00",
    )


# =========================================================================== #
# Unit tests — pure helpers
# =========================================================================== #
def test_extract_tested_path_normalizes_variants():
    from agent.controller import AgentController

    f = AgentController._extract_tested_path
    assert f("test_horizontal_idor", {"path_template": "/rest/basket/{id}", "method": "GET"}) == "GET /rest/basket/{id}"
    assert f("test_horizontal_idor", {"path_template": "/rest/basket/:id"}) == "GET /rest/basket/{id}"
    assert f("test_horizontal_idor", {"path_template": "http://localhost:3000/rest/basket/{id}"}) == "GET /rest/basket/{id}"
    assert f("test_vertical_access", {"endpoint_path": "/api/Users", "method": "POST"}) == "POST /api/Users"
    assert f("discover_target_endpoints", {}) is None
    assert f("harvest_user_sessions", {}) is None


def test_compact_messages_prunes_long_history(patched_config):
    from agent.controller import AgentController

    controller = AgentController()
    base = [
        {"role": "system", "content": "SYS"},
        {"role": "user", "content": "TASK"},
    ]
    # Simulate 5 assistant+tool turn blocks (well over the pruning threshold)
    for i in range(5):
        base.append({"role": "assistant", "content": f"step {i}"})
        base.append({"role": "tool", "tool_call_id": f"c{i}", "name": "x", "content": "{}"})

    condensed = controller._build_compact_messages(base)
    assert len(condensed) < len(base), "long history must be condensed"
    assert condensed[0]["role"] == "system"
    assert condensed[1]["role"] == "user"
    # Keeps a progress note and only the most recent turns
    assert any("Context Progress" in (m.get("content") or "") for m in condensed)


# =========================================================================== #
# Unit tests — LLM client (offline)
# =========================================================================== #
def _all_keys(monkeypatch):
    monkeypatch.setenv("NINEROUTER_API_KEY", "test-key")
    monkeypatch.setenv("ZAI_API_KEY", "test-key")
    monkeypatch.setenv("NVIDIA_NIM_API_KEY", "test-key")
    monkeypatch.setenv("GROQ_API_KEY", "test-key")


def test_llm_pipeline_has_9router_as_primary(monkeypatch):
    """BAB III alignment: 9router god-auto must be the PRIMARY engine."""
    _all_keys(monkeypatch)
    client = LLMClient()
    assert client.model_pipeline[0]["provider"] == "9router"
    assert client.model_pipeline[0]["model_id"] == "god-auto"
    providers = [p["provider"] for p in client.model_pipeline]
    assert providers[0] == "9router"
    # Documented fallback chain present
    assert "Z.ai" in providers and "NVIDIA-NIM" in providers and "GroqCloud" in providers


def _fake_openai(response):
    return types.SimpleNamespace(
        chat=types.SimpleNamespace(completions=types.SimpleNamespace(create=lambda **kw: response))
    )


def test_llm_client_parses_content_reasoning_and_tools(monkeypatch):
    _all_keys(monkeypatch)
    client = LLMClient()

    message = types.SimpleNamespace(
        content="Final synthesis.",
        reasoning_content="I reasoned about IDOR.",
        tool_calls=[
            types.SimpleNamespace(
                id="call_1", type="function",
                function=types.SimpleNamespace(name="discover_target_endpoints", arguments="{}"),
            )
        ],
    )
    response = types.SimpleNamespace(
        choices=[types.SimpleNamespace(message=message, finish_reason="tool_calls")]
    )
    # The pipeline captures client references at construction time, so patch the
    # pipeline entries directly (reassigning .router_client would have no effect).
    fake = _fake_openai(response)
    for item in client.model_pipeline:
        item["client"] = fake

    result = client.chat_completion(messages=[{"role": "user", "content": "hi"}], tools=[{"type": "function"}])

    assert result.provider == "9router"
    assert result.model_used == "god-auto"
    assert result.content == "Final synthesis."
    assert result.reasoning_content == "I reasoned about IDOR."
    assert result.tool_calls[0]["function"]["name"] == "discover_target_endpoints"
    assert client.get_audit_trail()[-1]["status"] == "SUCCESS"


def test_llm_client_falls_back_then_raises(monkeypatch):
    _all_keys(monkeypatch)
    client = LLMClient()

    def _boom(**kwargs):
        raise RuntimeError("provider down")

    failing = types.SimpleNamespace(
        chat=types.SimpleNamespace(completions=types.SimpleNamespace(create=_boom))
    )
    for item in client.model_pipeline:
        item["client"] = failing

    with pytest.raises(RuntimeError, match="All LLM models"):
        client.chat_completion(messages=[{"role": "user", "content": "hi"}])

    statuses = [e["status"] for e in client.get_audit_trail()]
    assert statuses.count("FAILED") == len(client.model_pipeline)


def test_llm_client_retries_transient_then_succeeds(monkeypatch):
    """
    A transient gateway error (410/429/5xx) must be RETRIED on the same provider before
    giving up — critical for a single-provider (9router-only) deployment where a momentary
    blip would otherwise abort the whole audit.
    """
    _all_keys(monkeypatch)
    client = LLMClient()
    client.MAX_TRANSIENT_RETRIES = 3
    monkeypatch.setattr("agent.llm_client.time.sleep", lambda s: None)  # no real waiting

    calls = {"n": 0}

    def _flaky(**kwargs):
        calls["n"] += 1
        if calls["n"] < 3:
            raise RuntimeError("Error code: 410 - [410]: HTTP 410")
        msg = types.SimpleNamespace(content="ok", tool_calls=None, reasoning_content=None)
        return types.SimpleNamespace(choices=[types.SimpleNamespace(message=msg, finish_reason="stop")])

    flaky = types.SimpleNamespace(chat=types.SimpleNamespace(completions=types.SimpleNamespace(create=_flaky)))
    client.model_pipeline = [{"name": "9router/god-auto", "model_id": "god-auto",
                              "provider": "9router", "client": flaky, "role": "primary"}]

    res = client.chat_completion(messages=[{"role": "user", "content": "hi"}])
    assert res.content == "ok"
    assert calls["n"] == 3, "transient error must be retried until success"


def test_llm_client_does_not_retry_permanent_error(monkeypatch):
    """A permanent error (401 auth) must fail fast — no pointless retries."""
    _all_keys(monkeypatch)
    client = LLMClient()
    monkeypatch.setattr("agent.llm_client.time.sleep", lambda s: None)

    calls = {"n": 0}

    def _denied(**kwargs):
        calls["n"] += 1
        raise RuntimeError("Error code: 401 - Unauthorized")

    denied = types.SimpleNamespace(chat=types.SimpleNamespace(completions=types.SimpleNamespace(create=_denied)))
    client.model_pipeline = [{"name": "9router/god-auto", "model_id": "god-auto",
                              "provider": "9router", "client": denied, "role": "primary"}]

    with pytest.raises(RuntimeError):
        client.chat_completion(messages=[{"role": "user", "content": "hi"}])
    assert calls["n"] == 1, "permanent error must NOT be retried"


# =========================================================================== #
# End-to-end agent loop (scripted LLM + real tools + mock server)
# =========================================================================== #
def test_agent_loop_harvests_finds_and_reports(patched_config, mock_server):
    """Full ReAct cycle: discover sessions -> confirm IDOR -> final answer -> export."""
    from agent.controller import AgentController

    # The victim's basket leaks real JSON when requested with user_a's token, but is
    # auth-gated (401 without a token) — so the anonymous baseline stays meaningful.
    mock_server.add_handler("GET", "/rest/basket/2", lambda req: (
        {"status": 401, "content_type": "application/json", "body": {"error": "Unauthorized"}}
        if not (req.get("headers") or {}).get("authorization") else
        {"status": 200, "content_type": "application/json",
         "body": {"status": "success", "data": {"id": 2, "UserId": 3, "Products": [{"id": 4}]}}}
    ))

    controller = AgentController(base_url=mock_server.base_url)
    controller.llm_client = ScriptedLLM([
        _resp(tool_calls=[_tool_call("c1", "harvest_user_sessions", {})], reasoning="Auth first."),
        _resp(tool_calls=[_tool_call("c2", "test_horizontal_idor", {
            "path_template": "/rest/basket/{id}", "acting_user": "user_a",
            "target_owner": "user_b", "object_id": 2, "method": "GET",
        })], reasoning="Probe victim basket."),
        _resp(content="Audit complete: 1 IDOR confirmed.", reasoning="Summarize."),
    ])

    report = controller.run_audit(max_steps=5)

    assert report.total_steps == 3
    assert len(report.findings) == 1
    finding = report.findings[0]
    assert finding["scenario"] == "Horizontal IDOR"
    assert finding["verdict"] == "VULNERABLE"
    assert finding["poc"] is not None
    # Real coverage accounting (Rumusan Masalah 1)
    assert "GET /rest/basket/{id}" in report.tested_paths
    # The final synthesis came through
    assert "Audit complete" in report.summary


def test_succeeded_one_shot_tool_removed_from_tool_menu(patched_config, mock_server):
    """Hard guard: setelah harvest_user_sessions SUKSES, ia tak lagi ditawarkan ke LLM di langkah
    berikutnya -> agent tak bisa membuang step budget memanggilnya ulang (cegah collapse loop recon)."""
    from agent.controller import AgentController

    controller = AgentController(base_url=mock_server.base_url)
    controller.llm_client = ScriptedLLM([
        _resp(tool_calls=[_tool_call("c1", "harvest_user_sessions", {})], reasoning="Auth dulu."),
        _resp(content="Selesai.", reasoning="Stop."),
    ])
    controller.run_audit(max_steps=4)

    seen = controller.llm_client.seen_tools
    assert "harvest_user_sessions" in seen[0], "langkah 1 harus menawarkan harvest"
    assert "harvest_user_sessions" not in seen[1], \
        "langkah 2 TIDAK boleh menawarkan harvest (sudah sukses) — cegah budget terbuang"


def test_agent_loop_immediate_final_answer(patched_config, mock_server):
    from agent.controller import AgentController

    controller = AgentController(base_url=mock_server.base_url)
    controller.llm_client = ScriptedLLM([_resp(content="Nothing to audit.", reasoning="No target.")])

    report = controller.run_audit(max_steps=5)
    assert report.total_steps == 1
    assert report.findings == []
    assert "Nothing to audit" in report.summary


def test_agent_report_export_writes_files(patched_config, mock_server, tmp_path):
    from agent.controller import AgentController

    controller = AgentController(base_url=mock_server.base_url)
    controller.llm_client = ScriptedLLM([_resp(content="Done.", reasoning="x")])
    report = controller.run_audit(max_steps=2)

    json_path = tmp_path / "audit.json"
    md_path = tmp_path / "audit.md"
    controller.export_report(report, str(json_path), str(md_path))

    assert json_path.exists() and md_path.exists()
    data = json.loads(json_path.read_text(encoding="utf-8"))
    assert data["total_steps"] == 1
    assert "Agentic AI BAC Security Audit Report" in md_path.read_text(encoding="utf-8")


def test_agent_tool_executor_rejects_unknown_tool(patched_config, mock_server):
    """A hallucinated tool name must return a structured ERROR, not crash the loop."""
    from agent.controller import AgentController

    controller = AgentController(base_url=mock_server.base_url)
    controller.llm_client = ScriptedLLM([
        _resp(tool_calls=[_tool_call("c1", "explode_target", {"x": 1})], reasoning="bad"),
        _resp(content="Recovered.", reasoning="ok"),
    ])

    report = controller.run_audit(max_steps=3)
    # No findings, but the loop survived and produced a final answer
    assert report.findings == []
    assert report.steps[0].tool_results[0]["output"]["status"] == "ERROR"


# =========================================================================== #
# Observability pipe — live event stream (on_event observer)
# =========================================================================== #
def test_run_audit_emits_ordered_event_stream(patched_config, mock_server):
    """
    The controller must publish a structured event stream describing the ReAct loop,
    so a live UI can render the agent as it works. This is the contract the browser
    dashboard (and the terminal live_demo) subscribes to.
    """
    from agent.controller import AgentController

    mock_server.add_handler("GET", "/rest/basket/2", lambda req: (
        {"status": 401, "content_type": "application/json", "body": {"error": "Unauthorized"}}
        if not (req.get("headers") or {}).get("authorization") else
        {"status": 200, "content_type": "application/json",
         "body": {"status": "success", "data": {"id": 2, "UserId": 3}}}
    ))

    controller = AgentController(base_url=mock_server.base_url)
    controller.llm_client = ScriptedLLM([
        _resp(tool_calls=[_tool_call("c1", "test_horizontal_idor", {
            "path_template": "/rest/basket/{id}", "acting_user": "user_a",
            "target_owner": "user_b", "object_id": 2, "method": "GET",
        })], reasoning="Probe victim basket."),
        _resp(content="Audit complete.", reasoning="Summarize."),
    ])

    events = []
    report = controller.run_audit(max_steps=4, on_event=events.append)

    types = [e.type for e in events]
    # Lifecycle is bracketed and ordered
    assert types[0] == "audit_start"
    assert types[-1] == "audit_end"
    assert "step_start" in types and "step_end" in types
    # The reasoning + action + observation triple is present
    assert "reasoning" in types
    assert "tool_call" in types
    assert "tool_result" in types
    assert "finding" in types, "a confirmed IDOR must emit a finding event"

    # Events carry real payloads, not placeholders
    reason = next(e for e in events if e.type == "reasoning")
    assert "Probe victim basket" in (reason.data.get("reasoning") or "")
    call = next(e for e in events if e.type == "tool_call")
    assert call.data["tool"] == "test_horizontal_idor"
    result = next(e for e in events if e.type == "tool_result")
    assert result.data["is_vulnerable"] is True
    assert result.data["tested_count"] >= 1
    end = events[-1]
    assert end.data["tested_count"] == len(report.tested_paths)


def test_run_audit_without_observer_is_unchanged(patched_config, mock_server):
    """Passing no on_event must behave exactly as before (backward compatible)."""
    from agent.controller import AgentController

    controller = AgentController(base_url=mock_server.base_url)
    controller.llm_client = ScriptedLLM([_resp(content="Nothing to audit.", reasoning="x")])
    report = controller.run_audit(max_steps=2)  # no on_event
    assert report.total_steps == 1
    assert "Nothing to audit" in report.summary


def test_broken_observer_never_aborts_audit(patched_config, mock_server):
    """A faulty UI observer must not crash the audit — events are best-effort."""
    from agent.controller import AgentController

    controller = AgentController(base_url=mock_server.base_url)
    controller.llm_client = ScriptedLLM([_resp(content="Done.", reasoning="x")])

    def _boom(_event):
        raise RuntimeError("UI exploded")

    report = controller.run_audit(max_steps=2, on_event=_boom)
    assert report.total_steps == 1
    assert "Done." in report.summary


# =========================================================================== #
# Coverage-closure contract — no concluding with an unfinished worklist
# =========================================================================== #
def test_agent_is_pushed_back_when_concluding_with_untested_endpoints(patched_config, mock_server):
    """
    Regression (live bug 2026-10-02): the agent sometimes emitted FINAL_ANSWER at step 7
    of 12, leaving endpoints untested (coverage 50% instead of 80%). The controller must
    REFUSE that conclusion while the deterministic worklist still has untested endpoints,
    and force another tool call.
    """
    from agent.controller import AgentController

    mock_server.add_json("GET", "/api/Users",
                         {"status": "success", "data": [{"id": 1, "email": "a@b.c"}]})

    controller = AgentController(base_url=mock_server.base_url)
    # Seed a worklist with one endpoint, so coverage is genuinely incomplete.
    controller.coverage.seed_from_discovery([
        {"id": "D1", "method": "GET", "path": "/api/Users", "param": None, "category": "api_route"},
    ])
    controller.llm_client = ScriptedLLM([
        # Step 1: model tries to conclude immediately -> must be pushed back.
        _resp(content="All done, nothing to test.", reasoning="lazy"),
        # Step 2: after the nudge, it tests the endpoint.
        _resp(tool_calls=[_tool_call("c1", "test_vertical_access",
                                     {"endpoint_path": "/api/Users", "low_priv_user": "user_a", "method": "GET"})],
              reasoning="test it"),
        # Step 3: now the worklist is closed -> conclusion accepted.
        _resp(content="Audit complete.", reasoning="wrap up"),
    ])

    events = []
    report = controller.run_audit(max_steps=6, on_event=events.append)

    # The push-back happened...
    assert any(e.type == "closure_nudge" for e in events), "agent must be nudged, not allowed to stop early"
    # ...and the endpoint actually got tested as a result.
    assert "GET /api/Users" in report.tested_paths
    assert report.total_steps >= 3


def test_agent_may_conclude_when_worklist_is_closed(patched_config, mock_server):
    """When every discovered endpoint (incl. method variants) is tested, FINAL_ANSWER is accepted."""
    from agent.controller import AgentController

    controller = AgentController(base_url=mock_server.base_url)
    controller.coverage.seed_from_discovery([
        {"id": "D1", "method": "GET", "path": "/api/Users", "param": None, "category": "api_route"},
    ])
    # Close the ENTIRE worklist, including any generic method variants.
    for ep in list(controller.coverage._endpoints):
        controller.coverage.record_tested(f"{ep['method']} {ep['path']}")
    controller.llm_client = ScriptedLLM([_resp(content="Nothing left.", reasoning="done")])

    events = []
    report = controller.run_audit(max_steps=5, on_event=events.append)

    assert not any(e.type == "closure_nudge" for e in events)
    assert report.total_steps == 1


# =========================================================================== #
# Live end-to-end (opt-in): real 9router gateway
# =========================================================================== #
@pytest.mark.live
def test_live_9router_gateway_responds(nine_router_available):
    """Smoke-test the real LLM gateway end-to-end (run with: pytest -m live)."""
    client = LLMClient()
    result = client.chat_completion(
        messages=[{"role": "user", "content": "Reply with the single word: SIAP"}],
        temperature=0.0,
    )
    assert result.model_used, "gateway must report the model actually used"
    assert result.provider, "gateway must report the provider"
    assert (result.content or result.reasoning_content), "gateway must return some content"
