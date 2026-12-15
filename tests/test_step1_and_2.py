"""
Pytest suite for Langkah 1 (Ground Truth) & Langkah 2 (Session Manager + Deterministic Runner).

Converted from the original manual ``main()`` verification script into real, hermetic
pytest tests. Everything here runs OFFLINE against an in-process mock HTTP server, so
`pytest tests/ -q` is a trustworthy regression gate without a live lab.

Covered behavior:
  * Ground-truth dataset schema & sanity (the thesis "answer key").
  * Session harvesting via token injection (no network) and via real login (mock HTTP).
  * Deterministic HTTP runner: horizontal IDOR leak, SPA-fallback false-positive guard,
    403 access-denied, parameter tampering (echo vs ignored), response consistency,
    vertical privilege escalation and unauthenticated access.

Author: Aditya Putra Ramadhan (NIM: 11230910000016)
"""

import json
import os

import pytest

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


# =========================================================================== #
# Langkah 1 — Ground Truth dataset
# =========================================================================== #
def test_ground_truth_dataset_is_valid():
    """Every ground-truth answer key must be present, complete, and well-formed."""
    import glob
    gt_files = sorted(glob.glob(os.path.join(PROJECT_ROOT, "data", "ground_truth*.json")))
    assert gt_files, "at least one ground-truth file is required for scientific evaluation"

    required = {"id", "path", "method", "vulnerable", "vulnerability_type"}
    for gt_path in gt_files:
        with open(gt_path, "r", encoding="utf-8") as f:
            gt = json.load(f)
        name = os.path.basename(gt_path)
        assert gt["target_name"], f"{name}: target_name must be set"
        assert gt.get("base_url"), f"{name}: base_url must be set"
        endpoints = gt["endpoints"]
        assert len(endpoints) == gt["total_endpoints"], \
            f"{name}: declared total must match actual endpoint count"

        ids = set()
        for ep in endpoints:
            assert required.issubset(ep.keys()), f"{name}: endpoint {ep.get('id')} missing keys"
            assert isinstance(ep["vulnerable"], bool)
            assert ep["path"].startswith("/"), f"{name}: path must be absolute: {ep['path']}"
            assert ep["method"] in {"GET", "POST", "PUT", "PATCH", "DELETE"}
            assert ep["id"] not in ids, f"{name}: duplicate ground-truth id: {ep['id']}"
            ids.add(ep["id"])


def test_ground_truth_has_supervisor_baseline_columns():
    """
    Thesis requirement (supervisor): every ground-truth row must carry the BAC baseline —
    attacker role, target role, tested parameter, expected access, and vulnerability
    status — so the matrix is auditable, not an ad-hoc list.
    """
    import glob
    baseline = {"attacker_role", "target_role", "expected_access", "vulnerability_status"}
    for gt_path in sorted(glob.glob(os.path.join(PROJECT_ROOT, "data", "ground_truth*.json"))):
        with open(gt_path, "r", encoding="utf-8") as f:
            gt = json.load(f)
        name = os.path.basename(gt_path)
        for ep in gt["endpoints"]:
            missing = baseline - set(ep.keys())
            assert not missing, f"{name}: {ep.get('id')} missing baseline columns {missing}"
            # Vulnerable rows must name the challenge they map to (anti-cherry-picking)
            if ep["vulnerable"]:
                assert ep.get("challenge_name") or ep.get("challenge"), \
                    f"{name}: vulnerable {ep['id']} must map to an official challenge"
                assert ep["expected_access"] == "Denied", \
                    f"{name}: vulnerable {ep['id']} must be Expected=Denied"
                assert ep["vulnerability_status"] == "Vulnerable"
            else:
                assert ep["vulnerability_status"] == "Secure"


def test_ground_truth_has_mixed_labels():
    """
    A benchmark with only one class cannot validate precision/recall — require both.

    The PRIMARY thesis benchmark (Juice Shop) must be rich: several vulnerabilities AND
    enough secure endpoints to prove the tool does not cry wolf. Secondary/extra targets
    (e.g. a small public practice lab) only need at least one of each — a compact target
    is still a valid benchmark, and demanding a large sample from it would be arbitrary.
    """
    import glob
    for gt_path in sorted(glob.glob(os.path.join(PROJECT_ROOT, "data", "ground_truth*.json"))):
        name = os.path.basename(gt_path)
        with open(gt_path, "r", encoding="utf-8") as f:
            endpoints = json.load(f)["endpoints"]
        vulnerable = [e for e in endpoints if e["vulnerable"]]
        secure = [e for e in endpoints if not e["vulnerable"]]
        assert vulnerable and secure, f"{name}: need both vulnerable and secure endpoints"

        # The primary benchmark carries the statistical weight of the thesis.
        if name == "ground_truth.json":
            assert len(vulnerable) >= 3, f"{name}: need several true vulnerabilities"
            assert len(secure) >= 2, f"{name}: need secure endpoints to test false positives"

        # Every vulnerable endpoint must name a CWE (academic traceability)
        for ep in vulnerable:
            assert ep.get("cwe"), f"{name}: {ep['id']} must reference a CWE id"


# =========================================================================== #
# Langkah 2 — Session Manager
# =========================================================================== #
def test_session_manager_injects_tokens_without_network(patched_config):
    """With pre-injected tokens, harvesting must succeed with zero HTTP requests."""
    from core.session_manager import SessionManager

    sm = SessionManager()
    sessions = sm.harvest_all_sessions()

    assert set(sessions.keys()) == {"user_a", "user_b", "admin"}
    assert sessions["user_a"].token == "token-a"
    assert sessions["user_b"].token == "token-b"
    assert sessions["admin"].role == "admin"
    assert sm.get_auth_header("user_a") == {"Authorization": "Bearer token-a"}
    sm.close()


