"""Regression test untuk _RetryingHTTPClient (RENCANA-PERBAIKAN P1).

Mengunci perilaku: probe diulang pada kegagalan TRANSIEN (HTTP 5xx + timeout/
transport-error) tetapi TIDAK pada 4xx/2xx/3xx. Menutup dua false-negative yang
teramati di sweep: POST /api/BasketItems (500 transien) & GET /api/Users (timeout).
Hermetic: tanpa target hidup, tanpa jaringan.
"""
import httpx
import pytest

from core.runner import _RetryingHTTPClient


class _FakeClient:
    """Client palsu: memutar urutan status-code / exception yang ditentukan."""

    def __init__(self, seq):
        self.seq = list(seq)
        self.calls = 0

    def request(self, method, url, **kwargs):
        self.calls += 1
        item = self.seq.pop(0)
        if isinstance(item, Exception):
            raise item
        return httpx.Response(item, request=httpx.Request(method, "http://t" + str(url)))


def test_retry_recovers_transient_5xx():
    # BasketItems: 500 transien lalu 200 -> deteksi tidak boleh hilang.
    c = _RetryingHTTPClient(_FakeClient([500, 200]), retries=2, backoff=0)
    resp = c.request("GET", "/api/BasketItems")
    assert resp.status_code == 200
    assert c._c.calls == 2
    assert len(c.retry_log) == 1


def test_write_not_retried_blindly():
    # Write yang dibalas 5xx mungkin sudah diterapkan -> JANGAN diulang (cegah duplikasi/state kotor).
    c = _RetryingHTTPClient(_FakeClient([500, 200]), retries=2, backoff=0)
    resp = c.request("POST", "/api/BasketItems")
    assert resp.status_code == 500
    assert c._c.calls == 1


def test_retry_recovers_timeout():
    # Users: timeout lalu 200 -> deteksi tidak boleh hilang.
    c = _RetryingHTTPClient(_FakeClient([httpx.TimeoutException("timed out"), 200]), retries=2, backoff=0)
    resp = c.request("GET", "/api/Users")
    assert resp.status_code == 200
    assert c._c.calls == 2


def test_no_retry_on_4xx():
    # 404/401/403 adalah sinyal bermakna -> jangan diulang.
    c = _RetryingHTTPClient(_FakeClient([404]), retries=2, backoff=0)
    resp = c.request("GET", "/x")
    assert resp.status_code == 404
    assert c._c.calls == 1


def test_persistent_5xx_bounded_then_returns():
    # 5xx terus -> habis retries, kembalikan 5xx apa adanya (bounded, tidak loop tak terbatas).
    c = _RetryingHTTPClient(_FakeClient([500, 500, 500]), retries=2, backoff=0)
    resp = c.request("GET", "/y")
    assert resp.status_code == 500
    assert c._c.calls == 3


def test_persistent_timeout_raises():
    # Timeout terus -> tetap raise setelah retries habis (caller menangani sebagai ERROR).
    c = _RetryingHTTPClient(_FakeClient([httpx.TimeoutException("t")] * 3), retries=2, backoff=0)
    with pytest.raises(httpx.TimeoutException):
        c.request("GET", "/z")
    assert c._c.calls == 3


def test_get_delegates_through_retry():
    # .get() harus lewat jalur retry yang sama.
    c = _RetryingHTTPClient(_FakeClient([503, 200]), retries=2, backoff=0)
    resp = c.get("/anything")
    assert resp.status_code == 200
    assert c._c.calls == 2


def test_placeholder_literal_never_reaches_target():
    """Regresi crash Juice Shop: GET /rest/products/{id}/reviews literal mematikan target."""
    seen = []

    class _Rec:
        def request(self, method, url, **kw):
            seen.append(url)
            class R: status_code = 200
            return R()

    c = _RetryingHTTPClient(_Rec(), retries=0, backoff=0)
    c.get("/rest/products/{id}/reviews")
    c.request("PUT", "/rest/products/%7Bid%7D/reviews")
    c.get("/rest/products/3/reviews")
    assert seen == ["/rest/products/1/reviews", "/rest/products/1/reviews", "/rest/products/3/reviews"]
