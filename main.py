#!/usr/bin/env python3
"""Draw the Cutest Puppy.

A single cute puppy portrait, drawn entirely with code: a small software
rasterizer (scanline fills, rotated ellipses, stroked paths) plus a
hand-rolled PNG encoder. Standard library only.

Writes exactly one file: /output/entry.png (800x800 PNG).
Deterministic: no randomness, no time, no network, no external files.
"""

import math
import os
import struct
import zlib

OUT_PATH = "/output/entry.png"
W, H = 800, 800            # final image size in pixels
SS = 2                     # supersample factor (smooth edges)
IW, IH = W * SS, H * SS    # internal raster size

# ---------------------------------------------------------------- palette
BG_TOP = (255, 246, 232)
BG_BOTTOM = (255, 224, 192)
GLOW_1 = (255, 244, 224)
GLOW_2 = (255, 248, 232)
GLOW_3 = (255, 252, 242)
SHADOW = (196, 141, 82)

FUR = (243, 207, 156)          # golden-cream head fur
FUR_DARK = (232, 185, 111)     # head tuft / shading
FACE = (251, 235, 210)         # light face patch
MUZZLE = (253, 246, 231)
EAR = (169, 113, 63)           # caramel floppy ears
EAR_INNER = (192, 138, 82)
BODY = (246, 217, 168)
BELLY = (253, 243, 223)
PAW_BACK = (239, 192, 122)
PAW_FRONT = (251, 239, 216)
TOE = (217, 185, 138)
EYE = (46, 33, 24)
NOSE = (51, 38, 28)
NOSE_SHINE = (163, 160, 156)
MOUTH = (138, 98, 66)
TONGUE = (242, 139, 155)
TONGUE_LINE = (214, 105, 122)
BLUSH = (248, 188, 183)
FRECKLE = (206, 164, 120)
BROW = (185, 138, 85)
LID = (200, 155, 98)
BOW = (232, 93, 82)
BOW_KNOT = (201, 58, 52)
COLLAR = (217, 79, 69)
TAG = (242, 193, 78)
TAIL = (192, 138, 82)
STEM = (123, 174, 90)
PETAL = (255, 255, 255)
DAISY_CENTER = (242, 193, 78)
HEART = (242, 160, 174)
PAWPRINT = (239, 203, 158)
DOT_PINK = (247, 183, 196)
DOT_BLUE = (178, 214, 235)
DOT_MINT = (186, 226, 190)

# ---------------------------------------------------------------- canvas
buf = [bytearray(IW * 3) for _ in range(IH)]


def vgrad(top, bottom):
    """Fill the canvas with a vertical gradient."""
    for y in range(IH):
        t = y / (IH - 1)
        c = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        buf[y][:] = bytes(c) * IW


def blend(fg, bg, a):
    """Pre-blend a foreground colour over a background colour."""
    return tuple(int(round(fg[i] * a + bg[i] * (1.0 - a))) for i in range(3))


def ellipse_i(cx, cy, rx, ry, color, rot=0.0):
    """Filled ellipse in internal pixels; rot is degrees, clockwise on screen."""
    th = math.radians(rot)
    c, s = math.cos(th), math.sin(th)
    a = c * c / (rx * rx) + s * s / (ry * ry)
    b0 = 2.0 * (c * s / (rx * rx) - s * c / (ry * ry))
    d = s * s / (rx * rx) + c * c / (ry * ry)
    half_h = math.hypot(rx * s, ry * c)
    y0 = max(0, int(cy - half_h - 1))
    y1 = min(IH, int(cy + half_h + 2))
    fill = bytes(color)
    for y in range(y0, y1):
        dy = y - cy + 0.5
        b = b0 * dy
        cc = d * dy * dy - 1.0
        disc = b * b - 4.0 * a * cc
        if disc <= 0.0:
            continue
        sq = math.sqrt(disc)
        xa = max(0, int(math.floor((-b - sq) / (2.0 * a) + cx)))
        xb = min(IW, int(math.ceil((-b + sq) / (2.0 * a) + cx)))
        if xb > xa:
            row = buf[y]
            row[xa * 3:xb * 3] = fill * (xb - xa)


def el(x, y, rx, ry, color, rot=0.0):
    """Filled ellipse in design (800x800) coordinates."""
    ellipse_i(x * SS, y * SS, rx * SS, ry * SS, color, rot)


def circle(x, y, r, color):
    el(x, y, r, r, color)


