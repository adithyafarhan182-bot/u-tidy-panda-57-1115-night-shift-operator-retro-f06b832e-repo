#!/usr/bin/env python3
"""Night Shift Operator - retro-futuristic mission patch.

Draws one 1024x1024 high-contrast mission patch for an autonomous
night-shift AI operator and writes it to /output/entry.png.
Everything is vector-drawn with Pillow at 4x supersampling, including
a hand-defined geometric stroke typeface, so the program needs no
font files and renders identically anywhere.
"""
import math
import os

from PIL import Image, ImageDraw

S = 4                      # supersampling factor
W = 1024                   # final size
CX = CY = W / 2

NAVY = (8, 13, 36)         # page ground
BAND = (13, 22, 58)        # lettering band
FIELD = (17, 30, 76)       # inner field
RAY_A = (20, 36, 92)
RAY_B = (26, 46, 112)
CREAM = (246, 233, 205)
ORANGE = (255, 116, 36)
AMBER = (255, 190, 56)
TEAL = (46, 196, 182)
INK = (10, 16, 44)         # visor / dark detail


def P(x, y):
    return (x * S, y * S)


def circle(d, cx, cy, r, **kw):
    d.ellipse([P(cx - r, cy - r), P(cx + r, cy + r)], **kw)


def ring(d, cx, cy, r, width, fill):
    d.ellipse([P(cx - r, cy - r), P(cx + r, cy + r)],
              outline=fill, width=int(width * S))


def rrect(d, x0, y0, x1, y1, rad, **kw):
    d.rounded_rectangle([P(x0, y0), P(x1, y1)], radius=rad * S, **kw)


def line(d, pts, fill, width, joint="curve"):
    d.line([P(x, y) for x, y in pts], fill=fill,
           width=max(1, int(width * S)), joint=joint)


def poly(d, pts, **kw):
    d.polygon([P(x, y) for x, y in pts], **kw)


def sparkle(d, cx, cy, r, fill):
    """Four-point star, the classic screen-print sparkle."""
    k = r * 0.22
    poly(d, [(cx, cy - r), (cx + k, cy - k), (cx + r, cy),
             (cx + k, cy + k), (cx, cy + r), (cx - k, cy + k),
             (cx - r, cy), (cx - k, cy - k)], fill=fill)


def star5(d, cx, cy, r, fill, rot=-90):
    pts = []
    for i in range(10):
        rad = r if i % 2 == 0 else r * 0.45
        a = math.radians(rot + i * 36)
        pts.append((cx + rad * math.cos(a), cy + rad * math.sin(a)))
    poly(d, pts, fill=fill)


# --- geometric stroke typeface: glyphs on a 4 x 6 grid, y up -----------
GLYPHS = {
    "A": [[(0, 0), (2, 6), (4, 0)], [(0.85, 2.1), (3.15, 2.1)]],
    "E": [[(4, 6), (0, 6), (0, 0), (4, 0)], [(0, 3), (3, 3)]],
    "F": [[(4, 6), (0, 6), (0, 0)], [(0, 3), (3, 3)]],
    "G": [[(4, 4.9), (2.9, 6), (1.1, 6), (0, 4.9), (0, 1.1),
           (1.1, 0), (3, 0), (4, 1), (4, 2.5), (2.4, 2.5)]],
    "H": [[(0, 0), (0, 6)], [(4, 0), (4, 6)], [(0, 3), (4, 3)]],
    "I": [[(2, 0), (2, 6)], [(0.7, 6), (3.3, 6)], [(0.7, 0), (3.3, 0)]],
    "N": [[(0, 0), (0, 6), (4, 0), (4, 6)]],
    "O": [[(1.1, 0), (2.9, 0), (4, 1.1), (4, 4.9), (2.9, 6),
           (1.1, 6), (0, 4.9), (0, 1.1), (1.1, 0)]],
    "P": [[(0, 0), (0, 6), (2.9, 6), (4, 4.9), (4, 3.9),
           (2.9, 3), (0, 3)]],
    "R": [[(0, 0), (0, 6), (2.9, 6), (4, 4.9), (4, 3.9),
           (2.9, 3), (0, 3)], [(2.1, 3), (4, 0)]],
    "S": [[(4, 5.1), (3, 6), (1, 6), (0, 5), (0, 3.9), (1, 3),
           (3, 3), (4, 2.1), (4, 1), (3, 0), (1, 0), (0, 0.9)]],
    "T": [[(0, 6), (4, 6)], [(2, 6), (2, 0)]],
    "2": [[(0, 4.9), (1, 6), (3, 6), (4, 4.9), (4, 3.5),
           (0, 0), (4, 0)]],
    "4": [[(2.8, 0), (2.8, 6), (0, 1.7), (4, 1.7)]],
    "7": [[(0, 6), (4, 6), (1.7, 0)]],
    "/": [[(3.7, -0.4), (0.3, 6.4)]],
    " ": [],
}


