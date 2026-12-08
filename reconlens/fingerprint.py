"""A small, dependency-free technology fingerprinter (a miniature Wappalyzer).

Each signature matches on response headers, the rendered HTML, and/or cookie names. Signatures tagged
"panel" are known admin/management interfaces (Jenkins, Grafana, phpMyAdmin, ...) and feed directly into
`classify.py`'s admin-panel detection, in addition to the title/URL heuristics there.
"""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Signature:
    name: str
    category: str  # "cms" | "web-server" | "language" | "js-framework" | "analytics" | "panel" | "database"
    header: tuple[str, re.Pattern] | None = None  # (header name, value regex)
    html: re.Pattern | None = None
    cookie: re.Pattern | None = None


def _h(name: str, pattern: str) -> tuple[str, re.Pattern]:
    return (name.lower(), re.compile(pattern, re.IGNORECASE))


def _re(pattern: str) -> re.Pattern:
    return re.compile(pattern, re.IGNORECASE)


SIGNATURES: list[Signature] = [
    # --- web servers
    Signature("nginx", "web-server", header=_h("server", r"nginx")),
    Signature("Apache", "web-server", header=_h("server", r"apache")),
    Signature("Microsoft IIS", "web-server", header=_h("server", r"microsoft-iis")),
    Signature("Cloudflare", "web-server", header=_h("server", r"cloudflare")),
    Signature("Gunicorn", "web-server", header=_h("server", r"gunicorn")),
    Signature("Werkzeug", "web-server", header=_h("server", r"werkzeug")),
    # --- languages / frameworks
    Signature("PHP", "language", header=_h("x-powered-by", r"php")),
    Signature("ASP.NET", "language", header=_h("x-powered-by", r"asp\.net")),
    Signature("Express", "language", header=_h("x-powered-by", r"express")),
    Signature("Django", "language", html=_re(r"csrfmiddlewaretoken")),
    Signature("Laravel", "language", cookie=_re(r"^laravel_session$")),
    Signature("Ruby on Rails", "language", cookie=_re(r"_session_id")),
    # --- CMS
    Signature("WordPress", "cms", html=_re(r"wp-content|wp-includes|/wp-json/")),
    Signature("Joomla", "cms", html=_re(r"/media/jui/|joomla")),
    Signature("Drupal", "cms", html=_re(r"drupal\.js|sites/default/files|data-drupal-")),
    Signature("Ghost", "cms", html=_re(r"ghost-sdk|content=\"ghost")),
    Signature("Magento", "cms", html=_re(r"mage/cookies|magento")),
    # --- js frameworks
    Signature("React", "js-framework", html=_re(r"__next_f|data-reactroot|react-dom")),
    Signature("Angular", "js-framework", html=_re(r"ng-version|ng-app")),
    Signature("Vue.js", "js-framework", html=_re(r"data-v-app|__vue__|vue\.js")),
    Signature("jQuery", "js-framework", html=_re(r"jquery(?:\.min)?\.js")),
    Signature("Bootstrap", "js-framework", html=_re(r"bootstrap(?:\.min)?\.css|bootstrap(?:\.bundle)?\.js")),
    # --- analytics
    Signature("Google Analytics", "analytics", html=_re(r"google-analytics\.com|gtag\(")),
    Signature("Google Tag Manager", "analytics", html=_re(r"googletagmanager\.com")),
    # --- databases / infra surfaced via error banners
    Signature("MySQL", "database", html=_re(r"mysqli?_(?:connect|query|fetch)")),
    Signature("PostgreSQL", "database", html=_re(r"pg_query|PostgreSQL error")),
    # --- known admin / management panels ("panel" category -> admin-panel signal in classify.py)
    Signature("Jenkins", "panel", html=_re(r"jenkins-|/jenkins/|Dashboard \[Jenkins\]")),
    Signature("Grafana", "panel", html=_re(r"grafana|/public/build/runtime")),
    Signature("Kibana", "panel", html=_re(r"kbn-injected-metadata|kibana")),
    Signature("Elasticsearch", "panel", html=_re(r"\"cluster_name\"\s*:|You Know, for Search")),
    Signature("phpMyAdmin", "panel", html=_re(r"phpmyadmin")),
    Signature("GitLab", "panel", html=_re(r"gitlab|data-page=\"projects:")),
    Signature("Portainer", "panel", html=_re(r"portainer")),
    Signature("Webmin", "panel", html=_re(r"webmin")),
    Signature("cPanel", "panel", html=_re(r"cpanel")),
    Signature("Plesk", "panel", html=_re(r"plesk")),
    Signature("Tomcat Manager", "panel", html=_re(r"Tomcat Web Application Manager|Apache Tomcat/")),
    Signature("Apache Tomcat", "panel", header=_h("server", r"tomcat")),
    Signature("pfSense", "panel", html=_re(r"pfsense")),
    Signature("Kubernetes Dashboard", "panel", html=_re(r"kubernetes dashboard")),
    Signature("Proxmox VE", "panel", html=_re(r"proxmox virtual environment")),
    Signature("Adminer", "panel", html=_re(r"adminer")),
    Signature("Prometheus", "panel", html=_re(r"prometheus time series collection")),
]

PANEL_NAMES = frozenset(s.name for s in SIGNATURES if s.category == "panel")


def detect(headers: dict[str, str], html: str, cookies: list[str]) -> list[str]:
    """Returns matched technology names, most distinctive (panels/CMS) first."""
    lower_headers = {k.lower(): v for k, v in headers.items()}
    found: list[str] = []
    for sig in SIGNATURES:
        hit = False
        if sig.header:
            name, pattern = sig.header
            hit = bool(pattern.search(lower_headers.get(name, "")))
        if not hit and sig.html and html:
            hit = bool(sig.html.search(html))
        if not hit and sig.cookie and cookies:
            hit = any(sig.cookie.search(c) for c in cookies)
        if hit:
            found.append(sig.name)
    priority = {"panel": 0, "cms": 1}
    return sorted(found, key=lambda n: priority.get(_category_of(n), 2))


def _category_of(name: str) -> str:
    for sig in SIGNATURES:
        if sig.name == name:
            return sig.category
    return ""
