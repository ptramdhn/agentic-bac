"""
Agent Controller and Orchestrator for Agentic BAC Tester.
Executes autonomous ReAct loop with multi-provider LLM auto-fallback and logs full reasoning audit trail.
"""

import os
import json
import logging
from datetime import datetime
from typing import Dict, Any, List, Optional, Callable
from pydantic import BaseModel

from core.config import config
from core.session_manager import SessionManager
from core.runner import DeterministicRunner
from core.discovery import EndpointDiscovery
from agent.llm_client import LLMClient
from agent.tools import TOOL_DEFINITIONS, ToolExecutor
from agent.prompts import AGENT_SYSTEM_PROMPT, AGENT_TASK_PROMPT
from agent.coverage import CoverageTracker

logger = logging.getLogger("AgentController")


class AuditStep(BaseModel):
    step_number: int
    timestamp: str
    model_used: str
    provider: str
    backend_model: Optional[str] = None
    temperature: Optional[float] = None
    reasoning: Optional[str] = None
    action_type: str  # "TOOL_CALL" or "FINAL_ANSWER"
    tool_calls: Optional[List[Dict[str, Any]]] = None
    tool_results: Optional[List[Dict[str, Any]]] = None
    content: Optional[str] = None


class AuditEvent(BaseModel):
    """
    A single structured event emitted while the agent runs.

    This is the "observability pipe": the controller already produces every piece of
    this information (reasoning, tool calls, results, progress), but until now it only
    went to ``logger.info``. Emitting events lets a live UI (browser/SSE, TUI, tests)
    render the ReAct loop as it happens — without changing any audit behaviour.
    """
    type: str                      # audit_start | step_start | reasoning | tool_call | tool_result | finding | step_end | audit_end | error
    timestamp: str
    step: Optional[int] = None
    data: Dict[str, Any] = {}


class AuditSessionReport(BaseModel):
    start_time: str
    end_time: str
    target_url: str
    total_steps: int
    steps: List[AuditStep]
    findings: List[Dict[str, Any]] = []
    summary: str
    # Every concrete endpoint path/method actually exercised by the runner during this session.
    # Used to compute a REAL Endpoint Coverage Rate (not an assumed 100%).
    tested_paths: List[str] = []

