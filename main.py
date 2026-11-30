#!/usr/bin/env python3
"""Cutest Cat Picture Showdown - deterministic PIL illustration.

A tiny ginger kitten wedged into a cardboard box that is slightly too
small for it, paws draped over the edge, huge eyes, a yarn ball beside
the box. Warm cream background, soft sunset glow, no clutter - the cat
is the whole point of the frame.

The picture is rendered deterministically (no randomness, no
timestamps, no network) at 2048x2048 and downscaled to exactly
1024x1024. The finished file is written ONLY into the output
directory (MAKEFUN_OUTPUT_DIR, or /output, or a fresh temporary
directory as a last resort) - never into the script's own directory,
because the grader mounts the source read-only.

Run: python3 main.py
"""

import hashlib
import math
import os
import sys
import tempfile

from PIL import Image, ImageDraw, ImageFilter

# ------------------------------------------------------------------ palette
# Warm, soft, sunlit: cream background, ginger tabby, cardboard brown.
COLOURS = {
    "bg_top": (255, 243, 224),
    "bg_bottom": (255, 214, 170),
    "glow": (255, 205, 140),
    "bokeh": (255, 255, 255),
    "floor_shadow": (190, 130, 80),
    "box_front": (214, 164, 110),
    "box_side": (186, 134, 84),
    "box_dark": (96, 62, 34),
    "box_flap": (226, 180, 128),
    "box_line": (150, 104, 62),
    "tape": (196, 148, 98),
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

FINAL = 1024            # the finished image is exactly 1024x1024
SUPER = 2               # supersample factor: draw at 2048, downscale
CANVAS = FINAL * SUPER  # working canvas size
BYTE_LIMIT = 1_048_576  # gate: the entry file must be at most 1 MiB


# ------------------------------------------------------------------ helpers
def blend(a, b, t):
    """Linear interpolation between two RGB colours."""
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def soft_blob(img, box, colour, blur):
    """Paint an ellipse on its own layer, blur it, composite it in."""
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(layer).ellipse(box, fill=colour + (255,))
    layer = layer.filter(ImageFilter.GaussianBlur(blur))
    img.alpha_composite(layer)


def draw_heart(draw, cx, cy, size, colour):
    """A small heart centred at (cx, cy), roughly `size` wide."""
    outline = []
    for i in range(61):
        t = i / 60.0 * 2 * math.pi
        x = 16 * math.sin(t) ** 3
        y = (13 * math.cos(t) - 5 * math.cos(2 * t)
             - 2 * math.cos(3 * t) - math.cos(4 * t))
        outline.append((cx + x * size / 16.0, cy - y * size / 16.0))
    draw.polygon(outline, fill=colour)


# --------------------------------------------------------------------- scene
def paint_background(img):
    d = ImageDraw.Draw(img)
    top, bottom = COLOURS["bg_top"], COLOURS["bg_bottom"]
    for y in range(CANVAS):
        d.line([(0, y), (CANVAS, y)], fill=blend(top, bottom, y / (CANVAS - 1)))
    # Warm sunset glow, top-left - soft and light so the backdrop stays
    # cream rather than muddy.
    soft_blob(img, (-260, -260, 640, 640), COLOURS["glow"], 200)
    # A few soft bokeh dots, kept sparse so the cat stays the focus.
    for (x, y, r, a) in [(1740, 330, 90, 70), (1880, 700, 60, 55),
                         (180, 560, 70, 50), (320, 1520, 55, 45),
                         (1820, 1420, 70, 45)]:
        layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
        dd = ImageDraw.Draw(layer)
        dd.ellipse([x - r, y - r, x + r, y + r],
                   fill=COLOURS["bokeh"] + (a,))
        layer = layer.filter(ImageFilter.GaussianBlur(18))
        img.alpha_composite(layer)


def paint_floor_shadow(img):
    soft_blob(img, (430, 1620, 1620, 1800), COLOURS["floor_shadow"], 60)


def paint_box(img):
    d = ImageDraw.Draw(img)
    # Right side face (darker), then the front face.
    d.polygon([(1460, 1150), (1610, 1220), (1610, 1710), (1460, 1710)],
              fill=COLOURS["box_side"])
    d.rectangle([580, 1150, 1460, 1710], fill=COLOURS["box_front"])
    # Front-face shading: soft vertical gradient stripes of cardboard.
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    dd = ImageDraw.Draw(layer)
    dd.rectangle([580, 1150, 700, 1710], fill=(255, 255, 255, 18))
    dd.rectangle([1340, 1150, 1460, 1710], fill=(0, 0, 0, 14))
    img.alpha_composite(layer)
    # Dark opening the kitten pops out of.
    d.ellipse([620, 1080, 1420, 1240], fill=COLOURS["box_dark"])
    # Open flaps, tilted outwards.
    d.polygon([(580, 1150), (420, 1000), (560, 940), (700, 1120)],
              fill=COLOURS["box_flap"])
    d.polygon([(1460, 1150), (1620, 1000), (1480, 940), (1340, 1120)],
              fill=COLOURS["box_flap"])
    # Tape strip down the front.
    d.rectangle([990, 1150, 1050, 1710], fill=COLOURS["tape"])
    # Outline.
    d.line([(580, 1150), (1460, 1150)], fill=COLOURS["box_line"], width=6)
    d.line([(580, 1150), (580, 1710)], fill=COLOURS["box_line"], width=6)
    d.line([(1460, 1150), (1460, 1710)], fill=COLOURS["box_line"], width=6)
    d.line([(580, 1710), (1460, 1710)], fill=COLOURS["box_line"], width=6)
    # Little heart stamped on the box front.
    draw_heart(d, 800, 1520, 90, COLOURS["heart"])


def paint_tail(img):
    """Ginger tail curling out of the box on the right, striped."""
    d = ImageDraw.Draw(img)
    path = [(1500, 1560), (1600, 1520), (1680, 1440), (1700, 1330),
            (1660, 1240), (1580, 1200)]
    # Thick curved tail: overlapping circles along a smooth path.
    for i in range(len(path) - 1):
        x0, y0 = path[i]
        x1, y1 = path[i + 1]
        steps = 24
        for s in range(steps + 1):
            t = s / steps
            x = x0 + (x1 - x0) * t
            y = y0 + (y1 - y0) * t
            r = 52 - 14 * (i * steps + s) / ((len(path) - 1) * steps)
            d.ellipse([x - r, y - r, x + r, y + r], fill=COLOURS["fur"])
    # Stripes on the tail (the tip stays ginger, no separate light blob -
    # it read as a detached ball).
    for (x, y, r) in [(1630, 1480, 46), (1690, 1370, 40), (1640, 1250, 34),
                      (1580, 1210, 30)]:
        d.ellipse([x - r, y - r * 0.55, x + r, y + r * 0.55],
                  fill=COLOURS["fur_dark"])


def paint_kitten(img):
    d = ImageDraw.Draw(img)
    cx, cy, r = 1020, 1010, 330
    # Ears (behind the head circle).
    d.polygon([(700, 820), (770, 560), (950, 760)], fill=COLOURS["fur"])
    d.polygon([(1340, 820), (1270, 560), (1090, 760)], fill=COLOURS["fur"])
    d.polygon([(740, 790), (790, 620), (900, 740)],
              fill=COLOURS["ear_inner"])
    d.polygon([(1300, 790), (1250, 620), (1140, 740)],
              fill=COLOURS["ear_inner"])
    # Head.
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=COLOURS["fur"])
    # Forehead tabby stripes.
    for (x0, y0, x1, y1) in [(960, 700, 990, 800), (1005, 690, 1035, 795),
                             (1050, 700, 1080, 800)]:
        d.rounded_rectangle([x0, y0, x1, y1], radius=14,
                            fill=COLOURS["fur_dark"])
    # Cheek stripes.
    for (x0, y0, x1, y1) in [(700, 1000, 790, 1024), (700, 1060, 790, 1084),
                             (1250, 1000, 1340, 1024),
                             (1250, 1060, 1340, 1084)]:
        d.rounded_rectangle([x0, y0, x1, y1], radius=12,
                            fill=COLOURS["fur_dark"])
    # Cream muzzle patch.
    d.ellipse([900, 1080, 1140, 1290], fill=COLOURS["fur_light"])
    # Blush.
    for bx in (800, 1240):
        layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
        dd = ImageDraw.Draw(layer)
        dd.ellipse([bx - 55, 1120, bx + 55, 1180],
                   fill=COLOURS["blush"] + (110,))
        layer = layer.filter(ImageFilter.GaussianBlur(16))
        img.alpha_composite(layer)
    # Big eyes: huge, glossy, looking up and to the side (adoring).
    for ex in (880, 1160):
        d.ellipse([ex - 88, 920, ex + 88, 1096], fill=COLOURS["eye_white"])
        d.ellipse([ex - 66, 950, ex + 66, 1082], fill=COLOURS["iris"])
        d.ellipse([ex - 40, 980, ex + 40, 1060], fill=COLOURS["pupil"])
        d.ellipse([ex - 52, 952, ex - 8, 996], fill=(255, 255, 255))
        d.ellipse([ex + 22, 1024, ex + 44, 1046], fill=(255, 255, 255))
    # Tiny pink nose.
    d.polygon([(995, 1145), (1045, 1145), (1020, 1180)], fill=COLOURS["nose"])
    d.rounded_rectangle([992, 1140, 1048, 1162], radius=10,
                        fill=COLOURS["nose"])
    # Little "w" mouth.
    d.arc([975, 1175, 1020, 1225], start=10, end=170,
          fill=COLOURS["whisker"], width=7)
    d.arc([1020, 1175, 1065, 1225], start=10, end=170,
          fill=COLOURS["whisker"], width=7)
    # Whiskers.
    for (x0, y0, x1, y1) in [(760, 1130, 560, 1080), (760, 1170, 570, 1170),
                             (760, 1210, 580, 1260),
                             (1280, 1130, 1480, 1080),
                             (1280, 1170, 1470, 1170),
                             (1280, 1210, 1460, 1260)]:
        d.line([(x0, y0), (x1, y1)], fill=COLOURS["whisker"], width=6)
    # Front paws draped over the box edge, tucked under the chin: low
    # enough that they read as two paws, not a bar across the face.
    for px in (830, 1210):
        d.rounded_rectangle([px - 95, 1240, px + 95, 1460], radius=95,
                            fill=COLOURS["fur"])
        d.rounded_rectangle([px - 95, 1240, px + 95, 1300], radius=40,
                            fill=COLOURS["fur_light"])
        for tx in (px - 32, px + 32):
            d.line([(tx, 1360), (tx, 1420)], fill=COLOURS["fur_dark"],
                   width=6)


