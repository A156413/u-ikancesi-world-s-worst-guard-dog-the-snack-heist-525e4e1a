#!/usr/bin/env python3
"""The Snack Heist Accomplice.

Draws one original, completely wordless comedy picture with nothing but the
Python standard library: a dopey, beaming guard dog (cap, collar, star tag)
proudly handing a cookie to a tiny raccoon that is raiding a cookie jar on a
kitchen counter, cheeks stuffed, sack overflowing.  Rendered at 2x and
box-downsampled for smooth edges, then encoded as a PNG by hand.
"""
import math
import os
import struct
import zlib

W = H = 1024
S = 2                      # supersampling factor
RW, RH = W * S, H * S
buf = bytearray(RW * RH * 3)

# palette
INK = (74, 44, 32)
WALL = (250, 227, 183)
WALL2 = (244, 210, 154)
TILE = (186, 222, 205)
TILE_LINE = (150, 196, 178)
FLOOR_A = (238, 205, 166)
FLOOR_B = (214, 172, 128)
WOOD = (166, 106, 62)
WOOD_D = (128, 76, 42)
CABINET = (64, 138, 140)
CABINET_D = (46, 108, 112)
NIGHT = (38, 52, 96)
MOON = (250, 236, 170)
GOLD = (238, 168, 74)      # dog coat
GOLD_D = (205, 128, 48)
CREAM = (255, 240, 210)
BROWN = (146, 90, 52)      # ears / cookie
COOKIE = (196, 128, 70)
CHIP = (92, 52, 30)
PINK = (244, 130, 150)
TONGUE = (240, 110, 130)
NAVY = (44, 62, 120)
NAVY_D = (32, 46, 92)
RED = (208, 64, 64)
STAR = (250, 200, 64)
GRAY = (142, 150, 162)     # raccoon
GRAY_D = (86, 92, 106)
GRAY_L = (214, 220, 228)
GLASS = (178, 222, 232)
GLASS_D = (120, 178, 198)
SACK = (170, 120, 76)
SACK_D = (132, 88, 50)
HEART = (238, 96, 120)
WHITE = (255, 252, 244)


def _set(x, y, c):
    if 0 <= x < RW and 0 <= y < RH:
        i = (y * RW + x) * 3
        buf[i:i + 3] = bytes(c)


def _span(y, x0, x1, c):
    if y < 0 or y >= RH:
        return
    x0 = max(0, x0)
    x1 = min(RW - 1, x1)
    if x1 < x0:
        return
    i = (y * RW + x0) * 3
    buf[i:i + (x1 - x0 + 1) * 3] = bytes(c) * (x1 - x0 + 1)


def rect(x0, y0, x1, y1, c):
    for y in range(int(y0 * S), int(y1 * S) + 1):
        _span(y, int(x0 * S), int(x1 * S), c)


def ellipse(cx, cy, rx, ry, c):
    cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
    for y in range(int(cy - ry), int(cy + ry) + 1):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        _span(y, int(cx - dx), int(cx + dx), c)


def circle(cx, cy, r, c):
    ellipse(cx, cy, r, r, c)


def polygon(pts, c):
    pts = [(x * S, y * S) for x, y in pts]
    ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        n = len(pts)
        for i in range(n):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _span(y, int(xs[i]), int(xs[i + 1]), c)


def capsule(x0, y0, x1, y1, width, c):
    """Thick round-ended line segment."""
    r = width / 2
    minx, maxx = min(x0, x1) - r, max(x0, x1) + r
    miny, maxy = min(y0, y1) - r, max(y0, y1) + r
    dx, dy = x1 - x0, y1 - y0
    L2 = dx * dx + dy * dy or 1
    for yy in range(int(miny * S), int(maxy * S) + 1):
        y = yy / S
        # narrow x range per row is unnecessary; rows are short enough
        for xx in range(int(minx * S), int(maxx * S) + 1):
            x = xx / S
            t = max(0.0, min(1.0, ((x - x0) * dx + (y - y0) * dy) / L2))
            px, py = x0 + t * dx, y0 + t * dy
            if (x - px) ** 2 + (y - py) ** 2 <= r * r:
                _set(xx, yy, c)


