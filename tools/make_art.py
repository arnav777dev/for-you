"""Paints the bouquet's flowers, leaves, petals, wrapping and bow as PNGs.

Run:  python3 tools/make_art.py [--preview out.png]
Writes src/Bouquet/art/*.png, which the app embeds. Everything is drawn at several
times its final size and scaled down, so edges come out smooth.
"""
import math
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
ART = ROOT / "src" / "Bouquet" / "art"

GOLDEN = math.radians(137.508)


def hexc(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], dtype=np.float32)


def ramp(t, stops):
    """Colour for each value in t (array 0..1) along [(pos, '#hex'), ...]."""
    t = np.clip(t, 0, 1)
    out = np.zeros(t.shape + (3,), dtype=np.float32)
    for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
        m = (t >= p0) & (t <= p1)
        k = ((t[m] - p0) / max(p1 - p0, 1e-6))[:, None]
        out[m] = hexc(c0) * (1 - k) + hexc(c1) * k
    return out


def ellipse_poly(cx, cy, a, b, angle, n=90):
    ca, sa = math.cos(angle), math.sin(angle)
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        x, y = a * math.cos(t), b * math.sin(t)
        pts.append((cx + x * ca - y * sa, cy + x * sa + y * ca))
    return pts


def mask_of(size, poly):
    m = Image.new("L", size, 0)
    ImageDraw.Draw(m).polygon(poly, fill=255)
    return m


def paint(canvas, mask, rgb, alpha=1.0):
    """Composite an RGB array through a mask onto an RGBA canvas."""
    layer = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).convert("RGBA")
    a = np.asarray(mask, dtype=np.float32) * alpha
    layer.putalpha(Image.fromarray(a.astype(np.uint8)))
    canvas.alpha_composite(layer)


def shadow(canvas, mask, blur, offset=(0, 0), strength=0.35, color="#5a0f2e"):
    m = mask.filter(ImageFilter.GaussianBlur(blur))
    if offset != (0, 0):
        shifted = Image.new("L", m.size, 0)
        shifted.paste(m, (int(offset[0]), int(offset[1])))
        m = shifted
    rgb = np.broadcast_to(hexc(color), (m.size[1], m.size[0], 3))
    paint(canvas, m, rgb, strength)


def finish(img, size):
    return img.resize(size, Image.LANCZOS)


def coords(n):
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    return x, y


# ---------------------------------------------------------------- roses

ROSES = {
    "rose_hot": [(0, "#7d0c3b"), (0.35, "#c41e63"), (0.75, "#ee5a98"), (1, "#ff9cc6")],
    "rose_blush": [(0, "#9a2a55"), (0.35, "#dc5c8c"), (0.75, "#f6a1c0"), (1, "#ffd7e6")],
    "rose_pastel": [(0, "#b04a78"), (0.35, "#ea8fb4"), (0.75, "#fbc3d8"), (1, "#fff0f6")],
}


def rose(stops, seed, out=256, ss=4):
    n = out * ss
    rng = random.Random(seed)
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    x, y = coords(n)
    c = n / 2
    R = n * 0.47
    dist = np.hypot(x - c, y - c) / R
    base = ramp(dist, stops)

    count = 30
    for i in range(count):
        t = i / (count - 1)
        reach = R * (1.0 - 0.83 * t)
        ang = i * GOLDEN + rng.uniform(-0.08, 0.08)
        a = reach * 0.5                       # along the petal
        b = reach * (0.46 + 0.3 * t)          # across it; inner petals cup wider
        cx = c + math.cos(ang) * reach * 0.48
        cy = c + math.sin(ang) * reach * 0.48
        poly = ellipse_poly(cx, cy, a, b, ang)
        m = mask_of((n, n), poly)

        shadow(img, m, blur=reach * 0.07, strength=0.45 if i else 0.3)
        # Each petal is a little lighter toward its own rim.
        own = np.hypot(x - cx, y - cy) / max(a, b)
        tint = base * (0.86 + 0.22 * np.clip(own, 0, 1))[..., None]
        paint(img, m, tint)

        # A curled-back rim catches the light.
        rim = Image.new("L", (n, n), 0)
        ImageDraw.Draw(rim).line(poly[-20:] + poly[:20], fill=255, width=max(2, int(reach * 0.05)))
        rim = rim.filter(ImageFilter.GaussianBlur(reach * 0.012))
        rim_rgb = ramp(dist * 0.6 + 0.45, stops)
        paint(img, Image.fromarray((np.asarray(rim) * (np.asarray(m) / 255)).astype(np.uint8)), rim_rgb, 0.75)

    # The tight swirl at the heart.
    d = ImageDraw.Draw(img)
    deep = tuple(int(v) for v in hexc(stops[0][1])) + (190,)
    for k in range(3):
        r = R * (0.16 - k * 0.045)
        d.arc([c - r, c - r * 0.8, c + r, c + r * 0.8], 200 + k * 70, 200 + k * 70 + 200, fill=deep,
              width=max(2, int(n * 0.007)))
    return finish(img, (out, out))


