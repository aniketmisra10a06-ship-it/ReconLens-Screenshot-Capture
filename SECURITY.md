# Security Policy

## Reporting a vulnerability in ReconLens itself

If you discover a security vulnerability in ReconLens's own code (not in a target you've scanned with it),
please report it privately rather than opening a public issue:

1. Use GitHub's [private vulnerability reporting](https://github.com/YOUR-USERNAME/reconlens/security/advisories/new)
   for this repository, or
2. Email the maintainers listed in the repository's GitHub profile.

Please include:

- A description of the vulnerability and its potential impact.
- Steps to reproduce (a minimal `targets.txt`/demo-site fixture if relevant).
- The version/commit you tested against.

We'll acknowledge reports within a few days and aim to ship a fix or mitigation before any public
disclosure. Please give us a reasonable window to do so before disclosing publicly.

## Scope

In scope:
- Vulnerabilities in ReconLens's own code — e.g. the gallery's HTML/JS, the CLI, dependency handling.
- The gallery is specifically designed so that a malicious scraped page title/header can't inject markup
  into `gallery.html` (embedded JSON is escaped and rendered via `textContent`, never `innerHTML` string
  interpolation) — if you find a way around this, that's a high-priority report.

Out of scope:
- Vulnerabilities in targets you scan *with* ReconLens — that's a finding for your own engagement, not a
  ReconLens issue.
- Vulnerabilities in third-party dependencies (Selenium, OpenCV, requests, Chrome itself) — please report
  those upstream.

## Responsible use

ReconLens is intended for use only against hosts you own or are explicitly authorised to test. See
[docs/LEGAL_AND_RESPONSIBLE_USE.md](docs/LEGAL_AND_RESPONSIBLE_USE.md).
