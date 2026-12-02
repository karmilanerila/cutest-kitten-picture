"""Cutest Kitten Picture Showdown — procedural kitten picture.

Draws, with the Python standard library only, one 1024x1024 PNG:
a tiny ginger kitten asleep inside a single oversized knitted mitten,
mid-yawn, one little paw draped over the cuff, in warm window light.
No network, no external files, no third-party libraries.
Writes the image to $MAKEFUN_OUTPUT_DIR/entry.png (default /output).
"""

import math
import os
import random
import struct
import zlib

W = 1024
H = 1024


# ---------------------------------------------------------------- pixels
class Canvas:
    def __init__(self, w, h):
        self.w = w
        self.h = h
        self.px = bytearray(w * h * 3)

    def set(self, x, y, rgb):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i] = rgb[0]
            self.px[i + 1] = rgb[1]
            self.px[i + 2] = rgb[2]

    def get(self, x, y):
        i = (y * self.w + x) * 3
        return self.px[i], self.px[i + 1], self.px[i + 2]

    def blend(self, x, y, rgb, a):
        """Blend rgb over the pixel with coverage a in [0, 1]."""
        if not (0 <= x < self.w and 0 <= y < self.h) or a <= 0.0:
            return
        if a >= 1.0:
            self.set(x, y, rgb)
            return
        i = (y * self.w + x) * 3
        self.px[i] = int(self.px[i] * (1 - a) + rgb[0] * a)
        self.px[i + 1] = int(self.px[i + 1] * (1 - a) + rgb[1] * a)
        self.px[i + 2] = int(self.px[i + 2] * (1 - a) + rgb[2] * a)

    def disc(self, cx, cy, r, rgb, squash=1.0):
        """Anti-aliased filled ellipse (ry = r * squash)."""
        x0 = max(0, int(cx - r - 2))
        x1 = min(self.w - 1, int(cx + r + 2))
        y0 = max(0, int(cy - r * squash - 2))
        y1 = min(self.h - 1, int(cy + r * squash + 2))
        for y in range(y0, y1 + 1):
            dy = (y - cy) / (r * squash)
            if abs(dy) > 1.0:
                continue
            half = r * math.sqrt(max(0.0, 1.0 - dy * dy))
            for x in range(x0, x1 + 1):
                dx = abs(x - cx)
                if dx <= half - 0.7:
                    self.set(x, y, rgb)
                elif dx <= half + 0.7:
                    a = max(0.0, min(1.0, (half + 0.7 - dx) / 1.4))
                    self.blend(x, y, rgb, a)

    def hline(self, x0, x1, y, rgb):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, x0)
        x1 = min(self.w - 1, x1)
        for x in range(x0, x1 + 1):
            self.set(x, y, rgb)

    def line(self, x0, y0, x1, y1, rgb, width=1):
        steps = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
        for s in range(steps + 1):
            t = s / max(1, steps)
            x = int(x0 + (x1 - x0) * t)
            y = int(y0 + (y1 - y0) * t)
            r = width // 2
            for dy in range(-r, r + 1):
                for dx in range(-r, r + 1):
                    if dx * dx + dy * dy <= r * r + 1:
                        self.set(x + dx, y + dy, rgb)

    def arc(self, cx, cy, r, a0, a1, rgb, width=3):
        """Arc from angle a0 to a1 (radians), anti-aliased-ish via thick dots."""
        steps = int(abs(a1 - a0) * r) + 8
        for s in range(steps + 1):
            a = a0 + (a1 - a0) * s / max(1, steps)
            x = int(cx + r * math.cos(a))
            y = int(cy + r * math.sin(a))
            self.disc(x, y, width, rgb)

    def triangle(self, p0, p1, p2, rgb):
        xs = sorted([p0[0], p1[0], p2[0]])
        ys = sorted([p0[1], p1[1], p2[1]])
        for y in range(max(0, ys[0]), min(self.h, ys[2] + 1)):
            row = []
            for (ax, ay), (bx, by) in ((p0, p1), (p1, p2), (p2, p0)):
                if ay == by:
                    continue
                if (ay <= y < by) or (by <= y < ay):
                    t = (y - ay) / (by - ay)
                    row.append(ax + (bx - ax) * t)
            if len(row) >= 2:
                self.hline(int(min(row)), int(max(row)), y, rgb)

    def vgrad(self, top, bottom):
        for y in range(self.h):
            t = y / (self.h - 1)
            c = tuple(int(top[i] * (1 - t) + bottom[i] * t) for i in range(3))
            base = y * self.w * 3
            for x in range(self.w):
                i = base + x * 3
                self.px[i] = c[0]
                self.px[i + 1] = c[1]
                self.px[i + 2] = c[2]


