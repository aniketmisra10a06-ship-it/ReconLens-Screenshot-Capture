from __future__ import annotations

import json

import pytest

from reconlens import cli, config


@pytest.fixture(autouse=True)
def _isolated_home(tmp_path, monkeypatch):
    """Every test gets its own fake $RECONLENS_HOME so the acknowledgement gate starts unacknowledged
    and tests never touch the real one."""
    home = tmp_path / "home"
    monkeypatch.setattr(config, "HOME", home)
    monkeypatch.setattr(config, "ACK_PATH", home / "acknowledged")
    yield


def test_validate_counts_targets(tmp_path, capsys):
    f = tmp_path / "targets.txt"
    f.write_text("a.example\nb.example\n# comment\n")
    rc = cli.main(["validate", str(f)])
    assert rc == 0
    assert "2 valid target(s)" in capsys.readouterr().out


def test_version_flag(capsys):
    with pytest.raises(SystemExit) as exc:
        cli.main(["--version"])
    assert exc.value.code == 0
    assert "reconlens" in capsys.readouterr().out


def test_scan_without_ack_and_non_interactive_refuses(tmp_path, monkeypatch):
    monkeypatch.setattr("sys.stdin.isatty", lambda: False)
    f = tmp_path / "targets.txt"
    f.write_text("http://127.0.0.1:1\n")
    rc = cli.main(["scan", str(f), "--out", str(tmp_path / "out")])
    assert rc == 2
    assert not config.acknowledged()


def test_scan_with_yes_flag_acknowledges_and_persists(tmp_path):
    assert not config.acknowledged()
    f = tmp_path / "targets.txt"
    f.write_text("http://127.0.0.1:9/nope\n")
    cli.main(["scan", str(f), "--out", str(tmp_path / "out"), "--yes", "--timeout", "2", "--concurrency", "1"])
    assert config.acknowledged()


def test_demo_command_requires_no_acknowledgement(tmp_path, monkeypatch):
    """The bundled demo never touches a real target, so it should run without the ack gate."""
    monkeypatch.setattr("sys.stdin.isatty", lambda: False)
    rc = cli.main(["demo", "--out", str(tmp_path / "demo-out"), "--concurrency", "2", "--timeout", "10"])
    assert rc == 0
    assert not config.acknowledged()
    assert (tmp_path / "demo-out" / "results.json").exists()
    assert (tmp_path / "demo-out" / "gallery.html").exists()


def test_report_rebuilds_gallery_from_saved_results(tmp_path):
    results_path = tmp_path / "results.json"
    results_path.write_text(
        json.dumps(
            [
                {"url": "http://a", "status": 200, "title": "A"},
            ]
        )
    )
    rc = cli.main(["report", "--results", str(results_path), "--out", str(tmp_path / "out"), "--url", "http://a"])
    assert rc == 0
    assert (tmp_path / "out" / "gallery.html").exists()
