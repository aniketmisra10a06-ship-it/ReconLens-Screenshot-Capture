from __future__ import annotations

from reconlens import classify


def test_detect_login_via_password_input():
    html = '<form><input type="password" name="pw"></form>'
    assert classify.detect_login("Sign in", html)


def test_detect_login_via_title_word_and_form():
    assert classify.detect_login("Please Log In", "<form action='x'></form>")


def test_detect_login_false_when_no_form_or_password():
    assert not classify.detect_login("Login tips blog post", "<p>no form here</p>")


def test_detect_directory_listing():
    assert classify.detect_directory_listing("Index of /backup", "")
    assert not classify.detect_directory_listing("Acme Blog", "<p>Index of nothing relevant</p>")


def test_detect_admin_panel_via_known_panel_tech():
    hit, name = classify.detect_admin_panel("http://x/phpmyadmin/", "phpMyAdmin", ["phpMyAdmin"])
    assert hit and name == "phpMyAdmin"


def test_detect_admin_panel_via_url_path_heuristic():
    hit, name = classify.detect_admin_panel("http://x/wp-admin/", "Some Title", [])
    assert hit and name == ""


def test_detect_admin_panel_via_title_heuristic():
    hit, name = classify.detect_admin_panel("http://x/", "Admin Dashboard", [])
    assert hit and name == ""


def test_plain_landing_page_is_not_an_admin_panel():
    """Regression test: a plain page that merely links to internal tools (e.g. /jenkins/, /grafana/)
    must not be misclassified as an admin panel itself just because related panel names appear nearby.
    """
    hit, name = classify.detect_admin_panel("http://x/index.html", "Acme Internal Portal", technologies=[])
    assert not hit
    assert name == ""


def test_score_known_panel_high_value_bonus():
    pts, reasons = classify.score(
        status=200,
        is_login=False,
        is_admin_panel=True,
        admin_panel_name="Jenkins",
        has_directory_listing=False,
        technologies=["Jenkins"],
        error="",
    )
    assert pts == 40 + 15
    assert any("Jenkins" in r for r in reasons)


def test_score_known_panel_without_high_value_bonus():
    pts, _ = classify.score(
        status=200,
        is_login=False,
        is_admin_panel=True,
        admin_panel_name="Grafana",
        has_directory_listing=False,
        technologies=["Grafana"],
        error="",
    )
    assert pts == 40


def test_score_heuristic_admin_without_known_tech():
    pts, reasons = classify.score(
        status=200,
        is_login=False,
        is_admin_panel=True,
        admin_panel_name="",
        has_directory_listing=False,
        technologies=[],
        error="",
    )
    assert pts == 25
    assert reasons


def test_score_login_adds_points():
    pts, reasons = classify.score(
        status=200,
        is_login=True,
        is_admin_panel=False,
        admin_panel_name="",
        has_directory_listing=False,
        technologies=[],
        error="",
    )
    assert pts == 20
    assert "login form detected" in reasons


def test_score_directory_listing_adds_points():
    pts, _ = classify.score(
        status=200,
        is_login=False,
        is_admin_panel=False,
        admin_panel_name="",
        has_directory_listing=True,
        technologies=[],
        error="",
    )
    assert pts == 30


def test_score_401_403_adds_points():
    pts, _ = classify.score(
        status=401,
        is_login=False,
        is_admin_panel=False,
        admin_panel_name="",
        has_directory_listing=False,
        technologies=[],
        error="",
    )
    assert pts == 10


def test_score_5xx_adds_points():
    pts, _ = classify.score(
        status=503,
        is_login=False,
        is_admin_panel=False,
        admin_panel_name="",
        has_directory_listing=False,
        technologies=[],
        error="",
    )
    assert pts == 5


def test_score_caps_at_100():
    pts, _ = classify.score(
        status=401,
        is_login=True,
        is_admin_panel=True,
        admin_panel_name="Jenkins",
        has_directory_listing=True,
        technologies=["Jenkins"],
        error="",
    )
    assert pts == 100


def test_score_ordinary_page_gets_zero_and_a_reason():
    pts, reasons = classify.score(
        status=200,
        is_login=False,
        is_admin_panel=False,
        admin_panel_name="",
        has_directory_listing=False,
        technologies=[],
        error="",
    )
    assert pts == 0
    assert reasons == ["ordinary page, nothing notable detected"]


def test_score_errored_target_gets_no_ordinary_page_reason():
    pts, reasons = classify.score(
        status=None,
        is_login=False,
        is_admin_panel=False,
        admin_panel_name="",
        has_directory_listing=False,
        technologies=[],
        error="connection refused",
    )
    assert pts == 0
    assert reasons == []