# ---------------------------------------------------------------- lilies

LILIES = {
    "lily_pink": dict(throat="#e9f2b0", body="#e0407e", deep="#b3195a", edge="#fff2f8", spot="#8e0f45"),
    "lily_soft": dict(throat="#eef5c4", body="#f07aa8", deep="#cf3f78", edge="#fff7fb", spot="#a5205a"),
}


def lily(colors, seed, out=300, ss=4):
    n = out * ss
    rng = np.random.default_rng(seed)
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    x, y = coords(n)
    c = n / 2
    R = n * 0.48

    def petal(angle, length, width):
        ca, sa = math.cos(angle), math.sin(angle)
        left, right = [], []
        for i in range(41):
            u = i / 40
            w = width * math.sin(math.pi * u ** 0.8) * (1 - 0.25 * u)
            px, py = c + ca * length * u, c + sa * length * u
            left.append((px - sa * w, py + ca * w))
            right.append((px + sa * w, py - ca * w))
        poly = left + right[::-1]
        m = mask_of((n, n), poly)

        # u: how far along the petal; v: how far from its midline (0 centre, 1 edge).
        rx, ry = x - c, y - c
        u = np.clip((rx * ca + ry * sa) / length, 0, 1)
        lat = np.abs(-rx * sa + ry * ca)
        wu = width * np.sin(np.pi * np.maximum(u, 1e-3) ** 0.8) * (1 - 0.25 * u)
        v = np.clip(lat / np.maximum(wu, 1), 0, 1)

        along = ramp(u, [(0, colors["throat"]), (0.18, colors["deep"]), (0.55, colors["body"]),
                         (1, colors["edge"])])
        edge = hexc(colors["edge"])
        k = np.clip((v - 0.55) / 0.45, 0, 1)[..., None] ** 1.4
        rgb = along * (1 - k) + edge * k
        # Darker down the midrib.
        rib = np.clip(1 - v / 0.08, 0, 1)[..., None] * ((u > 0.1) & (u < 0.85))[..., None]
        rgb = rgb * (1 - 0.18 * rib)
        # One side of each petal turns slightly away from the light.
        side = np.sign(-rx * sa + ry * ca)[..., None]
        rgb = rgb * (1 - 0.06 * side)

        shadow(img, m, blur=n * 0.012, offset=(n * 0.004, n * 0.008), strength=0.35)
        paint(img, m, rgb)

        # Freckles, like a stargazer's.
        d = ImageDraw.Draw(img)
        spot = tuple(int(q) for q in hexc(colors["spot"])) + (210,)
        for _ in range(26):
            uu = rng.uniform(0.15, 0.55)
            vv = rng.uniform(-0.5, 0.5)
            wv = width * math.sin(math.pi * uu ** 0.8) * (1 - 0.25 * uu) * vv
            sx = c + ca * length * uu - sa * wv
            sy = c + sa * length * uu + ca * wv
            r = n * rng.uniform(0.003, 0.007)
            d.ellipse([sx - r, sy - r, sx + r, sy + r], fill=spot)

    up = -math.pi / 2
    for k in range(3):   # broader inner petals behind
        petal(up + math.pi / 3 + k * 2 * math.pi / 3, R * 0.93, R * 0.24)
    for k in range(3):   # pointed outer petals in front
        petal(up + k * 2 * math.pi / 3, R, R * 0.19)

    # Stamens and pistil.
    d = ImageDraw.Draw(img)
    for k in range(6):
        ang = up + k * math.pi / 3 + 0.25
        L = R * 0.55
        ex, ey = c + math.cos(ang) * L, c + math.sin(ang) * L
        d.line([(c, c), (ex, ey)], fill=(236, 244, 210, 255), width=int(n * 0.007))
        d.ellipse(ellipse_bbox(ex, ey, n * 0.022, n * 0.011), fill=(163, 72, 30, 255))
    px, py = c + math.cos(up - 0.3) * R * 0.62, c + math.sin(up - 0.3) * R * 0.62
    d.line([(c, c), (px, py)], fill=(196, 222, 140, 255), width=int(n * 0.01))
    d.ellipse(ellipse_bbox(px, py, n * 0.016, n * 0.016), fill=(178, 206, 112, 255))
    glow = Image.new("L", (n, n), 0)
    ImageDraw.Draw(glow).ellipse(ellipse_bbox(c, c, R * 0.12, R * 0.12), fill=255)
    paint(img, glow.filter(ImageFilter.GaussianBlur(R * 0.05)), np.broadcast_to(hexc("#f4f9c8"), (n, n, 3)), 0.8)
    return finish(img, (out, out))


