"""
Pytest suite for Dynamic Discovery, IDOR parameter extraction, and the PoC generator.

Covers the target-agnostic discovery engine and the developer-ready PoC walkthrough.
The live discovery test is opt-in (``-m live``) and auto-skips when no lab is running.

Author: Aditya Putra Ramadhan (NIM: 11230910000016)
"""

import os
import sys

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

import pytest
from rich.console import Console

# Ensure project root is in sys.path
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from core.config import TargetConfig, UserCredential
from core.discovery import EndpointDiscovery
from core.poc_generator import PoCGenerator, VulnerabilityPoC
from core.runner import TestExecutionResult

console = Console()


# --------------------------------------------------------------------------- #
# Discovery (offline unit tests)
# --------------------------------------------------------------------------- #
def test_idor_parameter_extraction():
    """Verify that IDOR candidate parameters are properly detected."""
    discovery = EndpointDiscovery(base_url="http://localhost:3000")

    assert discovery._extract_idor_parameter("/api/orders/{id}") == "id"
    assert discovery._extract_idor_parameter("/rest/profile/:user_id") == "user_id"
    assert discovery._extract_idor_parameter("/api/basket/checkout", ["basket_id", "coupon"]) == "basket_id"
    # A path/fields combination with no identifier convention yields None
    assert discovery._extract_idor_parameter("/api/basket/checkout", ["coupon"]) is None


def test_probe_candidates_are_target_agnostic(monkeypatch):
    """
    Code-generated discovery candidates are composed generically, with NO hardcoded
    app routes. (Target-specific extras live only in the EXTERNAL, optional config
    file data/probe_candidates.json — never in the source tree.)
    """
    discovery = EndpointDiscovery(base_url="http://localhost:3000")
    # Isolate the CODE-generated candidates from the external config file.
    monkeypatch.setattr(discovery, "_load_extra_candidates", lambda: [])
    candidates = discovery._generate_probe_candidates()

    assert len(candidates) > 0
    assert all(c.startswith("/") for c in candidates)
    # Generic REST building blocks only — no application-specific route literals
    for banned in ["/api/kebutuhans", "/api/transaksis", "/api/activity-logs", "/rest/basket"]:
        assert banned not in candidates, f"code must not hardcode app route {banned}"
    # The generic generator DOES include conventional resource nouns
    assert "/api/users" in candidates and "/api/orders" in candidates


# --------------------------------------------------------------------------- #
# Foundation: static JS route extraction + SPA-shell vs protected-401 heuristic
# --------------------------------------------------------------------------- #
def test_extract_routes_from_js_recovers_template_and_host_prefixed_routes():
    """
    SPA bundles declare backend routes as literals; the extractor must recover them
    from the target's OWN code (no hardcoded route list).

    Regression guard for the real Juice Shop cases that a naive regex misses:
      * ``${this.hostServer}/rest/basket/${e}``  ->  /rest/basket/{id}
      * ``/rest/products/search?q=${e}``          ->  /rest/products/search
    """
    js = """
    const base = `${this.hostServer}/rest/basket/${e}`;
    const search = this.http.get(`/rest/products/search?q=${query}`);
    const users = "/api/Users";
    const junk = "not-a-route";
    """
    routes = EndpointDiscovery.extract_routes_from_js(js)

    assert "/rest/basket/{id}" in routes, "host-prefixed template literal must be recovered"
    assert "/rest/products/search" in routes, "query-suffixed route must be recovered"
    assert "/api/Users" in routes, "plain string literal must be recovered"
    assert not any(r.startswith("/not") for r in routes), "must not invent non-API routes"
    # A bare prefix with < 2 segments is never emitted
    assert all(r.count("/") >= 2 for r in routes)


def test_interleave_by_prefix_does_not_starve_a_prefix():
    """A naive sorted()[:N] cap lets /api/* starve /rest/*; fair ordering must not."""
    routes = {f"/api/r{i}" for i in range(20)} | {"/rest/basket/{id}", "/rest/user/login"}
    ordered = EndpointDiscovery._interleave_by_prefix(routes, limit=10)

    assert len(ordered) == 10
    # Both families survive the cap
    assert any(p.startswith("/rest/") for p in ordered)
    assert any(p.startswith("/api/") for p in ordered)


def test_extract_routes_resolves_reused_host_variable_by_proximity():
    """
    SPA services assign a route prefix to a REUSED variable name (e.g. `host`) and then
    build routes from it (`${this.host}/${e}/reviews`). The extractor must resolve each
    occurrence against the NEAREST PRECEDING assignment, so a sub-resource route is
    recovered even though `host` is defined many times for different resources.
    """
    js = (
        'hostServer=L$.hostServer;host=this.hostServer+`/api/Users`;'
        'list(){return this.http.get(`${this.host}`)}'
        'hostServer=L$.hostServer;host=this.hostServer+`/rest/products`;'
        'get(e){return this.http.get(`${this.host}/${e}/reviews`)}'
    )
    routes = EndpointDiscovery.extract_routes_from_js(js)
    assert "/rest/products/{id}/reviews" in routes, routes
    assert "/api/Users" in routes


