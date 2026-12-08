# Legal and responsible use

ReconLens is a reconnaissance/triage tool: it visits URLs with a real browser, takes screenshots,
fingerprints technology, and flags pages that look like login forms, admin/management panels, or exposed
directory listings. It is built for defenders and authorised security testers who need to quickly see what
an attack surface actually looks like across many hosts, rather than opening each one by hand.

## What ReconLens does not do

- It does not exploit any vulnerability.
- It does not attempt to log in, guess credentials, or brute-force anything.
- It does not send anything beyond a normal HTTP GET request and a normal browser page load — the same
  request your own browser would send by visiting the URL.
- `risk_score` is a **triage heuristic** for where to look first, not a vulnerability assessment, and
  should never be presented or relied upon as one.

## Before you scan anything

- Only scan hosts and URLs **you own, or are explicitly authorised in writing to test** (a signed
  engagement letter, a bug bounty program's documented scope, your own infrastructure, etc.).
  Unauthorized scanning of systems you don't own or have permission to test may violate computer-fraud
  laws in your jurisdiction (e.g. the U.S. Computer Fraud and Abuse Act), your target's terms of service,
  or both — regardless of whether the tool itself "only takes screenshots."
- Respect scope boundaries exactly as written in any authorization — a target list that's broader than
  your actual authorization is your responsibility to narrow, not the tool's.
- Consider the load a large, concurrent scan places on the target infrastructure, especially for
  production systems; use `--delay` and a conservative `--concurrency` for anything you don't fully
  control.

## Handling the output

Screenshots and the gallery ReconLens produces are themselves sensitive: they can reveal internal tool
names, internal hostnames, exposed admin interfaces, and whatever a page's content happens to show without
authentication. Treat `gallery.html` and its `screenshots/` folder like any other finding from an
authorised security assessment:

- Store it somewhere access-controlled, not a public or shared location.
- Share it only with people who need to see it (the engagement team, the system owner).
- Delete it once it's served its purpose, per your engagement's data-retention terms.
- Redact or exclude anything out of scope before sharing a report built from it.

## The acknowledgement gate

`reconlens scan` prints a responsible-use notice and requires you to type `I UNDERSTAND` (or pass `--yes`
to acknowledge non-interactively, e.g. for your own automated/CI pipelines where you've already reviewed
this document) before it touches a single real URL. `reconlens demo` has no such gate — it only ever talks
to a bundled, fictional, localhost-only demo site and never reaches the network.

## Reporting a security issue in ReconLens itself

See [SECURITY.md](../SECURITY.md).
