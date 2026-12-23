#!/usr/bin/env python3
"""Shiba Barista Latte Art Sprint.

A shiba barista in a teal apron pours the last ribbon of steamed milk
into an oversized cup, finishing latte art of its own smiling face:
foam ears, a cream muzzle, one winking eye. Drawn programmatically
(supersampled 2x, then box-downscaled), deterministic, no network.

Pure standard library only (math/os/zlib/struct/binascii): the grading
environment has no third-party imaging library, so this file carries a
small scanline rasterizer (filled/outlined ellipses, polygons, thick
lines, rounded rectangles, arcs, alpha blending) and writes the PNG
itself. Shapes only ever touch their own bounding box / scanline spans,
never the whole canvas per shape.

Output: $MAKEFUN_OUTPUT_DIR/entry.png, else /output/entry.png if that
directory exists, else ./entry.png. Exactly 1024x1024.
"""
import binascii
import math
import os
import struct
import zlib

SIZE = 1024
SS = 2
W = SIZE * SS

INK = (74, 44, 28)
WALL_TOP = (250, 232, 205)
WALL_BOT = (243, 205, 160)
BOARD = (58, 74, 66)
BOARD_LINE = (214, 226, 205)
LAMP = (255, 196, 92)
COUNTER = (146, 96, 58)
COUNTER_TOP = (178, 124, 78)
FUR = (226, 138, 62)
FUR_DK = (188, 102, 40)
CREAM = (255, 243, 222)
PINK = (244, 150, 150)
APRON = (32, 128, 128)
APRON_DK = (22, 98, 100)
CUP = (255, 252, 246)
CUP_SH = (228, 216, 200)
COFFEE = (146, 88, 44)
COFFEE_DK = (116, 64, 30)
FOAM = (255, 238, 205)
STEEL = (196, 204, 214)
STEEL_DK = (140, 150, 164)
WHITE = (255, 255, 255)
BLACK = (40, 26, 20)
BEAN = (104, 58, 32)
RED = (206, 74, 60)


