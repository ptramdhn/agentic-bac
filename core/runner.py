"""
Deterministic HTTP Runner for Agentic BAC Tester.
Executes precision HTTP requests with cross-account token swapping and records PoC evidence.
"""

import re
import time
import httpx
from typing import Dict, Any, Optional, List, Tuple
from pydantic import BaseModel
from core.session_manager import SessionManager
from core.config import config


# Keys an LLM planner adds to explain its own intent; never real resource fields.
_ANNOTATION_KEYS = frozenset({"reason", "rationale", "purpose", "justification", "explanation"})


class _RetryingHTTPClient:
    """Pembungkus tipis httpx.Client yang mengulang kegagalan TRANSIEN sebelum menyerah.

    Alasan (RENCANA-PERBAIKAN P1): satu HTTP 500 transien atau timeout pada probe,
    bila tidak diulang, menjadi false-negative permanen untuk run itu (teramati:
    POST /api/BasketItems -> 500 SPA shell; GET /api/Users -> timeout). Request yang
    identik berhasil di run lain, jadi kegagalannya transien, bukan properti keamanan.

    Yang diulang HANYA: timeout/transport-error (koneksi putus) dan HTTP 5xx.
    TIDAK diulang: 2xx/3xx/4xx — itu respons bermakna (404/401/403 adalah sinyal nyata).
    Target-agnostik: tidak ada rute, field, atau nilai spesifik target di sini.
    Bounded (retries kecil + backoff) agar budget request tetap terkendali.
    """

    _RETRYABLE_EXC = (httpx.TimeoutException, httpx.TransportError)
    # Hanya method idempoten yang boleh diulang. Write (POST/PUT/PATCH/DELETE) yang menerima
    # 5xx/timeout MUNGKIN sudah diterapkan server; mengulangnya bisa menggandakan record dan
    # mengotori state (koreksi 2026-12: retry buta pada write = state lebih kotor).
    _IDEMPOTENT = frozenset({"GET", "HEAD", "OPTIONS"})

    def __init__(self, client: "httpx.Client", retries: int = 2, backoff: float = 0.4):
        self._c = client
        self._retries = max(0, int(retries))
        self._backoff = max(0.0, float(backoff))
        # Observability: catatan setiap pengulangan (untuk analisa, tidak memengaruhi vonis).
        self.retry_log: List[Tuple[str, str, int, str]] = []

    # Placeholder template mentah ("{id}", "%7Bid%7D") TIDAK PERNAH boleh sampai ke target:
    # Juice Shop meng-eval path reviews di $where, sehingga GET /rest/products/{id}/reviews
    # membuat proses Node mati (ReferenceError: id is not defined) dan sisa run jadi
    # "connection refused" (teramati 8/8 run validasi 2026-12-15). Defense-in-depth untuk
    # SEMUA jalur request, bukan hanya satu call-site.
    _PLACEHOLDER_RE = re.compile(r"\{[^{}/]*\}|%7B[^/]*?%7D", re.IGNORECASE)

    @classmethod
    def _sanitize_url(cls, url):
        u = str(url)
        if cls._PLACEHOLDER_RE.search(u):
            return cls._PLACEHOLDER_RE.sub("1", u)
        return url

    def request(self, method: str, url, **kwargs):
        url = self._sanitize_url(url)
        resp = None
        if str(method).upper() not in self._IDEMPOTENT:
            return self._c.request(method, url, **kwargs)   # write: satu kali, tanpa retry buta
        for attempt in range(self._retries + 1):
            try:
                resp = self._c.request(method, url, **kwargs)
            except self._RETRYABLE_EXC as exc:
                if attempt < self._retries:
                    self.retry_log.append((method, str(url), attempt + 1, f"exc:{type(exc).__name__}"))
                    time.sleep(self._backoff * (attempt + 1))
                    continue
                raise
            # Ulang hanya 5xx (kesalahan sisi server, kerap transien); 4xx/2xx/3xx final.
            if resp.status_code >= 500 and attempt < self._retries:
                self.retry_log.append((method, str(url), attempt + 1, f"http:{resp.status_code}"))
                time.sleep(self._backoff * (attempt + 1))
                continue
            return resp
        return resp  # retries habis pada 5xx -> kembalikan respons 5xx terakhir apa adanya

    def get(self, url, **kwargs):
        return self.request("GET", url, **kwargs)

    def close(self):
        return self._c.close()

    def __getattr__(self, name):
        # Delegasikan atribut/method lain (headers, base_url, dll.) ke client asli.
        return getattr(self._c, name)

class TestExecutionResult(BaseModel):
    # Domain model, not a test class — tells pytest not to try collecting it
    # (silences PytestCollectionWarning: "cannot collect test class ... __init__").
    __test__ = False

    scenario: str
    target_url: str
    method: str
    acting_user: str
    target_object_owner: Optional[str]
    request_headers: Dict[str, str]
    request_body: Optional[Any]
    response_status_code: int
    response_headers: Dict[str, str]
    response_body: str
    is_vulnerable: bool
    evidence: str
    # True when the target answered with the SPA index.html shell (frontend router fallback)
    # instead of real API data. Analyzer MUST treat this as non-vulnerable to avoid false positives.
    is_html_fallback: bool = False
    # Observability (RENCANA-PERBAIKAN): jejak jalur write-recovery (read-before-write, HPP,
    # enumerasi object-id) untuk mendiagnosis kenapa sebuah WRITE gagal/terlewat. Hanya catatan,
    # tidak memengaruhi vonis. Terisi pada test_horizontal_idor; kosong untuk skenario lain.
    recovery_trace: List[str] = []

