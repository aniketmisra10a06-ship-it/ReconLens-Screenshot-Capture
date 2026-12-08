# Architecture

## Pipeline

```
targets.txt -> pipeline.parse_targets -> runner.run (thread pool of Chrome drivers)
            -> capture.capture_target (per URL: requests probe + Selenium render + fingerprint/classify)
            -> dedupe.cluster (OpenCV dHash + union-find)
            -> pipeline.save_results (results.json)
            -> gallery.build_gallery (gallery.html)
```

See the diagram in the README for the visual version.

## Why a dual fetch (requests + Selenium)

A plain HTTP client (`requests`) gives you the *true* status code, raw response headers, and cookies —
things a target's own JavaScript (and therefore anything built purely on top of a browser) never sees,
because browsers deliberately hide some of this from page scripts. Selenium gives you the *rendered*
result: the actual title after any client-side routing, the final URL after a JS-driven redirect, and —
the whole point of this tool — the pixels.

Production recon tools in this space (EyeWitness, Aquatone, gowitness) all combine both fetches for the
same reason. Either one alone misses something the other catches.

## Why raw HTML isn't persisted

`capture_target` computes `technologies`, `is_login`, `is_admin_panel`, `has_directory_listing` and
`risk_score` *inline*, in the same pass that fetches the page, and then discards the HTML entirely. Only
those derived fields end up on the `Result` object and in `results.json`.

This is deliberate: "hundreds of URLs" times "full rendered HTML, often hundreds of KB each" would make
`results.json` balloon into something unwieldy to load, diff, or hand to a teammate. The trade-off is that
any new classification rule needs to be added to `fingerprint.py`/`classify.py` and the targets re-scanned
— there's no cached HTML to re-process later.

## Why a thread pool of *reused* Chrome drivers

Launching a new headless Chrome process per URL would make a scan of hundreds of targets dominated by
browser-startup time rather than actual page loads. `runner.py` instead gives each worker thread exactly
one Chrome driver for its entire share of the work queue, closing it only when that worker is done. A
worker whose driver fails to start (a version mismatch, for example) still drains its share of the queue as
failed results, rather than silently dropping work or hanging the rest of the pool.

## The O(n²) dedupe trade-off

`dedupe.cluster` compares every pair of screenshots' perceptual hashes — O(n²) comparisons. At the
hundreds-of-targets scale this tool targets, that's a negligible amount of 64-bit XOR/popcount work. It
would become the bottleneck somewhere in the tens-of-thousands-of-targets range; a production system at
that scale would replace the pairwise comparison with a locality-sensitive hashing index (e.g. bucketing by
hash prefix) rather than comparing everything to everything. That's out of scope for a tool built around
"screenshot a few hundred hosts in minutes."

## Why dHash and not a more sophisticated perceptual hash

A difference hash (resize to a small grid, compare each pixel to its neighbour, encode "brighter" or
"darker" as a bit) is cheap, dependency-light (just OpenCV, already a project dependency for exactly this),
and good enough to catch the actual target: the same default/error page served identically by many hosts.
It is explicitly *not* color-aware — it only encodes brightness gradients — so two visually distinct pages
that happen to share a similar light/dark layout can land in the same group. A histogram- or
embedding-based similarity measure would be more precise here at the cost of real complexity; dHash was
chosen because it is transparent, fast, and matches the primary use case well enough. See the "Known
limitation" callout in the dedupe diagram in the README.

## Single-linkage clustering and the "chaining" effect

Grouping is done with union-find over pairs within `--phash-threshold` Hamming distance of each other —
classic single-linkage clustering. The failure mode of single-linkage is **chaining**: if A is close to B,
and B is close to C, and C is close to D, all four end up in one group even if A and D don't actually look
alike. `DEFAULT_PHASH_THRESHOLD` is kept tight (3 out of 64 bits, ~5%) specifically to make this rare in
practice; a looser threshold catches more true near-duplicates but makes chaining more likely. If you see
unrelated screenshots landing in the same group, lower `--phash-threshold`.
