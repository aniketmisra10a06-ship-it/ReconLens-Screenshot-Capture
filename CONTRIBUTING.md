# Contributing to ReconLens

Thanks for considering a contribution. ReconLens is a focused recon/triage tool, not a general-purpose
browser automation framework, so keep contributions aligned with its scope: screenshotting, fingerprinting,
classification, deduplication, and reporting. See [docs/LEGAL_AND_RESPONSIBLE_USE.md](docs/LEGAL_AND_RESPONSIBLE_USE.md)
before proposing anything that would make the tool do more than passively observe a target (credential
testing, active exploitation, etc. are explicitly out of scope and won't be merged).

## Getting set up

```bash
git clone https://github.com/YOUR-USERNAME/reconlens.git
cd reconlens
python3 -m venv .venv && source .venv/bin/activate
pip install -e . -r requirements-dev.txt
```

Chrome (or Chromium) must be installed and reachable. See
[docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) if the chromedriver resolution fails in your
environment — the short version is `pip install chromedriver-py==<your-chrome-version>`.

## Before you open a PR

```bash
ruff check .
ruff format --check .
pytest
```

All three must pass. The test suite drives a **real** headless Chrome against the bundled demo site
(`reconlens/demo.py`, `docs/demo_site/`) rather than mocking Selenium — if you add a new detection
signature or classification rule, add a fixture page (or extend an existing one) under `docs/demo_site/`
and a corresponding test, rather than only unit-testing the regex in isolation.

## Code style

- `ruff` (lint + format) is the source of truth; configuration lives in `pyproject.toml`.
- Keep functions small and the data flow explicit — `Result` dataclasses move value-by-value through
  `capture -> fingerprint/classify -> dedupe -> gallery`, and raw HTML is deliberately never persisted
  (see [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)). Don't reintroduce it onto `Result` without updating
  that doc's rationale.
- New technology/panel signatures go in `reconlens/fingerprint.py`'s `SIGNATURES` list — a signature is a
  `(header | html | cookie)` regex plus a category; panel signatures (category `"panel"`) feed directly
  into admin-panel scoring.
- Anything that changes `risk_score`'s point values should also update the risk-scoring diagram
  (`docs/diagrams/risk-scoring.svg`, rendered via `scripts/render_docs.py`) and the README table.

## Reporting bugs / requesting features

Use the issue templates. For a detection false-positive/false-negative, include the page's title, relevant
HTML snippet, and which signature or heuristic you'd expect to fire — that's usually enough to turn into a
regression test.

## Security issues

Do not open a public issue for a security vulnerability in ReconLens itself — see
[SECURITY.md](SECURITY.md).