def ellipse_bbox(cx, cy, rx, ry):
    return [cx - rx, cy - ry, cx + rx, cy + ry]


# ---------------------------------------------------------------- leaves, petals

def leaf(seed, out=(110, 260), ss=4):
    w, h = out[0] * ss, out[1] * ss
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    cx = w / 2
    left, right = [], []
    for i in range(41):
        u = i / 40
        half = w * 0.4 * math.sin(math.pi * u ** 0.9)
        yy = h * (1 - u)
        bend = math.sin(u * math.pi) * w * 0.04
        left.append((cx - half + bend, yy))
        right.append((cx + half + bend, yy))
    m = mask_of((w, h), left + right[::-1])
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    rgb = ramp(1 - y / h, [(0, "#2c5f34"), (0.6, "#4f9a52"), (1, "#7cc06f")])
    rgb = rgb * (0.85 + 0.25 * (x / w))[..., None]
    paint(img, m, rgb)
    d = ImageDraw.Draw(img)
    d.line([(cx, h), (cx + w * 0.03, h * 0.05)], fill=(170, 220, 150, 170), width=ss * 2)
    return finish(img, out)


def petal(stops, out=128, ss=4):
    n = out * ss
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    pts = []
    for i in range(120):
        t = 2 * math.pi * i / 120
        # A rounded heart: wide, slightly notched top, narrow base.
        r = 0.42 * (1 - 0.12 * math.cos(2 * t)) * (1 - 0.35 * max(0, math.sin(t)) ** 3)
        notch = 0.06 * math.exp(-((t - 3 * math.pi / 2) ** 2) / 0.02)
        pts.append((n / 2 + math.cos(t) * (r - notch) * n, n / 2 + math.sin(t) * (r - notch) * n * 1.05))
    m = mask_of((n, n), pts)
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    rgb = ramp(1 - (y / n - 0.1) / 0.8, [(0, stops[1][1]), (0.6, stops[2][1]), (1, stops[3][1])])
    rgb = rgb * (0.9 + 0.15 * np.cos((x / n - 0.5) * 3))[..., None]
    paint(img, m, rgb)
    d = ImageDraw.Draw(img)
    vein = tuple(int(v) for v in hexc(stops[1][1])) + (70,)
    d.line([(n / 2, n * 0.86), (n / 2, n * 0.3)], fill=vein, width=ss * 2)
    return finish(img, (out, out))


# ---------------------------------------------------------------- wrapping, bow, stems

def wrap_front(out=(560, 470), ss=3):
    w, h = out[0] * ss, out[1] * ss
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)

    def piece(poly, stops, folds):
        m = mask_of((w, h), poly)
        rgb = ramp(y / h, stops)
        # Soft vertical creases in the paper.
        rgb = rgb * (0.94 + 0.06 * np.sin(x / w * math.pi * folds))[..., None]
        shadow(img, m, blur=w * 0.02, offset=(0, w * 0.01), strength=0.3)
        paint(img, m, rgb)

    def top_edge(x0, x1, y0, y1, dip, waves):
        pts = []
        for i in range(61):
            u = i / 60
            yy = y0 + (y1 - y0) * u + dip * math.sin(math.pi * u) + h * 0.012 * math.sin(u * math.pi * waves)
            pts.append((x0 + (x1 - x0) * u, yy))
        return pts

    tip_l, tip_r = (w * 0.43, h), (w * 0.57, h)
    # Back fold on the right, then the main sheet over it.
    piece(top_edge(w * 0.35, w * 1.0, h * 0.30, h * 0.02, h * 0.05, 9) + [(w * 0.62, h), (w * 0.5, h)],
          [(0, "#f6b8d0"), (1, "#e48ab0")], 7)
    piece(top_edge(w * 0.0, w * 0.78, h * 0.0, h * 0.42, h * 0.08, 11) + [tip_r, tip_l],
          [(0, "#fff3f8"), (0.6, "#fbd5e4"), (1, "#f3b3cd")], 9)
    return finish(img, out)