def test_session_manager_unknown_user_raises(patched_config):
    from core.session_manager import SessionManager

    sm = SessionManager()
    with pytest.raises(ValueError, match="not found in configuration"):
        sm.login("ghost_user")
    sm.close()


def test_session_manager_real_login_parses_token_and_identity(patched_config, mock_server, monkeypatch):
    """
    Case 2 path: an actual POST whose JSON token is parsed GENERICALLY.

    The response uses a nested shape (`authentication.token` + a `bid` id). The parser
    must locate the token and surface the id WITHOUT any target-specific key being
    hardcoded — the id simply lands in the generic `identity` map.
    """
    from core.config import config, UserCredential
    from core.session_manager import SessionManager

    mock_server.add_json(
        "POST", "/rest/user/login",
        {"authentication": {"token": "jwt.header.payload", "bid": 42}},
    )
    # A user with NO pre-injected token forces the automated-login branch.
    monkeypatch.setattr(config, "users", {
        "user_a": UserCredential(user_key="user_a", email="a@test.com", password="pwd"),
    })

    sm = SessionManager()
    session = sm.login("user_a")

    assert session.token == "jwt.header.payload"
    # The nested id is discovered generically (no 'bid' hardcoded anywhere in the parser).
    assert session.identity.get("bid") == 42
    # The request really hit the mock login endpoint
    login_req = mock_server.last_request("/rest/user/login")
    assert login_req is not None and login_req["method"] == "POST"
    sm.close()


def test_session_manager_parses_unfamiliar_token_shape(patched_config, mock_server, monkeypatch):
    """
    Generality guard: a target that names things completely differently must still work.
    No 'authentication'/'bid'/'token' — just a nested 'result.credential' + 'result.ownerRef'.
    """
    from core.config import config, UserCredential
    from core.session_manager import SessionManager

    mock_server.add_json(
        "POST", "/api/session",
        {"result": {"credential": "eyJhbGciOiJIUzI1NiJ9.eyJpZCI6N30.sig9", "ownerRef": 7, "role": "staff"}},
    )
    monkeypatch.setattr(config, "login_endpoint", "/api/session")
    monkeypatch.setattr(config, "users", {
        "user_a": UserCredential(user_key="user_a", email="a@test.com", password="pwd"),
    })

    sm = SessionManager()
    session = sm.login("user_a")

    # The unfamiliar token key is found by JWT shape (not by a hardcoded name).
    assert session.token == "eyJhbGciOiJIUzI1NiJ9.eyJpZCI6N30.sig9"
    # The unfamiliar id key still surfaces for the LLM to reason about.
    assert session.identity.get("ownerRef") == 7
    sm.close()


# =========================================================================== #
# Langkah 2 — Deterministic Runner (real HTTP against the mock server)
# =========================================================================== #
def _runner(patched_config):
    from core.session_manager import SessionManager
    from core.runner import DeterministicRunner

    sm = SessionManager()
    sm.harvest_all_sessions()
    return DeterministicRunner(sm), sm


def test_runner_horizontal_idor_detects_leak(patched_config, mock_server):
    """User A reads User B's basket and gets real JSON data -> vulnerability recorded."""
    # A protected resource: 401 without a token, 200 with one. This is what makes the
    # anonymous baseline meaningful (a public 200 must NOT be flagged as IDOR).
    def handler(req):
        if not (req.get("headers") or {}).get("authorization"):
            return {"status": 401, "content_type": "application/json", "body": {"error": "Unauthorized"}}
        return {"status": 200, "content_type": "application/json",
                "body": {"status": "success", "data": {"id": 2, "UserId": 3}}}
    mock_server.add_handler("GET", "/rest/basket/2", handler)
    runner, sm = _runner(patched_config)

    result = runner.test_horizontal_idor(
        path_template="/rest/basket/{id}", acting_user="user_a", target_owner="user_b", object_id=2
    )

    assert result.response_status_code == 200
    assert result.is_vulnerable is True
    assert result.is_html_fallback is False
    assert "IDOR DETECTED" in result.evidence
    # The acting user's own token was sent, not the victim's. (The anonymous baseline adds
    # a later token-less probe, so check the authenticated request explicitly.)
    authed = [r for r in mock_server.requests
              if r["path"] == "/rest/basket/2" and (r.get("headers") or {}).get("authorization")]
    assert authed and authed[-1]["headers"]["authorization"] == "Bearer token-a"
    runner.close(); sm.close()


def test_runner_enumerates_object_id_on_404(patched_config, mock_server):
    """
    A 404 means 'no such object', not 'access denied'. When the agent guesses an id that
    does not exist (e.g. already deleted by an earlier probe), the runner must enumerate
    neighbouring ids, find one that IS present, and re-issue the SAME cross-user request.
    Mirrors a human pentester; generic (no route/field hardcoded).
    """
    # id=7 exists and leaks another user's data; every other id is 404.
    def handler(req):
        if not (req.get("headers") or {}).get("authorization"):
            return {"status": 401, "content_type": "application/json", "body": {"error": "Unauthorized"}}
        return {"status": 200, "content_type": "application/json",
                "body": {"status": "success", "data": {"id": 7, "UserId": 3}}}
    mock_server.add_handler("GET", "/api/Widgets/7", handler)
    mock_server.add_handler("GET", "/api/Widgets/{id}", lambda req: (
        {"status": 404, "content_type": "application/json", "body": {"error": "Not found"}}))
    runner, sm = _runner(patched_config)

    # Agent guesses id=2 (nonexistent) -> runner should enumerate up to 7 and succeed.
    result = runner.test_horizontal_idor(
        path_template="/api/Widgets/{id}", acting_user="user_a",
        target_owner="user_b", object_id=2,
    )

    assert result.response_status_code == 200, "enumeration should find the existing id"
    assert result.is_vulnerable is True
    assert "/api/Widgets/7" in result.target_url
    assert "IDOR DETECTED" in result.evidence
    runner.close(); sm.close()