def polygon(pts, color):
    """Filled polygon in design coordinates (scanline fill)."""
    pts = [(x * SS, y * SS) for x, y in pts]
    ys = [p[1] for p in pts]
    y0 = max(0, int(min(ys)))
    y1 = min(IH, int(max(ys)) + 1)
    n = len(pts)
    fill = bytes(color)
    for y in range(y0, y1):
        yc = y + 0.5
        xs = []
        for i in range(n):
            x1, y1p = pts[i]
            x2, y2p = pts[(i + 1) % n]
            if (y1p <= yc < y2p) or (y2p <= yc < y1p):
                t = (yc - y1p) / (y2p - y1p)
                xs.append(x1 + t * (x2 - x1))
        xs.sort()
        row = buf[y]
        for i in range(0, len(xs) - 1, 2):
            xa = max(0, int(math.floor(xs[i])))
            xb = min(IW, int(math.ceil(xs[i + 1])))
            if xb > xa:
                row[xa * 3:xb * 3] = fill * (xb - xa)


def stroke(points, width, color):
    """Thick polyline in design coordinates (round caps and joins)."""
    pts = [(x * SS, y * SS) for x, y in points]
    r = width * SS / 2.0
    for i in range(len(pts) - 1):
        x1, y1 = pts[i]
        x2, y2 = pts[i + 1]
        dist = math.hypot(x2 - x1, y2 - y1)
        steps = max(1, int(dist / SS))
        for k in range(steps + 1):
            t = k / steps
            ellipse_i(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, r, r, color)


def arc_points(cx, cy, rx, ry, a0, a1, n=40):
    """Points along an ellipse arc, angles in degrees."""
    return [(cx + rx * math.cos(math.radians(a)),
             cy + ry * math.sin(math.radians(a)))
            for a in [a0 + (a1 - a0) * i / n for i in range(n + 1)]]


def heart(cx, cy, s, color):
    """Small heart centred at (cx, cy), size s."""
    circle(cx - s * 0.45, cy - s * 0.25, s * 0.5, color)
    circle(cx + s * 0.45, cy - s * 0.25, s * 0.5, color)
    polygon([(cx - s * 0.95, cy - s * 0.05),
             (cx + s * 0.95, cy - s * 0.05),
             (cx, cy + s)], color)


def pawprint(cx, cy, s, color):
    """Small paw print centred at (cx, cy), size s."""
    el(cx, cy + s * 0.25, s * 0.75, s * 0.55, color)
    circle(cx - s * 0.65, cy - s * 0.45, s * 0.28, color)
    circle(cx, cy - s * 0.62, s * 0.28, color)
    circle(cx + s * 0.65, cy - s * 0.45, s * 0.28, color)


