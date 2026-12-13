#!/usr/bin/env python3
"""One Image: The Cat Is Innocent.

A prim orange tabby sits upright, eyes serenely closed, paws neatly
together -- with its head still inside a glass fishbowl full of water.
The goldfish, at eye level inside the bowl, stares straight at the
viewer. One incriminating clue, readable at thumbnail size.

Pure standard library. Deterministic flat-shape rasterizer with 2x
supersampling; writes $MAKEFUN_OUTPUT_DIR/entry.png (default
/output/entry.png), 1024x1024.
"""
import math
import os
import struct
import zlib

S = 2            # supersample factor
W = H = 1024     # final size
CW, CH = W * S, H * S
buf = bytearray(CW * CH * 3)


def _blend_row(y, x0, x1, col, alpha):
    """Alpha-blend colour col over buf row y, x in [x0, x1)."""
    if x1 <= x0 or y < 0 or y >= CH:
        return
    x0 = max(0, x0)
    x1 = min(CW, x1)
    ia = 255 - alpha
    r, g, b = col
    base = y * CW * 3
    for x in range(x0, x1):
        i = base + x * 3
        buf[i] = (r * alpha + buf[i] * ia) // 255
        buf[i + 1] = (g * alpha + buf[i + 1] * ia) // 255
        buf[i + 2] = (b * alpha + buf[i + 2] * ia) // 255


def _fill_row(y, x0, x1, col):
    if x1 <= x0 or y < 0 or y >= CH:
        return
    x0 = max(0, x0)
    x1 = min(CW, x1)
    i = (y * CW + x0) * 3
    buf[i:i + (x1 - x0) * 3] = bytes(col) * (x1 - x0)


def ellipse(cx, cy, rx, ry, col, alpha=255, y_lo=None, y_hi=None):
    cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
    top = int(cy - ry)
    bot = int(cy + ry)
    if y_lo is not None:
        top = max(top, int(y_lo * S))
    if y_hi is not None:
        bot = min(bot, int(y_hi * S))
    for y in range(top, bot + 1):
        t = (y - cy) / ry
        if abs(t) >= 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        if alpha == 255:
            _fill_row(y, int(cx - dx), int(cx + dx), col)
        else:
            _blend_row(y, int(cx - dx), int(cx + dx), col, alpha)


def ring(cx, cy, rx, ry, thick, col, alpha=255, a0=0.0, a1=360.0):
    """Ellipse outline (optionally an arc, degrees, 0=east, cw)."""
    steps = max(64, int((a1 - a0) * 2))
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        x = cx + rx * math.cos(a)
        y = cy + ry * math.sin(a)
        ellipse(x, y, thick / 2, thick / 2, col, alpha)


def polygon(pts, col, alpha=255):
    pts = [(x * S, y * S) for x, y in pts]
    ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            if alpha == 255:
                _fill_row(y, int(xs[i]), int(xs[i + 1]), col)
            else:
                _blend_row(y, int(xs[i]), int(xs[i + 1]), col, alpha)


def line(x1, y1, x2, y2, thick, col, alpha=255):
    dist = math.hypot(x2 - x1, y2 - y1)
    steps = max(2, int(dist * 2))
    for i in range(steps + 1):
        t = i / steps
        ellipse(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t,
                thick / 2, thick / 2, col, alpha)


def arc_line(cx, cy, rx, ry, a0, a1, thick, col, alpha=255):
    ring(cx, cy, rx, ry, thick, col, alpha, a0, a1)


# palette
TEAL_T = (16, 66, 78)
TEAL_B = (8, 38, 46)
CREAM = (246, 231, 199)
CORAL = (232, 106, 90)
CORAL_D = (198, 79, 66)
ORANGE = (238, 140, 52)
ORANGE_D = (199, 102, 30)
ORANGE_L = (250, 175, 96)
CREAM_CAT = (253, 238, 214)
PINK = (244, 138, 150)
DARK = (52, 36, 28)
WATER = (110, 200, 225)
GLASS = (205, 240, 248)
FISH = (255, 84, 52)
FISH_D = (214, 54, 34)
WHITE = (255, 252, 245)


def background():
    for y in range(CH):
        t = y / CH
        col = tuple(int(TEAL_T[i] + (TEAL_B[i] - TEAL_T[i]) * t)
                    for i in range(3))
        _fill_row(y, 0, CW, col)
    # cream spotlight disc behind the cat
    ellipse(512, 470, 405, 405, CREAM)
    ellipse(512, 470, 405, 405, (240, 220, 180), alpha=60)
    # floor band + coral rug
    polygon([(0, 852), (1024, 852), (1024, 1024), (0, 1024)], (10, 48, 56))
    ellipse(512, 905, 400, 82, CORAL)
    ellipse(512, 905, 330, 62, CORAL_D)
    ellipse(512, 905, 255, 44, CORAL)


def tail():
    # tail curls primly around the right side, tip cream
    pts = [(668, 838), (762, 856), (806, 812), (792, 756), (736, 724)]
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        line(x1, y1, x2, y2, 52, ORANGE)
    for x, y in [(782, 830), (800, 782), (772, 740)]:
        line(x - 16, y - 20, x + 14, y + 18, 13, ORANGE_D)
    ellipse(736, 724, 30, 30, CREAM_CAT)