def test_extract_routes_joins_variable_prefix_with_literal_suffix():
    """
    An Angular service may build a route by appending a LITERAL to a variable-held base:
        host = this.hostServer + `/rest/admin`
        getApplicationConfiguration() { return this.http.get(this.host + `/application-configuration`) }
    Neither fragment alone is the real route; the extractor must JOIN them so the full
    `/rest/admin/application-configuration` is recovered (a truncated `/rest/admin` would
    miss the endpoint entirely). Generic: only literals are concatenated.
    """
    js = (
        'hostServer=L$.hostServer;host=this.hostServer+`/rest/admin`;'
        'getApplicationConfiguration(){return this.http.get(this.host+`/application-configuration`)}'
        'getApplicationVersion(){return this.http.get(this.host+`/application-version`)}'
    )
    routes = EndpointDiscovery.extract_routes_from_js(js)
    assert "/rest/admin/application-configuration" in routes, routes
    assert "/rest/admin/application-version" in routes, routes


def test_extract_routes_joins_by_proximity_not_global_last_write():
    """
    `host` is reused across services. The join must use the NEAREST PRECEDING assignment,
    so a suffix is attached to the CORRECT base rather than the last one in the file.
    """
    js = (
        'host=this.hostServer+`/rest/admin`;'
        'getConfig(){return this.http.get(this.host+`/application-configuration`)}'
        'host=this.hostServer+`/api/Products`;'
        'list(){return this.http.get(`${this.host}`)}'
    )
    routes = EndpointDiscovery.extract_routes_from_js(js)
    assert "/rest/admin/application-configuration" in routes, routes
    # It must NOT have (wrongly) attached the admin suffix to the Products base.
    assert "/api/Products/application-configuration" not in routes, routes


def test_spa_shell_heuristic_keeps_protected_401_as_live(mock_server):
    """
    The core fix: a protected API that answers 401/403 with an HTML error page is a REAL
    endpoint (prime BAC candidate) and must NOT be discarded as an SPA fallback shell.
    A 200 + HTML body, by contrast, IS the client-side router shell.
    """
    import httpx

    # Protected 401+HTML (a real endpoint) vs success 200+HTML (the SPA router shell).
    mock_server.add("GET", "/api/protected", status=401, content_type="text/html",
                    body="<html><title>UnauthorizedError</title></html>")
    mock_server.add("GET", "/spa/route", status=200, content_type="text/html",
                    body="<!doctype html><html><body>SPA shell</body></html>")
    with httpx.Client(base_url=mock_server.base_url) as c:
        protected = c.get("/api/protected")
        shell = c.get("/spa/route")

    assert EndpointDiscovery._response_is_spa_shell(protected) is False, "401+HTML is a real protected endpoint"
    assert EndpointDiscovery._response_is_spa_shell(shell) is True, "200+HTML is the SPA shell"


def test_discover_login_endpoint_is_proven_by_token_not_hardcoded(mock_server):
    """
    Login auto-discovery must accept a candidate ONLY when a real POST yields an auth
    token. A route that merely returns 200 (e.g. the SPA shell) must be rejected.
    """
    # A decoy route that answers 200 but carries no token
    mock_server.add_json("POST", "/api/auth", {"ok": True})
    # The genuine login endpoint returns a JWT
    mock_server.add_json("POST", "/api/login", {"token": "eyJhbG...6MX0.sig"})

    discovery = EndpointDiscovery(base_url=mock_server.base_url)
    # Avoid the network-heavy full crawl: seed candidates from a tiny route set.
    import core.discovery as disc_mod
    original = discovery.discover
    discovery.discover = lambda verify_live=True: []  # no bundle routes on the mock
    try:
        found = discovery.discover_login_endpoint({"email": "a@b.c", "password": "x"})
    finally:
        discovery.discover = original

    assert found == "/api/login", "must pick the token-issuing route, not the 200 decoy"


def test_spider_walks_es_module_graph_and_api_base(mock_server):
    """
    Dev-server SPAs (Vite/webpack) serve many ES modules, not one bundle. The spider must
    walk `import`/`import()` edges and reconstruct routes from a declared API base
    (`API_BASE_URL = ".../api"` + relative "/stocks" -> "/api/stocks").
    """
    # index.html loads one entry module
    mock_server.add("GET", "/", content_type="text/html",
                    body='<html><body><script type="module" src="/src/main.tsx"></script></body></html>')
    # entry imports a services module (relative specifier)
    mock_server.add("GET", "/src/main.tsx", content_type="application/javascript",
                    body='import { api } from "./services/api";\napi();')
    # services module declares an API base and uses relative route fragments
    mock_server.add("GET", "/src/services/api.ts", content_type="application/javascript",
                    body=(
                        'const API_BASE_URL = "http://127.0.0.1:8000/api";\n'
                        'fetch(`${API_BASE_URL}/stocks`);\n'
                        'fetch(`${API_BASE_URL}/stocks/${stockId}`);\n'
                        'fetch(`${API_BASE_URL}/users`);\n'
                    ))

    discovery = EndpointDiscovery(base_url=mock_server.base_url)
    eps = discovery.spider_web_application()
    paths = {e.path for e in eps}

    assert "/api/stocks" in paths, "relative fragment + API base must yield /api/stocks"
    assert "/api/users" in paths
    assert "/api/stocks/{id}" in paths, "template interpolation must normalize to {id}"


