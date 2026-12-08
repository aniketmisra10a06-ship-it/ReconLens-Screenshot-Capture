"""Per-URL capture: an HTTP probe (status/headers/cookies, via `requests`) plus a real browser render and
screenshot (via Selenium). Two separate fetches on purpose - `requests` gives true HTTP semantics (status
code, raw headers) that a browser deliberately hides from page JavaScript, while Selenium gives the
*rendered* result (JS redirects, client-side apps, the actual pixels). Recon tools in this space (EyeWitness,
Aquatone, gowitness) all combine the two for the same reason.
"""

from __future__ import annotations

import hashlib
import time
from pathlib import Path
from urllib.parse import urlsplit

import requests
from selenium.common.exceptions import TimeoutException, WebDriverException
from selenium.webdriver.remote.webdriver import WebDriver

from . import classify, fingerprint
from .models import Result, Target

MAX_BODY_BYTES = 2 * 1024 * 1024
DEFAULT_UA = "Mozilla/5.0 (X11; Linux x86_64) ReconLens/{version} (+https://github.com/YOUR-USERNAME/reconlens)"


def screenshot_filename(url: str) -> str:
    return hashlib.sha1(url.encode("utf-8")).hexdigest()[:16] + ".png"


def probe_http(url: str, *, timeout: float, insecure: bool, user_agent: str) -> dict:
    """Best-effort HTTP metadata. Failure here is not fatal - Selenium may still render the page."""
    try:
        resp = requests.get(
            url,
            timeout=timeout,
            verify=not insecure,
            allow_redirects=True,
            stream=True,
            headers={"User-Agent": user_agent},
        )
        body = next(resp.iter_content(MAX_BODY_BYTES), b"")
        resp.close()
        return {
            "status": resp.status_code,
            "headers": dict(resp.headers),
            "cookies": [c.name for c in resp.cookies],
            "final_url": resp.url,
            "body": body.decode(resp.encoding or "utf-8", errors="replace"),
            "error": "",
        }
    except requests.RequestException as exc:
        return {"status": None, "headers": {}, "cookies": [], "final_url": url, "body": "", "error": str(exc)}


def render_and_screenshot(driver: WebDriver, url: str, out_dir: Path, *, timeout: float) -> dict:
    """Navigate with Selenium, grab the rendered title/HTML, and save a screenshot regardless of whether
    the page fully finished loading (a slow/hanging page is itself a useful recon signal, not a reason to
    give up on the pixels already painted).
    """
    t0 = time.monotonic()
    error = ""
    try:
        driver.get(url)
    except TimeoutException:
        error = "page load timed out"
    except WebDriverException as exc:
        return {"final_url": url, "title": "", "page_source": "", "load_ms": 0, "error": _clean(str(exc))}

    load_ms = int((time.monotonic() - t0) * 1000)
    try:
        final_url = driver.current_url
        title = driver.title
        page_source = driver.page_source
    except WebDriverException as exc:
        return {"final_url": url, "title": "", "page_source": "", "load_ms": load_ms, "error": _clean(str(exc))}

    shots_dir = out_dir / "screenshots"
    shots_dir.mkdir(parents=True, exist_ok=True)
    filename = screenshot_filename(url)
    try:
        driver.save_screenshot(str(shots_dir / filename))
    except WebDriverException as exc:
        error = error or f"screenshot failed: {_clean(str(exc))}"
        filename = ""

    return {
        "final_url": final_url,
        "title": title,
        "page_source": page_source,
        "load_ms": load_ms,
        "error": error,
        "screenshot": filename,
    }


def _clean(msg: str) -> str:
    return msg.splitlines()[0][:200] if msg else ""


def capture_target(
    driver: WebDriver,
    target: Target,
    out_dir: Path,
    *,
    timeout: float = 15.0,
    insecure: bool = False,
    user_agent: str = "",
) -> Result:
    ua = user_agent or DEFAULT_UA.format(version="0.1.0")
    probe = probe_http(target.url, timeout=timeout, insecure=insecure, user_agent=ua)
    render = render_and_screenshot(driver, target.url, out_dir, timeout=timeout)

    status = probe["status"]
    final_url = render["final_url"] or probe["final_url"] or target.url
    # requests failed outright (DNS/connection refused) but the browser still rendered something (e.g. a
    # captive portal or a local proxy only Chrome is configured for) - surface that combination honestly.
    error = render["error"] or (probe["error"] if status is None and not render.get("screenshot") else "")

    title = render.get("title", "") or ""
    # Prefer the browser-rendered HTML (reflects JS-built content); fall back to the raw HTTP body if the
    # render failed outright. Neither is persisted on Result - only what's derived from it below.
    html = render.get("page_source") or probe.get("body") or ""
    technologies = fingerprint.detect(probe["headers"], html, probe["cookies"])
    is_login = classify.detect_login(title, html)
    has_listing = classify.detect_directory_listing(title, html)
    is_admin, admin_name = classify.detect_admin_panel(final_url, title, technologies)
    risk_score, risk_reasons = classify.score(
        status=status,
        is_login=is_login,
        is_admin_panel=is_admin,
        admin_panel_name=admin_name,
        has_directory_listing=has_listing,
        technologies=technologies,
        error=error,
    )

    return Result(
        url=target.url,
        final_url=final_url,
        status=status,
        title=title,
        screenshot=render.get("screenshot", "") or "",
        load_ms=render.get("load_ms", 0),
        headers=probe["headers"],
        cookies=probe["cookies"],
        error=error,
        technologies=technologies,
        is_login=is_login,
        is_admin_panel=is_admin,
        admin_panel_name=admin_name,
        has_directory_listing=has_listing,
        risk_score=risk_score,
        risk_reasons=risk_reasons,
    )


def host_of(url: str) -> str:
    return urlsplit(url).netloc
