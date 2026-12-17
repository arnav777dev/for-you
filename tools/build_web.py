"""Builds the web pages.

Run:  python3 tools/build_web.py
Writes:
  web/dist/artifact.html  the written bouquet's body, for publishing as a Claude artifact
  docs/index.html         the written bouquet, a complete page for GitHub Pages
  docs/classic.html       the first, illustrated version with its art inlined
"""
import base64
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src" / "Bouquet"
DOCS = ROOT / "docs"


def document(body, anchor):
    """Wrap a page body (title, styles, markup, scripts) in a full HTML document."""
    head, rest = body.split(anchor, 1)
    return ('<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
            + head + "</head>\n<body>\n" + anchor + rest + "</body>\n</html>\n")


written = (ROOT / "web" / "written.html").read_text()
artifact = ROOT / "web" / "dist" / "artifact.html"
artifact.parent.mkdir(parents=True, exist_ok=True)
artifact.write_text(written)
DOCS.mkdir(exist_ok=True)
(DOCS / "index.html").write_text(document(written, '<canvas id="scene"'))

art = {
    p.stem: "data:image/png;base64," + base64.b64encode(p.read_bytes()).decode()
    for p in sorted((SRC / "art").glob("*.png"))
}
classic = (ROOT / "web" / "page.html").read_text()
classic = classic.replace("/*ART*/{}", json.dumps(art)).replace('/*LAYOUT*/""', json.dumps((SRC / "layout.txt").read_text()))
(DOCS / "classic.html").write_text(document(classic, '<canvas id="scene"'))

for p in (artifact, DOCS / "index.html", DOCS / "classic.html"):
    print(f"{p.relative_to(ROOT)} ({p.stat().st_size // 1024} KB)")
