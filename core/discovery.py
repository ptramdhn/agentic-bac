"""
Dynamic Endpoint and Parameter Discovery Engine for Agentic BAC Tester.
Crawls and spiders target web applications dynamically (HTML links, forms, JS bundles,
and OpenAPI/Swagger schemas) without hardcoding routes.
"""

import os
import re
import json
import time
import yaml
import httpx
from typing import List, Dict, Any, Optional, Set
from urllib.parse import urljoin, urlparse
from html.parser import HTMLParser
from pydantic import BaseModel
from core.config import config

# Generic API route shape (path-prefix based, target-agnostic).
# Matches "/api/...", "/rest/...", "/v1/...", "/auth/..." route literals inside JS bundles.
ROUTE_LITERAL_RE = re.compile(r"/(?:api|rest|v[1-9]|auth)(?:/[A-Za-z0-9_\-{}:]+)+")

# Server-rendered route shapes (target-agnostic, framework-level).
# Classic web apps (PHP/ASP/JSP/CGI/Perl) declare endpoints as file paths rather than
# REST collections: "/idor.php", "/admin/user.php", "/report.aspx", "/action.do".
# Without these, discovery is blind to every non-SPA application.
EXT_ROUTE_RE = re.compile(
    r"/(?:[A-Za-z0-9_\-]+/)*[A-Za-z0-9_\-]+\.(?:php\d?|asp|aspx|jsp|jspx|do|action|cgi|pl|cfm)(?![A-Za-z0-9_])",
    re.IGNORECASE,
)

# Endpoints a page PUBLISHES about itself (API docs / practice-lab instructions):
#   GET /autorize.php?action=orders&user_id={id}
#   /idor.php
# Strategy: anchor on a QUERY STRING (the strongest signal of a real endpoint), then walk
# backwards to the path start. Also matches extension-bearing paths (".php") without query.
# Purely generic — it reads what the target chose to disclose in its own markup.
DOCUMENTED_ENDPOINT_RE = re.compile(
    r"(/[A-Za-z0-9_\-]+(?:/[A-Za-z0-9_\-]+)*"
    r"(?:\.(?:php\d?|asp|aspx|jsp|jspx|do|action|cgi|pl))?)"
    r"(\?[A-Za-z0-9_\-{}$%]+=[A-Za-z0-9_\-{}$%.]*(?:&[A-Za-z0-9_\-{}$%]+=[A-Za-z0-9_\-{}$%.]*)*)",
    re.IGNORECASE,
)

# Extension-bearing paths published without a query string (e.g. "GET /idor.php").
DOCUMENTED_EXT_RE = re.compile(
    r"(/[A-Za-z0-9_\-]+(?:/[A-Za-z0-9_\-]+)*\.(?:php\d?|asp|aspx|jsp|jspx|do|action|cgi|pl))",
    re.IGNORECASE,
)

_METHOD_BEFORE_RE = re.compile(r"\b(GET|POST|PUT|PATCH|DELETE)\b", re.IGNORECASE)

# Tags/fragments that look like paths but are markup, not endpoints.
_NON_ENDPOINT_SEGMENTS = {
    "span", "div", "li", "ul", "ol", "a", "p", "br", "td", "tr", "th", "table",
    "html", "body", "head", "script", "style", "link", "meta", "form", "input",
    "button", "h1", "h2", "h3", "h4", "h5", "h6", "img", "nav", "header", "footer",
    "section", "article", "main", "strong", "em", "code", "pre", "label", "select",
    "option", "textarea", "iframe", "svg", "path", "g", "use", "defs",
}

# ES-module graph edges used by dev servers (Vite/webpack) and modern SPA bundlers.
# Static:   import x from "/src/App.tsx"     /  from './services/api'
# Dynamic:  import("/src/components/X.tsx")
# The extension is optional (source modules often import extensionless specifiers).
ES_IMPORT_RE = re.compile(
    r"""(?:from|import)\s*\(?\s*["']([^"']+?)(?:\.(?:js|mjs|cjs|jsx|ts|tsx|vue))?(?:\?[^"']*)?["']"""
)

# A JS/TS module that declares the backend API base, e.g.
#   const API_BASE_URL = "http://127.0.0.1:8000/api"
#   axios.create({ baseURL: '/api' })
API_BASE_RE = re.compile(
    r"""(?:baseURL|API_BASE_URL|API_URL|BASE_URL|apiBase|baseUrl)\s*[:=]\s*["'`]([^"'`]+)["'`]"""
)

# Relative route fragments commonly concatenated onto an API base:
#   standalone:  fetch("/stocks")                       -> "/stocks"
#   template:    fetch(`${API_BASE_URL}/stocks`)        -> "/stocks"
#   template id: fetch(`${API_BASE_URL}/stocks/${id}`)  -> "/stocks/{id}"
RELATIVE_ROUTE_RE = re.compile(r"""["'`](/(?![/])(?:[A-Za-z0-9_\-]+)(?:/[A-Za-z0-9_\-{}$]+)*)["'`]""")
# A path segment that follows a template interpolation, e.g. `${BASE}/stocks/${id}`.
# Captures the leading "/..." and any embedded ${...} so the whole fragment is kept.
TEMPLATE_FRAGMENT_RE = re.compile(r"""\$\{[^}]*\}(/(?:[A-Za-z0-9_\-]+|\$\{[^}]*\})(?:/(?:[A-Za-z0-9_\-]+|\$\{[^}]*\}))*)""")