def polyline(pts, width, c):
    for a, b in zip(pts, pts[1:]):
        capsule(a[0], a[1], b[0], b[1], width, c)
    for x, y in pts:
        circle(x, y, width / 2, c)


def arc(cx, cy, r, a0, a1, width, c):
    steps = max(8, int(abs(a1 - a0) * r / 4))
    pts = [(cx + r * math.cos(a0 + (a1 - a0) * i / steps),
            cy + r * math.sin(a0 + (a1 - a0) * i / steps))
           for i in range(steps + 1)]
    polyline(pts, width, c)


def star(cx, cy, r, c):
    pts = []
    for i in range(10):
        ang = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.45
        pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
    polygon(pts, c)


def heart(cx, cy, r, c):
    circle(cx - r * 0.5, cy - r * 0.25, r * 0.55, c)
    circle(cx + r * 0.5, cy - r * 0.25, r * 0.55, c)
    polygon([(cx - r * 0.98, cy), (cx + r * 0.98, cy), (cx, cy + r * 1.25)], c)


def cookie(cx, cy, r):
    circle(cx, cy, r, INK)
    circle(cx, cy, r - 4, COOKIE)
    for dx, dy, cr in ((-0.4, -0.3, 0.16), (0.35, -0.45, 0.13),
                       (0.1, 0.15, 0.18), (-0.45, 0.4, 0.12),
                       (0.5, 0.35, 0.14), (-0.05, -0.65, 0.11)):
        circle(cx + dx * r, cy + dy * r, max(3, cr * r), CHIP)


