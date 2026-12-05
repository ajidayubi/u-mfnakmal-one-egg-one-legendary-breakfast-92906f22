#!/usr/bin/env python3
"""One Egg, One Legendary Breakfast.

A zero-dependency Python 3 program. It draws, with a small built-in
rasterizer, one plated breakfast made from a single egg and plain kitchen
ingredients -- a sunny-side-up egg on a white plate with toast, tomato,
avocado and a cup of coffee on a wooden table -- and writes it as a PNG
to $MAKEFUN_OUTPUT_DIR/entry.png (default /output/entry.png).

Everything is computed in this file: no input files, no network, no
randomness, no time, no third-party library. The PNG encoder uses only
the standard library (zlib + struct). The picture is deterministic:
every run writes the same bytes.
"""

import binascii
import os
import struct
import sys
import zlib

W = 768
H = 768
MAX_BYTES = 1048576


class Canvas:
    """A plain RGB canvas with row-span fills and simple alpha blending."""

    def __init__(self, width, height):
        self.w = width
        self.h = height
        self.px = bytearray(width * height * 3)

    def _off(self, x, y):
        return (y * self.w + x) * 3

    def span(self, y, x0, x1, color):
        """Fill pixels [x0, x1) on row y with an opaque color."""
        if y < 0 or y >= self.h:
            return
        x0 = max(0, x0)
        x1 = min(self.w, x1)
        if x1 <= x0:
            return
        row = bytes(color) * (x1 - x0)
        o = self._off(x0, y)
        self.px[o:o + len(row)] = row

    def span_alpha(self, y, x0, x1, color, alpha):
        """Blend pixels [x0, x1) on row y toward color by alpha (0..1)."""
        if y < 0 or y >= self.h or alpha <= 0:
            return
        x0 = max(0, x0)
        x1 = min(self.w, x1)
        if x1 <= x0:
            return
        inv = 1.0 - alpha
        for x in range(x0, x1):
            o = self._off(x, y)
            for c in range(3):
                self.px[o + c] = int(self.px[o + c] * inv + color[c] * alpha)

    def rect(self, x0, y0, x1, y1, color):
        for y in range(y0, y1):
            self.span(y, x0, x1, color)

    def disc(self, cx, cy, r, color, alpha=1.0):
        """Fill a circle; alpha < 1 blends instead of replacing."""
        r2 = r * r
        for y in range(cy - r, cy + r + 1):
            dy = y - cy
            dx2 = r2 - dy * dy
            if dx2 < 0:
                continue
            dx = int(dx2 ** 0.5)
            if alpha >= 1.0:
                self.span(y, cx - dx, cx + dx + 1, color)
            else:
                self.span_alpha(y, cx - dx, cx + dx + 1, color, alpha)

    def ellipse(self, cx, cy, rx, ry, color, alpha=1.0):
        for y in range(cy - ry, cy + ry + 1):
            dy = (y - cy) / float(ry)
            rest = 1.0 - dy * dy
            if rest < 0:
                continue
            dx = int(rx * (rest ** 0.5))
            if alpha >= 1.0:
                self.span(y, cx - dx, cx + dx + 1, color)
            else:
                self.span_alpha(y, cx - dx, cx + dx + 1, color, alpha)

    def polygon(self, points, color):
        """Scanline-fill a polygon given as [(x, y), ...]."""
        ys = [p[1] for p in points]
        for y in range(min(ys), max(ys) + 1):
            xs = []
            n = len(points)
            for i in range(n):
                x0, y0 = points[i]
                x1, y1 = points[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / float(y1 - y0))
            if len(xs) >= 2:
                xs.sort()
                self.span(y, int(xs[0]), int(xs[-1]) + 1, color)

    def vgrad(self, y0, y1, top, bottom):
        """Vertical gradient band between rows y0..y1."""
        for y in range(y0, y1):
            t = (y - y0) / float(max(1, y1 - y0 - 1))
            color = tuple(int(top[c] + (bottom[c] - top[c]) * t) for c in range(3))
            self.span(y, 0, self.w, color)


