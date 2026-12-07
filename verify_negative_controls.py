r"""Verifikasi empiris kandidat NEGATIF access-control sejati (RENCANA-PERBAIKAN P2).

Masalah (keberatan Pak Pebri): 7 dari 8 negatif di ground_truth.json trivial (publik/anonim);
hanya GT-10 yang negatif access-control sejati. Precision/Specificity 100% jadi tak bermakna.

Skrip ini MEMBUKTIKAN secara empiris, terhadap target hidup, bahwa sebuah endpoint benar-benar
menegakkan kontrol akses: aktor yang TIDAK berhak DITOLAK (401/403), DAN aktor yang berhak
DIIZINKAN (200) — sehingga 403 adalah "forbidden", bukan "not found" menyamar. Hanya kandidat
yang CONFIRMED yang layak ditambahkan ke ground truth sebagai negatif sejati.

Kandidat diturunkan dari data sweep yang sudah ada (endpoint yang konsisten 401/403 saat diuji
lintas-user/vertikal). Verifikasi di sini memakai metodologi bersih & read-only untuk aktor
berhak (tidak ada mutasi admin).

Jalankan saat Juice Shop hidup:
    .\.venv\Scripts\python.exe verify_negative_controls.py --url http://localhost:3000
"""
import argparse
import sys

import httpx

from core.config import config
from core.session_manager import SessionManager


# (label, method, path, unauth_actor, expect_denied, authorized_actor, exists_method, exists_path, catatan)
CANDIDATES = [
    ("order-history/orders (vertical/BFLA)", "GET", "/rest/order-history/orders",
     "user_a", (401, 403), "admin", "GET", "/rest/order-history/orders",
     "Daftar pesanan semua user — khusus admin; customer harus ditolak."),
    ("Quantitys/{id} (vertical/BFLA)", "GET", "/api/Quantitys/1",
     "user_a", (401, 403), "admin", "GET", "/api/Quantitys/1",
     "Stok produk — khusus admin; customer harus ditolak."),
    ("delivery-status (vertical/BFLA)", "PUT", "/rest/order-history/1/delivery-status",
     "user_a", (401, 403), "admin", "GET", "/rest/order-history/orders",
     "Ubah status pengiriman — khusus admin; customer harus ditolak (PUT read-only check via parent)."),
    ("Cards (auth-gated)", "GET", "/api/Cards",
     "anon", (401,), "user_a", "GET", "/api/Cards",
     "Kartu pembayaran — butuh login; anonim harus ditolak."),
    ("wallet/balance (auth-gated)", "GET", "/rest/wallet/balance",
     "anon", (401,), "user_a", "GET", "/rest/wallet/balance",
     "Saldo dompet — butuh login; anonim harus ditolak."),
]


def _headers(sm: SessionManager, actor: str):
    if actor == "anon":
        return {}
    return sm.get_auth_header(actor)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://localhost:3000")
    args = ap.parse_args()

    config.base_url = args.url
    sm = SessionManager(base_url=args.url)
    for key in ("user_a", "admin"):
        try:
            sm.login(key)
        except Exception as exc:
            print(f"[FATAL] gagal login '{key}': {exc}", flush=True)
            return 2

    client = httpx.Client(base_url=args.url, timeout=config.timeout_seconds)
    confirmed = []
    print(f"Verifikasi negatif access-control terhadap {args.url}\n" + "=" * 78)

    for (label, method, path, unauth_actor, expect_denied,
         auth_actor, ex_method, ex_path, note) in CANDIDATES:
        try:
            denied_resp = client.request(method, path, headers=_headers(sm, unauth_actor),
                                         json={} if method in ("PUT", "POST", "PATCH") else None)
            denied_code = denied_resp.status_code
        except Exception as exc:
            denied_code = f"ERR({exc})"
        try:
            exists_resp = client.request(ex_method, ex_path, headers=_headers(sm, auth_actor))
            exists_code = exists_resp.status_code
        except Exception as exc:
            exists_code = f"ERR({exc})"

        is_denied = isinstance(denied_code, int) and denied_code in expect_denied
        is_allowed = isinstance(exists_code, int) and exists_code in (200, 201)
        if is_denied and is_allowed:
            verdict = "CONFIRMED (negatif sejati)"
            confirmed.append(label)
        elif isinstance(denied_code, int) and denied_code in (200, 201):
            verdict = "!! MALAH VULNERABLE (jangan jadikan negatif)"
        elif not is_allowed:
            verdict = "INCONCLUSIVE (aktor berhak tak dapat 200 -> endpoint/objek meragukan)"
        else:
            verdict = "INCONCLUSIVE (penolakan tak sesuai harapan)"

        print(f"\n{label}")
        print(f"  tolak: {unauth_actor} {method} {path} -> {denied_code} (harap {expect_denied})")
        print(f"  izin : {auth_actor} {ex_method} {ex_path} -> {exists_code} (harap 200)")
        print(f"  => {verdict}")
        print(f"  catatan: {note}")

    print("\n" + "=" * 78)
    print(f"CONFIRMED negatif sejati: {len(confirmed)}/{len(CANDIDATES)}")
    for c in confirmed:
        print(f"  - {c}")
    print("\nHanya yang CONFIRMED yang layak ditambahkan ke data/ground_truth.json.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
