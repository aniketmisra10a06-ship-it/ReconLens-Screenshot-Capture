"""Login-page / admin-panel / directory-listing detection and the risk score used to sort the gallery.

Simple, explainable heuristics on purpose - every signal that contributes to a score is named in
`Result.risk_reasons`, so an analyst can see *why* something was ranked highly rather than trusting a
black-box number.
"""

from __future__ import annotations

import re
from urllib.parse import urlsplit

from .fingerprint import PANEL_NAMES

_PASSWORD_INPUT_RE = re.compile(r"<input[^>]+type\s*=\s*[\"']password[\"']", re.IGNORECASE)
_LOGIN_WORD_RE = re.compile(r"\b(log[\s-]?in|sign[\s-]?in|authentication required)\b", re.IGNORECASE)
_ADMIN_PATH_RE = re.compile(
    r"/(wp-admin|administrator|admin|manage|management|cpanel|webadmin|console|portal|backend|"
    r"control[-_]?panel|dashboard)(/|$)",
    re.IGNORECASE,
)
_ADMIN_TITLE_RE = re.compile(
    r"\b(admin(?:istration)?|dashboard|control panel|management console|login)\b", re.IGNORECASE
)
_DIR_LISTING_RE = re.compile(r"Index of /")

# Panels that are both common and high-impact if left exposed/unauthenticated.
HIGH_VALUE_PANELS = frozenset(
    {
        "Jenkins",
        "GitLab",
        "Kibana",
        "Elasticsearch",
        "phpMyAdmin",
        "Portainer",
        "Adminer",
        "Kubernetes Dashboard",
        "Proxmox VE",
        "Webmin",
    }
)


def detect_login(title: str, html: str) -> bool:
    if _PASSWORD_INPUT_RE.search(html):
        return True
    return bool(_LOGIN_WORD_RE.search(title)) and "<form" in html.lower()


def detect_directory_listing(title: str, html: str) -> bool:
    return bool(_DIR_LISTING_RE.search(title) or _DIR_LISTING_RE.search(html[:4000]))


def detect_admin_panel(url: str, title: str, technologies: list[str]) -> tuple[bool, str]:
    panel_tech = next((t for t in technologies if t in PANEL_NAMES), "")
    if panel_tech:
        return True, panel_tech
    path = urlsplit(url).path
    if _ADMIN_PATH_RE.search(path) or _ADMIN_TITLE_RE.search(title):
        return True, ""
    return False, ""


def score(
    *,
    status: int | None,
    is_login: bool,
    is_admin_panel: bool,
    admin_panel_name: str,
    has_directory_listing: bool,
    technologies: list[str],
    error: str,
) -> tuple[int, list[str]]:
    pts = 0
    reasons: list[str] = []

    if admin_panel_name:
        bonus = 15 if admin_panel_name in HIGH_VALUE_PANELS else 0
        pts += 40 + bonus
        reasons.append(f"known admin/management panel: {admin_panel_name}")
    elif is_admin_panel:
        pts += 25
        reasons.append("looks like an admin panel (URL path or page title)")

    if is_login:
        pts += 20
        reasons.append("login form detected")

    if has_directory_listing:
        pts += 30
        reasons.append("directory listing exposed")

    if status in (401, 403):
        pts += 10
        reasons.append(f"access restricted (HTTP {status}) - may still be worth a closer look")
    elif status and status >= 500:
        pts += 5
        reasons.append(f"server error (HTTP {status})")

    if not error and status and status < 400 and not reasons:
        reasons.append("ordinary page, nothing notable detected")

    return min(pts, 100), reasons
