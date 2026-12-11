#!/usr/bin/env python3
"""One Image: The Fridge at 3 A.M.

Writes ONE PNG (1024x1024, under 1 MiB) to /output/entry.png: inside an
open fridge at 3 a.m., the milk stands guard in sunglasses, the
leftovers hold a meeting around a tiny table, and the cake — one bite
already gone, fork hidden behind its back — pretends it was never
touched. Pure standard library: a tiny rasterizer draws the scene and
zlib encodes the PNG, so the program runs anywhere Python 3 does.
"""

import math
import os
import struct
import zlib

W = H = 1024
px = bytearray(W * H * 3)


def set_px(x, y, color):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        px[i:i + 3] = bytes(color)


def blend_px(x, y, color, alpha):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        for c in range(3):
            px[i + c] = int(px[i + c] * (1 - alpha) + color[c] * alpha)


def rect(x0, y0, x1, y1, color):
    for y in range(max(0, y0), min(H, y1)):
        for x in range(max(0, x0), min(W, x1)):
            set_px(x, y, color)


def rrect(x0, y0, x1, y1, r, color):
    for y in range(y0, y1):
        for x in range(x0, x1):
            cx = min(max(x, x0 + r), x1 - r - 1)
            cy = min(max(y, y0 + r), y1 - r - 1)
            if (x - cx) ** 2 + (y - cy) ** 2 <= r * r:
                set_px(x, y, color)


def circle(cx, cy, r, color):
    for y in range(cy - r, cy + r + 1):
        for x in range(cx - r, cx + r + 1):
            if (x - cx) ** 2 + (y - cy) ** 2 <= r * r:
                set_px(x, y, color)


def ellipse(cx, cy, rx, ry, color, alpha=1.0):
    for y in range(cy - ry, cy + ry + 1):
        for x in range(cx - rx, cx + rx + 1):
            if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1:
                if alpha >= 1:
                    set_px(x, y, color)
                else:
                    blend_px(x, y, color, alpha)