def test_runner_discovers_live_id_from_collection(patched_config, mock_server):
    """
    A stale/deleted id (404) must be recovered by READING the collection to learn a REAL id
    — not by a blind 1..N sweep. Here the only live object has id=99 (far outside the sweep
    range), so success proves the read-the-collection strategy is used.
    """
    # Collection read (no id) lists a live record with id=99.
    mock_server.add_handler("GET", "/api/Widgets", lambda req: (
        {"status": 200, "content_type": "application/json",
         "body": {"status": "success", "data": [{"id": 99, "UserId": 3, "label": "x"}]}}))
    # The single live item leaks another user's data; any other id is 404.
    def item(req):
        if not (req.get("headers") or {}).get("authorization"):
            return {"status": 401, "content_type": "application/json", "body": {"error": "Unauthorized"}}
        return {"status": 200, "content_type": "application/json",
                "body": {"status": "success", "data": {"id": 99, "UserId": 3}}}
    mock_server.add_handler("GET", "/api/Widgets/99", item)
    mock_server.add_handler("GET", "/api/Widgets/{id}", lambda req: (
        {"status": 404, "content_type": "application/json", "body": {"error": "Not found"}}))
    runner, sm = _runner(patched_config)

    # Agent guesses id=2 (deleted/nonexistent); the runner must find id=99 via the collection.
    result = runner.test_horizontal_idor(
        path_template="/api/Widgets/{id}", acting_user="user_a",
        target_owner="user_b", object_id=2,
    )
    assert result.response_status_code == 200
    assert result.is_vulnerable is True
    assert "/api/Widgets/99" in result.target_url
    runner.close(); sm.close()


def test_runner_rejects_no_effect_mutation_false_positive(patched_config, mock_server):
    """
    A WRITE can answer HTTP 200 while changing NOTHING (e.g. PATCH a review by an id that
    matches no record -> {"modified":0}). That is NOT a cross-user boundary violation and
    must not be reported as vulnerable (anti-false-positive). Generic: the server's own
    affected-row count is the discriminator.
    """
    mock_server.add_handler("PATCH", "/rest/products/reviews", lambda req: (
        {"status": 200, "content_type": "application/json",
         "body": {"modified": 0, "original": [], "updated": []}}))
    runner, sm = _runner(patched_config)

    result = runner.test_horizontal_idor(
        path_template="/rest/products/reviews", acting_user="user_a",
        target_owner="user_b", object_id="nonexistent-id",
        method="PATCH", payload={"id": "nonexistent-id", "message": "x"}, param_name="id",
    )
    assert result.response_status_code == 200
    assert result.is_vulnerable is False, "a 0-effect mutation must NOT be flagged"
    assert "no record was affected" in result.evidence
    runner.close(); sm.close()


def test_runner_reports_real_effect_mutation(patched_config, mock_server):
    """A WRITE that DOES affect a record (modified>=1) is a genuine cross-user violation."""
    def handler(req):
        if not (req.get("headers") or {}).get("authorization"):
            return {"status": 401, "content_type": "application/json", "body": {"error": "Unauthorized"}}
        return {"status": 200, "content_type": "application/json",
                "body": {"modified": 1, "original": [{"author": "user_b@x", "message": "old"}],
                         "updated": [{"author": "user_b@x", "message": "x"}]}}
    mock_server.add_handler("PATCH", "/rest/products/reviews", handler)
    runner, sm = _runner(patched_config)

    result = runner.test_horizontal_idor(
        path_template="/rest/products/reviews", acting_user="user_a",
        target_owner="user_b", object_id="real-id",
        method="PATCH", payload={"id": "real-id", "message": "x"}, param_name="id",
    )
    assert result.is_vulnerable is True
    assert "IDOR DETECTED" in result.evidence
    runner.close(); sm.close()


def test_runner_rejects_spa_fallback_false_positive(patched_config, mock_server):
    """C1 regression guard: HTTP 200 + index.html must NEVER count as vulnerable."""
    mock_server.add_html("GET", "/rest/basket/2")
    runner, sm = _runner(patched_config)

    result = runner.test_horizontal_idor(
        path_template="/rest/basket/{id}", acting_user="user_a", target_owner="user_b", object_id=2
    )

    assert result.response_status_code == 200
    assert result.is_html_fallback is True
    assert result.is_vulnerable is False, "SPA router fallback is not a data disclosure"
    assert "frontend HTML SPA fallback" in result.evidence
    runner.close(); sm.close()


def test_runner_horizontal_idor_403_is_secure(patched_config, mock_server):
    mock_server.add("GET", "/rest/basket/2", status=403, body={"error": "forbidden"})
    runner, sm = _runner(patched_config)

    result = runner.test_horizontal_idor(
        path_template="/rest/basket/{id}", acting_user="user_a", target_owner="user_b", object_id=2
    )
    assert result.response_status_code == 403
    assert result.is_vulnerable is False
    runner.close(); sm.close()


def test_runner_parameter_tampering_confirmed_when_echoed(patched_config, mock_server):
    """Server accepts AND reflects the tampered role -> mass-assignment confirmed."""
    mock_server.add_json("POST", "/api/users/1", {"id": 1, "role": "admin"})
    runner, sm = _runner(patched_config)

    result = runner.test_parameter_tampering(
        endpoint_path="/api/users/1", acting_user="user_a",
        param_name="role", tampered_value="admin", method="POST",
    )
    assert result.is_vulnerable is True
    assert "PARAMETER TAMPERING" in result.evidence
    runner.close(); sm.close()


