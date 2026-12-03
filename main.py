#!/usr/bin/env python3
"""Sum up 3 December 2026's world news in one image.

A broadsheet front page drawn entirely in code with the standard
library only (no network, no third-party packages): a 5x7 bitmap font,
flat-colour shapes, and a hand-rolled PNG encoder. The day's stories,
each as reported on 3 December 2026:

  * Warren Buffett dies at 96 — tributes from world leaders and markets.
  * Kim Jong Un arrives in Beijing by armoured train, first state visit
    to China in 15 years.
  * The US House votes 419-4 to force the release of more Epstein files.
  * Lok Sabha passes the Delimitation Bill: 850 seats, 33% women quota.
  * November becomes the first month more than 2C above pre-industrial.
  * Also: M7.5 quake off Alaska's Aleutians, tsunami warning; Michael
    Caine dies at 93; 224 dead as a migrant boat sinks off Mauritania;
    Oxford's word of the year is "slopaganda".

Gate: PNG, at most 1 MiB, at most 1024x1024, written to /output/entry.png.
"""

import binascii
import os
import struct
import zlib
from pathlib import Path

W, H = 1024, 1024
PAPER = (246, 241, 229)
INK = (26, 26, 26)
NAVY = (22, 50, 79)
RED = (176, 46, 46)
GOLD = (201, 162, 39)
WHITE = (255, 255, 255)
GREY = (90, 90, 84)
MARGIN = 28
COL_GAP = 24
COL_W = (W - 2 * MARGIN - COL_GAP) // 2
BODY_SCALE = 2
BODY_LEAD = 22

# ---------------------------------------------------------------- font: 5x7
# Each glyph is 7 rows of 5 bits; '#' is ink, '.' is clear.

_GLYPHS = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "a": ("00000", "00000", "01110", "00001", "01111", "10001", "01111"),
    "b": ("10000", "10000", "11110", "10001", "10001", "10001", "11110"),
    "c": ("00000", "00000", "01110", "10000", "10000", "10001", "01110"),
    "d": ("00001", "00001", "01111", "10001", "10001", "10001", "01111"),
    "e": ("00000", "00000", "01110", "10001", "11111", "10000", "01110"),
    "f": ("00110", "01001", "01000", "11110", "01000", "01000", "01000"),
    "g": ("00000", "01111", "10001", "10001", "01111", "00001", "01110"),
    "h": ("10000", "10000", "11110", "10001", "10001", "10001", "10001"),
    "i": ("00100", "00000", "01100", "00100", "00100", "00100", "01110"),
    "j": ("00010", "00000", "00110", "00010", "00010", "10010", "01100"),
    "k": ("10000", "10000", "10010", "10100", "11000", "10100", "10010"),
    "l": ("01100", "00100", "00100", "00100", "00100", "00100", "01110"),
    "m": ("00000", "00000", "11010", "10101", "10101", "10101", "10101"),
    "n": ("00000", "00000", "11110", "10001", "10001", "10001", "10001"),
    "o": ("00000", "00000", "01110", "10001", "10001", "10001", "01110"),
    "p": ("00000", "11110", "10001", "10001", "11110", "10000", "10000"),
    "q": ("00000", "01111", "10001", "10001", "01111", "00001", "00001"),
    "r": ("00000", "00000", "10110", "11001", "10000", "10000", "10000"),
    "s": ("00000", "00000", "01111", "10000", "01110", "00001", "11110"),
    "t": ("01000", "01000", "11100", "01000", "01000", "01000", "00110"),
    "u": ("00000", "00000", "10001", "10001", "10001", "10011", "01101"),
    "v": ("00000", "00000", "10001", "10001", "10001", "01010", "00100"),
    "w": ("00000", "00000", "10001", "10001", "10101", "10101", "01010"),
    "x": ("00000", "00000", "10001", "01010", "00100", "01010", "10001"),
    "y": ("00000", "10001", "10001", "10001", "01111", "00001", "01110"),
    "z": ("00000", "00000", "11111", "00010", "00100", "01000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ";": ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "—": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "*": ("00000", "10101", "01110", "11111", "01110", "10101", "00000"),
    "#": ("01010", "01010", "11111", "01010", "11111", "01010", "01010"),
    "°": ("01100", "10010", "10010", "01100", "00000", "00000", "00000"),
    ">": ("01000", "00100", "00010", "00001", "00010", "00100", "01000"),
    "<": ("00010", "00100", "01000", "10000", "01000", "00100", "00010"),
}


