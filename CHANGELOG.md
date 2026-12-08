# Changelog

All notable changes to this project are documented in this file.
The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [0.1.0] - 2026-12-08

### Added
- Initial release: Selenium-driven screenshot capture with a dual HTTP+browser fetch per target.
- Technology fingerprinting (~35 signatures: web servers, languages, CMSes, JS frameworks, analytics,
  and known admin/management panels).
- Login page, admin panel, and directory-listing detection with an explainable `risk_score`.
- OpenCV perceptual-hash (dHash) deduplication of near-identical screenshots via union-find clustering.
- Self-contained, XSS-safe HTML gallery (sortable, searchable, filterable).
- `reconlens scan` / `report` / `demo` / `validate` CLI commands.
- Bundled fictional demo site + `reconlens demo` for a hardware/network-free, fully offline exercise of
  the real pipeline.
- Responsible-use acknowledgement gate for `scan`.
- Full pytest suite driving real headless Chrome and OpenCV against the bundled demo site.