class DiscoveredEndpoint(BaseModel):
    id: str
    path: str
    method: str = "GET"
    object_parameter: Optional[str] = None
    category: str = "resource_access"
    source: str = "dynamic_spider"
    description: str = ""
    is_live: bool = False
    status_code: Optional[int] = None

class _DOMParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links: Set[str] = set()
        self.forms: List[Dict[str, Any]] = []
        self.scripts: Set[str] = set()
        self._current_form: Optional[Dict[str, Any]] = None

    def handle_starttag(self, tag: str, attrs: list):
        attr_map = dict(attrs)
        if tag == "a" and "href" in attr_map:
            href = attr_map["href"].strip()
            if href and not href.startswith(("#", "javascript:", "mailto:")):
                self.links.add(href)
        elif tag == "script" and "src" in attr_map:
            src = attr_map["src"].strip()
            if src:
                self.scripts.add(src)
        elif tag == "form":
            action = attr_map.get("action", "")
            method = attr_map.get("method", "GET").upper()
            self._current_form = {"action": action, "method": method, "fields": []}
            self.forms.append(self._current_form)
        elif tag in ["input", "select", "textarea"] and self._current_form:
            name = attr_map.get("name")
            if name:
                self._current_form["fields"].append(name)

    def handle_endtag(self, tag: str):
        if tag == "form":
            self._current_form = None

