"""
Hermetic tests for the coverage-closure worklist (agent/coverage.py) and its
integration into AgentController.

Context (diagnosis 2026-10-02): discovery finds 10/10 ground-truth endpoints, but the
agent only *tests* ~3/10 — and often via paraphrased near-miss paths (wrong case, wrong
method, truncated prefix). The worklist fixes orchestration by giving the agent a
deterministic, always-visible checklist and by canonicalising near-misses so genuine
coverage is credited.

These tests pin that behaviour down so it can't silently regress.

Author: Aditya Putra Ramadhan (NIM: 11230910000016)
"""

import json
import os
import sys

import pytest

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from agent.coverage import CoverageTracker


# --------------------------------------------------------------------------- #
# Normalisation
# --------------------------------------------------------------------------- #
def test_normalize_is_case_and_placeholder_aware():
    n = CoverageTracker.normalize
    assert n("GET", "/api/Users") == n("GET", "/api/users"), "case must not split an endpoint"
    assert n("GET", "/rest/basket/3") == n("GET", "/rest/basket/{id}"), "concrete id -> template"
    assert n("GET", "/rest/basket/{BasketId}") == n("GET", "/rest/basket/{id}"), "any placeholder -> {id}"
    assert n("POST", "http://localhost:3000/api/Users") == n("POST", "/api/Users"), "origin stripped"


def test_normalize_preserves_query_as_part_of_endpoint_identity():
    """
    The same file with different query parameters is a DIFFERENT endpoint on many stacks
    (e.g. /autorize.php?action=orders vs ?action=settings). Dropping the query would merge
    them and silently lose real endpoints, so the query must be part of the key — while
    volatile numeric values are still normalised so the same logical endpoint matches.
    """
    n = CoverageTracker.normalize
    a = n("GET", "/autorize.php?action=orders&user_id=102")
    b = n("GET", "/autorize.php?action=settings&user_id=102")
    assert a != b, "different action -> different endpoint"

    # Same action, different object id -> SAME endpoint (value normalised)
    assert n("GET", "/autorize.php?action=orders&user_id=102") == \
           n("GET", "/autorize.php?action=orders&user_id=103")

    # Parameter order must not matter
    assert n("GET", "/x.php?a=1&b=2") == n("GET", "/x.php?b=2&a=1")

    # A path without query is unaffected
    assert n("GET", "/rest/products/search") == n("GET", "/rest/products/search")


def test_normalize_keeps_method_distinct():
    n = CoverageTracker.normalize
    assert n("GET", "/api/Users") != n("POST", "/api/Users")


# --------------------------------------------------------------------------- #
# Seeding & recording
# --------------------------------------------------------------------------- #
def _seed(tracker):
    tracker.seed_from_discovery([
        {"id": "D1", "method": "GET", "path": "/api/Users", "param": None, "category": "api_route"},
        {"id": "D2", "method": "POST", "path": "/api/BasketItems", "param": "BasketId", "category": "resource_access"},
        {"id": "D3", "method": "GET", "path": "/rest/basket/{id}", "param": "id", "category": "resource_access"},
    ])


def test_seed_dedupes_and_counts():
    t = CoverageTracker()
    _seed(t)
    before = t.summary()["discovered"]
    t.seed_from_discovery([{"method": "GET", "path": "/api/Users"}])  # duplicate
    assert t.summary()["discovered"] == before, "re-seeding must not add duplicates"


def test_seed_adds_generic_rest_method_variants():
    """
    Discovery only sees the probe's method (usually GET), but BAC/IDOR flaws often hide
    behind POST/PUT on the SAME path. The seeder must enqueue those generic variants for
    mutation-candidate routes — WITHOUT any hardcoded route.
    """
    t = CoverageTracker()
    t.seed_from_discovery([
        {"method": "GET", "path": "/api/BasketItems", "param": "BasketId"},   # collection -> POST
        {"method": "GET", "path": "/rest/basket/{id}", "param": "id"},        # item -> PUT
        {"method": "GET", "path": "/rest/products/search", "param": "q"},     # public -> no variant
    ])
    keys = {(e["method"], e["path"]) for e in t._endpoints}
    assert ("POST", "/api/BasketItems") in keys, "collection mutation-candidate -> POST variant"
    assert ("PUT", "/rest/basket/{id}") in keys, "item mutation-candidate -> PUT variant"
    assert ("POST", "/rest/products/search") not in keys, "public endpoint must not be expanded"


def test_seed_accepts_pydantic_like_objects():
    """A direct discovery.discover() returns objects, not dicts — the seeder must cope."""
    class Ep:
        def __init__(self, path, method="GET", object_parameter=None, category=None, status_code=None, id=None):
            self.path, self.method = path, method
            self.object_parameter, self.category = object_parameter, category
            self.status_code, self.id = status_code, id

    t = CoverageTracker()
    t.seed_from_discovery([Ep("/api/Users"), Ep("/api/BasketItems", "POST", object_parameter="BasketId")])
    # GET /api/Users + POST & PATCH variants (sensitive collection) = 3; POST /api/BasketItems = 1
    assert t.summary()["discovered"] == 4
    assert t.prioritized()[0]["method"] in ("POST", "PUT", "PATCH"), "a mutating endpoint should rank first"


