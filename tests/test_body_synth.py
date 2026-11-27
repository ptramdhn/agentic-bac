"""
Hermetic tests for generic request-body synthesis (core/body_synth.py).

Pins the research-integrity requirement: write bodies are shaped from the TARGET's own
sampled schema at runtime — no field name is hardcoded.
"""

import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from core.body_synth import infer_body_from_sample, ownership_keys, server_managed_keys


def test_server_managed_keys_drops_pk_and_audit_but_keeps_foreign_keys():
    sample = {
        "id": 5, "ProductId": 1, "BasketId": 2, "quantity": 3,
        "createdAt": "2026-01-01", "updatedAt": "2026-01-01", "password": "x",
    }
    managed = set(server_managed_keys(sample))
    # Own PK + audit + secret are server-managed
    assert {"id", "createdAt", "updatedAt", "password"}.issubset(managed)
    # Foreign keys MUST be preserved (they are client-supplied references)
    assert "ProductId" not in managed and "BasketId" not in managed


def test_ownership_keys_detects_foreign_owner_reference():
    assert ownership_keys({"id": 1, "UserId": 3, "comment": "x"}) == ["UserId"]
    assert ownership_keys({"OwnerId": 2, "ProductId": 1}) == ["OwnerId"]
    assert ownership_keys({"id": 1, "name": "y"}) == []


def test_object_id_key_prefers_ownership_over_catalog_reference():
    """
    With several id-like keys, an ownership/container reference must outrank a catalog
    reference — a BOLA attack swaps the owner, not the catalog item. Generic vocabulary
    only: no application-specific field name is asserted.
    """
    from core.response_parser import guess_object_id_key
    assert guess_object_id_key({"ProductId": 1, "BasketId": 2, "quantity": 3}) == "BasketId"
    assert guess_object_id_key({"product_id": 9, "account_id": 7}) == "account_id"
    assert guess_object_id_key({"category_id": 4, "owner_id": 8}) == "owner_id"
    assert guess_object_id_key({"name": "no-ids-here"}) is None


def test_infer_body_from_sample_copies_writable_fields_and_applies_override():
    sample = {"id": 9, "ProductId": 1, "BasketId": 2, "quantity": 1, "createdAt": "x"}
    body = infer_body_from_sample(sample, override={"BasketId": 7})
    assert body == {"ProductId": 1, "BasketId": 7, "quantity": 1}
    assert "id" not in body and "createdAt" not in body


def test_infer_body_is_generic_not_juice_shop_specific():
    """A completely different target's shape must work identically."""
    sample = {"uid": 4, "ownerRef": 9, "title": "note", "created_at": "x", "_id": "abc"}
    body = infer_body_from_sample(sample)
    assert body == {"uid": 4, "ownerRef": 9, "title": "note"}


def test_hpp_json_emits_duplicate_key_own_first_foreign_last():
    """HPP body must carry the tampered key TWICE: own value first, foreign value last."""
    import json as _json
    from core.body_synth import hpp_json
    raw = hpp_json({"ProductId": 1, "BasketId": "2", "quantity": 1}, "BasketId", "2", "1")
    # A plain json.loads keeps only the LAST duplicate — which must be the foreign value.
    assert _json.loads(raw)["BasketId"] == "1"
    # The key appears twice, own first.
    assert raw.count('"BasketId"') == 2
    assert raw.index('"2"') < raw.index('"1"')
