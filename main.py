#!/usr/bin/env python3
"""Night Shift Operator - retro-futuristic mission patch (pure stdlib)."""
import os, math, struct, zlib

W = H = 1024
NAVY   = (10, 26, 54)
NAVY2  = (16, 42, 82)
CREAM  = (246, 234, 205)
ORANGE = (244, 114, 32)
TEAL   = (28, 178, 166)
DARK   = (7, 18, 38)
GOLD   = (248, 190, 64)

buf = bytearray(W * H * 3)

def px(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i:i+3] = bytes(c)

def span(x0, x1, y, c):
    x0 = max(0, x0); x1 = min(W - 1, x1)
    if x1 < x0 or not (0 <= y < H):
        return
    i = (y * W + x0) * 3
    buf[i:i + (x1 - x0 + 1) * 3] = bytes(c) * (x1 - x0 + 1)

def rect(x0, y0, x1, y1, c):
    for y in range(y0, y1 + 1):
        span(x0, x1, y, c)

def circle(cx, cy, r, c):
    for y in range(cy - r, cy + r + 1):
        dy = y - cy
        dx = int(math.sqrt(max(0, r * r - dy * dy)))
        span(cx - dx, cx + dx, y, c)

def ring(cx, cy, r, thick, c):
    for y in range(cy - r, cy + r + 1):
        dy = y - cy
        dxo = math.sqrt(max(0, r * r - dy * dy))
        ri = r - thick
        dxi = math.sqrt(max(0, ri * ri - dy * dy)) if abs(dy) < ri else 0
        span(cx - int(dxo), cx - int(dxi), y, c)
        span(cx + int(dxi), cx + int(dxo), y, c)

def rrect(x0, y0, x1, y1, rad, c):
    rect(x0 + rad, y0, x1 - rad, y1, c)
    rect(x0, y0 + rad, x1, y1 - rad, c)
    for cx, cy in ((x0 + rad, y0 + rad), (x1 - rad, y0 + rad),
                   (x0 + rad, y1 - rad), (x1 - rad, y1 - rad)):
        circle(cx, cy, rad, c)

def poly(pts, c):
    ys = [p[1] for p in pts]
    for y in range(min(ys), max(ys) + 1):
        xs = []
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(int(math.ceil(xs[i])), int(math.floor(xs[i + 1])), y, c)

def line(x0, y0, x1, y1, thick, c):
    steps = max(abs(x1 - x0), abs(y1 - y0), 1)
    r = thick // 2
    for i in range(steps + 1):
        circle(int(x0 + (x1 - x0) * i / steps),
               int(y0 + (y1 - y0) * i / steps), r, c)

