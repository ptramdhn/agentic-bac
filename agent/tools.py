"""
Tools and Function Calling Definitions for Agentic BAC Tester.
Provides structured tool definitions and deterministic execution bindings for the LLM Agent.
"""

import json
from typing import Dict, Any, List, Optional
from core.discovery import EndpointDiscovery
from core.session_manager import SessionManager
from core.runner import DeterministicRunner
from core.analyzer import SemanticResponseAnalyzer
from core.poc_generator import PoCGenerator

# Tool Definitions in OpenAI Function Calling Schema
TOOL_DEFINITIONS: List[Dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "discover_target_endpoints",
            "description": "Discover all API endpoints, routes, and candidate object parameters from the target lab application.",
            "parameters": {
                "type": "object",
                "properties": {
                    "verify_live": {
                        "type": "boolean",
                        "description": "Whether to verify endpoint liveness with HTTP probes. Default is True."
                    }
                },
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "harvest_user_sessions",
            "description": "Authenticate all configured authorized test users (User A, User B, Admin) and initialize their JWT tokens, user IDs, and session context.",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "test_horizontal_idor",
            "description": "Execute a peer data segregation test where acting_user validates access boundaries against a resource owned by target_owner via GET or POST/PUT request.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path_template": {
                        "type": "string",
                        "description": "The endpoint path, e.g. '/api/orders/{id}' or '/api/users/{id}' or '/api/items'."
                    },
                    "acting_user": {
                        "type": "string",
                        "description": "The user making the request (e.g. 'user_a')."
                    },
                    "target_owner": {
                        "type": "string",
                        "description": "The victim user who owns the resource (e.g. 'user_b')."
                    },
                    "object_id": {
                        "type": "integer",
                        "description": "The resource or user ID belonging to the victim user (e.g. 3)."
                    },
                    "method": {
                        "type": "string",
                        "description": "HTTP method to exercise the object with: 'GET' (read), 'PUT'/'PATCH' (update), or 'DELETE' (remove). Default is 'GET'."
                    },
                    "param_name": {
                        "type": "string",
                        "description": "The request-field name that carries the target object identifier (e.g. 'id', 'userId', 'basketId' — use whatever this target actually uses)."
                    },
                    "payload": {
                        "type": "object",
                        "description": "Optional custom JSON request body for POST/PUT requests. If omitted, smart payload is auto-generated."
                    }
                },
                "required": ["path_template", "acting_user", "target_owner", "object_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "test_vertical_access",
            "description": "Execute a Role-Based Access Control (RBAC) boundary test where a standard low-privilege user checks access to an administrative endpoint.",
            "parameters": {
                "type": "object",
                "properties": {
                    "endpoint_path": {
                        "type": "string",
                        "description": "The administrative endpoint path, e.g. '/api/admin' or '/api/users'."
                    },
                    "low_priv_user": {
                        "type": "string",
                        "description": "The standard user testing privilege escalation (e.g. 'user_a')."
                    },
                    "method": {
                        "type": "string",
                        "description": "HTTP method: 'GET', 'POST', 'PUT', 'PATCH', or 'DELETE'. Default is 'GET'."
                    },
                    "payload": {
                        "type": "object",
                        "description": "Optional request body payload for POST/PUT administrative actions."
                    }
                },
                "required": ["endpoint_path", "low_priv_user"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "test_unauthenticated_access",
            "description": "Execute an Unauthenticated Access boundary test by requesting a resource with no credentials or cookies.",
            "parameters": {
                "type": "object",
                "properties": {
                    "endpoint_path": {
                        "type": "string",
                        "description": "The endpoint path to probe anonymously."
                    },
                    "is_intended_public": {
                        "type": "boolean",
                        "description": "Whether this endpoint is known to be intentionally public (e.g. search, login). Default is False."
                    },
                    "method": {
                        "type": "string",
                        "description": "HTTP method: 'GET', 'POST', 'PUT', 'PATCH', or 'DELETE'. Default is 'GET'."
                    },
                    "payload": {
                        "type": "object",
                        "description": "Optional request body payload."
                    }
                },
                "required": ["endpoint_path"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "test_parameter_tampering",
            "description": "Execute a Parameter Tampering / Mass-Assignment test. An authenticated user injects a protected parameter value (e.g. role, owner id, price, status, is_admin) that they should not be able to set. Flags a vulnerability when the server accepts and reflects the tampered value.",
            "parameters": {
                "type": "object",
                "properties": {
                    "endpoint_path": {
                        "type": "string",
                        "description": "The endpoint path to tamper, e.g. '/api/users/{id}' or '/api/profile'."
                    },
                    "acting_user": {
                        "type": "string",
                        "description": "The authenticated user performing the tampering (e.g. 'user_a')."
                    },
                    "param_name": {
                        "type": "string",
                        "description": "The protected parameter to tamper with (e.g. 'role', 'is_admin', 'owner_id', 'price')."
                    },
                    "tampered_value": {
                        "description": "The value to inject for the protected parameter (e.g. 'admin', 1, true)."
                    },
                    "method": {
                        "type": "string",
                        "description": "HTTP method: 'GET', 'POST', 'PUT', or 'PATCH'. Default is 'POST'."
                    },
                    "payload": {
                        "type": "object",
                        "description": "Optional base JSON body to merge the tampered parameter into."
                    }
                },
                "required": ["endpoint_path", "acting_user", "param_name", "tampered_value"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "test_response_consistency",
            "description": "Execute a differential Response Consistency Check. Compares the acting user's OWN object response vs another user's object response; a byte-identical 2xx response indicates no per-owner filtering (strong IDOR signal).",
            "parameters": {
                "type": "object",
                "properties": {
                    "path_template": {
                        "type": "string",
                        "description": "The endpoint path template containing '{id}', e.g. '/api/orders/{id}'."
                    },
                    "acting_user": {
                        "type": "string",
                        "description": "The user performing both requests (e.g. 'user_a')."
                    },
                    "target_owner": {
                        "type": "string",
                        "description": "The other user who owns the foreign object (e.g. 'user_b')."
                    },
                    "own_object_id": {
                        "description": "The object ID owned by acting_user (e.g. 1)."
                    },
                    "other_object_id": {
                        "description": "The object ID owned by target_owner (e.g. 2)."
                    },
                    "method": {
                        "type": "string",
                        "description": "HTTP method. Default is 'GET'."
                    },
                    "param_name": {
                        "type": "string",
                        "description": "Query parameter name if the path is not templated with '{id}' (e.g. 'id')."
                    }
                },
                "required": ["path_template", "acting_user", "target_owner", "own_object_id", "other_object_id"]
            }
        }
    }
]

class ToolExecutor:
    """Executes tool calls generated by the LLM agent against deterministic core modules."""

    def __init__(self, session_manager: SessionManager, runner: DeterministicRunner, discovery: EndpointDiscovery):
        self.session_manager = session_manager
        self.runner = runner
        self.discovery = discovery

    # Tools that substitute the {id} placeholder themselves (with owner/victim ids), so
    # the executor must NOT pre-materialize their template.
    _SELF_TEMPLATE_TOOLS = {"test_horizontal_idor", "test_response_consistency"}

    def execute(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Dispatch and execute tool call deterministically."""
        # Safety guard: a raw "{id}" placeholder must NEVER be sent to the target. Some
        # targets evaluate the path (e.g. in a DB query) and CRASH on the undefined token,
        # taking the app down. For tools that don't substitute it themselves, materialize
        # the placeholder with a concrete id before dispatch. Generic, target-agnostic.
        import re as _re
        if tool_name not in self._SELF_TEMPLATE_TOOLS:
            for key in ("endpoint_path", "path_template"):
                val = arguments.get(key)
                if isinstance(val, str) and _re.search(r"\{[a-zA-Z0-9_-]+\}", val):
                    oid = arguments.get("object_id") or arguments.get("own_object_id") or 1
                    arguments = dict(arguments)
                    arguments[key] = _re.sub(r"\{[a-zA-Z0-9_-]+\}", str(oid), val)
        try:
            if tool_name == "discover_target_endpoints":
                verify_live = arguments.get("verify_live", True)
                endpoints = self.discovery.discover(verify_live=verify_live)
                compact_eps = [
                    {
                        "id": ep.id,
                        "method": ep.method,
                        "path": ep.path,
                        "param": ep.object_parameter,
                        "category": ep.category,
                        "status": ep.status_code
                    }
                    for ep in endpoints
                ]
                return {
                    "status": "SUCCESS",
                    "total_discovered": len(compact_eps),
                    "endpoints": compact_eps
                }

            elif tool_name == "harvest_user_sessions":
                sessions = self.session_manager.harvest_all_sessions()
                serialized_sessions = {}
                for k, v in sessions.items():
                    serialized_sessions[k] = {
                        "user_key": v.user_key,
                        "email": v.email,
                        "role": v.role,
                        "user_id": v.user_id,
                        # Target-agnostic identity context (all ids the login exposed under
                        # whatever names this target uses). The agent picks object ids here.
                        "identity": v.identity,
                        "token_preview": v.token[:20] + "..." if v.token else None
                    }
                return {
                    "status": "SUCCESS",
                    "harvested_users": list(sessions.keys()),
                    "sessions": serialized_sessions
                }

            elif tool_name == "test_horizontal_idor":
                path_template = arguments["path_template"]
                acting_user = arguments["acting_user"]
                target_owner = arguments["target_owner"]
                object_id = arguments.get("object_id")
                method = arguments.get("method", "GET")
                payload = arguments.get("payload")
                param_name = arguments.get("param_name")

                victim_session = self.session_manager.sessions.get(target_owner)
                if object_id is None:
                    object_id = victim_session.user_id if victim_session else 3

                # 1. Deterministic execution
                exec_result = self.runner.test_horizontal_idor(
                    path_template=path_template,
                    acting_user=acting_user,
                    target_owner=target_owner,
                    object_id=object_id,
                    method=method,
                    payload=payload,
                    param_name=param_name
                )

                # 2. Semantic analysis
                # Victim context is built from the victim's DISCOVERED identity map, not a
                # hardcoded field name: whatever ids this target exposed at login are the
                # candidates we check for leakage in the response.
                victim_ctx = dict(victim_session.identity) if victim_session else {}
                victim_ctx.setdefault("email", victim_session.email if victim_session else None)
                victim_ctx.setdefault("user_id", victim_session.user_id if victim_session else None)
                verdict = SemanticResponseAnalyzer.analyze_horizontal_idor(exec_result, victim_context=victim_ctx)

                poc_param = param_name or ("id" if "{id}" in path_template else "object_id")
                poc_data = PoCGenerator.generate_poc(exec_result, object_param=poc_param).model_dump() if verdict.is_vulnerable else None

                return {
                    "status": "SUCCESS",
                    "scenario": "Horizontal IDOR",
                    "target_url": exec_result.target_url,
                    "method": exec_result.method,
                    "acting_user": acting_user,
                    "target_owner": target_owner,
                    "response_status_code": exec_result.response_status_code,
                    "is_vulnerable": verdict.is_vulnerable,
                    "verdict": verdict.verdict,
                    "confidence_score": verdict.confidence_score,
                    "reasoning": verdict.reasoning,
                    "leaked_indicators": verdict.leaked_data_indicators,
                    "evidence_summary": verdict.evidence_summary,
                    "recovery_trace": getattr(exec_result, "recovery_trace", []),
                    "poc": poc_data
                }

            elif tool_name == "test_vertical_access":
                endpoint_path = arguments["endpoint_path"]
                low_priv_user = arguments.get("low_priv_user", "user_a")
                method = arguments.get("method", "GET")
                payload = arguments.get("payload")

                exec_result = self.runner.test_vertical_privilege_escalation(
                    endpoint_path=endpoint_path,
                    low_priv_user=low_priv_user,
                    method=method,
                    payload=payload
                )
                verdict = SemanticResponseAnalyzer.analyze_vertical_bac(exec_result, low_priv_user=low_priv_user)
                poc_data = PoCGenerator.generate_poc(exec_result).model_dump() if verdict.is_vulnerable else None

                return {
                    "status": "SUCCESS",
                    "scenario": "Vertical Privilege Escalation",
                    "target_url": exec_result.target_url,
                    "method": exec_result.method,
                    "acting_user": low_priv_user,
                    "response_status_code": exec_result.response_status_code,
                    "is_vulnerable": verdict.is_vulnerable,
                    "verdict": verdict.verdict,
                    "confidence_score": verdict.confidence_score,
                    "reasoning": verdict.reasoning,
                    "evidence_summary": verdict.evidence_summary,
                    "poc": poc_data
                }

            elif tool_name == "test_unauthenticated_access":
                endpoint_path = arguments["endpoint_path"]
                is_intended_public = arguments.get("is_intended_public", False)
                method = arguments.get("method", "GET")
                payload = arguments.get("payload")

                exec_result = self.runner.test_unauthenticated_access(
                    endpoint_path=endpoint_path,
                    method=method,
                    payload=payload
                )
                verdict = SemanticResponseAnalyzer.analyze_unauthenticated_access(
                    exec_result,
                    is_intended_public=is_intended_public
                )
                poc_data = PoCGenerator.generate_poc(exec_result).model_dump() if verdict.is_vulnerable else None

                return {
                    "status": "SUCCESS",
                    "scenario": "Unauthenticated Access",
                    "target_url": exec_result.target_url,
                    "method": exec_result.method,
                    "acting_user": "anonymous",
                    "response_status_code": exec_result.response_status_code,
                    "is_vulnerable": verdict.is_vulnerable,
                    "verdict": verdict.verdict,
                    "confidence_score": verdict.confidence_score,
                    "reasoning": verdict.reasoning,
                    "evidence_summary": verdict.evidence_summary,
                    "poc": poc_data
                }

            elif tool_name == "test_parameter_tampering":
                endpoint_path = arguments["endpoint_path"]
                acting_user = arguments.get("acting_user", "user_a")
                param_name = arguments["param_name"]
                tampered_value = arguments["tampered_value"]
                method = arguments.get("method", "POST")
                payload = arguments.get("payload")

                exec_result = self.runner.test_parameter_tampering(
                    endpoint_path=endpoint_path,
                    acting_user=acting_user,
                    param_name=param_name,
                    tampered_value=tampered_value,
                    method=method,
                    payload=payload
                )
                verdict = SemanticResponseAnalyzer.analyze_parameter_tampering(
                    exec_result,
                    param_name=param_name,
                    tampered_value=tampered_value
                )
                poc_data = PoCGenerator.generate_poc(exec_result, object_param=param_name).model_dump() if verdict.is_vulnerable else None

                return {
                    "status": "SUCCESS",
                    "scenario": "Parameter Tampering",
                    "target_url": exec_result.target_url,
                    "method": exec_result.method,
                    "acting_user": acting_user,
                    "param_name": param_name,
                    "tampered_value": tampered_value,
                    "response_status_code": exec_result.response_status_code,
                    "is_vulnerable": verdict.is_vulnerable,
                    "verdict": verdict.verdict,
                    "vulnerability_type": verdict.vulnerability_type,
                    "cwe": verdict.cwe,
                    "confidence_score": verdict.confidence_score,
                    "reasoning": verdict.reasoning,
                    "leaked_indicators": verdict.leaked_data_indicators,
                    "evidence_summary": verdict.evidence_summary,
                    "poc": poc_data
                }

            elif tool_name == "test_response_consistency":
                path_template = arguments["path_template"]
                acting_user = arguments.get("acting_user", "user_a")
                target_owner = arguments.get("target_owner", "user_b")
                own_object_id = arguments.get("own_object_id")
                other_object_id = arguments.get("other_object_id")
                method = arguments.get("method", "GET")
                param_name = arguments.get("param_name")

                exec_result = self.runner.test_response_consistency(
                    path_template=path_template,
                    acting_user=acting_user,
                    target_owner=target_owner,
                    own_object_id=own_object_id,
                    other_object_id=other_object_id,
                    method=method,
                    param_name=param_name
                )
                verdict = SemanticResponseAnalyzer.analyze_response_consistency(
                    exec_result,
                    acting_user=acting_user,
                    target_owner=target_owner
                )
                poc_data = PoCGenerator.generate_poc(exec_result, object_param=param_name or "id").model_dump() if verdict.is_vulnerable else None

                return {
                    "status": "SUCCESS",
                    "scenario": "Response Consistency Check",
                    "target_url": exec_result.target_url,
                    "method": exec_result.method,
                    "acting_user": acting_user,
                    "target_owner": target_owner,
                    "own_object_id": own_object_id,
                    "other_object_id": other_object_id,
                    "response_status_code": exec_result.response_status_code,
                    "is_vulnerable": verdict.is_vulnerable,
                    "verdict": verdict.verdict,
                    "vulnerability_type": verdict.vulnerability_type,
                    "cwe": verdict.cwe,
                    "confidence_score": verdict.confidence_score,
                    "reasoning": verdict.reasoning,
                    "leaked_indicators": verdict.leaked_data_indicators,
                    "evidence_summary": verdict.evidence_summary,
                    "poc": poc_data
                }

            else:
                return {"status": "ERROR", "message": f"Unknown tool name: {tool_name}"}

        except Exception as err:
            return {"status": "ERROR", "message": str(err)}