class DeterministicRunner:
    # How many neighbouring object ids to try when a probe returns 404 (no such object).
    # Mirrors how a human pentester enumerates ids; keeps the request budget bounded.
    MAX_ID_ENUM = 20

    def __init__(self, session_manager: SessionManager):
        self.session_manager = session_manager
        # Bungkus dengan retry transien (5xx + timeout/transport-error) — RENCANA-PERBAIKAN P1.
        self.client = _RetryingHTTPClient(
            httpx.Client(base_url=config.base_url, timeout=config.timeout_seconds),
            retries=getattr(config, "probe_retries", 2),
            backoff=getattr(config, "probe_retry_backoff", 0.4),
        )
        self._last_hpp_used = False
        self._last_own_value = None

    @staticmethod
    def _rejection_names_field(response, field: str) -> bool:
        """
        True when the server's error response explicitly names the field we tampered with
        (e.g. 401 {"error":"Invalid BasketId"}). Signals a validation-on-that-field
        rejection, which is exactly when the HPP fallback is worth trying. Generic.
        """
        try:
            low = (response.text or "").lower()
        except Exception:
            return False
        return field.lower() in low

    def _own_value_for(self, owner_field: str, acting_user: str) -> Any:
        """
        Find the acting user's OWN value for an ownership field, using the login identity
        map the session exposed. Matching is GENERIC: exact (case-insensitive), then
        suffix/prefix containment (e.g. body field "BasketId" ~ identity claim "bid").
        Returns None when nothing matches — the caller then falls back to the sample.
        """
        try:
            identity = self.session_manager.sessions.get(acting_user, None)
            identity = getattr(identity, "identity", None) or {}
        except Exception:
            return None
        target = owner_field.lower()
        # 1. exact (case-insensitive)
        for k, v in identity.items():
            if k.lower() == target:
                return v
        # 2. containment either direction, preferring the MOST specific (longest) key so
        #    "BasketId" matches "bid" over a generic "id".
        matches = [(k, v) for k, v in identity.items()
                   if k.lower() in target or target in k.lower()]
        if matches:
            matches.sort(key=lambda kv: len(kv[0]), reverse=True)
            return matches[0][1]
        return None

    @staticmethod
    def _evidence_body(text: str, limit: int = 2000) -> str:
        """
        Trim a response body for the evidence record WITHOUT destroying the proof.

        A blind `text[:500]` slice keeps only the page header of a server-rendered
        response, so the actual leaked record (often 3-4 KB in) is cut away — and every
        downstream check then concludes "no data returned". Keep the head for context and
        additionally retain a window around the first private-data indicator so the
        disclosure survives into the verdict.
        """
        if not text:
            return ""
        if len(text) <= limit:
            return text
        head = text[: limit // 2]
        low = text.lower()
        markers = ("api_key", "apikey", "password", "secret", "token", "ssn",
                   "credit", "salary", "balance", "super_admin", "private")
        idx = -1
        for m in markers:
            i = low.find(m)
            if i != -1 and (idx == -1 or i < idx):
                idx = i
        if idx == -1:
            return text[:limit]
        start = max(0, idx - 200)
        return head + "\n...[trimmed]...\n" + text[start: start + (limit - len(head))]

    @staticmethod
    def _is_not_found(response) -> bool:
        """
        True when the response means "this object does not exist" — the signal enumeration
        uses to skip a candidate id.

        Checking HTTP 404 alone is not enough: many server-rendered apps answer 200 with an
        error body ("User not found", "not found", "does not exist", "tidak ditemukan").
        Treating those as hits would make the enumerator stop on the first wrong id.
        """
        if response is None:
            return True
        if response.status_code == 404:
            return True
        try:
            full = response.text or ""
        except Exception:
            return False
        # An EMPTY body is not a record. Form-style endpoints answer a bare 200 with zero
        # content when the expected field is missing — treating that as a hit would make
        # enumeration stop on the very first candidate and report "nothing found".
        if not full.strip():
            return True
        head = full[:600].lower()
        whole = full.lower()
        not_found_markers = (
            "not found", "notfound", "does not exist", "no such",
            "tidak ditemukan", "tidak ada", "invalid id", "unknown id",
            "no record", "record not found",
        )
        # Search the WHOLE body, not just the first 600 chars: server-rendered error pages
        # put the message inside the layout (well past any fixed head window), so a
        # head-only check would never see "User not found" and enumeration would stop on
        # the first candidate that happens to return a page at all.
        if any(m in whole for m in not_found_markers):
            # A full HTML error page is longer than the inspection window, so decide by
            # CONTENT rather than length: if the page embeds no private record, the marker
            # really means "missing". If it does expose data, the marker was incidental copy.
            try:
                from core.analyzer import SemanticResponseAnalyzer as _SRA
                return not _SRA._exposes_private_data(full)
            except Exception:
                return True
        return False

    def _discover_form_spec(self, path: str) -> Optional[Dict[str, Any]]:
        """
        Read a page's own HTML form and return its contract:
            {"method": "post", "action": "idor.php", "fields": ["user_id", ...]}

        Why: for form-driven endpoints the authoritative field name and verb are declared
        IN THE PAGE. Guessing them (or trusting an LLM's guess of "id") produces requests
        the handler ignores, so a real flaw looks absent. Parsing the form is fully generic —
        no route or field name is hardcoded.
        """
        try:
            resp = self.client.get(path)
        except Exception:
            return None
        try:
            html = resp.text or ""
        except Exception:
            return None
        if not html:
            return None
        import re
        form_match = re.search(r"<form\b[^>]*>", html, re.I)
        method = "post"
        action = path
        if form_match:
            tag = form_match.group(0)
            m_m = re.search(r'method\s*=\s*["\']([^"\']+)["\']', tag, re.I)
            if m_m:
                method = m_m.group(1).lower()
            m_a = re.search(r'action\s*=\s*["\']([^"\']*)["\']', tag, re.I)
            if m_a and m_a.group(1).strip():
                action = m_a.group(1).strip()
        fields = re.findall(
            r'<(?:input|select|textarea)\b[^>]*\bname\s*=\s*["\']([^"\']+)["\']',
            html, re.I
        )
        # Hidden/CSRF tokens are handled by the session layer; keep them only if they look
        # like data fields (an identifier), so the probe stays focused.
        id_fields = [f for f in fields if "id" in f.lower()]
        if not fields:
            return None
        return {
            "method": method,
            "action": action,
            "fields": fields,
            "id_fields": id_fields,
        }

    def _solve_captcha(self, acting_user: str, body: Dict[str, Any], path: str) -> Optional[Dict[str, Any]]:
        """
        If the target rejected a write for a CAPTCHA reason, fetch a challenge and retry
        with it filled in.

        Some apps gate state-changing routes behind a challenge endpoint that hands out
        both an id and the answer (a deliberately weak, machine-solvable challenge used to
        throttle spam). Without this, every write to such a route returns 401/500 and the
        authorization flaw underneath is never exercised. Fully generic: the challenge
        route is discovered by probing conventional siblings and the answer is read from
        whatever field the response exposes.
        """
        import re
        # Discover a challenge endpoint. Try conventional top-level routes FIRST (they are
        # far more common than a sibling of the resource), then a same-directory sibling.
        candidates = ["/rest/captcha/", "/api/captcha/", "/captcha/",
                      "/rest/captcha", "/api/captcha", "/captcha"]
        base_dir = re.sub(r"/[^/]*$", "", path) or ""
        if base_dir and base_dir != path:
            candidates.append(f"{base_dir}/captcha/")
        headers = self.session_manager.get_auth_header(acting_user)
        for cand in candidates:
            try:
                r = self.client.get(cand, headers=headers)
            except Exception:
                continue
            if r.status_code != 200:
                continue
            try:
                data = r.json()
            except Exception:
                continue
            if not isinstance(data, dict):
                continue
            # Pick the id-like field and the answer-like field from the payload itself.
            id_key = next((k for k in data if "id" in k.lower()), None)
            # The answer field must NOT be the id field. Prefer an explicit answer/solution
            # key; only fall back to a "captcha" key if no better field exists. Without this
            # ordering we submitted the CHALLENGE STRING ("7*1-3") as the answer.
            _ans_tokens = ("answer", "solution", "result", "value")
            ans_key = next(
                (k for k in data
                 if k != id_key and "id" not in k.lower()
                 and any(t in k.lower() for t in _ans_tokens)),
                None
            )
            if ans_key is None:
                ans_key = next(
                    (k for k in data
                     if k != id_key and "id" not in k.lower() and "captcha" in k.lower()),
                    None
                )
            if id_key is None:
                continue
            retry = dict(body)
            retry[id_key] = data[id_key]
            if ans_key is not None:
                retry["captcha"] = str(data[ans_key])
            elif "captcha" in data and "id" not in "captcha":
                retry["captcha"] = str(data["captcha"])
            return retry
        return None

    def _state_snapshot(self, path_template: str, user: str, object_id: Any = None) -> str:
        """Observability (read-only GET, tidak memengaruhi vonis): ringkasan koleksi sebuah
        resource dari sudut pandang `user` — status, jumlah item, id-nya. Dipakai sebelum &
        sesudah write-probe untuk menjawab 'apa isi state korban saat probe terjadi'."""
        try:
            import re as _re, json as _json
            coll = _re.sub(r"/\{[^}]+\}$", "", path_template).rstrip("/") or path_template
            coll = _re.sub(r"\{[a-zA-Z0-9_-]+\}", str(object_id if object_id is not None else 1), coll)
            r = self.client.get(coll, headers=self.session_manager.get_auth_header(user))
            n, ids = None, []
            try:
                j = _json.loads(r.text)
                items = j.get("data") if isinstance(j, dict) else j
                if isinstance(items, dict):
                    items = items.get("products") or items.get("items") or [items]
                if isinstance(items, list):
                    n = len(items)
                    ids = [i.get("id") for i in items[:10] if isinstance(i, dict)]
            except Exception:
                pass
            return f"GET {coll} as={user} status={r.status_code} n_items={n} ids={ids}"
        except Exception as exc:  # snapshot tak boleh menggagalkan probe
            return f"snapshot_error={type(exc).__name__}"

    def _read_sample(self, path: str, acting_user: str,
                     prefer_owner: Optional[str] = None) -> Optional[Any]:
        """
        Read one existing record of a resource (read-before-write). Returns the first
        list element of a typical {"data": [...]} envelope, or the object itself, so the
        caller can infer a valid write body from the target's OWN schema. Generic.

        When `prefer_owner` is given (a user key such as "user_b"), prefer a record that
        BELONGS to that user — matched against the victim's known identity values (email,
        username, id). Reading the first record of the collection instead returns the
        ACTOR's or a seed user's row, so a cross-user write then targets the wrong object
        and the flaw looks absent.
        """
        try:
            headers = self.session_manager.get_auth_header(acting_user)
            # Never fetch a raw placeholder: strip a trailing /{id} to read the collection,
            # then materialize any remaining placeholder so the GET is always concrete.
            import re as _re
            coll = _re.sub(r"/\{[^}]+\}$", "", path).rstrip("/") or path
            coll = _re.sub(r"\{[a-zA-Z0-9_-]+\}", "1", coll)
            resp = self.client.get(coll, headers=headers)
            # A collection route may not exist while its SUB-RESOURCE does (observed:
            # GET /rest/products/reviews -> 500 "Unexpected path", but
            # GET /rest/products/1/reviews -> 200). When the plain collection fails, retry a
            # conventional child-resource form so read-before-write still has a sample.
            if resp.status_code not in (200, 201) and "/" in coll.strip("/"):
                _parent, _last = coll.rstrip("/").rsplit("/", 1)
                for _alt in (f"{_parent}/1/{_last}", f"{_parent}/1"):
                    try:
                        _r2 = self.client.get(_alt, headers=headers)
                    except Exception:
                        continue
                    if _r2.status_code in (200, 201):
                        resp = _r2
                        break
            if resp.status_code not in (200, 201):
                return None
            data = resp.json()
            rows: Optional[List[Any]] = None
            for key in ("data", "result", "items", "records", "payload"):
                v = data.get(key) if isinstance(data, dict) else None
                if isinstance(v, list) and v:
                    rows = v
                    break
                if isinstance(v, dict) and v:
                    return v
            if rows is None:
                return data if isinstance(data, dict) else None
            # Prefer a record owned by the requested user.
            if prefer_owner:
                try:
                    sess = self.session_manager.sessions.get(prefer_owner)
                    ident = dict(getattr(sess, "identity", None) or {})
                    ident.setdefault("email", getattr(sess, "email", None))
                    ident.setdefault("user_id", getattr(sess, "user_id", None))
                    marks = {str(v).lower() for v in ident.values()
                             if v is not None and not isinstance(v, (dict, list))}
                except Exception:
                    marks = set()
                for row in rows:
                    if not isinstance(row, dict):
                        continue
                    vals = {str(v).lower() for v in row.values()
                            if v is not None and not isinstance(v, (dict, list))}
                    if marks & vals:
                        return row
            return rows[0]
        except Exception:
            return None


    def _materialize_path(self, path_template: str, object_id: Any,
                          param_name: Optional[str] = None) -> str:
        """
        Turn a discovered path TEMPLATE into a concrete request path. A literal ``{id}``
        (or ``:id``) reaching the server is dangerous: some targets evaluate the raw path
        (e.g. in a query) and CRASH on the undefined placeholder — which both corrupts the
        audit and can take the target down. Generic: replace any ``{name}`` / ``:name``
        placeholder with the concrete id; if none exists, append it as a query parameter.
        """
        import re
        if re.search(r"\{[a-zA-Z0-9_-]+\}", path_template):
            out = re.sub(r"\{[a-zA-Z0-9_-]+\}", str(object_id), path_template)
            # Defensive: no template syntax may survive into the request URL.
            return re.sub(r"\{[^}]*\}", "1", out)
        if re.search(r":[a-zA-Z0-9_-]+", path_template):
            return re.sub(r":[a-zA-Z0-9_-]+", str(object_id), path_template)
        if param_name:
            sep = "&" if "?" in path_template else "?"
            return f"{path_template}{sep}{param_name}={object_id}"
        return path_template

    def test_horizontal_idor(
        self,
        path_template: str,
        acting_user: str,
        target_owner: str,
        object_id: Any,
        method: str = "GET",
        payload: Optional[Dict[str, Any]] = None,
        param_name: Optional[str] = None
    ) -> TestExecutionResult:
        """
        Scenario 1: Horizontal IDOR Test (BOLA / Cross-User State Mutation).
        acting_user sends a GET or POST request targeting an object belonging to target_owner.
        """
        req_method = method.upper()
        headers = self.session_manager.get_auth_header(acting_user)
        request_body = None
        # A planner-supplied payload that carries ONLY annotation keys (e.g. {"reason": ...})
        # has no resource fields: sent as the body it is a malformed request (observed: HTTP
        # 500 / 404 on write probes in exactly the runs where the LLM did this). Drop the
        # annotations; if nothing is left, behave as if no payload was given so the
        # read-before-write branch builds a well-formed body from a real record.
        if isinstance(payload, dict):
            _real = {k: v for k, v in payload.items() if str(k).lower() not in _ANNOTATION_KEYS}
            payload = _real or None
        self._last_hpp_used = False   # reset per invocation; it gates post-processing
        self._enum_hit_id = None      # id discovered by enumeration this call (evidence note)
        self._last_enum_candidates = []
        self._recovery_trace = []     # observability: jejak jalur write-recovery (lihat recovery_trace)
        _state_before = None
        if req_method != "GET":
            _state_before = self._state_snapshot(path_template, target_owner, object_id)

        # FORM-AWARE CORRECTION: when the page declares its own form, that declaration is
        # authoritative. An LLM-supplied param_name is only a guess (it often says "id"),
        # and a guessed name makes the handler ignore the payload entirely — a real flaw
        # then looks absent. Prefer the form's own field name and verb.
        if "{" not in path_template and "?" not in path_template:
            spec = self._discover_form_spec(path_template)
            if spec:
                if spec.get("id_fields"):
                    param_name = spec["id_fields"][0]
                elif spec.get("fields") and not param_name:
                    param_name = spec["fields"][0]
                # Honour the declared verb. A form declaring method="post" will not answer
                # a PATCH/PUT probe at all (empty body), so an LLM-chosen verb must yield to
                # the page's own contract. This is what makes a form-driven endpoint
                # testable regardless of which verb the planner guessed.
                if spec.get("method") in ("post", "put", "patch", "get"):
                    req_method = spec["method"].upper()

        if req_method == "GET":
            # Substitute object_id in path (e.g. /rest/basket/{id} -> /rest/basket/2)
            if "{id}" in path_template:
                url_path = path_template.replace("{id}", str(object_id))
            elif "{" in path_template and "}" in path_template:
                import re
                url_path = re.sub(r"\{[a-zA-Z0-9_-]+\}", str(object_id), path_template)
            elif param_name:
                sep = "&" if "?" in path_template else "?"
                url_path = f"{path_template}{sep}{param_name}={object_id}"
            else:
                url_path = path_template

            response = self.client.get(url_path, headers=headers)

        else:
            # POST / PUT / PATCH state manipulation or creation
            import re
            url_path = re.sub(r"\{[a-zA-Z0-9_-]+\}", str(object_id), path_template)
            # Was the object id materialized into the URL PATH (e.g. /resource/{id}) rather
            # than living only in the body (e.g. PATCH /rest/products/reviews)? Gates the
            # read-back verification below: only a path-addressed object can be safely
            # re-GET on the same route without target-specific resource mapping.
            _object_in_path = "{" in path_template
            headers["Content-Type"] = "application/json"
            response = None

            if payload is not None:
                request_body = dict(payload)
                # The caller's own object_id (e.g. the REVIEW id being edited) — distinct
                # from the victim's USER id resolved just below. object_id gets overwritten
                # for the mass-assignment-target use case right after this; param_name must
                # still point at the ORIGINAL object, not at whichever user id replaces it.
                _original_object_id = object_id
                # Normalise the object id to the VICTIM's. The planner often passes its own
                # id (or an arbitrary number) here; using that value makes the write target
                # the actor's own record, so the cross-user boundary is never exercised and a
                # real flaw is scored as a false negative (observed: POST /api/Feedbacks sent
                # UserId=1 while the victim was 3).
                _victim_uid = self._own_value_for("UserId", target_owner)
                if _victim_uid is None:
                    try:
                        _vs = self.session_manager.sessions.get(target_owner)
                        _victim_uid = getattr(_vs, "user_id", None)
                    except Exception:
                        _victim_uid = None
                if _victim_uid is not None:
                    object_id = _victim_uid
                # Resolve the VICTIM's value for whichever ownership field the payload
                # carries, using the victim's own login identity when it exposes one.
                # An agent typically passes a user id, but a field like "BasketId" expects
                # a basket id — writing the user id makes the request invalid (401) and the
                # cross-user flaw looks absent. Generic: field names come from the payload.
                from core.body_synth import ownership_keys as _own_keys_p
                _payload_owners = _own_keys_p(request_body)
                _victim_for_field = {}
                for _f in _payload_owners:
                    _v = self._own_value_for(_f, target_owner)
                    if _v is not None:
                        _victim_for_field[_f] = _v
                # The planner's param_name names the OBJECT being mutated (e.g. "id" for the
                # review being edited) — a DIFFERENT field from any ownership/foreign-key
                # field the payload separately carries (e.g. "userId"). Dropping it because
                # it is absent from the payload silently omits "which object" and the write
                # 404s even after ownership injection below succeeds (observed: GT-04 PATCH
                # /rest/products/reviews with payload={"userId": 3} and param_name="id" —
                # "userId" got the victim's value, but no "id" field ever reached the body).
                # Captured BEFORE the fill-in below, so the next block (which treats
                # param_name as an ownership field in its OWN right, e.g. "BasketId" passed
                # explicitly) does not immediately re-overwrite the object id we just added
                # with the victim's USER id — those are different numbers for most resources.
                _param_name_was_in_payload = bool(param_name) and param_name in request_body
                if param_name and not _param_name_was_in_payload:
                    request_body[param_name] = _original_object_id

                # Inject victim object_id into a matching parameter. Generic rule: prefer
                # the agent-supplied param_name; otherwise pick the first key that looks
                # like an identifier (contains 'id'). No application-specific field names.
                if _param_name_was_in_payload:
                    request_body[param_name] = _victim_for_field.get(param_name, object_id)
                if _payload_owners:
                    for _f in _payload_owners:
                        if _f != param_name:
                            request_body[_f] = _victim_for_field.get(_f, object_id)
                elif not param_name:
                    from core.response_parser import guess_object_id_key
                    key = guess_object_id_key(request_body)
                    if key is not None:
                        request_body[key] = _victim_for_field.get(key, object_id)
            else:
                # Read-before-write: infer the target's OWN schema from an existing record,
                # then point the ownership/identifier field at the victim's object. This
                # keeps the mutation well-formed without hardcoding any field name.
                from core.body_synth import infer_body_from_sample, ownership_keys
                from core.response_parser import guess_object_id_key
                # Read the COLLECTION to infer a valid body. First strip a trailing /{id}
                # segment (so an item route reads its collection), then materialize ANY
                # remaining placeholder in the middle (e.g. /basket/{id}/checkout) so we
                # never issue a GET containing a raw "{id}" (which can crash the target).
                collection = re.sub(r"/\{[^}]+\}$", "", path_template).rstrip("/") or path_template
                collection = re.sub(r"\{[a-zA-Z0-9_-]+\}", str(object_id), collection)
                sample = self._read_sample(collection, acting_user, prefer_owner=target_owner)
                if sample is not None:
                    request_body = infer_body_from_sample(sample)
                    # If the record's identifier is a STRING (Mongo-style "_id", UUID, slug)
                    # the caller's numeric object_id is meaningless to this API. Adopt the
                    # sampled record's real id IN THE BODY ONLY.
                    #
                    # CRITICAL: never overwrite `object_id` itself, because that value is also
                    # materialized into the URL PATH/QUERY below. An opaque id placed in a path
                    # segment gets concatenated into server-side expressions by some stacks
                    # (Juice Shop: `$where: 'this.product == ' + id`), which throws a
                    # ReferenceError and KILLS the process — aborting the whole audit. The body
                    # is a data payload (safe); the URL is code-adjacent (unsafe).
                    if isinstance(sample, dict):
                        for _k in ("_id", "id", "uuid", "guid", "slug"):
                            _v = sample.get(_k)
                            if isinstance(_v, str) and _v.strip():
                                # The write body must carry the identifier too: APIs that key
                                # on a string id (Mongo "_id", UUID, slug) expect it in the
                                # payload, not only in the path. infer_body_from_sample drops
                                # server-managed keys, so re-attach it under the conventional
                                # "id" name the API's own PATCH contract uses.
                                request_body["id"] = _v
                                break
                    # Prefer the sample's REAL ownership field over the caller's guess. An
                    # LLM typically passes param_name="id", but the record's actual ownership
                    # field may be "BasketId"/"UserId". Using the guess injected a bogus "id"
                    # key and left the true ownership field pointing at the ACTOR's value, so
                    # the cross-user write never happened.
                    owners = ownership_keys(sample)
                    if owners:
                        owner_field = owners[0]
                    else:
                        # Never treat the record's own identifier ("id"/"_id") as an ownership
                        # field: overwriting it with a numeric guess destroys the string id we
                        # just recovered and the write targets nothing ("modified: 0").
                        _guess = param_name or guess_object_id_key(request_body)
                        owner_field = None if str(_guess).lower() in ("id", "_id") else _guess
                    if owner_field:
                        # Prefer the actor's OWN value for this field from the login identity
                        # map (matched case-insensitively, e.g. "BasketId" <-> "bid"), so the
                        # HPP fallback can reuse it as the validating first occurrence. Fall
                        # back to the sampled value when the identity doesn't expose it.
                        self._last_own_value = self._own_value_for(owner_field, acting_user) \
                            or request_body.get(owner_field)
                        # Target the VICTIM's value for this field when the victim's own
                        # login identity exposes one (e.g. their basket id). The agent often
                        # passes a user id here, but an ownership field like BasketId expects
                        # a basket id — using the victim's identity value is both correct and
                        # generic, and it is what makes the cross-user write meaningful.
                        victim_val = self._own_value_for(owner_field, target_owner)
                        request_body[owner_field] = victim_val if victim_val is not None else object_id
                else:
                    target_param = param_name or "id"
                    request_body = {target_param: object_id}

            if response is None:
                response = self.client.request(req_method, url_path, json=request_body, headers=headers)

                # Encoding negotiation: a form-style backend (PHP $_POST, classic ASP
                # Request.Form) IGNORES a JSON body. It then typically falls back to a
                # DEFAULT record and answers 200 with a harmless placeholder — so neither
                # "empty body" nor "not found" triggers, yet the real cross-user read never
                # happened. Therefore ALWAYS replay the same fields as
                # application/x-www-form-urlencoded and keep whichever response actually
                # exposes private data (else the first usable one).
                if isinstance(request_body, dict) and request_body:
                    try:
                        from core.analyzer import SemanticResponseAnalyzer as _SRA3
                        _json_sensitive = _SRA3._exposes_private_data(response.text)
                    except Exception:
                        _json_sensitive = False
                    if not _json_sensitive:
                        try:
                            form_headers = dict(headers)
                            form_headers.pop("Content-Type", None)
                            form_resp = self.client.request(
                                req_method, url_path, data=request_body, headers=form_headers
                            )
                            try:
                                from core.analyzer import SemanticResponseAnalyzer as _SRA4
                                _form_sensitive = _SRA4._exposes_private_data(form_resp.text)
                            except Exception:
                                _form_sensitive = False
                            if _form_sensitive or not (response.text or "").strip() \
                                    or self._is_not_found(response):
                                if (form_resp.text or "").strip():
                                    response = form_resp
                        except Exception:
                            pass

                # CAPTCHA-gated write: the rejection is about a challenge, not about
                # authorization. Fetch a challenge and replay — otherwise the underlying
                # mass-assignment flaw never gets exercised and shows up as a false negative.
                try:
                    body_low = (response.text or "")[:400].lower()
                except Exception:
                    body_low = ""
                if (response.status_code in (400, 401, 403, 500)
                        and "captcha" in body_low
                        and isinstance(request_body, dict)):
                    solved = self._solve_captcha(acting_user, request_body, url_path)
                    if solved is not None:
                        try:
                            cap_resp = self.client.request(
                                req_method, url_path, json=solved, headers=headers)
                            if cap_resp.status_code in (200, 201):
                                response = cap_resp
                                request_body = solved
                        except Exception:
                            pass

                # Ownership field was silently OVERWRITTEN by the server (we sent the
                # victim's id, the response echoes a different one). That means the write
                # succeeded but our cross-user intent was normalised away — typically a
                # CAPTCHA-gated route that ignores the body until the challenge is solved.
                # Retry once with a solved challenge so the real value is honoured.
                from core.body_synth import ownership_keys as _own_keys_pre
                _owner_pre = param_name or (isinstance(request_body, dict)
                                            and (_own_keys_pre(request_body) or [None])[0])
                if (response.status_code in (200, 201)
                        and isinstance(request_body, dict) and _owner_pre
                        and str(object_id) in str(request_body.get(_owner_pre, ""))
                        and str(object_id) not in (response.text or "")):
                    solved = self._solve_captcha(acting_user, request_body, url_path)
                    if solved is not None:
                        try:
                            cap_resp = self.client.request(
                                req_method, url_path, json=solved, headers=headers)
                            if (cap_resp.status_code in (200, 201)
                                    and str(object_id) in (cap_resp.text or "")):
                                response = cap_resp
                                request_body = solved
                                # The write landed with the VICTIM's id preserved in the
                                # response: a forged record. Mark it so the later object-id
                                # sweep cannot overwrite this evidence with a normalised one.
                                self._last_hpp_used = True
                        except Exception:
                            pass

                # HPP fallback (multi-step reasoning): a rejected write that names the
                # ownership field (e.g. 401 "Invalid BasketId") only proves the naive attempt
                # failed. Retry with a DUPLICATED key — own value first (passes validation),
                # victim value last (takes effect). Generic; the trigger is the rejection.
                from core.body_synth import ownership_keys as _own_keys, hpp_json
                # Prefer a REAL ownership field present in the body over the caller's guess.
                # An LLM often passes param_name="id" (a generic guess), while the body's
                # actual ownership field is "BasketId"/"UserId". Trusting the guess duplicated
                # a field the server ignores, so the bypass never fired.
                _body_owners = _own_keys(request_body) if isinstance(request_body, dict) else []
                if _body_owners:
                    owner_field = _body_owners[0]
                else:
                    if param_name and isinstance(request_body, dict) and param_name not in request_body:
                        param_name = None
                    owner_field = param_name or (request_body and (_own_keys(request_body) or [None])[0])
                # Resolve the actor's OWN value for the ownership field from the login
                # identity even when the caller supplied an explicit payload. Previously
                # this was only populated on the read-before-write branch, so an agent that
                # passed a body directly left own_value=None and the HPP fallback (own value
                # first to pass validation, victim value last to take effect) never ran —
                # a mass-assignment flaw then looked like a plain 401 rejection.
                own_value = getattr(self, "_last_own_value", None)
                if own_value is None and owner_field:
                    own_value = self._own_value_for(owner_field, acting_user)
                if own_value is None and isinstance(request_body, dict) and owner_field:
                    own_value = request_body.get(owner_field)

                # Compare against the value that will actually be sent for this field, not
                # the caller's raw object_id (which may be a user id while the field expects
                # a basket/order id). If they are equal there is nothing to bypass.
                _victim_candidate = (request_body.get(owner_field, object_id)
                                     if isinstance(request_body, dict) and owner_field else object_id)
                if (response.status_code in (400, 401, 403, 500)
                        and owner_field and own_value is not None
                        and str(own_value) != str(_victim_candidate)):

                    def _hpp_body(fk_overrides: Dict[str, Any]) -> str:
                        base = {k: v for k, v in request_body.items() if k != owner_field}
                        base.update(fk_overrides)
                        # The "victim" value for THIS field is the one actually in the body
                        # (already resolved from the victim's identity when available), not
                        # the caller's raw object_id — which may be a user id while the field
                        # expects a basket/order id. Duplicating the wrong value would just
                        # repeat the actor's own id and the bypass would be a no-op.
                        victim_value = request_body.get(owner_field, object_id)
                        return hpp_json(base, owner_field, own_value, victim_value)

                    # First try the body as-is. If the server still errors (e.g. HTTP 500
                    # "item already in basket"), the OTHER foreign keys may collide — so
                    # enumerate a small range of candidate object ids for the first
                    # non-ownership foreign-key field (classic object-id enumeration,
                    # generic; no field name hardcoded).
                    candidates: List[Dict[str, Any]] = [{}]
                    # Enumerate candidate ids for ANY other id-like field in the body (e.g.
                    # a product/reference id that may already exist in the target basket).
                    # Generic heuristic: the key contains "id". No name hardcoded.
                    fk_field = next(
                        (k for k in request_body
                         if k != owner_field and "id" in k.lower()), None)
                    if fk_field is not None:
                        candidates += [{fk_field: v} for v in range(1, 21)]

                    for overrides in candidates:
                        hpp_resp = self.client.request(
                            req_method, url_path, content=_hpp_body(overrides), headers=headers)
                        if hpp_resp.status_code in (200, 201):
                            response = hpp_resp
                            self._last_hpp_used = True
                            break
                        # A rejection that names the ownership field again = real control;
                        # keep trying other FK candidates only while the error is not about it.
                        if self._rejection_names_field(hpp_resp, owner_field):
                            break

        # --- Generic object-id discovery when the guess is stale (a human pentester looks
        # up a REAL id first). A 404 means "no such object" — NOT "access denied". The agent
        # may guess an id that no longer exists (e.g. deleted by a previous probe). Rather
        # than blindly counting 1..N, READ the collection once to learn a live id, then
        # re-issue the SAME cross-user request against it. Falls back to a small numeric
        # sweep only if the collection read yields nothing. Target-agnostic: no route or
        # field name is hardcoded.
        # NOTE: gate on _is_not_found(), not on a literal 404 — server-rendered apps often
        # answer 200 with an error body ("User not found"), and gating on 404 alone would
        # skip enumeration entirely for those stacks.
        #
        # ALSO enumerate when the current hit is a valid-but-UNINTERESTING record: a
        # form-style backend that ignored our payload typically falls back to a default row
        # and answers 200 with harmless placeholder data. That response is neither "not
        # found" nor a finding, yet the cross-user read never actually happened — so we must
        # keep sweeping for a record that genuinely exposes private data.
        _need_enum = self._is_not_found(response)
        # A successful HPP write IS the finding: the duplicated key proved the ownership
        # check could be bypassed. Do not let the object-id sweep below overwrite that
        # success with a later (less meaningful) response.
        if not getattr(self, "_last_hpp_used", False):
            if not _need_enum:
                try:
                    from core.analyzer import SemanticResponseAnalyzer as _SRA0
                    _need_enum = not _SRA0._exposes_private_data(response.text)
                except Exception:
                    _need_enum = False
        else:
            # Only a SUCCESSFUL HPP write supersedes the sweep. If the duplicated-key
            # attempt itself failed, the sweep is still needed to find a live object id —
            # otherwise a DELETE/PATCH route that only works on a real id becomes a false
            # negative.
            _need_enum = response.status_code not in (200, 201)
        if _need_enum:
            def _swap_id(body: Optional[Dict[str, Any]], cand: Any) -> Optional[Dict[str, Any]]:
                if body is None:
                    return None
                return {k: (cand if str(v) == str(object_id) else v) for k, v in body.items()}

            # 1) Preferred: discover a live id from the resource itself (read-before-attack).
            #
            # SAFETY: only NUMERIC ids may be used as URL candidates. A record's opaque
            # identifier (Mongo "_id" like "zuj3wMopNp4jz6jSH", UUID, slug) concatenated
            # into a path segment is evaluated server-side by some stacks (Juice Shop builds
            # `$where: 'this.product == ' + id`), which throws a ReferenceError and KILLS
            # the target — aborting the whole audit (observed twice). Opaque ids are still
            # exercised safely in the request BODY by the read-before-write branch above.
            live_ids: List[Any] = []
            try:
                sample = self._read_sample(path_template, acting_user)
                if isinstance(sample, dict):
                    for k, v in sample.items():
                        if "id" in str(k).lower() and not isinstance(v, (dict, list)):
                            if isinstance(v, (int, float)) or str(v).isdigit():
                                live_ids.append(v)
                            break
            except Exception:
                pass
            # 2) Fallback: a bounded numeric sweep. Real ids are frequently sparse
            # (auto-increment gaps, seeded rows beyond the first few), so after a dense low
            # range we add STRUCTURAL round-number checkpoints derived purely from the sweep
            # bound (decade/century/thousand boundaries) — NOT target-specific magic values.
            #
            # IMPORTANT (anti-contekan): no lab-specific id is listed here. Earlier revisions
            # seeded values like 42/1337 that happened to match a particular practice lab;
            # those are removed because they leak target knowledge into the engine. The sweep
            # is now generated from `MAX_ID_ENUM` alone, so it is identical for every target.
            #
            # BUDGET: the sweep must stay SMALL. Every candidate costs several HTTP calls,
            # and a long sweep on one endpoint starves the rest of the worklist — observed
            # as 22 probes on a single route while 130 endpoints went untested. Stop as soon
            # as a sensitive record is found (see below), and cap the range tightly.
            checkpoints = [self.MAX_ID_ENUM * m for m in (5, 50, 500)]  # e.g. 100, 1000, 10000
            sweep = list(range(1, self.MAX_ID_ENUM + 1)) + checkpoints
            candidates = live_ids + [c for c in sweep
                                     if str(c) not in {str(x) for x in live_ids}]
            candidates = candidates[: self.MAX_ID_ENUM + len(checkpoints)]
            self._last_enum_candidates = list(candidates)

            best_hit = None   # (response, path, id, body) with the most sensitive payload
            for cand in candidates:
                if str(cand) == str(object_id):
                    continue
                # For a non-GET request that carries the identifier in the BODY, keep the
                # path clean. Materialising "?param=id" would put the id in the query
                # string, which form-style backends ignore — the request would then answer
                # its "no id" page and the flaw stays invisible.
                if req_method != "GET" and param_name:
                    cand_path = path_template  # placeholder disanitasi di _RetryingHTTPClient
                else:
                    cand_path = self._materialize_path(path_template, cand, param_name)
                cand_body = _swap_id(request_body, cand)
                # For a mutating verb the identifier may live in the BODY rather than the
                # path/query (form-style PHP endpoints read $_POST). If we only ever put it
                # in the query string, such an endpoint answers its "no id" page and the
                # flaw stays invisible. Try a body-form request too and keep whichever
                # actually returns a record.
                #
                # Encoding matters as much as location: a PHP endpoint reading $_POST
                # ignores a JSON body, so the SAME field must also be offered as
                # application/x-www-form-urlencoded.
                body_attempts = [("json", cand_body)]
                if req_method != "GET" and param_name:
                    body_attempts.append(("json", {param_name: cand}))
                    body_attempts.append(("form", {param_name: cand}))
                found_this = False
                for enc, attempt_body in body_attempts:
                    try:
                        if req_method == "GET":
                            r2 = self.client.get(cand_path, headers=headers)
                        elif enc == "form":
                            # CRITICAL: strip the JSON Content-Type. Sending a form body
                            # while still advertising application/json makes PHP leave
                            # $_POST empty, so the handler answers its default page and a
                            # real flaw looks absent.
                            form_headers = dict(headers)
                            form_headers.pop("Content-Type", None)
                            form_headers.pop("content-type", None)
                            r2 = self.client.request(req_method, cand_path, data=attempt_body, headers=form_headers)
                        else:
                            r2 = self.client.request(req_method, cand_path, json=attempt_body, headers=headers)
                    except Exception:
                        continue
                    if not self._is_not_found(r2):
                        # A hit, but not necessarily the INTERESTING one: the first valid
                        # row is often a harmless placeholder (e.g. the actor's own default
                        # record). Keep sweeping and prefer a payload that actually exposes
                        # private data; that is the finding worth reporting.
                        try:
                            from core.analyzer import SemanticResponseAnalyzer as _SRA
                            sensitive = _SRA._exposes_private_data(r2.text)
                        except Exception:
                            sensitive = False
                        if best_hit is None or sensitive:
                            best_hit = (r2, cand_path, cand, attempt_body)
                        found_this = True
                        if sensitive:
                            break
                if found_this and best_hit is not None:
                    # Stop as soon as we hold a genuinely sensitive record; otherwise keep
                    # sweeping so a later (admin/privileged) row can still be discovered.
                    try:
                        from core.analyzer import SemanticResponseAnalyzer as _SRA2
                        if _SRA2._exposes_private_data(best_hit[0].text):
                            break
                    except Exception:
                        break

            if best_hit is not None:
                response, url_path, object_id, request_body = best_hit
                self._enum_hit_id = object_id   # which swept id actually exposed data

        # Validate that the response is actual data and not an SPA HTML router fallback
        # (HTTP 200 on index.html). IMPORTANT: not every HTML response is a fallback —
        # server-rendered apps (PHP/ASP/JSP) return HTML that EMBEDS the real record, e.g.
        # `<div class="user-data">{ "id":42, "api_key":"..." }</div>`. Treating all HTML as
        # a fallback silently discards genuine findings. So: HTML counts as a fallback only
        # when it does NOT carry private-data indicators.
        content_type = response.headers.get("content-type", "").lower()
        looks_html = (
            "text/html" in content_type or
            response.text.strip().startswith("<!doctype") or
            response.text.strip().startswith("<!DOCTYPE") or
            "<html" in response.text[:200].lower()
        )
        html_carries_data = False
        if looks_html:
            try:
                from core.analyzer import SemanticResponseAnalyzer as _SRA
                html_carries_data = _SRA._exposes_private_data(response.text)
            except Exception:
                html_carries_data = False
        is_html_fallback = looks_html and not html_carries_data

        is_vuln = (response.status_code in [200, 201]) and not is_html_fallback
        evidence = ""
        no_effect = False

        # Anti-false-positive (state mutation): some APIs answer 2xx to a WRITE even when
        # NOTHING was changed (e.g. a review PATCH with an id that matches no record returns
        # {"modified":0}). A 2xx alone is not proof the cross-user boundary was crossed.
        # Generic: if the response carries a count of affected rows, require it to be > 0.
        # No field name or route is hardcoded beyond the common mutation-result vocabulary.
        if is_vuln and req_method != "GET":
            try:
                payload = response.json()
            except Exception:
                payload = None
            if isinstance(payload, dict):
                for key in ("modified", "updated", "deleted", "changed", "affected"):
                    val = payload.get(key)
                    if isinstance(val, int):
                        if val == 0:
                            is_vuln = False
                            no_effect = True
                        break

        # Anti-false-positive: a 2xx on a genuinely PUBLIC resource is NOT an ownership
        # violation — there is no owner boundary to cross. BUT: "reachable anonymously"
        # is not the same as "safe". If the anonymous response exposes PRIVATE user data
        # (an account record, SSN, balance, messages...), then missing authentication is a
        # MORE severe flaw (unauthenticated data exposure), not an exemption.
        #
        # So the check must be two-part:
        #   1. anonymous access succeeds, AND
        #   2. the anonymous body carries NO private-data indicators
        # Only then is the resource public-by-design and the finding suppressed.
        #
        # CRITICAL EXCEPTION — HONOURED FOREIGN OWNERSHIP: an endpoint may accept anonymous
        # WRITES (e.g. a public feedback form) while STILL enforcing an owner boundary on the
        # ownership field. Sending a foreign UserId and getting it echoed back means the
        # server accepted a record attributed to ANOTHER user: that IS a BOLA/mass-assignment
        # violation, and it is strictly worse when unauthenticated. The anonymous-baseline
        # test must therefore be skipped whenever the server demonstrably honoured the
        # foreign ownership value we supplied.
        public_by_design = False
        foreign_ownership_honoured = False
        # Captured for the read-back check below: the first ownership field that carried a
        # value we sent, its value, and the actor's own value for the same field.
        _rb_owner = _rb_sent = _rb_own = None
        if is_vuln and req_method != "GET" and isinstance(request_body, dict):
            try:
                from core.body_synth import ownership_keys as _own_keys_chk
                _owners_chk = _own_keys_chk(request_body)
            except Exception:
                _owners_chk = []
            for _of in _owners_chk:
                _sent = request_body.get(_of)
                if _sent is None:
                    continue
                # The actor's own value for this field (from login identity, else the id
                # we were told belongs to us).
                _own = self._own_value_for(_of, acting_user)
                if _rb_owner is None:
                    _rb_owner, _rb_sent, _rb_own = _of, _sent, _own
                # Honoured = the response echoes the value WE SENT for this ownership field,
                # and that value is not the actor's own.
                if str(_sent) in (response.text or "") and str(_sent) != str(_own):
                    foreign_ownership_honoured = True
                    break

        # --- Read-back verification (audit 2026-12: close the gap where a write's OWN
        # response echoes request data without it being persisted, or a victim id matches
        # the response by coincidence — the exact ambiguity that made GT-04 and the
        # deluxe-membership/data-export false positives indistinguishable at the response
        # level). Independently re-GET the SAME object and check whose value actually
        # stuck.
        #
        # Scoped conservatively to avoid the recall risk flagged in prior analysis: only
        # when the object id was materialized into the URL PATH (DELETE/PUT/PATCH on
        # "/resource/{id}") is there a route we can safely re-GET without guessing a
        # target-specific resource shape. When the id lives only in the body (e.g. PATCH
        # /rest/products/reviews) or the verb is a POST create (server assigns the new id),
        # NO safe generic re-read route exists — the verdict is left UNCHANGED (never
        # downgraded for lack of evidence) and the gap is recorded honestly rather than
        # silently assumed closed.
        self._readback_note = "not_applicable"
        if is_vuln and req_method != "GET" and _object_in_path:
            try:
                _rb_resp = self.client.get(url_path, headers=self.session_manager.get_auth_header(acting_user))
            except Exception:
                _rb_resp = None
            if _rb_resp is None:
                self._readback_note = "readback_error"
            elif req_method == "DELETE":
                if self._is_not_found(_rb_resp):
                    self._readback_note = "confirmed_deleted"
                elif _rb_resp.status_code in (200, 201):
                    is_vuln = False
                    self._readback_note = "disconfirmed_still_present"
                else:
                    self._readback_note = "inconclusive"
            elif _rb_resp.status_code in (200, 201) and not self._is_not_found(_rb_resp):
                _rb_text = _rb_resp.text or ""
                if _rb_owner and _rb_sent is not None:
                    if str(_rb_sent) in _rb_text and str(_rb_sent) != str(_rb_own):
                        self._readback_note = "confirmed_foreign_value_persisted"
                    elif _rb_own is not None and str(_rb_own) in _rb_text and str(_rb_sent) not in _rb_text:
                        is_vuln = False
                        self._readback_note = "disconfirmed_reverted_to_own_value"
                    else:
                        self._readback_note = "inconclusive_no_owner_signal"
                else:
                    self._readback_note = "inconclusive_no_owner_field"
            else:
                self._readback_note = "inconclusive_unreadable"

        if is_vuln and not foreign_ownership_honoured:
            try:
                if req_method == "GET":
                    anon = self.client.get(url_path, headers={})
                else:
                    anon = self.client.request(req_method, url_path, json=request_body, headers={})
                anon_ct = anon.headers.get("content-type", "").lower()
                anon_html = ("text/html" in anon_ct
                             or anon.text.strip().startswith("<!doctype")
                             or "<html" in anon.text[:200].lower())
                anon_ok = anon.status_code in (200, 201) and not anon_html
                if anon_ok:
                    # Does the anonymous payload expose private user data?
                    try:
                        from core.analyzer import SemanticResponseAnalyzer as _SRA
                        anon_exposes_private = _SRA._exposes_private_data(anon.text)
                    except Exception:
                        anon_exposes_private = False
                    # Public-by-design only when it discloses NOTHING private.
                    public_by_design = not anon_exposes_private
            except Exception:
                public_by_design = False

        _readback_note = getattr(self, "_readback_note", "not_applicable")
        if no_effect:
            evidence = (
                f"SECURE: {req_method} {url_path} returned HTTP {response.status_code} but the "
                f"server reported no record was affected — the targeted object does not exist "
                f"or is not writable by this user."
            )
        elif _readback_note == "disconfirmed_still_present":
            evidence = (
                f"SECURE: {req_method} {url_path} answered HTTP {response.status_code}, but an "
                f"independent read-back of the same object shows it STILL EXISTS — the delete "
                f"did not actually persist (response alone was not proof)."
            )
        elif _readback_note == "disconfirmed_reverted_to_own_value":
            evidence = (
                f"SECURE: {req_method} {url_path} echoed the injected value, but an independent "
                f"read-back of the same object shows it reverted to the ACTOR's own value "
                f"('{_rb_own}') — the cross-user mutation did not actually persist."
            )
        elif public_by_design:
            is_vuln = False
            evidence = (
                f"SECURE: '{url_path}' is publicly reachable WITHOUT authentication "
                f"(HTTP {response.status_code} both authenticated and anonymous) — no ownership "
                f"boundary exists, so a 2xx is not an IDOR."
            )
        elif is_vuln:
            _enum_id = getattr(self, "_enum_hit_id", None)
            _enum_note = ""
            if _enum_id is not None and str(_enum_id) == str(object_id):
                _cands = getattr(self, "_last_enum_candidates", [])
                _rng = f" (found by enumerating object ids {_cands[:1]}..{_cands[-1:]})" if _cands else " (found by object-id enumeration)"
                _enum_note = f" Object id {object_id} was discovered via enumeration{_rng}."
            _rb_confirm_note = ""
            if _readback_note == "confirmed_deleted":
                _rb_confirm_note = " Read-back confirms the object no longer exists."
            elif _readback_note == "confirmed_foreign_value_persisted":
                _rb_confirm_note = " Read-back confirms the foreign value persisted (not just echoed)."
            elif _readback_note in ("not_applicable", "inconclusive_no_owner_field"):
                _rb_confirm_note = " (Not independently read-back verified — object id lives in the body, not the URL.)"
            evidence = (
                f"IDOR DETECTED: User '{acting_user}' successfully executed {req_method} on '{url_path}' "
                f"targeting '{target_owner}' (Object ID: {object_id}) with status HTTP {response.status_code}."
                f"{_enum_note}{_rb_confirm_note}"
            )
        elif is_html_fallback and response.status_code in [200, 201]:
            evidence = (
                f"SECURE: HTTP {response.status_code} returned frontend HTML SPA fallback, not actual data endpoint."
            )
        else:
            evidence = (
                f"SECURE: Access denied with HTTP status {response.status_code}."
            )

        # Observability (tak memengaruhi vonis): rangkum jalur write-recovery agar bisa
        # didiagnosis kenapa sebuah WRITE gagal/terlewat (BasketItems-500, reviews-no-record).
        try:
            _cands = getattr(self, "_last_enum_candidates", []) or []
            _lim = 400 if response.status_code >= 500 else 200
            _body_snip = (response.text or "")[:_lim].replace("\n", " ")
            if _state_before is not None:
                self._recovery_trace.append(
                    f"state_before: {_state_before} | state_after: "
                    f"{self._state_snapshot(path_template, target_owner, object_id)}")
            self._recovery_trace.append(
                f"{req_method} final_status={response.status_code} is_vuln={is_vuln} "
                f"no_effect={no_effect} hpp_used={getattr(self, '_last_hpp_used', False)} "
                f"enum_ran={len(_cands) > 0} enum_candidates={len(_cands)} "
                f"enum_hit_id={getattr(self, '_enum_hit_id', None)} "
                f"readback={getattr(self, '_readback_note', 'not_applicable')} body_snip={_body_snip!r}"
            )
        except Exception:
            pass

        return TestExecutionResult(
            scenario="Horizontal IDOR Access Test",
            target_url=f"{config.base_url}{url_path}",
            method=req_method,
            acting_user=acting_user,
            target_object_owner=target_owner,
            request_headers=dict(headers),
            request_body=request_body,
            response_status_code=response.status_code,
            response_headers=dict(response.headers),
            response_body=self._evidence_body(response.text),
            is_vulnerable=is_vuln,
            evidence=evidence,
            is_html_fallback=is_html_fallback,
            recovery_trace=list(getattr(self, "_recovery_trace", [])),
        )

    # Kosakata permukaan admin/manajemen (generik, bukan rute spesifik target).
    _ADMIN_SURFACE_HINTS = (
        "admin", "manage", "management", "superuser", "root", "internal",
        "backoffice", "back-office", "console", "super",
    )

    def _vertical_priv_evidence(self, response, low_priv_user: str, endpoint_path: str) -> bool:
        """True HANYA bila 2xx si low-priv benar menyentuh permukaan PRIVILEGED.

        Dua sinyal generik (target-agnostik), bukan sekadar "user dapat 200":
        1. Rute ber-nama admin/manajemen.
        2. Respons memuat identitas (email) selain milik aktor -> data lintas-user/admin
           (mis. GET /api/Users membocorkan daftar semua user). Respons yang hanya memuat
           data aktor sendiri (dompet/kartu/profil sendiri) TIDAK memenuhi -> bukan escalation.
        """
        import re
        if any(h in endpoint_path.lower() for h in self._ADMIN_SURFACE_HINTS):
            return True
        try:
            body = (response.text or "").lower()
        except Exception:
            return False
        emails = set(re.findall(r"[\w.+-]+@[\w-]+\.[\w.-]+", body))
        if not emails:
            return False
        own = set()
        try:
            sess = self.session_manager.sessions.get(low_priv_user)
            if sess is not None:
                if getattr(sess, "email", None):
                    own.add(str(sess.email).lower())
                for v in (getattr(sess, "identity", {}) or {}).values():
                    if isinstance(v, str) and "@" in v:
                        own.add(v.lower())
        except Exception:
            pass
        # Ada email selain milik aktor -> data identitas lain terpapar -> escalation sejati.
        return bool(emails - own)

    def test_vertical_privilege_escalation(
        self,
        endpoint_path: str,
        low_priv_user: str,
        method: str = "GET",
        payload: Optional[Dict[str, Any]] = None
    ) -> TestExecutionResult:
        """
        Scenario 2: Vertical Access Control Test.
        low_priv_user attempts to call an endpoint meant exclusively for Administrator.

        A 2xx response alone is NOT proof of privilege escalation: publicly reachable
        endpoints (registration, login, feedback submission) legitimately answer 2xx to
        everyone. To avoid false positives we run an ANONYMOUS baseline — the same request
        without any credentials. If an unauthenticated caller also succeeds, there is no
        privilege boundary to escalate, so the finding is suppressed (target-agnostic rule).
        """
        req_method = method.upper()
        headers = self.session_manager.get_auth_header(low_priv_user)
        if payload is not None:
            headers["Content-Type"] = "application/json"

        # Never send a raw "{id}" placeholder — materialize it (a literal placeholder can
        # crash targets that evaluate the path).
        url_path = self._materialize_path(endpoint_path, 1)
        response = self.client.request(req_method, url_path, json=payload, headers=headers)

        def _is_html(r) -> bool:
            ct = r.headers.get("content-type", "").lower()
            return (
                "text/html" in ct
                or r.text.strip().startswith("<!doctype")
                or r.text.strip().startswith("<!DOCTYPE")
                or "<html" in r.text[:200].lower()
            )

        def _html_is_fallback(r) -> bool:
            """HTML that does NOT embed real record data (an SPA router fallback)."""
            if not _is_html(r):
                return False
            try:
                from core.analyzer import SemanticResponseAnalyzer as _SRA
                return not _SRA._exposes_private_data(r.text)
            except Exception:
                return True

        is_html_fallback = _html_is_fallback(response)
        authorized_2xx = response.status_code in (200, 201) and not is_html_fallback

        # --- Anonymous baseline: is this endpoint actually auth-gated? ---
        # Only an explicit authorization rejection (401/403) proves the endpoint is protected.
        # A public/validated endpoint answers 2xx (public) or 4xx like 400/409/422 (reached the
        # business logic without auth) — neither is an authorization denial. This also neutralises
        # a state artifact: replaying the SAME mutating payload anonymously can yield 400
        # "already exists", which is NOT an access-control difference.
        AUTH_DENIED = (401, 403)
        anon_headers = {"Content-Type": "application/json"} if payload is not None else {}
        try:
            anon_response = self.client.request(req_method, url_path, json=payload, headers=anon_headers)
            anon_denied = anon_response.status_code in AUTH_DENIED
        except Exception:
            anon_denied = False

        # Escalation requires that the LOW-PRIV user succeeds where an ANONYMOUS caller is
        # explicitly denied by authorization.
        #
        # ANTI-FALSE-POSITIVE (akar FP yang ditemukan audit 2026-12-07): "anon ditolak +
        # user dapat 200" SAJA hanyalah AUTENTIKASI biasa — setiap endpoint login-only milik
        # user cocok (dompet sendiri, kartu sendiri, profil sendiri). Itu BUKAN privilege
        # escalation. Escalation sejati menuntut bukti bahwa 2xx si low-priv menyentuh
        # PERMUKAAN PRIVILEGED: rute ber-nama admin, ATAU respons memuat data identitas LAIN
        # (daftar admin / rekaman lintas-user), bukan sekadar data milik aktor sendiri.
        priv_evidence = self._vertical_priv_evidence(response, low_priv_user, endpoint_path)
        is_vuln = authorized_2xx and anon_denied and priv_evidence

        # NEW: unauthenticated access to an ADMIN-class function is itself a vertical flaw.
        # Previously this branch reported "SECURE: no authorization boundary exists" whenever
        # anonymous also got 2xx — which silently exonerated endpoints whose whole purpose is
        # privileged (e.g. /admin/..., /superSecretAdminStuff.php) yet answer anyone.
        # A missing boundary on a privileged surface is the most severe BFLA, not an exemption.
        unauthenticated_admin_exposure = False
        if authorized_2xx and not anon_denied:
            try:
                anon_2xx = anon_response.status_code in (200, 201)
            except Exception:
                anon_2xx = False
            if anon_2xx:
                try:
                    from core.analyzer import SemanticResponseAnalyzer as _SRA
                    anon_private = _SRA._exposes_private_data(anon_response.text)
                except Exception:
                    anon_private = False
                # "Privileged surface" = the route name marks it as admin/management, OR the
                # payload returns data that is clearly not meant for anonymous eyes.
                admin_surface = any(h in endpoint_path.lower() for h in (
                    "admin", "manage", "management", "superuser", "root", "internal",
                    "backoffice", "back-office", "console", "super",
                ))
                # A response that says the privileged action SUCCEEDED is also proof.
                try:
                    body_low = anon_response.text.lower()
                except Exception:
                    body_low = ""
                action_succeeded = any(k in body_low for k in (
                    "success", "congrat", "admin things", "done", "granted", "welcome, admin",
                ))
                unauthenticated_admin_exposure = (admin_surface and (anon_private or action_succeeded))

        if unauthenticated_admin_exposure:
            is_vuln = True
            evidence = (
                f"BROKEN FUNCTION LEVEL AUTHORIZATION: privileged endpoint '{endpoint_path}' "
                f"is reachable WITHOUT any authentication (anonymous got HTTP "
                f"{anon_response.status_code}). No privilege boundary is enforced at all."
            )
        elif is_vuln:
            evidence = (
                f"PRIVILEGE ESCALATION: User '{low_priv_user}' accessed privileged endpoint '{endpoint_path}' "
                f"with HTTP {response.status_code} (anonymous denied HTTP {anon_response.status_code}), and the "
                f"response reveals privileged/cross-user data — not just the actor's own record."
            )
        elif authorized_2xx and anon_denied:
            # Anon ditolak, user diizinkan, TAPI tak ada data privileged/lintas-user:
            # ini endpoint USER terautentikasi biasa (dompet/kartu/profil sendiri) — bukan escalation.
            evidence = (
                f"SECURE: '{endpoint_path}' adalah endpoint USER terautentikasi "
                f"(anonim ditolak HTTP {anon_response.status_code}, user HTTP {response.status_code}) "
                f"namun tidak memaparkan data privileged/lintas-user — ini autentikasi, bukan escalation."
            )
        elif authorized_2xx:
            evidence = (
                f"SECURE: '{endpoint_path}' is reachable WITHOUT an authorization boundary "
                f"(anonymous got HTTP {anon_response.status_code}); no privilege boundary exists, so no escalation."
            )
        elif is_html_fallback and response.status_code in (200, 201):
            evidence = f"SECURE: HTTP {response.status_code} returned frontend HTML SPA fallback."
        else:
            evidence = f"SECURE: Access blocked with HTTP {response.status_code}."

        return TestExecutionResult(
            scenario="Vertical Privilege Escalation Test",
            target_url=f"{config.base_url}{endpoint_path}",
            method=req_method,
            acting_user=low_priv_user,
            target_object_owner="admin",
            request_headers=dict(headers),
            request_body=payload,
            response_status_code=response.status_code,
            response_headers=dict(response.headers),
            response_body=self._evidence_body(response.text),
            is_vulnerable=is_vuln,
            evidence=evidence,
            is_html_fallback=is_html_fallback
        )

    def test_unauthenticated_access(
        self,
        endpoint_path: str,
        method: str = "GET",
        payload: Optional[Dict[str, Any]] = None
    ) -> TestExecutionResult:
        """
        Scenario 3: Unauthenticated Access Test.
        Sends request without any Authorization header or session cookies.
        """
        req_method = method.upper()
        # Materialize any "{id}" placeholder so we never send a literal one.
        url_path = self._materialize_path(endpoint_path, 1)
        response = self.client.request(req_method, url_path, json=payload)

        content_type = response.headers.get("content-type", "").lower()
        is_html_fallback = (
            "text/html" in content_type or
            response.text.strip().startswith("<!doctype") or
            response.text.strip().startswith("<!DOCTYPE") or
            "<html" in response.text[:200].lower()
        )
        is_vuln = (response.status_code in [200, 201]) and not is_html_fallback
        evidence = (
            f"UNAUTHENTICATED BYPASS: Resource '{endpoint_path}' accessible without login (HTTP {response.status_code})."
            if is_vuln
            else (
                f"SECURE: HTTP {response.status_code} returned frontend HTML SPA fallback."
                if is_html_fallback and response.status_code in [200, 201]
                else f"SECURE: Protected with HTTP {response.status_code}."
            )
        )

        return TestExecutionResult(
            scenario="Unauthenticated Access Test",
            target_url=f"{config.base_url}{endpoint_path}",
            method=req_method,
            acting_user="anonymous",
            target_object_owner="any",
            request_headers={},
            request_body=payload,
            response_status_code=response.status_code,
            response_headers=dict(response.headers),
            response_body=self._evidence_body(response.text),
            is_vulnerable=is_vuln,
            evidence=evidence,
            is_html_fallback=is_html_fallback
        )

    def test_parameter_tampering(
        self,
        endpoint_path: str,
        acting_user: str,
        param_name: str,
        tampered_value: Any,
        method: str = "GET",
        payload: Optional[Dict[str, Any]] = None,
        baseline_value: Any = None
    ) -> TestExecutionResult:
        """
        Scenario 4: Parameter Tampering / Mass-Assignment Test.
        An authenticated user sends a request where a protected parameter (e.g. role,
        owner id, price, status) is tampered with a value they should not be allowed to set.
        Vulnerability is flagged when the tampered value is accepted (HTTP 2xx) AND the
        response body echoes the tampered value back (server honored the injected value).
        """
        req_method = method.upper()
        headers = self.session_manager.get_auth_header(acting_user)
        headers["Content-Type"] = "application/json"

        body = dict(payload) if payload else {}

        # Read-before-write: if no base body was supplied, read an existing record of the
        # same resource and infer the target's OWN field schema, so the write is shaped
        # like a legitimate one (avoids 400/500 "missing field" rejections). Generic.
        if req_method != "GET" and not body:
            from core.body_synth import infer_body_from_sample
            sample = self._read_sample(endpoint_path, acting_user)
            if sample is not None:
                body = infer_body_from_sample(sample)

        # Remember the actor's OWN value for this field BEFORE we overwrite it — the HPP
        # fallback needs it as the "validating" first occurrence. Prefer the login identity
        # map (the actor's real claim, e.g. BasketId<->bid), then the sampled body. The
        # sampled body can belong to ANOTHER object, so it must not win for ownership fields.
        own_value = self._own_value_for(param_name, acting_user)
        if own_value is None:
            own_value = body.get(param_name)
        self._last_own_value = own_value
        body[param_name] = tampered_value

        if req_method == "GET":
            sep = "&" if "?" in endpoint_path else "?"
            url_path = self._materialize_path(endpoint_path, 1) + f"{sep}{param_name}={tampered_value}"
            response = self.client.get(url_path, headers=headers)
        else:
            url_path = self._materialize_path(endpoint_path, 1)
            response = self.client.request(req_method, url_path, json=body, headers=headers)

            # HPP fallback (multi-step reasoning): if the server REJECTED the write with a
            # validation error on the very field we tampered (e.g. 400/401 "Invalid
            # <field>"), retry with a DUPLICATED key — own value first (to pass validation)
            # and the tampered value last (to take effect). If the retry still fails on an
            # id-like field (e.g. 500 "already in basket"), enumerate candidate ids for that
            # reference field. Generic; no field or route is hardcoded.
            if (response.status_code in (400, 401, 403, 500)
                    and self._rejection_names_field(response, param_name)
                    and own_value is not None and str(own_value) != str(tampered_value)):
                from core.body_synth import hpp_json
                base = {k: v for k, v in body.items() if k != param_name}
                fk_field = next((k for k in base if "id" in k.lower()), None)
                candidates: List[Dict[str, Any]] = [{}]
                if fk_field is not None:
                    candidates += [{fk_field: v} for v in range(1, 21)]
                for overrides in candidates:
                    hpp_base = dict(base)
                    hpp_base.update(overrides)
                    hpp_resp = self.client.request(
                        req_method, url_path,
                        content=hpp_json(hpp_base, param_name, own_value, tampered_value),
                        headers=headers)
                    if hpp_resp.status_code in (200, 201):
                        response = hpp_resp
                        body = {**hpp_base, param_name: tampered_value, "_hpp": True}
                        self._last_hpp_used = True
                        break
                    if self._rejection_names_field(hpp_resp, param_name):
                        break

        content_type = response.headers.get("content-type", "").lower()
        is_html_fallback = (
            "text/html" in content_type or
            response.text.strip().startswith("<!doctype") or
            response.text.strip().startswith("<!DOCTYPE") or
            "<html" in response.text[:200].lower()
        )

        # Tampering is CONFIRMED only if the server both accepted the request and echoed
        # the tampered value (evidence the injected value was persisted/honored).
        echoed = str(tampered_value) in response.text
        is_vuln = (response.status_code in [200, 201]) and not is_html_fallback and echoed

        if is_vuln:
            evidence = (
                f"PARAMETER TAMPERING: User '{acting_user}' set '{param_name}={tampered_value}' on "
                f"'{url_path}' and the server accepted it (HTTP {response.status_code}) with the tampered value reflected."
            )
        elif is_html_fallback and response.status_code in [200, 201]:
            evidence = f"SECURE: HTTP {response.status_code} returned frontend HTML SPA fallback, not API data."
        elif response.status_code in [200, 201] and not echoed:
            evidence = (
                f"SECURE: HTTP {response.status_code} but tampered value '{tampered_value}' was NOT reflected "
                f"in the response (server ignored/rejected the injected parameter)."
            )
        else:
            evidence = f"SECURE: Tampering rejected with HTTP status {response.status_code}."

        return TestExecutionResult(
            scenario="Parameter Tampering / Mass-Assignment Test",
            target_url=f"{config.base_url}{url_path}",
            method=req_method,
            acting_user=acting_user,
            target_object_owner=param_name,
            request_headers=dict(headers),
            request_body=body if req_method != "GET" else None,
            response_status_code=response.status_code,
            response_headers=dict(response.headers),
            response_body=self._evidence_body(response.text),
            is_vulnerable=is_vuln,
            evidence=evidence,
            is_html_fallback=is_html_fallback
        )

    def test_response_consistency(
        self,
        path_template: str,
        acting_user: str,
        target_owner: str,
        own_object_id: Any,
        other_object_id: Any,
        method: str = "GET",
        param_name: Optional[str] = None
    ) -> TestExecutionResult:
        """
        Scenario 5: Response Consistency Check (differential comparison).
        Compares the response for the acting user's OWN object vs another user's object.
        A response that is byte-identical (same status + same body shape) for both requests
        indicates the server applies no per-owner filtering -> strong IDOR signal.
        """
        req_method = method.upper()

        def _fetch(obj_id: Any):
            headers = self.session_manager.get_auth_header(acting_user)
            if "{id}" in path_template:
                url = path_template.replace("{id}", str(obj_id))
            elif param_name:
                sep = "&" if "?" in path_template else "?"
                url = f"{path_template}{sep}{param_name}={obj_id}"
            else:
                url = path_template
            r = self.client.request(req_method, url, headers=headers)
            return url, r

        own_url, own_resp = _fetch(own_object_id)
        other_url, other_resp = _fetch(other_object_id)

        def _is_html(r):
            ct = r.headers.get("content-type", "").lower()
            return "text/html" in ct or "<html" in r.text[:200].lower()

        own_html, other_html = _is_html(own_resp), _is_html(other_resp)

        # Normalize bodies by stripping the differing object id so structural equality can be judged
        def _norm(text: str, oid: Any) -> str:
            return text.replace(str(oid), "<ID>")

        own_norm = _norm(own_resp.text, own_object_id)
        other_norm = _norm(other_resp.text, other_object_id)

        same_status = own_resp.status_code == other_resp.status_code
        identical_body = own_norm == other_norm and len(own_norm.strip()) > 0

        is_vuln = (
            same_status
            and identical_body
            and own_resp.status_code in [200, 201]
            and not own_html
            and not other_html
        )

        if is_vuln:
            evidence = (
                f"RESPONSE CONSISTENCY VIOLATION: User '{acting_user}' received an IDENTICAL response for "
                f"their own object (id={own_object_id}) and another user's object (id={other_object_id}) on "
                f"'{path_template}' — the server applies no per-owner filtering."
            )
        elif own_html or other_html:
            evidence = "SECURE: at least one response was the frontend SPA HTML shell, not API data."
        elif not same_status:
            evidence = f"SECURE: differing status codes ({own_resp.status_code} vs {other_resp.status_code}) indicate access control is applied."
        else:
            evidence = "SECURE: responses differ between own and foreign object (per-owner filtering present)."

        return TestExecutionResult(
            scenario="Response Consistency Check (Differential)",
            target_url=f"{config.base_url}{other_url}",
            method=req_method,
            acting_user=acting_user,
            target_object_owner=target_owner,
            request_headers={},
            request_body=None,
            response_status_code=other_resp.status_code,
            response_headers=dict(other_resp.headers),
            response_body=self._evidence_body(other_resp.text),
            is_vulnerable=is_vuln,
            evidence=evidence,
            is_html_fallback=other_html
        )

    def close(self):
        self.client.close()
