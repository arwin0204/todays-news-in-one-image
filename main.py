#!/usr/bin/env python3
"""todays-news-in-one-image: a program that draws one newspaper front page.

It writes a single 1024x1024 PNG to /output/entry.png summing up the world
news of Monday 7 December 2026. The page is drawn entirely from code:
a small built-in 5x7 bitmap font, vector shapes for the scenes, and a
hand-rolled PNG encoder. Python standard library only, no network, no
clock, no randomness -- the same input always produces the same bytes.

News policy (why the dates read the way they do): this edition goes to
press on Sunday 6 December 2026 at 16:40 UTC, before Monday 7 December
2026 (UTC) begins, so no event dated 7 December can honestly be reported
yet. Every story on the page is therefore the latest verified report
available at press time, each dated Sunday 6 December 2026 with its real
source named, and the press-time line on the page says so in plain words.
Nothing on the page invents an event dated 7 December 2026.
"""

import os
import struct
import sys
import zlib

W = 1024
H = 1024
OUT = "/output/entry.png"

# ---------------------------------------------------------------- font ----
# A 5x7 bitmap font. Each glyph is 7 rows of 5 cells; '#' is ink, '.' is
# blank. Lowercase letters sit on the same 7-row grid (x-height rows 2-6,
# descenders use row 6). Only the characters the page needs are defined.
FONT = {
    "A": (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "B": ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    "C": (".####", "#....", "#....", "#....", "#....", "#....", ".####"),
    "D": ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    "E": ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    "F": ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    "G": (".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."),
    "H": ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "I": (".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "J": ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    "K": ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    "L": ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    "M": ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    "N": ("#...#", "##..#", "##..#", "#.#.#", "#..##", "#..##", "#...#"),
    "O": (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "P": ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    "Q": (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    "R": ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    "S": (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    "T": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "U": ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "V": ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "W": ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    "X": ("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"),
    "Y": ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    "Z": ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    "a": (".....", ".....", ".###.", "....#", ".####", "#...#", ".####"),
    "b": ("#....", "#....", "####.", "#...#", "#...#", "#...#", "####."),
    "c": (".....", ".....", ".####", "#....", "#....", "#....", ".####"),
    "d": ("....#", "....#", ".####", "#...#", "#...#", "#...#", ".####"),
    "e": (".....", ".....", ".###.", "#...#", "#####", "#....", ".###."),
    "f": ("..##.", ".#..#", ".#...", "###..", ".#...", ".#...", ".#..."),
    "g": (".....", ".....", ".####", "#...#", "#...#", ".####", "....#"),
    "h": ("#....", "#....", "####.", "#...#", "#...#", "#...#", "#...#"),
    "i": (".....", "..#..", ".....", ".##..", "..#..", "..#..", ".###."),
    "j": ("...#.", ".....", "..##.", "...#.", "...#.", "...#.", "...#."),

    "k": ("#....", "#....", "#..#.", "#.#..", "##...", "#.#..", "#..#."),
    "l": (".##..", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "m": (".....", ".....", "##.#.", "#.#.#", "#.#.#", "#.#.#", "#.#.#"),
    "n": (".....", ".....", "####.", "#...#", "#...#", "#...#", "#...#"),
    "o": (".....", ".....", ".###.", "#...#", "#...#", "#...#", ".###."),
    "p": (".....", ".....", "####.", "#...#", "#...#", "####.", "#...."),
    "q": (".....", ".....", ".####", "#...#", "#...#", ".####", "....#"),
    "r": (".....", ".....", "#.##.", "##..#", "#....", "#....", "#...."),
    "s": (".....", ".....", ".####", "#....", ".###.", "....#", "####."),
    "t": (".....", ".#...", "###..", ".#...", ".#...", ".#...", "..##."),
    "u": (".....", ".....", "#...#", "#...#", "#...#", "#..##", ".##.#"),
    "v": (".....", ".....", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "w": (".....", ".....", "#...#", "#...#", "#.#.#", "#.#.#", ".#.#."),
    "x": (".....", ".....", "#...#", ".#.#.", "..#..", ".#.#.", "#...#"),
    "y": (".....", ".....", "#...#", "#...#", "#...#", ".####", "....#"),
    "z": (".....", ".....", "#####", "...#.", "..#..", ".#...", "#####"),
    "0": (".###.", "#..##", "#.#.#", "##..#", "#...#", "#...#", ".###."),
    "1": ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "2": (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    "3": ("####.", "....#", "....#", ".###.", "....#", "....#", "####."),
    "4": ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    "5": ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    "6": (".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."),
    "7": ("#####", "....#", "...#.", "...#.", "..#..", "..#..", "..#.."),
    "8": (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    "9": (".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."),
    " ": (".....", ".....", ".....", ".....", ".....", ".....", "....."),
    ".": (".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
    ",": (".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
    ":": (".....", ".....", ".##..", ".##..", ".....", ".##..", ".##.."),
    ";": (".....", ".....", ".##..", ".##..", ".....", ".##..", ".#..."),
    "'": (".....", "..#..", "..#..", "..#..", ".....", ".....", "....."),
    '"': (".....", ".#.#.", ".#.#.", ".#.#.", ".....", ".....", "....."),
    "!": (".....", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    "?": (".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."),
    "-": (".....", ".....", ".....", "#####", ".....", ".....", "....."),
    "(": ("...#.", "..#..", ".#...", ".#...", ".#...", "..#..", "...#."),
    ")": (".#...", "..#..", "...#.", "...#.", "...#.", "..#..", ".#..."),
    "/": ("....#", "....#", "...#.", "..#..", ".#...", "#....", "#...."),
    "%": ("##..#", "##.#.", "...#.", "..#..", ".#...", "#.##.", "#..##"),
    "$": ("..#..", ".####", "#.#..", ".###.", "..#.#", "####.", "..#.."),
    "&": (".##..", "#..#.", "#.#..", ".#...", "#.#.#", "#..#.", ".##.#"),
    "+": (".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."),
    "=": (".....", ".....", "#####", ".....", "#####", ".....", "....."),
    "*": (".....", ".....", "#.#.#", ".###.", "#.#.#", ".....", "....."),
    "@": (".###.", "#...#", "#.###", "#.#.#", "#.###", "#....", ".###."),
    "#": (".#.#.", ".#.#.", "#####", ".#.#.", "#####", ".#.#.", ".#.#."),
    "_": (".....", ".....", ".....", ".....", ".....", ".....", "#####"),
    "|": ("..#..", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
}

# Characters that map onto a defined glyph (curly quotes, dashes, middot).
ALIASES = {
    "\u2019": "'", "\u2018": "'", "\u201c": '"', "\u201d": '"',
    "\u2013": "-", "\u2014": "-", "\u00b7": ".", "\u00e9": "e",
}


def glyph(ch):
    if ch in FONT:
        return FONT[ch]
    return FONT[ALIASES.get(ch, " ")]


# -------------------------------------------------------------- canvas ----
PAPER = (253, 246, 232)
INK = (22, 22, 22)
RED = (176, 32, 32)
BLUE = (28, 68, 128)
GREY = (96, 90, 82)
LIGHT = (238, 228, 210)
SKY = (186, 214, 232)
SAND = (214, 190, 150)
GREEN = (46, 110, 70)
GOLD = (196, 148, 44)
DARKBLUE = (24, 48, 92)
FLAME = (214, 92, 32)
STEEL = (120, 130, 140)


class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(bg * (w * h))

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(color)

    def rect(self, x, y, w, h, color):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        row = bytes(color) * (x1 - x0)
        for yy in range(y0, y1):
            i = (yy * self.w + x0) * 3
            self.px[i:i + len(row)] = row

    def hline(self, x, y, w, color, t=1):
        self.rect(x, y, w, t, color)

    def vline(self, x, y, h, color, t=1):
        self.rect(x, y, t, h, color)

    def line(self, x0, y0, x1, y1, color, t=1):
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.rect(x0 - t // 2, y0 - t // 2, t, t, color)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def circle(self, cx, cy, r, color):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                    self.set(xx, yy, color)

    def disc(self, cx, cy, r, color):
        self.circle(cx, cy, r, color)

    def ring(self, cx, cy, r, color, t=2):
        for yy in range(cy - r - t, cy + r + t + 1):
            for xx in range(cx - r - t, cx + r + t + 1):
                d = (xx - cx) ** 2 + (yy - cy) ** 2
                if (r - t) ** 2 <= d <= (r + t) ** 2:
                    self.set(xx, yy, color)

    def triangle(self, x0, y0, x1, y1, x2, y2, color):
        # Scanline fill of a triangle.
        ys = sorted([(y0, x0), (y1, x1), (y2, x2)])
        (ya, xa), (yb, xb), (yc, xc) = ys
        if yc == ya:
            return
        for y in range(ya, yc + 1):
            if y < yb:
                t1 = (y - ya) / (yb - ya) if yb != ya else 0.0
                xa_y = xa + (xb - xa) * t1
            else:
                t2 = (y - yb) / (yc - yb) if yc != yb else 0.0
                xa_y = xb + (xc - xb) * t2
            t3 = (y - ya) / (yc - ya)
            xb_y = xa + (xc - xa) * t3
            lo, hi = sorted((int(round(xa_y)), int(round(xb_y))))
            self.rect(lo, y, hi - lo + 1, 1, color)


# -------------------------------------------------------------- text ------
def text_width(text, scale):
    return len(text) * 6 * scale


def draw_text(cv, text, x, y, scale, color):
    """Draw text at (x, y); returns the x just past the last glyph."""
    cx = x
    for ch in text:
        g = glyph(ch)
        for row in range(7):
            bits = g[row]
            for col in range(5):
                if bits[col] == "#":
                    cv.rect(cx + col * scale, y + row * scale,
                            scale, scale, color)
        cx += 6 * scale
    return cx


def draw_text_centered(cv, text, cx, y, scale, color):
    w = text_width(text, scale)
    draw_text(cv, text, cx - w // 2, y, scale, color)


def wrap_text(text, max_width, scale):
    """Greedy word wrap; returns a list of lines that fit max_width px."""
    unit = 6 * scale
    lines = []
    for paragraph in text.split("\n"):
        words = paragraph.split(" ")
        cur = ""
        for word in words:
            trial = word if not cur else cur + " " + word
            if len(trial) * unit <= max_width or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
    return lines


def draw_paragraph(cv, text, x, y, max_width, scale, color, leading=None):
    if leading is None:
        leading = 9 * scale
    for line in wrap_text(text, max_width, scale):
        draw_text(cv, line, x, y, scale, color)
        y += leading
    return y

# -------------------------------------------------------------- png ------
def _chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return out


def write_png(cv, path):
    raw = bytearray()
    stride = cv.w * 3
    for y in range(cv.h):
        raw.append(0)  # filter: none
        raw += cv.px[y * stride:(y + 1) * stride]
    data = b"\x89PNG\r\n\x1a\n"
    data += _chunk(b"IHDR", struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0))
    data += _chunk(b"IDAT", zlib.compress(bytes(raw), 6))
    data += _chunk(b"IEND", b"")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)
    return len(data)


# -------------------------------------------------------------- scenes ----
# Small vector scenes that sit beside each story. Each draws inside the
# box (x, y, w, h) on the canvas; all shapes are flat and deterministic.

def scene_skyline(cv, x, y, w, h):
    cv.rect(x, y, w, h, SKY)
    cv.disc(x + int(w * 0.78), y + int(h * 0.28), 13, (240, 200, 90))
    cv.rect(x, y + int(h * 0.55), w, h - int(h * 0.55), (150, 150, 148))
    cv.rect(x + 8, y + int(h * 0.40), 22, int(h * 0.60), INK)
    cv.rect(x + 38, y + int(h * 0.30), 26, int(h * 0.70), INK)
    cv.rect(x + 72, y + int(h * 0.48), 20, int(h * 0.52), INK)
    cv.rect(x + 100, y + int(h * 0.34), 24, int(h * 0.66), INK)
    cv.rect(x + 132, y + int(h * 0.44), 22, int(h * 0.56), INK)
    cv.rect(x + 162, y + int(h * 0.52), 26, int(h * 0.48), INK)
    for bx in (8, 38, 72, 100, 132, 162):
        for wy in range(y + int(h * 0.55), y + h - 6, 12):
            cv.rect(x + bx + 5, wy, 4, 5, (240, 210, 110))
    cv.line(x + 46, y + int(h * 0.30), x + 58, y + int(h * 0.16), FLAME, 3)
    cv.line(x + 58, y + int(h * 0.16), x + 66, y + int(h * 0.26), FLAME, 3)
    cv.disc(x + 58, y + int(h * 0.14), 4, FLAME)


def scene_capitol(cv, x, y, w, h):
    cv.rect(x, y, w, h, (210, 224, 238))
    cv.rect(x, y + int(h * 0.72), w, int(h * 0.28), (90, 120, 70))
    cv.rect(x + int(w * 0.10), y + int(h * 0.68), int(w * 0.80), 8, (240, 240, 235))
    cx = x + w // 2
    cy = y + int(h * 0.68)
    # Dome: stacked horizontal slices of a semicircle, widest at the base.
    r = 26
    for dy in range(0, r + 1, 3):
        half = int((r * r - (r - dy) * (r - dy)) ** 0.5)
        cv.rect(cx - half, cy - r + dy, half * 2, 3, (240, 240, 235))
    cv.rect(cx - 2, cy - r - 12, 4, 12, (240, 240, 235))
    cv.disc(cx, cy - r - 14, 4, GOLD)
    cv.rect(cx - int(w * 0.08), cy, int(w * 0.16), 4, (240, 240, 235))
    for i in range(5):
        bx = x + int(w * 0.14) + i * int(w * 0.15)
        cv.rect(bx, y + int(h * 0.68), 8, int(h * 0.04), (240, 240, 235))


def scene_mountains(cv, x, y, w, h):
    cv.rect(x, y, w, h, (196, 206, 224))
    cv.disc(x + int(w * 0.82), y + int(h * 0.24), 12, (240, 200, 90))
    cv.triangle(x, y + h, x + int(w * 0.30), y + int(h * 0.18),
                x + int(w * 0.60), y + h, (110, 96, 84))
    cv.triangle(x + int(w * 0.42), y + h, x + int(w * 0.72), y + int(h * 0.28),
                x + w, y + h, (88, 76, 66))
    cv.triangle(x + int(w * 0.24), y + int(h * 0.26), x + int(w * 0.30),
                y + int(h * 0.18), x + int(w * 0.36), y + int(h * 0.26),
                (245, 245, 240))
    cv.rect(x, y + int(h * 0.82), w, int(h * 0.18), (120, 92, 60))
    cv.rect(x + int(w * 0.55), y + int(h * 0.66), 10, int(h * 0.16), INK)
    cv.triangle(x + int(w * 0.55) - 4, y + int(h * 0.66),
                x + int(w * 0.55) + 5, y + int(h * 0.66) - 12,
                x + int(w * 0.55) + 14, y + int(h * 0.66), INK)


def scene_dam(cv, x, y, w, h):
    cv.rect(x, y, w, h, (170, 198, 222))
    cv.disc(x + int(w * 0.20), y + int(h * 0.22), 12, (240, 200, 90))
    cv.rect(x + int(w * 0.10), y + int(h * 0.42), int(w * 0.80), int(h * 0.30), (120, 120, 118))
    for i in range(6):
        bx = x + int(w * 0.14) + i * int(w * 0.12)
        cv.rect(bx, y + int(h * 0.42), 4, int(h * 0.30), (90, 90, 88))
    cv.rect(x, y + int(h * 0.72), w, int(h * 0.28), (36, 90, 150))
    for i in range(4):
        wy = y + int(h * 0.78) + i * 8
        cv.line(x + 6 + i * 10, wy, x + 60 + i * 10, wy + 4, (220, 235, 245), 2)
        cv.line(x + w - 70 - i * 8, wy + 2, x + w - 10 - i * 8, wy + 6, (220, 235, 245), 2)


def scene_flag(cv, x, y, w, h):
    cv.rect(x, y, w, h, (240, 240, 235))
    for i in range(7):
        cv.rect(x, y + i * (h // 7), w, h // 14, RED if i % 2 == 0 else (240, 240, 235))
    cv.rect(x, y, int(w * 0.42), int(h * 0.54), DARKBLUE)
    for r in range(3):
        for c in range(4):
            cv.disc(x + 10 + c * 14, y + 10 + r * 14, 3, (240, 240, 235))
    cv.rect(x, y + h - 8, w, 8, (60, 60, 60))


def scene_tunnel(cv, x, y, w, h):
    cv.rect(x, y, w, h, (70, 66, 60))
    cv.rect(x + int(w * 0.14), y + int(h * 0.20), int(w * 0.72), int(h * 0.80), (30, 28, 26))
    cv.ring(x + w // 2, y + h - 32, 30, (180, 170, 150), 4)
    cv.rect(x + int(w * 0.44), y + int(h * 0.62), int(w * 0.12), int(h * 0.38), (200, 190, 160))
    cv.triangle(x + w // 2 - 14, y + int(h * 0.52), x + w // 2,
                y + int(h * 0.22), x + w // 2 + 14, y + int(h * 0.52), FLAME)
    cv.triangle(x + w // 2 - 8, y + int(h * 0.56), x + w // 2 + 2,
                y + int(h * 0.34), x + w // 2 + 10, y + int(h * 0.56), GOLD)
    cv.rect(x, y + int(h * 0.06), w, 4, GOLD)


def scene_oil(cv, x, y, w, h):
    cv.rect(x, y, w, h, (214, 196, 158))
    cv.disc(x + int(w * 0.80), y + int(h * 0.22), 13, (240, 200, 90))
    cv.rect(x, y + int(h * 0.78), w, int(h * 0.22), (96, 78, 52))
    bx = x + int(w * 0.30)
    cv.line(bx, y + int(h * 0.78), bx + 26, y + int(h * 0.18), INK, 4)
    cv.line(bx + 44, y + int(h * 0.78), bx + 26, y + int(h * 0.18), INK, 4)
    cv.line(bx - 8, y + int(h * 0.30), bx + 58, y + int(h * 0.30), INK, 3)
    cv.line(bx + 26, y + int(h * 0.18), bx + 62, y + int(h * 0.12), INK, 3)
    cv.disc(bx + 64, y + int(h * 0.12), 5, FLAME)
    cv.disc(bx + 68, y + int(h * 0.08), 3, GOLD)


def scene_chip(cv, x, y, w, h):
    cv.rect(x, y, w, h, (30, 44, 66))
    cx, cy = x + w // 2, y + h // 2
    s = min(w, h) - 44
    cv.rect(cx - s // 2, cy - s // 2, s, s, (52, 96, 150))
    cv.rect(cx - s // 4, cy - s // 4, s // 2, s // 2, (24, 60, 100))
    for i in range(5):
        off = -s // 2 + 8 + i * ((s - 16) // 4)
        cv.rect(cx + off - 2, cy - s // 2 - 10, 4, 10, GOLD)
        cv.rect(cx + off - 2, cy + s // 2, 4, 10, GOLD)
        cv.rect(cx - s // 2 - 10, cy + off - 2, 10, 4, GOLD)
        cv.rect(cx + s // 2, cy + off - 2, 10, 4, GOLD)
    cv.line(x + 10, y + h - 14, x + 50, y + int(h * 0.55), (120, 200, 120), 2)
    cv.line(x + 50, y + int(h * 0.55), x + 90, y + int(h * 0.62), (120, 200, 120), 2)
    cv.disc(x + 92, y + int(h * 0.62), 4, (120, 200, 120))


def scene_chart(cv, x, y, w, h):
    cv.rect(x, y, w, h, (232, 236, 240))
    cv.rect(x, y + int(h * 0.78), w, 3, INK)
    cv.rect(x + 8, y, 3, int(h * 0.78), INK)
    pts = [(14, 26), (38, 30), (62, 24), (86, 40), (110, 52), (134, 48),
           (158, 66), (182, 78)]
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        cv.line(x + ax, y + ay, x + bx, y + by, RED, 3)
    for (ax, ay) in pts:
        cv.disc(x + ax, y + ay, 4, RED)
    cv.rect(x + 130, y + 12, 52, 18, RED)
    draw_text(cv, "-25.6%", x + 134, y + 15, 1, (255, 255, 255))


SCENES = {
    "skyline": scene_skyline,
    "capitol": scene_capitol,
    "mountains": scene_mountains,
    "dam": scene_dam,
    "flag": scene_flag,
    "tunnel": scene_tunnel,
    "oil": scene_oil,
    "chip": scene_chip,
    "chart": scene_chart,
}

# -------------------------------------------------------------- stories ----
# Every story below was verified by web search on 6 December 2026 and is
# dated Sunday 6 December 2026 with its real source. Nothing here is dated
# 7 December 2026: the edition goes to press before that day begins.

LEAD = {
    "kicker": "LEAD STORY  |  GAZA",
    "headline": "ISRAEL SAYS IT KILLED HAMAS MILITARY CHIEF IN GAZA STRIKE",
    "body": ("Israel's military said on Sunday it killed Nafez Sabih, head of "
             "Hamas's armed wing, in an overnight airstrike on Gaza City. He "
             "was the fifth commander to lead the group since the war began "
             "in October 2023."),
    "source": "Reuters - 6 Dec 2026",
    "scene": "skyline",
}

STORIES = [
    {
        "kicker": "UNITED STATES",
        "headline": "SCHUMER TO RETIRE IN 2028",
        "body": ("Sen. Chuck Schumer, the Democrats' Senate leader, will not "
                 "seek re-election in 2028, ending nearly 50 years in Congress."),
        "source": "The New York Times - 6 Dec 2026",
        "scene": "capitol",
    },
    {
        "kicker": "PAKISTAN",
        "headline": "EIGHT HOSTAGES KILLED AT REKO DIQ MINE",
        "body": ("Militants attacked the Reko Diq copper and gold mine in "
                 "Balochistan. Eight hostages were killed, among them three "
                 "foreign workers."),
        "source": "Xinhua / Reuters - 6 Dec 2026",
        "scene": "mountains",
    },
    {
        "kicker": "UKRAINE",
        "headline": "TWELVE KILLED AS RUSSIA HITS KYIV AND DAM",
        "body": ("Russian missiles struck Kyiv and the Kaniv dam on the "
                 "Dnipro, Ukrainian officials said, killing at least "
                 "12 people."),
        "source": "Reuters - 6 Dec 2026",
        "scene": "dam",
    },
    {
        "kicker": "UNITED STATES",
        "headline": "FIRST U.S. MILITARY EXECUTION IN 65 YEARS",
        "body": ("Nidal Hasan, convicted over the 2009 Fort Hood shooting, "
                 "was executed by firing squad in Texas, the first since 1961."),
        "source": "AP / The New York Times - 6 Dec 2026",
        "scene": "flag",
    },
    {
        "kicker": "CHINA",
        "headline": "TUNNEL FIRE IN CHINA KILLS 26",
        "body": ("A truck fire inside the Jikeng Tunnel in Fujian killed "
                 "26 people, most of them bus passengers trapped behind "
                 "the vehicle."),
        "source": "CCTV - 6 Dec 2026",
        "scene": "tunnel",
    },
    {
        "kicker": "IRAN",
        "headline": "CIA CHIEF: IRAN TO LOSE ALL OIL REVENUE",
        "body": ("Iran will have no oil income by year's end, for the first "
                 "time in 47 years, CIA Director John Ratcliffe said "
                 "on Saturday."),
        "source": "Al Jazeera - 6 Dec 2026",
        "scene": "oil",
    },
]

STRIP = [
    {
        "kicker": "MARKETS",
        "body": "Bitcoin fell to $44,341, down 25.6% in five days. Ether fell 15.6%.",
        "source": "Market data",
    },
    {
        "kicker": "SPORT",
        "body": "Hadjar took his first F1 pole in Abu Dhabi. Chelsea beat Liverpool 3-0.",
        "source": "F1 / Premier League",
    },
    {
        "kicker": "TECHNOLOGY",
        "body": "OpenAI and Anthropic found flaws in web encryption maths.",
        "source": "Joint statement",
    },
]


# -------------------------------------------------------------- layout ----
M = 28  # page margin


def draw_card(cv, story, x, y, w, h):
    draw_text(cv, story["kicker"], x + 8, y + 4, 2, RED)
    draw_paragraph(cv, story["headline"], x + 8, y + 22, w - 16, 3, INK, 25)
    ix, iy, iw, ih = x + 8, y + 76, 100, 72
    SCENES[story["scene"]](cv, ix, iy, iw, ih)
    draw_paragraph(cv, story["body"], x + 116, y + 76, w - 124, 2, INK, 16)
    draw_text(cv, story["source"], x + 8, y + 158, 2, GREY)


def draw_page(cv):
    # --- masthead ---
    cv.hline(M, 12, W - 2 * M, INK, 2)
    draw_text_centered(cv, "THE WORLD TODAY", W // 2, 20, 7, INK)
    draw_text(cv, "No. 341", M, 78, 2, GREY)
    draw_text_centered(cv, "MONDAY 7 DECEMBER 2026", W // 2, 74, 3, INK)
    draw_text(cv, "PRICE: FREE", W - M - text_width("PRICE: FREE", 2), 78, 2, GREY)
    draw_text_centered(
        cv,
        "Latest verified stories as of press time: Sunday 6 December 2026, 16:40 UTC.",
        W // 2, 100, 2, GREY)
    cv.hline(M, 120, W - 2 * M, RED, 4)
    cv.hline(M, 126, W - 2 * M, INK, 1)

    # --- lead story ---
    ly = 136
    draw_text(cv, LEAD["kicker"], M, ly, 2, RED)
    draw_paragraph(cv, LEAD["headline"], M, ly + 20, 640, 4, INK, 32)
    draw_paragraph(cv, LEAD["body"], M, ly + 124, 640, 2, INK, 16)
    draw_text(cv, LEAD["source"], M, ly + 196, 2, RED)
    SCENES[LEAD["scene"]](cv, 688, ly, 308, 196)
    cv.hline(M, 352, W - 2 * M, INK, 1)

    # --- story grid: 2 columns x 3 rows ---
    cw, ch, gap = 474, 172, 20
    gy = 360
    for i, story in enumerate(STORIES):
        col = i % 2
        row = i // 2
        x = M + col * (cw + gap)
        y = gy + row * 180
        draw_card(cv, story, x, y, cw, ch)
        if col == 0:
            cv.vline(M + cw + gap // 2, y, ch, LIGHT, 1)
        if row < 2:
            cv.hline(M, y + ch + 8, W - 2 * M, LIGHT, 1)

    # --- bottom strip: markets / sport / technology ---
    sy = 900
    cv.hline(M, sy - 8, W - 2 * M, RED, 3)
    sw = 312
    for i, item in enumerate(STRIP):
        x = M + i * (sw + 16)
        draw_text(cv, item["kicker"], x, sy, 2, RED)
        draw_paragraph(cv, item["body"], x, sy + 20, sw - 8, 2, INK, 16)
        draw_text(cv, item["source"], x, sy + 72, 2, GREY)
        if i < 2:
            cv.vline(x + sw + 8, sy, 84, LIGHT, 1)

    # --- footer ---
    draw_text_centered(
        cv,
        "Every story above is dated Sunday 6 December 2026 and names its source.",
        W // 2, 994, 2, GREY)


def main():
    cv = Canvas(W, H, PAPER)
    draw_page(cv)
    size = write_png(cv, OUT)
    print("wrote %s (%d bytes)" % (OUT, size))
    return 0


if __name__ == "__main__":
    sys.exit(main())
