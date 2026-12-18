"""
Multi-Provider LLM Client with Auto-Fallback and Audit Logging for Agentic BAC Tester.
Supports GLM-4.7-Flash (Z.ai), GLM-4.5-Flash (Z.ai), and Qwen (GroqCloud).
Captures both 'content' and 'reasoning_content' for thesis evaluation and audit trail.
"""

import os
import re
import time
import json
import logging
from datetime import datetime
from typing import List, Dict, Any, Optional
from pydantic import BaseModel
import dotenv
from openai import OpenAI

# Setup logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("LLMClient")

class LLMResponse(BaseModel):
    content: Optional[str] = None
    reasoning_content: Optional[str] = None
    model_used: str
    provider: str
    tool_calls: Optional[List[Dict[str, Any]]] = None
    finish_reason: Optional[str] = None
    timestamp: str
    # Model the gateway ACTUALLY answered with (response.model). For a router alias such
    # as 9router "god-auto" this can differ from model_used and from call to call — it is
    # recorded so run-to-run variance can be attributed honestly.
    backend_model: Optional[str] = None
    temperature: Optional[float] = None

class LLMClient:
    # How many times to retry the SAME provider on a transient error (429/410/5xx)
    # before falling through to the next provider in the pipeline. With a single-provider
    # (9router-only) setup this is the only line of defence against a momentary blip.
    MAX_TRANSIENT_RETRIES = 3

    def __init__(self, env_path: Optional[str] = None):
        # Load environment variables
        if env_path and os.path.exists(env_path):
            dotenv.load_dotenv(env_path)
        else:
            default_env = os.path.join(os.path.dirname(__file__), "..", ".env")
            dotenv.load_dotenv(default_env)

        # --- Provider endpoints & credentials (all sourced from .env, NO hardcoded secrets) ---
        self.nvidia_url = os.getenv("NVIDIA_NIM_BASE_URL", "https://integrate.api.nvidia.com/v1")
        self.nvidia_key = os.getenv("NVIDIA_NIM_API_KEY")
        self.nvidia_model = os.getenv("NVIDIA_NIM_MODEL", "moonshotai/kimi-k3")

        # 9router local gateway — PRIMARY reasoning engine for this research artifact
        self.router_url = os.getenv("NINEROUTER_BASE_URL", "http://localhost:20128/v1")
        self.router_key = os.getenv("NINEROUTER_API_KEY")
        self.router_model = os.getenv("NINEROUTER_MODEL", "god-auto")

        self.zai_key = os.getenv("ZAI_API_KEY")
        self.groq_key = os.getenv("GROQ_API_KEY")

        # 9router client (PRIMARY)
        self.router_client = OpenAI(
            base_url=self.router_url,
            api_key=self.router_key or "not-set",
            max_retries=1,
            timeout=60.0
        ) if self.router_key else None

        # Z.ai client (backup GLM models)
        self.zai_client = OpenAI(
            base_url="https://open.bigmodel.cn/api/paas/v4/",
            api_key=self.zai_key or "not-set",
            max_retries=1,
            timeout=30.0
        ) if self.zai_key else None

        # NVIDIA NIM client
        self.nvidia_client = OpenAI(
            base_url=self.nvidia_url,
            api_key=self.nvidia_key or "not-set",
            max_retries=0,
            timeout=30.0
        ) if self.nvidia_key else None

        # GroqCloud client
        self.groq_client = OpenAI(
            base_url="https://api.groq.com/openai/v1",
            api_key=self.groq_key or "not-set",
            max_retries=1,
            timeout=30.0
        ) if self.groq_key else None

        # Model hierarchy: 9router (primary) -> Z.ai GLM (backup) -> NVIDIA -> Groq (fallback).
        # Kept aligned with the thesis design (BAB III 3.5.3): a single primary engine with
        # a documented fallback chain, so experiments stay reproducible and auditable.
        self.model_pipeline = [
            {
                "name": f"9router/{self.router_model}",
                "model_id": self.router_model,
                "provider": "9router",
                "client": self.router_client,
                "role": "Engine LLM Utama (9router Local Gateway)"
            },
            {
                "name": "GLM-4.7-Flash",
                "model_id": "glm-4.7-flash",
                "provider": "Z.ai",
                "client": self.zai_client,
                "role": "Engine LLM Cadangan (Z.ai)"
            },
            {
                "name": "GLM-4.5-Flash",
                "model_id": "glm-4.5-flash",
                "provider": "Z.ai",
                "client": self.zai_client,
                "role": "Engine LLM Cadangan 2 (Z.ai)"
            },
            {
                "name": "Kimi-K3",
                "model_id": self.nvidia_model,
                "provider": "NVIDIA-NIM",
                "client": self.nvidia_client,
                "role": "Engine LLM Alternatif (NVIDIA NIM)"
            },
            {
                "name": "Qwen-3.8-27B",
                "model_id": "qwen/qwen3.8-27b",
                "provider": "GroqCloud",
                "client": self.groq_client,
                "role": "Engine LLM Fallback (GroqCloud)"
            }
        ]

        self.audit_log: List[Dict[str, Any]] = []

        # Sampling temperature for the LLM. Configurable via the TEMPERATURE env var so a
        # thesis can run a controlled comparison across values (e.g. 0.0 / 0.2 / 0.5 / 0.7 / 1.0)
        # WITHOUT editing code. Defaults to 0.2 (near-deterministic, chosen for an audit tool).
        try:
            self.temperature = float(os.getenv("TEMPERATURE", "0.2"))
        except (TypeError, ValueError):
            self.temperature = 0.2

    # Seluruh hierarki gagal (mis. satu request 9router menggantung ~120 dtk dan tidak ada
    # fallback ber-key) tidak boleh mematikan run 45 menit: ulangi seluruh hierarki
    # beberapa kali dengan backoff. Hanya kegagalan TOTAL yang diulang.
    HIERARCHY_RETRIES = 3
    HIERARCHY_BACKOFF = 15.0

    def chat_completion(
        self,
        messages: List[Dict[str, str]],
        tools: Optional[List[Dict[str, Any]]] = None,
        tool_choice: Optional[str] = None,
        temperature: Optional[float] = None
    ) -> LLMResponse:
        last_exc: Optional[Exception] = None
        for attempt in range(1, self.HIERARCHY_RETRIES + 1):
            try:
                return self._chat_completion_once(messages, tools, tool_choice, temperature)
            except RuntimeError as exc:
                if "auto-fallback hierarchy failed" not in str(exc):
                    raise
                # Hanya kegagalan TRANSIEN yang diulang; 401/403/model-not-found dst. permanen.
                if not re.search(r"timed? ?out|timeout|connection|temporar|overload|unavailable|rate.?limit|(429|50[0-9])",
                                 str(exc), re.IGNORECASE):
                    raise
                last_exc = exc
                if attempt < self.HIERARCHY_RETRIES:
                    logger.warning(
                        f"Seluruh hierarki LLM gagal (percobaan {attempt}/{self.HIERARCHY_RETRIES}); "
                        f"ulang setelah {self.HIERARCHY_BACKOFF * attempt:.0f}s: {exc}")
                    time.sleep(self.HIERARCHY_BACKOFF * attempt)
        raise last_exc  # type: ignore[misc]

    def _chat_completion_once(
        self,
        messages: List[Dict[str, str]],
        tools: Optional[List[Dict[str, Any]]] = None,
        tool_choice: Optional[str] = None,
        temperature: Optional[float] = None
    ) -> LLMResponse:
        """
        Execute chat completion with automatic fallback across the model hierarchy.
        Logs every attempt, latency, error, and reasoning output.
        """
        # Fall back to the configured temperature when the caller does not override it.
        if temperature is None:
            temperature = self.temperature
        last_error = None

        for item in self.model_pipeline:
            model_id = item["model_id"]
            provider = item["provider"]
            client = item["client"]
            model_role = item["role"]

            if not client:
                logger.warning(f"Skipping {item['name']} ({provider}): API Key not configured.")
                continue

            logger.info(f"Attempting reasoning with {model_role}: {item['name']} ({provider})...")
            start_time = datetime.now()

            try:
                kwargs: Dict[str, Any] = {
                    "model": model_id,
                    "messages": messages,
                    "temperature": temperature,
                    # Some local gateways (9router) stream SSE by default even when the
                    # caller wants one shot; the SDK then parses the chunk envelope and
                    # `response.choices` comes back None. Ask for a single response
                    # explicitly so the parsed object is a normal completion.
                    "stream": False,
                }

                if tools:
                    kwargs["tools"] = tools
                    if tool_choice:
                        kwargs["tool_choice"] = tool_choice

                # Transient-failure retry: a gateway/proxy may momentarily answer 429
                # (throttle), 410 (route/backend briefly gone), or 5xx (upstream hiccup).
                # These are NOT model errors — retry the SAME provider a few times with
                # exponential backoff before giving up (and only then falling through to
                # the next provider in the pipeline). Essential for a single-provider
                # (9router-only) deployment where a transient blip would otherwise abort
                # the whole audit.
                TRANSIENT_CODES = ("429", "410", "500", "502", "503", "504",
                                   "Too Many Requests", "1305")
                last_call_err = None
                response = None
                for attempt in range(1, self.MAX_TRANSIENT_RETRIES + 1):
                    try:
                        response = client.chat.completions.create(**kwargs)
                        break
                    except Exception as call_err:
                        last_call_err = call_err
                        err_str = str(call_err)
                        transient = any(code in err_str for code in TRANSIENT_CODES)
                        if not transient or attempt == self.MAX_TRANSIENT_RETRIES:
                            raise call_err
                        backoff = 2.0 * attempt
                        logger.warning(
                            f"Transient error on {item['name']} (attempt {attempt}/"
                            f"{self.MAX_TRANSIENT_RETRIES}): {err_str[:120]}. "
                            f"Retrying in {backoff:.0f}s..."
                        )
                        time.sleep(backoff)
                if response is None:
                    raise last_call_err if last_call_err else RuntimeError("no response")
                # Defensive: a gateway may still answer with an empty/streamed envelope.
                # Fail this provider with a clear message instead of crashing on subscripting.
                if not getattr(response, "choices", None):
                    raise RuntimeError(
                        f"Empty completion from {item['name']}: no choices in response "
                        f"(raw type={type(response).__name__})"
                    )
                duration_ms = (datetime.now() - start_time).total_seconds() * 1000

                choice = response.choices[0]
                message = choice.message

                # Detect safety refusal when tool execution was expected
                content_str = (message.content or "").lower()
                refusal_keywords = [
                    "cannot fulfill",
                    "sorry, i cannot",
                    "i'm sorry, but i cannot",
                    "i cannot assist with",
                    "as an ai, i cannot",
                    "unable to fulfill",
                    "automated attacks",
                    "probe and exploit"
                ]
                if tools and not message.tool_calls and any(kw in content_str for kw in refusal_keywords):
                    raise RuntimeError(f"Safety refusal triggered by {item['name']}: {message.content[:150]}")

                # Extract reasoning content if present (Z.ai and deep reasoning models)
                reasoning = getattr(message, "reasoning_content", None)

                # Format tool calls if any
                formatted_tools = None
                if message.tool_calls:
                    formatted_tools = [
                        {
                            "id": tc.id,
                            "type": tc.type,
                            "function": {
                                "name": tc.function.name,
                                "arguments": tc.function.arguments
                            }
                        }
                        for tc in message.tool_calls
                    ]

                result = LLMResponse(
                    content=message.content,
                    reasoning_content=reasoning,
                    model_used=model_id,
                    provider=provider,
                    tool_calls=formatted_tools,
                    finish_reason=choice.finish_reason,
                    timestamp=datetime.now().isoformat(),
                    backend_model=getattr(response, "model", None),
                    temperature=temperature,
                )

                # Audit record
                audit_entry = {
                    "timestamp": result.timestamp,
                    "model": model_id,
                    "backend_model": getattr(response, "model", None),
                    "temperature": temperature,
                    "provider": provider,
                    "role": model_role,
                    "status": "SUCCESS",
                    "duration_ms": round(duration_ms, 2),
                    "finish_reason": choice.finish_reason,
                    "has_reasoning": reasoning is not None,
                    "reasoning_preview": reasoning[:200] if reasoning else None,
                    "content_preview": (message.content[:200] if message.content else None),
                    "has_tool_calls": formatted_tools is not None
                }
                self.audit_log.append(audit_entry)
                logger.info(f"SUCCESS with {item['name']} ({provider}) in {duration_ms:.1f}ms.")
                return result

            except Exception as exc:
                duration_ms = (datetime.now() - start_time).total_seconds() * 1000
                logger.warning(
                    f"FAILED with {item['name']} ({provider}) after {duration_ms:.1f}ms: {exc}. "
                    f"Initiating auto-fallback to next model..."
                )
                self.audit_log.append({
                    "timestamp": datetime.now().isoformat(),
                    "model": model_id,
                    "provider": provider,
                    "role": model_role,
                    "status": "FAILED",
                    "duration_ms": round(duration_ms, 2),
                    "error": str(exc)
                })
                last_error = exc
                continue

        raise RuntimeError(f"All LLM models in the auto-fallback hierarchy failed. Last error: {last_error}")

    def get_audit_trail(self) -> List[Dict[str, Any]]:
        """Return full audit log for chapter 4 evaluation."""
        return self.audit_log

    def export_audit_log(self, filepath: str):
        """Export audit log to JSON file."""
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(self.audit_log, f, indent=2, ensure_ascii=False)