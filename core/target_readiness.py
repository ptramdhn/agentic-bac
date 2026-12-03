"""Verifikasi kesiapan target setelah restart — RENCANA-PERBAIKAN P1 (isolasi state).

Mencegah kontaminasi SENYAP seperti 26 Nov: saat restart gagal diam-diam, run tetap
berjalan di atas state lama dan menghasilkan false-negative yang tak kelihatan. Harness
harus memastikan target benar-benar kembali — dan, bila diminta, bahwa DB sudah ter-seed
(bukan sekadar `/` membalas SPA) — SEBELUM memulai audit; kalau tidak, run di-exclude
dengan lantang, bukan dijalankan di atas state yang meragukan.

Target-agnostik: endpoint readiness diberikan oleh pemanggil (mis. `/api/Products`),
tidak ada rute spesifik target yang di-hardcode di sini.
"""
import json
import time
from typing import Callable, Optional


def response_is_seeded(status_code: int, body_text: str, min_items: int) -> bool:
    """True bila respons menandakan DB sudah ter-seed.

    - ``min_items <= 0``: cukup HTTP 200 (server hidup & endpoint menjawab).
    - ``min_items > 0``: body harus JSON array (atau objek dengan field list umum
      seperti ``data``/``items``/``results``/``rows``) berisi >= ``min_items`` elemen.
    """
    if status_code != 200:
        return False
    if min_items <= 0:
        return True
    try:
        data = json.loads(body_text)
    except Exception:
        return False
    if isinstance(data, dict):
        for key in ("data", "items", "results", "rows"):
            if isinstance(data.get(key), list):
                data = data[key]
                break
    return isinstance(data, list) and len(data) >= min_items


def wait_for_ready(
    root_url: str,
    ready_url: Optional[str] = None,
    min_items: int = 0,
    timeout: float = 90.0,
    poll: float = 2.0,
    log: Callable[[str], None] = print,
) -> bool:
    """Poll sampai target siap atau timeout.

    Siap = ``root_url`` balas < 400 DAN (bila ``ready_url`` diberikan) ``ready_url``
    menunjukkan DB ter-seed (lihat ``response_is_seeded``). Tanpa ``ready_url``, cukup
    ``root_url`` hidup — perilaku lama, backward-compatible.
    """
    import httpx

    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            if httpx.get(root_url, timeout=5).status_code < 400:
                if not ready_url:
                    return True
                r = httpx.get(ready_url, timeout=5)
                if response_is_seeded(r.status_code, r.text, min_items):
                    return True
        except Exception:
            pass
        time.sleep(poll)
    return False
