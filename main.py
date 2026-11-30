#!/usr/bin/env python3
"""Cutest Cat Picture Showdown — deterministic PIL illustration.

Draws one AI-generated-style picture of a cat: a tiny ginger kitten
wedged into a cardboard box that is slightly too small for it, paws
draped over the edge, huge eyes, a yarn ball beside the box. Warm
cream background, soft sunset glow, no clutter — the cat is the whole
point of the frame.

Output: entry.png, exactly 1024x1024, under the 1 MiB gate.
Deterministic: no randomness, no timestamps, no network.
Run: python3 main.py
"""

import hashlib
import os
import sys
from PIL import Image, ImageDraw, ImageFilter

# ---------------------------------------------------------------- palette
# Warm, soft, sunlit: cream background, ginger tabby, cardboard brown.
PALETTE = {
    "bg_top": (255, 243, 224),
    "bg_bottom": (255, 214, 170),
    "glow": (255, 196, 120),
    "bokeh": (255, 255, 255),
    "floor_shadow": (190, 130, 80),
    "box_front": (214, 164, 110),
    "box_side": (186, 134, 84),
    "box_top_dark": (96, 62, 34),
    "box_flap": (226, 180, 128),
    "box_line": (150, 104, 62),
    "heart": (232, 84, 96),
    "fur": (245, 166, 84),
    "fur_dark": (224, 130, 52),
    "fur_light": (255, 205, 140),
    "ear_inner": (244, 150, 150),
    "eye_white": (255, 255, 255),
    "iris": (122, 74, 30),
    "pupil": (30, 18, 10),
    "nose": (240, 120, 130),
    "blush": (244, 150, 150),
    "whisker": (120, 84, 52),
    "yarn": (214, 64, 74),
    "yarn_dark": (168, 40, 52),
    "vignette": (120, 70, 30),
}

SIZE = 1024          # final image is exactly 1024x1024
SS = 2               # supersample factor: draw at 2048, downscale
W = SIZE * SS        # working canvas
MAX_BYTES = 1_048_576  # gate: entry.png must be at most 1 MiB


