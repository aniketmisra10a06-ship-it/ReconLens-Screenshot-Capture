from __future__ import annotations

from reconlens import pipeline
from reconlens.models import Result


def test_parse_targets_skips_blank_and_comment_lines(tmp_path):
    f = tmp_path / "targets.txt"
    f.write_text("\n# a comment\nhttp://a.example\n\nb.example some-label\n   \n")
    targets = pipeline.parse_targets(f)
    assert [t.url for t in targets] == ["http://a.example", "http://b.example"]
    assert targets[1].label == "some-label"


def test_parse_targets_adds_http_scheme_when_missing(tmp_path):
    f = tmp_path / "targets.txt"
    f.write_text("example.com\n")
    targets = pipeline.parse_targets(f)
    assert targets[0].url == "http://example.com"


def test_parse_targets_preserves_explicit_https_scheme(tmp_path):
    f = tmp_path / "targets.txt"
    f.write_text("https://example.com\n")
    targets = pipeline.parse_targets(f)
    assert targets[0].url == "https://example.com"


def test_parse_targets_dedupes_by_url(tmp_path):
    f = tmp_path / "targets.txt"
    f.write_text("http://a.example\nhttp://a.example other-label\n")
    targets = pipeline.parse_targets(f)
    assert len(targets) == 1


def test_save_and_load_results_round_trip(tmp_path):
    results = [
        Result(url="http://a", status=200, title="A", technologies=["nginx"], risk_score=10, risk_reasons=["x"]),
        Result(url="http://b", status=404, error="not found"),
    ]
    path = tmp_path / "results.json"
    pipeline.save_results(results, path)
    loaded = pipeline.load_results(path)
    assert len(loaded) == 2
    assert loaded[0].url == "http://a"
    assert loaded[0].technologies == ["nginx"]
    assert loaded[1].error == "not found"


def test_full_pipeline_run_against_demo_site(demo_site, tmp_path):
    from reconlens.demo import write_demo_targets_file

    targets_file = write_demo_targets_file(demo_site, tmp_path / "targets.txt")
    out_dir = tmp_path / "out"
    results = pipeline.run(targets_file, out_dir, concurrency=2, timeout=10)

    assert len(results) == 12  # len(DEMO_PATHS)
    assert (out_dir / "results.json").exists()
    # sorted by risk score, descending
    scores = [r.risk_score for r in results]
    assert scores == sorted(scores, reverse=True)

    by_path = {r.url.rsplit(demo_site, 1)[-1]: r for r in results}
    assert by_path["/phpmyadmin/"].is_admin_panel
    assert by_path["/index.html"].risk_score == 0
    assert by_path["/backup/"].has_directory_listing
    # default1/2/3 should land in the same duplicate group
    groups = {
        by_path["/default1/"].duplicate_group,
        by_path["/default2/"].duplicate_group,
        by_path["/default3/"].duplicate_group,
    }
    assert len(groups) == 1
    assert None not in groups