def cat_body():
    # haunches + pear body
    ellipse(352, 792, 108, 128, ORANGE)
    ellipse(672, 792, 108, 128, ORANGE)
    ellipse(512, 705, 205, 238, ORANGE)
    ellipse(512, 748, 122, 168, CREAM_CAT)
    # body stripes
    for x, y, a in [(348, 640, -1), (340, 712, -1), (676, 640, 1),
                    (684, 712, 1)]:
        line(x, y, x + 44 * a, y + 16, 15, ORANGE_D)
    # front legs, paws neatly together
    ellipse(462, 806, 44, 112, ORANGE)
    ellipse(562, 806, 44, 112, ORANGE)
    ellipse(462, 908, 52, 30, CREAM_CAT)
    ellipse(562, 908, 52, 30, CREAM_CAT)
    for x in (446, 478, 546, 578):
        line(x, 892, x, 916, 6, ORANGE_D)


def cat_head():
    # ears
    polygon([(378, 330), (392, 196), (486, 268)], ORANGE)
    polygon([(646, 330), (632, 196), (538, 268)], ORANGE)
    polygon([(402, 300), (410, 232), (462, 272)], PINK)
    polygon([(622, 300), (614, 232), (562, 272)], PINK)
    # head
    ellipse(512, 405, 176, 154, ORANGE)
    ellipse(512, 478, 104, 72, CREAM_CAT)
    # forehead stripes
    for x in (468, 512, 556):
        line(x, 262, x, 312, 14, ORANGE_D)
    for x, a in [(356, -1), (668, 1)]:
        line(x, 420, x + 40 * a, 436, 13, ORANGE_D)
    # serenely closed eyes: calm downward arcs
    arc_line(440, 392, 42, 30, 15, 165, 11, DARK)
    arc_line(584, 392, 42, 30, 15, 165, 11, DARK)
    # nose + tiny prim mouth
    polygon([(494, 452), (530, 452), (512, 472)], PINK)
    arc_line(494, 474, 19, 14, 0, 160, 7, DARK)
    arc_line(530, 474, 19, 14, 20, 180, 7, DARK)
    # whiskers, drooping wet
    for (x1, y1, x2, y2) in [(428, 462, 318, 448), (428, 482, 324, 492),
                              (596, 462, 706, 448), (596, 482, 700, 492)]:
        line(x1, y1, x2, y2, 5, WHITE)


def goldfish():
    # inside the bowl, at eye level, staring at the viewer
    polygon([(720, 372), (782, 322), (774, 372), (782, 424)], FISH_D)
    ellipse(666, 372, 72, 52, FISH)
    polygon([(642, 330), (678, 296), (694, 334)], FISH_D)   # top fin
    polygon([(650, 404), (618, 438), (678, 424)], FISH_D)   # side fin
    arc_line(694, 372, 34, 44, 100, 260, 7, FISH_D)         # gill
    # big eye, pupil dead-centre: it saw everything
    ellipse(634, 360, 21, 21, WHITE)
    ellipse(634, 360, 10, 10, DARK)
    ellipse(628, 353, 4, 4, WHITE)
    # small round shocked mouth
    ring(604, 386, 9, 11, 6, FISH_D)


def fishbowl():
    # water: translucent fill below the waterline, over the head
    ellipse(512, 408, 296, 282, WATER, alpha=56, y_lo=252)
    # waterline surface
    ellipse(512, 252, 268, 34, WATER, alpha=95)
    ring(512, 252, 268, 34, 6, GLASS, alpha=200)
    goldfish()
    # bubbles rising past the cat's ear
    for x, y, r in [(330, 470, 13), (312, 402, 9), (338, 338, 7),
                    (700, 268, 8), (664, 300, 6)]:
        ring(x, y, r, r, 4, WHITE, alpha=210)
    # glass outline + rim
    ring(512, 408, 296, 282, 10, GLASS, alpha=235)
    ellipse(512, 188, 208, 40, GLASS, alpha=55)
    ring(512, 188, 208, 40, 11, GLASS, alpha=245)
    # highlight sweep on the left glass
    arc_line(512, 408, 262, 248, 128, 196, 17, WHITE, alpha=150)
    arc_line(512, 408, 262, 248, 205, 228, 11, WHITE, alpha=110)
    # drips escaping under the bowl + puddle on the rug
    for x, y in [(300, 640), (724, 640), (512, 706)]:
        ellipse(x, y, 9, 15, WATER, alpha=220)
        ellipse(x, y + 44, 6, 10, WATER, alpha=190)
    ellipse(512, 952, 150, 20, WATER, alpha=150)
    ellipse(360, 930, 62, 12, WATER, alpha=130)
    ellipse(668, 934, 74, 13, WATER, alpha=130)


def downsample():
    out = bytearray(W * H * 3)
    stride = CW * 3
    for y in range(H):
        r0 = (2 * y) * stride
        r1 = r0 + stride
        o = y * W * 3
        for x in range(W):
            i0 = r0 + x * 6
            i1 = r1 + x * 6
            j = o + x * 3
            out[j] = (buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) >> 2
            out[j + 1] = (buf[i0 + 1] + buf[i0 + 4] +
                          buf[i1 + 1] + buf[i1 + 4]) >> 2
            out[j + 2] = (buf[i0 + 2] + buf[i0 + 5] +
                          buf[i1 + 2] + buf[i1 + 5]) >> 2
    return out


def write_png(path, pixels):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += pixels[y * W * 3:(y + 1) * W * 3]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


def main():
    background()
    tail()
    cat_body()
    cat_head()
    fishbowl()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"), downsample())


if __name__ == "__main__":
    main()
