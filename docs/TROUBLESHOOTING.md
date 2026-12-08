# Troubleshooting

## `could not start Chrome via Selenium` / `SessionNotCreatedException` / version mismatch

This is almost always a **Chrome/chromedriver version mismatch** — chromedriver must match your installed
Chrome build almost exactly, and a mismatch is reported as a somewhat cryptic Selenium exception. Fix,
in order of preference:

1. **Check your Chrome version:**
   ```bash
   google-chrome --version
   # or: chromium --version / chromium-browser --version
   ```
2. **Let Selenium Manager handle it automatically** (the default, if you pass no `--chromedriver` and have
   no `RECONLENS_CHROMEDRIVER` set, and have no `chromedriver` on `PATH`). This requires outbound network
   access to `googlechromelabs.github.io`. If your network blocks that (common in sandboxed CI runners,
   restricted corporate networks, or offline environments), this step fails silently and falls through to
   whatever's on `PATH` — which may be the wrong version.
3. **Pin an exact-version chromedriver from PyPI** — the most reliable option when the above is blocked:
   ```bash
   pip install chromedriver-py==<your-chrome-version>   # e.g. chromedriver-py==158.0.8127.88
   ```
   ReconLens automatically uses `chromedriver_py.binary_path` if the package is importable — no further
   configuration needed. This ships the driver binary itself, so no network call happens at runtime.
4. **Point at a chromedriver binary you already have**, via `--chromedriver /path/to/chromedriver` or the
   `RECONLENS_CHROMEDRIVER` environment variable.

## `pytest` fails on chromedriver / real-Selenium tests

The test suite drives a real headless Chrome (see `tests/conftest.py`). Install the pinned PyPI driver that
matches your environment's Chrome build:

```bash
pip install -r requirements-dev.txt   # includes a chromedriver-py pin - update the version to match
```

If your CI runner's Chrome version differs from the pin in `requirements-dev.txt`, update the version
(`pip install chromedriver-py==$(google-chrome --version | grep -oP '[\d.]+')`), or install a matching
chromedriver via your platform's package manager and point `RECONLENS_CHROMEDRIVER` at it.

## Screenshots come back blank / mostly blank for a page you know has content

The page-load strategy is `eager` (`reconlens/driver.py`) — Selenium considers the page "loaded" at
`DOMContentLoaded`, not after every subresource or client-side render finishes. This keeps large scans fast
but can screenshot a JS-heavy single-page app before it's actually painted its content. Try raising
`--timeout`, or use `--headed` to watch the page load and see where it stalls.

## A target errors out but you can reach it fine in your own browser

- Self-signed or expired TLS certificates: pass `--insecure`.
- A corporate proxy or VPN-only network: pass `--proxy http://host:port` is not currently a CLI flag, but
  `driver.build_options(proxy=...)` supports it — set `RECONLENS_CHROMEDRIVER`/the driver layer directly if
  you need this, or open an issue.
- Very slow target: raise `--timeout`.

## `reconlens scan` hangs or seems stuck

- Lower `--concurrency` — spawning many Chrome instances at once on a resource-constrained machine can
  make all of them slow to start.
- Check `--verbose` output — a worker whose Chrome driver fails to start still drains its share of the
  target queue as failed results (so the run won't hang on that alone), but a genuinely slow/misbehaving
  target can still make an individual capture take up to `--timeout` seconds.

## Still stuck?

Open an issue with your OS, Chrome version (`google-chrome --version`), Python version, and the full error
output (`--verbose` helps). See [SECURITY.md](../SECURITY.md) instead if you believe you've found a
security issue in ReconLens itself.
