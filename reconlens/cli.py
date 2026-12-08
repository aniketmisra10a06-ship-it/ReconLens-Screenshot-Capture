"""Command line interface: `reconlens <command>`."""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

from . import __version__, config
from .gallery import build_gallery
from .pipeline import load_results, parse_targets, run, save_results


def _need_ack(args) -> bool:
    if config.acknowledged() or getattr(args, "yes", False):
        if getattr(args, "yes", False):
            config.acknowledge()
        return True
    print(config.NOTICE)
    if not sys.stdin.isatty():
        print("Not acknowledged. Re-run with --yes after reading the notice above.", file=sys.stderr)
        return False
    if input("Type 'I UNDERSTAND' to continue: ").strip() != "I UNDERSTAND":
        return False
    config.acknowledge()
    return True


def _progress(result) -> None:
    flag = "ERROR" if result.error else ("ADMIN" if result.is_admin_panel else "ok")
    print(f"  [{flag:>5}] {result.status or '--'} {result.url} ({result.risk_score})", file=sys.stderr)


def cmd_scan(args) -> int:
    if not _need_ack(args):
        return 2
    t0 = time.time()
    results = run(
        args.input,
        args.out,
        concurrency=args.concurrency,
        timeout=args.timeout,
        delay=args.delay,
        insecure=args.insecure,
        user_agent=args.user_agent or "",
        chromedriver_path=args.chromedriver,
        headless=not args.headed,
        phash_threshold=args.phash_threshold,
        on_result=_progress if args.verbose else None,
    )
    gallery_path = build_gallery(results, args.out, scan_url=str(args.input))
    admin = sum(1 for r in results if r.is_admin_panel)
    errors = sum(1 for r in results if r.error)
    print(f"scanned {len(results)} targets in {time.time() - t0:.1f}s ({admin} admin panels, {errors} errors)")
    print(f"gallery: {gallery_path}")
    return 0


def cmd_report(args) -> int:
    results = load_results(args.results)
    path = build_gallery(results, args.out, scan_url=args.url or "")
    print(f"wrote {path}")
    return 0


def cmd_demo(args) -> int:
    from .demo import serve_demo_site, write_demo_targets_file

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    with serve_demo_site() as base_url:
        print(f"serving bundled demo site at {base_url}")
        targets_file = write_demo_targets_file(base_url, out / "demo_targets.txt")
        results = run(
            targets_file,
            out,
            concurrency=args.concurrency,
            timeout=args.timeout,
            phash_threshold=config.DEFAULT_PHASH_THRESHOLD,
            on_result=_progress if args.verbose else None,
        )
    save_results(results, out / "results.json")
    gallery_path = build_gallery(results, out, scan_url="bundled demo site")
    admin = sum(1 for r in results if r.is_admin_panel)
    dups = len({r.duplicate_group for r in results if r.duplicate_group is not None})
    print(f"demo scan: {len(results)} targets, {admin} admin panels, {dups} duplicate groups")
    print(f"gallery: {gallery_path}")
    return 0


def cmd_validate(args) -> int:
    targets = parse_targets(args.input)
    print(f"{len(targets)} valid target(s) in {args.input}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="reconlens",
        description="ReconLens: screenshots hundreds of URLs with Selenium, fingerprints technologies, "
        "flags login pages and admin panels, and builds an HTML gallery. Only use it on hosts you own or "
        "are authorised to test.",
    )
    p.add_argument("--version", action="version", version=f"reconlens {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)

    def capture_opts(sp):
        sp.add_argument("--concurrency", type=int, default=config.DEFAULT_CONCURRENCY)
        sp.add_argument("--timeout", type=float, default=config.DEFAULT_TIMEOUT)
        sp.add_argument("--delay", type=float, default=config.DEFAULT_DELAY, help="seconds between captures per worker")
        sp.add_argument("--insecure", action="store_true", help="ignore TLS certificate errors")
        sp.add_argument("--user-agent", default="")
        sp.add_argument("--chromedriver", default=None, help="path to a chromedriver matching your Chrome build")
        sp.add_argument("--headed", action="store_true", help="show the browser window (debugging only)")
        sp.add_argument("--phash-threshold", type=int, default=config.DEFAULT_PHASH_THRESHOLD)
        sp.add_argument("--verbose", action="store_true")

    s = sub.add_parser("scan", help="screenshot every URL in a target list and build the gallery")
    s.add_argument("input", help="path to a text file, one URL (or host) per line")
    capture_opts(s)
    s.add_argument("--out", default="reconlens-output")
    s.add_argument("--yes", action="store_true", help="acknowledge the responsible-use notice")
    s.set_defaults(fn=cmd_scan)

    r = sub.add_parser("report", help="rebuild the HTML gallery from a saved results.json")
    r.add_argument("--results", default="results.json")
    r.add_argument("--url", default=None)
    r.add_argument("--out", default="reconlens-output")
    r.set_defaults(fn=cmd_report)

    d = sub.add_parser("demo", help="run the full pipeline against the bundled fictional demo site")
    d.add_argument("--concurrency", type=int, default=2)
    d.add_argument("--timeout", type=float, default=config.DEFAULT_TIMEOUT)
    d.add_argument("--verbose", action="store_true")
    d.add_argument("--out", default="reconlens-demo-output")
    d.set_defaults(fn=cmd_demo)

    v = sub.add_parser("validate", help="parse a target list and report how many valid targets it has")
    v.add_argument("input")
    v.set_defaults(fn=cmd_validate)

    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    raise SystemExit(main())
