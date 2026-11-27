"""
Ground-truth file locator.

Ground truth is always target-specific. Historically the repo had a single
``data/ground_truth.json``; as more targets are added, each gets its own file
(e.g. ``ground_truth_js.json`` for OWASP Juice Shop). This helper resolves the right
file without any caller hardcoding a single name, so the engine stays multi-target.

Resolution order:
  1. An explicit path (if given and it exists).
  2. ``data/ground_truth.json`` — legacy single-target name.
  3. Any ``data/ground_truth_*.json`` whose ``base_url`` matches the target.
  4. Any ``data/ground_truth_*.json`` (first, deterministic by name) as a last resort.
"""

from __future__ import annotations

import glob
import json
import os
from typing import Optional


def _normalize_url(url: str) -> str:
    """
    Normalize a base URL for comparison.

    Treats loopback aliases as equivalent (``localhost`` / ``127.0.0.1`` / ``::1`` /
    ``0.0.0.0``) and ignores a trailing slash, so a ground-truth file still matches the
    target regardless of which loopback spelling the caller used.
    """
    u = str(url or "").strip().rstrip("/")
    for alias in ("http://localhost", "http://127.0.0.1", "http://0.0.0.0",
                  "http://[::1]", "https://localhost", "https://127.0.0.1"):
        if u.startswith(alias):
            return "http://loopback" + u[len(alias):]
    return u


def _base_url_of(path: str) -> str:
    try:
        with open(path, "r", encoding="utf-8") as f:
            return str(json.load(f).get("base_url", "")).rstrip("/")
    except Exception:
        return ""


def find_ground_truth(data_dir: str, base_url: Optional[str] = None,
                      explicit: Optional[str] = None) -> Optional[str]:
    """Return the path to the best-matching ground-truth file, or ``None``."""
    if explicit and os.path.exists(explicit):
        return explicit

    legacy = os.path.join(data_dir, "ground_truth.json")
    candidates = sorted(glob.glob(os.path.join(data_dir, "ground_truth_*.json")))

    if base_url:
        target = _normalize_url(base_url)
        # A target-specific file wins when its base_url matches (loopback-tolerant).
        for path in candidates:
            if _normalize_url(_base_url_of(path)) == target:
                return path
        if os.path.exists(legacy) and _normalize_url(_base_url_of(legacy)) == target:
            return legacy
        # No ground truth exists for this specific target — be honest and return None
        # rather than silently scoring against an unrelated target's answer key.
        return None

    # No base_url supplied (e.g. schema/format checks): legacy name, else any file.
    if os.path.exists(legacy):
        return legacy
    return candidates[0] if candidates else None