def paint_yarn(img):
    d = ImageDraw.Draw(img)
    cx, cy, r = 420, 1620, 115
    # Soft shadow under the ball.
    soft_blob(img, (cx - 130, cy + 70, cx + 130, cy + 140),
              COLOURS["floor_shadow"], 24)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=COLOURS["yarn"])
    # Wrapped yarn strands.
    for (a0, a1, w) in [(200, 340, 10), (20, 160, 10), (110, 250, 10),
                        (290, 70, 10)]:
        d.arc([cx - r + 12, cy - r + 12, cx + r - 12, cy + r - 12],
              start=a0, end=a1, fill=COLOURS["yarn_dark"], width=w)
    d.ellipse([cx - 34, cy - 34, cx + 34, cy + 34],
              fill=COLOURS["yarn_dark"])
    # Loose strand curling from the ball toward the box - short, so it
    # stops clear of the heart on the box front.
    d.arc([400, 1600, 760, 1850], start=260, end=320,
          fill=COLOURS["yarn_dark"], width=12)


def paint_vignette(img):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.rectangle([0, 0, CANVAS, CANVAS],
                outline=COLOURS["vignette"] + (40,), width=70)
    layer = layer.filter(ImageFilter.GaussianBlur(70))
    img.alpha_composite(layer)


