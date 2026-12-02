#!/usr/bin/env python3
"""Generate the avocados wallpapers: soft 'bloom' gradients, 1280x720 24-bit BMP (stdlib only)."""
import math
import os
import struct
import sys

W, H = 1280, 720

# Each theme: base colour (top-left, bottom-right) and a list of glowing blobs
# (cx, cy, radius_x, radius_y, angle_deg, (r, g, b), strength)
THEMES = {
    "bloom-green": ((8, 22, 16), (14, 40, 30), [
        (0.70, 0.55, 0.42, 0.16, -28, (120, 214, 70), 0.95),
        (0.62, 0.62, 0.30, 0.10, -30, (212, 240, 120), 0.70),
        (0.30, 0.25, 0.30, 0.22, 20, (30, 140, 110), 0.65),
        (0.88, 0.20, 0.22, 0.14, 40, (60, 170, 90), 0.45),
    ]),
    "bloom-dusk": ((14, 12, 34), (30, 20, 50), [
        (0.35, 0.60, 0.40, 0.15, 25, (170, 110, 230), 0.90),
        (0.45, 0.66, 0.28, 0.08, 22, (250, 160, 190), 0.65),
        (0.80, 0.25, 0.28, 0.20, -20, (70, 120, 230), 0.60),
        (0.15, 0.20, 0.20, 0.16, 0, (110, 70, 190), 0.50),
    ]),
    "bloom-light": ((196, 226, 214), (232, 244, 226), [
        (0.60, 0.50, 0.45, 0.17, -25, (126, 204, 96), 0.80),
        (0.55, 0.58, 0.32, 0.10, -28, (250, 252, 190), 0.80),
        (0.20, 0.25, 0.28, 0.20, 15, (110, 200, 220), 0.60),
        (0.90, 0.15, 0.22, 0.14, 30, (250, 220, 150), 0.50),
    ]),
    "bloom-ember": ((24, 12, 10), (44, 18, 14), [
        (0.60, 0.52, 0.42, 0.15, -22, (240, 110, 60), 0.90),
        (0.52, 0.58, 0.30, 0.09, -25, (255, 200, 110), 0.70),
        (0.18, 0.30, 0.30, 0.20, 18, (170, 50, 70), 0.55),
        (0.88, 0.22, 0.22, 0.14, 35, (230, 150, 70), 0.40),
    ]),
}


def render(theme):
    c0, c1, blobs = theme
    prepared = []
    for cx, cy, rx, ry, ang, col, st in blobs:
        a = math.radians(ang)
        prepared.append((cx * W, cy * H, rx * W, ry * H, math.cos(a), math.sin(a), col, st))
    rows = []
    for y in range(H - 1, -1, -1):  # BMP rows are stored bottom-up
        row = bytearray()
        for x in range(W):
            t = (x / W) * 0.5 + (y / H) * 0.5
            r = c0[0] + (c1[0] - c0[0]) * t
            g = c0[1] + (c1[1] - c0[1]) * t
            b = c0[2] + (c1[2] - c0[2]) * t
            for bx, by, rx, ry, ca, sa, col, st in prepared:
                dx, dy = x - bx, y - by
                u = (dx * ca + dy * sa) / rx
                v = (-dx * sa + dy * ca) / ry
                k = math.exp(-(u * u + v * v)) * st
                if k > 0.002:
                    r += (col[0] - r) * k
                    g += (col[1] - g) * k
                    b += (col[2] - b) * k
            row += bytes((min(255, int(b)), min(255, int(g)), min(255, int(r))))
        rows.append(bytes(row))
    return b"".join(rows)


def write_bmp(path, data):
    header = b"BM" + struct.pack("<IHHI", 54 + len(data), 0, 0, 54)
    header += struct.pack("<IiiHHIIiiII", 40, W, H, 1, 24, 0, len(data), 2835, 2835, 0, 0)
    with open(path, "wb") as f:
        f.write(header + data)


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "build/wallpapers"
    os.makedirs(out, exist_ok=True)
    for name, theme in THEMES.items():
        write_bmp(os.path.join(out, name + ".bmp"), render(theme))
        print("wrote", os.path.join(out, name + ".bmp"))


if __name__ == "__main__":
    main()