def test_runner_parameter_tampering_ignored_is_secure(patched_config, mock_server):
    """Server accepts the request but does NOT reflect the tampered value -> secure."""
    mock_server.add_json("POST", "/api/users/1", {"id": 1, "role": "customer"})
    runner, sm = _runner(patched_config)

    result = runner.test_parameter_tampering(
        endpoint_path="/api/users/1", acting_user="user_a",
        param_name="role", tampered_value="admin", method="POST",
    )
    assert result.is_vulnerable is False
    assert "NOT reflected" in result.evidence
    runner.close(); sm.close()


def test_runner_hpp_fallback_detects_duplicate_key_bypass(patched_config, mock_server):
    """
    Multi-step reasoning: when the server REJECTS the tampered ownership field
    (e.g. 401 "Invalid BasketId"), the runner must retry with a DUPLICATED key
    (own value first, foreign last) and confirm the vulnerability if the server
    then accepts it. This is the generic HPP bypass — no field/route hardcoded.
    """
    # The actor's own basket id (from the login identity), distinct from the victim's.
    patched_config.users["user_a"].identity = {"id": 2, "bid": "2"}

    def handler(req):
        body = req.get("body") or ""
        # Reject a single foreign BasketId; accept only when the key appears twice.
        if body.count('"BasketId"') >= 2:
            return {"status": 200, "content_type": "application/json",
                    "body": {"status": "success", "data": {"BasketId": "1", "quantity": 1}}}
        return {"status": 401, "content_type": "application/json",
                "body": {"error": "Invalid BasketId"}}
    mock_server.add_handler("POST", "/api/BasketItems", handler)

    runner, sm = _runner(patched_config)
    result = runner.test_parameter_tampering(
        endpoint_path="/api/BasketItems", acting_user="user_a",
        param_name="BasketId", tampered_value="1", method="POST",
        payload={"ProductId": 1, "BasketId": "2", "quantity": 1},
    )
    assert result.is_vulnerable is True, "HPP fallback must surface the real boundary"
    assert runner._last_hpp_used is True
    # The retry body carried the key twice (duplicate), own value first.
    sent = mock_server.requests[-1]["body"]
    assert sent.count('"BasketId"') == 2
    runner.close(); sm.close()


def test_runner_response_consistency_identical_bodies_is_vulnerable(patched_config, mock_server):
    """Byte-identical (id-normalized) responses for own vs foreign object -> IDOR signal."""
    # Handler echoes the requested id so that, after normalization, both bodies match.
    mock_server.add_handler(
        "GET", r"^/rest/basket/\d+$",
        lambda req: {"status": 200, "content_type": "application/json",
                     "body": {"status": "success", "data": {"basketId": req["path"].rsplit("/", 1)[-1]}}},
    )
    runner, sm = _runner(patched_config)

    result = runner.test_response_consistency(
        path_template="/rest/basket/{id}", acting_user="user_a", target_owner="user_b",
        own_object_id=1, other_object_id=2,
    )
    assert result.is_vulnerable is True
    assert "RESPONSE CONSISTENCY VIOLATION" in result.evidence
    runner.close(); sm.close()


def test_opaque_string_id_never_reaches_url(patched_config, mock_server):
    """
    CRITICAL SAFETY REGRESSION TEST (thesis tooling must never DoS its own target).

    A record's opaque identifier (Mongo "_id" like "zuj3wMopNp4jz6jSH", UUID, slug) must
    never be materialized into a URL path segment: some stacks build a server-side
    expression from it (Juice Shop: `$where: 'this.product == ' + id`), which throws a
    ReferenceError and KILLS the process — aborting the whole audit (observed twice).

    The IDOR sweep reads a live id from the collection; this test proves an opaque id is
    filtered out of the URL candidates and the probe only ever uses numeric ids.
    """
    OPAQUE = "zuj3wMopNp4jz6jSH"
    seen_paths = []

    def reviews_handler(req):
        seen_paths.append(req["path"])
        # The victim's review carries an opaque _id; the API itself keys on numeric ids.
        return {"status": 200, "content_type": "application/json",
                "body": {"status": "success", "data": [
                    {"product": "1", "message": "victim review", "author": "bender@juice-sh.op",
                     "_id": OPAQUE},
                ]}}

    mock_server.add_handler("GET", r"^/rest/products/\d+/reviews$", reviews_handler)
    # Victim-owned lookup is done against the same shape.
    mock_server.add_handler("GET", r"^/rest/products/reviews$", reviews_handler)
    # The probe target: same handler so enumeration "finds" a record.
    mock_server.add_handler("GET", r"^/rest/basket/\d+$",
                            lambda req: {"status": 200, "content_type": "application/json",
                                         "body": {"status": "success", "data": []}})
    runner, sm = _runner(patched_config)

    result = runner.test_horizontal_idor(
        path_template="/rest/products/{id}/reviews", acting_user="user_a",
        target_owner="user_b", object_id=3, method="GET", param_name="id",
    )

    for p in seen_paths:
        assert OPAQUE not in p, f"opaque id leaked into URL: {p}"
    runner.close(); sm.close()


def test_runner_response_consistency_different_bodies_is_secure(patched_config, mock_server):
    mock_server.add_handler(
        "GET", r"^/rest/basket/\d+$",
        lambda req: {"status": 200, "content_type": "application/json",
                     "body": {"owner": "user_a" if req["path"].endswith("/1") else "user_b"}},
    )
    runner, sm = _runner(patched_config)

    result = runner.test_response_consistency(
        path_template="/rest/basket/{id}", acting_user="user_a", target_owner="user_b",
        own_object_id=1, other_object_id=2,
    )
    assert result.is_vulnerable is False
    assert "differ" in result.evidence.lower()
    runner.close(); sm.close()