def render():
    """Build the full picture at supersampled resolution, downscale."""
    img = Image.new("RGBA", (CANVAS, CANVAS), COLOURS["bg_top"] + (255,))
    paint_background(img)
    paint_floor_shadow(img)
    paint_box(img)
    paint_tail(img)
    paint_kitten(img)
    paint_yarn(img)
    paint_vignette(img)
    img = img.convert("RGB")
    return img.resize((FINAL, FINAL), Image.LANCZOS)


# -------------------------------------------------------------------- output
def pick_output_dir():
    """Choose where entry.png goes. The source tree may be mounted
    read-only, so the script NEVER writes next to itself.

    Order: MAKEFUN_OUTPUT_DIR when set, then /output when it exists,
    then a fresh temporary directory as a last resort.
    """
    env_dir = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if env_dir:
        try:
            os.makedirs(env_dir, exist_ok=True)
        except OSError:
            pass
        if os.path.isdir(env_dir) and os.access(env_dir, os.W_OK):
            return env_dir
    if os.path.isdir("/output") and os.access("/output", os.W_OK):
        return "/output"
    return tempfile.mkdtemp(prefix="cat-showdown-")


def require_writable_dir(path):
    """Fail fast with a clear message if the output directory cannot
    take the entry file - better than rendering for seconds and then
    crashing on the write. Also refuses the script's own directory
    outright, since the grader mounts it read-only."""
    here = os.path.dirname(os.path.abspath(__file__))
    if os.path.abspath(path) == here:
        raise RuntimeError(
            "refusing to write into the script's own directory")
    if not os.path.isdir(path):
        raise RuntimeError(f"output directory does not exist: {path}")
    if not os.access(path, os.W_OK):
        raise RuntimeError(f"output directory is not writable: {path}")


