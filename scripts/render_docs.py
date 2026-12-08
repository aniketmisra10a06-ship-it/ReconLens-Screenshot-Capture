#!/usr/bin/env python3
"""Renders the hand-drawn SVG diagrams under docs/diagrams/ to PNG under docs/images/, via a headless
browser (so we get real font metrics/antialiasing rather than guessing at a pure-SVG rasterizer).
"""

from __future__ import annotations

import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
DIAGRAMS = ROOT / "docs" / "diagrams"
OUT = ROOT / "docs" / "images"


def render(svg_path: Path) -> Path:
    svg = svg_path.read_text(encoding="utf-8")
    # pull width/height straight out of the SVG so the PNG isn't cropped/padded
    import re

    w = int(re.search(r'width="(\d+)"', svg).group(1))
    h = int(re.search(r'height="(\d+)"', svg).group(1))
    html = f"""<!doctype html><html><head><meta charset="utf-8"><style>
    html,body{{margin:0;padding:0;background:#0b1220}}
    </style></head><body>{svg}</body></html>"""
    tmp_html = svg_path.with_suffix(".render.html")
    tmp_html.write_text(html, encoding="utf-8")

    out_path = OUT / (svg_path.stem + ".png")
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": w, "height": h}, device_scale_factor=2)
        page.goto(f"file://{tmp_html}")
        page.screenshot(path=str(out_path))
        browser.close()
    tmp_html.unlink()
    return out_path


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    names = sys.argv[1:] or [p.stem for p in DIAGRAMS.glob("*.svg")]
    for name in names:
        svg_path = DIAGRAMS / f"{name}.svg"
        if not svg_path.exists():
            print(f"skip: {svg_path} not found")
            continue
        out = render(svg_path)
        print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