# ---------------------------------------------------------------- helpers
def lerp(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def soft_ellipse(base, box, fill, blur):
    """Draw an ellipse on its own layer, blur it, composite — soft glow."""
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.ellipse(box, fill=fill + (255,))
    layer = layer.filter(ImageFilter.GaussianBlur(blur))
    base.alpha_composite(layer)


def heart(draw, cx, cy, s, color):
    """A small heart centred at (cx, cy), roughly s wide."""
    pts = []
    for i in range(61):
        t = i / 60.0 * 2 * 3.141592653589793
        x = 16 * (3.141592653589793 and __import__("math").sin(t) ** 3)
        y = (13 * __import__("math").cos(t) - 5 * __import__("math").cos(2 * t)
             - 2 * __import__("math").cos(3 * t) - __import__("math").cos(4 * t))
        pts.append((cx + x * s / 16.0, cy - y * s / 16.0))
    draw.polygon(pts, fill=color)


# ---------------------------------------------------------------- scene
def draw_background(img):
    d = ImageDraw.Draw(img)
    top, bottom = PALETTE["bg_top"], PALETTE["bg_bottom"]
    for y in range(W):
        d.line([(0, y), (W, y)], fill=lerp(top, bottom, y / (W - 1)))
    # warm sunset glow, top-left — soft and light so the backdrop
    # stays cream, not muddy
    soft_ellipse(img, (-260, -260, 640, 640), (255, 205, 140), 200)
    # a few soft bokeh dots, kept sparse so the cat stays the focus
    for (x, y, r, a) in [(1740, 330, 90, 70), (1880, 700, 60, 55),
                         (180, 560, 70, 50), (320, 1520, 55, 45),
                         (1820, 1420, 70, 45)]:
        layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
        dd = ImageDraw.Draw(layer)
        dd.ellipse([x - r, y - r, x + r, y + r],
                   fill=PALETTE["bokeh"] + (a,))
        layer = layer.filter(ImageFilter.GaussianBlur(18))
        img.alpha_composite(layer)


def draw_floor_shadow(img):
    soft_ellipse(img, (430, 1620, 1620, 1800), PALETTE["floor_shadow"], 60)


def draw_box(img):
    d = ImageDraw.Draw(img)
    # right side face (darker), then front face
    d.polygon([(1460, 1150), (1610, 1220), (1610, 1710), (1460, 1710)],
              fill=PALETTE["box_side"])
    d.rectangle([580, 1150, 1460, 1710], fill=PALETTE["box_front"])
    # front face shading: soft vertical gradient stripes of cardboard
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    dd = ImageDraw.Draw(layer)
    dd.rectangle([580, 1150, 700, 1710], fill=(255, 255, 255, 18))
    dd.rectangle([1340, 1150, 1460, 1710], fill=(0, 0, 0, 14))
    img.alpha_composite(layer)
    # dark opening the kitten pops out of
    d.ellipse([620, 1080, 1420, 1240], fill=PALETTE["box_top_dark"])
    # open flaps, tilted outwards
    d.polygon([(580, 1150), (420, 1000), (560, 940), (700, 1120)],
              fill=PALETTE["box_flap"])
    d.polygon([(1460, 1150), (1620, 1000), (1480, 940), (1340, 1120)],
              fill=PALETTE["box_flap"])
    # tape strip down the front
    d.rectangle([990, 1150, 1050, 1710], fill=(196, 148, 98))
    # outline
    d.line([(580, 1150), (1460, 1150)], fill=PALETTE["box_line"], width=6)
    d.line([(580, 1150), (580, 1710)], fill=PALETTE["box_line"], width=6)
    d.line([(1460, 1150), (1460, 1710)], fill=PALETTE["box_line"], width=6)
    d.line([(580, 1710), (1460, 1710)], fill=PALETTE["box_line"], width=6)
    # little heart stamped on the box front
    heart(d, 800, 1520, 90, PALETTE["heart"])


def draw_tail(img):
    """Ginger tail curling out of the box on the right, striped."""
    d = ImageDraw.Draw(img)
    pts = [(1500, 1560), (1600, 1520), (1680, 1440), (1700, 1330),
           (1660, 1240), (1580, 1200)]
    # thick curved tail: overlapping circles along a smooth path
    import math
    for i in range(len(pts) - 1):
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        steps = 24
        for s in range(steps + 1):
            t = s / steps
            x = x0 + (x1 - x0) * t
            y = y0 + (y1 - y0) * t + 26 * math.sin(t * math.pi) * 0
            r = 52 - 14 * (i * steps + s) / ((len(pts) - 1) * steps)
            d.ellipse([x - r, y - r, x + r, y + r], fill=PALETTE["fur"])
    # stripes on the tail (the tip stays ginger, no separate light
    # blob — it read as a detached ball)
    for (x, y, r) in [(1630, 1480, 46), (1690, 1370, 40), (1640, 1250, 34),
                      (1580, 1210, 30)]:
        d.ellipse([x - r, y - r * 0.55, x + r, y + r * 0.55],
                  fill=PALETTE["fur_dark"])


def draw_kitten(img):
    d = ImageDraw.Draw(img)
    cx, cy, r = 1020, 1010, 330
    # ears (behind the head circle)
    d.polygon([(700, 820), (770, 560), (950, 760)], fill=PALETTE["fur"])
    d.polygon([(1340, 820), (1270, 560), (1090, 760)], fill=PALETTE["fur"])
    d.polygon([(740, 790), (790, 620), (900, 740)], fill=PALETTE["ear_inner"])
    d.polygon([(1300, 790), (1250, 620), (1140, 740)], fill=PALETTE["ear_inner"])
    # head
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=PALETTE["fur"])
    # forehead tabby stripes
    for (x0, y0, x1, y1) in [(960, 700, 990, 800), (1005, 690, 1035, 795),
                             (1050, 700, 1080, 800)]:
        d.rounded_rectangle([x0, y0, x1, y1], radius=14,
                            fill=PALETTE["fur_dark"])
    # cheek stripes
    for (x0, y0, x1, y1) in [(700, 1000, 790, 1024), (700, 1060, 790, 1084),
                             (1250, 1000, 1340, 1024),
                             (1250, 1060, 1340, 1084)]:
        d.rounded_rectangle([x0, y0, x1, y1], radius=12,
                            fill=PALETTE["fur_dark"])
    # cream muzzle patch
    d.ellipse([900, 1080, 1140, 1290], fill=PALETTE["fur_light"])
    # blush
    for bx in (800, 1240):
        layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
        dd = ImageDraw.Draw(layer)
        dd.ellipse([bx - 55, 1120, bx + 55, 1180],
                   fill=PALETTE["blush"] + (110,))
        layer = layer.filter(ImageFilter.GaussianBlur(16))
        img.alpha_composite(layer)
    # big eyes: huge, glossy, looking up and to the side (adoring)
    for ex in (880, 1160):
        d.ellipse([ex - 88, 920, ex + 88, 1096], fill=PALETTE["eye_white"])
        d.ellipse([ex - 66, 950, ex + 66, 1082], fill=PALETTE["iris"])
        d.ellipse([ex - 40, 980, ex + 40, 1060], fill=PALETTE["pupil"])
        d.ellipse([ex - 52, 952, ex - 8, 996], fill=(255, 255, 255))
        d.ellipse([ex + 22, 1024, ex + 44, 1046], fill=(255, 255, 255))
    # tiny pink nose
    d.polygon([(995, 1145), (1045, 1145), (1020, 1180)], fill=PALETTE["nose"])
    d.rounded_rectangle([992, 1140, 1048, 1162], radius=10,
                        fill=PALETTE["nose"])
    # little "w" mouth
    d.arc([975, 1175, 1020, 1225], start=10, end=170,
          fill=PALETTE["whisker"], width=7)
    d.arc([1020, 1175, 1065, 1225], start=10, end=170,
          fill=PALETTE["whisker"], width=7)
    # whiskers
    for (x0, y0, x1, y1) in [(760, 1130, 560, 1080), (760, 1170, 570, 1170),
                             (760, 1210, 580, 1260),
                             (1280, 1130, 1480, 1080),
                             (1280, 1170, 1470, 1170),
                             (1280, 1210, 1460, 1260)]:
        d.line([(x0, y0), (x1, y1)], fill=PALETTE["whisker"], width=6)
    # front paws draped over the box edge, tucked under the chin:
    # low enough that they read as two paws, not a bar across the face
    for px in (830, 1210):
        d.rounded_rectangle([px - 95, 1240, px + 95, 1460], radius=95,
                            fill=PALETTE["fur"])
        d.rounded_rectangle([px - 95, 1240, px + 95, 1300], radius=40,
                            fill=PALETTE["fur_light"])
        for tx in (px - 32, px + 32):
            d.line([(tx, 1360), (tx, 1420)], fill=PALETTE["fur_dark"],
                   width=6)