def test_record_tested_canonicalises_near_miss():
    """The core fix: a paraphrased path still credits coverage for the discovered endpoint."""
    t = CoverageTracker()
    _seed(t)

    canonical = t.record_tested("GET /api/users")          # lowercase near-miss
    assert canonical == "GET /api/Users", "near-miss must map back to the discovered form"
    assert t.summary()["tested"] == 1

    t.record_tested("GET /rest/basket/7")                  # concrete id
    assert t.summary()["tested"] == 2, "concrete id must credit the {id} template endpoint"


def test_record_tested_keeps_untracked_paths_verbatim():
    """
    Endpoints outside the discovered surface are still recorded in `tested_paths`
    (so the report is complete), but they do NOT inflate discovered-surface coverage —
    `summary()['tested']` measures only the discovered surface.
    """
    t = CoverageTracker()
    _seed(t)
    canonical = t.record_tested("GET /some/undiscovered/route")
    assert canonical == "GET /some/undiscovered/route"
    assert "GET /some/undiscovered/route" in t.tested_paths
    assert t.summary()["tested"] == 0, "an off-surface path must not count toward surface coverage"


def test_untested_excludes_tested_and_prioritises_sensitive():
    t = CoverageTracker()
    _seed(t)
    t.record_tested("GET /api/Users")
    remaining_methods_paths = {(e["method"], e["path"]) for e in t.untested()}
    assert ("GET", "/api/Users") not in remaining_methods_paths
    # A mutating variant of a sensitive endpoint outranks a plain GET
    top = t.prioritized()[0]
    assert top["method"] in ("POST", "PUT", "PATCH")


# --------------------------------------------------------------------------- #
# Briefing
# --------------------------------------------------------------------------- #
def test_briefing_lists_remaining_and_flags_completion():
    t = CoverageTracker()
    _seed(t)
    b = t.briefing()
    total = t.summary()["discovered"]
    assert f"Remaining: {total}" in b
    assert "POST /api/BasketItems" in b
    assert "EXACT" in b

    # Exercise every discovered entry (incl. method variants) -> worklist closes.
    for ep in list(t._endpoints):
        t.record_tested(f"{ep['method']} {ep['path']}")
    assert "All discovered endpoints have been exercised" in t.briefing()


def test_briefing_empty_before_seeding():
    assert CoverageTracker().briefing() == ""


# --------------------------------------------------------------------------- #
# Method variants (DELETE/PATCH) + generic scenario triage
# --------------------------------------------------------------------------- #
def test_item_route_expands_to_mutation_verbs():
    """An item route yields update AND delete verbs — both are distinct BOLA boundary
    classes (update vs. destructive delete, e.g. deleting another user's record)."""
    assert set(CoverageTracker._method_variants("GET", "/api/Feedbacks/{id}", "id")) == {"PUT", "DELETE"}
    # Sensitive collection route -> POST (create) + PATCH (update-by-body-id, e.g. reviews)
    assert CoverageTracker._method_variants("GET", "/api/BasketItems", None) == ["POST", "PATCH"]
    # Public-by-design routes are never expanded
    assert CoverageTracker._method_variants("GET", "/rest/products/search", None) == []


def test_recommend_scenarios_uses_structural_reasoning():
    """Scenario triage must follow generic OWASP structure, not target-specific routes."""
    R = CoverageTracker.recommend_scenarios
    # Object item route -> horizontal IDOR
    s = R({"method": "GET", "path": "/api/Orders/{id}", "param": "id"})
    assert "test_horizontal_idor" in s
    # Sensitive admin route -> vertical access control
    assert "test_vertical_access" in R({"method": "GET", "path": "/api/admin/config", "param": None})
    # Mutating verb -> parameter tampering (mass-assignment)
    assert "test_parameter_tampering" in R({"method": "POST", "path": "/api/Feedbacks", "param": None})
    # A SUB-RESOURCE carrying an object id is a write/ownership surface even when its
    # parent collection is public (e.g. /products/{id}/reviews).
    assert "test_horizontal_idor" in R({"method": "GET", "path": "/rest/products/{id}/reviews", "param": "id"})
    # Public-by-design route WITHOUT an object id -> only the anonymous-disclosure check.
    for pub in ("/rest/products/search", "/rest/languages", "/rest/captcha", "/rest/products"):
        s_pub = R({"method": "GET", "path": pub, "param": None})
        assert "test_horizontal_idor" not in s_pub, pub
        assert "test_vertical_access" not in s_pub, pub


def test_briefing_names_recommended_scenarios():
    t = CoverageTracker()
    _seed(t)
    b = t.briefing()
    assert "->" in b and "test_" in b, "the worklist must name the recommended tool per endpoint"


