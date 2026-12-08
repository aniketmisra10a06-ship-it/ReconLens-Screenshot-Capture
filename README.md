<p align="center">
  <img src="docs/images/hero.png" alt="ReconLens" width="100%">
</p>

<p align="center">
  <a href="https://github.com/YOUR-USERNAME/reconlens/actions"><img alt="CI" src="https://github.com/YOUR-USERNAME/reconlens/actions/workflows/ci.yml/badge.svg"></a>
  <img alt="Python" src="https://img.shields.io/badge/python-3.10%2B-blue">
  <img alt="License" src="https://img.shields.io/badge/license-MIT-green">
</p>

**ReconLens** screenshots hundreds of URLs with a real headless browser, fingerprints the technology
behind each one, flags login pages and admin/management panels, groups near-identical screenshots with
OpenCV so you don't review the same default page fifty times, and drops everything into one self-contained
HTML gallery sorted by risk.

Instead of opening hundreds of web applications one tab at a time, you get a visual map of an entire
attack surface in minutes — the handful of targets actually worth a closer look rise straight to the top.

> [!IMPORTANT]
> Only point this at hosts and URLs **you own or are explicitly authorised to test.** ReconLens drives a
> real browser to visit every URL you give it, exactly as a visitor would — it does not exploit,
> brute-force, or log in to anything. See [Responsible use](#responsible-use) below.

## Contents

- [What it does](#what-it-does)
- [How it works](#how-it-works)
- [Quickstart](#quickstart)
- [The bundled demo](#the-bundled-demo)
- [CLI reference](#cli-reference)
- [The gallery](#the-gallery)
- [Risk scoring, explained](#risk-scoring-explained)
- [Technology fingerprinting](#technology-fingerprinting)
- [Deduplication with OpenCV](#deduplication-with-opencv)
- [Chrome/chromedriver version pinning](#chromechromedriver-version-pinning)
- [Limitations](#limitations)
- [Responsible use](#responsible-use)
- [Project layout](#project-layout)
- [Development](#development)

## What it does

Given a text file of URLs or hosts, ReconLens:

1. **Visits every target with a real headless Chrome** (via Selenium), reusing a small pool of browser
   instances so a scan of hundreds of hosts isn't dominated by browser-launch time.
2. **Also probes each target with a plain HTTP request**, which surfaces the true status code, raw
   response headers and cookies — things a page's own JavaScript (and therefore a browser-only approach)
   never sees.
3. **Fingerprints the technology stack** from headers, rendered HTML and cookies — web server, CMS,
   JS framework, and (most importantly for recon) ~20 known admin/management panels (Jenkins, Grafana,
   phpMyAdmin, Kibana, GitLab, Portainer, Kubernetes Dashboard, and more).
4. **Flags login pages, admin panels and exposed directory listings**, and computes an explainable
   `risk_score` with a human-readable list of *why* — never a black-box number.
5. **Clusters near-identical screenshots with OpenCV** (a perceptual difference-hash), so the same
   "Welcome to nginx!" default page served by fifty hosts collapses into one reviewable group instead of
   fifty identical tiles.
6. **Builds one self-contained HTML gallery** — sortable by risk, searchable, filterable by admin
   panel / login page / duplicate group / error — that opens straight from a file with no server needed.

## How it works

<p align="center"><img src="docs/images/architecture.png" alt="Capture pipeline architecture" width="100%"></p>

Each target goes through a **dual fetch**: a `requests` call for ground-truth HTTP semantics, and a
Selenium render for the actual rendered pixels, title and (crucially) anything built by client-side
JavaScript or reached only after a JS redirect. This is the same approach real-world tools in this space
(EyeWitness, Aquatone, gowitness) use, for the same reason — each fetch sees something the other can't.

The rendered HTML is used *inline*, in the same pass, to fingerprint technologies and classify the page —
and then it is **discarded**. Only the derived fields (technology list, flags, risk score) are persisted to
`results.json`, which is what keeps that file manageable at "hundreds of targets" scale instead of growing
into a multi-gigabyte HTML dump.

## Quickstart

```bash
git clone https://github.com/YOUR-USERNAME/reconlens.git
cd reconlens
pip install -e .
```

Chrome itself must already be installed. ReconLens needs a chromedriver build that matches your installed
Chrome version almost exactly — see [Chrome/chromedriver version pinning](#chromechromedriver-version-pinning)
if `scan`/`demo` fails with a driver error.

```bash
# one host or URL per line; a bare host gets http:// prepended
cat > targets.txt <<'EOF'
https://app.example.internal
10.0.4.12:8443
admin.example.internal
EOF

reconlens scan targets.txt --out recon-output
open recon-output/gallery.html   # or just double-click it
```

The first run prints a responsible-use notice and asks you to type `I UNDERSTAND` before it touches a
single URL (pass `--yes` to acknowledge non-interactively, e.g. in a CI job you already control).

## The bundled demo

No targets, no network access, no risk — ReconLens ships a small fictional "Acme Internal Portal" site
(WordPress blog, Jenkins, phpMyAdmin, Grafana, a directory listing, three near-identical default pages) and
serves it on localhost, so you can run the full real pipeline — real Selenium, real OpenCV, real
fingerprinting — against it with one command:

```bash
reconlens demo --out demo-output
open demo-output/gallery.html
```

```
serving bundled demo site at http://127.0.0.1:39695
  [   ok] 200 http://127.0.0.1:39695/index.html (0)
  [   ok] 200 http://127.0.0.1:39695/blog/ (0)
  [ADMIN] 200 http://127.0.0.1:39695/jenkins/ (55)
  [ADMIN] 200 http://127.0.0.1:39695/phpmyadmin/ (75)
  [ADMIN] 200 http://127.0.0.1:39695/grafana/ (40)
  [   ok] 200 http://127.0.0.1:39695/backup/ (30)
  [   ok] 200 http://127.0.0.1:39695/app/ (0)
  [   ok] 200 http://127.0.0.1:39695/default1/ (0)
  [   ok] 200 http://127.0.0.1:39695/default2/ (0)
  [   ok] 200 http://127.0.0.1:39695/default3/ (0)
  [   ok] 200 http://127.0.0.1:39695/redirect (0)
  [   ok] 404 http://127.0.0.1:39695/does-not-exist (0)
demo scan: 12 targets, 3 admin panels, 4 duplicate groups
gallery: demo-output/gallery.html
```

<p align="center"><img src="docs/images/gallery-screenshot.png" alt="ReconLens gallery, rendered from the bundled demo" width="100%"></p>

## CLI reference

```
reconlens scan <targets-file> [options]     screenshot every URL in a target list and build the gallery
reconlens demo [options]                    run the full pipeline against the bundled demo site
reconlens report --results results.json     rebuild the HTML gallery from a previously saved results.json
reconlens validate <targets-file>           parse a target list and report how many valid targets it has
```

Common `scan`/`demo` options:

| Flag | Default | Meaning |
|---|---|---|
| `--concurrency N` | 4 | number of Chrome instances running in parallel |
| `--timeout SECONDS` | 15 | per-target page-load/request timeout |
| `--delay SECONDS` | 0 | pause between captures, per worker (be polite to shared infrastructure) |
| `--insecure` | off | ignore TLS certificate errors (self-signed/expired certs are routine on internal hosts) |
| `--user-agent STRING` | ReconLens's own UA | override the browser/request User-Agent |
| `--chromedriver PATH` | auto-resolved | an explicit chromedriver binary, see below |
| `--headed` | off | show the browser window instead of headless (debugging only) |
| `--phash-threshold N` | 3 | Hamming distance (out of 64 bits) at/below which screenshots are grouped as duplicates |
| `--verbose` | off | print one line per target as it's captured |
| `--out DIR` | `reconlens-output` | output directory (`results.json`, `screenshots/`, `gallery.html`) |
| `--yes` | off | (`scan` only) acknowledge the responsible-use notice non-interactively |

`targets-file` format: one URL or host per line, optional trailing label, `#` for comments.

```
# production edge
https://app.example.com         main app
10.0.4.12:8443
admin.example.internal
```

## The gallery

`gallery.html` is a single file — open it directly from disk, email it, or drop it in a shared folder next
to its `screenshots/` subfolder. It needs no server. It lets you:

- **Sort** by risk score (default), title, or load time.
- **Filter** to admin panels, login pages, duplicate groups, or errors with one click.
- **Search** across title, URL and detected technology.
- **Click any tile** for the full detail: final URL (after redirects), load time, every detected
  technology, the full list of risk reasons, and raw response headers.

Result data is embedded as JSON and rendered entirely through `textContent`/`createElement` — never
`innerHTML` string-building — specifically so a hostile page title or header value scraped from a real
target can't inject markup into your own gallery.

## Risk scoring, explained

<p align="center"><img src="docs/images/risk-scoring.png" alt="Risk scoring breakdown" width="100%"></p>

Every signal that contributes to `risk_score` is named in that result's `risk_reasons` list — visible in
the gallery's detail view — so you can see *why* something was ranked highly instead of trusting an opaque
number. See `reconlens/classify.py` for the exact point values.

## Technology fingerprinting

A small, dependency-free fingerprinter (`reconlens/fingerprint.py`) — a miniature Wappalyzer — matches
response headers, rendered HTML and cookie names against ~35 signatures spanning web servers, languages,
CMSes, JS frameworks, analytics, and (most relevant here) known admin/management panels:

Jenkins · Grafana · Kibana · Elasticsearch · phpMyAdmin · GitLab · Portainer · Webmin · cPanel · Plesk ·
Tomcat Manager · pfSense · Kubernetes Dashboard · Proxmox VE · Adminer · Prometheus

A panel match feeds directly into admin-panel detection and a +40 (or +55 for the highest-impact panels)
risk-score bump, in addition to URL-path/title heuristics that catch unlabeled or custom admin interfaces.

## Deduplication with OpenCV

<p align="center"><img src="docs/images/dedupe.png" alt="Perceptual-hash deduplication" width="100%"></p>

Every screenshot gets a **difference hash (dHash)**: shrink to a 9×8 grayscale grid, compare each pixel to
its right-hand neighbour, and the resulting 64 bits of "brighter or darker" become a hash that's robust to
the minor rendering noise (fonts, timestamps, ad banners) that would make exact file hashing useless.
Screenshots within a small Hamming distance of each other are unioned into the same group (classic
union-find), and the gallery shows one representative per group by default — the rest are a click away
behind a "+N similar" badge, never hidden entirely.

## Chrome/chromedriver version pinning

Selenium needs a chromedriver build that matches your installed Chrome version almost exactly. In order,
ReconLens tries:

1. `--chromedriver /path/to/chromedriver` (explicit flag)
2. the `RECONLENS_CHROMEDRIVER` environment variable
3. the [`chromedriver-py`](https://pypi.org/project/chromedriver-py/) package, if installed — it ships a
   version-pinned binary with **no network call at runtime**, which is the most reliable option in a
   sandboxed, offline, or egress-restricted environment
4. a `chromedriver` already on `PATH`
5. Selenium Manager's own auto-download, as a last resort

If `scan` or `demo` fails with a driver-related error, see [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md).

## Limitations

- **JS-heavy single-page apps**: the page-load strategy is `eager` (don't wait for every subresource) to
  keep a large scan fast. A SPA that renders its real content well after `DOMContentLoaded` may get
  screenshotted and fingerprinted before that content exists. Raise `--timeout` if you see blank
  screenshots of apps you know aren't actually blank.
- **O(n²) deduplication**: the OpenCV clustering compares every screenshot pair-wise, which is fine at the
  hundreds-of-targets scale this tool targets but will get slow in the tens-of-thousands range. See
  [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the trade-off.
- **dHash is brightness-only, not color-aware**: two pages with very different colors but a similar
  light/dark layout can still land in the same duplicate group (see the diagram above). Lower
  `--phash-threshold` if you see this happen on your targets; raise it if true near-duplicates are being
  missed.
- **Single-linkage "chaining"**: a very loose `--phash-threshold` can transitively merge a run of only
  moderately-similar screenshots (A~B~C~D) even though the two ends of the chain don't actually look
  alike. The default (3/64 bits) is kept tight specifically to avoid this; see `reconlens/config.py`.
- **Not a vulnerability scanner.** `risk_score` is a triage signal for *where to look first* across a
  large attack surface — it is not, and is not meant to be, a vulnerability assessment.

## Responsible use

ReconLens drives a real browser to visit every URL you give it. It does not attempt to log in, exploit, or
brute-force anything — but screenshots of internal tools and the gallery that collects them can themselves
contain sensitive information (tool names, internal hostnames, page content visible without
authentication). Only scan hosts you own or are explicitly authorised to test, and handle the output the
way you would any other finding from an authorised security assessment. See
[docs/LEGAL_AND_RESPONSIBLE_USE.md](docs/LEGAL_AND_RESPONSIBLE_USE.md).

## Project layout

```
reconlens/
├── cli.py          # `reconlens <command>` entry point
├── config.py       # defaults, paths, the responsible-use notice
├── models.py        # Target / Result dataclasses
├── driver.py        # headless Chrome WebDriver construction + chromedriver resolution
├── capture.py        # per-URL dual fetch (requests probe + Selenium render)
├── runner.py         # thread-pool of reused Chrome drivers across many targets
├── fingerprint.py    # ~35-signature technology fingerprinter
├── classify.py        # login/admin-panel/dir-listing detection + risk scoring
├── dedupe.py          # OpenCV dHash + union-find screenshot clustering
├── pipeline.py        # parse targets -> capture -> dedupe -> persist
├── gallery.py          # self-contained HTML gallery renderer
└── demo.py             # serves the bundled fictional demo site
docs/
├── demo_site/           # the bundled fictional "Acme Internal Portal" fixture site
├── diagrams/ + images/  # README diagrams (SVG source + rendered PNG)
├── ARCHITECTURE.md
├── TROUBLESHOOTING.md
└── LEGAL_AND_RESPONSIBLE_USE.md
tests/                   # pytest suite (see Development below)
```

## Development

```bash
pip install -e . -r requirements-dev.txt
ruff check .
ruff format --check .
pytest
```

The test suite drives a **real** headless Chrome against the bundled demo site rather than mocking
Selenium — see [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) if `pytest` fails on a chromedriver
version mismatch in your environment. See [CONTRIBUTING.md](CONTRIBUTING.md) for the full workflow.

## License

[MIT](LICENSE)