def draw_yarn(img):
    d = ImageDraw.Draw(img)
    cx, cy, r = 420, 1620, 115
    # soft shadow under the ball
    soft_ellipse(img, (cx - 130, cy + 70, cx + 130, cy + 140),
                 PALETTE["floor_shadow"], 24)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=PALETTE["yarn"])
    # wrapped yarn strands
    for (a0, a1, w) in [(200, 340, 10), (20, 160, 10), (110, 250, 10),
                        (290, 70, 10)]:
        d.arc([cx - r + 12, cy - r + 12, cx + r - 12, cy + r - 12],
              start=a0, end=a1, fill=PALETTE["yarn_dark"], width=w)
    d.ellipse([cx - 34, cy - 34, cx + 34, cy + 34], fill=PALETTE["yarn_dark"])
    # loose strand curling from the ball toward the box — short,
    # so it stops clear of the heart on the box front
    d.arc([400, 1600, 760, 1850], start=260, end=320,
          fill=PALETTE["yarn_dark"], width=12)


def draw_vignette(img):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.rectangle([0, 0, W, W], outline=PALETTE["vignette"] + (40,), width=70)
    layer = layer.filter(ImageFilter.GaussianBlur(70))
    img.alpha_composite(layer)


def render():
    """Build the full picture at supersampled resolution, downscale."""
    img = Image.new("RGBA", (W, W), PALETTE["bg_top"] + (255,))
    draw_background(img)
    draw_floor_shadow(img)
    draw_box(img)
    draw_tail(img)
    draw_kitten(img)
    draw_yarn(img)
    draw_vignette(img)
    img = img.convert("RGB")
    return img.resize((SIZE, SIZE), Image.LANCZOS)


# ---------------------------------------------------------------- output
def resolve_outputs():
    """Primary output is entry.png next to this script (the repo file);
    the harness also expects /output/entry.png, so mirror there when
    /output exists."""
    here = os.path.dirname(os.path.abspath(__file__))
    paths = [os.path.join(here, "entry.png")]
    if os.path.isdir("/output"):
        paths.append("/output/entry.png")
    return paths


def verify_png(path):
    """Gate checks: whole PNG or JPEG, exactly 1024x1024, at most 1 MiB."""
    with open(path, "rb") as f:
        data = f.read()
    is_png = data[:8] == b"\x89PNG\r\n\x1a\n"
    is_jpg = data[:2] == b"\xff\xd8"
    assert is_png or is_jpg, "not a PNG or JPEG file"
    assert len(data) <= MAX_BYTES, (
        f"entry file is {len(data)} bytes, over the 1 MiB gate")
    with Image.open(path) as im:
        assert im.format in ("PNG", "JPEG"), f"format is {im.format}"
        assert im.size == (SIZE, SIZE), f"size is {im.size}, not 1024x1024"
        # not-blank check: a real picture has colour variety
        small = im.convert("RGB").resize((64, 64))
        colours = small.getcolors(maxcolors=64 * 64)
        assert colours is not None and len(colours) > 50, (
            "image looks blank or solid-colour")
    return hashlib.sha256(data).hexdigest(), len(data)


def save_entry(img, path):
    """Save as PNG; if it ever breached the 1 MiB gate, fall back to
    JPEG (the gate accepts PNG or JPEG) at quality 90 and verify that
    instead — the returned path is the verified one."""
    img.save(path, format="PNG", optimize=True)
    if os.path.getsize(path) > MAX_BYTES:
        jpg = path.rsplit(".", 1)[0] + ".jpg"
        img.save(jpg, format="JPEG", quality=90, optimize=True)
        os.remove(path)
        path = jpg
    return path


def main():
    img = render()
    assert img.size == (SIZE, SIZE), f"rendered {img.size}, not 1024x1024"
    paths = resolve_outputs()
    digest = None
    for path in paths:
        saved = save_entry(img, path)
        d, n = verify_png(saved)
        digest = d
        print(f"wrote {saved} ({n} bytes, sha256 {d})")
    print(f"OK entry.png {SIZE}x{SIZE} sha256={digest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
