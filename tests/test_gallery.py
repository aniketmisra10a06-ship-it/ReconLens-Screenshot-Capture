from __future__ import annotations

from reconlens.gallery import build_gallery
from reconlens.models import Result


def test_build_gallery_writes_html_file(tmp_path):
    results = [Result(url="http://a", status=200, title="A")]
    path = build_gallery(results, tmp_path)
    assert path.name == "gallery.html"
    assert path.exists()
    html = path.read_text(encoding="utf-8")
    assert "<!doctype html>" in html.lower()
    assert "ReconLens gallery" in html


def test_build_gallery_escapes_script_close_tag_in_embedded_json(tmp_path):
    """A malicious page title containing a literal </script> must not be able to break out of the
    embedded JSON <script> block and inject markup/script into the gallery page itself."""
    evil_title = "</script><img src=x onerror=alert(1)>"
    results = [Result(url="http://a", status=200, title=evil_title)]
    html = build_gallery(results, tmp_path).read_text(encoding="utf-8")
    assert "</script><img" not in html
    assert "<\\/script" in html


def test_build_gallery_counts_match_results(tmp_path):
    results = [
        Result(url="http://a", status=200, is_admin_panel=True, admin_panel_name="Jenkins"),
        Result(url="http://b", status=200, is_login=True),
        Result(url="http://c", status=500, error="boom"),
        Result(url="http://d", status=200, duplicate_group=0),
        Result(url="http://e", status=200, duplicate_group=0, is_duplicate_of_group_leader=True),
    ]
    html = build_gallery(results, tmp_path).read_text(encoding="utf-8")
    assert "<b>5</b><span>targets scanned</span>" in html
    assert "<b>1</b><span>admin panels</span>" in html
    assert "<b>1</b><span>login pages</span>" in html
    assert "<b>1</b><span>duplicate groups</span>" in html
    assert "<b>1</b><span>errors</span>" in html


def test_build_gallery_includes_scan_url_when_given(tmp_path):
    html = build_gallery([], tmp_path, scan_url="targets.txt").read_text(encoding="utf-8")
    assert "targets.txt" in html


def test_build_gallery_handles_empty_results(tmp_path):
    path = build_gallery([], tmp_path)
    assert path.exists()
    assert "0 targets" in path.read_text(encoding="utf-8")


def test_build_gallery_json_payload_is_valid_and_round_trips(tmp_path):
    import json
    import re

    results = [Result(url="http://a", status=200, title="A", risk_score=42)]
    html = build_gallery(results, tmp_path).read_text(encoding="utf-8")
    m = re.search(r'<script type="application/json" id="data">(.*?)</script>', html, re.DOTALL)
    assert m
    payload = json.loads(m.group(1).replace("<\\/script", "</script"))
    assert payload[0]["url"] == "http://a"
    assert payload[0]["risk_score"] == 42