def draw():
    c = Canvas(W, H)
    # Wooden table: warm brown gradient with plank seams.
    c.vgrad(0, H, (176, 124, 74), (146, 98, 54))
    for seam_y in (192, 384, 576):
        c.span(seam_y, 0, W, (120, 78, 40))
        c.span(seam_y + 1, 0, W, (120, 78, 40))
        c.span(seam_y + 2, 0, W, (196, 146, 92))
    # Soft shadow under the plate.
    c.ellipse(384, 452, 305, 262, (90, 56, 26), alpha=0.28)
    # Plate: rim, then inner well.
    c.ellipse(384, 430, 298, 256, (232, 224, 208))
    c.ellipse(384, 430, 272, 232, (253, 252, 246))
    c.ellipse(384, 430, 268, 228, (240, 236, 226))
    # Fork on the left, knife on the right (outside the plate rim).
    c.polygon([(58, 330), (78, 330), (74, 560), (62, 560)], (196, 198, 200))
    c.polygon([(58, 330), (66, 330), (66, 380), (58, 380)], (196, 198, 200))
    c.polygon([(70, 330), (78, 330), (78, 380), (70, 380)], (196, 198, 200))
    c.polygon([(690, 330), (706, 330), (702, 560), (694, 560)], (210, 212, 214))
    # Toast: two golden triangles at the lower left of the plate.
    c.polygon([(150, 560), (292, 596), (196, 694)], (184, 122, 46))
    c.polygon([(162, 566), (282, 596), (202, 682)], (246, 214, 138))
    c.polygon([(210, 600), (330, 540), (330, 690)], (184, 122, 46))
    c.polygon([(222, 600), (318, 552), (318, 678)], (246, 214, 138))
    # Avocado slices fanning at the upper right of the plate.
    c.ellipse(540, 330, 78, 30, (124, 179, 66))
    c.ellipse(540, 330, 62, 20, (188, 214, 122))
    c.ellipse(556, 306, 78, 30, (124, 179, 66))
    c.ellipse(556, 306, 62, 20, (188, 214, 122))
    # Tomato halves at the lower right of the plate.
    c.disc(548, 540, 40, (214, 48, 38))
    c.disc(548, 540, 30, (232, 84, 66))
    c.disc(548, 540, 10, (244, 150, 120))
    c.disc(612, 496, 34, (214, 48, 38))
    c.disc(612, 496, 25, (232, 84, 66))
    c.disc(612, 496, 8, (244, 150, 120))
    # The egg white: one sunny-side-up egg, a blobby white.
    for cx, cy, r in ((384, 420, 118), (296, 372, 56), (472, 372, 50),
                      (452, 486, 58), (312, 482, 46)):
        c.disc(cx, cy, r, (255, 253, 245))
    # Crisped edge flecks on the white.
    c.disc(300, 350, 12, (238, 226, 196))
    c.disc(478, 470, 10, (238, 226, 196))
    # The yolk: glossy orange, lit from the upper left.
    c.disc(392, 420, 64, (245, 158, 0))
    c.disc(392, 420, 52, (255, 179, 0))
    c.disc(388, 414, 40, (255, 196, 40))
    c.ellipse(368, 396, 20, 12, (255, 232, 140), alpha=0.85)
    # Parsley sprinkled over the plate.
    for cx, cy in ((330, 330), (470, 330), (300, 470), (520, 470),
                   (420, 330), (350, 540), (500, 540)):
        c.disc(cx, cy, 5, (46, 125, 50))
    # Coffee cup, top right, with steam.
    c.ellipse(636, 158, 62, 46, (90, 56, 26), alpha=0.25)
    c.polygon([(588, 108), (684, 108), (676, 208), (596, 208)], (250, 248, 244))
    c.ellipse(636, 108, 48, 12, (250, 248, 244))
    c.ellipse(636, 110, 40, 9, (111, 78, 55))
    c.ellipse(636, 110, 40, 9, (140, 98, 66), alpha=0.5)
    for t in range(0, 60, 6):
        c.disc(622 + int(8 * (1 - t / 60.0) * ((t // 12) % 2 * 2 - 1)), 96 - t, 5,
               (255, 255, 255), alpha=0.45)
        c.disc(652 + int(8 * (1 - t / 60.0) * ((t // 12 + 1) % 2 * 2 - 1)), 96 - t, 5,
               (255, 255, 255), alpha=0.45)
    return c


def png_bytes(canvas):
    def chunk(kind, data):
        out = struct.pack(">I", len(data)) + kind + data
        return out + struct.pack(">I", binascii.crc32(kind + data) & 0xFFFFFFFF)

    raw = bytearray()
    for y in range(canvas.h):
        raw.append(0)
        raw += canvas.px[y * canvas.w * 3:(y + 1) * canvas.w * 3]
    ihdr = struct.pack(">IIBBBBB", canvas.w, canvas.h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 6))
            + chunk(b"IEND", b""))


def main():
    canvas = draw()
    data = png_bytes(canvas)
    if len(data) > MAX_BYTES:
        raise RuntimeError("entry.png is %d bytes, over the 1 MiB gate" % len(data))
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(data)
    with open(path, "rb") as f:
        raw = f.read()
    if raw != data:
        raise RuntimeError("entry.png did not round-trip byte for byte")
    # Gate check on the written file: a whole PNG, 768x768, at most 1 MiB.
    if not raw.startswith(b"\x89PNG\r\n\x1a\n"):
        raise RuntimeError("entry.png is not a PNG")
    w, h = struct.unpack(">II", raw[16:24])
    if (w, h) != (W, H):
        raise RuntimeError("entry.png is %dx%d, expected %dx%d" % (w, h, W, H))
    if len(raw) > MAX_BYTES:
        raise RuntimeError("entry.png is %d bytes, over the 1 MiB gate" % len(raw))
    print("entry.png: %dx%d, %d bytes" % (W, H, len(data)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