class Canvas:
    """RGB pixel buffer at supersampled resolution.

    All public primitives take coordinates in the 1024x1024 design
    space; they are scaled by SS internally. Colours are (r, g, b) or
    (r, g, b, a); alpha < 255 blends over what is already drawn.
    """

    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.buf = bytearray(bytes(bg) * (w * h))

    # -- low level -----------------------------------------------------
    def fill_span(self, y, x0, x1, color):
        """Fill pixels [x0, x1) on supersampled row y."""
        if y < 0 or y >= self.h:
            return
        if x0 < 0:
            x0 = 0
        if x1 > self.w:
            x1 = self.w
        if x1 <= x0:
            return
        buf = self.buf
        base = (y * self.w + x0) * 3
        n = x1 - x0
        if len(color) == 3 or color[3] >= 255:
            buf[base:base + 3 * n] = bytes(color[:3]) * n
        else:
            a = color[3]
            ia = 255 - a
            r, g, b = color[0] * a, color[1] * a, color[2] * a
            i = base
            for _ in range(n):
                buf[i] = (r + buf[i] * ia) // 255
                buf[i + 1] = (g + buf[i + 1] * ia) // 255
                buf[i + 2] = (b + buf[i + 2] * ia) // 255
                i += 3

    def _ellipse_span(self, cx, cy, rx, ry, y):
        """x-interval [x0, x1) of the ellipse on row y, or None."""
        dy = (y + 0.5 - cy) / ry
        if dy <= -1.0 or dy >= 1.0:
            return None
        dx = rx * math.sqrt(1.0 - dy * dy)
        return int(math.ceil(cx - dx - 0.5)), int(math.floor(cx + dx - 0.5)) + 1

    # -- primitives (design-space coordinates) -------------------------
    def rectangle(self, b, fill=None, outline=None, width=1):
        x0, y0, x1, y1 = (int(round(v * SS)) for v in b)
        if fill is not None:
            for y in range(y0, y1):
                self.fill_span(y, x0, x1, fill)
        if outline is not None:
            wd = max(1, int(round(width * SS)))
            for y in range(y0, y1):
                if y < y0 + wd or y >= y1 - wd:
                    self.fill_span(y, x0, x1, outline)
                else:
                    self.fill_span(y, x0, x0 + wd, outline)
                    self.fill_span(y, x1 - wd, x1, outline)

    def rounded_rectangle(self, b, radius=0, fill=None, outline=None, width=1):
        x0, y0, x1, y1 = (v * SS for v in b)
        r = min(radius * SS, (x1 - x0) / 2.0, (y1 - y0) / 2.0)

        def span(y, ix0, iy0, ix1, iy1, ir):
            # x-interval of a rounded rect on row y (pixel-centre test)
            py = y + 0.5
            if py < iy0 or py >= iy1:
                return None
            inset = 0.0
            if py < iy0 + ir:
                dyy = iy0 + ir - py
                inset = ir - math.sqrt(max(0.0, ir * ir - dyy * dyy))
            elif py >= iy1 - ir:
                dyy = py - (iy1 - ir)
                inset = ir - math.sqrt(max(0.0, ir * ir - dyy * dyy))
            return (int(math.ceil(ix0 + inset - 0.5)),
                    int(math.floor(ix1 - inset - 0.5)) + 1)

        wd = max(1, int(round(width * SS))) if outline is not None else 0
        for y in range(int(math.floor(y0)), int(math.ceil(y1))):
            outer = span(y, x0, y0, x1, y1, r)
            if outer is None:
                continue
            if fill is not None:
                self.fill_span(y, outer[0], outer[1], fill)
            if outline is not None:
                inner = span(y, x0 + wd, y0 + wd, x1 - wd, y1 - wd,
                             max(0.0, r - wd))
                if inner is None or inner[1] <= inner[0]:
                    self.fill_span(y, outer[0], outer[1], outline)
                else:
                    self.fill_span(y, outer[0], inner[0], outline)
                    self.fill_span(y, inner[1], outer[1], outline)

    def ellipse(self, b, fill=None, outline=None, width=1):
        x0, y0, x1, y1 = (v * SS for v in b)
        cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
        rx, ry = (x1 - x0) / 2.0, (y1 - y0) / 2.0
        if rx <= 0 or ry <= 0:
            return
        wd = width * SS if outline is not None else 0
        irx, iry = rx - wd, ry - wd
        for y in range(int(math.floor(y0)), int(math.ceil(y1))):
            outer = self._ellipse_span(cx, cy, rx, ry, y)
            if outer is None:
                continue
            if fill is not None:
                self.fill_span(y, outer[0], outer[1], fill)
            if outline is not None:
                inner = (self._ellipse_span(cx, cy, irx, iry, y)
                         if irx > 0 and iry > 0 else None)
                if inner is None or inner[1] <= inner[0]:
                    self.fill_span(y, outer[0], outer[1], outline)
                else:
                    self.fill_span(y, outer[0], inner[0], outline)
                    self.fill_span(y, inner[1], outer[1], outline)

    def polygon(self, seq, fill=None, outline=None, width=1):
        pts = [(x * SS, y * SS) for x, y in seq]
        if fill is not None and len(pts) >= 3:
            ys = [p[1] for p in pts]
            edges = list(zip(pts, pts[1:] + pts[:1]))
            for y in range(int(math.floor(min(ys))), int(math.ceil(max(ys)))):
                py = y + 0.5
                xs = []
                for (ax, ay), (bx, by) in edges:
                    if (ay <= py < by) or (by <= py < ay):
                        xs.append(ax + (py - ay) * (bx - ax) / (by - ay))
                xs.sort()
                for i in range(0, len(xs) - 1, 2):
                    self.fill_span(y, int(math.ceil(xs[i] - 0.5)),
                                   int(math.floor(xs[i + 1] - 0.5)) + 1, fill)
        if outline is not None:
            self.line(seq + [seq[0]], outline, width)

    def _disc(self, cx, cy, r, color):
        for y in range(int(math.floor(cy - r)), int(math.ceil(cy + r))):
            dy = y + 0.5 - cy
            if abs(dy) >= r:
                continue
            dx = math.sqrt(r * r - dy * dy)
            self.fill_span(y, int(math.ceil(cx - dx - 0.5)),
                           int(math.floor(cx + dx - 0.5)) + 1, color)

    def line(self, seq, fill, width=3):
        pts = [(x * SS, y * SS) for x, y in seq]
        r = max(0.5, width * SS / 2.0)
        if len(pts) == 1:
            self._disc(pts[0][0], pts[0][1], r, fill)
            return
        if len(fill) == 4 and fill[3] < 255:
            # Alpha strokes: test distance to the polyline per pixel in
            # the bounding box so overlapping stamps cannot double-blend.
            xs = [p[0] for p in pts]
            ys = [p[1] for p in pts]
            segs = list(zip(pts, pts[1:]))
            r2 = r * r
            for y in range(int(math.floor(min(ys) - r)),
                           int(math.ceil(max(ys) + r))):
                py = y + 0.5
                run = None
                for x in range(int(math.floor(min(xs) - r)),
                               int(math.ceil(max(xs) + r)) + 1):
                    px = x + 0.5
                    hit = False
                    for (ax, ay), (bx, by) in segs:
                        vx, vy = bx - ax, by - ay
                        seg2 = vx * vx + vy * vy
                        t = 0.0 if seg2 == 0 else max(
                            0.0, min(1.0, ((px - ax) * vx + (py - ay) * vy) / seg2))
                        ex, ey = px - (ax + t * vx), py - (ay + t * vy)
                        if ex * ex + ey * ey <= r2:
                            hit = True
                            break
                    if hit and run is None:
                        run = x
                    elif not hit and run is not None:
                        self.fill_span(y, run, x, fill)
                        run = None
            return
        # Opaque strokes: stamp discs along each segment (round joints
        # and caps fall out of the stamping).
        step = max(1.0, r * 0.5)
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            dist = math.hypot(bx - ax, by - ay)
            n = max(1, int(math.ceil(dist / step)))
            for i in range(n + 1):
                t = i / n
                self._disc(ax + (bx - ax) * t, ay + (by - ay) * t, r, fill)

    def arc(self, b, start, end, fill, width=4):
        """Elliptical arc; angles in degrees, 0 at 3 o'clock, clockwise
        (screen coordinates), sweeping from start to end."""
        x0, y0, x1, y1 = (v * SS for v in b)
        cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
        rx, ry = (x1 - x0) / 2.0, (y1 - y0) / 2.0
        if rx <= 0 or ry <= 0:
            return
        wd = width * SS
        irx, iry = rx - wd, ry - wd
        sweep = (end - start) % 360.0
        if sweep == 0:
            sweep = 360.0
        for y in range(int(math.floor(y0)), int(math.ceil(y1))):
            outer = self._ellipse_span(cx, cy, rx, ry, y)
            if outer is None:
                continue
            inner = (self._ellipse_span(cx, cy, irx, iry, y)
                     if irx > 0 and iry > 0 else None)
            if inner is None or inner[1] <= inner[0]:
                spans = [outer]
            else:
                spans = [(outer[0], inner[0]), (inner[1], outer[1])]
            py = y + 0.5
            for sx0, sx1 in spans:
                run = None
                for x in range(sx0, sx1 + 1):
                    hit = False
                    if x < sx1:
                        ang = math.degrees(math.atan2((py - cy) / ry,
                                                      (x + 0.5 - cx) / rx))
                        hit = (ang - start) % 360.0 <= sweep
                    if hit and run is None:
                        run = x
                    elif not hit and run is not None:
                        self.fill_span(y, run, x, fill)
                        run = None

    def downscale(self):
        """Box-downsample by SS; returns (SIZE, SIZE, bytearray RGB)."""
        out = bytearray(SIZE * SIZE * 3)
        buf, w = self.buf, self.w
        oi = 0
        for oy in range(SIZE):
            r0 = (2 * oy) * w * 3
            r1 = r0 + w * 3
            for ox in range(SIZE):
                i = r0 + ox * 6
                j = r1 + ox * 6
                out[oi] = (buf[i] + buf[i + 3] + buf[j] + buf[j + 3] + 2) >> 2
                out[oi + 1] = (buf[i + 1] + buf[i + 4] + buf[j + 1] + buf[j + 4] + 2) >> 2
                out[oi + 2] = (buf[i + 2] + buf[i + 5] + buf[j + 2] + buf[j + 5] + 2) >> 2
                oi += 3
        return out


