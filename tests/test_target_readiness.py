"""Test predikat kesiapan target (RENCANA-PERBAIKAN P1 — isolasi state antar-run).

Mengunci logika `response_is_seeded`: harness hanya boleh mulai audit saat target
benar-benar siap (dan, bila diminta, DB sudah ter-seed) — mencegah kontaminasi senyap
seperti 26 Nov. Hermetic: tanpa jaringan.
"""
from core.target_readiness import response_is_seeded


def test_non_200_never_seeded():
    assert response_is_seeded(500, "[]", 0) is False
    assert response_is_seeded(404, '[{"id":1}]', 1) is False


def test_min_items_zero_only_needs_200():
    # Readiness dasar: cukup HTTP 200, body apa pun.
    assert response_is_seeded(200, "", 0) is True
    assert response_is_seeded(200, "<!doctype html>", 0) is True


def test_seeded_json_array_meets_threshold():
    assert response_is_seeded(200, '[{"id":1},{"id":2},{"id":3}]', 3) is True
    assert response_is_seeded(200, '[{"id":1},{"id":2}]', 3) is False


def test_seeded_wrapped_in_data_field():
    body = '{"status":"success","data":[{"id":1},{"id":2}]}'
    assert response_is_seeded(200, body, 2) is True
    assert response_is_seeded(200, body, 3) is False


def test_html_body_with_threshold_is_not_seeded():
    # 200 + SPA shell (bukan JSON) saat min_items>0 -> DB belum tentu ter-seed.
    assert response_is_seeded(200, "<!doctype html><html>...", 1) is False


def test_non_list_json_is_not_seeded_when_threshold_set():
    assert response_is_seeded(200, '{"message":"ok"}', 1) is False
