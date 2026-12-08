"""Serves the bundled fictional demo site on localhost, so the whole pipeline (real Selenium capture,
fingerprinting, dedupe, gallery) can be exercised with no real target and no internet access.
"""

from __future__ import annotations

import contextlib
import http.server
import threading
from pathlib import Path

DEMO_SITE_DIR = Path(__file__).resolve().parent.parent / "docs" / "demo_site"

# Relative paths making up the demo scan: real pages, three near-identical "default page" duplicates (to
# exercise dedupe), one redirect, and one path that 404s (nothing is served there).
DEMO_PATHS = [
    "/index.html",
    "/blog/",
    "/jenkins/",
    "/phpmyadmin/",
    "/grafana/",
    "/backup/",
    "/app/",
    "/default1/",
    "/default2/",
    "/default3/",
    "/redirect",
    "/does-not-exist",
]


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args):  # noqa: A002 - silence per-request logging
        pass

    def do_GET(self):  # noqa: N802 - overriding stdlib's camelCase method name
        if self.path == "/redirect":
            self.send_response(302)
            self.send_header("Location", "/index.html")
            self.end_headers()
            return
        super().do_GET()


@contextlib.contextmanager
def serve_demo_site(directory: Path | None = None, port: int = 0):
    directory = directory or DEMO_SITE_DIR
    handler = lambda *a, **kw: _QuietHandler(*a, directory=str(directory), **kw)  # noqa: E731
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", port), handler)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{httpd.server_port}"
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join(timeout=5)


def write_demo_targets_file(base_url: str, path: str | Path) -> Path:
    path = Path(path)
    path.write_text("\n".join(base_url + p for p in DEMO_PATHS) + "\n", encoding="utf-8")
    return path