# ---------------------------------------------------------------- scene
def draw():
    # Background: warm gradient + soft glow behind the puppy.
    vgrad(BG_TOP, BG_BOTTOM)
    el(400, 360, 345, 345, GLOW_1)
    el(400, 360, 305, 305, GLOW_2)
    el(400, 360, 262, 262, GLOW_3)

    # Quiet background confetti: dots, hearts and paw prints.
    for (x, y, r, c) in [(105, 128, 6, DOT_PINK), (688, 96, 5, DOT_BLUE),
                         (724, 250, 6, DOT_MINT), (84, 420, 5, DOT_BLUE),
                         (716, 470, 5, DOT_PINK), (128, 596, 6, DOT_MINT),
                         (668, 640, 5, DOT_BLUE), (96, 210, 4, DOT_MINT)]:
        circle(x, y, r, c)
    heart(112, 152, 13, HEART)
    heart(700, 130, 11, HEART)
    heart(694, 668, 12, HEART)
    pawprint(92, 648, 15, PAWPRINT)
    pawprint(700, 420, 14, PAWPRINT)

    # Soft ground shadow.
    el(400, 742, 255, 30, blend(SHADOW, (255, 229, 200), 0.88))
    el(400, 744, 215, 22, blend(SHADOW, (255, 229, 200), 0.82))

    # Tail curling out behind the body, cream tip.
    stroke([(582, 706), (640, 694), (674, 652), (662, 608)], 34, TAIL)
    circle(658, 602, 21, PAW_FRONT)

    # Sitting body and light belly patch.
    el(400, 630, 205, 145, BODY)
    el(400, 668, 128, 92, BELLY)

    # Back paws peeking out at the sides, with toe lines.
    for cx in (268, 532):
        el(cx, 738, 58, 30, PAW_BACK)
        for dx in (-18, 18):
            stroke([(cx + dx, 726), (cx + dx, 752)], 3, TOE)

    # Daisy stem (behind the front paws; the flower head comes later).
    stroke([(400, 700), (400, 654)], 6, STEM)
    el(388, 678, 12, 6, STEM, rot=-30)
    el(412, 686, 12, 6, STEM, rot=30)

    # Floppy caramel ears, hanging beside the head (head drawn over them).
    el(208, 335, 60, 128, EAR, rot=24)
    el(212, 342, 36, 95, EAR_INNER, rot=24)
    el(592, 335, 60, 128, EAR, rot=-24)
    el(588, 342, 36, 95, EAR_INNER, rot=-24)

    # Big round head, light face patch, little hair tuft.
    el(400, 330, 215, 195, FUR)
    el(400, 352, 165, 148, FACE)
    el(384, 142, 12, 26, FUR_DARK, rot=-20)
    el(404, 134, 12, 28, FUR_DARK, rot=0)
    el(424, 142, 12, 26, FUR_DARK, rot=20)

    # Red bow on the right ear.
    polygon([(560, 210), (510, 180), (510, 240)], BOW)
    polygon([(560, 210), (610, 180), (610, 240)], BOW)
    circle(560, 210, 15, BOW_KNOT)
    circle(555, 205, 4, (255, 255, 255))

    # Big glossy eyes with highlights, lids and brows.
    for cx in (322, 478):
        circle(cx, 312, 33, EYE)
        circle(cx - 11, 300, 10, (255, 255, 255))
        circle(cx + 12, 324, 5, (255, 255, 255))
        stroke(arc_points(cx, 306, 37, 37, 195, 345, 24), 5, LID)
    stroke([(300, 258), (322, 249), (344, 258)], 6, BROW)
    stroke([(456, 258), (478, 249), (500, 258)], 6, BROW)

    # Muzzle, nose, tongue, mouth, blush and freckles.
    el(400, 402, 95, 62, MUZZLE)
    el(400, 372, 32, 22, NOSE)
    el(388, 364, 9, 6, NOSE_SHINE)
    el(400, 448, 24, 30, TONGUE)
    stroke([(400, 424), (400, 452)], 4, TONGUE_LINE)
    stroke([(400, 402), (382, 420), (362, 424)], 5, MOUTH)
    stroke([(400, 402), (418, 420), (438, 424)], 5, MOUTH)
    el(272, 392, 36, 20, BLUSH)
    el(528, 392, 36, 20, BLUSH)
    for (x, y) in [(255, 385), (268, 398), (282, 388)]:
        circle(x, y, 3.5, FRECKLE)
        circle(800 - x, y, 3.5, FRECKLE)

    # Red collar and gold heart tag.
    stroke(arc_points(400, 520, 150, 55, 15, 165, 48), 24, COLLAR)
    heart(400, 592, 13, TAG)
    circle(400, 588, 3, (255, 255, 255))

    # Front paws with toe lines.
    for cx in (328, 472):
        el(cx, 712, 56, 36, PAW_FRONT)
        for dx in (-18, 18):
            stroke([(cx + dx, 700), (cx + dx, 726)], 3, TOE)

    # Daisy held between the front paws.
    for a in range(0, 360, 60):
        rad = math.radians(a)
        px = 400 + 20 * math.cos(rad)
        py = 632 + 20 * math.sin(rad)
        el(px, py, 13, 22, PETAL, rot=a + 90)
    circle(400, 632, 13, DAISY_CENTER)
    circle(396, 628, 2.5, (201, 138, 40))
    circle(405, 636, 2.5, (201, 138, 40))


# ---------------------------------------------------------------- PNG out
def downsample():
    """Average each 2x2 internal block into one output pixel."""
    rows = []
    for y in range(H):
        r0 = buf[2 * y]
        r1 = buf[2 * y + 1]
        row = bytearray(W * 3)
        for x in range(W):
            i = 6 * x
            row[3 * x] = (r0[i] + r0[i + 3] + r1[i] + r1[i + 3]) // 4
            row[3 * x + 1] = (r0[i + 1] + r0[i + 4] + r1[i + 1] + r1[i + 4]) // 4
            row[3 * x + 2] = (r0[i + 2] + r0[i + 5] + r1[i + 2] + r1[i + 5]) // 4
        rows.append(row)
    return rows


def write_png(path, rows):
    raw = b"".join(b"\x00" + bytes(r) for r in rows)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    draw()
    rows = downsample()
    size = write_png(OUT_PATH, rows)
    print("wrote %s (%dx%d, %d bytes)" % (OUT_PATH, W, H, size))


if __name__ == "__main__":
    main()
