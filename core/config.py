"""
Configuration module for Agentic BAC Tester.
Supports dynamic target URLs, multi-user credential ingestion (N >= 3),
and direct token/cookie injection for local web applications.
"""

import re
from pydantic import BaseModel, Field
from typing import Dict, Optional, Any
from urllib.parse import urlparse

class UserCredential(BaseModel):
    user_key: str = Field(description="Unique key identifier (e.g. user_a, user_b, admin)")
    email: Optional[str] = None
    username: Optional[str] = None
    password: Optional[str] = None
    role: str = "customer"
    token: Optional[str] = None
    cookies: Optional[Dict[str, str]] = None
    # Optional pre-injected identity context (any object ids this target uses). Kept
    # generic so no application-specific field name is baked into the model.
    identity: Optional[Dict[str, Any]] = None
    custom_headers: Optional[Dict[str, str]] = None

class TargetConfig(BaseModel):
    base_url: str = "http://localhost:3000"
    # None => the login endpoint is AUTO-DISCOVERED from the target (no hardcoded route).
    # A concrete string (e.g. "/api/login") overrides auto-discovery when the caller knows it.
    login_endpoint: Optional[str] = None
    timeout_seconds: float = 10.0
    # RENCANA-PERBAIKAN P1 — robustness terhadap kegagalan transien.
    # Satu HTTP 500 transien atau timeout pada probe jika tidak diulang akan menjadi
    # false-negative permanen (teramati: POST /api/BasketItems 500, GET /api/Users timeout),
    # memperbesar variasi antar-run. Runner mengulang probe pada 5xx & timeout/transport-error
    # (TIDAK pada 4xx/2xx/3xx yang bermakna). Bounded agar budget request tetap terkendali.
    probe_retries: int = 2
    probe_retry_backoff: float = 0.4
    users: Dict[str, UserCredential] = Field(default_factory=dict)

    def is_local_target(self) -> bool:
        """Enforces that the scanner runs strictly against local/internal targets."""
        try:
            parsed = urlparse(self.base_url)
            hostname = parsed.hostname or ""
            if hostname in ["localhost", "127.0.0.1", "0.0.0.0", "::1"]:
                return True
            # Allow local test domains and private IP ranges if needed
            if hostname.endswith(".local") or hostname.startswith("192.168.") or hostname.startswith("10."):
                return True
            return False
        except Exception:
            return False

    def add_user(self, user: UserCredential) -> None:
        self.users[user.user_key] = user

    def has_minimum_users(self) -> bool:
        """Verifies if at least 3 users are registered for comprehensive BAC testing."""
        return len(self.users) >= 3

    def load_benchmark_defaults(self) -> None:
        """
        Loads standardized lab test accounts for Juice Shop benchmark mode.

        NOTE: These are PUBLIC, INTENTIONALLY-INSECURE benchmark credentials shipped
        with the OWASP Juice Shop training image. They are NOT secrets and only ever
        target a local lab instance — do not treat them as production credentials.
        """
        self.base_url = "http://localhost:3000"
        self.login_endpoint = None  # auto-discovered from the target
        self.users = {
            "user_a": UserCredential(
                user_key="user_a",
                email="jim@juice-sh.op",
                password="ncc-1701",  # LAB CREDENTIAL (Juice Shop default)
                role="customer"
            ),
            "user_b": UserCredential(
                user_key="user_b",
                email="bender@juice-sh.op",
                password="OhG0dPlease1nsertLiquor!",  # LAB CREDENTIAL (Juice Shop default)
                role="customer"
            ),
            "admin": UserCredential(
                user_key="admin",
                email="admin@juice-sh.op",
                password="admin123",  # LAB CREDENTIAL (Juice Shop default)
                role="admin"
            )
        }

    def load_gudangku_defaults(self, base_url: str = "http://127.0.0.1:8000") -> None:
        """
        Loads target and test credentials for the GudangKu real-world local app.

        NOTE: These accounts exist only in the local development database used for the
        thesis case study. Override them for any other deployment; they are defaults,
        not secrets.
        """
        self.base_url = base_url.rstrip("/")
        self.login_endpoint = None  # auto-discovered from the target
        self.users = {
            "admin": UserCredential(
                user_key="admin",
                email="superadmin@gudangku.com",
                password="password123",  # LOCAL DEV CREDENTIAL (case-study lab)
                role="superadmin"
            ),
            "user_a": UserCredential(
                user_key="user_a",
                email="operator@gudangku.com",
                password="password123",  # LOCAL DEV CREDENTIAL (case-study lab)
                role="user"
            ),
            "user_b": UserCredential(
                user_key="user_b",
                email="operatorbaru@gudangku.com",
                password="password123",  # LOCAL DEV CREDENTIAL (case-study lab)
                role="user"
            ),
        }

    def load_caido_defaults(self, base_url: str = "https://labs.cai.do") -> None:
        """
        Loads target and test accounts for the Caido Web Security Labs (public practice lab).

        NOTE: These are PUBLIC training-lab accounts published on the lab's own page
        (labs.cai.do/autorize.php). They are not secrets and only apply to that lab.
        This is CONFIGURATION (a preset), not engine logic.
        """
        self.base_url = base_url.rstrip("/")
        self.login_endpoint = "/autorize.php?action=login"
        self.users = {
            "user_a": UserCredential(
                user_key="user_a",
                username="john",
                role="user"
            ),
            "user_b": UserCredential(
                user_key="user_b",
                username="bob",
                role="user"
            ),
        }

# Global singleton configuration
config = TargetConfig()
# Initialize benchmark accounts by default so existing unit tests pass seamlessly
config.load_benchmark_defaults()