def line(x0, y0, x1, y1, color, width=4):
    steps = max(abs(x1 - x0), abs(y1 - y0), 1)
    for s in range(steps + 1):
        x = int(x0 + (x1 - x0) * s / steps)
        y = int(y0 + (y1 - y0) * s / steps)
        circle(x, y, width // 2, color)


def polygon(points, color):
    ys = [p[1] for p in points]
    for y in range(min(ys), max(ys) + 1):
        nodes = []
        for i in range(len(points)):
            x0, y0 = points[i]
            x1, y1 = points[(i + 1) % len(points)]
            if (y0 <= y < y1) or (y1 <= y < y0):
                nodes.append(int(x0 + (y - y0) * (x1 - x0) / (y1 - y0)))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            rect(nodes[i], y, nodes[i + 1] + 1, y + 1, color)


def outline_rect(x0, y0, x1, y1, color, width=5):
    rect(x0, y0, x1, y0 + width, color)
    rect(x0, y1 - width, x1, y1, color)
    rect(x0, y0, x0 + width, y1, color)
    rect(x1 - width, y0, x1, y1, color)


# A tiny 5x7 bitmap font, just enough for the clock and the milk label.
FONT = {
    "3": ["01110", "10001", "00001", "00110", "00001", "10001", "01110"],
    ":": ["00000", "00110", "00110", "00000", "00110", "00110", "00000"],
    "0": ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    ".": ["00000", "00000", "00000", "00000", "00000", "00110", "00110"],
}


def text(x, y, s, color, scale=4):
    for ch in s:
        glyph = FONT.get(ch)
        if glyph:
            for row, bits in enumerate(glyph):
                for col, bit in enumerate(bits):
                    if bit == "1":
                        rect(x + col * scale, y + row * scale,
                             x + (col + 1) * scale, y + (row + 1) * scale,
                             color)
        x += 6 * scale


INK = (26, 24, 48)
WHITE = (255, 252, 240)


def eyes(cx, cy, gap=26, r=9, look=0):
    for dx in (-gap, gap):
        circle(cx + dx, cy, r + 4, WHITE)
        circle(cx + dx + look, cy, r - 2, INK)
        circle(cx + dx + look + 2, cy - 3, 2, WHITE)


def smile(cx, cy, r=16):
    for a in range(20, 161, 4):
        rad = math.radians(a)
        circle(int(cx + r * math.cos(rad)), int(cy + r * 0.7 * math.sin(rad)),
               3, INK)


def draw():
    # Night kitchen: deep blue wall, darker floor, a moonlit window.
    for y in range(H):
        t = y / H
        rect(0, y, W, y + 1,
             (int(16 + 22 * t), int(20 + 26 * t), int(52 + 40 * t)))
    rect(0, 880, W, H, (24, 22, 58))
    for x in range(0, W, 128):
        line(x, 880, x - 90, H, (38, 36, 82), 3)
    rrect(52, 92, 252, 322, 14, (10, 14, 44))
    outline_rect(52, 92, 252, 322, (70, 76, 130), 8)
    line(152, 92, 152, 322, (70, 76, 130), 6)
    line(52, 207, 252, 207, (70, 76, 130), 6)
    circle(108, 150, 30, (246, 238, 190))
    circle(122, 142, 26, (10, 14, 44))
    for sx, sy in [(196, 128), (220, 176), (84, 262), (206, 268), (120, 300)]:
        circle(sx, sy, 3, (220, 226, 255))
    # Wall clock reading 3:00 — the whole joke's timestamp.
    circle(150, 442, 76, (240, 236, 220))
    circle(150, 442, 76, INK)
    circle(150, 442, 68, (240, 236, 220))
    line(150, 442, 150, 392, INK, 7)
    line(150, 442, 196, 442, INK, 7)
    circle(150, 442, 8, (214, 64, 64))
    text(96, 548, "3:00", (190, 198, 240), 5)

    # Fridge glow spilling onto the floor.
    ellipse(590, 930, 360, 62, (255, 214, 130), 0.35)
    ellipse(590, 500, 330, 430, (255, 224, 150), 0.16)

    # Fridge body and open door (right, swung toward the viewer).
    rrect(286, 64, 842, 946, 26, (52, 58, 96))
    rrect(306, 84, 822, 926, 20, (255, 243, 205))
    polygon([(842, 96), (972, 170), (972, 880), (842, 946)], (74, 82, 128))
    polygon([(856, 140), (948, 196), (948, 838), (856, 900)],
            (255, 236, 190))
    for sy in (330, 560, 790):
        line(862, sy, 942, sy + 42, (196, 168, 110), 8)
    # Bottles in the door, asleep (closed-eye curves).
    for bx, by, col in [(884, 238, (220, 70, 60)), (916, 252, (240, 170, 60)),
                        (884, 468, (90, 170, 90)), (916, 482, (120, 110, 220))]:
        rrect(bx, by, bx + 30, by + 74, 8, col)
        rect(bx + 8, by - 14, bx + 22, by, INK)
        line(bx + 6, by + 34, bx + 12, by + 38, INK, 3)
        line(bx + 18, by + 38, bx + 24, by + 34, INK, 3)

    # Interior back wall shading and shelves.
    rect(306, 84, 822, 926, (255, 243, 205))
    ellipse(564, 150, 240, 70, (255, 255, 235), 0.8)
    for sy in (348, 586, 812):
        rect(322, sy, 806, sy + 14, (214, 190, 140))
        rect(322, sy + 14, 806, sy + 20, (180, 154, 104))

    # --- Top shelf: the milk stands guard. ---
    # Egg carton with peeking eyes, left.
    rrect(340, 282, 486, 348, 10, (226, 205, 170))
    outline_rect(340, 282, 486, 348, (170, 146, 108), 5)
    for ex in (372, 413, 454):
        ellipse(ex, 282, 17, 22, (250, 246, 235))
    eyes(413, 314, 22, 7, look=3)
    # Milk carton, centre: gable top, sunglasses, crossed arms, badge.
    polygon([(540, 150), (610, 108), (680, 150)], (240, 240, 248))
    rrect(540, 150, 680, 348, 8, (250, 250, 252))
    outline_rect(540, 150, 680, 348, (150, 160, 190), 5)
    rect(540, 150, 680, 196, (64, 120, 220))
    text(566, 160, "MILK", WHITE, 4)
    # Sunglasses.
    rrect(556, 216, 602, 246, 10, INK)
    rrect(618, 216, 664, 246, 10, INK)
    line(602, 228, 618, 228, INK, 6)
    line(556, 224, 542, 214, INK, 5)
    line(664, 224, 678, 214, INK, 5)
    line(566, 240, 584, 220, (120, 140, 180), 4)
    line(628, 240, 646, 220, (120, 140, 180), 4)
    # Stern flat mouth and crossed arms.
    line(592, 272, 628, 272, INK, 6)
    line(548, 316, 672, 288, (64, 120, 220), 15)
    line(548, 288, 672, 316, (50, 100, 196), 15)
    circle(548, 316, 11, WHITE)
    circle(672, 316, 11, WHITE)
    # Sheriff badge.
    circle(648, 262, 13, (250, 196, 60))
    circle(648, 262, 6, (214, 150, 30))
    # Jam jar saluting, right.
    rrect(716, 238, 796, 348, 12, (206, 52, 74))
    rect(712, 218, 800, 242, (250, 196, 60))
    eyes(756, 282, 18, 7, look=-4)
    smile(756, 296, 12)
    line(796, 268, 820, 232, INK, 7)
    circle(822, 228, 9, (206, 52, 74))

    # --- Middle shelf: the leftovers hold a meeting. ---
    # Tiny round table with a crumb agenda.
    ellipse(564, 512, 108, 30, (150, 104, 66))
    ellipse(564, 504, 108, 30, (186, 136, 88))
    rect(552, 512, 576, 574, (120, 82, 50))
    ellipse(564, 578, 52, 12, (120, 82, 50))
    rrect(532, 478, 596, 502, 4, WHITE)
    for i, wdt in enumerate((44, 34, 40)):
        rect(542, 484 + i * 7, 542 + wdt, 487 + i * 7, (150, 150, 170))
    circle(564, 470, 7, (214, 64, 64))
    # Three leftover tubs around the table, mid-discussion.
    tubs = [(392, 452, (96, 178, 120), 4), (564, 408, (240, 150, 70), 0),
            (724, 452, (110, 140, 230), -4)]
    for cx, cy, col, look in tubs:
        polygon([(cx - 62, cy), (cx + 62, cy), (cx + 50, cy + 104),
                 (cx - 50, cy + 104)], col)
        rrect(cx - 68, cy - 20, cx + 68, cy + 4, 8, (245, 245, 245))
        outline_rect(cx - 68, cy - 20, cx + 68, cy + 4, (170, 170, 185), 4)
        eyes(cx, cy + 42, 20, 8, look=look)
        smile(cx, cy + 56, 13)
        # Little arms gesturing at the agenda.
        side = 1 if cx < 564 else -1
        if cx != 564:
            line(cx + side * 56, cy + 70, cx + side * 96, cy + 46, INK, 7)
            circle(cx + side * 98, cy + 44, 8, col)
    # Second pass: redraw the table in FRONT of the middle tub so the
    # meeting reads at thumbnail size — three tubs around one table,
    # with the crumb agenda on top where everyone can see it.
    ellipse(564, 540, 116, 30, (150, 104, 66))
    ellipse(564, 532, 116, 30, (196, 146, 94))
    rect(552, 540, 576, 580, (120, 82, 50))
    rrect(528, 506, 600, 532, 4, WHITE)
    for i, wdt in enumerate((50, 38, 46)):
        rect(538, 512 + i * 7, 538 + wdt, 515 + i * 7, (150, 150, 170))
    circle(564, 498, 7, (214, 64, 64))
    # Speech bubble over the meeting.
    ellipse(700, 392, 62, 34, WHITE)
    polygon([(664, 416), (640, 444), (686, 422)], WHITE)
    for dx in (-30, 0, 30):
        circle(700 + dx, 392, 7, INK)
    # Pizza slice leaning in, listening.
    polygon([(356, 586), (316, 470), (404, 478)], (250, 206, 110))
    line(316, 470, 404, 478, (196, 128, 64), 16)
    for cx, cy in [(352, 500), (344, 532), (368, 520)]:
        circle(cx, cy, 11, (206, 64, 54))
    eyes(356, 548, 13, 6, look=3)

    # --- Bottom shelf: the cake pretends it was never touched. ---
    # Cake stand and cake with a bite taken out of the top corner.
    ellipse(520, 800, 168, 24, (170, 180, 205))
    rect(506, 762, 534, 800, (150, 160, 190))
    rrect(382, 648, 658, 766, 14, (250, 214, 226))
    rect(382, 648, 658, 690, (255, 244, 248))
    for dx in range(398, 650, 42):
        circle(dx, 690, 13, (255, 244, 248))
    rect(382, 724, 658, 738, (238, 150, 180))
    # The bite: three overlapping circles of fridge-cream colour,
    # enlarged on the second pass so the missing corner reads clearly.
    for bx, by, br in [(652, 652, 42), (614, 634, 30), (660, 694, 30),
                       (628, 668, 26)]:
        circle(bx, by, br, (255, 243, 205))
    # Cherries, one suspiciously missing its pair.
    circle(440, 640, 17, (206, 40, 60))
    circle(434, 634, 5, WHITE)
    line(440, 626, 452, 606, (80, 140, 80), 4)
    # Guilty sideways eyes and a too-innocent whistle mouth.
    eyes(500, 706, 30, 10, look=6)
    circle(500, 742, 8, INK)
    circle(500, 742, 4, (250, 214, 226))
    # Fork hidden behind its back on the left, tines peeking out —
    # moved on the second pass so it no longer looks like the pickle
    # jar is holding it.
    line(388, 748, 352, 682, (150, 160, 180), 9)
    for i in range(4):
        line(340 + i * 9, 688 - i * 2, 334 + i * 9, 654 - i * 2,
             (150, 160, 180), 5)
    # Crumb trail leading away from the cake.
    for cx, cy, r in [(676, 792, 7), (706, 802, 5), (732, 790, 6),
                      (700, 776, 4), (752, 802, 4)]:
        circle(cx, cy, r, (226, 180, 120))
    # Pickle jar witness, pointing at the cake.
    rrect(716, 668, 800, 812, 14, (150, 200, 130))
    rect(712, 646, 804, 672, (90, 140, 90))
    ellipse(742, 730, 13, 34, (86, 150, 70))
    ellipse(776, 738, 13, 30, (86, 150, 70))
    eyes(758, 706, 18, 7, look=-5)
    line(744, 734, 772, 734, INK, 5)
    line(716, 756, 676, 736, INK, 7)
    circle(672, 734, 8, (150, 200, 130))

    # Crisper drawer line under the bottom shelf.
    outline_rect(340, 832, 788, 910, (206, 182, 132), 5)
    line(500, 856, 628, 856, (180, 154, 104), 8)
    # Carrot tops poking out of the crisper, watching.
    for cx in (420, 452):
        line(cx, 856, cx - 8, 822, (80, 160, 80), 6)
        line(cx, 856, cx + 10, 824, (80, 160, 80), 6)
    eyes(436, 882, 16, 6, look=4)

    # The cat, silhouetted in the doorway light, has seen everything.
    ellipse(150, 918, 74, 52, (12, 12, 34))
    circle(196, 856, 40, (12, 12, 34))
    polygon([(168, 830), (176, 792), (196, 824)], (12, 12, 34))
    polygon([(206, 822), (228, 792), (232, 832)], (12, 12, 34))
    for dx in (-14, 14):
        ellipse(196 + dx, 856, 6, 10, (250, 214, 90))
    for a in range(-40, 130, 6):
        rad = math.radians(a)
        circle(int(96 + 62 * math.cos(rad)), int(900 - 46 * math.sin(rad)),
               9, (12, 12, 34))


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw.extend(px[y * W * 3:(y + 1) * W * 3])

    def chunk(tag, data):
        body = tag + data
        return (struct.pack(">I", len(data)) + body +
                struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    if len(png) > 1024 * 1024:
        raise SystemExit(f"entry.png would be {len(png)} bytes, over 1 MiB")
    with open(path, "wb") as f:
        f.write(png)
    os.chmod(path, 0o644)
    return len(png)


def main():
    draw()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "entry.png")
    size = write_png(out_path)
    print(f"wrote {W}x{H} PNG ({size} bytes) to {out_path}")


if __name__ == "__main__":
    main()