class Canvas:
    """An RGB pixel buffer with flat shapes, bitmap text, and PNG output."""

    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bg * (w * h))

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(c)

    def rect(self, x, y, w, h, c):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.set(xx, yy, c)

    def line(self, x0, y0, x1, y1, c):
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        while True:
            self.set(x0, y0, c)
            if x0 == x1 and y0 == y1:
                return
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x0 += sx
            if e2 < dx:
                err += dx
                y0 += sy

    def disc(self, cx, cy, r, c):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                    self.set(xx, yy, c)

    def text(self, x, y, s, scale, c):
        cx = x
        for ch in s:
            glyph = _GLYPHS.get(ch, _GLYPHS[" "])
            for row in range(7):
                bits = glyph[row]
                for col in range(5):
                    if bits[col] == "1":
                        self.rect(cx + col * scale, y + row * scale, scale, scale, c)
            cx += 6 * scale
        return cx

    def text_w(self, s, scale):
        return len(s) * 6 * scale - scale

    def centre(self, y, s, scale, c):
        self.text((self.w - self.text_w(s, scale)) // 2, y, s, scale, c)

    def wrap(self, s, scale, max_w):
        lines, cur = [], ""
        for word in s.split(" "):
            trial = word if not cur else cur + " " + word
            if self.text_w(trial, scale) <= max_w or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
        return lines

    def body(self, x, y, s, max_w):
        """Wrapped body copy; returns the y just past the last line."""
        for ln in self.wrap(s, BODY_SCALE, max_w):
            self.text(x, y, ln, BODY_SCALE, INK)
            y += BODY_LEAD
        return y

    def png_bytes(self):
        raw = bytearray()
        for y in range(self.h):
            raw.append(0)
            raw += self.px[y * self.w * 3:(y + 1) * self.w * 3]

        def chunk(kind, data):
            out = struct.pack(">I", len(data)) + kind + data
            return out + struct.pack(">I", binascii.crc32(kind + data) & 0xFFFFFFFF)

        ihdr = struct.pack(">IIBBBBB", self.w, self.h, 8, 2, 0, 0, 0)
        return (
            b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b"")
        )


# ------------------------------------------------------------------ sections

def draw_masthead(cv):
    cv.rect(0, 0, W, 148, NAVY)
    cv.centre(26, "THE WORLD TODAY", 5, WHITE)
    cv.centre(96, "THURSDAY, 3 DECEMBER 2026", 3, GOLD)
    cv.rect(0, 148, W, 4, GOLD)


def draw_lead(cv):
    cv.text(MARGIN, 176, "THE DAY'S BIGGEST STORY", 2, RED)
    cv.text(MARGIN, 204, "BUFFETT DEAD AT 96", 6, INK)
    cv.body(MARGIN, 268,
             "Warren Buffett, the legendary investor who built Berkshire Hathaway "
             "into an empire, has died at 96. Tributes poured in from world leaders "
             "and the markets he shaped for six decades.", 640)
    # gold coin + chart bars, right of the lead
    cv.disc(868, 300, 62, GOLD)
    cv.disc(868, 300, 52, (232, 196, 90))
    cv.text(852, 272, "$", 4, NAVY)
    for i, bh in enumerate((26, 44, 34, 58, 40)):
        cv.rect(726 + i * 26, 392 - bh, 16, bh, NAVY if i % 2 == 0 else RED)
    cv.rect(720, 392, 150, 3, INK)
    cv.text(726, 404, "BERKSHIRE", 2, GREY)


def draw_train(cv, x, y):
    """Armoured train: body, three windows, three wheels, rail."""
    cv.rect(x, y, 180, 34, NAVY)
    for i in range(3):
        cv.rect(x + 12 + i * 40, y + 8, 26, 16, WHITE)
    for i in range(3):
        cv.disc(x + 34 + i * 56, y + 42, 9, INK)
    cv.rect(x, y + 54, 180, 3, INK)


