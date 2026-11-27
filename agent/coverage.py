"""
Coverage-closure worklist for the Agentic BAC Tester.

Diagnosis (2026-10-02): discovery finds *every* ground-truth endpoint (10/10), but the
agent only **tests** a fraction of them — and often via paraphrased "near-miss" paths
(wrong case, wrong method, truncated prefix). The bottleneck is therefore NOT discovery
but **ORCHESTRATION**: the agent has no systematic checklist, forgets what it has
covered (the context window keeps only the last 2 turns), and stops early.

This module supplies the missing checklist. It is purely deterministic bookkeeping:

  * seed it with the endpoints the discovery tool actually found;
  * record every endpoint the agent exercises (canonicalising near-misses back to the
    discovered form so the evaluator can match them);
  * expose the still-untested remainder as a prioritised worklist.

The controller injects :meth:`CoverageTracker.briefing` into the prompt each step, so the
agent always sees an up-to-date "what is left to test" list and can close coverage
systematically instead of guessing.

Design constraint (thesis core): **no target-specific routes are hardcoded**. The worklist
is built entirely from the target's own discovered surface. Prioritisation uses only
generic security vocabulary (the same generic hints the system prompt already uses).
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

# Full URL -> path
_ORIGIN_RE = re.compile(r"^https?://[^/]+")
# Path placeholders: {id}, {BasketId}, :id, <id>  ->  {id}
_PLACEHOLDER_RE = re.compile(r"\{[^}/]+\}|<[^/]+>|:[A-Za-z0-9_]+")
# Concrete numeric id segment: /3  ->  /{id}
_NUMERIC_SEG_RE = re.compile(r"/\d+(?=/|$)")


class CoverageTracker:
    """Deterministic checklist of discovered endpoints vs. endpoints actually exercised."""

    # Generic, target-agnostic triage vocabulary (mirrors the system prompt's hints).
    MUTATING_METHODS = {"POST", "PUT", "PATCH", "DELETE"}
    SENSITIVE_HINTS = (
        "admin", "user", "role", "account", "config", "setting", "permission",
        "basket", "order", "cart", "payment", "wallet", "card", "invoice",
        "password", "security", "session", "auth", "token", "key", "secret",
        "profile", "email", "feedback", "private", "internal", "manage", "log",
        "review", "comment", "rating", "message", "post",
    )

    def __init__(self) -> None:
        self._endpoints: List[Dict[str, Any]] = []      # discovered surface (+ method variants)
        self._keys: set = set()                         # normalized keys already seeded
        self._tested_keys: set = set()                  # normalized keys exercised
        self.tested_paths: List[str] = []               # canonical "METHOD /path" for the report

    # ------------------------------------------------------------------ #
    # Normalisation
    # ------------------------------------------------------------------ #
    @staticmethod
    def normalize(method: str, path: str) -> str:
        """
        Canonical comparison key: 'METHOD /normalized/path[?query]'.

        Case-insensitive and placeholder-aware, because the agent frequently paraphrases
        the same route (``/api/users`` vs ``/api/Users``, ``/rest/basket/3`` vs
        ``/rest/basket/{id}``). On Express-style targets those resolve to the same handler,
        so treating them as the same endpoint is the honest reading of "was this tested?".

        QUERY STRING IS PART OF THE IDENTITY. Two requests to the same file with different
        query parameters are DIFFERENT endpoints on many stacks — e.g.
        ``/autorize.php?action=orders`` and ``?action=settings`` are separate operations
        with separate authorization decisions. Dropping the query would collapse them into
        one entry and silently lose real endpoints. Parameter VALUES are still normalised
        (``user_id=102`` -> ``user_id={id}``) so the same logical endpoint matches.
        """
        p = str(path or "").strip()
        p = _ORIGIN_RE.sub("", p)

        # Split path / query so the query can be preserved in the key.
        if "?" in p:
            base, query = p.split("?", 1)
        else:
            base, query = p, ""

        base = _PLACEHOLDER_RE.sub("{id}", base)
        base = _NUMERIC_SEG_RE.sub("/{id}", base)
        if len(base) > 1 and base.endswith("/"):
            base = base.rstrip("/")

        if query:
            # Keep parameter NAMES and stable values; normalise volatile values so that
            # "user_id=102" and "user_id=103" are the same endpoint, while
            # "action=orders" and "action=settings" stay distinct.
            pairs = []
            for kv in query.split("&"):
                if not kv:
                    continue
                if "=" in kv:
                    k, v = kv.split("=", 1)
                    v_norm = "{id}" if re.fullmatch(r"\d+", v.strip() or "") else v
                    pairs.append(f"{k.strip()}={v_norm}")
                else:
                    pairs.append(kv.strip())
            if pairs:
                base = f"{base}?{'&'.join(sorted(pairs))}"

        return f"{str(method or 'GET').upper()} {base.lower()}"

    @classmethod
    def _normalize_combined(cls, combined: str) -> str:
        """Normalize a 'METHOD /path' string (or a bare path)."""
        s = str(combined or "").strip()
        if " " in s:
            method, path = s.split(" ", 1)
            if method.upper() in {"GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"}:
                return cls.normalize(method, path)
        return cls.normalize("GET", s)

    # ------------------------------------------------------------------ #
    # Seeding & recording
    # ------------------------------------------------------------------ #
    def seed_from_discovery(self, endpoints: List[Any]) -> None:
        """Load the discovered endpoint surface (idempotent, de-duplicated).

        Accepts both plain dicts (from the discovery tool's JSON output) and
        ``DiscoveredEndpoint`` pydantic objects (from a direct ``discovery.discover()`` call).

        For each endpoint we also enqueue **generic REST method variants** for
        mutation-candidate routes. Discovery only ever sees the method a probe happened to
        use (usually GET), but BAC/IDOR flaws frequently hide behind POST/PUT on the SAME
        path. Adding these variants is standard REST reasoning, NOT target-specific
        knowledge — no route is hardcoded.
        """
        for ep in endpoints or []:
            if isinstance(ep, dict):
                path = ep.get("path")
                method = ep.get("method", "GET")
                param = ep.get("param") or ep.get("object_parameter")
                category = ep.get("category")
                status_code = ep.get("status_code")
                ep_id = ep.get("id")
            else:  # pydantic model / arbitrary object
                path = getattr(ep, "path", None)
                method = getattr(ep, "method", "GET")
                param = getattr(ep, "object_parameter", None)
                category = getattr(ep, "category", None)
                status_code = getattr(ep, "status_code", None)
                ep_id = getattr(ep, "id", None)
            if not path:
                continue

            self._add(method, path, param, category, status_code, ep_id)
            for variant in self._method_variants(method, path, param):
                self._add(variant, path, param, category, status_code, ep_id, is_variant=True)

    def _add(self, method: str, path: str, param, category, status_code, ep_id, is_variant: bool = False) -> None:
        # Reject JS-template leftovers that discovery could not resolve (e.g.
        # "/x.php?id=${i}"). Such a path is not a real request target: the runner cannot
        # substitute "${i}", so probing it produces garbage and the agent may loop on it.
        if re.search(r"\$\{|\}\s*$", str(path or "")) and "{" in str(path):
            # keep well-formed "{id}" placeholders, drop "${...}" artifacts
            if "${" in str(path):
                return
        key = self.normalize(method, path)
        if key in self._keys:
            return
        self._keys.add(key)
        self._endpoints.append({
            "id": ep_id,
            "method": str(method).upper(),
            "path": path,
            "param": param,
            "category": category,
            "status_code": status_code,
            "variant": is_variant,
        })

    # Public-by-design fragments — never expanded into mutation variants, since a public
    # read has no ownership boundary. Matched on the LAST path segment (the actual
    # resource), so a public collection like "/products" is public, but a sub-resource
    # like "/products/{id}/reviews" (last segment "reviews") is NOT auto-treated as public.
    PUBLIC_HINTS = (
        "login", "logout", "register", "signup", "signin", "search", "public",
        "health", "ping", "captcha", "csrf", "version", "docs", "swagger",
        "openapi", "forgot-password", "reset-password", "verify", "product", "language",
    )

    # Route names that advertise a direct-object / record lookup. Such an endpoint almost
    # always takes an object identifier — sometimes in a POST body or form field that
    # discovery cannot see — so it deserves high triage priority even without a known param.
    OBJECT_HINTS = (
        "idor", "object", "record", "detail", "item", "profile", "account", "user",
        "member", "customer", "order", "invoice", "document", "file", "data", "view",
        "get", "show", "info", "lookup", "byid", "by-id",
    )

    @classmethod
    def _is_public_path(cls, path: str) -> bool:
        """True when the LAST path segment names a public-by-design resource."""
        last = str(path).rstrip("/").split("/")[-1].lower()
        return last in cls.PUBLIC_HINTS or any(h == last for h in cls.PUBLIC_HINTS)

    @classmethod
    def _method_variants(cls, method: str, path: str, param) -> List[str]:
        """
        Generic REST method alternatives for mutation-candidate routes.

        Only expands endpoints that plausibly hide a BAC flaw (they carry an object
        identifier or a sensitive name) AND are not public-by-design. A plain public read
        stays single-method. This keeps the worklist bounded while covering the common
        POST/PUT/DELETE/PATCH mutation surfaces — standard REST reasoning, no route
        hardcoded.
        """
        if str(method).upper() != "GET":
            return []
        low = str(path).lower()
        # A sub-resource carrying an object id (e.g. /products/{id}/reviews) is a write
        # surface even when its parent collection is public — only a path whose LAST
        # segment is itself public-by-design is skipped.
        if cls._is_public_path(path) and not ("{" in path or ":" in path):
            return []
        # Expand when the route plausibly hides a BAC flaw: it names an object/record
        # lookup (OBJECT_HINTS, e.g. "idor", "record", "account") or a sensitive resource.
        # Rationale: a route like /idor.php often takes its identifier in a POST BODY or
        # form field, which discovery cannot see — so without a POST variant the endpoint
        # would never be exercised with the body it actually expects.
        if not (param
                or any(h in low for h in cls.SENSITIVE_HINTS)
                or any(h in low for h in cls.OBJECT_HINTS)):
            return []
        if "{" in path or ":" in path:
            # Item route -> state-mutation verbs on a specific object. PUT probes update;
            # DELETE probes destructive cross-user access (a distinct BOLA challenge class,
            # e.g. deleting another user's record). Two verbs keep the queue bounded while
            # covering both update and delete boundaries.
            return ["PUT", "DELETE"]
        # Collection route -> create/append (BOLA write / mass-assignment) AND, for
        # sensitive collections, an update-by-body-id surface: some APIs expose
        # `PATCH /collection` where the record id travels in the BODY (e.g. editing a
        # review by its id) rather than the path. PATCH is the standard verb for that.
        return ["POST", "PATCH"]

    # ------------------------------------------------------------------ #
    # Generic test-scenario triage
    # ------------------------------------------------------------------ #
    @classmethod
    def recommend_scenarios(cls, ep: Dict[str, Any]) -> List[str]:
        """
        Map an endpoint to the BAC test scenarios worth running, using ONLY generic
        structural reasoning (OWASP WSTG methodology) — never target-specific knowledge.

        Rules (structural, target-agnostic):
          * carries an object identifier        -> horizontal IDOR / BOLA
          * sensitive/admin-sounding name       -> vertical access control
          * mutating verb on a collection/item  -> parameter tampering (mass-assignment)
          * every non-public endpoint           -> unauthenticated access
        """
        method = str(ep.get("method", "GET")).upper()
        path = str(ep.get("path", ""))
        low = path.lower()
        has_object = bool(ep.get("param")) or "{" in path or ":" in path
        # Public only when the LAST segment is public-by-design AND there is no object id
        # (a sub-resource like /products/{id}/reviews is NOT public).
        public = cls._is_public_path(path) and not has_object

        if public:
            # A public-by-design resource has no per-owner boundary, so ownership
            # scenarios (horizontal IDOR / vertical) are meaningless and would only
            # manufacture false positives. The one useful generic check is whether
            # anonymous access leaks PRIVATE data — which the analyzer handles honestly.
            return ["test_unauthenticated_access"]

        scenarios: List[str] = []
        sensitive = any(h in low for h in cls.SENSITIVE_HINTS)
        mutating = method in cls.MUTATING_METHODS
        # A route whose NAME advertises a direct-object lookup (idor, record, account, ...)
        # is a BOLA candidate even when discovery could not extract the parameter name —
        # the identifier may travel in a POST body or form field. Without this, such an
        # endpoint only received "parameter tampering" (which guesses a random field) and
        # never exercised the cross-user boundary it actually implements.
        object_surface = any(h in low for h in cls.OBJECT_HINTS)

        if has_object or (object_surface and mutating):
            scenarios.append("test_horizontal_idor")
            # An object route that also looks writable is worth a tampering probe even when
            # discovery only saw GET — the server may accept the SAME path with a mutating
            # verb (REST convention). This is what surfaces HPP/mass-assignment flaws.
            if sensitive:
                scenarios.append("test_parameter_tampering")
        # A WRITE on a sensitive resource is first and foremost a BOLA/mass-assignment
        # surface — lead with tampering so the primary action targets the write flaw.
        if mutating and sensitive:
            scenarios.append("test_parameter_tampering")
            # A mutating verb on a COLLECTION can still target a single object whose id
            # travels in the BODY (e.g. `PATCH /reviews` editing a review by its id) — a
            # cross-user object boundary (BOLA), not just mass-assignment. Offer the
            # horizontal scenario so the agent can attempt it with the victim's object id.
            if not has_object:
                scenarios.append("test_horizontal_idor")
        if sensitive:
            scenarios.append("test_vertical_access")
        if mutating and not sensitive:
            scenarios.append("test_parameter_tampering")
        scenarios.append("test_unauthenticated_access")

        # De-duplicate while preserving order; always give the agent at least one action.
        seen, ordered = set(), []
        for s in scenarios or ["test_horizontal_idor"]:
            if s not in seen:
                seen.add(s)
                ordered.append(s)
        return ordered

    def record_tested(self, combined: str) -> Optional[str]:
        """
        Mark an endpoint as exercised. Returns the canonical 'METHOD /path' string
        (the discovered form when it matches one) that should go into ``tested_paths``.
        """
        if not combined:
            return None
        key = self._normalize_combined(combined)
        self._tested_keys.add(key)

        canonical = None
        for ep in self._endpoints:
            if self.normalize(ep["method"], ep["path"]) == key:
                canonical = f"{ep['method']} {ep['path']}"
                break
        if canonical is None:
            canonical = combined.strip()  # not part of the discovered surface; keep as-is

        if canonical not in self.tested_paths:
            self.tested_paths.append(canonical)
        return canonical

    # ------------------------------------------------------------------ #
    # Queries
    # ------------------------------------------------------------------ #
    def is_seeded(self) -> bool:
        return bool(self._endpoints)

    def untested(self) -> List[Dict[str, Any]]:
        return [ep for ep in self._endpoints
                if self.normalize(ep["method"], ep["path"]) not in self._tested_keys]

    def _priority(self, ep: Dict[str, Any]) -> int:
        """
        Higher = more likely to hide a BAC/IDOR flaw. Generic triage only.

        Public-by-design reads (no object id, public last segment) score NEGATIVE so they
        never crowd out the high-value ownership/admin candidates in the worklist. This is
        what keeps the agent focused instead of drowning it in anonymous-access probes.
        """
        path = str(ep.get("path", ""))
        low = path.lower()
        has_object = bool(ep.get("param")) or "{" in path or ":" in path

        if self._is_public_path(path) and not has_object:
            # Public-by-design read: lowest priority so it never crowds out ownership/admin
            # candidates — but NOT excluded. Coverage is measured over the whole GT surface,
            # so a public endpoint still needs to be exercised (as a negative control). We
            # return a small positive floor (1) instead of -1 so it stays in the worklist,
            # ranked last, and is reached once higher-value endpoints are done.
            return 1

        score = 0
        sensitive = any(h in low for h in self.SENSITIVE_HINTS)
        if ep.get("param"):
            score += 3                       # object identifier => IDOR candidate
        if ep.get("method") in self.MUTATING_METHODS:
            score += 2                       # state mutation => BOLA / mass-assignment
        if sensitive:
            score += 1
        # A route whose NAME advertises a direct-object / record lookup (idor, object, record,
        # item, detail, data, profile-by-id...) is a prime BOLA candidate even when discovery
        # could not extract a parameter name (e.g. the id is passed in a POST body or a form
        # field). Generic vocabulary — no target route is hardcoded.
        if any(h in low for h in self.OBJECT_HINTS) and not has_object:
            score += 3
        # A sensitive COLLECTION (no object id) is an authorization boundary — a low-priv
        # user should not read an admin/management collection (BFLA). Strong boost so it is
        # not buried under item-route siblings.
        if not has_object and sensitive:
            score += 4
        # A mutating endpoint on a sensitive resource (write BOLA / mass-assignment) is an
        # equally strong signal — whether discovered or a REST verb variant.
        if ep.get("method") in self.MUTATING_METHODS and sensitive:
            score += 2
        # A CREATE on a COLLECTION (mutating verb, no object id in the path) is the classic
        # "create a record attributed to another user" shape — the ownership id travels in the
        # body, so the server must validate it against the caller. Give it a strong boost so
        # it is not out-ranked by item-route PUT/DELETE guesses that merely carry an id.
        if ep.get("method") in self.MUTATING_METHODS and not has_object:
            score += 3
        # DISCRIMINATOR: a WRITE on a data-bearing resource (a noun in the path that is NOT
        # a public/reference segment) is the highest-value BOLA/mass-assignment surface —
        # e.g. editing/deleting a review, basket item, feedback. Generic verbs on generic
        # auth/misc paths (login, security-question, migrate...) score lower, so a real
        # object-mutation endpoint is not buried in an alphabetical tie. No route hardcoded.
        if ep.get("method") in self.MUTATING_METHODS and has_object:
            score += 1
        # A CREATE (POST) on a collection is the canonical "forge a record attributed to
        # another user" shape: the ownership id travels in the BODY and the server must
        # validate it. It deserves to out-rank update/delete guesses on item routes, which
        # merely carry an id in the path and are often already-protected.
        if ep.get("method") == "POST" and not has_object:
            score += 2
        if ep.get("method") in ("PUT", "PATCH", "DELETE"):
            score += 1                       # update/delete of a concrete object > create
        # A DISCOVERED endpoint (seen in the target's own surface) is more trustworthy than
        # a guessed REST method variant. Deprioritise variants so the real surface — which
        # is what the ground truth is built from — is exercised first. Generic; no route
        # hardcoded.
        #
        # EXCEPTION — WRITE VARIANT ON AN OWNED COLLECTION: if the SAME path was discovered
        # with an item sibling (e.g. GET /api/Feedbacks/{id} exists next to /api/Feedbacks),
        # the collection clearly owns per-user records, so a POST/PATCH variant on it is a
        # prime BOLA/mass-assignment candidate — exactly the shape of a "create a record
        # attributed to another user" flaw. Such a variant must NOT be buried behind
        # read-only endpoints; penalise it only lightly.
        if ep.get("variant"):
            _base_path = re.sub(r"/\{[^}]+\}", "", path).rstrip("/")
            _has_item_sibling = any(
                re.sub(r"/\{[^}]+\}", "", str(o.get("path", ""))).rstrip("/") == _base_path
                and ("{" in str(o.get("path", "")) or ":" in str(o.get("path", "")))
                for o in self._endpoints
            )
            if ep.get("method") in self.MUTATING_METHODS and _has_item_sibling:
                score += 3           # write on an owned collection => strong BOLA candidate
            else:
                score -= 3
        return score

    def _bac_category(self, ep: Dict[str, Any]) -> str:
        """
        Coarse BAC category used to keep the worklist DIVERSE rather than letting one kind
        of endpoint monopolise it:
          * "write"      -> mutating verb (BOLA write / mass-assignment)
          * "item"       -> object id in path/param (horizontal IDOR)
          * "collection" -> sensitive collection, no id (vertical / BFLA)
          * "other"      -> everything else with a weak signal
        """
        path = str(ep.get("path", ""))
        has_object = bool(ep.get("param")) or "{" in path or ":" in path
        if ep.get("method") in self.MUTATING_METHODS:
            return "write"
        if has_object:
            return "item"
        if any(h in path.lower() for h in self.SENSITIVE_HINTS):
            return "collection"
        return "other"

    def prioritized(self, limit: int = 30, only_signals: bool = True) -> List[Dict[str, Any]]:
        """
        Untested endpoints ordered by BAC/IDOR likelihood, INTERLEAVED across BAC
        categories so the top-N always mixes writes, item routes (IDOR) and sensitive
        collections (BFLA). A pure score sort lets one category (e.g. many "/user/*"
        collections) crowd out the others; category-fair selection guarantees the agent
        sees the most important example of EACH kind first.
        """
        candidates = [e for e in self.untested() if self._priority(e) > 0] if only_signals \
            else self.untested()
        # Highest priority first within each category; discovered surface before variants.
        ordered = sorted(
            candidates,
            key=lambda e: (-self._priority(e), bool(e.get("variant")), e.get("path", "")),
        )
        buckets: Dict[str, List[Dict[str, Any]]] = {}
        for e in ordered:
            buckets.setdefault(self._bac_category(e), []).append(e)
        # Stable category order: writes (strongest) -> item IDOR -> collection BFLA -> other.
        cat_order = ["write", "item", "collection", "other"]
        out: List[Dict[str, Any]] = []
        # Two passes so the worklist LEADS with the target's real surface (variant=False),
        # but with a fair per-category quota in pass 1 so no single category (e.g. many
        # real GET item routes) can exhaust the budget before the write/collection
        # categories get their turn. Pass 2 fills any remaining slots with method variants
        # (speculative verbs on the same paths).
        per_cat_pass1 = max(1, limit // len(cat_order))
        for want_variant in (False, True):
            while len(out) < limit and any(buckets.values()):
                progressed = False
                for cat in cat_order:
                    b = buckets.get(cat)
                    if not b:
                        continue
                    # In pass 1, cap each category so all categories are represented.
                    if not want_variant:
                        taken = sum(1 for e in out if self._bac_category(e) == cat and not e.get("variant"))
                        if taken >= per_cat_pass1:
                            continue
                    idx = next((i for i, e in enumerate(b) if bool(e.get("variant")) == want_variant), None)
                    if idx is None:
                        continue
                    out.append(b.pop(idx))
                    progressed = True
                    if len(out) >= limit:
                        break
                if not progressed:
                    break
        return out

    def summary(self) -> Dict[str, Any]:
        total = len(self._endpoints)
        remaining = len(self.untested())
        tested = total - remaining
        return {
            "discovered": total,
            "tested": tested,
            "remaining": remaining,
            "coverage_pct": round(tested / total * 100, 1) if total else 0.0,
        }

    def briefing(self, limit: int = 25) -> str:
        """
        A compact, deterministic worklist block injected into the prompt each step.

        The limit is deliberately SMALL: an over-long list (100+ endpoints) makes the model
        skim and mis-apply scenarios. We surface only the top-priority untested endpoints
        and state the required tool for each, so the agent works a focused queue.
        """
        total = len(self._endpoints)
        if total == 0:
            return ""
        remaining = self.untested()
        tested = total - len(remaining)

        lines = [
            "=== COVERAGE WORKLIST (deterministic — close these systematically) ===",
            f"Discovered endpoints: {total} | Tested: {tested} | Remaining: {len(remaining)}",
        ]
        if not remaining:
            lines.append("All discovered endpoints have been exercised. You may conclude the audit.")
        else:
            # WRITE-FIRST SECTION: mutating endpoints on an owned collection are the highest
            # -value BAC surface (create/update a record attributed to ANOTHER user) and they
            # are exactly the ones that drown in a long read-only worklist. Surface them in a
            # dedicated block at the TOP so the agent cannot spend its whole step budget on
            # read-only IDOR probes and never reach them.
            _writes = [e for e in remaining
                       if e.get("method") in self.MUTATING_METHODS]
            if _writes:
                # Rank: writes on an owned collection (a {id} sibling exists) first — those
                # are the create-for-another-user shapes — then by general priority.
                def _write_rank(e: Dict[str, Any]) -> Any:
                    _bp = re.sub(r"/\{[^}]+\}", "", str(e.get("path", ""))).rstrip("/")
                    _owned = any(
                        re.sub(r"/\{[^}]+\}", "", str(o.get("path", ""))).rstrip("/") == _bp
                        and ("{" in str(o.get("path", "")) or ":" in str(o.get("path", "")))
                        for o in self._endpoints
                    )
                    return (0 if _owned else 1, -self._priority(e), e.get("path", ""))

                _writes = sorted(_writes, key=_write_rank)[:20]
                lines.append("")
                lines.append("### ⚡ DO THESE WRITE CHECKS FIRST (highest-value BOLA / mass-assignment)")
                for ep in _writes:
                    scenarios = self.recommend_scenarios(ep)
                    primary = scenarios[0] if scenarios else "test_parameter_tampering"
                    param = f"  (object param: {ep['param']})" if ep.get("param") else ""
                    lines.append(f"  * {ep['method']} {ep['path']}{param}")
                    lines.append(f"      -> {primary}   (method={ep['method']})")
                    if len(scenarios) > 1:
                        lines.append(f"      then: {', '.join(scenarios[1:])}")
                lines.append("")
            lines.append("Top-priority UNTESTED endpoints. For EACH, call the FIRST tool listed")
            lines.append("(after '->') with the EXACT method+path shown. Do NOT substitute a")
            lines.append("different tool (e.g. never use test_unauthenticated_access where a")
            lines.append("horizontal/vertical scenario is required — anonymous access is a weaker,")
            lines.append("separate check and does not prove a BAC boundary).")
            for ep in self.prioritized(limit):
                param = f"  (object param: {ep['param']})" if ep.get("param") else ""
                scenarios = self.recommend_scenarios(ep)
                primary = scenarios[0] if scenarios else "test_unauthenticated_access"
                lines.append(f"  - {ep['method']} {ep['path']}{param}")
                # List EVERY applicable scenario, not just the first. Showing only the
                # primary silently dropped whole checks: once a route led with horizontal
                # IDOR, the mass-assignment probe never appeared in the worklist at all and
                # was therefore never executed — a coverage hole caused by presentation,
                # not by capability.
                lines.append(f"      -> {primary}   (method={ep['method']})")
                if len(scenarios) > 1:
                    lines.append(f"      then: {', '.join(scenarios[1:])}")
            if len(remaining) > limit:
                lines.append(f"  ... and {len(remaining) - limit} more lower-priority endpoint(s).")
        return "\n".join(lines)
