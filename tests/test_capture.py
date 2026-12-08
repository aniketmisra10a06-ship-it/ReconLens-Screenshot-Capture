"""Exercises the real dual-fetch capture path (requests probe + Selenium render) against the bundled
demo site. These are the slowest tests in the suite since each one drives a genuine headless browser.
"""

from __future__ import annotations

from reconlens import capture
from reconlens.models import Target


def test_screenshot_filename_is_stable_and_safe():
    name_a = capture.screenshot_filename("http://example.com/a?b=c")
    name_b = capture.screenshot_filename("http://example.com/a?b=c")
    name_c = capture.screenshot_filename("http://example.com/other")
    assert name_a == name_b
    assert name_a != name_c
    assert name_a.endswith(".png")
    assert all(ch.isalnum() or ch == "." for ch in name_a)


def test_probe_http_against_demo_site(demo_site):
    result = capture.probe_http(demo_site + "/blog/", timeout=10, insecure=False, user_agent="")
    assert result["status"] == 200
    assert not result["error"]
    assert "wp-content" in result["body"] or "WordPress" in result["body"]


def test_probe_http_follows_redirect(demo_site):
    result = capture.probe_http(demo_site + "/redirect", timeout=10, insecure=False, user_agent="")
    assert result["status"] == 200
    assert result["final_url"] == demo_site + "/index.html"


def test_probe_http_reports_404(demo_site):
    result = capture.probe_http(demo_site + "/does-not-exist", timeout=10, insecure=False, user_agent="")
    assert result["status"] == 404


def test_probe_http_unreachable_host_sets_error():
    result = capture.probe_http("http://127.0.0.1:1", timeout=2, insecure=False, user_agent="")
    assert result["status"] is None
    assert result["error"]


def test_render_and_screenshot_against_demo_site(demo_site, chrome_driver, tmp_path):
    out = capture.render_and_screenshot(chrome_driver, demo_site + "/jenkins/", tmp_path, timeout=10)
    assert out["title"] == "Dashboard [Jenkins]"
    assert not out["error"]
    assert out["screenshot"]
    assert (tmp_path / "screenshots" / out["screenshot"]).exists()


def test_render_and_screenshot_unreachable_does_not_crash(chrome_driver, tmp_path):
    """Chrome doesn't raise for a refused connection the way `requests` does - it renders its own
    neutral error page - so this just has to come back with a well-formed dict, not blow up."""
    out = capture.render_and_screenshot(chrome_driver, "http://127.0.0.1:1/", tmp_path, timeout=3)
    assert "title" in out
    assert "error" in out


def test_capture_target_full_pipeline_on_phpmyadmin(demo_site, chrome_driver, tmp_path):
    target = Target(url=demo_site + "/phpmyadmin/")
    result = capture.capture_target(chrome_driver, target, tmp_path, timeout=10)
    assert result.ok
    assert result.title == "phpMyAdmin"
    assert "phpMyAdmin" in result.technologies
    assert result.is_admin_panel
    assert result.admin_panel_name == "phpMyAdmin"
    assert result.is_login  # has a password field
    assert result.risk_score >= 55
    assert result.screenshot


def test_capture_target_plain_page_is_not_flagged(demo_site, chrome_driver, tmp_path):
    target = Target(url=demo_site + "/index.html")
    result = capture.capture_target(chrome_driver, target, tmp_path, timeout=10)
    assert result.ok
    assert not result.is_admin_panel
    assert not result.is_login
    assert result.risk_score == 0


def test_capture_target_directory_listing(demo_site, chrome_driver, tmp_path):
    target = Target(url=demo_site + "/backup/")
    result = capture.capture_target(chrome_driver, target, tmp_path, timeout=10)
    assert result.ok
    assert result.has_directory_listing
    assert result.risk_score >= 30


def test_capture_target_does_not_persist_raw_html(demo_site, chrome_driver, tmp_path):
    """Result objects must never carry the raw page source - only derived fields - to keep results.json
    small at hundreds-of-targets scale."""
    target = Target(url=demo_site + "/blog/")
    result = capture.capture_target(chrome_driver, target, tmp_path, timeout=10)
    assert not hasattr(result, "html")
    assert not hasattr(result, "page_source")