def wrap_back(out=(620, 560), ss=3):
    w, h = out[0] * ss, out[1] * ss
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    pts = []
    for i in range(81):
        u = i / 80
        pts.append((w * u, h * 0.06 + h * 0.05 * math.cos(u * math.pi * 2) + h * 0.015 * math.sin(u * math.pi * 14)))
    pts += [(w * 0.58, h), (w * 0.42, h)]
    m = mask_of((w, h), pts)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    rgb = ramp(y / h, [(0, "#f4a3c4"), (1, "#c95b8d")])
    rgb = rgb * (0.92 + 0.08 * np.sin(x / w * math.pi * 8))[..., None]
    paint(img, m, rgb)
    return finish(img, out)


def bow(out=(300, 250), ss=4):
    w, h = out[0] * ss, out[1] * ss
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    satin = ramp((x + y) / (w + h) * 2 % 1, [(0, "#c42b6c"), (0.3, "#ff8dbd"), (0.5, "#e2468a"),
                                            (0.8, "#ff9cc8"), (1, "#c42b6c")])
    cx, cy = w / 2, h * 0.36

    def shape(poly, darker=1.0):
        m = mask_of((w, h), poly)
        shadow(img, m, blur=w * 0.015, offset=(0, w * 0.01), strength=0.35)
        paint(img, m, satin * darker)

    # Tails with a V-cut.
    shape([(cx - w * 0.04, cy), (cx - w * 0.2, h * 0.92), (cx - w * 0.14, h * 0.86), (cx - w * 0.09, h * 0.97),
           (cx + w * 0.03, cy)], 0.85)
    shape([(cx + w * 0.04, cy), (cx + w * 0.2, h * 0.94), (cx + w * 0.13, h * 0.88), (cx + w * 0.08, h * 0.99),
           (cx - w * 0.03, cy)], 0.85)
    # Loops.
    for sgn in (-1, 1):
        loop = ellipse_poly(cx + sgn * w * 0.24, cy - h * 0.06, w * 0.24, h * 0.17, sgn * -0.35)
        shape(loop)
        hole = mask_of((w, h), ellipse_poly(cx + sgn * w * 0.2, cy - h * 0.04, w * 0.11, h * 0.06, sgn * -0.35))
        paint(img, hole.filter(ImageFilter.GaussianBlur(w * 0.01)), satin * 0.6)
    # Knot.
    shape(ellipse_poly(cx, cy, w * 0.07, h * 0.09, 0), 0.95)
    return finish(img, out)


def stems(out=(150, 160), ss=4):
    w, h = out[0] * ss, out[1] * ss
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    rng = random.Random(3)
    for i in range(9):
        x0 = w * (0.38 + 0.24 * i / 8)
        x1 = x0 + (x0 - w / 2) * 0.9 + rng.uniform(-w * 0.03, w * 0.03)
        g = rng.randint(0, 30)
        d.line([(x0, 0), (x1, h * rng.uniform(0.8, 0.97))], fill=(58 + g, 120 + g, 62, 255), width=ss * 5)
    return finish(img, out)


def soft_dot(out=96):
    n = out
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    r = np.hypot(x - n / 2, y - n / 2) / (n / 2)
    a = np.clip(1 - r, 0, 1) ** 1.6 * 255
    img = Image.new("RGBA", (n, n), (255, 255, 255, 0))
    img.putalpha(Image.fromarray(a.astype(np.uint8)))
    return img


def make_all():
    ART.mkdir(parents=True, exist_ok=True)
    art = {}
    for i, (name, stops) in enumerate(ROSES.items()):
        art[name] = rose(stops, seed=i)
        art["petal_" + name.split("_")[1]] = petal(stops)
    for i, (name, cols) in enumerate(LILIES.items()):
        art[name] = lily(cols, seed=10 + i)
    art["leaf"] = leaf(1)
    art["wrap_front"] = wrap_front()
    art["wrap_back"] = wrap_back()
    art["bow"] = bow()
    art["stems"] = stems()
    art["dot"] = soft_dot()
    for name, img in art.items():
        img.save(ART / f"{name}.png", optimize=True)
    return art


if __name__ == "__main__":
    art = make_all()
    if "--preview" in sys.argv:
        out = sys.argv[sys.argv.index("--preview") + 1]
        sheet = Image.new("RGBA", (1600, 700), "#3a1030")
        xpos = 10
        ypos = 10
        for name, img in art.items():
            if xpos + img.width > 1600:
                xpos = 10
                ypos += 320
            sheet.alpha_composite(img, (xpos, ypos))
            xpos += img.width + 10
        sheet.save(out)
