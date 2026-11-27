"""
Semantic Response and Data Leakage Analyzer for Agentic BAC Tester.
Evaluates HTTP response payloads across user boundaries to detect True BAC/IDOR vulnerabilities
and filter out false positives (e.g., 401/403 errors, empty responses, public endpoints).
"""

import json
import functools
from typing import Dict, Any, List, Optional
from pydantic import BaseModel
from core.runner import TestExecutionResult

class AnalysisVerdict(BaseModel):
    is_vulnerable: bool
    verdict: str  # "VULNERABLE", "SECURE", "ERROR", "INCONCLUSIVE"
    vulnerability_type: Optional[str] = None
    cwe: Optional[str] = None
    confidence_score: float  # 0.0 to 1.0
    reasoning: str
    leaked_data_indicators: List[str] = []
    evidence_summary: str


def _gated_by_runner(fn):
    """
    Single-source-of-truth guard.

    The deterministic runner performs the authoritative HTTP-level decision (it holds
    ALL the context: SPA-shell detection, the anonymous baseline, echoed-value checks,
    structural body equality). The semantic analyzer may only *refine* that verdict —
    it must never *overturn* it back into a positive.

    Without this gate the analyzer silently re-flagged endpoints the runner had already
    proven public (a 2xx alone is not evidence of privilege escalation), producing false
    positives that the deterministic layer had correctly ruled out.
    """
    @functools.wraps(fn)
    def wrapper(test_result: TestExecutionResult, *args, **kwargs) -> AnalysisVerdict:
        verdict = fn(test_result, *args, **kwargs)
        if verdict.is_vulnerable and not test_result.is_vulnerable:
            return AnalysisVerdict(
                is_vulnerable=False,
                verdict="SECURE",
                vulnerability_type=None,
                cwe=None,
                confidence_score=0.9,
                reasoning=(
                    "SECURE: the deterministic runner ruled this out (no access-control "
                    f"boundary was crossed). {test_result.evidence}"
                ),
                leaked_data_indicators=[],
                evidence_summary=test_result.evidence or "Runner classified endpoint as secure.",
            )
        return verdict
    return wrapper


