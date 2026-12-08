"""Shared data structures passed between capture -> fingerprint/classify -> dedupe -> gallery."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Target:
    url: str
    label: str = ""  # optional friendly name, e.g. from a nmap/httpx export


@dataclass
class Result:
    url: str
    final_url: str = ""
    status: int | None = None
    title: str = ""
    screenshot: str = ""  # filename relative to the output dir's screenshots/ folder
    phash: str = ""
    load_ms: int = 0
    headers: dict[str, str] = field(default_factory=dict)
    cookies: list[str] = field(default_factory=list)
    error: str = ""

    # filled in by fingerprint.py / classify.py
    technologies: list[str] = field(default_factory=list)
    is_login: bool = False
    is_admin_panel: bool = False
    admin_panel_name: str = ""
    has_directory_listing: bool = False
    risk_score: int = 0
    risk_reasons: list[str] = field(default_factory=list)

    # filled in by dedupe.py
    duplicate_group: int | None = None
    is_duplicate_of_group_leader: bool = False

    @property
    def ok(self) -> bool:
        return not self.error and self.status is not None and self.status < 400
