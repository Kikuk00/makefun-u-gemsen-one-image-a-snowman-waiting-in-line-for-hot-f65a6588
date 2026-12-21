#!/usr/bin/env python3
"""NEXT IN LINE - a snowman queuing for hot coffee. Stdlib only.
Renders at 2x (2048) with span-filled primitives, box-downsamples to 1024.
All drawing coordinates are in 1024-space; S scales them up.
"""
import math, os, struct, sys, zlib

S = 2
W = H = 1024 * S
buf = bytearray(W * H * 3)

def C(hexs):
    return (int(hexs[1:3], 16), int(hexs[3:5], 16), int(hexs[5:7], 16))

def span(y, x0, x1, col):
    if y < 0 or y >= H: return
    x0 = max(0, x0); x1 = min(W - 1, x1)
    if x1 < x0: return
    i = (y * W + x0) * 3
    buf[i:i + (x1 - x0 + 1) * 3] = bytes(col) * (x1 - x0 + 1)

def rect(x, y, w, h, col):
    x0, x1 = int(x * S), int((x + w) * S) - 1
    for yy in range(int(y * S), int((y + h) * S)):
        span(yy, x0, x1, col)

def rrect(x, y, w, h, r, col):
    for yy in range(int(y * S), int((y + h) * S)):
        cy = yy / S
        dy = max(y + r - cy, cy - (y + h - r), 0)
        inset = r - math.sqrt(max(0.0, r * r - dy * dy)) if dy else 0
        span(yy, int((x + inset) * S), int((x + w - inset) * S) - 1, col)

def ellipse(cx, cy, rx, ry, col):
    for yy in range(int((cy - ry) * S), int((cy + ry) * S) + 1):
        t = ((yy / S) - cy) / ry
        if abs(t) >= 1: continue
        dx = rx * math.sqrt(1 - t * t)
        span(yy, int((cx - dx) * S), int((cx + dx) * S), col)

def circle(cx, cy, r, col):
    ellipse(cx, cy, r, r, col)

def poly(pts, col):
    ys = [p[1] for p in pts]
    n = len(pts)
    for yy in range(int(min(ys) * S), int(max(ys) * S) + 1):
        cy = yy / S
        xs = []
        for i in range(n):
            x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % n]
            if (y1 <= cy < y2) or (y2 <= cy < y1):
                xs.append(x1 + (cy - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(yy, int(xs[i] * S), int(xs[i + 1] * S), col)

def line(x1, y1, x2, y2, w, col):
    d = math.hypot(x2 - x1, y2 - y1)
    steps = max(1, int(d / (w * 0.35)))
    for i in range(steps + 1):
        t = i / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, w / 2, col)

def polyline(pts, w, col):
    for i in range(len(pts) - 1):
        line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], w, col)

def arc(cx, cy, rx, ry, a0, a1, w, col):
    pts = []
    steps = 40
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
    polyline(pts, w, col)

def steam(cx, cy, h, col, w=9):
    pts = []
    for i in range(31):
        t = i / 30
        pts.append((cx + min(15, h*0.28) * math.sin(t * 5.2), cy - h * t))
    polyline(pts, w, col)

FONT = {
 'H': ["10001","10001","10001","11111","10001","10001","10001"],
 'O': ["01110","10001","10001","10001","10001","10001","01110"],
 'T': ["11111","00100","00100","00100","00100","00100","00100"],
 'C': ["01110","10001","10000","10000","10000","10001","01110"],
 'F': ["11111","10000","10000","11110","10000","10000","10000"],
 'E': ["11111","10000","10000","11110","10000","10000","11111"],
 ' ': ["00000"] * 7,
}
def text(s, cx, y, cell, col):
    w = len(s) * 6 * cell - cell
    x = cx - w / 2
    for ch in s:
        g = FONT[ch]
        for r in range(7):
            for c in range(5):
                if g[r][c] == '1':
                    rect(x + c * cell, y + r * cell, cell + 0.6, cell + 0.6, col)
        x += 6 * cell