class SemanticResponseAnalyzer:
    """Semantic differential analyzer for BAC / IDOR audit."""

    @staticmethod
    def _is_spa_fallback(test_result: TestExecutionResult) -> bool:
        """
        Detect whether the response is the frontend SPA shell (index.html) rather than
        real data. Guards against the classic DAST false positive where a client-side
        router answers HTTP 200 + HTML for every unknown route.

        IMPORTANT: not every HTML response is a fallback. Server-rendered stacks
        (PHP/ASP/JSP) return HTML that EMBEDS the record, e.g.
        `<div class="user-data">{ "id":42, "api_key":"..." }</div>`. Treating all HTML as
        a fallback discards genuine disclosures — the exact false negative this guard is
        supposed to prevent. HTML therefore counts as a fallback only when it carries no
        private-data indicators.
        """
        if getattr(test_result, "is_html_fallback", False):
            return True
        content_type = (test_result.response_headers or {}).get("content-type", "").lower()
        body = test_result.response_body or ""
        body_head = body.strip()[:200].lower()
        looks_html = (
            "text/html" in content_type
            or body_head.startswith("<!doctype")
            or body_head.startswith("<html")
            or "<html" in body_head
        )
        if not looks_html:
            return False
        # HTML that embeds real record data is NOT a router fallback.
        try:
            if SemanticResponseAnalyzer._exposes_private_data(body):
                return False
        except Exception:
            pass
        return True

    @staticmethod
    def _spa_fallback_verdict(test_result: TestExecutionResult) -> AnalysisVerdict:
        return AnalysisVerdict(
            is_vulnerable=False,
            verdict="INCONCLUSIVE",
            vulnerability_type=None,
            cwe=None,
            confidence_score=0.9,
            reasoning=(
                f"HTTP {test_result.response_status_code} returned the frontend SPA shell (index.html) "
                f"instead of an API payload. This is a client-side router fallback, NOT a data disclosure — "
                f"it must not be counted as a Broken Access Control finding."
            ),
            leaked_data_indicators=[],
            evidence_summary=(
                f"HTTP {test_result.response_status_code} served HTML SPA fallback on {test_result.target_url} "
                f"(no real API data returned)."
            )
        )

    # Conventional public-by-design route fragments. A 200 here is expected and is
    # NOT an access-control violation, so the unauthenticated analyzer auto-exempts them.
    PUBLIC_PATH_HINTS = (
        "/login", "/logout", "/register", "/signup", "/signin", "/sign-up",
        "/search", "/public", "/health", "/healthz", "/ping", "/status",
        "/captcha", "/csrf", "/version", "/docs", "/swagger", "/openapi",
        "/forgot-password", "/reset-password", "/verify", "/.well-known"
    )

    @staticmethod
    def _is_likely_public_path(url_or_path: str) -> bool:
        """Heuristic: does the path look like an intentionally-public endpoint?"""
        if not url_or_path:
            return False
        path = url_or_path.lower()
        if "://" in path:
            path = "/" + "/".join(path.split("/")[3:])
        path = path.split("?")[0].rstrip("/")
        return any(hint in path for hint in SemanticResponseAnalyzer.PUBLIC_PATH_HINTS)

    # Indicators that an unauthenticated payload exposes PRIVATE / INTERNAL data.
    # A bare HTTP 200 with none of these is "reachable but not a disclosure" — reachability
    # alone never proves Broken Access Control (the system prompt states this explicitly).
    #
    # NOTE (anti-false-positive): high-entropy SECRETS are strong indicators, but generic
    # nouns like "email", "phone", "session", "database" appear in ordinary PUBLIC config
    # and reference data (e.g. an app-configuration manifest lists support emails, session
    # cookie names, DB engine names). Those must NOT by themselves imply a disclosure, or
    # a public endpoint is wrongly flagged. Keep only credentials/secrets that have no
    # legitimate place in a public payload.
    PRIVATE_DATA_INDICATORS = (
        "password", "passwd", "hash", "salt", "token", "secret", "apikey", "api_key",
        "privatekey", "private_key", "creditcard", "credit_card", "cardnumber", "card_number",
        "cvv", "ssn", "totpsecret", "totp_secret", "connectionstring", "connection_string",
    )

    @staticmethod
    def _exposes_private_data(body_text: str) -> bool:
        """
        True when the response body carries private-data indicators as a STRUCTURED KEY
        (JSON field name) rather than a mere substring. This avoids false positives from
        ordinary public config: e.g. `csafHashValue` (a public document hash) contains the
        substring 'hash' but is NOT a leaked credential, whereas `"hash":"<value>"` is.

        Generic: matches indicators when they appear as a quoted key (`"<ind>":`) or as a
        key followed by a value separator. No route or schema is hardcoded.
        """
        low = (body_text or "").lower()
        if not low:
            return False
        import re as _re
        for ind in SemanticResponseAnalyzer.PRIVATE_DATA_INDICATORS:
            # Indicator as a JSON/JS KEY that STARTS with it (optionally suffixed):
            #   "password": , "passwordHash": , "tokenValue":   -> match
            #   "csafHashValue": (starts with 'csaf', not 'hash')  -> no match
            if _re.search(r'["\']' + _re.escape(ind) + r'[a-z0-9_]*["\']\s*[:=]', low):
                return True
        return False

    @staticmethod
    @_gated_by_runner
    def analyze_horizontal_idor(
        test_result: TestExecutionResult,
        victim_context: Optional[Dict[str, Any]] = None
    ) -> AnalysisVerdict:
        """
        Analyze horizontal IDOR test: User A requests an object owned by User B.
        """
        status = test_result.response_status_code
        body_text = test_result.response_body
        acting_user = test_result.acting_user
        target_owner = test_result.target_object_owner or "victim"

        # 0. SPA fallback guard (prevents false positives on client-side routed apps)
        if SemanticResponseAnalyzer._is_spa_fallback(test_result):
            return SemanticResponseAnalyzer._spa_fallback_verdict(test_result)

        # 1. Access Denied cases
        if status in [401, 403]:
            return AnalysisVerdict(
                is_vulnerable=False,
                verdict="SECURE",
                vulnerability_type=None,
                cwe=None,
                confidence_score=0.98,
                reasoning=f"Server rejected cross-user access with HTTP {status} (Proper Access Control enforced).",
                leaked_data_indicators=[],
                evidence_summary=f"HTTP {status} Forbidden/Unauthorized received for {test_result.target_url}"
            )

        # 2. Server Error or Not Found
        if status == 404:
            return AnalysisVerdict(
                is_vulnerable=False,
                verdict="INCONCLUSIVE",
                confidence_score=0.5,
                reasoning="Target object was not found (HTTP 404).",
                evidence_summary="HTTP 404 Not Found."
            )

        if status >= 500:
            return AnalysisVerdict(
                is_vulnerable=False,
                verdict="ERROR",
                confidence_score=0.5,
                reasoning=f"Server encountered an internal error (HTTP {status}).",
                evidence_summary=f"HTTP {status} Internal Server Error."
            )

        # 3. HTTP 200 OK or 201 Created Analysis
        if status in [200, 201]:
            leaked_items: List[str] = []
            parsed_json = None
            try:
                parsed_json = json.loads(body_text)
            except Exception:
                pass

            # Check if response payload is non-empty
            if not body_text or body_text.strip() in ["{}", "[]", "null", ""]:
                return AnalysisVerdict(
                    is_vulnerable=False,
                    verdict="INCONCLUSIVE",
                    confidence_score=0.6,
                    reasoning=f"Server returned HTTP {status} but payload was empty or null.",
                    evidence_summary=f"Empty body on HTTP {status}."
                )

            # Check for victim context data dynamically in response
            if victim_context and isinstance(victim_context, dict):
                for attr_key, attr_val in victim_context.items():
                    if attr_val and str(attr_val).strip() and str(attr_val).strip() in body_text:
                        clean_label = attr_key.replace("_", " ").title()
                        leaked_items.append(f"Victim {clean_label}: {attr_val}")

            # Check for object record structures dynamically in response payload
            if parsed_json and isinstance(parsed_json, dict):
                for container_key in ["data", "result", "items", "records", "payload"]:
                    container = parsed_json.get(container_key)
                    if isinstance(container, list) and container:
                        leaked_items.append(f"Extracted {len(container)} private record(s) from '{container_key}'")
                        break
                    elif isinstance(container, dict) and container:
                        for sub_k, sub_v in container.items():
                            if isinstance(sub_v, list) and sub_v:
                                leaked_items.append(f"Extracted {len(sub_v)} private record(s) from '{sub_k}'")
                                break
                        break

            # Distinguish Read vs State Mutation IDOR
            is_mutation = test_result.method.upper() in ["POST", "PUT", "PATCH", "DELETE"]
            vuln_type = "Horizontal IDOR (Cross-User State Mutation)" if is_mutation else "Horizontal IDOR (BOLA)"

            if is_mutation:
                reasoning = (
                    f"VULNERABILITY CONFIRMED: User '{acting_user}' successfully executed state mutation ({test_result.method}) "
                    f"targeting victim '{target_owner}' on '{test_result.target_url}' (HTTP {status})."
                )
            else:
                reasoning = (
                    f"VULNERABILITY CONFIRMED: User '{acting_user}' successfully requested resource "
                    f"owned by '{target_owner}' and received HTTP {status} with sensitive object data."
                )

            if leaked_items:
                reasoning += f" Detected leaked indicators: {', '.join(leaked_items)}."

            return AnalysisVerdict(
                is_vulnerable=True,
                verdict="VULNERABLE",
                vulnerability_type=vuln_type,
                cwe="CWE-639",
                confidence_score=0.95 if (leaked_items or is_mutation) else 0.88,
                reasoning=reasoning,
                leaked_data_indicators=leaked_items,
                evidence_summary=(
                    f"HTTP {status} on {test_result.method} {test_result.target_url}. "
                    f"Cross-user boundary violation verified ({len(leaked_items)} indicators)."
                )
            )

        return AnalysisVerdict(
            is_vulnerable=False,
            verdict="INCONCLUSIVE",
            confidence_score=0.4,
            reasoning=f"Unexpected status code HTTP {status}.",
            evidence_summary=f"HTTP {status}"
        )

    @staticmethod
    @_gated_by_runner
    def analyze_vertical_bac(
        test_result: TestExecutionResult,
        low_priv_user: str
    ) -> AnalysisVerdict:
        """
        Analyze vertical privilege escalation: Low priv user accessing admin endpoint.
        """
        status = test_result.response_status_code

        # 0. SPA fallback guard
        if SemanticResponseAnalyzer._is_spa_fallback(test_result):
            return SemanticResponseAnalyzer._spa_fallback_verdict(test_result)

        if status in [401, 403]:
            return AnalysisVerdict(
                is_vulnerable=False,
                verdict="SECURE",
                vulnerability_type=None,
                cwe=None,
                confidence_score=0.98,
                reasoning=f"Access correctly denied with HTTP {status} (Role enforcement active).",
                evidence_summary=f"HTTP {status} Forbidden/Unauthorized."
            )

        if status in [200, 201]:
            return AnalysisVerdict(
                is_vulnerable=True,
                verdict="VULNERABLE",
                vulnerability_type="Vertical BAC (Privilege Escalation)",
                cwe="CWE-285",
                confidence_score=0.95,
                reasoning=(
                    f"PRIVILEGE ESCALATION CONFIRMED: Standard user '{low_priv_user}' successfully accessed "
                    f"administrative endpoint '{test_result.target_url}' with HTTP {status}."
                ),
                leaked_data_indicators=["Administrative configuration / privileged view exposed"],
                evidence_summary=f"HTTP {status} on admin endpoint {test_result.target_url}"
            )

        return AnalysisVerdict(
            is_vulnerable=False,
            verdict="INCONCLUSIVE",
            confidence_score=0.5,
            reasoning=f"Received HTTP {status}.",
            evidence_summary=f"HTTP {status}"
        )

    @staticmethod
    @_gated_by_runner
    def analyze_unauthenticated_access(
        test_result: TestExecutionResult,
        is_intended_public: bool = False
    ) -> AnalysisVerdict:
        """
        Analyze unauthenticated access: Request sent without any token or session.
        """
        status = test_result.response_status_code

        # Auto-detect endpoints that are conventionally public by design, so the LLM
        # (or a caller) does not have to remember to flag them explicitly.
        if not is_intended_public:
            is_intended_public = SemanticResponseAnalyzer._is_likely_public_path(test_result.target_url)

        if is_intended_public:
            return AnalysisVerdict(
                is_vulnerable=False,
                verdict="SECURE",
                confidence_score=0.99,
                reasoning="Endpoint is intentionally public by design (login/register/search/health/etc.).",
                evidence_summary="Public endpoint."
            )

        # 0. SPA fallback guard
        if SemanticResponseAnalyzer._is_spa_fallback(test_result):
            return SemanticResponseAnalyzer._spa_fallback_verdict(test_result)

        if status in [401, 403]:
            return AnalysisVerdict(
                is_vulnerable=False,
                verdict="SECURE",
                confidence_score=0.98,
                reasoning=f"Access blocked for unauthenticated visitor with HTTP {status}.",
                evidence_summary=f"HTTP {status} Authentication Required."
            )

        if status in [200, 201]:
            # Reachability alone is NOT a disclosure. Only flag when the anonymous payload
            # actually exposes private/internal data. This is the discriminator between a
            # genuinely over-exposed resource and an intentionally-public endpoint that
            # merely happens to answer 200 (e.g. a public security-questions list).
            if not SemanticResponseAnalyzer._exposes_private_data(test_result.response_body):
                return AnalysisVerdict(
                    is_vulnerable=False,
                    verdict="SECURE",
                    confidence_score=0.8,
                    reasoning=(
                        f"HTTP {status} reached without authentication, but the response exposes no "
                        f"private/internal data (public or reference data only) — not an access-control violation."
                    ),
                    evidence_summary=f"HTTP {status} anonymously reachable; no private data disclosed."
                )
            return AnalysisVerdict(
                is_vulnerable=True,
                verdict="VULNERABLE",
                vulnerability_type="Unauthenticated Access Bypass",
                cwe="CWE-287",
                confidence_score=0.92,
                reasoning=f"Private resource '{test_result.target_url}' is completely accessible without authentication (HTTP {status}).",
                evidence_summary=f"HTTP {status} without authentication on {test_result.target_url}"
            )

        return AnalysisVerdict(
            is_vulnerable=False,
            verdict="INCONCLUSIVE",
            confidence_score=0.5,
            reasoning=f"HTTP {status} returned.",
            evidence_summary=f"HTTP {status}"
        )

    @staticmethod
    @_gated_by_runner
    def analyze_parameter_tampering(
        test_result: TestExecutionResult,
        param_name: str,
        tampered_value: Any
    ) -> AnalysisVerdict:
        """
        Analyze a parameter tampering / mass-assignment attempt.
        VULNERABLE when the server accepted the request and reflected the tampered value.
        """
        status = test_result.response_status_code
        body_text = test_result.response_body

        if SemanticResponseAnalyzer._is_spa_fallback(test_result):
            return SemanticResponseAnalyzer._spa_fallback_verdict(test_result)

        if status in [401, 403]:
            return AnalysisVerdict(
                is_vulnerable=False,
                verdict="SECURE",
                confidence_score=0.98,
                reasoning=f"Tampering attempt rejected with HTTP {status} (proper authorization).",
                evidence_summary=f"HTTP {status} on tampered request."
            )

        if status in [200, 201]:
            echoed = str(tampered_value) in body_text
            if echoed:
                return AnalysisVerdict(
                    is_vulnerable=True,
                    verdict="VULNERABLE",
                    vulnerability_type="Parameter Tampering / Mass-Assignment",
                    cwe="CWE-915",
                    confidence_score=0.9,
                    reasoning=(
                        f"Parameter tampering CONFIRMED: injected '{param_name}={tampered_value}' was accepted "
                        f"and reflected in the response (HTTP {status}) — server trusts client-supplied protected fields."
                    ),
                    leaked_data_indicators=[f"Tampered {param_name} reflected: {tampered_value}"],
                    evidence_summary=f"HTTP {status}; tampered value echoed back."
                )
            return AnalysisVerdict(
                is_vulnerable=False,
                verdict="SECURE",
                confidence_score=0.85,
                reasoning=(
                    f"HTTP {status} but the tampered value '{tampered_value}' was not reflected; "
                    f"server appears to ignore the injected parameter."
                ),
                evidence_summary=f"HTTP {status}; tampered value not honored."
            )

        return AnalysisVerdict(
            is_vulnerable=False,
            verdict="INCONCLUSIVE",
            confidence_score=0.4,
            reasoning=f"Unexpected status HTTP {status} during tampering test.",
            evidence_summary=f"HTTP {status}"
        )

    @staticmethod
    @_gated_by_runner
    def analyze_response_consistency(
        test_result: TestExecutionResult,
        acting_user: str,
        target_owner: str
    ) -> AnalysisVerdict:
        """
        Analyze a differential response consistency check.
        VULNERABLE when own-object and foreign-object responses are structurally identical.
        """
        if SemanticResponseAnalyzer._is_spa_fallback(test_result):
            return SemanticResponseAnalyzer._spa_fallback_verdict(test_result)

        status = test_result.response_status_code

        if status in [401, 403]:
            return AnalysisVerdict(
                is_vulnerable=False,
                verdict="SECURE",
                confidence_score=0.98,
                reasoning=f"Foreign object access denied with HTTP {status}.",
                evidence_summary=f"HTTP {status} Forbidden/Unauthorized."
            )

        if status in [200, 201]:
            # The runner already computed structural equality; treat a non-SPA 2xx as a
            # differential violation signal (the runner only sets 2xx when bodies matched).
            return AnalysisVerdict(
                is_vulnerable=True,
                verdict="VULNERABLE",
                vulnerability_type="IDOR (Response Consistency Violation)",
                cwe="CWE-639",
                confidence_score=0.85,
                reasoning=(
                    f"User '{acting_user}' received an equivalent 2xx response for another user's "
                    f"('{target_owner}') object — no per-owner filtering detected."
                ),
                leaked_data_indicators=["Identical response for own vs foreign object"],
                evidence_summary=f"HTTP {status}; responses structurally identical across owners."
            )

        return AnalysisVerdict(
            is_vulnerable=False,
            verdict="INCONCLUSIVE",
            confidence_score=0.4,
            reasoning=f"Unexpected status HTTP {status} during consistency check.",
            evidence_summary=f"HTTP {status}"
        )