class AgentController:
    def __init__(
        self,
        base_url: Optional[str] = None,
        swagger_path: Optional[str] = None,
        env_path: Optional[str] = None
    ):
        self.base_url = base_url or config.base_url
        self.session_manager = SessionManager(base_url=self.base_url)
        self.runner = DeterministicRunner(session_manager=self.session_manager)
        self.discovery = EndpointDiscovery(base_url=self.base_url, swagger_path=swagger_path)
        self.tool_executor = ToolExecutor(
            session_manager=self.session_manager,
            runner=self.runner,
            discovery=self.discovery
        )
        self.llm_client = LLMClient(env_path=env_path)
        self.audit_steps: List[AuditStep] = []
        self.findings: List[Dict[str, Any]] = []
        # Concrete endpoints exercised by the runner this session (for real coverage computation)
        self.tested_paths: List[str] = []
        # Deterministic checklist that drives the coverage-closure loop.
        self.coverage = CoverageTracker()

    @staticmethod
    def _extract_tested_path(tool_name: str, args: Dict[str, Any]) -> Optional[str]:
        """
        Derive the concrete endpoint path (as exercised) from a tool invocation,
        so the evaluator can compute a genuine Endpoint Coverage Rate.
        Returns a normalized path string like 'GET /api/stocks/3'.
        """
        method = str(args.get("method", "GET")).upper()
        if tool_name == "test_horizontal_idor":
            raw = args.get("path_template")
        elif tool_name in ("test_vertical_access", "test_unauthenticated_access",
                            "test_parameter_tampering", "test_response_consistency"):
            raw = args.get("endpoint_path") or args.get("path_template")
        else:
            return None
        if not raw:
            return None
        # Normalize template placeholders to {id} so it can be matched against ground truth
        import re as _re
        norm = _re.sub(r"\{[a-zA-Z0-9_-]+\}|:[a-zA-Z0-9_-]+", "{id}", str(raw))
        if "://" in norm:
            norm = "/" + "/".join(norm.split("/")[3:])
        return f"{method} {norm}"

    def _build_compact_messages(self, base_messages: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Maintains a rolling context window so accumulated tool responses do not exceed LLM token quotas.
        Preserves system prompt, initial task prompt, and the most recent interaction turns with matching tool calls.
        """
        if len(base_messages) <= 5:
            return base_messages

        system_msg = base_messages[0]
        initial_user_msg = base_messages[1]

        # Group turns starting from assistant calls
        turns = []
        i = 2
        while i < len(base_messages):
            msg = base_messages[i]
            if msg.get("role") == "assistant":
                turn_block = [msg]
                i += 1
                while i < len(base_messages) and base_messages[i].get("role") == "tool":
                    turn_block.append(base_messages[i])
                    i += 1
                turns.append(turn_block)
            else:
                turns.append([msg])
                i += 1

        # Keep only the last 2 turns, condensing earlier steps
        if len(turns) > 2:
            pruned_turns = turns[-2:]
            note = {
                "role": "user",
                "content": f"[Context Progress: Prior reconnaissance steps completed. Total verified vulnerabilities so far: {len(self.findings)}.]"
            }
            condensed = [system_msg, initial_user_msg, note]
            for t in pruned_turns:
                condensed.extend(t)
            return condensed

        return base_messages

    def _emit(self, on_event: Optional[Callable[[AuditEvent], None]], type_: str, step: Optional[int] = None, **data: Any) -> None:
        """Publish a structured event to the observer (if any). Never lets a UI error break the audit."""
        if on_event is None:
            return
        try:
            on_event(AuditEvent(type=type_, timestamp=datetime.now().isoformat(), step=step, data=data))
        except Exception as exc:  # a broken observer must never abort the audit
            logger.warning(f"Event observer raised on '{type_}' (ignored): {exc}")

    def run_audit(self, max_steps: int = 8, on_event: Optional[Callable[[AuditEvent], None]] = None) -> AuditSessionReport:
        """
        Execute the autonomous security audit workflow.

        ``on_event`` is an optional observer callback receiving :class:`AuditEvent`
        objects as the ReAct loop progresses (reasoning, tool calls, results, progress).
        It is purely additive — passing ``None`` (the default) reproduces the exact
        previous behaviour. A live UI subscribes here; tests assert on the stream.
        """
        start_time = datetime.now().isoformat()
        logger.info(f"Starting Agentic BAC Security Audit against {self.base_url} (Max steps: {max_steps})...")

        # Seed the coverage worklist from any discovery already performed before the loop
        # (main.py / the web app run discovery up-front). The discovery TOOL also seeds it,
        # but pre-seeding guarantees the checklist exists even if the agent skips that tool.
        if not self.coverage.is_seeded() and getattr(self.discovery, "discovered", None):
            self.coverage.seed_from_discovery(self.discovery.discovered)

        self._emit(on_event, "audit_start", target_url=self.base_url, max_steps=max_steps,
                   coverage=self.coverage.summary() if self.coverage.is_seeded() else None)

        messages: List[Dict[str, Any]] = [
            {"role": "system", "content": AGENT_SYSTEM_PROMPT},
            {"role": "user", "content": AGENT_TASK_PROMPT}
        ]

        final_summary = ""
        # How many times the agent may be pushed back for trying to conclude with an
        # unfinished worklist. Bounded so a stubborn model cannot loop forever.
        MAX_CLOSURE_NUDGES = 4
        closure_nudges = 0

        # Idempotent, expensive setup tools: once each has SUCCEEDED, re-invoking it is
        # pure waste (re-crawling the target / re-authenticating) and eats the step budget.
        # We short-circuit repeats with a clear message so the agent moves on. This is a
        # generic efficiency guard — no target knowledge.
        ONE_SHOT_TOOLS = {"discover_target_endpoints", "harvest_user_sessions"}
        done_once: set = set()

        for step in range(1, max_steps + 1):
            logger.info(f"--- Executing Step {step}/{max_steps} ---")
            self._emit(on_event, "step_start", step=step, max_steps=max_steps)

            compact_messages = self._build_compact_messages(messages)

            # Coverage-closure loop: inject the up-to-date, deterministic worklist as a
            # TRANSIENT message (not persisted to history) so the agent always sees exactly
            # what remains to be tested. This is what turns "pick endpoints freely" into
            # "systematically close the checklist".
            briefing = self.coverage.briefing()
            if briefing:
                compact_messages = compact_messages + [{"role": "user", "content": briefing}]

            # HARD GUARD (RENCANA-PERBAIKAN): setelah one-shot setup tool SUKSES, buang ia dari
            # menu tool yang ditawarkan ke LLM — agent jadi TAK BISA membuang step budget
            # memanggilnya ulang. Guard SKIPPED di bawah tetap ada sebagai backstop. Mencegah
            # collapse tipe "loop recon" (teramati 1x: 19 step terbuang di harvest SKIPPED ->
            # coverage 28.57%); guard SKIPPED lama bersifat soft (LLM bisa mengabaikannya).
            available_tools = [t for t in TOOL_DEFINITIONS
                               if t.get("function", {}).get("name") not in done_once]
            llm_resp = self.llm_client.chat_completion(
                messages=compact_messages,
                tools=available_tools,
                # temperature omitted on purpose -> uses the client's configured value
                # (TEMPERATURE env var), so a thesis can sweep it without code changes.
            )

            step_entry = AuditStep(
                step_number=step,
                timestamp=datetime.now().isoformat(),
                model_used=llm_resp.model_used,
                provider=llm_resp.provider,
                backend_model=llm_resp.backend_model,
                temperature=llm_resp.temperature,
                reasoning=llm_resp.reasoning_content,
                action_type="TOOL_CALL" if llm_resp.tool_calls else "FINAL_ANSWER",
                tool_calls=llm_resp.tool_calls,
                tool_results=[],
                content=llm_resp.content
            )

            # Surface the model's private reasoning (the "why" behind its next action)
            if llm_resp.reasoning_content or llm_resp.content:
                self._emit(
                    on_event, "reasoning", step=step,
                    model=llm_resp.model_used, provider=llm_resp.provider,
                    reasoning=llm_resp.reasoning_content,
                    content=llm_resp.content,
                )

            # Case 1: Model decided to invoke Tools
            if llm_resp.tool_calls:
                # Add assistant message with tool calls to conversation history
                assistant_msg = {
                    "role": "assistant",
                    "content": llm_resp.content or ""
                }
                # Format tool_calls for OpenAI message history
                assistant_msg["tool_calls"] = [
                    {
                        "id": tc["id"],
                        "type": "function",
                        "function": {
                            "name": tc["function"]["name"],
                            "arguments": tc["function"]["arguments"]
                        }
                    }
                    for tc in llm_resp.tool_calls
                ]
                messages.append(assistant_msg)

                # Execute each tool call
                for tc in llm_resp.tool_calls:
                    fn_name = tc["function"]["name"]
                    try:
                        args = json.loads(tc["function"]["arguments"])
                    except Exception:
                        args = {}

                    logger.info(f"Executing Tool: '{fn_name}' with args: {args}")
                    self._emit(on_event, "tool_call", step=step, tool=fn_name, args=args)

                    # Efficiency guard: skip a repeat of an already-succeeded one-shot tool.
                    if fn_name in ONE_SHOT_TOOLS and fn_name in done_once:
                        tool_output = {
                            "status": "SKIPPED",
                            "reason": (f"'{fn_name}' already completed successfully earlier this "
                                       f"session. Do NOT call it again — proceed to the COVERAGE "
                                       f"WORKLIST and test the remaining endpoints."),
                        }
                        step_entry.tool_results.append({"tool_name": fn_name, "output": tool_output})
                        self._emit(on_event, "tool_result", step=step, tool=fn_name,
                                   status_code=None, is_vulnerable=False,
                                   verdict="SKIPPED", evidence=tool_output["reason"],
                                   tested_path=None, tested_count=len(self.tested_paths),
                                   remaining=self.coverage.summary()["remaining"] if self.coverage.is_seeded() else None)
                        continue

                    tool_output = self.tool_executor.execute(fn_name, args)
                    step_entry.tool_results.append({
                        "tool_name": fn_name,
                        "output": tool_output
                    })

                    # Mark a one-shot tool as done once it has genuinely succeeded.
                    if fn_name in ONE_SHOT_TOOLS and tool_output.get("status") == "SUCCESS":
                        done_once.add(fn_name)

                    # Seed the coverage checklist from the discovery tool's own output.
                    if fn_name == "discover_target_endpoints":
                        found = tool_output.get("endpoints") or []
                        self.coverage.seed_from_discovery(found)
                        if found:
                            s = self.coverage.summary()
                            logger.info(
                                f"Coverage worklist seeded: {s['discovered']} endpoints "
                                f"({s['remaining']} to test)."
                            )
                            self._emit(on_event, "coverage_seeded", step=step, **s)

                    # Record the concrete endpoint exercised (canonicalised for coverage).
                    tested = self._extract_tested_path(fn_name, args)
                    canonical = self.coverage.record_tested(tested) if tested else None
                    if canonical and canonical not in self.tested_paths:
                        self.tested_paths.append(canonical)
                    # Real progress resets the nudge budget. Without this, a model that
                    # concluded once early on burns all its nudges before it ever reaches
                    # the high-value endpoints, and the audit then stops with most of the
                    # worklist untouched (observed: 116 endpoints left after 13 steps).
                    #
                    # "Progress" means an ENDPOINT-PROBING tool ran, not housekeeping.
                    # Counting discover_target_endpoints / harvest_user_sessions as progress
                    # let the model refresh its nudge budget indefinitely by re-running
                    # discovery while testing nothing (observed: nudges 1-4 burned across
                    # steps 16-20 with only one discovery step in between). Only test_* tools
                    # that actually reached the target count.
                    _is_test_tool = str(fn_name).startswith("test_")
                    _did_work = _is_test_tool and (tool_output.get("response_status_code") is not None
                                                   or tool_output.get("status") == "SUCCESS")
                    if canonical or _did_work:
                        closure_nudges = 0

                    self._emit(
                        on_event, "tool_result", step=step,
                        tool=fn_name,
                        target_url=tool_output.get("target_url"),
                        status_code=tool_output.get("response_status_code"),
                        is_vulnerable=bool(tool_output.get("is_vulnerable")),
                        verdict=tool_output.get("verdict"),
                        evidence=tool_output.get("evidence_summary"),
                        tested_path=canonical,
                        tested_count=len(self.tested_paths),
                        remaining=self.coverage.summary()["remaining"] if self.coverage.is_seeded() else None,
                    )

                    # Track confirmed vulnerabilities
                    if tool_output.get("is_vulnerable"):
                        finding_entry = {
                            "step": step,
                            "scenario": tool_output.get("scenario"),
                            "target_url": tool_output.get("target_url"),
                            "method": tool_output.get("method", "GET"),
                            "verdict": tool_output.get("verdict"),
                            "evidence": tool_output.get("evidence_summary"),
                            "confidence": tool_output.get("confidence_score"),
                            "poc": tool_output.get("poc")
                        }
                        if finding_entry not in self.findings:
                            self.findings.append(finding_entry)
                            logger.info(f"🚨 VULNERABILITY CONFIRMED: {tool_output.get('scenario')} on {tool_output.get('target_url')}")
                            self._emit(
                                on_event, "finding", step=step,
                                scenario=finding_entry["scenario"],
                                target_url=finding_entry["target_url"],
                                verdict=finding_entry["verdict"],
                                confidence=finding_entry["confidence"],
                                findings_total=len(self.findings),
                            )

                    # Append compact tool response message for LLM context (strip heavy PoC markdown/cURL)
                    llm_tool_payload = {k: v for k, v in tool_output.items() if k != "poc"}
                    messages.append({
                        "role": "tool",
                        "tool_call_id": tc["id"],
                        "name": fn_name,
                        "content": json.dumps(llm_tool_payload)
                    })

                self.audit_steps.append(step_entry)
                self._emit(on_event, "step_end", step=step, action_type=step_entry.action_type)

            # Case 2: Model produced final answer / synthesis
            else:
                remaining = self.coverage.summary()["remaining"] if self.coverage.is_seeded() else 0

                # Coverage-closure contract: the agent may NOT conclude while the
                # deterministic worklist still lists untested endpoints. Push back and
                # force it to keep working. Bounded by max_steps and a nudge cap so a
                # stubborn model cannot spin forever.
                if remaining > 0 and step < max_steps and closure_nudges < MAX_CLOSURE_NUDGES:
                    closure_nudges += 1
                    logger.info(
                        f"Agent tried to conclude at Step {step} but {remaining} endpoint(s) "
                        f"remain untested — pushing back (nudge {closure_nudges}/{MAX_CLOSURE_NUDGES})."
                    )
                    self._emit(on_event, "closure_nudge", step=step,
                               remaining=remaining, nudge=closure_nudges)
                    messages.append({"role": "assistant", "content": llm_resp.content or ""})
                    messages.append({
                        "role": "user",
                        "content": (
                            f"You attempted to conclude, but the COVERAGE WORKLIST still has "
                            f"{remaining} endpoint(s) that have NOT been tested. The audit is NOT "
                            f"complete. Do NOT summarise yet — call the appropriate test tool(s) now "
                            f"for the highest-priority untested endpoint(s) listed in the worklist, "
                            f"using the EXACT method and path shown."
                        ),
                    })
                    self.audit_steps.append(step_entry)
                    self._emit(on_event, "step_end", step=step, action_type=step_entry.action_type)
                    continue

                final_summary = llm_resp.content or "Audit completed."
                logger.info(f"Agent reached final conclusion at Step {step}.")
                self.audit_steps.append(step_entry)
                self._emit(on_event, "step_end", step=step, action_type=step_entry.action_type)
                break

        end_time = datetime.now().isoformat()
        report = AuditSessionReport(
            start_time=start_time,
            end_time=end_time,
            target_url=self.base_url,
            total_steps=len(self.audit_steps),
            steps=self.audit_steps,
            findings=self.findings,
            summary=final_summary,
            tested_paths=self.tested_paths
        )
        self._emit(
            on_event, "audit_end",
            total_steps=report.total_steps,
            findings_total=len(report.findings),
            tested_count=len(report.tested_paths),
        )

        return report

    def export_report(self, report: AuditSessionReport, json_path: str, md_path: str):
        """Export session report to structured JSON and human-readable Markdown."""
        # Save JSON
        with open(json_path, "w", encoding="utf-8") as f:
            f.write(report.model_dump_json(indent=2))

        # Save Markdown
        md_content = f"""# 🛡️ Agentic AI BAC Security Audit Report

* **Target URL**: `{report.target_url}`
* **Start Time**: `{report.start_time}`
* **End Time**: `{report.end_time}`
* **Total Execution Steps**: `{report.total_steps}`
* **Confirmed Vulnerabilities**: `{len(report.findings)}`

---

## 🚨 Confirmed Vulnerability Findings

"""
        if report.findings:
            for idx, item in enumerate(report.findings, 1):
                md_content += f"""### {idx}. {item.get('scenario')}
* **Target Endpoint**: `{item.get('target_url')}`
* **Verdict**: `{item.get('verdict')}` (Confidence: {item.get('confidence') * 100:.1f}%)
* **Evidence**: {item.get('evidence')}

"""
            md_content += """---

## 🛠️ Actionable Developer PoC & Manual Reproduction Guide

"""
            for idx, item in enumerate(report.findings, 1):
                poc = item.get("poc")
                if poc:
                    md_content += f"""### Finding {idx}: {poc.get('vulnerability_title')}
* **CWE ID**: `{poc.get('cwe_id')}` | **Severity**: `{poc.get('severity')}`
* **Target Path**: `{poc.get('endpoint_path')}` (`{poc.get('http_method')}`)

#### 🌐 Panduan Verifikasi Manual di Browser (DevTools):
"""
                    for step in poc.get("browser_reproduction_steps", []):
                        md_content += f"{step}\n"

                    md_content += f"""
#### 💻 Perintah Verifikasi cURL:
```bash
{poc.get('curl_command')}
```

#### 🔒 Rekomendasi Remediasi / Secure Code Fix:
```typescript
{poc.get('remediation_snippet')}
```

---
"""
        else:
            md_content += "_No vulnerabilities identified during this test run._\n\n"

        md_content += f"""---

## 📝 Agent Synthesis & Executive Summary
{report.summary}

---

## 🔍 Audit Trail & Model Reasoning Steps
"""
        for s in report.steps:
            md_content += f"""### Step {s.step_number} [{s.action_type}]
* **Engine LLM**: `{s.model_used}` (`{s.provider}`)
"""
            if s.reasoning:
                md_content += f"* **Internal Reasoning (`reasoning_content`)**:\n> {s.reasoning[:300]}...\n\n"
            if s.tool_calls:
                for tc in s.tool_calls:
                    md_content += f"* **Invoked Tool**: `{tc['function']['name']}` with args `{tc['function']['arguments']}`\n"

        with open(md_path, "w", encoding="utf-8") as f:
            f.write(md_content)

        logger.info(f"Audit reports successfully saved to:\n - {json_path}\n - {md_path}")