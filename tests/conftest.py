"""
Shared pytest fixtures for the Agentic BAC Tester test suite.

Design goals
------------
1. **Hermetic by default** — the suite must pass fully OFFLINE, without a live
   target (Juice Shop / GudangKu) and without an LLM gateway (9router). This is
   what makes `pytest tests/ -q` a trustworthy regression gate for the thesis.
2. **Real behavior, not smoke** — a local, thread-based mock HTTP server drives
   the deterministic HTTP runner, the semantic analyzer, the session manager and
   the ReAct agent loop against *controlled* responses (JSON leak, SPA HTML
   fallback, 403, ...). Assertions check real outcomes (IDOR detected / rejected),
   not merely that a function returned.
3. **Live tests are opt-in** — tests that genuinely need a running service are
   marked `@pytest.mark.live` and auto-skip when the service is unreachable.

Author: Aditya Putra Ramadhan (NIM: 11230910000016)
"""

from __future__ import annotations

import json
import os
import re
import socket
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Callable, Dict, List, Optional, Tuple

import pytest

# --- Ensure the project root is importable no matter where pytest is invoked ---
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)


# --------------------------------------------------------------------------- #
# Reachability helpers (used by the `live` fixtures)
# --------------------------------------------------------------------------- #
def _http_reachable(url: str, timeout: float = 2.0) -> bool:
    """Best-effort probe: True if an HTTP GET to `url` succeeds within timeout."""
    try:
        import httpx
        with httpx.Client(timeout=timeout) as client:
            client.get(url)
        return True
    except Exception:
        return False


def _port_open(host: str, port: int, timeout: float = 1.0) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


# --------------------------------------------------------------------------- #
# Mock HTTP server
# --------------------------------------------------------------------------- #
class MockAPIServer:
    """
    A tiny, configurable HTTP server for deterministic tests.

    Usage::

        srv.add_json("GET", "/rest/basket/2", {"data": {"id": 2}})
        srv.add_html("GET", "/rest/basket/2")          # SPA fallback
        srv.add("GET", "/api/x", status=403, body={"e": 1})
        ...
        assert srv.last_request("/rest/basket/2")["headers"]["authorization"] == "Bearer token-a"

    `path` is matched literally unless it starts with ``^`` (then treated as a
    regex). Every received request is recorded in ``.requests``.
    """

    def __init__(self) -> None:
        self._routes: List[Tuple[str, "re.Pattern[str]", Any]] = []
        self.requests: List[Dict[str, Any]] = []
        self._server: Optional[ThreadingHTTPServer] = None
        self._thread: Optional[threading.Thread] = None
        self.port: Optional[int] = None

    # ---- configuration API -------------------------------------------------- #
    def add(
        self,
        method: str,
        path: str,
        *,
        status: int = 200,
        body: Any = "",
        content_type: str = "application/json",
        headers: Optional[Dict[str, str]] = None,
    ) -> "MockAPIServer":
        pattern = re.compile(path if path.startswith("^") else "^" + re.escape(path) + "$")
        spec = {
            "status": status,
            "body": body,
            "content_type": content_type,
            "headers": headers or {},
        }
        self._routes.append((method.upper(), pattern, spec))
        return self

    def add_handler(
        self, method: str, path: str, handler: Callable[[Dict[str, Any]], Dict[str, Any]]
    ) -> "MockAPIServer":
        pattern = re.compile(path if path.startswith("^") else "^" + re.escape(path) + "$")
        self._routes.append((method.upper(), pattern, handler))
        return self

    def add_json(self, method: str, path: str, payload: Any, status: int = 200) -> "MockAPIServer":
        return self.add(method, path, status=status, body=payload, content_type="application/json")

    def add_html(
        self,
        method: str,
        path: str,
        html: str = "<!doctype html><html><body>SPA router fallback</body></html>",
        status: int = 200,
    ) -> "MockAPIServer":
        return self.add(method, path, status=status, body=html, content_type="text/html")

    # ---- lifecycle ---------------------------------------------------------- #
    @property
    def base_url(self) -> str:
        return f"http://127.0.0.1:{self.port}"

    def start(self) -> "MockAPIServer":
        server = self

        class _Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):  # silence stderr access logs
                pass

            def _serve(self, method: str) -> None:
                length = int(self.headers.get("Content-Length") or 0)
                raw = self.rfile.read(length) if length else b""
                bare_path = self.path.split("?", 1)[0]
                server.requests.append(
                    {
                        "method": method,
                        "path": self.path,
                        "headers": {k.lower(): v for k, v in self.headers.items()},
                        "body": raw.decode("utf-8", "replace") if raw else None,
                    }
                )
                for r_method, pattern, spec in server._routes:
                    if r_method == method and pattern.match(bare_path):
                        if callable(spec):
                            spec = spec(server.requests[-1])
                        body = spec.get("body", "")
                        if not isinstance(body, (str, bytes)):
                            body = json.dumps(body)
                        body_bytes = body.encode("utf-8") if isinstance(body, str) else body
                        self.send_response(spec.get("status", 200))
                        self.send_header("Content-Type", spec.get("content_type", "application/json"))
                        for hk, hv in spec.get("headers", {}).items():
                            self.send_header(hk, hv)
                        self.send_header("Content-Length", str(len(body_bytes)))
                        self.end_headers()
                        self.wfile.write(body_bytes)
                        return
                self.send_response(404)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(b'{"error":"not found"}')

            def do_GET(self):
                self._serve("GET")

            def do_POST(self):
                self._serve("POST")

            def do_PUT(self):
                self._serve("PUT")

            def do_PATCH(self):
                self._serve("PATCH")

            def do_DELETE(self):
                self._serve("DELETE")

        self._server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        self.port = self._server.server_address[1]
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()
        return self

    def stop(self) -> None:
        if self._server is not None:
            self._server.shutdown()
            self._server.server_close()
            self._server = None

    # ---- convenience -------------------------------------------------------- #
    def last_request(self, path_contains: Optional[str] = None) -> Optional[Dict[str, Any]]:
        for record in reversed(self.requests):
            if path_contains is None or path_contains in record["path"]:
                return record
        return None


