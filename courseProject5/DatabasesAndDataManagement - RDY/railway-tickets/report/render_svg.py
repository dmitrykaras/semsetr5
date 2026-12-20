"""SVG -> PNG через headless Chrome (масштаб 2x для печати)."""
from __future__ import annotations

import glob
import os
import re
import subprocess
import tempfile

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
IMG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "img")
PROFILE = os.path.join(tempfile.gettempdir(), "chrome-svg-render")


def render(svg_path: str, png_path: str) -> None:
    svg = open(svg_path, encoding="utf-8").read()
    m = re.search(r'width="(\d+)"\s+height="(\d+)"', svg)
    if not m:
        raise SystemExit(f"no size in {svg_path}")
    w, h = int(m.group(1)), int(m.group(2))
    html = ("<!doctype html><html><head><meta charset=\"utf-8\">"
            "<style>html,body{margin:0;padding:0;background:#fff}</style></head>"
            f"<body>{svg}</body></html>")
    tmp = os.path.join(IMG, "_render.html")
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(html)
    cmd = [CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars",
           "--no-first-run", "--disable-extensions", f"--user-data-dir={PROFILE}",
           "--force-device-scale-factor=2", f"--window-size={w},{h}",
           f"--screenshot={png_path}", "file:///" + tmp.replace("\\", "/")]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if not os.path.exists(png_path):
        raise SystemExit(f"render failed: {r.stderr[-800:]}")
    print(f"{os.path.basename(png_path)}: {w}x{h} -> {os.path.getsize(png_path)} bytes")


def main() -> None:
    for svg in sorted(glob.glob(os.path.join(IMG, "*.svg"))):
        render(svg, svg[:-4] + ".png")
    tmp = os.path.join(IMG, "_render.html")
    if os.path.exists(tmp):
        os.remove(tmp)


if __name__ == "__main__":
    main()
