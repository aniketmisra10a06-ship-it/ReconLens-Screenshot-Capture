from __future__ import annotations

import os

from reconlens import driver as driver_mod


def test_resolve_explicit_wins_over_everything(monkeypatch):
    monkeypatch.setenv("RECONLENS_CHROMEDRIVER", "/env/path")
    assert driver_mod.resolve_chromedriver_path("/explicit/path") == "/explicit/path"


def test_resolve_env_var_used_when_no_explicit(monkeypatch):
    monkeypatch.setenv("RECONLENS_CHROMEDRIVER", "/env/path")
    assert driver_mod.resolve_chromedriver_path() == "/env/path"


def test_resolve_falls_back_to_chromedriver_py(monkeypatch):
    monkeypatch.delenv("RECONLENS_CHROMEDRIVER", raising=False)
    assert driver_mod.resolve_chromedriver_path() == driver_mod.resolve_chromedriver_path()
    # chromedriver-py is a declared dependency, so in this environment it should resolve to a real file.
    import chromedriver_py

    assert driver_mod.resolve_chromedriver_path() == chromedriver_py.binary_path
    assert os.path.exists(chromedriver_py.binary_path)


def test_build_options_sets_headless_flag():
    opts = driver_mod.build_options(headless=True)
    assert "--headless=new" in opts.arguments


def test_build_options_headed_omits_headless_flag():
    opts = driver_mod.build_options(headless=False)
    assert "--headless=new" not in opts.arguments


def test_build_options_insecure_adds_ignore_cert_flag():
    assert any("ignore-certificate-errors" in a for a in driver_mod.build_options(insecure=True).arguments)
    assert not any("ignore-certificate-errors" in a for a in driver_mod.build_options(insecure=False).arguments)


def test_build_options_window_size():
    opts = driver_mod.build_options(window=(800, 600))
    assert "--window-size=800,600" in opts.arguments


def test_build_driver_real_chrome_starts_and_quits():
    drv = driver_mod.build_driver(headless=True)
    try:
        drv.get("data:text/html,<title>hello</title>")
        assert drv.title == "hello"
    finally:
        drv.quit()