def test_runner_vertical_and_unauthenticated(patched_config, mock_server):
    # Admin endpoint: authorized user gets 200, ANONYMOUS gets 401 -> real escalation.
    mock_server.add_handler("GET", "/rest/admin/application-configuration", lambda req: {
        "status": 200 if req["headers"].get("authorization") else 401,
        "content_type": "application/json",
        "body": {"config": {"secret": True}} if req["headers"].get("authorization") else {"error": "unauthorized"},
    })
    mock_server.add_json("GET", "/api/SecurityQuestions", {"q": ["mother's maiden name"]})
    runner, sm = _runner(patched_config)

    vertical = runner.test_vertical_privilege_escalation(
        endpoint_path="/rest/admin/application-configuration", low_priv_user="user_a"
    )
    assert vertical.is_vulnerable is True
    assert "PRIVILEGE ESCALATION" in vertical.evidence

    unauth = runner.test_unauthenticated_access(endpoint_path="/api/SecurityQuestions")
    assert unauth.is_vulnerable is True
    assert unauth.request_headers == {}, "unauthenticated probe must send no auth header"
    runner.close(); sm.close()


def test_vertical_escalation_suppressed_for_public_endpoint(patched_config, mock_server):
    """
    FP guard: a PUBLIC endpoint answers 2xx to everyone. The low-priv user succeeding there
    is NOT privilege escalation — an anonymous caller is not denied by authorization.
    (Juice Shop's POST /api/Users registration was exactly this false positive.)
    """
    # Public endpoint: 2xx with OR without credentials.
    mock_server.add_json("POST", "/api/Users", {"status": "success", "id": 42}, status=201)
    runner, sm = _runner(patched_config)

    result = runner.test_vertical_privilege_escalation(
        endpoint_path="/api/Users", low_priv_user="user_a", method="POST",
        payload={"email": "x@y.z", "password": "p"},
    )
    assert result.is_vulnerable is False, "public endpoint must not be flagged as escalation"
    assert "authorization boundary" in result.evidence
    runner.close(); sm.close()


def test_vertical_escalation_ignores_non_auth_4xx_for_anonymous(patched_config, mock_server):
    """
    A 400/409/422 from the anonymous baseline is a business-logic error (e.g. "email must be
    unique"), NOT an authorization denial — so it must not be mistaken for a protected endpoint.
    """
    def handler(req):
        # Authenticated replay succeeds; anonymous replay hits a uniqueness/validation error.
        if req["headers"].get("authorization"):
            return {"status": 201, "content_type": "application/json", "body": {"id": 1}}
        return {"status": 400, "content_type": "application/json", "body": {"error": "email must be unique"}}

    mock_server.add_handler("POST", "/api/register", handler)
    runner, sm = _runner(patched_config)

    result = runner.test_vertical_privilege_escalation(
        endpoint_path="/api/register", low_priv_user="user_a", method="POST",
        payload={"email": "x@y.z", "password": "p"},
    )
    assert result.is_vulnerable is False, "a non-auth 4xx is not proof of an access boundary"
    runner.close(); sm.close()


def test_horizontal_idor_populates_recovery_trace(patched_config, mock_server):
    """Observability: tiap probe horizontal mengisi recovery_trace (jejak write-recovery:
    final_status/hpp/enum/no_effect/body) agar kegagalan write bisa didiagnosis dari log."""
    mock_server.add_json("GET", "/api/BasketItems/1", {"id": 1, "owner": "user_b"})
    runner, sm = _runner(patched_config)
    result = runner.test_horizontal_idor(
        path_template="/api/BasketItems/{id}", acting_user="user_a",
        target_owner="user_b", object_id=1, method="GET", param_name="id",
    )
    assert isinstance(result.recovery_trace, list) and len(result.recovery_trace) >= 1
    assert "final_status=" in result.recovery_trace[0]
    runner.close(); sm.close()


def test_vertical_escalation_suppressed_for_own_user_endpoint(patched_config, mock_server):
    """
    FP guard (audit 2026-12-07): endpoint USER terautentikasi (dompet/kartu/profil sendiri)
    balas 200 ke user & 401 ke anonim — POLA yang SAMA dengan escalation. Tapi hanya memapar
    data MILIK AKTOR sendiri, jadi ini autentikasi, BUKAN escalation. FP nyata di Juice Shop:
    /rest/wallet/balance, /api/Cards, /rest/user/authentication-details.
    """
    mock_server.add_handler("GET", "/rest/wallet/balance", lambda req: {
        "status": 200 if req["headers"].get("authorization") else 401,
        "content_type": "application/json",
        "body": {"balance": 100, "currency": "USD"} if req["headers"].get("authorization")
                else {"error": "unauthorized"},
    })
    runner, sm = _runner(patched_config)
    result = runner.test_vertical_privilege_escalation(
        endpoint_path="/rest/wallet/balance", low_priv_user="user_a"
    )
    assert result.is_vulnerable is False, "own-data user endpoint must NOT be flagged as escalation"
    assert "bukan escalation" in result.evidence.lower()
    runner.close(); sm.close()