def star4(cx, cy, r, c):
    w = max(3, r // 4)
    poly([(cx, cy - r), (cx + w, cy - w), (cx + r, cy), (cx + w, cy + w),
          (cx, cy + r), (cx - w, cy + w), (cx - r, cy), (cx - w, cy - w)], c)

FONT = {
 'A': [".###.","#...#","#...#","#####","#...#","#...#","#...#"],
 'C': [".####","#....","#....","#....","#....","#....",".####"],
 'E': ["#####","#....","#....","####.","#....","#....","#####"],
 'F': ["#####","#....","#....","####.","#....","#....","#...."],
 'G': [".####","#....","#....","#.###","#...#","#...#",".###."],
 'H': ["#...#","#...#","#...#","#####","#...#","#...#","#...#"],
 'I': ["#####","..#..","..#..","..#..","..#..","..#..","#####"],
 'M': ["#...#","##.##","#.#.#","#.#.#","#...#","#...#","#...#"],
 'N': ["#...#","##..#","#.#.#","#.#.#","#..##","#..##","#...#"],
 'O': [".###.","#...#","#...#","#...#","#...#","#...#",".###."],
 'P': ["####.","#...#","#...#","####.","#....","#....","#...."],
 'R': ["####.","#...#","#...#","####.","#.#..","#..#.","#...#"],
 'S': [".####","#....","#....",".###.","....#","....#","####."],
 'T': ["#####","..#..","..#..","..#..","..#..","..#..","..#.."],
 'U': ["#...#","#...#","#...#","#...#","#...#","#...#",".###."],
 '0': [".###.","#..##","#.#.#","##..#","#...#","#...#",".###."],
 '3': ["####.","....#","....#",".###.","....#","....#","####."],
 ':': [".....","..#..","..#..",".....","..#..","..#..","....."],
 '.': [".....",".....",".....",".....",".....","..#..","..#.."],
 ' ': ["....."] * 7,
}

def text(s, cx, y, scale, c, tracking=None):
    if tracking is None:
        tracking = scale
    cw = 5 * scale + tracking
    total = cw * len(s) - tracking
    x = cx - total // 2
    for ch in s:
        glyph = FONT[ch]
        for row, line_s in enumerate(glyph):
            for col, bit in enumerate(line_s):
                if bit == '#':
                    rect(x + col * scale, y + row * scale,
                         x + col * scale + scale + 1,
                         y + row * scale + scale + 1, c)
        x += cw
    return total

def draw():
    rect(0, 0, W - 1, H - 1, NAVY)
    # sparse background stars (deterministic)
    for i in range(90):
        x = (i * 173 + 41) % W
        y = (i * 271 + 97) % H
        if math.hypot(x - 512, y - 432) > 392:
            circle(x, y, 2 if i % 3 else 3, (90, 120, 170))

    # ---- badge ----
    cx, cy = 512, 432
    circle(cx, cy, 372, ORANGE)
    circle(cx, cy, 356, CREAM)
    circle(cx, cy, 338, NAVY2)
    # stitch dashes
    for deg in range(0, 360, 6):
        a = math.radians(deg)
        circle(int(cx + 322 * math.cos(a)), int(cy + 322 * math.sin(a)), 4, CREAM)

    # halftone dots low inside badge
    for row in range(6):
        for col in range(16):
            x = 272 + col * 32 + (16 if row % 2 else 0)
            y = 668 + row * 22
            if math.hypot(x - cx, y - cy) < 315:
                circle(x, y, 3, (38, 74, 128))

    # crescent moon, upper left
    circle(338, 268, 104, GOLD)
    circle(382, 240, 92, NAVY2)
    star4(452, 196, 26, CREAM)
    star4(688, 238, 20, CREAM)
    star4(716, 356, 15, GOLD)
    star4(296, 452, 16, CREAM)

    # orbit ring behind robot (tilted ellipse, stamped)
    for deg in range(0, 360):
        a = math.radians(deg)
        ex = 300 * math.cos(a); ey = 92 * math.sin(a)
        ca, sa = math.cos(-0.32), math.sin(-0.32)
        x = int(cx + ex * ca - ey * sa); y = int(448 + ex * sa + ey * ca)
        if math.hypot(x - cx, y - cy) < 330:
            circle(x, y, 7, TEAL)
    circle(782, 340, 17, ORANGE)   # orbiting satellite dot
    circle(782, 340, 17, ORANGE)
    ring(782, 340, 17, 5, CREAM)

    # ---- robot operator head ----
    # antenna
    line(512, 300, 512, 218, 14, CREAM)
    circle(512, 204, 24, ORANGE)
    ring(512, 204, 24, 6, CREAM)
    # ear cups / headset
    rrect(330, 408, 392, 540, 28, ORANGE)
    rrect(632, 408, 694, 540, 28, ORANGE)
    rect(348, 452, 374, 496, CREAM)
    rect(650, 452, 676, 496, CREAM)
    # head shell
    rrect(380, 292, 644, 604, 72, CREAM)
    rrect(380, 292, 644, 604, 72, CREAM)
    # face visor
    rrect(416, 348, 608, 528, 56, DARK)
    # glowing eyes
    circle(478, 432, 27, GOLD)
    circle(546, 432, 27, GOLD)
    circle(478, 432, 11, ORANGE)
    circle(546, 432, 11, ORANGE)
    circle(468, 420, 6, CREAM)
    circle(536, 420, 6, CREAM)
    # headset microphone boom (operator cue)
    line(668, 512, 624, 556, 12, ORANGE)
    line(624, 556, 572, 540, 12, ORANGE)
    circle(564, 538, 15, ORANGE)
    ring(564, 538, 15, 5, CREAM)
    # mouth grille
    for i in range(5):
        rect(478 + i * 18, 486, 488 + i * 18, 508, TEAL)
    # forehead lamp strip
    rrect(462, 312, 562, 334, 11, TEAL)
    # chin / collar
    poly([(452, 604), (572, 604), (612, 664), (412, 664)], TEAL)
    poly([(488, 604), (536, 604), (512, 644)], ORANGE)

    # ---- banner ----
    poly([(150, 622), (874, 622), (838, 736), (186, 736)], ORANGE)
    poly([(150, 622), (214, 622), (196, 736), (186, 736)], (196, 78, 18))
    poly([(874, 622), (810, 622), (828, 736), (838, 736)], (196, 78, 18))
    rect(186, 622, 838, 634, CREAM)
    rect(186, 724, 838, 736, CREAM)
    text("NIGHT SHIFT", 512, 646, 10, NAVY)

    # ---- titles below badge ----
    text("OPERATOR", 512, 838, 11, CREAM, tracking=16)
    rect(282, 928, 442, 936, ORANGE)
    rect(582, 928, 742, 936, ORANGE)
    star4(512, 932, 14, GOLD)
    text("AUTONOMOUS UNIT 03:00", 512, 956, 4, TEAL, tracking=6)

def png_bytes():
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += buf[y * stride:(y + 1) * stride]
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))

def main():
    draw()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "entry.png"), "wb") as f:
        f.write(png_bytes())

if __name__ == "__main__":
    main()