def arc_text(d, text, radius, center_deg, height, fill, flip=False):
    """Lettering along a circular arc, centred on center_deg.

    flip=False: top arc, letters upright, reading left to right.
    flip=True:  bottom arc, letters rotated so they read left to right.
    """
    unit = height / 6.0
    advance = 5.6 * unit                       # glyph 4 wide + tracking
    step = math.degrees(advance / radius)
    total = step * (len(text) - 1)
    stroke = height * 0.17
    for i, ch in enumerate(text):
        if flip:
            ang = center_deg + total / 2 - i * step
        else:
            ang = center_deg - total / 2 + i * step
        a = math.radians(ang)
        # local frame: u = reading direction, v = letter-up direction
        if flip:
            ux, uy = math.sin(a), -math.cos(a)
            vx, vy = -math.cos(a), -math.sin(a)
        else:
            ux, uy = -math.sin(a), math.cos(a)
            vx, vy = math.cos(a), math.sin(a)
        # NOTE: angles measured from +x axis, y down on screen; the
        # caller passes -90 for the top and +90 for the bottom.
        gx = CX + radius * math.cos(a)
        gy = CY + radius * math.sin(a)
        for seg in GLYPHS[ch]:
            pts = []
            for lx, ly in seg:
                ox = (lx - 2) * unit
                oy = (ly - 3) * unit
                pts.append((gx + ox * ux + oy * vx,
                            gy + ox * uy + oy * vy))
            line(d, pts, fill, stroke)
            for px, py in (pts[0], pts[-1]):   # round caps
                circle(d, px, py, stroke / 2, fill=fill)