def test_vertical_escalation_confirmed_when_foreign_identities_leaked(patched_config, mock_server):
    """
    TP guard: rute TANPA nama admin (/api/Users) yang membocorkan rekaman user LAIN ke user
    biasa TETAP escalation (GT-06). Fix harus tetap menangkapnya via sinyal identitas-asing
    (respons memuat email selain milik aktor).
    """
    mock_server.add_handler("GET", "/api/Users", lambda req: {
        "status": 200 if req["headers"].get("authorization") else 401,
        "content_type": "application/json",
        "body": {"data": [
            {"id": 1, "email": "admin@juice-sh.op"},
            {"id": 2, "email": "jim@juice-sh.op"},
            {"id": 3, "email": "bender@juice-sh.op"},
        ]} if req["headers"].get("authorization") else {"error": "unauthorized"},
    })
    runner, sm = _runner(patched_config)
    result = runner.test_vertical_privilege_escalation(
        endpoint_path="/api/Users", low_priv_user="user_a"
    )
    assert result.is_vulnerable is True, "leaking OTHER users' records IS escalation"
    assert "PRIVILEGE ESCALATION" in result.evidence
    runner.close(); sm.close()


# =========================================================================== #
# Analyzer gate — deterministic runner is the single source of truth
# =========================================================================== #
def _exec_result(**over):
    """Minimal TestExecutionResult for analyzer tests."""
    from core.runner import TestExecutionResult
    base = dict(
        scenario="Vertical Privilege Escalation", target_url="http://t/api/SecurityQuestions",
        method="GET", acting_user="user_a", target_object_owner="any",
        request_headers={}, request_body=None, response_status_code=200,
        response_headers={"content-type": "application/json"}, response_body='{"q": 1}',
        is_vulnerable=False, evidence="SECURE: reachable WITHOUT an authorization boundary.",
    )
    base.update(over)
    return TestExecutionResult(**base)


def test_analyzer_cannot_overturn_runner_secure_verdict():
    """
    Regression: the semantic analyzer must NOT re-flag an endpoint the deterministic runner
    already ruled secure. A bare HTTP 200 is not evidence of privilege escalation — the runner
    (which holds the anonymous baseline) is authoritative. (Juice Shop /api/SecurityQuestions.)
    """
    from core.analyzer import SemanticResponseAnalyzer
    verdict = SemanticResponseAnalyzer.analyze_vertical_bac(_exec_result(), low_priv_user="user_a")
    assert verdict.is_vulnerable is False
    assert verdict.verdict == "SECURE"


def test_analyzer_preserves_runner_vulnerable_verdict():
    """The gate is one-directional: a genuine runner-confirmed finding must survive."""
    from core.analyzer import SemanticResponseAnalyzer
    verdict = SemanticResponseAnalyzer.analyze_vertical_bac(
        _exec_result(is_vulnerable=True, evidence="PRIVILEGE ESCALATION confirmed"),
        low_priv_user="user_a",
    )
    assert verdict.is_vulnerable is True


def test_unauthenticated_200_without_private_data_is_not_vulnerable():
    """
    FP guard: an anonymously-reachable endpoint that returns only PUBLIC/reference data
    (e.g. a public security-questions list) must NOT be flagged. Reachability alone is
    not a disclosure — only exposure of private data is. (Juice Shop /api/SecurityQuestions.)
    """
    from core.analyzer import SemanticResponseAnalyzer
    public_body = '{"status":"success","data":[{"id":1,"question":"Your eldest siblings middle name?"}]}'
    result = _exec_result(
        target_url="http://t/api/SecurityQuestions", response_status_code=200,
        response_body=public_body, is_vulnerable=False,
        evidence="SECURE: anonymously reachable; no private data disclosed.",
    )
    verdict = SemanticResponseAnalyzer.analyze_unauthenticated_access(result)
    assert verdict.is_vulnerable is False
    assert verdict.verdict == "SECURE"


def test_unauthenticated_200_with_private_data_is_vulnerable():
    """The counterpart: a 200 that DOES leak private data (password hashes, emails) is a real finding."""
    from core.analyzer import SemanticResponseAnalyzer
    leaky_body = '{"config":{"admin":{"email":"admin@juice-sh.op","passwordHash":"0192023a7bbd73250516f069df18b500"}}}'
    result = _exec_result(
        target_url="http://t/rest/admin/application-configuration", response_status_code=200,
        response_body=leaky_body, is_vulnerable=True,
        evidence="UNAUTHENTICATED BYPASS: config exposed.",
    )
    verdict = SemanticResponseAnalyzer.analyze_unauthenticated_access(result)
    assert verdict.is_vulnerable is True


# --------------------------------------------------------------------------- #
# Safety: never send a raw "{id}" placeholder to the target
# --------------------------------------------------------------------------- #
def test_materialize_path_replaces_placeholder():
    """A literal {id}/{name} or :name placeholder must be turned into a concrete id."""
    from core.runner import DeterministicRunner
    from core.session_manager import SessionManager
    from core.config import config
    sm = SessionManager(base_url="http://localhost:1")
    r = DeterministicRunner(session_manager=sm)
    assert r._materialize_path("/api/Quantitys/{id}", 3) == "/api/Quantitys/3"
    assert r._materialize_path("/rest/products/{productId}/reviews", 7) == "/rest/products/7/reviews"
    assert r._materialize_path("/api/x/:id", 5) == "/api/x/5"
    # No placeholder -> appended as a query param when a param name is given.
    assert r._materialize_path("/api/x", 9, param_name="id") == "/api/x?id=9"
    r.close(); sm.close()


def test_executor_never_dispatches_raw_placeholder(patched_config, mock_server):
    """
    The tool executor must materialize a raw "{id}" path before dispatch — a literal
    placeholder can crash a target that evaluates the path (observed on Juice Shop).
    """
    seen_paths = []

    def handler(req):
        seen_paths.append(req.get("path", ""))
        return {"status": 200, "content_type": "application/json", "body": {"ok": True}}

    mock_server.add_handler("PUT", "/api/Quantitys/1", handler)
    from agent.tools import ToolExecutor
    from core.runner import DeterministicRunner
    from core.session_manager import SessionManager
    sm = SessionManager(base_url=mock_server.base_url)
    runner = DeterministicRunner(session_manager=sm)
    ex = ToolExecutor(runner=runner, session_manager=sm, discovery=None)
    ex.execute("test_unauthenticated_access",
               {"endpoint_path": "/api/Quantitys/{id}", "method": "PUT"})
    assert all("{id}" not in p for p in seen_paths), seen_paths
    runner.close(); sm.close()


