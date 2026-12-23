#!/usr/bin/env python3
"""Shiba Barista Latte Art Sprint.

A shiba barista in a teal apron pours the last ribbon of steamed milk
into an oversized cup, finishing latte art of its own smiling face:
foam ears, a cream muzzle, one winking eye. Drawn programmatically
with PIL (supersampled 2x, then downscaled), deterministic, no network.

Output: $MAKEFUN_OUTPUT_DIR/entry.png, else /output/entry.png if that
directory exists, else ./entry.png. Exactly 1024x1024.
"""
import math
import os

from PIL import Image, ImageDraw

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


def sc(v):
    return v * SS


def box(x0, y0, x1, y1):
    return [sc(x0), sc(y0), sc(x1), sc(y1)]


def pts(seq):
    return [(sc(x), sc(y)) for x, y in seq]


def ellipse(d, b, fill, outline=None, width=1):
    d.ellipse(box(*b), fill=fill, outline=outline, width=sc(width) if outline else 1)


def poly(d, seq, fill, outline=None, width=1):
    d.polygon(pts(seq), fill=fill)
    if outline:
        d.line(pts(seq + [seq[0]]), fill=outline, width=sc(width), joint="curve")


def line(d, seq, fill, width=3):
    d.line(pts(seq), fill=fill, width=sc(width), joint="curve")


def arc(d, b, start, end, fill, width=4):
    d.arc(box(*b), start, end, fill=fill, width=sc(width))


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
    img = Image.new("RGB", (W, W), WALL_TOP)
    d = ImageDraw.Draw(img, "RGBA")

    # cafe wall gradient
    for y in range(W):
        t = y / W
        c = tuple(int(WALL_TOP[i] + (WALL_BOT[i] - WALL_TOP[i]) * t) for i in range(3))
        d.line([(0, y), (W, y)], fill=c)

    # menu board with chalk squiggles and a little cup doodle
    d.rounded_rectangle(box(660, 70, 960, 300), radius=sc(18), fill=BOARD, outline=INK, width=sc(5))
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
    d.rectangle(box(0, 800, 1024, 1024), fill=COUNTER)
    d.rectangle(box(0, 800, 1024, 838), fill=COUNTER_TOP)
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
    d.rounded_rectangle(box(292, 690, 392, 778), radius=sc(12), fill=APRON_DK, outline=INK, width=sc(4))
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

    # steam curls
    for x0, ph in [(532, 0.0), (596, 1.4)]:
        seq = [(x0 + 16 * math.sin(ph + t / 26), 548 - t) for t in range(0, 92, 8)]
        line(d, seq, (255, 255, 255, 190), 9)

    # scattered beans on the counter
    for cxb, cyb, ang in [(120, 920, 0.4), (196, 962, -0.7), (330, 930, 1.1),
                          (420, 972, 0.2), (950, 968, -0.4)]:
        bean(d, cxb, cyb, ang)

    return img.resize((SIZE, SIZE), Image.LANCZOS)


def main() -> None:
    img = draw()
    assert img.size == (SIZE, SIZE)
    out = os.environ.get("MAKEFUN_OUTPUT_DIR") or ("/output" if os.path.isdir("/output") else ".")
    try:
        os.makedirs(out, exist_ok=True)
        path = os.path.join(out, "entry.png")
        img.save(path)
    except OSError:
        path = "entry.png"
        img.save(path)
    print(f"wrote {path} {img.size[0]}x{img.size[1]}")


if __name__ == "__main__":
    main()
