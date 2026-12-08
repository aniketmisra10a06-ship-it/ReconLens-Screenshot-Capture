"""Ties parsing -> concurrent capture -> dedupe clustering -> JSON persistence together."""

from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

from . import config, dedupe
from .models import Result, Target
from .runner import run as run_capture


def parse_targets(path: str | Path) -> list[Target]:
    targets: list[Target] = []
    seen: set[str] = set()
    for raw in Path(path).read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split(maxsplit=1)
        url, label = parts[0], (parts[1] if len(parts) > 1 else "")
        if "://" not in url:
            url = f"http://{url}"
        if url not in seen:
            seen.add(url)
            targets.append(Target(url=url, label=label))
    return targets


def run(
    targets_path: str | Path,
    out_dir: str | Path,
    *,
    concurrency: int = 4,
    timeout: float = 15.0,
    delay: float = 0.0,
    insecure: bool = False,
    user_agent: str = "",
    chromedriver_path: str | None = None,
    headless: bool = True,
    phash_threshold: int = config.DEFAULT_PHASH_THRESHOLD,
    on_result=None,
) -> list[Result]:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    targets = parse_targets(targets_path)
    results = run_capture(
        targets,
        out_dir,
        concurrency=concurrency,
        timeout=timeout,
        delay=delay,
        insecure=insecure,
        user_agent=user_agent,
        chromedriver_path=chromedriver_path,
        headless=headless,
        on_result=on_result,
    )
    dedupe.cluster(results, out_dir / "screenshots", threshold=phash_threshold)
    results.sort(key=lambda r: -r.risk_score)
    save_results(results, out_dir / "results.json")
    return results


def save_results(results: list[Result], path: str | Path) -> None:
    Path(path).write_text(json.dumps([asdict(r) for r in results], indent=None), encoding="utf-8")


def load_results(path: str | Path) -> list[Result]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return [Result(**d) for d in data]