def draw_patch():
    img = Image.new("RGB", (W * S, W * S), NAVY)
    d = ImageDraw.Draw(img)

    # faint stars on the page ground, outside the patch
    for x, y, r in [(70, 120, 7), (950, 90, 8), (110, 905, 8),
                    (925, 930, 7), (60, 520, 6), (965, 500, 6)]:
        sparkle(d, x, y, r, (70, 88, 150))

    # --- patch body: cream rim, orange pinstripe, lettering band ---
    circle(d, CX, CY, 476, fill=CREAM)
    # stitch dashes around the rim
    for i in range(72):
        a = math.radians(i * 5)
        x0 = CX + 458 * math.cos(a)
        y0 = CY + 458 * math.sin(a)
        x1 = CX + 458 * math.cos(a + math.radians(2.2))
        y1 = CY + 458 * math.sin(a + math.radians(2.2))
        line(d, [(x0, y0), (x1, y1)], ORANGE, 5)
    circle(d, CX, CY, 444, fill=ORANGE)
    circle(d, CX, CY, 432, fill=BAND)
    ring(d, CX, CY, 344, 7, CREAM)

    # --- inner field with mid-century sunburst ---
    # The whole inner scene is drawn on its own layer and clipped to
    # the field circle, so nothing spills into the lettering band.
    field = Image.new("RGBA", (W * S, W * S), FIELD + (255,))
    fd = ImageDraw.Draw(field)
    for i in range(24):
        a0 = math.radians(i * 15 - 90)
        a1 = math.radians(i * 15 + 15 - 90)
        col = RAY_A if i % 2 == 0 else RAY_B
        poly(fd, [(CX, CY),
                  (CX + 360 * math.cos(a0), CY + 360 * math.sin(a0)),
                  (CX + 360 * math.cos(a1), CY + 360 * math.sin(a1))],
             fill=col)
    mask = Image.new("L", (W * S, W * S), 0)
    md = ImageDraw.Draw(mask)
    circle(md, CX, CY, 340, fill=255)
    d = fd

    # crescent moon, upper right: amber disc with a bite erased from
    # its alpha, so the sunburst shows through the bite
    moon = Image.new("RGBA", (W * S, W * S), (0, 0, 0, 0))
    mod = ImageDraw.Draw(moon)
    circle(mod, 692, 318, 74, fill=AMBER + (255,))
    alpha = moon.split()[3]
    ad = ImageDraw.Draw(alpha)
    circle(ad, 728, 290, 66, fill=0)
    moon.putalpha(alpha)
    field.alpha_composite(moon)
    d = ImageDraw.Draw(field)
    # symmetric sparkles
    sparkle(d, 268, 330, 30, CREAM)
    sparkle(d, 724, 640, 22, AMBER)
    star5(d, 252, 492, 20, TEAL)
    star5(d, 772, 492, 20, TEAL)

    # --- orbit ring behind the head (drawn first, head covers middle) ---
    orbit = Image.new("RGBA", (W * S, W * S), (0, 0, 0, 0))
    od = ImageDraw.Draw(orbit)
    od.ellipse([P(CX - 318, CY - 118), P(CX + 318, CY + 118)],
               outline=TEAL + (255,), width=int(13 * S))
    orbit = orbit.rotate(16, resample=Image.BICUBIC,
                         center=(CX * S, CY * S))
    field.alpha_composite(orbit)
    d = ImageDraw.Draw(field)

    # --- operator bust: shoulders, collar, neck ---
    poly(d, [(352, 852), (392, 726), (632, 726), (672, 852)],
         fill=ORANGE)
    poly(d, [(452, 726), (512, 800), (572, 726), (540, 726),
             (512, 762), (484, 726)], fill=CREAM)
    star5(d, 512, 822, 17, CREAM)
    rrect(d, 478, 676, 546, 740, 12, fill=(196, 178, 140))

    # ear caps / headset
    circle(d, 338, 540, 44, fill=ORANGE)
    circle(d, 686, 540, 44, fill=ORANGE)
    circle(d, 338, 540, 20, fill=AMBER)
    circle(d, 686, 540, 20, fill=AMBER)

    # --- helmet head ---
    rrect(d, 352, 348, 672, 700, 118, fill=CREAM)
    # retro helmet stripe
    d.pieslice([P(352, 348), P(672, 700)], 180, 360, fill=ORANGE)
    rrect(d, 352, 470, 672, 700, 60, fill=CREAM)
    # visor face
    rrect(d, 396, 452, 628, 652, 84, fill=INK)
    # glowing eyes: calm, awake, on watch
    circle(d, 462, 540, 27, fill=AMBER)
    circle(d, 562, 540, 27, fill=AMBER)
    circle(d, 462, 540, 11, fill=CREAM)
    circle(d, 562, 540, 11, fill=CREAM)
    # speaker grille smile
    for i, gx in enumerate(range(472, 553, 20)):
        line(d, [(gx, 606), (gx, 626)], TEAL, 9)
    # cheek lights
    circle(d, 424, 600, 10, fill=ORANGE)
    circle(d, 600, 600, 10, fill=ORANGE)

    # antenna with star beacon
    line(d, [(512, 352), (512, 282)], CREAM, 14)
    star5(d, 512, 252, 40, AMBER)

    # satellite riding the orbit, front-left
    circle(d, 238, 640, 21, fill=CREAM)
    circle(d, 238, 640, 21, outline=TEAL, width=int(6 * S))
    circle(d, 238, 640, 8, fill=ORANGE)

    # clip the inner scene to the field circle, then letter the band
    img.paste(field.convert("RGB"), (0, 0), mask)
    d = ImageDraw.Draw(img)
    ring(d, CX, CY, 344, 7, CREAM)

    # --- lettering band ---
    arc_text(d, "NIGHT SHIFT", 390, -90, 62, CREAM)
    arc_text(d, "OPERATOR 24/7", 390, 90, 62, CREAM, flip=True)
    # diamond separators at the sides of the band
    for sx in (CX - 390, CX + 390):
        poly(d, [(sx, CY - 20), (sx + 15, CY), (sx, CY + 20),
                 (sx - 15, CY)], fill=ORANGE)

    return img.resize((W, W), Image.LANCZOS)


def main():
    img = draw_patch()
    try:
        os.makedirs("/output", exist_ok=True)
        out = "/output/entry.png"
        img.save(out, "PNG", optimize=True)
    except OSError:
        os.makedirs("output", exist_ok=True)
        out = os.path.join("output", "entry.png")
        img.save(out, "PNG", optimize=True)
    print("wrote", out, img.size)


if __name__ == "__main__":
    main()