def draw():
    # ---- kitchen -------------------------------------------------------
    rect(0, 0, W, H, WALL)
    rect(0, 0, W, 90, WALL2)
    # window with night sky (top right)
    rect(742, 56, 972, 306, WOOD_D)
    rect(758, 72, 956, 290, NIGHT)
    circle(886, 138, 38, MOON)
    circle(868, 126, 34, NIGHT)
    for sx, sy in ((800, 110), (830, 210), (790, 250), (925, 235), (905, 90)):
        star(sx, sy, 9, MOON)
    rect(850, 72, 864, 290, WOOD_D)
    rect(758, 174, 956, 188, WOOD_D)
    # hanging pans (top left, simple shapes)
    capsule(70, 60, 70, 120, 8, INK)
    circle(70, 165, 46, GRAY_D)
    circle(70, 165, 36, GRAY)
    capsule(185, 60, 185, 105, 8, INK)
    circle(185, 140, 36, CABINET_D)
    circle(185, 140, 27, CABINET)
    # backsplash tiles behind counter
    rect(400, 408, W, 592, TILE)
    for x in range(400, W + 1, 78):
        rect(x, 408, x + 4, 592, TILE_LINE)
    for y in range(408, 593, 62):
        rect(400, y, W, y + 4, TILE_LINE)
    # floor checkers
    for row in range(2):
        for col in range(8):
            c = FLOOR_A if (row + col) % 2 == 0 else FLOOR_B
            rect(col * 128, 892 + row * 66, col * 128 + 128, 892 + row * 66 + 66, c)
    rect(0, 884, W, 894, WOOD_D)

    # ---- counter -------------------------------------------------------
    rect(392, 592, W, 640, WOOD)               # top slab
    rect(392, 592, W, 604, (196, 140, 88))
    rect(420, 640, W, H, CABINET)              # cabinets
    for x0 in (452, 660, 868):
        rect(x0, 676, x0 + 172, 968, CABINET_D)
        rect(x0 + 12, 688, x0 + 160, 956, CABINET)
        circle(x0 + 86, 716, 11, STAR)
    rect(392, 632, W, 642, WOOD_D)

    # ---- cookie jar on the counter (lid off, leaning) ------------------
    ellipse(600, 592, 92, 16, WOOD_D)          # shadow
    rect(516, 396, 684, 590, INK)
    rect(524, 404, 676, 582, GLASS)
    ellipse(600, 582, 76, 14, GLASS)
    ellipse(600, 404, 84, 24, INK)
    ellipse(600, 404, 78, 20, GLASS_D)
    ellipse(600, 404, 64, 15, (120, 80, 48))   # dark opening full of cookies
    cookie(556, 392, 36)
    cookie(618, 382, 40)
    cookie(656, 408, 30)
    rect(524, 404, 542, 582, GLASS_D)          # glass shading
    for cx, cy, r in ((566, 478, 32), (634, 496, 36), (592, 540, 30), (648, 552, 26)):
        cookie(cx, cy, r)
    # lid leaning against jar base, paw-licked clean
    ellipse(492, 566, 40, 26, NAVY)
    ellipse(492, 558, 40, 24, NAVY_D)
    circle(492, 544, 10, STAR)

    # ---- raccoon on the counter ---------------------------------------
    # striped tail curling behind, tip up
    tail = [(900, 552), (966, 540), (996, 470), (984, 396), (952, 352)]
    polyline(tail, 58, GRAY)
    for tx, ty in ((966, 540), (990, 482), (988, 420), (962, 366)):
        circle(tx, ty, 29, GRAY_D)
    circle(952, 352, 24, GRAY)
    # body + belly
    ellipse(838, 486, 96, 112, INK)
    ellipse(838, 486, 90, 106, GRAY)
    ellipse(830, 516, 56, 72, GRAY_L)
    # feet on counter
    ellipse(782, 592, 34, 14, GRAY_D)
    ellipse(884, 592, 34, 14, GRAY_D)
    # sack of loot beside it, overflowing
    ellipse(946, 560, 62, 58, INK)
    ellipse(946, 560, 56, 52, SACK)
    polygon([(902, 528), (990, 528), (972, 492), (920, 492)], SACK_D)
    ellipse(946, 566, 30, 22, SACK_D)
    capsule(906, 500, 986, 500, 12, RED)
    cookie(922, 492, 26)
    cookie(962, 482, 30)
    cookie(946, 516, 24)
    # arm holding sack shut-ish
    capsule(892, 500, 934, 536, 40, GRAY)
    circle(938, 540, 22, GRAY_D)
    # head
    polygon([(782, 300), (796, 238), (838, 282)], GRAY)    # ears
    polygon([(894, 300), (880, 238), (838, 282)], GRAY)
    polygon([(794, 292), (802, 258), (826, 284)], PINK)
    polygon([(882, 292), (874, 258), (850, 284)], PINK)
    circle(838, 348, 88, INK)
    circle(838, 348, 82, GRAY)
    # bulging stuffed cheeks
    circle(768, 398, 40, GRAY_L)
    circle(908, 398, 40, GRAY_L)
    # bandit mask
    ellipse(838, 338, 80, 34, GRAY_D)
    polygon([(760, 338), (916, 338), (884, 378), (792, 378)], GRAY_D)
    # blissful closed eyes inside mask
    arc(800, 336, 17, math.pi * 1.08, math.pi * 1.92, 8, WHITE)
    arc(876, 336, 17, math.pi * 1.08, math.pi * 1.92, 8, WHITE)
    # snout, nose, cookie clamped in mouth
    ellipse(838, 396, 44, 32, GRAY_L)
    ellipse(838, 380, 15, 11, INK)
    cookie(838, 428, 30)
    # reaching arm toward the dog's offered cookie
    capsule(772, 470, 712, 512, 38, GRAY)
    circle(706, 516, 21, GRAY_D)
    for dx in (-12, 0, 12):                     # grabby fingers
        capsule(706 + dx, 512, 692 + dx, 492, 9, GRAY_D)

    # ---- the guard dog -------------------------------------------------
    # wagging tail + motion arcs
    polyline([(168, 852), (92, 806), (58, 716)], 66, GOLD_D)
    circle(56, 706, 36, CREAM)
    arc(96, 700, 96, math.pi * 0.95, math.pi * 1.45, 10, INK)
    arc(96, 700, 132, math.pi * 1.0, math.pi * 1.4, 10, INK)
    # body
    ellipse(308, 726, 196, 246, INK)
    ellipse(308, 726, 188, 238, GOLD)
    ellipse(330, 772, 118, 168, CREAM)         # belly
    # feet
    ellipse(196, 968, 84, 34, INK)
    ellipse(196, 962, 78, 30, GOLD)
    ellipse(440, 968, 84, 34, INK)
    ellipse(440, 962, 78, 30, GOLD)
    for fx in (160, 196, 232, 404, 440, 476):  # toe lines
        capsule(fx, 946, fx, 972, 7, INK)
    # waving / cheering left paw
    capsule(168, 664, 96, 540, 84, GOLD)
    circle(92, 526, 52, GOLD)
    circle(92, 526, 38, CREAM)
    for dx, dy in ((-30, -34), (0, -44), (30, -34)):
        circle(92 + dx, 526 + dy, 15, CREAM)
    # offering arm stretched right, cookie in paw
    capsule(440, 668, 628, 566, 88, GOLD)
    circle(642, 558, 56, GOLD)
    circle(642, 558, 42, CREAM)
    cookie(688, 512, 46)
    # head
    capsule(176, 268, 132, 486, 118, BROWN)    # floppy ears
    capsule(452, 262, 500, 452, 108, BROWN)
    circle(312, 366, 176, INK)
    circle(312, 366, 168, GOLD)
    circle(196, 448, 34, PINK)                 # blush
    circle(448, 428, 30, PINK)
    # snout + huge grin + tongue
    ellipse(392, 448, 116, 86, CREAM)
    ellipse(478, 416, 40, 30, INK)             # nose
    circle(464, 404, 11, WHITE)
    ellipse(398, 492, 78, 48, (120, 52, 44))   # open mouth
    ellipse(398, 478, 78, 34, CREAM)           # carve top of mouth -> grin
    ellipse(404, 522, 36, 46, TONGUE)          # lolling tongue
    capsule(404, 492, 404, 548, 7, (208, 84, 104))
    # dopey closed happy eyes + raised brows
    arc(238, 356, 34, math.pi * 1.05, math.pi * 1.95, 13, INK)
    arc(382, 342, 34, math.pi * 1.05, math.pi * 1.95, 13, INK)
    arc(238, 316, 38, math.pi * 1.15, math.pi * 1.85, 10, BROWN)
    arc(382, 302, 38, math.pi * 1.15, math.pi * 1.85, 10, BROWN)
    # guard cap, worn at a proud tilt
    ellipse(300, 232, 158, 78, NAVY)
    rect(142, 214, 458, 252, NAVY)
    ellipse(408, 254, 92, 26, NAVY_D)         # brim
    rect(142, 240, 458, 262, NAVY_D)           # band
    circle(300, 208, 30, STAR)
    star(300, 208, 22, (214, 150, 32))
    # collar with star tag
    polygon([(200, 540), (436, 518), (446, 562), (214, 586)], RED)
    ellipse(404, 530, 38, 52, TONGUE)          # tongue flops over collar
    capsule(404, 500, 404, 562, 7, (208, 84, 104))
    circle(330, 584, 34, STAR)
    star(330, 584, 25, (214, 150, 32))

    # ---- story sparkle: hearts, crumbs, flying cookie ------------------
    heart(556, 300, 26, HEART)
    heart(640, 372, 19, HEART)
    heart(120, 330, 20, HEART)
    cookie(724, 612, 24)                       # dropped on counter edge
    for cx, cy in ((700, 580), (748, 648), (668, 640), (770, 600)):
        circle(cx, cy, 7, COOKIE)
    for sx, sy in ((540, 150), (600, 210), (500, 90)):
        star(sx, sy, 13, STAR)


def downsample():
    out = bytearray(W * H * 3)
    for y in range(H):
        r0 = (2 * y) * RW * 3
        r1 = (2 * y + 1) * RW * 3
        o = y * W * 3
        for x in range(W):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            j = o + 3 * x
            out[j] = (buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) >> 2
            out[j + 1] = (buf[i0 + 1] + buf[i0 + 4] + buf[i1 + 1] + buf[i1 + 4]) >> 2
            out[j + 2] = (buf[i0 + 2] + buf[i0 + 5] + buf[i1 + 2] + buf[i1 + 5]) >> 2
    return out


def write_png(path, pixels):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += pixels[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    os.chmod(path, 0o644)


def main():
    draw()
    os.makedirs("/output", exist_ok=True)
    write_png("/output/entry.png", downsample())


if __name__ == "__main__":
    main()