def test_runner_public_resource_not_flagged_as_idor(patched_config, mock_server):
    """
    Anti-false-positive: a resource that answers 200 BOTH authenticated and anonymously is
    public-by-design — a 2xx is not an ownership violation and must NOT be reported as IDOR.
    (This is the '/rest/products/search?q=' false positive observed live.)
    """
    # Public endpoint: 200 with or without a token.
    mock_server.add_json("GET", "/rest/products/search",
                         {"status": "success", "data": [{"id": 1, "name": "Apple"}]})
    runner, sm = _runner(patched_config)

    result = runner.test_horizontal_idor(
        path_template="/rest/products/search", acting_user="user_a",
        target_owner="user_b", object_id=1, param_name="q",
    )
    assert result.is_vulnerable is False, "public 200 must not be an IDOR"
    assert "SECURE" in result.evidence
    runner.close(); sm.close()


def test_annotation_only_payload_falls_back_to_read_before_write(patched_config, mock_server):
    """
    Regresi (analisis 2026-12): LLM kadang kirim payload={"reason": ...} (hanya anotasi).
    Dulu dipakai apa adanya sebagai body -> request malformed (500/404) -> FN pada tepat
    run yang LLM-nya berbuat begitu. Kini key anotasi dibuang; bila kosong, runner
    memakai read-before-write sehingga body berasal dari record nyata.
    """
    mock_server.add_json("GET", "/api/BasketItems",
                         {"data": [{"id": 1, "BasketId": 3, "ProductId": 5, "quantity": 1}]})
    mock_server.add_json("POST", "/api/BasketItems", {"status": "success", "data": {"id": 99}})
    runner, sm = _runner(patched_config)
    runner.test_horizontal_idor(
        path_template="/api/BasketItems", acting_user="user_a", target_owner="user_b",
        object_id=3, method="POST", param_name="bid",
        payload={"reason": "Probe ownership binding on write"},
    )
    posts = [r for r in mock_server.requests if r.get("method") == "POST" and r.get("path") == "/api/BasketItems"]
    assert posts, "write probe was never sent"
    body = str(posts[0].get("body"))
    assert "ProductId" in body, f"body must be built from a real record, got: {body}"
    assert "reason" not in body
    runner.close(); sm.close()


def test_write_probe_records_victim_state_snapshot(patched_config, mock_server):
    """Observability: write-probe merekam state koleksi korban sebelum & sesudah (read-only)."""
    mock_server.add_json("GET", "/api/BasketItems",
                         {"data": [{"id": 1, "BasketId": 3, "ProductId": 5, "quantity": 1}]})
    mock_server.add_json("POST", "/api/BasketItems", {"status": "success", "data": {"id": 99}})
    runner, sm = _runner(patched_config)
    result = runner.test_horizontal_idor(
        path_template="/api/BasketItems", acting_user="user_a", target_owner="user_b",
        object_id=3, method="POST", param_name="bid",
    )
    snap = [t for t in result.recovery_trace if t.startswith("state_before:")]
    assert snap and "n_items=1" in snap[0] and "state_after:" in snap[0]
    runner.close(); sm.close()


def test_param_name_added_when_absent_from_ownership_only_payload(patched_config, mock_server):
    """
    Regresi (exec15, GT-04): payload hanya berisi field ownership ({"userId": 3}) sementara
    param_name="id" (identitas OBJEK yang dimutasi) TIDAK ada di payload itu. Sebelum fix,
    field "id" tidak pernah masuk body -> objek yang dimutasi tak teridentifikasi -> 404.
    Sekarang param_name WAJIB ditambahkan ke body (selain injeksi ownership field).
    """
    mock_server.add_handler("PATCH", "/rest/products/reviews", lambda req: (
        {"status": 200, "content_type": "application/json", "body": {"modified": 1}}
    ))
    runner, sm = _runner(patched_config)
    runner.test_horizontal_idor(
        path_template="/rest/products/reviews", acting_user="user_a", target_owner="user_b",
        object_id=3, method="PATCH", param_name="id", payload={"userId": 3},
    )
    # Inspect the FIRST request actually sent (before any later id-enumeration sweep, which
    # is a separate, pre-existing mechanism this test does not exercise): it must carry both
    # the object identifier ("id") and the injected ownership field ("userId").
    first_patch = next(r for r in mock_server.requests if r.get("method") == "PATCH")
    body = json.loads(first_patch["body"])
    assert body.get("id") == 3, f"object identifier missing from first request: {body}"
    assert "userId" in body
    runner.close(); sm.close()


# --------------------------------------------------------------------------- #
# Read-back verification (audit 2026-12): a write verdict backed by an independent
# re-GET of the same object, not just the write response alone.
# --------------------------------------------------------------------------- #
def test_readback_confirms_delete_when_object_in_path(patched_config, mock_server):
    """DELETE /resource/{id}: object genuinely gone on re-GET -> stays VULNERABLE, confirmed."""
    state = {"deleted": False}

    def handler(req):
        if not (req.get("headers") or {}).get("authorization"):
            return {"status": 401, "content_type": "application/json", "body": {"error": "Unauthorized"}}
        if req["method"] == "DELETE":
            state["deleted"] = True
            return {"status": 200, "content_type": "application/json", "body": {"status": "success"}}
        if state["deleted"]:
            return {"status": 404, "content_type": "application/json", "body": {"error": "not found"}}
        return {"status": 200, "content_type": "application/json", "body": {"data": {"id": 5}}}

    mock_server.add_handler("DELETE", "/api/Feedbacks/5", handler)
    mock_server.add_handler("GET", "/api/Feedbacks/5", handler)
    runner, sm = _runner(patched_config)
    result = runner.test_horizontal_idor(
        path_template="/api/Feedbacks/{id}", acting_user="user_a", target_owner="user_b",
        object_id=5, method="DELETE", param_name="id",
    )
    assert result.is_vulnerable is True
    assert any("confirmed_deleted" in t for t in result.recovery_trace)
    runner.close(); sm.close()


