"""Builds the web version from web/page.html with the art and layout inlined.

Run:  python3 tools/build_web.py
Writes:
  web/dist/artifact.html  the page body, for publishing as a Claude artifact
  site/index.html         a complete HTML document, for GitHub Pages or any static host
"""
import base64
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src" / "Bouquet"

art = {
    p.stem: "data:image/png;base64," + base64.b64encode(p.read_bytes()).decode()
    for p in sorted((SRC / "art").glob("*.png"))
}
layout = (SRC / "layout.txt").read_text()

page = (ROOT / "web" / "page.html").read_text()
page = page.replace("/*ART*/{}", json.dumps(art)).replace('/*LAYOUT*/""', json.dumps(layout))

out = ROOT / "web" / "dist" / "artifact.html"
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(page)

site = ROOT / "site" / "index.html"
site.parent.mkdir(exist_ok=True)
site.write_text(
    '<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
    '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
    + page.replace('<canvas id="scene"', '</head>\n<body>\n<canvas id="scene"', 1)
    + "</body>\n</html>\n"
)
print(f"{out} ({out.stat().st_size // 1024} KB)\n{site}")