def test_probe_respects_time_budget(mock_server, monkeypatch):
    """
    A slow backend must not stall discovery. The probe sweep stops once its wall-clock
    budget is spent and returns whatever it found (graceful degradation, no hang).
    """
    import time as _time
    # Every probe candidate is slow (0.5s), and there are many.
    def _slow_handler(req):
        _time.sleep(0.5)
        return {"status": 200, "content_type": "application/json", "body": {"ok": True}}
    mock_server.add_handler("GET", "^/api/.*", _slow_handler)

    discovery = EndpointDiscovery(base_url=mock_server.base_url)
    discovery.PROBE_TIME_BUDGET_SECONDS = 2.0   # tight budget for the test

    t0 = _time.monotonic()
    discovery.probe_common_api_endpoints()
    elapsed = _time.monotonic() - t0

    # Must stop near the budget, NOT run through all ~125 candidates.
    assert elapsed < 6.0, f"probe must respect its time budget (took {elapsed:.1f}s)"


# --------------------------------------------------------------------------- #
# PoC generator (offline unit test)
# --------------------------------------------------------------------------- #
def test_poc_generator_horizontal_idor():
    """Verify that PoCGenerator creates accurate reproduction guides for Horizontal IDOR."""
    mock_result = TestExecutionResult(
        scenario="Horizontal IDOR (BOLA) - Unauthorized Resource Access",
        target_url="http://localhost:3000/rest/basket/3",
        method="GET",
        acting_user="user_a",
        target_object_owner="user_b",
        request_headers={"Authorization": "Bearer eyJhbG...oken"},
        request_body=None,
        response_status_code=200,
        response_headers={"content-type": "application/json"},
        response_body='{"status":"success","data":{"id":3,"UserId":3,"Products":[{"id":4,"name":"Juice"}]}}',
        is_vulnerable=True,
        evidence="User 'user_a' accessed basket of 'user_b'",
    )

    poc = PoCGenerator.generate_poc(mock_result, object_param="id")

    assert isinstance(poc, VulnerabilityPoC)
    assert "Horizontal IDOR" in poc.vulnerability_title
    assert poc.cwe_id.startswith("CWE-639")
    assert poc.severity == "HIGH"
    assert len(poc.browser_reproduction_steps) >= 5
    assert "curl" in poc.curl_command
    # The cURL must reproduce the request: it carries the Authorization header
    # (needed for a developer to replay the PoC against the local lab).
    assert "Authorization: Bearer" in poc.curl_command
    assert poc.target_object_id == "id"
    assert "Secure Code Remediation" in poc.remediation_snippet


# --------------------------------------------------------------------------- #
# Multi-user configuration constraint (offline unit test)
# --------------------------------------------------------------------------- #
def test_multi_user_validation():
    """Verify that TargetConfig validates N >= 3 users."""
    custom_cfg = TargetConfig(base_url="http://localhost:8080")
    assert not custom_cfg.has_minimum_users(), "Config with 0 users should not meet minimum"

    custom_cfg.add_user(UserCredential(user_key="user_a", email="a@test.com", password="pwd"))
    custom_cfg.add_user(UserCredential(user_key="user_b", email="b@test.com", password="pwd"))
    assert not custom_cfg.has_minimum_users(), "Config with 2 users should not meet minimum"

    custom_cfg.add_user(UserCredential(user_key="admin", email="admin@test.com", password="pwd", role="admin"))
    assert custom_cfg.has_minimum_users(), "Config with 3 users must meet minimum"


# --------------------------------------------------------------------------- #
# Live discovery (opt-in): real target application
# --------------------------------------------------------------------------- #
@pytest.mark.live
def test_dynamic_spider_against_local_target(live_target_url):
    """Verify EndpointDiscovery can dynamically discover endpoints on a live local target.

    Uses the ``live_target_url`` fixture, which auto-selects whichever lab is up
    (GudangKu :5173 or Juice Shop :3000) and skips cleanly if none is running.
    """
    console.print(f"\n[bold cyan]1. Testing Dynamic Discovery against {live_target_url}...[/bold cyan]")

    discovery = EndpointDiscovery(base_url=live_target_url)
    discovered = discovery.discover(verify_live=False)

    console.print(f"[green]✔ Discovery found {len(discovered)} endpoints.[/green]")
    assert len(discovered) > 0, "dynamic discovery should find at least 1 endpoint on a live target"
    assert {ep.source for ep in discovered}, "each discovered endpoint should record its source"
