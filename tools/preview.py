"""Draws the finished scene the app ends on, to check the layout without Windows.

Run:  python3 tools/preview.py out.png
"""
import math
import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
ART = ROOT / "src" / "Bouquet" / "art"
W, H = 1600, 900


def sprite(name, height, turn):
    img = Image.open(ART / f"{name}.png").convert("RGBA")
    k = height / img.height
    img = img.resize((max(1, int(img.width * k)), max(1, int(img.height * k))), Image.LANCZOS)
    return img.rotate(-turn, resample=Image.BICUBIC, expand=True)


def place(canvas, img, cx, cy):
    canvas.alpha_composite(img, (int(cx - img.width / 2), int(cy - img.height / 2)))


def main(out):
    bg = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(bg)
    for y in range(H):
        t = y / H
        c = [int(a + (b - a) * t) for a, b in zip((52, 14, 44), (142, 58, 104))]
        d.line([(0, y), (W, y)], fill=tuple(c) + (255,))
    rng = random.Random(4)
    for _ in range(14):
        place(bg, sprite(rng.choice(["rose_hot", "rose_blush", "rose_pastel", "petal_hot", "petal_blush"]),
                         rng.uniform(30, 90), rng.uniform(0, 360)), rng.uniform(0, W), rng.uniform(0, H))

    S = H * 0.78
    top, cx = H * 0.17, W / 2
    for line in (ROOT / "src" / "Bouquet" / "layout.txt").read_text().splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        kind, name, x, y, size, turn, _ = line.split()
        place(bg, sprite(name, float(size) * S, float(turn)), cx + (float(x) - 0.5) * S, top + float(y) * S)

    font = ImageFont.truetype("/System/Library/Fonts/Supplemental/SnellRoundhand.ttc", 72)
    ImageDraw.Draw(bg).text((W / 2, H * 0.07), "For you", font=font, fill="white", anchor="mm")
    bg.save(out)


if __name__ == "__main__":
    main(sys.argv[1])