def test_readback_downgrades_delete_when_object_still_present(patched_config, mock_server):
    """DELETE /resource/{id} answers 200, but re-GET shows the object STILL THERE ->
    downgraded to SECURE (the 2xx alone was not proof the delete persisted)."""
    def handler(req):
        if not (req.get("headers") or {}).get("authorization"):
            return {"status": 401, "content_type": "application/json", "body": {"error": "Unauthorized"}}
        if req["method"] == "DELETE":
            return {"status": 200, "content_type": "application/json", "body": {"status": "success"}}
        return {"status": 200, "content_type": "application/json", "body": {"data": {"id": 6}}}

    mock_server.add_handler("DELETE", "/api/Feedbacks/6", handler)
    mock_server.add_handler("GET", "/api/Feedbacks/6", handler)
    runner, sm = _runner(patched_config)
    result = runner.test_horizontal_idor(
        path_template="/api/Feedbacks/{id}", acting_user="user_a", target_owner="user_b",
        object_id=6, method="DELETE", param_name="id",
    )
    assert result.is_vulnerable is False
    assert any("disconfirmed_still_present" in t for t in result.recovery_trace)
    runner.close(); sm.close()


def test_readback_confirms_foreign_value_persisted_on_path_addressed_write(patched_config, mock_server):
    """PUT /resource/{id} with an injected foreign ownerId: re-GET shows the FOREIGN value
    persisted (not just echoed in the write response) -> stays VULNERABLE, confirmed."""
    def handler(req):
        if not (req.get("headers") or {}).get("authorization"):
            return {"status": 401, "content_type": "application/json", "body": {"error": "Unauthorized"}}
        # Fixed response regardless of encoding (json/form) the runner may retry with —
        # the test only cares that write + read-back AGREE on the foreign value (2).
        return {"status": 200, "content_type": "application/json", "body": {"id": 9, "ownerId": 2}}

    mock_server.add_handler("PUT", "/api/Widgets/9", handler)
    mock_server.add_handler("GET", "/api/Widgets/9", handler)
    runner, sm = _runner(patched_config)
    result = runner.test_horizontal_idor(
        path_template="/api/Widgets/{id}", acting_user="user_a", target_owner="user_b",
        object_id=9, method="PUT", param_name="id", payload={"ownerId": 2},
    )
    assert result.is_vulnerable is True
    assert any("confirmed_foreign_value_persisted" in t for t in result.recovery_trace)
    runner.close(); sm.close()


def test_readback_downgrades_write_when_reverted_to_own_value(patched_config, mock_server):
    """PUT /resource/{id} echoes the injected foreign ownerId in its OWN response, but an
    independent re-GET shows the object reverted to the ACTOR's own value -> downgraded
    to SECURE (closes the exact ambiguity that made GT-04 and the deluxe-membership FP
    indistinguishable at the single-response level)."""
    def handler(req):
        if not (req.get("headers") or {}).get("authorization"):
            return {"status": 401, "content_type": "application/json", "body": {"error": "Unauthorized"}}
        if req["method"] == "PUT":
            # Echoes the injected value in the write response itself (what the OLD,
            # response-only check would have trusted)...
            return {"status": 200, "content_type": "application/json",
                    "body": {"id": 10, "ownerId": 2}}
        # ...but a fresh read shows the server silently kept the actor's OWN id (1).
        return {"status": 200, "content_type": "application/json",
                "body": {"id": 10, "ownerId": 1}}

    mock_server.add_handler("PUT", "/api/Widgets/10", handler)
    mock_server.add_handler("GET", "/api/Widgets/10", handler)
    runner, sm = _runner(patched_config)
    result = runner.test_horizontal_idor(
        path_template="/api/Widgets/{id}", acting_user="user_a", target_owner="user_b",
        object_id=10, method="PUT", param_name="id", payload={"ownerId": 2},
    )
    assert result.is_vulnerable is False
    assert any("disconfirmed_reverted_to_own_value" in t for t in result.recovery_trace)
    runner.close(); sm.close()


def test_readback_not_applicable_when_id_only_in_body(patched_config, mock_server):
    """PATCH /rest/products/reviews (id lives in the BODY, not the URL path): no safe
    generic re-read route exists -> verdict UNCHANGED, gap recorded honestly (never
    silently assumed closed, and never downgraded for lack of evidence)."""
    def handler(req):
        if not (req.get("headers") or {}).get("authorization"):
            return {"status": 401, "content_type": "application/json", "body": {"error": "Unauthorized"}}
        return {"status": 200, "content_type": "application/json", "body": {"id": 3, "ownerId": 2}}

    mock_server.add_handler("PATCH", "/rest/products/reviews", handler)
    runner, sm = _runner(patched_config)
    result = runner.test_horizontal_idor(
        path_template="/rest/products/reviews", acting_user="user_a", target_owner="user_b",
        object_id=3, method="PATCH", param_name="id", payload={"ownerId": 2},
    )
    assert result.is_vulnerable is True
    assert any("not_applicable" in t for t in result.recovery_trace)
    runner.close(); sm.close()