# --------------------------------------------------------------------------- #
# Orchestration efficiency: category-fair worklist + one-shot tool guard
# --------------------------------------------------------------------------- #
def test_prioritized_interleaves_bac_categories():
    """
    A pure score sort lets one category (many '/user/*' collections) crowd out writes and
    IDOR item routes. Category-fair selection must surface a mix so the agent sees the
    most important example of EACH kind within the first few entries.
    """
    t = CoverageTracker()
    # Many sensitive collections that would otherwise monopolise a plain sort...
    t.seed_from_discovery(
        [{"id": f"C{i}", "method": "GET", "path": f"/api/user{i}", "param": None,
          "category": "api_route"} for i in range(10)]
        # ...plus one strong write and one IDOR item route.
        + [
            {"id": "W1", "method": "POST", "path": "/api/BasketItems", "param": None, "category": "api_route"},
            {"id": "I1", "method": "GET", "path": "/rest/basket/{id}", "param": "id", "category": "api_route"},
        ]
    )
    top = t.prioritized(limit=6)
    cats = {t._bac_category(e) for e in top}
    assert "write" in cats, "a write endpoint must reach the top of the worklist"
    assert "item" in cats, "an IDOR item route must reach the top of the worklist"
    # The strongest signals are the two mutating endpoints (POST create / PUT update);
    # category-fair interleaving must place one of them first.
    assert top[0]["method"] in ("POST", "PUT", "PATCH")


def test_prioritized_ranks_public_below_high_value():
    """
    Public-by-design reads are still INCLUDED (coverage is measured over the whole GT
    surface, so they must be exercised as negative controls) but ranked BELOW
    ownership/admin candidates so they never crowd out the high-value work.
    """
    t = CoverageTracker()
    t.seed_from_discovery([
        {"id": "P1", "method": "GET", "path": "/rest/products/search", "param": None, "category": "api_route"},
        {"id": "J1", "method": "GET", "path": "/rest/languages", "param": None, "category": "api_route"},
        {"id": "G1", "method": "GET", "path": "/api/Users", "param": None, "category": "api_route"},
    ])
    order = [e["path"] for e in t.prioritized(limit=20)]
    assert "/api/Users" in order
    assert "/rest/products/search" in order
    # The sensitive admin collection must come BEFORE the public reads.
    assert order.index("/api/Users") < order.index("/rest/products/search")


def test_controller_skips_repeat_one_shot_tools(patched_config, mock_server):
    """
    Efficiency guard: once `discover_target_endpoints` has succeeded, a repeat call must be
    short-circuited (not re-executed) so the agent cannot burn its step budget re-crawling.
    """
    from agent.controller import AgentController
    from agent.llm_client import LLMResponse

    class RepeatingLLM:
        """Always asks to discover again, for a few steps."""
        def __init__(self):
            self.calls = 0
        def chat_completion(self, messages, tools=None, temperature=0.2):
            self.calls += 1
            if self.calls <= 2:
                return LLMResponse(
                    content=None, reasoning_content=None, model_used="t", provider="t",
                    tool_calls=[{"id": f"c{self.calls}", "type": "function",
                                 "function": {"name": "discover_target_endpoints",
                                              "arguments": "{}"}}],
                    finish_reason="tool_calls", timestamp="2026-01-01T00:00:00")
            return LLMResponse(content="done", reasoning_content=None, model_used="t",
                               provider="t", tool_calls=None, finish_reason="stop",
                               timestamp="2026-01-01T00:00:00")

    controller = AgentController(base_url=mock_server.base_url)
    controller.llm_client = RepeatingLLM()
    report = controller.run_audit(max_steps=3)

    # The second discovery call must be recorded as SKIPPED, not executed.
    skipped = []
    for s in report.steps:
        for tr in s.tool_results:
            out = tr.get("output") or {}
            if out.get("status") == "SKIPPED":
                skipped.append(tr["tool_name"])
    assert "discover_target_endpoints" in skipped, "repeat discovery must be short-circuited"


# --------------------------------------------------------------------------- #
# Controller integration — the worklist reaches the LLM prompt
# --------------------------------------------------------------------------- #
def test_controller_injects_worklist_into_prompt(patched_config, mock_server):
    """
    End-to-end: after discovery, the controller must inject the worklist into the LLM
    messages each step, and mark tested endpoints so coverage advances.
    """
    from agent.controller import AgentController
    from agent.llm_client import LLMResponse

    class CapturingLLM:
        """Records the messages it receives, then returns a final answer."""
        def __init__(self):
            self.seen = []
        def chat_completion(self, messages, tools=None, temperature=0.2):
            self.seen.append(messages)
            return LLMResponse(content="done", reasoning_content=None, model_used="t",
                               provider="t", tool_calls=None, finish_reason="stop",
                               timestamp="2026-01-01T00:00:00")

    controller = AgentController(base_url=mock_server.base_url)
    controller.coverage.seed_from_discovery([
        {"id": "D1", "method": "GET", "path": "/api/Users", "param": None, "category": "api_route"},
    ])
    llm = CapturingLLM()
    controller.llm_client = llm

    controller.run_audit(max_steps=1)

    joined = json.dumps(llm.seen[-1])
    assert "COVERAGE WORKLIST" in joined, "the worklist must be injected into the prompt"
    assert "/api/Users" in joined