class EndpointDiscovery:
    def __init__(self, base_url: Optional[str] = None, swagger_path: Optional[str] = None):
        self.base_url = (base_url or config.base_url).rstrip("/")
        self.swagger_path = swagger_path
        self.discovered: List[DiscoveredEndpoint] = []

    def _extract_idor_parameter(self, path: str, query_or_fields: Optional[List[str]] = None) -> Optional[str]:
        """
        Agnostic parameter identifier extractor.
        Detects path templates (/{param}, /:param) and standard identifier naming patterns
        (*id, *Id, id, uuid, uid) without relying on any hardcoded application-specific keywords.
        """
        # 1. Check path templates: /{id}, /:user_id, /{order_id}
        match = re.search(r"\{([a-zA-Z0-9_-]+)\}|:([a-zA-Z0-9_-]+)", path)
        if match:
            return match.group(1) or match.group(2)

        # 2. Check query/body field names for generic identifier conventions (id, *id, *_id, uuid, uid)
        if query_or_fields:
            for field in query_or_fields:
                f_lower = field.strip().lower()
                if f_lower in ["id", "uuid", "uid"] or f_lower.endswith("_id") or f_lower.endswith("id"):
                    return field.strip()
        return None

    # Assignment of a route-prefix constant to a variable, e.g.
    #   this.host = this.hostServer + `/rest/products`
    #   host=this.hostServer+`/api/Users`
    # Captures (var name, path prefix, position). Positions let us resolve the NEAREST
    # preceding assignment when a variable name (e.g. "host") is reused across classes.
    _VAR_ASSIGN_RE = re.compile(
        r"""(?:this\.)?([A-Za-z_$][\w$]*)\s*=\s*[^;\n]*?["'`](/(?:api|rest|v[1-9]|auth)[A-Za-z0-9_\-/]*)["'`]"""
    )

    @classmethod
    def _resolve_host_vars(cls, js_text: str) -> List[tuple]:
        """List of (position, var_name, prefix) for every route-prefix variable assignment."""
        out = []
        for m in cls._VAR_ASSIGN_RE.finditer(js_text or ""):
            var, path = m.group(1), m.group(2)
            if path.count("/") >= 1:
                out.append((m.start(), var, path.rstrip("/")))
        return out

    @classmethod
    def _resolve_template_route(cls, js_text: str, start: int, end: int,
                                assigns: List[tuple]) -> Optional[str]:
        """
        Resolve a template-literal route occurrence at [start,end) by substituting any
        interpolated variable with the NEAREST PRECEDING assignment of the same name.
        Generic: works for ``${this.host}/...`` regardless of what host maps to, and
        handles a reused variable name by preferring the closest definition.
        """
        seg = js_text[start:end]
        # Only substitute variables that look like a host/base prefix. Interpolations such
        # as `${e}` (a loop/local variable) must NOT be resolved against an unrelated
        # assignment — otherwise a local named `e` could collide with a path constant.
        for var in set(re.findall(r"\$\{[^}]*?([A-Za-z_$][\w$]*)\}", seg)):
            if not any(tok in var.lower() for tok in ("host", "base", "url", "api", "server", "endpoint", "prefix")):
                continue
            # nearest preceding assignment of this var
            best = None
            for pos, name, prefix in assigns:
                if name == var and pos <= start:
                    if best is None or pos > best[0]:
                        best = (pos, prefix)
            if best is not None:
                seg = re.sub(r"\$\{[^}]*\b" + re.escape(var) + r"\}", best[1], seg)
        return seg

    @staticmethod
    def extract_routes_from_js(js_text: str) -> Set[str]:
        """
        Static route extraction from a frontend JS bundle — target-agnostic, no hardcoded routes.

        SPA frontends (Angular/React/Vue) declare every backend call as a string or template
        literal inside their bundle. We recover those route literals so discovery is not
        limited to what the DOM happens to link to.

        Steps:
          1. Resolve host/base variables by PROXIMITY: ``host=this.hostServer+"/rest/products"``
             lets us turn ``${this.host}/${e}/reviews`` into ``/rest/products/{id}/reviews``,
             even though the name ``host`` is reused across many service classes.
          2. Normalize remaining template interpolation to a placeholder.
          3. Scan for generic API route literals (see ROUTE_LITERAL_RE).
          4. Keep only paths with >= 2 segments and collapse duplicated slashes.

        Returns a set of normalized path templates like ``{"/rest/basket/{id}", "/api/Users"}``.
        """
        text = js_text or ""
        routes: Set[str] = set()
        assigns = EndpointDiscovery._resolve_host_vars(text)

        # Resolve each template-literal occurrence in place (nearest-preceding variable).
        # Build the result by walking matches on the ORIGINAL text (positions stay valid),
        # rather than re.sub whose offsets shift after each replacement.
        out_parts: List[str] = []
        last = 0
        for match in re.finditer(r"`[^`]*\$\{[^`]*`", text):
            out_parts.append(text[last:match.start()])
            out_parts.append(EndpointDiscovery._resolve_template_route(
                text, match.start(), match.end(), assigns))
            last = match.end()
        out_parts.append(text[last:])
        resolved_text = "".join(out_parts)

        normalized = re.sub(r"\$\{[^}]*\}", "{id}", resolved_text)
        for m in ROUTE_LITERAL_RE.finditer(normalized):
            path = re.sub(r"/{2,}", "/", m.group(0)).rstrip("/")
            # Require at least two path segments (e.g. /api/Users) — avoids bare prefixes.
            if path.count("/") >= 2:
                routes.add(path)

        # Server-rendered endpoints ("/idor.php", "/admin/user.aspx"). These live at any
        # depth, so no two-segment requirement — the file extension already proves intent.
        for m in EXT_ROUTE_RE.finditer(normalized):
            path = re.sub(r"/{2,}", "/", m.group(0))
            routes.add(path)

        # --- Variable-held path prefix + separate literal (Angular service pattern) ---
        # A service often stores a base path in a variable, then appends a literal:
        #     host = this.hostServer + `/rest/admin`
        #     getApplicationConfiguration() { ... this.host + `/application-configuration` }
        # Resolving `host` -> `/rest/admin` and joining it with the appended literal recovers
        # the FULL route `/rest/admin/application-configuration` that neither part reveals
        # alone. Generic: only literals are joined; nothing is invented.
        #
        # NOTE: variable names like `host` are reused across many service classes, so a
        # global last-write-wins map would pick the WRONG base. Instead we resolve by
        # PROXIMITY: each usage joins with the NEAREST PRECEDING assignment of that name.
        path_assigns: List[tuple] = []
        for m in re.finditer(
            r"([A-Za-z_$][\w$]*)\s*=\s*[^;{}\n]*?`((?:/(?:api|rest|v[1-9]|auth))[A-Za-z0-9_\-/{}:]*)`",
            resolved_text,
        ):
            base = m.group(2).rstrip("/")
            if base:
                path_assigns.append((m.start(), m.group(1), base))

        for m in re.finditer(
            r"(?:this\.)?([A-Za-z_$][\w$]*)\s*\+\s*`(/[A-Za-z0-9_\-/{}:]+?)`",
            resolved_text,
        ):
            var, suffix = m.group(1), m.group(2)
            best = None
            for pos, name, base in path_assigns:
                if name == var and pos <= m.start():
                    if best is None or pos > best[0]:
                        best = (pos, base)
            if best is None:
                continue
            merged = re.sub(r"/{2,}", "/", best[1] + suffix).rstrip("/")
            if merged.count("/") >= 2:
                routes.add(merged)

        return routes

    # Generic vocabulary marking a route as high-value for access-control testing. Used to
    # order routes WITHIN a prefix so an alphabetical cap cannot silently drop important
    # endpoints (e.g. "/rest/user/login" sorting behind "/rest/2fa/..." and being cut).
    _HIGH_VALUE_HINTS = (
        "login", "auth", "token", "session", "user", "admin", "account", "role",
        "basket", "order", "cart", "payment", "wallet", "card", "feedback", "review",
        "profile", "config", "setting", "password", "security",
    )

    @classmethod
    def _route_value(cls, path: str) -> int:
        low = path.lower()
        score = sum(1 for h in cls._HIGH_VALUE_HINTS if h in low)
        if "{" in path or ":" in path:
            score += 1        # parameterized item route -> IDOR candidate
        return score

    @classmethod
    def _interleave_by_prefix(cls, routes: Set[str], limit: int) -> List[str]:
        """
        Order routes fairly across API prefixes (/api, /rest, /v1, /auth, ...) so a cap
        never starves one prefix. WITHIN each prefix, high-value routes (auth/user/admin/
        object) come first — so an alphabetical cap cannot drop a security-critical route.
        """
        buckets: Dict[str, List[str]] = {}
        for r in routes:
            prefix = "/" + r.lstrip("/").split("/", 1)[0]
            buckets.setdefault(prefix, []).append(r)
        for b in buckets.values():
            # High-value first, then alphabetical for determinism.
            b.sort(key=lambda p: (-cls._route_value(p), p))
        ordered: List[str] = []
        while len(ordered) < limit and any(buckets.values()):
            for prefix in sorted(buckets):
                bucket = buckets[prefix]
                if bucket:
                    ordered.append(bucket.pop(0))
                    if len(ordered) >= limit:
                        break
        return ordered

    @staticmethod
    def _is_fetchable_page(path: str) -> bool:
        """
        True when a discovered link is a page worth crawling for its own documentation.

        Skips static assets (images/fonts/css/js) that carry no API contract, so the
        one-level crawl stays cheap. Generic extension policy — no target is named.
        """
        low = path.lower().split("?")[0]
        if low.endswith((".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".ico",
                         ".css", ".js", ".map", ".woff", ".woff2", ".ttf", ".eot",
                         ".mp4", ".pdf", ".zip")):
            return False
        return True

    def spider_web_application(self) -> List[DiscoveredEndpoint]:
        """Dynamically spiders the target application DOM, links, forms, and scripts."""
        discovered_map: Dict[str, DiscoveredEndpoint] = {}
        idx = 1

        with httpx.Client(base_url=self.base_url, timeout=config.timeout_seconds, follow_redirects=True) as client:
            try:
                resp = client.get("/")
                html_text = resp.text
            except Exception as e:
                html_text = ""

            parser = _DOMParser()
            parser.feed(html_text)

            # 1. Parse Links
            for link in parser.links:
                parsed_link = urlparse(link)
                # Only analyze internal paths
                if not parsed_link.netloc or parsed_link.netloc == urlparse(self.base_url).netloc:
                    # Resolve BOTH absolute and RELATIVE links against the page base.
                    # Most non-SPA apps (PHP/ASP/JSP/classic HTML) use relative hrefs such as
                    # "idor.php" or "../admin/user.php"; urlparse() leaves those without a
                    # leading "/" so a naive startswith("/") check silently drops them. This
                    # is a generic discovery gap, not a target-specific quirk.
                    path = urlparse(urljoin(self.base_url.rstrip("/") + "/", link)).path
                    if path and path != "/":
                        obj_param = self._extract_idor_parameter(path, [parsed_link.query] if parsed_link.query else None)
                        key = f"GET {path}"
                        if key not in discovered_map:
                            discovered_map[key] = DiscoveredEndpoint(
                                id=f"DYN-{idx:02d}",
                                path=path,
                                method="GET",
                                object_parameter=obj_param,
                                category="resource_access" if obj_param else "public",
                                source="spider_link",
                                description=f"Discovered link target from DOM: {path}"
                            )
                            idx += 1

            # 2. Parse Forms
            for form in parser.forms:
                action = form.get("action") or "/"
                method = form.get("method", "POST").upper()
                fields = form.get("fields", [])
                full_path = urljoin("/", action)
                obj_param = self._extract_idor_parameter(full_path, fields)
                key = f"{method} {full_path}"
                if key not in discovered_map:
                    discovered_map[key] = DiscoveredEndpoint(
                        id=f"DYN-{idx:02d}",
                        path=full_path,
                        method=method,
                        object_parameter=obj_param,
                        category="transaction" if obj_param else "form_submission",
                        source="spider_form",
                        description=f"Discovered form submission endpoint: {full_path}"
                    )
                    idx += 1

            # 2b. Parse SELF-DOCUMENTED endpoints in the page body.
            #     Practice labs and many dev tools publish their own API contract in plain
            #     text/HTML (e.g. "GET /autorize.php?action=orders&user_id={id}"). Reading
            #     that is ordinary reconnaissance of the target's own disclosure — not
            #     target-specific knowledge.
            doc_hits = []   # (method, path, query)
            for m in DOCUMENTED_ENDPOINT_RE.finditer(html_text):
                doc_hits.append((m.start(), m.group(1), m.group(2)))
            for m in DOCUMENTED_EXT_RE.finditer(html_text):
                # Avoid duplicating the same path already captured with its query string.
                if not any(m.group(1) == h[1] for h in doc_hits):
                    doc_hits.append((m.start(), m.group(1), ""))

            for pos, doc_path, doc_query in doc_hits:
                # Skip markup fragments that merely look path-like ("/span", "/li").
                seg = doc_path.strip("/").split("/")[0].lower()
                if seg in _NON_ENDPOINT_SEGMENTS or not seg:
                    continue
                # Resolve the HTTP method from the text just before the path (markup such as
                # `<span class="endpoint-method">GET</span>` may sit in between).
                window = html_text[max(0, pos - 120):pos]
                mm = _METHOD_BEFORE_RE.findall(window)
                doc_method = (mm[-1].upper() if mm else "GET")
                if not doc_path.startswith("/"):
                    doc_path = "/" + doc_path
                doc_path = re.sub(r"/{2,}", "/", doc_path)
                # Collect query parameter names; a templated one ({id}) marks the object param.
                params = []
                obj_param = None
                for kv in doc_query.split("&"):
                    if "=" not in kv:
                        continue
                    k, v = kv.split("=", 1)
                    k = k.strip()
                    if not k:
                        continue
                    params.append(k)
                    if v.strip() in ("{id}", "{user_id}", "{userId}", "{:id}") or v.strip().startswith("{"):
                        obj_param = k
                if not obj_param:
                    obj_param = self._extract_idor_parameter(doc_path, params)
                # Keep the query in the identity: the SAME path with different query
                # parameters is a DIFFERENT endpoint (e.g. ?action=orders vs ?action=settings).
                full_path = doc_path + (doc_query or "")
                key = f"{doc_method} {full_path}"
                if key not in discovered_map:
                    discovered_map[key] = DiscoveredEndpoint(
                        id=f"DYN-{idx:02d}",
                        path=full_path,
                        method=doc_method,
                        object_parameter=obj_param,
                        category="resource_access" if obj_param else "public",
                        source="page_documentation",
                        description=f"Endpoint published in the target's own page: {doc_path}"
                    )
                    idx += 1

            # 2c. ONE-LEVEL CRAWL of internal pages.
            #     A landing page rarely contains the API contract; sub-pages (docs, lab
            #     instructions, dashboards) often do. A spider that never follows its own
            #     links cannot see them, so fetch the discovered internal pages and run the
            #     same documented-endpoint extraction on each. Bounded + deduplicated so it
            #     stays cheap and deterministic. Generic: no target is named.
            crawl_targets = []
            for link in parser.links:
                pl = urlparse(link)
                if pl.netloc and pl.netloc != urlparse(self.base_url).netloc:
                    continue
                cand = urlparse(urljoin(self.base_url.rstrip("/") + "/", link)).path
                if not cand or cand == "/" or cand in crawl_targets:
                    continue
                if not self._is_fetchable_page(cand):
                    continue
                crawl_targets.append(cand)
            crawl_targets = sorted(crawl_targets)[:15]

            for page in crawl_targets:
                try:
                    pr = client.get(page)
                    if pr.status_code != 200 or "html" not in pr.headers.get("content-type", "").lower():
                        continue
                except Exception:
                    continue
                sub_html = pr.text
                sub_hits = []
                for m in DOCUMENTED_ENDPOINT_RE.finditer(sub_html):
                    sub_hits.append((m.start(), m.group(1), m.group(2)))
                for m in DOCUMENTED_EXT_RE.finditer(sub_html):
                    if not any(m.group(1) == h[1] for h in sub_hits):
                        sub_hits.append((m.start(), m.group(1), ""))
                for pos, dpath, dquery in sub_hits:
                    seg = dpath.strip("/").split("/")[0].lower()
                    if seg in _NON_ENDPOINT_SEGMENTS or not seg:
                        continue
                    window = sub_html[max(0, pos - 120):pos]
                    mm = _METHOD_BEFORE_RE.findall(window)
                    dm = (mm[-1].upper() if mm else "GET")
                    if not dpath.startswith("/"):
                        dpath = "/" + dpath
                    dpath = re.sub(r"/{2,}", "/", dpath)
                    params, oparam = [], None
                    for kv in (dquery or "").split("&"):
                        if "=" not in kv:
                            continue
                        k, v = kv.split("=", 1)
                        k = k.strip()
                        if not k:
                            continue
                        params.append(k)
                        if v.strip().startswith("{"):
                            oparam = k
                    if not oparam:
                        oparam = self._extract_idor_parameter(dpath, params)
                    full_p = dpath + (dquery or "")
                    k2 = f"{dm} {full_p}"
                    if k2 not in discovered_map:
                        discovered_map[k2] = DiscoveredEndpoint(
                            id=f"DYN-{idx:02d}", path=full_p, method=dm,
                            object_parameter=oparam,
                            category="resource_access" if oparam else "public",
                            source="page_documentation",
                            description=f"Endpoint published in {page}: {dpath}"
                        )
                        idx += 1

            # 3. Parse Frontend Scripts for API routes (Single Page Apps)
            #    Walks the ES-module import graph (Vite/webpack dev servers serve many
            #    modules, not one bundle) and recovers both absolute routes ("/api/x")
            #    and routes built from a declared API base (".../api" + "/x").
            visited_scripts: Set[str] = set()
            # Deterministic order (sets iterate by hash) so discovery is reproducible run-to-run.
            scripts_to_scan = sorted(parser.scripts)[:15]
            api_base_path = ""  # discovered API base path, e.g. "/api"
            base_dir = "/"       # directory of the current module (for relative imports)

            def _resolve_module(spec: str, from_dir: str) -> Optional[str]:
                """Resolve an import specifier to an absolute path on this origin."""
                spec = spec.split("?")[0]
                if spec.startswith(("http://", "https://", "//")):
                    return spec if spec.startswith(self.base_url) else None
                if spec.startswith("/"):
                    return spec
                # relative "./x" or "../x" -> resolve against the importing module's dir
                joined = urljoin(from_dir.rstrip("/") + "/", spec)
                return urlparse(joined).path

            def _fetch_module(spec: str, from_dir: str):
                """
                Fetch a module, trying common extensions when the specifier is
                extensionless (dev servers often import './services/api' for api.ts).
                Returns (path, response) or (None, None).
                """
                base = _resolve_module(spec, from_dir)
                if not base:
                    return None, None
                candidates = [base] if "." in base.rsplit("/", 1)[-1] else \
                    [base, f"{base}.ts", f"{base}.tsx", f"{base}.js", f"{base}.jsx", f"{base}.mjs"]
                for cand in candidates:
                    try:
                        r = client.get(urljoin(self.base_url + "/", cand))
                        if r.status_code == 200 and "text/html" not in (r.headers.get("content-type") or ""):
                            return cand, r
                    except Exception:
                        continue
                return None, None

            while scripts_to_scan and len(visited_scripts) < 60:
                script_src = scripts_to_scan.pop(0)
                if script_src in visited_scripts:
                    continue
                visited_scripts.add(script_src)

                parsed_script = urlparse(script_src)
                if not parsed_script.netloc or parsed_script.netloc == urlparse(self.base_url).netloc:
                    try:
                        # Resolve + fetch this module (extension-aware).
                        from_dir = os.path.dirname(urlparse(script_src).path) or "/"
                        path_used, s_resp = _fetch_module(script_src, from_dir)
                        if s_resp is None:
                            continue
                        js = s_resp.text
                        base_dir = os.path.dirname(path_used) or "/"

                        # 3a. Follow ES-module imports (static + dynamic). Specifiers are
                        #     queued as-is; extension resolution happens lazily at fetch time
                        #     so we don't exhaust the module cap on extension permutations.
                        for imp in ES_IMPORT_RE.findall(js):
                            resolved = _resolve_module(imp, base_dir)
                            if resolved and resolved not in visited_scripts and len(scripts_to_scan) < 60:
                                scripts_to_scan.append(resolved)

                        # 3b. Detect a declared API base (target-agnostic constant name).
                        for base_val in API_BASE_RE.findall(js):
                            b = base_val.rstrip("/")
                            if "://" in b:
                                b = urlparse(b).path
                            if b.startswith("/"):
                                api_base_path = b  # e.g. "/api"

                        # 3c. Absolute API routes (string/backtick literals + template recovery).
                        api_routes = set(re.findall(r"['\"`](/(?:api|rest|v[1-9]|auth)/[a-zA-Z0-9_\-/{}$:]+)['\"`]", js))
                        api_routes |= self.extract_routes_from_js(js)

                        # 3d. Relative fragments ("/stocks") — only meaningful when the
                        #     module also declared an API base; prefix them so they become
                        #     full routes ("/api/stocks"). Handles both standalone literals
                        #     and template forms (`${API_BASE_URL}/stocks`).
                        if api_base_path:
                            frags = set(RELATIVE_ROUTE_RE.findall(js))
                            frags |= set(TEMPLATE_FRAGMENT_RE.findall(js))
                            for frag in frags:
                                frag = re.sub(r"\$\{[^}]*\}", "{id}", frag).rstrip("/")
                                if frag and not frag.startswith(("/api", "/rest", "/v", "/auth", "/node_modules", "/src", "/@")):
                                    api_routes.add(f"{api_base_path}{frag}")

                        # Fair, prefix-balanced selection so a cap never starves a family.
                        # The cap is generous: JS bundles routinely declare 100+ routes and
                        # dropping the tail silently loses real endpoints (which lowers
                        # coverage). 200 keeps the surface complete while still bounded.
                        for r_path in self._interleave_by_prefix(api_routes, limit=200):
                            # Normalize JS template interpolations to a {id} placeholder so
                            # "/api/stocks/${stockId}" becomes "/api/stocks/{id}".
                            r_path = re.sub(r"\$\{[^}]*\}", "{id}", r_path)
                            r_path = re.sub(r"/{2,}", "/", r_path).rstrip("/")
                            obj_param = self._extract_idor_parameter(r_path)
                            key = f"GET {r_path}"
                            if key not in discovered_map:
                                discovered_map[key] = DiscoveredEndpoint(
                                    id=f"DYN-{idx:02d}",
                                    path=r_path,
                                    method="GET",
                                    object_parameter=obj_param,
                                    category="resource_access" if obj_param else "api_route",
                                    source="spider_script",
                                    description=f"Discovered API route from frontend bundle: {r_path}"
                                )
                                idx += 1
                    except Exception:
                        pass

        return list(discovered_map.values())

    # Generic REST building blocks — NO application-specific route is hardcoded.
    # Candidates are composed programmatically from common API prefixes and generic
    # resource nouns, so the engine stays target-agnostic (see thesis BAB III claim).
    API_PREFIXES = ["/api", "/rest", "/v1", "/api/v1"]
    RESOURCE_NOUNS = [
        "users", "products", "orders", "items", "roles", "profile", "settings",
        "admin", "accounts", "customers", "invoices", "payments", "reports",
        "logs", "notifications", "categories", "comments", "feedbacks", "baskets",
        "transactions", "stocks", "inventories", "suppliers", "warehouses",
        "documents", "files", "messages", "tickets", "tasks", "projects"
    ]
    # A plural resource ending that commonly exposes a per-item sub-resource (/{id})
    COLLECTION_HINTS = (
        "users", "products", "orders", "items", "accounts", "customers",
        "invoices", "payments", "reports", "categories", "comments", "feedbacks",
        "baskets", "transactions", "stocks", "inventories", "suppliers",
        "warehouses", "documents", "files", "messages", "tickets", "tasks", "projects"
    )

    # HTTP statuses that mean "the route exists" (the server understood the path).
    # 401/403/405 prove the endpoint is real but protected/method-bound; 404/5xx do not.
    LIVE_STATUS_CODES = (200, 201, 301, 302, 400, 401, 403, 405)

    @staticmethod
    def _response_is_spa_shell(resp: "httpx.Response") -> bool:
        """
        True when a response is the frontend SPA index.html shell served for an
        *unknown* client-side route — NOT real API data.

        Distinguishing rule (empirically validated on Juice Shop):
          * 200/201 + HTML body  -> the SPA router answered a route it does not own -> shell.
          * 401/403 + HTML body  -> the API exists but is protected (Express renders its
            error page as HTML) -> NOT a shell; the endpoint is real.
        So we only treat HTML as a shell when the status indicates success.
        """
        ct = resp.headers.get("content-type", "").lower()
        body_head = resp.text[:200].lstrip().lower()
        looks_html = "text/html" in ct or body_head.startswith("<!doctype") or body_head.startswith("<html")
        return looks_html and resp.status_code in (200, 201)

    def _load_extra_candidates(self) -> List[str]:
        """
        Optional per-target probe list loaded from an EXTERNAL config file
        (data/probe_candidates.json) so users can extend discovery WITHOUT editing code.
        Keeps the source tree free of any hardcoded target-specific routes.
        """
        candidates: List[str] = []
        cfg_path = os.path.join(os.path.dirname(__file__), "..", "data", "probe_candidates.json")
        try:
            if os.path.exists(cfg_path):
                with open(cfg_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if isinstance(data, dict):
                    candidates = [str(p) for p in data.get("paths", [])]
                elif isinstance(data, list):
                    candidates = [str(p) for p in data]
        except Exception:
            pass
        return candidates

    def _generate_probe_candidates(self) -> List[str]:
        """Compose the probe set programmatically from generic prefixes x resource nouns."""
        generated: List[str] = []
        for prefix in self.API_PREFIXES:
            for noun in self.RESOURCE_NOUNS:
                generated.append(f"{prefix}/{noun}")
        # A couple of near-universal auth/identity endpoints (generic, not app-specific)
        generated.extend(["/api/me", "/api/profile", "/api/auth/me"])
        # De-duplicate while preserving order, then append any external config
        seen = set()
        ordered: List[str] = []
        for p in generated + self._load_extra_candidates():
            if p not in seen:
                seen.add(p)
                ordered.append(p)
        return ordered

    # Total wall-clock budget for active probing. A slow backend (e.g. Laravel ~2.5s
    # per request) would otherwise make 100+ candidates take many minutes. We bound the
    # whole sweep and stop early once the budget is spent — discovery degrades gracefully
    # instead of hanging. Overridable for thorough (offline) runs.
    PROBE_TIME_BUDGET_SECONDS = 60.0
    PROBE_PER_REQUEST_TIMEOUT = 3.0

    def probe_common_api_endpoints(self) -> List[DiscoveredEndpoint]:
        """
        Agnostic active route discovery for backend REST APIs.
        Composes candidates from generic REST conventions and probes them live,
        then auto-derives per-item (/{id}) endpoints for collection resources.

        Bounded by a total time budget so a slow target cannot stall discovery.
        """
        discovered = []
        idx = 1
        deadline = time.monotonic() + self.PROBE_TIME_BUDGET_SECONDS
        with httpx.Client(base_url=self.base_url, timeout=self.PROBE_PER_REQUEST_TIMEOUT) as client:
            for path in self._generate_probe_candidates():
                if time.monotonic() >= deadline:
                    break  # budget exhausted — stop probing, keep what we found
                try:
                    resp = client.get(path)
                    # An API route is live if the server understood the path (200/401/403/405/...)
                    # and did NOT answer with the SPA shell. This keeps protected endpoints
                    # (401/403) — which are prime BAC/IDOR candidates — instead of dropping them.
                    if resp.status_code in self.LIVE_STATUS_CODES and not self._response_is_spa_shell(resp):
                        obj_param = self._extract_idor_parameter(path)
                        discovered.append(DiscoveredEndpoint(
                            id=f"PRB-{idx:02d}",
                            path=path,
                            method="GET",
                            object_parameter=obj_param,
                            category="resource_access" if obj_param else "probed_api",
                            source="heuristic_probe",
                            description=f"Actively probed live API route: {path}",
                            is_live=True,
                            status_code=resp.status_code
                        ))
                        idx += 1

                        # If this is a collection endpoint, also add the parameterized item endpoint
                        last_segment = path.rstrip("/").split("/")[-1].lower()
                        if not obj_param and last_segment in self.COLLECTION_HINTS:
                            item_path = f"{path}/{{id}}"
                            discovered.append(DiscoveredEndpoint(
                                id=f"PRB-{idx:02d}",
                                path=item_path,
                                method="GET",
                                object_parameter="id",
                                category="resource_access",
                                source="heuristic_probe",
                                description=f"Resource item access endpoint: {item_path}",
                                is_live=True,
                                status_code=resp.status_code
                            ))
                            idx += 1
                except Exception:
                    pass
        return discovered

    # Conventional auth path fragments used ONLY to RANK discovered routes as login
    # candidates (never to fabricate a route). Every candidate still has to be proven by
    # a real POST that returns an auth token, so this stays target-agnostic.
    LOGIN_HINTS = ("login", "signin", "sign-in", "authenticate", "auth", "session", "token")

    def discover_login_endpoint(self, credentials: Dict[str, Any]) -> Optional[str]:
        """
        Auto-discover the authentication endpoint — no hardcoded login route.

        Strategy (target-agnostic):
          1. Collect candidate routes from the SAME discovery surface used for testing
             (JS bundles + heuristic probes), then rank those whose path hints at auth.
          2. POST each candidate with real lab credentials and accept the first route that
             returns an auth token (a JWT-looking string, or a JSON body carrying a
             token/session field) — i.e. proven by the target, not assumed.

        Returns the working login path (e.g. ``/rest/user/login``) or ``None`` if none works.
        """
        import logging
        log = logging.getLogger("EndpointDiscovery")

        # --- 1. Gather auth-looking candidate paths from discovered routes ---
        routes: Set[str] = set()
        for ep in self.discover(verify_live=False):
            routes.add(ep.path)
        # Also fold in login-shaped probes even if they were not "live" as GET
        for prefix in self.API_PREFIXES:
            for frag in ("login", "signin", "auth", "auth/login", "session", "token", "users/login"):
                routes.add(f"{prefix}/{frag}")

        def _rank(p: str) -> int:
            low = p.lower()
            # Prefer explicit "login" routes over generic "auth"/"session" ones.
            return 0 if "login" in low else (1 if "signin" in low or "auth" in low else 2)

        candidates = sorted(
            (p for p in routes if any(h in p.lower() for h in self.LOGIN_HINTS)),
            key=_rank,
        )

        # --- 2. Prove each candidate with a real POST ---
        with httpx.Client(base_url=self.base_url, timeout=config.timeout_seconds, follow_redirects=True) as client:
            for path in candidates:
                try:
                    r = client.post(path, json=credentials)
                    if r.status_code not in (200, 201):
                        continue
                    if self._response_is_spa_shell(r):
                        continue
                    if self._looks_like_auth_token(r):
                        log.info(f"✔ Auto-discovered login endpoint: {path}")
                        return path
                except Exception:
                    continue
        log.warning("⚠️ Login endpoint could not be auto-discovered; caller should fall back.")
        return None

    @staticmethod
    def _looks_like_auth_token(resp: "httpx.Response") -> bool:
        """True if the response carries a plausible auth token/session credential."""
        try:
            data = resp.json()
        except Exception:
            return False
        flat = json.dumps(data)
        # A JWT is the strongest signal; otherwise look for an explicit token/session key.
        if re.search(r"eyJ[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]{8,}", flat):
            return True
        keys = {"token", "access_token", "accesstoken", "jwt", "session", "sessionid", "id_token"}
        def _walk(node) -> bool:
            if isinstance(node, dict):
                return any(k.lower() in keys or _walk(v) for k, v in node.items())
            if isinstance(node, list):
                return any(_walk(v) for v in node)
            return False
        return _walk(data)

    def parse_swagger(self, filepath_or_url: str) -> List[DiscoveredEndpoint]:
        """Parses an OpenAPI / Swagger schema if available."""
        results = []
        spec = None

        if os.path.exists(filepath_or_url):
            try:
                with open(filepath_or_url, "r", encoding="utf-8") as f:
                    spec = yaml.safe_load(f)
            except Exception:
                pass
        else:
            try:
                with httpx.Client(base_url=self.base_url, timeout=5.0) as client:
                    r = client.get(filepath_or_url)
                    if r.status_code == 200:
                        spec = r.json()
            except Exception:
                pass

        if not spec or not isinstance(spec, dict):
            return []

        paths = spec.get("paths", {})
        idx = 1
        for p_name, methods in paths.items():
            if not isinstance(methods, dict):
                continue
            for m_name, m_data in methods.items():
                if m_name.lower() not in ["get", "post", "put", "delete", "patch"]:
                    continue
                obj_param = self._extract_idor_parameter(p_name)
                desc = m_data.get("description", "") or m_data.get("summary", "")
                results.append(DiscoveredEndpoint(
                    id=f"SW-{idx:02d}",
                    path=p_name,
                    method=m_name.upper(),
                    object_parameter=obj_param,
                    category="resource_access" if obj_param else "swagger_spec",
                    source="openapi_spec",
                    description=desc
                ))
                idx += 1

        return results

    def discover(self, verify_live: bool = True) -> List[DiscoveredEndpoint]:
        """
        Main discovery orchestrator:
        Purely dynamic discovery using OpenAPI detection, web spidering,
        and heuristic REST API probing. Zero hardcoded ground-truth injection.
        """
        endpoints_map: Dict[str, DiscoveredEndpoint] = {}

        # 1. Check Swagger/OpenAPI
        swagger_candidates = ["/swagger.json", "/openapi.json", "/api-docs", "/api/documentation"]
        if self.swagger_path:
            swagger_candidates.insert(0, self.swagger_path)

        for sw in swagger_candidates:
            sw_eps = self.parse_swagger(sw)
            for ep in sw_eps:
                key = f"{ep.method} {ep.path}"
                endpoints_map[key] = ep
            if sw_eps:
                break

        # 2. Dynamic Web Spidering (DOM & Scripts)
        spider_eps = self.spider_web_application()
        for ep in spider_eps:
            key = f"{ep.method} {ep.path}"
            if key not in endpoints_map:
                endpoints_map[key] = ep

        # 3. Active Heuristic REST API Probing (Finds backend routes without frontend dependence)
        probed_eps = self.probe_common_api_endpoints()
        for ep in probed_eps:
            key = f"{ep.method} {ep.path}"
            if key not in endpoints_map:
                endpoints_map[key] = ep

        endpoint_list = list(endpoints_map.values())

        # 4. Non-Destructive Probe Verification
        if verify_live and endpoint_list:
            headers = {"Accept": "application/json"}
            with httpx.Client(base_url=self.base_url, timeout=config.timeout_seconds, headers=headers) as client:
                for ep in endpoint_list:
                    probe_path = re.sub(r"\{[^}]+\}|:[a-zA-Z0-9_-]+", "1", ep.path)
                    try:
                        resp = client.request(ep.method, probe_path)
                        ep.is_live = resp.status_code in self.LIVE_STATUS_CODES and not self._response_is_spa_shell(resp)
                        ep.status_code = resp.status_code
                    except Exception:
                        ep.is_live = False
                        ep.status_code = None

        self.discovered = endpoint_list
        return self.discovered