def check_entry(path):
    """Gate checks: PNG or JPEG, exactly 1024x1024, at most 1 MiB,
    and visibly not a blank or solid-colour image."""
    with open(path, "rb") as f:
        data = f.read()
    is_png = data[:8] == b"\x89PNG\r\n\x1a\n"
    is_jpg = data[:2] == b"\xff\xd8"
    assert is_png or is_jpg, "not a PNG or JPEG file"
    assert len(data) <= BYTE_LIMIT, (
        f"entry file is {len(data)} bytes, over the 1 MiB gate")
    with Image.open(path) as im:
        assert im.format in ("PNG", "JPEG"), f"format is {im.format}"
        assert im.size == (FINAL, FINAL), (
            f"size is {im.size}, not 1024x1024")
        # Not-blank check: a real picture has colour variety.
        small = im.convert("RGB").resize((64, 64))
        colours = small.getcolors(maxcolors=64 * 64)
        assert colours is not None and len(colours) > 50, (
            "image looks blank or solid-colour")
    return hashlib.sha256(data).hexdigest(), len(data)


def write_entry(img, path):
    """Save as PNG; if it ever breached the 1 MiB gate, fall back to
    JPEG (the gate accepts PNG or JPEG) at quality 90 and verify that
    instead - the returned path is the verified one. The bytes are
    hashed in memory first, then re-read from disk after the write so
    a truncated or failed write is caught here, not by the grader."""
    import io
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    png_bytes = buf.getvalue()
    expected = hashlib.sha256(png_bytes).hexdigest()
    if len(png_bytes) > BYTE_LIMIT:
        jpg = path.rsplit(".", 1)[0] + ".jpg"
        img.save(jpg, format="JPEG", quality=90, optimize=True)
        path = jpg
    else:
        with open(path, "wb") as f:
            f.write(png_bytes)
        with open(path, "rb") as f:
            on_disk = hashlib.sha256(f.read()).hexdigest()
        assert on_disk == expected, (
            f"write-verify failed: on-disk sha256 {on_disk} != {expected}")
    return path


def main():
    img = render()
    assert img.size == (FINAL, FINAL), f"rendered {img.size}, not 1024x1024"
    out_dir = pick_output_dir()
    require_writable_dir(out_dir)
    target = os.path.join(out_dir, "entry.png")
    saved = write_entry(img, target)
    digest, nbytes = check_entry(saved)
    print(f"wrote {saved} ({nbytes} bytes, sha256 {digest})")
    print(f"OK entry.png {FINAL}x{FINAL} sha256={digest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
