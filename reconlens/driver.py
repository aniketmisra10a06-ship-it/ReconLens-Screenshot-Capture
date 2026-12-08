"""Builds a headless Chrome WebDriver. Driver-path resolution is the single most common Selenium pain point
(a chromedriver build must match the installed Chrome build almost exactly), so this is deliberately explicit
and layered rather than magic.
"""

from __future__ import annotations

import logging
import os
import shutil

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service

logging.getLogger("selenium").setLevel(logging.WARNING)


class DriverSetupError(RuntimeError):
    pass


def resolve_chromedriver_path(explicit: str | None = None) -> str | None:
    """In order: an explicit path/--chromedriver flag, the RECONLENS_CHROMEDRIVER env var, the
    `chromedriver-py` package (if installed – it ships a version-pinned binary with no network call,
    which is the most reliable option in a sandboxed or offline environment), then a `chromedriver` on
    PATH. Returning None lets Selenium Manager try to resolve/download one itself as a last resort.
    """
    if explicit:
        return explicit
    env = os.environ.get("RECONLENS_CHROMEDRIVER")
    if env:
        return env
    try:
        import chromedriver_py

        return chromedriver_py.binary_path
    except ImportError:
        pass
    return shutil.which("chromedriver")


def build_options(
    *,
    headless: bool = True,
    window: tuple[int, int] = (1366, 900),
    insecure: bool = False,
    user_agent: str | None = None,
    proxy: str | None = None,
    chrome_binary: str | None = None,
) -> Options:
    opts = Options()
    if headless:
        opts.add_argument("--headless=new")
    opts.add_argument(f"--window-size={window[0]},{window[1]}")
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-dev-shm-usage")
    opts.add_argument("--disable-gpu")
    opts.add_argument("--disable-notifications")
    opts.add_argument("--disable-popup-blocking")
    opts.add_argument("--disable-extensions")
    opts.add_argument("--mute-audio")
    opts.add_argument("--hide-scrollbars")
    if insecure:
        # Recon targets routinely present self-signed/expired certs; this is the explicit, named opt-in.
        opts.add_argument("--ignore-certificate-errors")
    if user_agent:
        opts.add_argument(f"--user-agent={user_agent}")
    if proxy:
        opts.add_argument(f"--proxy-server={proxy}")
    if chrome_binary:
        opts.binary_location = chrome_binary
    opts.set_capability("pageLoadStrategy", "eager")  # don't wait for every subresource/analytics script
    return opts


def build_driver(
    *,
    headless: bool = True,
    window: tuple[int, int] = (1366, 900),
    insecure: bool = False,
    user_agent: str | None = None,
    proxy: str | None = None,
    chromedriver_path: str | None = None,
    chrome_binary: str | None = None,
    page_load_timeout: float = 15.0,
) -> webdriver.Chrome:
    opts = build_options(
        headless=headless,
        window=window,
        insecure=insecure,
        user_agent=user_agent,
        proxy=proxy,
        chrome_binary=chrome_binary,
    )
    driver_path = resolve_chromedriver_path(chromedriver_path)
    try:
        service = Service(executable_path=driver_path) if driver_path else Service()
        driver = webdriver.Chrome(service=service, options=opts)
    except Exception as exc:  # noqa: BLE001 - surfaced as one actionable error, see docs/TROUBLESHOOTING.md
        raise DriverSetupError(
            f"could not start Chrome via Selenium ({exc}). This is almost always a Chrome/chromedriver "
            "version mismatch - see docs/TROUBLESHOOTING.md for how to pin a matching driver."
        ) from exc
    driver.set_page_load_timeout(page_load_timeout)
    driver.set_script_timeout(page_load_timeout)
    return driver
