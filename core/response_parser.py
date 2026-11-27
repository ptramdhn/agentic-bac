"""
Generic, target-agnostic response introspection.

WHY THIS EXISTS
---------------
The engine must never hardcode a specific target's JSON shape. Earlier revisions
embedded Juice-Shop knowledge in the auth path (``authentication.token``, the JWT
``bid`` claim) and in parameter injection (``BasketId`` / ``UserId``). That directly
contradicts the reason an LLM-driven design is used: the tool is supposed to *learn*
each target's structure at runtime so it generalises to ANY local app, not just the
Juice Shop training lab.

This module replaces that hardcoding with **structural discovery**:

  * ``flatten_scalars`` — recursively flatten an arbitrary JSON payload into a flat
    ``{path: value}`` map, so we can inspect any nesting depth without knowing it.
  * ``find_token`` — locate an authentication token by GENERIC semantics: any string
    that *looks like* a JWT, or any scalar whose key is token-ish (token, jwt,
    access_token, ...). No target-specific key is privileged.
  * ``extract_identity`` — collect every scalar the login response (and JWT claims)
    exposes, giving the agent the raw material to reason about object identifiers
    (whatever they happen to be called on this target).

Everything here is deterministic and heuristic-only — it names no application.
"""

from __future__ import annotations

import base64
import json
import re
from typing import Any, Dict, Optional, Tuple

# Keys that generically denote an auth token across frameworks
# (Express/NestJS, Laravel, Django, Rails, FastAPI, OAuth2, ...).
TOKEN_KEY_HINTS = (
    "token", "access_token", "accesstoken", "id_token", "idtoken", "jwt",
    "auth_token", "authtoken", "bearer", "session", "sessionid", "session_id",
    "api_key", "apikey", "accesskey", "access_key",
)

# Keys that generically denote an object/user identifier.
ID_KEY_HINTS = ("id", "uid", "userid", "user_id", "ownerid", "owner_id", "key", "uuid")

_JWT_RE = re.compile(r"^[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+$")


def looks_like_jwt(value: str) -> bool:
    """
    True when a string has the three-segment shape of a JWT.

    Heuristic: three dot-separated base64url segments with a realistic combined length
    (>= 20 chars). This distinguishes real tokens from short dotted strings.
    """
    if not value:
        return False
    v = value.strip()
    return bool(_JWT_RE.match(v)) and len(v) >= 20


def flatten_scalars(obj: Any, prefix: str = "") -> Dict[str, Any]:
    """
    Recursively flatten nested dicts/lists into ``{dotted.path: scalar}``.

    Lists contribute their items under an indexed path (``items.0.id``), so no
    structure is lost and no shape is assumed.
    """
    flat: Dict[str, Any] = {}
    if isinstance(obj, dict):
        for k, v in obj.items():
            flat.update(flatten_scalars(v, f"{prefix}.{k}" if prefix else str(k)))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            flat.update(flatten_scalars(v, f"{prefix}.{i}" if prefix else str(i)))
    else:
        flat[prefix] = obj
    return flat


def _decode_jwt_claims(token: str) -> Dict[str, Any]:
    """Best-effort decode of a JWT payload (no signature verification — we only read)."""
    try:
        parts = token.split(".")
        if len(parts) < 2:
            return {}
        padded = parts[1] + "=" * ((4 - len(parts[1]) % 4) % 4)
        claims = json.loads(base64.urlsafe_b64decode(padded.encode("utf-8")))
        return claims if isinstance(claims, dict) else {}
    except Exception:
        return {}


def find_token(payload: Any, cookies: Optional[Dict[str, str]] = None) -> Optional[str]:
    """
    Locate an auth token by generic semantics.

    Priority: (1) a JWT-shaped string anywhere in the payload, (2) a scalar whose key
    is token-ish, (3) a token-ish cookie. Works regardless of the target's nesting.
    """
    flat = flatten_scalars(payload) if payload is not None else {}

    # 1. Any JWT-shaped value wins — unambiguous and framework-independent.
    for value in flat.values():
        if isinstance(value, str) and looks_like_jwt(value):
            return value

    # 2. Any token-ish key holding a non-empty string.
    for path, value in flat.items():
        leaf = path.rsplit(".", 1)[-1].lower()
        if isinstance(value, str) and value and any(h in leaf for h in TOKEN_KEY_HINTS):
            return value

    # 3. Token-ish cookie.
    for name, value in (cookies or {}).items():
        if value and any(h in name.lower() for h in TOKEN_KEY_HINTS):
            return value

    return None


def extract_identity(payload: Any, token: Optional[str] = None) -> Tuple[Optional[Any], Dict[str, Any]]:
    """
    Collect identity context the agent can reason over.

    Returns ``(user_id, identity)`` where ``identity`` is a flat map of every scalar
    found in the response plus the JWT claims — e.g. ``{"id": 3, "bid": 2, "role":
    "customer"}``. The agent (LLM) decides which of these are meaningful object
    identifiers; the parser never assumes a specific name.
    """
    identity: Dict[str, Any] = {}

    for path, value in flatten_scalars(payload or {}).items():
        if isinstance(value, (str, int, float, bool)) and value != "":
            identity[path.rsplit(".", 1)[-1]] = value

    # JWT claims enrich identity (they often carry the object ids, e.g. a basket id).
    if token:
        for k, v in _decode_jwt_claims(token).items():
            if isinstance(v, (str, int, float, bool)) and k not in identity:
                identity[k] = v
            elif isinstance(v, dict):
                for ik, iv in v.items():
                    if isinstance(iv, (str, int, float, bool)) and ik not in identity:
                        identity[ik] = iv

    # Pick the most likely "user id": prefer explicit user-ish keys, else a plain id.
    user_id = None
    for key in ("user_id", "userid", "uid", "id"):
        for path, value in identity.items():
            if path.lower() == key and isinstance(value, (int, str)):
                user_id = value
                break
        if user_id is not None:
            break

    return user_id, identity


def guess_object_id_key(fields: Dict[str, Any]) -> Optional[str]:
    """
    Given a request payload's keys, guess which one denotes the OBJECT identifier the
    caller may tamper with (generic: any key containing 'id').

    When several id-like keys exist, rank them so an *ownership/container* reference wins
    over a *catalog/reference* one. Rationale (target-agnostic): a BOLA attack swaps the
    id of the record's owner/container (account, user, cart, tenant, order…), not the id
    of a catalog item (product, category, tag…) — the latter is a shared reference that
    does not change who owns the row. The ranking is expressed with generic vocabulary,
    never a specific application's field name.

    Used only as a fallback when the agent has not named the parameter explicitly.
    """
    candidates = [k for k in fields
                  if any(h in str(k).lower() for h in ID_KEY_HINTS)]
    if not candidates:
        return None
    if len(candidates) == 1:
        return candidates[0]

    # Generic vocabulary: catalog/reference-ish keys are the LEAST likely ownership handle.
    catalog_hints = ("product", "item", "category", "tag", "brand", "sku", "variant",
                     "supplier", "vendor", "warehouse", "location", "image", "file")

    def rank(key: str) -> int:
        low = str(key).lower()
        if any(h in low for h in catalog_hints):
            return 2      # catalog reference -> deprioritise
        if any(h in low for h in ("user", "owner", "account", "tenant", "customer",
                                  "member", "cart", "basket", "order", "session")):
            return 0      # explicit ownership/container -> best
        return 1          # other id-like key -> middle

    return sorted(candidates, key=rank)[0]
