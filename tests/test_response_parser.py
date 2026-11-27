"""
Hermetic tests for the generic response parser (core/response_parser.py).

These pin down the research-integrity requirement: the engine must NOT hardcode any
target's JSON shape. It must locate auth tokens and identity ids by GENERIC semantics
(JWT shape, token-ish keys, id-ish keys), so it generalises to unfamiliar applications.

Author: Aditya Putra Ramadhan (NIM: 11230910000016)
"""

import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from core.response_parser import (
    flatten_scalars, looks_like_jwt, find_token, extract_identity, guess_object_id_key,
)


# --------------------------------------------------------------------------- #
# flatten_scalars
# --------------------------------------------------------------------------- #
def test_flatten_scalars_handles_arbitrary_nesting():
    payload = {"a": {"b": {"c": 1}}, "list": [{"id": 5}, {"id": 6}], "top": "x"}
    flat = flatten_scalars(payload)
    assert flat["a.b.c"] == 1
    assert flat["list.0.id"] == 5
    assert flat["list.1.id"] == 6
    assert flat["top"] == "x"


# --------------------------------------------------------------------------- #
# JWT detection
# --------------------------------------------------------------------------- #
def test_looks_like_jwt():
    assert looks_like_jwt("aaa.bbb.ccc") is False, "too short to be a real JWT"
    assert looks_like_jwt("header.eyJpZCI6M30.signaturepart") is True
    assert looks_like_jwt("eyJhbGciOiJIUzI1NiJ9.eyJpZCI6M30.abc123") is True
    assert looks_like_jwt("not-a-jwt") is False
    assert looks_like_jwt("only.two") is False
    assert looks_like_jwt("") is False


# --------------------------------------------------------------------------- #
# find_token — by shape, by key hint, by cookie
# --------------------------------------------------------------------------- #
def test_find_token_by_jwt_shape_anywhere():
    """A JWT-shaped string wins regardless of its key name or nesting depth."""
    payload = {"whatever": {"deeply": {"nested": "eyJhbGciOiJIUzI1NiJ9.eyJpZCI6M30.sig123"}}}
    assert find_token(payload) == "eyJhbGciOiJIUzI1NiJ9.eyJpZCI6M30.sig123"


def test_find_token_by_generic_key_hint():
    assert find_token({"access_token": "opaque-value-123"}) == "opaque-value-123"
    assert find_token({"jwt": "another-opaque"}) == "another-opaque"


def test_find_token_from_cookie_fallback():
    assert find_token({}, {"sessionid": "cookie-token"}) == "cookie-token"


def test_find_token_returns_none_when_absent():
    assert find_token({"message": "invalid credentials"}) is None


# --------------------------------------------------------------------------- #
# extract_identity — generic id harvesting
# --------------------------------------------------------------------------- #
def test_extract_identity_surfaces_arbitrary_keys():
    """Any id-ish scalar the target exposes is surfaced, under its own name."""
    payload = {"authentication": {"token": "aaa.bbb.ccc", "bid": 42, "umail": "a@b.c"}}
    user_id, identity = extract_identity(payload)
    assert identity.get("bid") == 42
    assert identity.get("umail") == "a@b.c"


def test_extract_identity_reads_jwt_claims():
    import base64, json
    claims = base64.urlsafe_b64encode(json.dumps({"id": 9, "role": "admin"}).encode()).decode().rstrip("=")
    token = f"hdr.{claims}.sig"
    _, identity = extract_identity({}, token=token)
    assert identity.get("id") == 9
    assert identity.get("role") == "admin"


def test_extract_identity_prefers_userish_keys_for_user_id():
    _, identity = extract_identity({"data": {"user_id": 3, "other": 99}})
    user_id, _ = extract_identity({"data": {"user_id": 3, "other": 99}})
    assert user_id == 3


# --------------------------------------------------------------------------- #
# guess_object_id_key
# --------------------------------------------------------------------------- #
def test_guess_object_id_key_is_generic():
    assert guess_object_id_key({"id": 1, "name": "x"}) == "id"
    assert guess_object_id_key({"userId": 1, "name": "x"}) == "userId"
    assert guess_object_id_key({"tenant_id": 1}) == "tenant_id"
    assert guess_object_id_key({"name": "x", "price": 2}) is None