def ellipse(d, b, fill, outline=None, width=1):
    d.ellipse(b, fill=fill, outline=outline, width=width)


def poly(d, seq, fill, outline=None, width=1):
    d.polygon(seq, fill=fill, outline=outline, width=width)


def line(d, seq, fill, width=3):
    d.line(seq, fill, width)


def arc(d, b, start, end, fill, width=4):
    d.arc(b, start, end, fill, width)


def bean(d, cx, cy, ang, s=16):
    ca, sa = math.cos(ang), math.sin(ang)
    p = []
    for t in range(0, 360, 12):
        r = math.radians(t)
        x, y = s * math.cos(r), s * 0.68 * math.sin(r)
        p.append((cx + x * ca - y * sa, cy + x * sa + y * ca))
    poly(d, p, BEAN, INK, 2)
    line(d, [(cx - s * 0.8 * ca, cy - s * 0.8 * sa),
             (cx + s * 0.8 * ca, cy + s * 0.8 * sa)], (70, 36, 18), 3)


def draw():
    d = Canvas(W, W, WALL_TOP)

    # cafe wall gradient (one supersampled row at a time)
    for y in range(W):
        t = y / W
        c = tuple(int(WALL_TOP[i] + (WALL_BOT[i] - WALL_TOP[i]) * t) for i in range(3))
        d.fill_span(y, 0, W, c)

    # menu board with chalk squiggles and a little cup doodle
    d.rounded_rectangle((660, 70, 960, 300), radius=18, fill=BOARD, outline=INK, width=5)
    for i, wlen in enumerate([210, 160, 235, 130]):
        y = 120 + i * 42
        line(d, [(700, y), (700 + wlen, y)], BOARD_LINE, 7)
    ellipse(d, (884, 226, 936, 262), None, BOARD_LINE, 5)
    arc(d, (928, 232, 956, 256), -70, 70, BOARD_LINE, 5)
    line(d, [(884, 276), (936, 276)], BOARD_LINE, 5)

    # hanging lamps
    for cx in (150, 420):
        line(d, [(cx, 0), (cx, 92)], INK, 5)
        poly(d, [(cx - 62, 150), (cx + 62, 150), (cx + 30, 92), (cx - 30, 92)], RED, INK, 4)
        ellipse(d, (cx - 20, 138, cx + 20, 178), LAMP, INK, 3)
        ellipse(d, (cx - 95, 130, cx + 95, 320), (255, 214, 130, 46))

    # counter
    d.rectangle((0, 800, 1024, 1024), fill=COUNTER)
    d.rectangle((0, 800, 1024, 838), fill=COUNTER_TOP)
    line(d, [(0, 800), (1024, 800)], INK, 5)
    for x in range(60, 1024, 150):
        line(d, [(x, 870), (x, 1024)], (122, 78, 46), 4)

    # ---- shiba barista (left, behind the cup) ----
    # body + apron
    poly(d, [(150, 810), (170, 560), (250, 500), (420, 500), (480, 570), (495, 810)],
         FUR, INK, 5)
    poly(d, [(215, 810), (230, 585), (285, 540), (400, 540), (440, 590), (450, 810)],
         APRON, INK, 5)
    poly(d, [(285, 540), (400, 540), (385, 640), (300, 640)], APRON_DK)
    line(d, [(255, 545), (300, 470)], APRON_DK, 16)   # apron straps
    line(d, [(425, 545), (385, 470)], APRON_DK, 16)
    d.rounded_rectangle((292, 690, 392, 778), radius=12, fill=APRON_DK, outline=INK, width=4)
    # cream stitching just inside the pocket edge, like a real apron
    for sx in range(304, 382, 16):
        line(d, [(sx, 702), (sx + 8, 702)], CREAM, 3)
        line(d, [(sx, 766), (sx + 8, 766)], CREAM, 3)
    ellipse(d, (322, 706, 362, 746), CREAM, INK, 3)   # pocket paw badge
    for dx, dy in [(-16, -8), (0, -14), (16, -8)]:
        ellipse(d, (342 + dx - 7, 716 + dy - 7, 342 + dx + 7, 716 + dy + 7), CREAM, INK, 2)
    # neckerchief
    poly(d, [(268, 478), (418, 478), (343, 552)], RED, INK, 4)
    ellipse(d, (326, 462, 360, 496), (176, 52, 42), INK, 3)

    # ears
    poly(d, [(196, 300), (214, 128), (322, 216)], FUR, INK, 6)
    poly(d, [(490, 300), (472, 128), (364, 216)], FUR, INK, 6)
    poly(d, [(222, 268), (232, 172), (292, 224)], PINK)
    poly(d, [(464, 268), (454, 172), (394, 224)], PINK)
    # head
    ellipse(d, (178, 196, 508, 516), FUR, INK, 6)
    # cream cheeks / muzzle mask
    ellipse(d, (228, 330, 458, 512), CREAM)
    ellipse(d, (196, 300, 300, 440), CREAM)
    ellipse(d, (386, 300, 490, 440), CREAM)
    # forehead cream blaze
    poly(d, [(343, 214), (306, 330), (380, 330)], CREAM)
    # eyes: left open, right winking at the pour
    ellipse(d, (252, 318, 288, 360), BLACK)
    ellipse(d, (262, 326, 274, 340), WHITE)
    arc(d, (398, 318, 442, 356), 15, 165, BLACK, 8)
    # brows
    arc(d, (246, 288, 296, 322), 200, 330, FUR_DK, 7)
    arc(d, (392, 288, 442, 322), 210, 340, FUR_DK, 7)
    # nose + mouth + tongue
    ellipse(d, (316, 398, 370, 436), BLACK)
    ellipse(d, (328, 404, 346, 416), (120, 110, 110))
    arc(d, (300, 424, 344, 466), 10, 140, INK, 6)
    arc(d, (342, 424, 386, 466), 40, 170, INK, 6)
    poly(d, [(326, 452), (362, 452), (356, 498), (332, 498)], PINK, INK, 3)
    line(d, [(344, 458), (344, 490)], (214, 110, 120), 3)
    # blush
    ellipse(d, (216, 392, 268, 424), (248, 170, 150, 170))
    ellipse(d, (418, 392, 470, 424), (248, 170, 150, 170))

    # left paw resting on counter
    ellipse(d, (120, 742, 226, 822), FUR, INK, 5)
    ellipse(d, (140, 772, 206, 820), CREAM)
    for x in (158, 176, 194):
        line(d, [(x, 786), (x, 806)], INK, 3)

    # ---- oversized cup (right foreground) ----
    # saucer
    ellipse(d, (452, 866, 980, 952), CUP_SH, INK, 5)
    ellipse(d, (520, 880, 912, 936), CUP)
    # handle
    arc(d, (838, 636, 990, 820), -80, 95, CUP, 34)
    arc(d, (838, 636, 990, 820), -80, 95, INK, 4)
    arc(d, (872, 668, 956, 788), -80, 95, INK, 4)
    # cup body
    poly(d, [(478, 610), (896, 610), (858, 880), (800, 916), (574, 916), (516, 880)],
         CUP, INK, 6)
    poly(d, [(478, 610), (560, 610), (548, 916), (574, 916), (516, 880)], CUP_SH)
    # red stripe + paw print on the cup
    poly(d, [(492, 756), (882, 756), (872, 806), (502, 806)], RED)
    ellipse(d, (664, 822, 712, 862), RED)
    for dx, dy in [(-30, -14), (-10, -24), (12, -24), (32, -14)]:
        ellipse(d, (688 + dx - 9, 838 + dy - 9, 688 + dx + 9, 838 + dy + 9), RED)
    # coffee surface
    ellipse(d, (478, 556, 896, 664), COFFEE, INK, 6)
    ellipse(d, (506, 570, 868, 650), COFFEE_DK)

    # latte art: shiba face in foam, centred on the surface.
    # surface centre (687, 610); squash vertically by ~0.30 (ellipse view)
    cx, cy, sq = 687, 610, 0.30

    def lat_ellipse(rx, ry, fill, dx=0, dy=0):
        ellipse(d, (cx + dx - rx, cy + (dy - ry) * sq, cx + dx + rx, cy + (dy + ry) * sq), fill)

    def lat_poly(seq, fill):
        poly(d, [(cx + x, cy + y * sq) for x, y in seq], fill)

    lat_poly([(-112, -34), (-104, -142), (-30, -74)], FOAM)   # ears
    lat_poly([(112, -34), (104, -142), (30, -74)], FOAM)
    lat_ellipse(118, 104, FOAM)                              # head
    lat_ellipse(66, 58, WHITE, dy=34)                        # muzzle
    lat_ellipse(13, 20, COFFEE_DK, dx=-46, dy=-16)           # open eye
    lat_poly([(30, -22), (62, -22), (62, -10), (30, -10)], COFFEE_DK)  # wink
    lat_ellipse(17, 13, COFFEE_DK, dy=22)                     # nose
    lat_poly([(-4, 40), (4, 40), (4, 58), (-4, 58)], COFFEE_DK)
    lat_ellipse(15, 22, (244, 170, 150), dx=-82, dy=26)      # blush
    lat_ellipse(15, 22, (244, 170, 150), dx=82, dy=26)
    # foam heart where the pour lands
    lat_poly([(128, -64), (150, -88), (166, -64), (147, -34)], FOAM)
    # cinnamon dust: a few deterministic specks on the crema, kept clear
    # of the foam face so the latte art still reads at thumbnail size
    for dx, dy, r in [(-168, 18, 4), (-148, 52, 3), (158, 30, 4),
                      (176, -6, 3), (-120, -72, 3), (96, 76, 3)]:
        lat_ellipse(r, r, (92, 50, 26), dx=dx, dy=dy)

    # ---- pouring arm + steel pitcher (over the cup) ----
    line(d, [(452, 600), (560, 520), (640, 470)], FUR, 64)
    line(d, [(452, 600), (560, 520), (640, 470)], INK, 4)
    # pitcher body, tilted toward the cup
    poly(d, [(598, 392), (716, 356), (748, 470), (700, 540), (612, 522), (584, 452)],
         STEEL, INK, 6)
    poly(d, [(598, 392), (640, 380), (626, 528), (612, 522), (584, 452)], STEEL_DK)
    poly(d, [(700, 356), (762, 402), (716, 420)], STEEL, INK, 5)   # spout
    arc(d, (566, 400, 640, 500), 90, 280, STEEL_DK, 16)            # handle
    ellipse(d, (600, 368, 720, 404), WHITE, INK, 4)                # milk surface
    # paw gripping the pitcher
    ellipse(d, (576, 452, 660, 528), FUR, INK, 5)
    ellipse(d, (592, 478, 644, 524), CREAM)
    for x in (606, 622, 638):
        line(d, [(x, 492), (x, 512)], INK, 3)
    # milk stream from spout to the foam heart
    line(d, [(742, 414), (800, 486), (832, 578)], WHITE, 13)
    line(d, [(742, 414), (800, 486), (832, 578)], (232, 220, 196), 4)
    ellipse(d, (818, 572, 848, 592), WHITE)
    # sparkle where the stream lands, selling the finished pour
    for sx, sy, sr in [(868, 540, 13), (796, 522, 9)]:
        poly(d, [(sx, sy - sr), (sx + sr * 0.28, sy - sr * 0.28),
                 (sx + sr, sy), (sx + sr * 0.28, sy + sr * 0.28),
                 (sx, sy + sr), (sx - sr * 0.28, sy + sr * 0.28),
                 (sx - sr, sy), (sx - sr * 0.28, sy - sr * 0.28)],
             (255, 214, 110), INK, 2)

    # steam curls
    for x0, ph in [(532, 0.0), (596, 1.4)]:
        seq = [(x0 + 16 * math.sin(ph + t / 26), 548 - t) for t in range(0, 92, 8)]
        line(d, seq, (255, 255, 255, 190), 9)

    # scattered beans on the counter
    for cxb, cyb, ang in [(120, 920, 0.4), (196, 962, -0.7), (330, 930, 1.1),
                          (420, 972, 0.2), (950, 968, -0.4)]:
        bean(d, cxb, cyb, ang)

    return d.downscale()


def png_bytes(rgb):
    """Encode SIZE x SIZE RGB bytes as a PNG (filter 0 rows)."""
    stride = SIZE * 3
    raw = bytearray()
    for y in range(SIZE):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", binascii.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 6))
            + chunk(b"IEND", b""))


def main() -> None:
    data = png_bytes(draw())
    out = os.environ.get("MAKEFUN_OUTPUT_DIR") or ("/output" if os.path.isdir("/output") else ".")
    try:
        os.makedirs(out, exist_ok=True)
        path = os.path.join(out, "entry.png")
        with open(path, "wb") as f:
            f.write(data)
    except OSError:
        path = "entry.png"
        with open(path, "wb") as f:
            f.write(data)
    print(f"wrote {path} {SIZE}x{SIZE}")


if __name__ == "__main__":
    main()
