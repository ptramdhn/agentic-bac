"""
Generic, target-agnostic request-body synthesis (read-before-write).

WHY THIS EXISTS
---------------
A BOLA/mass-assignment write (POST/PUT) frequently fails with HTTP 400/500 when the
body does not match the target's own schema — e.g. the server demands a field the
attacker never supplied. A human pentester solves this the same way every time: they
**read** an existing record of that resource first, note its field names, and **reuse
that shape** for the write. That is pure structural reasoning, not target knowledge.

This module implements exactly that, generically:

  * ``infer_body_from_sample`` — given a sample resource object (as returned by a GET),
    build a plausible write body: copy scalar fields, drop server-managed ones
    (id/timestamps), and optionally override an ownership field with a foreign id.
  * ``server_managed_keys`` — identify read-only fields by GENERIC name patterns.

No application name, route, or field is hardcoded — the shape always comes from the
target's own response at runtime.
"""

from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Optional

# Fields a server normally assigns itself; copying them into a write body is a common
# cause of 4xx/5xx. Matched generically (case-insensitive).
#
# IMPORTANT: a foreign key like `ProductId` / `UserId` ends in "id" but is NOT
# server-managed — it is a reference the client is expected to send. Only the resource's
# OWN primary key (`id` / `_id`) and audit/secret fields are managed.
_SERVER_MANAGED_PATTERNS = (
    r"^id$",
    r"^_id$",
    r".*at$",          # createdAt, updatedAt, deletedAt
    r"^created.*",
    r"^updated.*",
    r"^deleted.*",
    r".*token.*",
    r".*hash.*",
    r".*password.*",
    r"^isactive$",
)

# Ownership/foreign-key fields: these are the ones a BOLA/mass-assignment attack wants
# to override with ANOTHER user's id. Kept generic (suffix match only) — deliberately no
# target-specific field name (e.g. a shopping-cart key) is listed here, so the heuristic
# stays valid for ANY application rather than one benchmark.
_OWNERSHIP_SUFFIXES = ("userid", "user_id", "ownerid", "owner_id", "accountid", "account_id")

# Generic ownership vocabulary. The suffix list above only caught user/owner/account
# references, so a perfectly ordinary container field such as "BasketId", "CartId" or
# "OrderId" was not recognised as an ownership boundary — and the HPP/mass-assignment
# fallback never fired for it, turning a real BOLA write into a false negative.
# These are the common container-of-record names, matched as a prefix before "id".
_OWNERSHIP_CONTAINER_STEMS = (
    "basket", "cart", "order", "invoice", "session", "tenant", "org", "organisation",
    "organization", "team", "group", "project", "workspace", "company", "customer",
    "client", "member", "profile", "message", "thread", "post", "comment", "review",
    "feedback", "booking", "reservation", "ticket", "transaction", "payment",
    "wallet", "card", "address",
)
# Catalog / reference stems: these point at a shared product or media asset, NOT at an
# owning container, so a cross-user write to them is not a BOLA boundary. Kept explicit
# so "ProductId" is never mistaken for an ownership field.
_CATALOG_STEMS = ("product", "item", "listing", "sku", "file", "folder", "document",
                  "asset", "image", "media", "category", "tag")


def _is_ownership_key(key: Any) -> bool:
    """
    True when a body/path field names an ownership boundary (a reference to the record's
    owning container or user), so a cross-user write to it is a BOLA/mass-assignment
    candidate. Generic vocabulary only — no target field name is hardcoded.
    """
    low = str(key).lower()
    if any(low.endswith(suf) for suf in _OWNERSHIP_SUFFIXES):
        return True
    for stem in _CATALOG_STEMS:
        if low in (f"{stem}id", f"{stem}_id"):
            return False
    # "<container>id" / "<container>_id" for any known container stem.
    for stem in _OWNERSHIP_CONTAINER_STEMS:
        if low in (f"{stem}id", f"{stem}_id"):
            return True
    return False


def server_managed_keys(sample: Dict[str, Any]) -> List[str]:
    """Return the keys a write body should NOT copy (server-assigned / secret)."""
    managed: List[str] = []
    for k in sample:
        low = str(k).lower()
        # Ownership foreign keys are writable-by-design in vulnerable apps; never treat
        # them as server-managed even though they end in 'id'.
        if any(low.endswith(suf) for suf in _OWNERSHIP_SUFFIXES):
            continue
        if any(re.match(pat, low) for pat in _SERVER_MANAGED_PATTERNS):
            managed.append(k)
    return managed


def ownership_keys(sample: Dict[str, Any]) -> List[str]:
    """Return keys that look like a foreign-key owner reference (BOLA targets)."""
    return [k for k in sample if _is_ownership_key(k)]


def infer_body_from_sample(
    sample: Any,
    override: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Build a plausible write body from a sample resource object.

    Copies writable scalar fields, drops server-managed ones, and applies any explicit
    overrides (e.g. the tampered ownership field). Values are kept as-is so the body
    satisfies the target's own validation as closely as a read-only observer can.
    """
    body: Dict[str, Any] = {}
    if isinstance(sample, dict):
        managed = set(server_managed_keys(sample))
        for k, v in sample.items():
            if k in managed:
                continue
            if isinstance(v, (dict, list)):
                continue  # nested relations are usually not required for the base write
            body[k] = v
    if override:
        body.update(override)
    return body


def hpp_json(base_body: Dict[str, Any], param_name: str,
             own_value: Any, foreign_value: Any) -> str:
    """
    Build a raw JSON string with a DUPLICATED key (HTTP Parameter Pollution).

    Some servers validate an ownership field using the FIRST occurrence of a key but
    execute using the LAST — a classic HPP bypass. A Python dict cannot hold two
    identical keys, so the body is serialized manually.

    Order: own value first (satisfies validation), foreign value last (takes effect).
    Generic — no field name or route is hardcoded; the caller supplies them.
    """
    parts: List[str] = []
    for k, v in (base_body or {}).items():
        if k == param_name:
            continue  # the duplicated key is emitted explicitly below
        parts.append(f"{json.dumps(k)}: {json.dumps(v)}")
    parts.append(f"{json.dumps(param_name)}: {json.dumps(own_value)}")
    parts.append(f"{json.dumps(param_name)}: {json.dumps(foreign_value)}")
    return "{" + ", ".join(parts) + "}"
