"""Runs capture_target across many targets concurrently, with a small pool of reused Chrome drivers.

Starting a Chrome process per URL would make a "hundreds of URLs" scan dominated by browser-launch time.
Instead each worker thread owns one driver for its whole run and reuses it across targets - the same
approach EyeWitness/Aquatone use.
"""

from __future__ import annotations

import queue
import threading
import time
from collections.abc import Callable, Iterable
from pathlib import Path

from .capture import capture_target
from .driver import build_driver
from .models import Result, Target


def run(
    targets: Iterable[Target],
    out_dir: Path,
    *,
    concurrency: int = 4,
    timeout: float = 15.0,
    delay: float = 0.0,
    insecure: bool = False,
    user_agent: str = "",
    chromedriver_path: str | None = None,
    headless: bool = True,
    on_result: Callable[[Result], None] | None = None,
) -> list[Result]:
    targets = list(targets)
    if not targets:
        return []
    concurrency = max(1, min(concurrency, len(targets)))
    work: queue.Queue[Target] = queue.Queue()
    for t in targets:
        work.put(t)

    results: list[Result] = []
    results_lock = threading.Lock()
    errors: list[str] = []

    def worker() -> None:
        try:
            drv = build_driver(
                headless=headless,
                insecure=insecure,
                user_agent=user_agent,
                chromedriver_path=chromedriver_path,
                page_load_timeout=timeout,
            )
        except Exception as exc:  # noqa: BLE001 - one bad worker shouldn't silently drop its share of the queue
            with results_lock:
                errors.append(str(exc))
            # Drain the queue's remaining items as failed results so the caller still gets a full report.
            while True:
                try:
                    t = work.get_nowait()
                except queue.Empty:
                    return
                with results_lock:
                    results.append(Result(url=t.url, error=f"driver startup failed: {exc}"))
                work.task_done()
            return
        try:
            while True:
                try:
                    target = work.get_nowait()
                except queue.Empty:
                    return
                try:
                    result = capture_target(
                        drv, target, out_dir, timeout=timeout, insecure=insecure, user_agent=user_agent
                    )
                except Exception as exc:  # noqa: BLE001 - never let one bad URL kill the worker thread
                    result = Result(url=target.url, error=f"unexpected error: {exc}")
                with results_lock:
                    results.append(result)
                if on_result:
                    on_result(result)
                work.task_done()
                if delay:
                    time.sleep(delay)
        finally:
            drv.quit()

    threads = [threading.Thread(target=worker, daemon=True) for _ in range(concurrency)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    if errors and not results:
        raise RuntimeError("all capture workers failed to start: " + "; ".join(errors))
    return results
