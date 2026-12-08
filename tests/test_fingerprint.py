from __future__ import annotations

from reconlens import fingerprint


def test_wordpress_detected_from_html():
    html = '<div class="wp-content">hi</div><script src="/wp-includes/js/x.js"></script>'
    assert "WordPress" in fingerprint.detect({}, html, [])


def test_nginx_detected_from_header():
    assert "nginx" in fingerprint.detect({"Server": "nginx/1.25.3"}, "", [])


def test_laravel_detected_from_cookie():
    assert "Laravel" in fingerprint.detect({}, "", ["laravel_session"])


def test_jenkins_panel_detected():
    html = '<body class="jenkins-app"><h1>Jenkins</h1></body>'
    found = fingerprint.detect({}, html, [])
    assert "Jenkins" in found


def test_phpmyadmin_panel_detected():
    assert "phpMyAdmin" in fingerprint.detect({}, "<title>phpMyAdmin</title>", [])


def test_grafana_panel_detected():
    assert "Grafana" in fingerprint.detect({}, '<div class="grafana-app">Grafana</div>', [])


def test_no_false_positives_on_plain_page():
    html = "<html><body><h1>Acme Internal Portal</h1><p>nothing notable here</p></body></html>"
    assert fingerprint.detect({}, html, []) == []


def test_panel_results_sorted_before_others():
    html = (
        '<div class="wp-content"></div>'  # cms
        '<script src="jquery.min.js"></script>'  # js-framework
        '<body class="jenkins-app">Jenkins</body>'  # panel
    )
    found = fingerprint.detect({}, html, [])
    assert found.index("Jenkins") < found.index("WordPress") < found.index("jQuery")


def test_panel_names_is_nonempty_and_matches_category():
    assert "Jenkins" in fingerprint.PANEL_NAMES
    assert "phpMyAdmin" in fingerprint.PANEL_NAMES
    assert "WordPress" not in fingerprint.PANEL_NAMES


def test_detect_handles_missing_html_and_cookies_gracefully():
    assert fingerprint.detect({}, "", []) == []