# ---------- palette ----------
WALL_T, WALL_B = C("#FBE3BC"), C("#F3C48D")
FLOOR, FLOOR_D = C("#9C6642"), C("#85532F")
TEAL, TEAL_D = C("#1E6B5C"), C("#174F43")
WOOD, WOOD_D = C("#B07A45"), C("#8A5A30")
BOARD = C("#2E3B3A")
CREAM = C("#FFF6E3")
SNOW, SNOW_SH, SNOW_HI = C("#FFFFFF"), C("#E2EDF6"), C("#FFFFFF")
OUT = C("#3A4A5A")
RED, RED_D = C("#D93A3A"), C("#B02A2A")
ORANGE = C("#F07D1E")
BROWN = C("#6B4226")
BLUE_WIN, BLUE_D = C("#7FB6D9"), C("#4E86AC")
PUDDLE = C("#A9D4EC")
SKIN = C("#F2B98A")
INK = C("#2B2B33")

def draw():
    # wall gradient + floor
    for yy in range(0, 1024):
        t = yy / 1024
        col = tuple(int(WALL_T[i] + (WALL_B[i] - WALL_T[i]) * t) for i in range(3))
        rect(0, yy, 1024, 1, col)
    rect(0, 830, 1024, 194, FLOOR)
    for i, yy in enumerate(range(862, 1024, 34)):
        rect(0, yy, 1024, 4, FLOOR_D)
    rect(0, 826, 1024, 8, WOOD_D)

    # winter window, top right behind snowman head
    rrect(828, 56, 158, 250, 70, WOOD_D)
    rrect(842, 70, 130, 222, 58, BLUE_WIN)
    rrect(848, 272, 118, 16, 8, C("#EAF6FF"))         # snow on the sill
    rect(900, 74, 8, 214, WOOD_D)
    rect(846, 172, 122, 8, WOOD_D)
    for (x, y, r) in [(868,105,6),(940,96,5),(880,140,5),(948,140,7),
                      (866,215,5),(945,225,6),(878,255,5),(935,262,5)]:
        circle(x, y, r, C("#FFFFFF"))

    # string lights across the top
    pts = [(x, 26 + 34 * math.sin(x / 1024 * math.pi * 2.2)) for x in range(-10, 1035, 24)]
    polyline(pts, 4, C("#7A5A38"))
    for i, x in enumerate(range(70, 1000, 118)):
        y = 26 + 34 * math.sin(x / 1024 * math.pi * 2.2)
        circle(x, y + 20, 17, C("#FFD97A"))
        circle(x - 5, y + 14, 6, C("#FFF3C4"))
        rect(x - 4, y, 8, 8, BROWN)

    # ---- menu board + counter (left) ----
    rrect(26, 78, 268, 228, 18, WOOD_D)
    rrect(40, 92, 240, 200, 12, BOARD)
    text("HOT", 160, 108, 10, C("#FFD97A"))
    text("COFFEE", 160, 192, 6.0, CREAM)
    # little cup icon on board
    poly([(130, 258), (190, 258), (182, 284), (138, 284)], CREAM)
    arc(194, 270, 12, 10, -80, 80, 6, CREAM)
    steam(150, 252, 18, C("#BFE0D2"), 5)
    steam(170, 252, 18, C("#BFE0D2"), 5)

    # barista behind counter
    ellipse(150, 560, 78, 95, C("#FFF6E3"))          # shirt/apron body
    poly([(112, 500), (188, 500), (200, 600), (100, 600)], TEAL)  # apron
    circle(150, 428, 52, SKIN)                        # head
    arc(150, 414, 53, 48, 180, 360, 30, BROWN)        # hair
    circle(202, 398, 20, BROWN)                       # bun
    rrect(102, 368, 96, 30, 14, RED)                  # cap
    rrect(96, 392, 108, 12, 6, RED_D)                 # cap brim
    circle(132, 432, 5, INK); circle(168, 432, 5, INK)
    arc(150, 446, 16, 12, 20, 160, 5, INK)            # smile
    circle(118, 450, 10, C("#F5A08C")); circle(182, 450, 10, C("#F5A08C"))
    # barista arm holding a steaming cup out toward the queue
    line(196, 520, 252, 492, 26, SKIN)
    poly([(232, 452), (292, 452), (282, 502), (242, 502)], C("#FFFFFF"))
    poly([(232, 452), (292, 452), (289, 470), (235, 470)], C("#6B4226"))  # coffee
    arc(298, 476, 16, 14, -80, 80, 8, C("#FFFFFF"))
    steam(250, 440, 56, C("#B9CBD6"), 10)
    steam(276, 440, 66, C("#B9CBD6"), 10)

    # counter
    rect(0, 566, 322, 26, WOOD)                       # top
    rect(0, 566, 322, 8, C("#C98F55"))
    rect(0, 592, 306, 252, TEAL)
    for x in range(28, 300, 52):
        rect(x, 616, 6, 204, TEAL_D)
    # pastry dome on counter
    ellipse(66, 566, 44, 16, WOOD_D)
    arc(66, 566, 40, 42, 180, 360, 7, C("#CFE8F2"))
    circle(52, 552, 13, C("#E8A24B")); circle(80, 552, 13, C("#D97B3F"))
    # takeaway cup waiting on the counter, lid + sleeve
    poly([(272, 566), (312, 566), (306, 512), (278, 512)], CREAM)
    rect(274, 500, 36, 14, BROWN)
    poly([(277, 540), (309, 540), (307, 556), (279, 556)], RED)

    # ---- queue: two bundled-up people ahead (backs, smaller) ----
    def person(cx, base, h, coat, coat_d, hat, scarf):
        w = h * 0.42
        ellipse(cx, base + 8, w * 0.62, 14, C("#7A4A28"))      # floor shadow
        poly([(cx - w/2, base), (cx - w*0.36, base - h*0.62),
              (cx + w*0.36, base - h*0.62), (cx + w/2, base)], coat)
        poly([(cx + w*0.12, base), (cx + w*0.36, base - h*0.62),
              (cx + w/2, base)], coat_d)
        ellipse(cx, base - h*0.60, w*0.40, h*0.10, coat)       # shoulders
        rrect(cx - w*0.30, base - h*0.70, w*0.60, h*0.13, 14, scarf)  # scarf
        circle(cx, base - h*0.80, h*0.145, C("#5A3A26"))       # back of head / hair
        ellipse(cx, base - h*0.855, h*0.155, h*0.105, hat)     # beanie cap
        rrect(cx - h*0.155, base - h*0.875, h*0.31, h*0.05, 8, hat)  # beanie band
        circle(cx, base - h*0.97, h*0.052, CREAM)              # pompom
        line(cx - w*0.40, base - h*0.55, cx - w*0.52, base - h*0.22, h*0.09, coat_d)
        line(cx + w*0.40, base - h*0.55, cx + w*0.52, base - h*0.22, h*0.09, coat_d)
        circle(cx - w*0.52, base - h*0.20, h*0.05, scarf)      # mittens
        circle(cx + w*0.52, base - h*0.20, h*0.05, scarf)
        rect(cx - w*0.34, base - 6, w*0.26, 12, INK)           # boots
        rect(cx + w*0.08, base - 6, w*0.26, 12, INK)
    person(408, 856, 330, C("#E0A83C"), C("#C48F2A"), C("#7A4E9E"), C("#7A4E9E"))
    person(548, 892, 372, C("#3E7CB1"), C("#2F6391"), C("#D93A3A"), C("#FFD97A"))

    # melt-puddle trail behind the snowman (he shuffled in dripping)
    for (x, y, rx) in [(985, 952, 34), (930, 928, 26), (988, 902, 20)]:
        ellipse(x, y, rx, rx * 0.30, PUDDLE)

    # ---- THE SNOWMAN (big, centre-right) ----
    cx = 778
    ellipse(cx, 944, 225, 34, PUDDLE)                  # melt puddle
    ellipse(cx - 150, 958, 60, 14, PUDDLE)
    ellipse(cx + 165, 930, 52, 13, PUDDLE)
    ellipse(cx, 946, 190, 26, C("#8FC6E8"))
    # base + belly + head, soft blue shading on the right
    ellipse(cx, 812, 205, 142, SNOW)
    ellipse(cx + 92, 830, 118, 108, SNOW_SH)
    ellipse(cx, 812, 205, 142, SNOW) if False else None
    ellipse(cx - 28, 796, 168, 126, SNOW)
    circle(cx, 622, 158, SNOW)
    ellipse(cx + 74, 648, 92, 112, SNOW_SH)
    ellipse(cx - 30, 606, 124, 138, SNOW)
    circle(cx, 402, 126, SNOW)
    ellipse(cx + 58, 424, 72, 92, SNOW_SH)
    ellipse(cx - 26, 388, 96, 108, SNOW)
    # outlines (thin, friendly) via arcs on silhouette sides
    # coal buttons
    for (x, y) in [(cx - 6, 586), (cx - 2, 650), (cx + 2, 716)]:
        circle(x, y, 13, INK); circle(x - 4, y - 4, 4, C("#6B7B8C"))
    # stick arms: left reaches forward with coins, right hangs patiently
    line(cx - 124, 604, cx - 228, 492, 13, BROWN)
    line(cx - 228, 492, cx - 262, 462, 9, BROWN)
    line(cx - 228, 492, cx - 270, 500, 9, BROWN)
    line(cx + 132, 610, cx + 208, 688, 13, BROWN)
    line(cx + 208, 688, cx + 240, 664, 9, BROWN)
    line(cx + 208, 688, cx + 236, 714, 9, BROWN)
    # gold coins pinched in the forward twigs
    for (x, y) in [(cx - 276, 478), (cx - 246, 452)]:
        circle(x, y, 21, C("#F2C14E")); circle(x, y, 21, C("#F2C14E"))
        arc(x, y, 14, 14, 0, 360, 4, C("#C9962E"))
    # red scarf: wrap + flowing tail
    poly([(cx + 96, 512), (cx + 196, 548), (cx + 188, 664), (cx + 118, 640),
          (cx + 128, 566)], RED)
    for i in range(4):
        line(cx + 140 + i * 14, 648 - i * 2, cx + 138 + i * 14, 682, 7, RED_D)
    rrect(cx - 118, 486, 236, 58, 28, RED)
    rrect(cx - 118, 486, 236, 20, 10, C("#E85656"))
    for x in range(cx - 84, cx + 110, 42):
        rect(x, 494, 8, 42, C("#C22F2F"))
    # face: hopeful eyes looking left toward the steam
    for ex in (cx - 52, cx + 30):
        ellipse(ex, 382, 21, 26, C("#FFFFFF"))
        circle(ex - 11, 376, 11, INK)
        circle(ex - 15, 370, 4, C("#FFFFFF"))
    arc(cx - 54, 338, 26, 16, 200, 330, 8, INK)        # raised brows
    arc(cx + 30, 338, 26, 16, 210, 340, 8, INK)
    # drooping carrot nose pointing left toward coffee
    poly([(cx - 60, 410), (cx - 202, 460), (cx - 56, 434)], ORANGE)
    line(cx - 96, 426, cx - 92, 440, 6, C("#C95F10"))
    line(cx - 142, 440, cx - 138, 450, 6, C("#C95F10"))
    # small hopeful smile + rosy cheeks
    arc(cx - 34, 448, 30, 22, 15, 130, 7, INK)
    ellipse(cx - 88, 452, 26, 16, C("#F7A8A0"))
    ellipse(cx + 76, 448, 24, 15, C("#F7A8A0"))
    # sweat drop flying off his forehead + drip from chin
    poly([(cx + 104, 318), (cx + 88, 352), (cx + 120, 352)], C("#7FC4EC"))
    circle(cx + 104, 352, 16, C("#7FC4EC"))
    circle(cx + 98, 346, 5, C("#D6F0FF"))
    poly([(cx - 70, 500), (cx - 80, 528), (cx - 60, 528)], C("#7FC4EC"))
    circle(cx - 70, 528, 10, C("#7FC4EC"))
    # drip falling from belly to puddle, with splash
    poly([(cx - 150, 812), (cx - 162, 856), (cx - 138, 856)], C("#7FC4EC"))
    circle(cx - 150, 856, 12, C("#7FC4EC"))
    arc(cx - 150, 928, 30, 10, 180, 360, 6, C("#7FC4EC"))

    # dotted queue footprints on the floor, counter -> snowman
    for (x, y) in [(360, 900), (462, 926)]:
        ellipse(x, y, 18, 7, C("#85532F"))
        ellipse(x + 30, y + 13, 18, 7, C("#85532F"))

def downsample():
    out = bytearray(1024 * 1024 * 3)
    for y in range(1024):
        r0 = (2 * y) * W * 3; r1 = (2 * y + 1) * W * 3; o = y * 1024 * 3
        for x in range(1024):
            i0 = r0 + 6 * x; i1 = r1 + 6 * x; j = o + 3 * x
            out[j]     = (buf[i0] + buf[i0+3] + buf[i1] + buf[i1+3]) >> 2
            out[j + 1] = (buf[i0+1] + buf[i0+4] + buf[i1+1] + buf[i1+4]) >> 2
            out[j + 2] = (buf[i0+2] + buf[i0+5] + buf[i1+2] + buf[i1+5]) >> 2
    return bytes(out)

def write_png(path, rgb):
    raw = b"".join(b"\x00" + rgb[y*3072:(y+1)*3072] for y in range(1024))
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    d = os.path.dirname(os.path.abspath(path))
    os.makedirs(d, exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "/output/entry.png"
    draw()
    write_png(out, downsample())