# ---------------------------------------------------------------- helpers
def shade(rgb, f):
    return tuple(max(0, min(255, int(v * f))) for v in rgb)


def mix(a, b, t):
    return tuple(int(a[i] * (1 - t) + b[i] * t) for i in range(3))


# ---------------------------------------------------------------- scene
def draw(cv):
    rng = random.Random(20261202)

    # Warm room: peach sky fading to honey, soft window glow top-left.
    cv.vgrad((250, 226, 190), (242, 196, 138))
    for k in range(26):
        r = 60 + k * 14
        cv.disc(215, 190, r, mix((252, 240, 210), (250, 226, 190), k / 26.0))
    # Faint sunbeams.
    for bx in (180, 460):
        cv.line(bx, 0, bx - 70, 700, (252, 238, 205), width=14)

    # Wooden table, bottom third, with plank seams and grain.
    for y in range(700, H):
        t = (y - 700) / (H - 700)
        c = mix((178, 122, 74), (150, 98, 56), t)
        cv.hline(0, W - 1, y, c)
    for gx in (256, 512, 768):
        for y in range(700, H):
            cv.set(gx, y, (140, 90, 50))
    for _ in range(90):
        gx = rng.randrange(0, W)
        gy = rng.randrange(705, H)
        ln = rng.randrange(20, 90)
        for d in range(ln):
            cv.set(gx + d, gy, shade((178, 122, 74), 0.92))

    # Soft shadow under the mitten.
    for k in range(18):
        cv.disc(512, 905, 330 - k * 4, (120, 78, 44), squash=0.16)

    # ---- the mitten: deep red, lying tilted, opening at the top ----
    red = (192, 57, 43)
    dark = (150, 40, 30)
    # Body: big rounded blob.
    cv.disc(512, 640, 300, red, squash=1.02)
    cv.disc(512, 760, 280, red, squash=0.95)
    # Knit rows: horizontal stitch bands.
    for yy in range(430, 900, 34):
        cv.line(300, yy, 724, yy, shade(red, 0.82), width=3)
        for xx in range(320, 710, 34):
            cv.disc(xx, yy + 10, 7, shade(red, 0.88))
    # Thumb bump on the left side.
    cv.disc(268, 660, 78, red, squash=1.15)
    cv.disc(268, 660, 58, shade(red, 0.92), squash=1.15)
    # Cuff: cream ribbed band across the top opening.
    cv.disc(512, 470, 262, (246, 232, 214), squash=0.52)
    cv.disc(512, 470, 222, (168, 48, 38), squash=0.52)
    for xx in range(276, 750, 26):
        cv.line(xx, 418, xx, 524, (226, 210, 188), width=7)
    # Inner shadow of the opening.
    cv.disc(512, 480, 186, (120, 32, 26), squash=0.42)

    # ---- the kitten: cream-ginger head + paws poking out of the cuff ----
    fur = (246, 214, 158)
    fur_d = (232, 178, 110)
    ginger = (226, 150, 76)
    # Ears (behind head).
    cv.triangle((392, 420), (330, 268), (470, 330), fur_d)
    cv.triangle((632, 420), (694, 268), (554, 330), fur_d)
    cv.triangle((404, 400), (356, 300), (452, 342), (232, 130, 130))
    cv.triangle((620, 400), (668, 300), (572, 342), (232, 130, 130))
    # Head: big round face.
    cv.disc(512, 452, 168, fur, squash=0.94)
    # Ginger forehead stripes, kept inside the head.
    for sx, sy, ln in ((-70, 322, 36), (-24, 312, 42), (24, 312, 42), (70, 322, 36)):
        cv.line(512 + sx, sy, 512 + sx, sy + ln, ginger, width=11)
    # Cheek fluff.
    cv.disc(372, 520, 52, fur, squash=0.9)
    cv.disc(652, 520, 52, fur, squash=0.9)
    # Blush.
    cv.disc(398, 512, 26, (244, 170, 150), squash=0.7)
    cv.disc(626, 512, 26, (244, 170, 150), squash=0.7)
    # Closed happy eyes: upside-down U curves (mid-yawn bliss).
    cv.arc(442, 448, 30, math.pi * 1.08, math.pi * 1.92, (90, 52, 32), width=6)
    cv.arc(582, 448, 30, math.pi * 1.08, math.pi * 1.92, (90, 52, 32), width=6)
    # Tiny pink nose + open yawning mouth.
    cv.triangle((500, 500), (524, 500), (512, 516), (232, 122, 138))
    cv.disc(512, 544, 22, (120, 52, 52), squash=0.85)
    cv.disc(512, 538, 12, (196, 92, 96), squash=0.8)
    # Whiskers.
    for (x0, y0, x1, y1) in (
        (392, 500, 300, 478), (392, 516, 302, 516), (392, 532, 306, 552),
        (632, 500, 724, 478), (632, 516, 722, 516), (632, 532, 718, 552),
    ):
        cv.line(x0, y0, x1, y1, (250, 244, 230), width=2)

    # Soft shadow of the kitten's chin falling on the cuff, for depth.
    cv.disc(512, 596, 120, (140, 38, 30), squash=0.30)

    # Front paws draped over the cuff, over the red mitten so they read:
    # a darker outline first, then the paw, with toe lines and a bean.
    cv.disc(402, 604, 58, fur_d, squash=0.62)
    cv.disc(622, 610, 58, fur_d, squash=0.62)
    cv.disc(402, 600, 50, fur, squash=0.62)
    cv.disc(622, 606, 50, fur, squash=0.62)
    for px in (386, 410, 434):
        cv.line(px, 584, px, 606, fur_d, width=3)
    for px in (606, 630, 654):
        cv.line(px, 590, px, 612, fur_d, width=3)
    # Toe beans peeking on the lower paw.
    cv.disc(622, 632, 8, (232, 122, 138))

    # Warm rim light on the kitten's right cheek + a soft highlight on
    # the mitten's left curve, so the scene feels lit, not flat.
    cv.arc(512, 452, 168, math.pi * 1.15, math.pi * 1.75, (255, 232, 190), width=5)

    # ---- yarn ball + loose strand, bottom-left ----
    yarn = (216, 164, 62)
    cv.disc(190, 880, 74, yarn)
    for k in range(5):
        a0 = k * 1.25
        cv.arc(190, 880, 58 - k * 7, a0, a0 + 2.2, shade(yarn, 0.8), width=4)
    cv.arc(190, 880, 40, 0.4, 3.4, shade(yarn, 1.15), width=4)
    # Loose strand curling toward the mitten.
    pts = [(256, 900), (330, 930), (420, 918), (470, 880)]
    for i in range(len(pts) - 1):
        cv.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1],
                shade(yarn, 0.85), width=5)

    # Warm light dust: tiny soft sparkles in the air.
    for _ in range(46):
        sx = rng.randrange(60, 964)
        sy = rng.randrange(60, 640)
        cv.disc(sx, sy, rng.randrange(2, 5), (255, 244, 214), squash=1.0)


# ---------------------------------------------------------------- PNG out
def write_png(cv, path):
    raw = bytearray()
    stride = cv.w * 3
    for y in range(cv.h):
        raw.append(0)  # filter: none
        raw += cv.px[y * stride:(y + 1) * stride]
    comp = zlib.compress(bytes(raw), 6)

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", comp)
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    os.chmod(path, 0o644)
    return len(png)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    cv = Canvas(W, H)
    draw(cv)
    path = os.path.join(out_dir, "entry.png")
    size = write_png(cv, path)
    print(f"wrote {path} {size} bytes {W}x{H}")


if __name__ == "__main__":
    main()
