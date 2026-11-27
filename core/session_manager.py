"""
Multi-User Session Manager for Agentic BAC Tester.
Handles dynamic automated authentication, session isolation, and direct token/cookie injection
across User A, User B, Admin, and arbitrary N accounts.
"""

import httpx
from typing import Dict, Optional, Any
from pydantic import BaseModel, Field
from core.config import config, UserCredential

class UserSession(BaseModel):
    user_key: str
    email: Optional[str] = None
    username: Optional[str] = None
    role: str = "customer"
    token: Optional[str] = None
    cookies: Dict[str, str] = Field(default_factory=dict)
    user_id: Optional[Any] = None
    # Target-agnostic identity context: every scalar id/claim the login exposed
    # (whatever this target calls them — basket id, tenant id, account id, ...).
    identity: Dict[str, Any] = Field(default_factory=dict)
    custom_headers: Dict[str, str] = Field(default_factory=dict)

class SessionManager:
    def __init__(self, base_url: Optional[str] = None):
        self.base_url = base_url or config.base_url
        self.sessions: Dict[str, UserSession] = {}
        self.client = httpx.Client(base_url=self.base_url, timeout=config.timeout_seconds)

    @staticmethod
    def _looks_authenticated(response) -> bool:
        """
        Heuristic: did this login response actually yield a session?

        Target-agnostic — checks the status code and looks for a token-ish value or an
        auth cookie ANYWHERE in the payload, without assuming a specific JSON shape.
        """
        if response is None or response.status_code != 200:
            return False
        if response.cookies:
            return True
        try:
            data = response.json()
        except Exception:
            return False
        if not isinstance(data, (dict, list)):
            return False
        try:
            from core.response_parser import find_token
            return find_token(data, dict(response.cookies)) is not None
        except Exception:
            return False

    def login(self, user_key: str) -> UserSession:
        """Authenticate a specific user or utilize pre-injected session tokens/cookies."""
        if user_key not in config.users:
            raise ValueError(f"User key '{user_key}' not found in configuration.")

        user_cred = config.users[user_key]

        # Case 1: Direct Token / Cookie Injection (Bypass automated login request)
        if user_cred.token or user_cred.cookies:
            session = UserSession(
                user_key=user_key,
                email=user_cred.email,
                username=user_cred.username,
                role=user_cred.role,
                token=user_cred.token,
                cookies=user_cred.cookies or {},
                identity=user_cred.identity or {},
                custom_headers=user_cred.custom_headers or {}
            )
            self.sessions[user_key] = session
            return session

        # Case 2: Automated Login via HTTP Request
        login_payload = {}
        if user_cred.email:
            login_payload["email"] = user_cred.email
        elif user_cred.username:
            login_payload["username"] = user_cred.username
        
        login_payload["password"] = user_cred.password or ""

        login_url = config.login_endpoint
        # Auto-discover the login endpoint when the caller did not supply one.
        # This keeps the engine target-agnostic: no login route is hardcoded anywhere.
        if not login_url:
            from core.discovery import EndpointDiscovery
            login_url = EndpointDiscovery(base_url=self.base_url).discover_login_endpoint(login_payload)
        if not login_url:
            raise RuntimeError(
                f"Could not auto-discover a login endpoint on {self.base_url} for user '{user_key}'. "
                f"Provide an explicit login endpoint to override."
            )

        response = self.client.post(login_url, json=login_payload)
        
        # Content-type NEGOTIATION (target-agnostic): many non-JSON backends (PHP/Laravel
        # legacy, classic form-based apps, some Java stacks) accept credentials only as
        # application/x-www-form-urlencoded. If the JSON attempt did not yield a usable
        # session, retry the SAME payload as a form before giving up.
        if not self._looks_authenticated(response):
            try:
                form_resp = self.client.post(login_url, data=login_payload)
                if self._looks_authenticated(form_resp):
                    import logging
                    logging.getLogger("SessionManager").info(
                        f"ℹ️ [SessionManager] '{login_url}' authenticated via form-encoded body."
                    )
                    response = form_resp
            except Exception:
                pass

        # If response is HTML frontend instead of API JSON, attempt auto-recovery
        if response.text.strip().startswith("<!doctype") or "<html" in response.text.lower():
            fallback_url = config.login_endpoint
            if fallback_url and login_url != fallback_url:
                import logging
                logging.getLogger("SessionManager").warning(
                    f"⚠️ [SessionManager] '{login_url}' returned frontend HTML page. Retrying with backend API '{fallback_url}'..."
                )
                response = self.client.post(fallback_url, json=login_payload)

        if response.status_code != 200:
            raise RuntimeError(
                f"Failed to login user '{user_key}' ({user_cred.email or user_cred.username}) at '{login_url}'. "
                f"Status: {response.status_code}, Body: {response.text[:200]}"
            )

        token = None
        extracted_cookies = dict(response.cookies)

        try:
            data = response.json()
        except Exception:
            data = None

        # --- Generic token & identity extraction (NO target-specific keys) ---------
        # The response shape is DISCOVERED at runtime, not hardcoded. We look for a
        # JWT-shaped string or any token-ish key anywhere in the payload, then harvest
        # every scalar the response/JWT exposes so the agent can reason about which of
        # them are object identifiers on THIS target.
        from core.response_parser import find_token, extract_identity
        token = find_token(data, extracted_cookies)
        user_id, identity = extract_identity(data, token)
        user_role = user_cred.role
        if isinstance(identity.get("role"), str):
            user_role = identity["role"]

        if not token:
            import logging
            logging.getLogger("SessionManager").warning(
                f"⚠️ [SessionManager] No auth token located for '{user_key}' "
                f"(generic scan). Response body: {response.text[:200]}"
            )

        session = UserSession(
            user_key=user_key,
            email=user_cred.email,
            username=user_cred.username,
            role=user_role,
            token=token,
            cookies=extracted_cookies,
            user_id=user_id,
            # Target-agnostic identity context (whatever ids the login exposed, e.g. a
            # basket id under any name). The LLM uses this to pick object identifiers.
            identity=identity,
        )

        self.sessions[user_key] = session
        return session

    def harvest_all_sessions(self) -> Dict[str, UserSession]:
        """Harvest tokens and contexts for all configured users."""
        for key in config.users:
            self.login(key)
        return self.sessions

    def get_auth_header(self, user_key: str) -> Dict[str, str]:
        """Get Authorization headers for a user."""
        if user_key not in self.sessions:
            self.login(user_key)
        
        session = self.sessions[user_key]
        headers = dict(session.custom_headers)
        if session.token:
            # Some backends return the token ALREADY prefixed with its scheme
            # (e.g. "Bearer abc..."), others return the bare value. Normalise so we never
            # emit "Bearer Bearer abc...". Generic: covers bearer/basic/token schemes.
            tok = str(session.token).strip()
            low = tok.lower()
            headers["Authorization"] = tok if low.startswith(
                ("bearer ", "basic ", "token ", "digest ")
            ) else f"Bearer {tok}"
        return headers

    def get_cookies(self, user_key: str) -> Dict[str, str]:
        """Get Session cookies for a user."""
        if user_key not in self.sessions:
            self.login(user_key)
        return self.sessions[user_key].cookies

    def close(self):
        self.client.close()