@pytest.fixture
def mock_server():
    """A fresh mock API server per test (auto-stopped afterwards)."""
    server = MockAPIServer().start()
    try:
        yield server
    finally:
        server.stop()


@pytest.fixture
def patched_config(mock_server):
    """
    Point the global ``core.config.config`` singleton at the mock server and
    install token-injected users, so login happens with NO network request
    (SessionManager Case 1: direct token/cookie injection).

    Restores the original configuration afterwards.
    """
    from core.config import config, UserCredential

    original = {
        "base_url": config.base_url,
        "login_endpoint": config.login_endpoint,
        "scan_mode": config.scan_mode,
        "users": dict(config.users),
    }

    config.base_url = mock_server.base_url
    config.login_endpoint = "/rest/user/login"
    config.scan_mode = "dynamic"
    config.users = {
        "user_a": UserCredential(
            user_key="user_a", email="a@test.com", role="customer", token="token-a", identity={"id": 1}
        ),
        "user_b": UserCredential(
            user_key="user_b", email="b@test.com", role="customer", token="token-b", identity={"id": 2}
        ),
        "admin": UserCredential(
            user_key="admin", email="admin@test.com", role="admin", token="token-admin"
        ),
    }
    try:
        yield config
    finally:
        config.base_url = original["base_url"]
        config.login_endpoint = original["login_endpoint"]
        config.scan_mode = original["scan_mode"]
        config.users = original["users"]


# --------------------------------------------------------------------------- #
# Live-service fixtures (opt-in; skip cleanly when offline)
# --------------------------------------------------------------------------- #
@pytest.fixture
def juice_shop_url():
    """Base URL of a running Juice Shop lab, or skip the test."""
    url = os.getenv("JUICE_SHOP_URL", "http://localhost:3000")
    if not _http_reachable(url):
        pytest.skip(f"Juice Shop lab not reachable at {url} (start it to run this live test)")
    return url


@pytest.fixture
def nine_router_available():
    """Ensures the 9router LLM gateway is up, or skip the test."""
    url = os.getenv("NINEROUTER_BASE_URL", "http://localhost:20128/v1")
    if not _http_reachable(url):
        pytest.skip(f"9router LLM gateway not reachable at {url}")
    return url


@pytest.fixture
def live_target_url():
    """
    Base URL of ANY reachable local target app (Juice Shop or GudangKu), or skip.

    Resolution order: ``LIVE_TARGET_URL`` env -> GudangKu (:5173) -> Juice Shop (:3000).
    This lets the live spider test actually RUN against whichever lab is up, instead
    of silently skipping whenever Juice Shop happens to be down.
    """
    candidates = [
        os.getenv("LIVE_TARGET_URL"),
        os.getenv("GUDANGKU_URL", "http://localhost:5173"),
        os.getenv("JUICE_SHOP_URL", "http://localhost:3000"),
    ]
    for url in [c for c in candidates if c]:
        if _http_reachable(url):
            return url
    pytest.skip(
        "no live target reachable — start GudangKu (:5173) or Juice Shop (:3000), "
        "or set LIVE_TARGET_URL"
    )
