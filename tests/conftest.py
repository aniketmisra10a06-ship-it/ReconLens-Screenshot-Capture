"""Shared pytest fixtures.

The real-Selenium tests spin up the bundled demo site on localhost and drive a genuine headless
Chrome against it (same dependency-pinning approach described in docs/TROUBLESHOOTING.md). They're
the slow tests in this suite; everything else is pure-Python and fast.
"""

from __future__ import annotations

import pytest

from reconlens import driver as driver_mod
from reconlens.demo import serve_demo_site


@pytest.fixture(scope="session")
def demo_site():
    with serve_demo_site() as base_url:
        yield base_url


@pytest.fixture(scope="session")
def chrome_driver():
    drv = driver_mod.build_driver(headless=True)
    yield drv
    drv.quit()
