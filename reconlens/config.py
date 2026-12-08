"""Defaults, paths and the responsible-use notice (same acknowledgement pattern used across these tools)."""

from __future__ import annotations

import os
from pathlib import Path

HOME = Path(os.environ.get("RECONLENS_HOME", Path.home() / ".reconlens"))
ACK_PATH = HOME / "acknowledged"

DEFAULT_CONCURRENCY = 4
DEFAULT_TIMEOUT = 15.0
DEFAULT_DELAY = 0.0
DEFAULT_WINDOW = (1366, 900)
DEFAULT_PHASH_THRESHOLD = 3  # Hamming distance (out of 64 bits) at/below which two screenshots are
# treated as duplicates. Kept tight on purpose: single-linkage clustering on a looser threshold can
# "chain" through a run of moderately-similar screenshots (A~B~C~D) and merge pages that don't actually
# look alike once you compare the ends of the chain. 3/64 (~5%) catches true near-duplicates (the same
# default install page, or a redirect that lands on an identical page) without that chaining effect.

NOTICE = """
┌─────────────────────────────────────────────────────────────────────────┐
│  ReconLens – automated screenshot recon platform                        │
│                                                                           │
│  Only point this at hosts and URLs you own or are explicitly            │
│  authorised to test. ReconLens drives a real browser to visit every     │
│  URL you give it, exactly as a visitor would – it does not exploit,     │
│  brute-force, or log in to anything.                                    │
│                                                                           │
│  Screenshots and the gallery this tool produces can contain sensitive   │
│  information (internal tool names, panel banners, page content).       │
│  Store and share the output the way you would any other finding from   │
│  an authorised security assessment. You are responsible for how you    │
│  use this tool and its output.                                         │
└─────────────────────────────────────────────────────────────────────────┘
"""


def acknowledged() -> bool:
    return ACK_PATH.exists()


def acknowledge() -> None:
    HOME.mkdir(parents=True, exist_ok=True)
    ACK_PATH.write_text("acknowledged\n", encoding="utf-8")