def draw_capitol(cv, x, y):
    """Capitol dome: dome, beam, three columns, base."""
    cv.disc(x + 45, y + 8, 30, NAVY)
    cv.rect(x, y + 8, 90, 8, NAVY)
    for i in range(3):
        cv.rect(x + i * 40, y + 16, 10, 38, NAVY)
    cv.rect(x - 8, y + 54, 106, 6, NAVY)


def draw_row2(cv):
    x2 = MARGIN + COL_W + COL_GAP
    cv.text(MARGIN, 470, "KIM IN BEIJING", 3, INK)
    cv.text(MARGIN, 500, "FIRST STATE VISIT IN 15 YEARS", 2, RED)
    cv.body(MARGIN, 528,
             "North Korea's Kim Jong Un arrives in Beijing by armoured train "
             "for his first state visit to China in 15 years.", COL_W)
    cv.text(x2, 470, "HOUSE VOTES: EPSTEIN FILES", 3, INK)
    cv.text(x2, 500, "419-4 TO FORCE THEIR RELEASE", 2, RED)
    cv.body(x2, 528,
             "The US House votes 419-4 to force the release of more Epstein files.",
             COL_W)
    draw_train(cv, MARGIN, 606)
    draw_capitol(cv, x2 + 60, 606)


def draw_parliament(cv, x, y):
    """Parliament: dome, beam, four columns, base."""
    cv.disc(x + 100, y + 2, 22, NAVY)
    cv.rect(x, y + 2, 200, 6, NAVY)
    for i in range(4):
        cv.rect(x + 14 + i * 48, y + 14, 12, 44, NAVY)
    cv.rect(x, y + 58, 200, 6, NAVY)


def draw_thermometer(cv, x, y):
    """Thermometer reading +2C: tube, mercury, bulb, label."""
    cv.rect(x, y, 18, 56, NAVY)
    cv.rect(x + 4, y + 4, 10, 40, (232, 240, 244))
    cv.rect(x + 4, y + 24, 10, 20, RED)
    cv.disc(x + 9, y + 56, 13, RED)
    cv.text(x + 36, y + 12, "+2C", 4, RED)


def draw_row3(cv):
    x2 = MARGIN + COL_W + COL_GAP
    cv.text(MARGIN, 712, "INDIA: 850 SEATS", 3, INK)
    cv.text(MARGIN, 742, "WOMEN GET A 33% QUOTA", 2, RED)
    cv.body(MARGIN, 770,
             "Lok Sabha passes the Delimitation Bill: 850 seats, 33% for women.",
             COL_W)
    cv.text(x2, 712, "NOVEMBER PASSES +2C", 3, INK)
    cv.text(x2, 742, "FIRST MONTH OVER THE LINE", 2, RED)
    cv.body(x2, 770,
             "November: the first month on record more than 2C above pre-industrial.",
             COL_W)
    draw_parliament(cv, MARGIN, 828)
    draw_thermometer(cv, x2 + 40, 818)


def draw_ticker(cv):
    cv.rect(0, 902, W, 122, NAVY)
    cv.text(MARGIN, 922, "ALSO TODAY", 3, GOLD)
    y = 956
    for ln in cv.wrap(
        "M7.5 quake off Alaska's Aleutians; tsunami warning issued. "
        "Michael Caine dies at 93. 224 dead as a migrant boat sinks off "
        "Mauritania. Oxford word of the year: \"slopaganda\".",
        BODY_SCALE, W - 2 * MARGIN,
    ):
        cv.text(MARGIN, y, ln, BODY_SCALE, WHITE)
        y += BODY_LEAD


def build_poster():
    cv = Canvas(W, H, PAPER)
    draw_masthead(cv)
    draw_lead(cv)
    cv.rect(MARGIN, 446, W - 2 * MARGIN, 3, INK)
    draw_row2(cv)
    cv.rect(MARGIN, 688, W - 2 * MARGIN, 3, INK)
    draw_row3(cv)
    draw_ticker(cv)
    return cv


def main():
    outdir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    outdir.mkdir(parents=True, exist_ok=True)
    data = build_poster().png_bytes()
    path = outdir / "entry.png"
    path.write_bytes(data)
    path.chmod(0o644)
    assert len(data) <= 1048576, f"entry.png {len(data)} bytes exceeds 1 MiB"
    print(f"wrote {path} ({len(data)} bytes, 1024x1024)")


if __name__ == "__main__":
    main()
