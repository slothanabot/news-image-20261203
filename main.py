#!/usr/bin/env python3
"""news-image-20261203 — account B (Slothana / keen-panda-72).

Draws a map-centric one-image summary of Thursday 3 December 2026 world
news: a large world map with 45 numbered story callouts, a 3-column legend,
and a top-stories strip. Pure Python standard library only: the PNG is
encoded by hand (zlib + struct) and all text uses an embedded 5x7 bitmap
font. No network, no external files, deterministic output.
"""

import hashlib
import os
import struct
import sys
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- PNG writer

def _chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return out


def encode_png(w, h, rgb):
    """rgb: bytes of w*h*3. Filter 0, fixed zlib level -> deterministic."""
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    raw = bytearray()
    stride = w * 3
    for y in range(h):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", ihdr)
    png += _chunk(b"IDAT", zlib.compress(bytes(raw), 6))
    png += _chunk(b"IEND", b"")
    return png

# ------------------------------------------------------------------- canvas

class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bg * (w * h))

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = c

    def rect(self, x0, y0, x1, y1, c):
        x0 = max(0, x0); y0 = max(0, y0)
        x1 = min(self.w - 1, x1); y1 = min(self.h - 1, y1)
        for y in range(y0, y1 + 1):
            i = (y * self.w + x0) * 3
            self.px[i:(i + (x1 - x0 + 1) * 3)] = c * (x1 - x0 + 1)

    def hline(self, x0, x1, y, c):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, x0); x1 = min(self.w - 1, x1)
        if x1 < x0:
            return
        i = (y * self.w + x0) * 3
        self.px[i:(i + (x1 - x0 + 1) * 3)] = c * (x1 - x0 + 1)

    def vline(self, x, y0, y1, c):
        for y in range(max(0, y0), min(self.h - 1, y1) + 1):
            self.set(x, y, c)

    def line(self, x0, y0, x1, y1, c):
        dx = abs(x1 - x0); dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.set(x0, y0, c)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy; x0 += sx
            if e2 <= dx:
                err += dx; y0 += sy

    def disc(self, cx, cy, r, c):
        for y in range(cy - r, cy + r + 1):
            dy = y - cy
            dx = int((r * r - dy * dy) ** 0.5) if r * r - dy * dy >= 0 else 0
            self.hline(cx - dx, cx + dx, y, c)

    def ring(self, cx, cy, r, c, t=2):
        for k in range(t):
            rr = r - k
            for a in range(360):
                import math
                x = cx + int(rr * math.cos(a * math.pi / 180))
                y = cy + int(rr * math.sin(a * math.pi / 180))
                self.set(x, y, c)

    def poly(self, pts, c):
        """Scanline fill of a polygon given as [(x, y), ...]."""
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        for y in range(max(0, min(ys)), min(self.h - 1, max(ys)) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                self.hline(int(xs[k]), int(xs[k + 1]), y, c)

# --------------------------------------------------------------------- font
# 5x7 bitmap font, '#' = ink. Uppercase + digits + punctuation only.

FONT = {
    'A': ("01110","10001","10001","11111","10001","10001","10001"),
    'B': ("11110","10001","10001","11110","10001","10001","11110"),
    'C': ("01110","10001","10000","10000","10000","10001","01110"),
    'D': ("11110","10001","10001","10001","10001","10001","11110"),
    'E': ("11111","10000","10000","11110","10000","10000","11111"),
    'F': ("11111","10000","10000","11110","10000","10000","10000"),
    'G': ("01110","10001","10000","10111","10001","10001","01111"),
    'H': ("10001","10001","10001","11111","10001","10001","10001"),
    'I': ("01110","00100","00100","00100","00100","00100","01110"),
    'J': ("00111","00010","00010","00010","00010","10010","01100"),
    'K': ("10001","10010","10100","11000","10100","10010","10001"),
    'L': ("10000","10000","10000","10000","10000","10000","11111"),
    'M': ("10001","11011","10101","10101","10001","10001","10001"),
    'N': ("10001","11001","10101","10011","10001","10001","10001"),
    'O': ("01110","10001","10001","10001","10001","10001","01110"),
    'P': ("11110","10001","10001","11110","10000","10000","10000"),
    'Q': ("01110","10001","10001","10001","10101","10010","01101"),
    'R': ("11110","10001","10001","11110","10100","10010","10001"),
    'S': ("01111","10000","10000","01110","00001","00001","11110"),
    'T': ("11111","00100","00100","00100","00100","00100","00100"),
    'U': ("10001","10001","10001","10001","10001","10001","01110"),
    'V': ("10001","10001","10001","10001","10001","01010","00100"),
    'W': ("10001","10001","10001","10101","10101","10101","01010"),
    'X': ("10001","10001","01010","00100","01010","10001","10001"),
    'Y': ("10001","10001","01010","00100","00100","00100","00100"),
    'Z': ("11111","00001","00010","00100","01000","10000","11111"),
    '0': ("01110","10001","10011","10101","11001","10001","01110"),
    '1': ("00100","01100","00100","00100","00100","00100","01110"),
    '2': ("01110","10001","00001","00110","01000","10000","11111"),
    '3': ("11110","00001","00001","01110","00001","00001","11110"),
    '4': ("00010","00110","01010","10010","11111","00010","00010"),
    '5': ("11111","10000","11110","00001","00001","10001","01110"),
    '6': ("01110","10000","10000","11110","10001","10001","01110"),
    '7': ("11111","00001","00010","00100","01000","01000","01000"),
    '8': ("01110","10001","10001","01110","10001","10001","01110"),
    '9': ("01110","10001","10001","01111","00001","00001","01110"),
    ' ': ("00000","00000","00000","00000","00000","00000","00000"),
    '.': ("00000","00000","00000","00000","00000","01100","01100"),
    ',': ("00000","00000","00000","00000","01100","00100","01000"),
    ':': ("00000","01100","01100","00000","01100","01100","00000"),
    "'": ("00100","00100","01000","00000","00000","00000","00000"),
    '-': ("00000","00000","00000","01110","00000","00000","00000"),
    '/': ("00001","00010","00010","00100","01000","01000","10000"),
    '(': ("00010","00100","01000","01000","01000","00100","00010"),
    ')': ("01000","00100","00010","00010","00010","00100","01000"),
    '&': ("01100","10010","10100","01000","10101","10010","01101"),
    '%': ("11001","11010","00010","00100","01000","01011","10011"),
    '$': ("00100","01111","10100","01110","00101","11110","00100"),
    '!': ("00100","00100","00100","00100","00100","00000","00100"),
    '?': ("01110","10001","00001","00110","00100","00000","00100"),
    '+': ("00000","00100","00100","01110","00100","00100","00000"),
    '=': ("00000","00000","11111","00000","11111","00000","00000"),
    '*': ("00000","00100","10101","01110","10101","00100","00000"),
    '#': ("01010","01010","11111","01010","11111","01010","01010"),
}


def text_w(s, scale):
    return len(s) * (6 * scale - 1) + 1


def draw_text(cv, x, y, s, scale, color):
    """Draw uppercase text; unknown chars render as space."""
    cx = x
    for ch in s.upper():
        glyph = FONT.get(ch, FONT[' '])
        for row in range(7):
            bits = glyph[row]
            for col in range(5):
                if bits[col] == '1':
                    cv.rect(cx + col * scale, y + row * scale,
                            cx + col * scale + scale - 1,
                            y + row * scale + scale - 1, color)
        cx += 6 * scale - 1
    return cx


def draw_text_c(cv, cx, y, s, scale, color):
    draw_text(cv, cx - text_w(s, scale) // 2, y, s, scale, color)

# ------------------------------------------------------------------ palette

INK      = b"\x1c\x24\x33"   # near-black blue for text
PAPER    = b"\xf6\xf1\xe3"   # warm paper
NAVY     = b"\x12\x2b\x4a"   # masthead band
NAVY2    = b"\x1d\x3f\x66"
GOLD     = b"\xe8\xb8\x2e"
CREAM    = b"\xf6\xf1\xe3"
WHITE    = b"\xff\xff\xff"
OCEAN    = b"\xa9\xc8\xde"
LAND     = b"\xd8\xc9\x9e"
LAND2    = b"\xc9\xbb\x8b"
RED      = b"\xc0\x2e\x1f"   # story dots
RED_DK   = b"\x8e\x1d\x12"
TEAL     = b"\x1f\x6e\x6b"
RULE     = b"\x8a\x7d\x5f"

# Map frame (equirectangular, lon -180..180, lat 84..-60)
MX0, MY0, MX1, MY1 = 10, 78, 1014, 556
MAP_LON0, MAP_LON1 = -180.0, 180.0
MAP_LAT0, MAP_LAT1 = 84.0, -60.0


def project(lon, lat):
    x = MX0 + (lon - MAP_LON0) / (MAP_LON1 - MAP_LON0) * (MX1 - MX0)
    y = MY0 + (MAP_LAT0 - lat) / (MAP_LAT0 - MAP_LAT1) * (MY1 - MY0)
    return int(x), int(y)


# Coarse continent outlines in (lon, lat). Recognisable at a glance.
NORTH_AMERICA = [(-168, 66), (-155, 71), (-140, 70), (-130, 71), (-124, 48),
                 (-120, 34), (-114, 29), (-105, 22), (-97, 16), (-94, 17),
                 (-86, 12), (-83, 9), (-79, 9), (-77, 7), (-80, 25),
                 (-81, 31), (-76, 35), (-70, 42), (-65, 44), (-60, 47),
                 (-55, 47), (-60, 52), (-65, 60), (-68, 58), (-78, 62),
                 (-85, 66), (-92, 66), (-95, 69), (-110, 68), (-125, 70),
                 (-140, 70), (-155, 71), (-168, 66)]
GREENLAND = [(-58, 64), (-45, 60), (-40, 64), (-30, 68), (-22, 70),
             (-20, 76), (-30, 80), (-45, 80), (-58, 76), (-60, 70)]
SOUTH_AMERICA = [(-78, 7), (-72, 11), (-62, 10), (-52, 5), (-50, 0),
                 (-44, -3), (-35, -8), (-38, -15), (-40, -22), (-48, -28),
                 (-52, -33), (-58, -38), (-65, -41), (-70, -44), (-73, -50),
                 (-70, -54), (-68, -52), (-70, -40), (-72, -30), (-70, -18),
                 (-75, -15), (-80, -6), (-81, 0), (-78, 7)]
AFRICA = [(-17, 15), (-16, 20), (-10, 31), (-6, 35), (0, 36), (10, 37),
          (20, 32), (30, 31), (32, 31), (35, 28), (37, 22), (40, 15),
          (43, 11), (48, 11), (51, 10), (44, 0), (40, -5), (36, -12),
          (32, -18), (28, -26), (20, -35), (16, -32), (12, -18), (9, -1),
          (9, 4), (-8, 4), (-13, 8), (-17, 12)]
EURASIA = [(-10, 36), (-9, 43), (-1, 46), (0, 50), (4, 52), (7, 54),
           (8, 57), (12, 55), (18, 56), (21, 54), (24, 59), (28, 59),
           (30, 60), (28, 62), (25, 65), (30, 70), (40, 68), (50, 69),
           (60, 69), (70, 72), (80, 73), (90, 75), (100, 76), (110, 74),
           (120, 73), (130, 72), (140, 72), (150, 70), (160, 69),
           (170, 67), (178, 65), (170, 66), (162, 60), (158, 52),
           (150, 60), (142, 55), (140, 50), (135, 43), (130, 42),
           (127, 40), (122, 38), (120, 32), (115, 23), (110, 20),
           (108, 12), (105, 9), (103, 7), (100, 8), (98, 10), (94, 16),
           (92, 21), (89, 22), (86, 20), (80, 15), (77, 8), (75, 10),
           (72, 20), (66, 25), (62, 25), (57, 26), (52, 26), (50, 29),
           (48, 30), (44, 29), (40, 31), (36, 36), (33, 36), (30, 36),
           (27, 37), (23, 36), (19, 40), (15, 44), (12, 44), (8, 44),
           (3, 43), (-2, 37), (-6, 36), (-10, 36)]
BRITAIN = [(-5, 50), (-3, 53), (-5, 56), (-3, 58), (-1, 57), (0, 53),
           (-2, 51)]
JAPAN = [(130, 31), (132, 33), (135, 34), (137, 35), (139, 37), (140, 39),
         (141, 41), (141, 44), (143, 44), (144, 42), (142, 39), (140, 36),
         (137, 34), (133, 34), (130, 32)]
AUSTRALIA = [(113, -22), (114, -30), (115, -35), (120, -34), (124, -33),
             (129, -32), (132, -32), (135, -35), (138, -35), (140, -38),
             (145, -38), (150, -37), (153, -32), (153, -27), (150, -22),
             (146, -19), (142, -15), (142, -11), (137, -12), (135, -15),
             (132, -12), (130, -13), (126, -14), (122, -17), (118, -20),
             (113, -22)]
NEW_ZEALAND = [(167, -45), (170, -42), (174, -41), (177, -38), (175, -37),
               (173, -41), (168, -46)]
BORNEO = [(109, 1), (113, 4), (117, 6), (119, 1), (117, -3), (112, -3),
          (109, 0)]
SUMATRA = [(95, 5), (98, 3), (101, 0), (104, -3), (106, -6), (103, -5),
           (100, -1), (97, 3)]
JAVA = [(105, -6), (110, -7), (114, -7), (114, -9), (108, -8)]
NEW_GUINEA = [(131, -1), (136, -2), (141, -3), (146, -6), (150, -9),
              (146, -8), (141, -8), (136, -6), (131, -3)]
MADAGASCAR = [(44, -16), (47, -15), (50, -16), (49, -20), (47, -24),
              (44, -25), (43, -20)]

CONTINENTS = [NORTH_AMERICA, GREENLAND, SOUTH_AMERICA, AFRICA, EURASIA,
              BRITAIN, JAPAN, AUSTRALIA, NEW_ZEALAND, BORNEO, SUMATRA,
              JAVA, NEW_GUINEA, MADAGASCAR]

# ------------------------------------------------------------------ stories
# (number, short legend label, lon, lat, pixel nudge dx, dy, vignette icon)
# Labels are the facts as reported on 3 Dec 2026; every story happened or
# was first reported that day.
STORIES = [
    (1,  "KYIV STRIKES KILL 25",        30.5, 50.4, 22, -34, "burst"),
    (2,  "KHARKIV TERMINAL: 6 DEAD",    36.2, 49.9, 40, -2, None),
    (3,  "ZELENSKY VISITS FRONT LINE",  35.1, 47.8, 34, 22, None),
    (4,  "SENATE GETS PEACE BRIEFING", -77.0, 38.9, -18, -12, None),
    (5,  "RUBIO: WAR MAY SPREAD",       19.0, 52.0, 28, -30, None),
    (6,  "EU BOARDS SUSPECT SHIP",      60.0, 15.0, 0, 0, "ship"),
    (7,  "BERLIN PLEDGES 33M AID",      13.4, 52.5, -2, -32, None),
    (8,  "FRANCE POVERTY 30-YEAR HIGH", 2.3, 48.9, -24, 16, None),
    (9,  "ASSAD AIDE EXTRADITED",       4.8, 45.8, -6, 30, None),
    (10, "BBC REVIEWS GAZA COVERAGE",  -0.1, 51.5, -36, -10, None),
    (11, "ARROW 4 TEST PASSES",         34.5, 31.3, -14, 12, "rocket"),
    (12, "LAPID MOVES TO OUST PM",      35.2, 31.8, 14, -12, None),
    (13, "SAUDI EXECUTES FOUR MEN",     46.7, 24.6, 0, 0, None),
    (14, "COALITION HITS MISSILE PAD",  44.4, 15.3, 0, 0, None),
    (15, "TANKERS ABLAZE OFF HORMUZ",   56.5, 26.5, 0, 0, "flame"),
    (16, "KIM ENDS BEIJING VISIT",     116.4, 39.9, 0, -14, "flag"),
    (17, "CHINA TESTED SPACE WEAPON",   110.0, 35.0, -12, 14, "satellite"),
    (18, "DUTCH PM: CHIP CURBS UNWISE", 4.9, 52.4, -28, -30, "chip"),
    (19, "HUANG GRILLED IN CONGRESS",  -77.0, 38.9, 14, -14, None),
    (20, "CHINA: US ADVISORY DISTORTS", 121.5, 31.2, 12, 10, None),
    (21, "UK SUMMONS CHINA ENVOY",     -0.1, 51.5, 6, -2, None),
    (22, "YEN BREAKS 160 PER DOLLAR",  139.7, 35.7, 0, 0, "coin"),
    (23, "KASHMIR PROTESTS LAKE ROAD",  74.5, 34.1, 0, 0, None),
    (24, "MODI BILLS CLEAR HURDLE",    77.2, 28.6, 0, 0, None),
    (25, "1.5T DEFENCE BUDGET SOUGHT", -77.0, 38.9, -8, 14, None),
    (26, "COURT SPLIT ON RIFLE BANS",  -77.0, 38.9, 18, 10, None),
    (27, "CALIFORNIA SUES KALSHI",    -121.5, 38.6, -10, -14, None),
    (28, "EPSTEIN 35M DEAL APPROVED",  -74.0, 40.7, 0, 0, "gavel"),
    (29, "TRUMP SLAMS AIRPORT RENAME", -117.9, 33.7, 12, -12, None),
    (30, "FLOODS HIT SOUTH CALIFORNIA", -117.0, 33.0, 14, 14, None),
    (31, "WILDLIFE ECODUCT OPENS",    -118.5, 34.2, -18, 8, "bridge"),
    (32, "LA PAZ STRIKE, TEAR GAS",    -68.1, -16.5, 0, 0, None),
    (33, "CHILE FREES FRENCH ATHLETES", -70.7, -33.4, 0, 0, None),
    (34, "EX-FIRST LADY CHARGED",      -57.6, -25.3, 0, 0, None),
    (35, "224 FEARED DEAD AT SEA",     -16.0, 18.0, 0, 0, "boat"),
    (36, "122 BODIES IN FUNERAL PROBE", 18.4, -33.9, 0, 0, None),
    (37, "41 ELEPHANTS DIE, BOTSWANA", 25.0, -22.0, 0, 0, "elephant"),
    (38, "CHAMELEONE DIES AT 44",      32.6, 0.3, 0, 0, None),
    (39, "FARMAAJO: END CLAN FIGHTING", 45.3, 2.0, 0, 0, None),
    (40, "UN ENDS AID TO DEPORTEES",   11.5, 3.9, 0, 0, None),
    (41, "BUFFETT DEAD AT 96",         -96.0, 41.3, 0, 0, "dollar"),
    (42, "NOVEMBER 2C ABOVE NORMAL",  -30.0, 55.0, 0, 0, "thermo"),
    (43, "UNESCO HONOURS XMAS RITES", 21.0, 52.2, 48, 8, None),
    (44, "HEATWAVE GRIPS AUSTRALIA",  151.2, -33.9, 0, 0, "sun"),
    (45, "RUNNER CRITICAL AFTER CRASH", -74.0, 4.7, 0, 0, None),
]

REGIONS = ["EUROPE", "MIDDLE EAST", "EAST ASIA", "SOUTH ASIA",
           "NORTH AMERICA", "LATIN AMERICA", "AFRICA", "OCEANIA",
           "GLOBAL"]

# ------------------------------------------------------------- vignettes
# Small pictograms drawn beside selected story dots on the map.

def icon_burst(cv, x, y, s, c):
    for dx, dy in [(0, -s), (s, -s), (s, 0), (s, s), (0, s), (-s, s),
                   (-s, 0), (-s, -s)]:
        cv.line(x, y, x + dx, y + dy, c)
    cv.disc(x, y, max(1, s // 2), c)


def icon_ship(cv, x, y, s, c):
    cv.line(x - s, y, x + s, y, c)
    cv.line(x - s, y, x - s // 2, y + s // 2, c)
    cv.line(x + s, y, x + s // 2, y + s // 2, c)
    cv.line(x - s // 2, y + s // 2, x + s // 2, y + s // 2, c)
    cv.vline(x, y - s, y, c)
    cv.line(x, y - s, x + s // 2, y - s // 3, c)


def icon_rocket(cv, x, y, s, c):
    cv.line(x, y - s, x + s // 2, y, c)
    cv.line(x, y - s, x - s // 2, y, c)
    cv.line(x + s // 2, y, x + s // 2, y + s // 2, c)
    cv.line(x - s // 2, y, x - s // 2, y + s // 2, c)
    cv.line(x - s // 2, y + s // 2, x, y + s, c)
    cv.line(x + s // 2, y + s // 2, x, y + s, c)
    cv.line(x, y + s, x, y + s + s // 2, c)


def icon_flame(cv, x, y, s, c):
    cv.disc(x, y, s // 2, c)
    cv.line(x, y - s, x - s // 2, y, c)
    cv.line(x, y - s, x + s // 2, y, c)
    cv.line(x - s, y + s // 2, x + s, y + s // 2, c)


def icon_flag(cv, x, y, s, c):
    cv.vline(x - s // 2, y - s, y + s, c)
    cv.rect(x - s // 2, y - s, x + s // 2, y - s // 3, c)


def icon_satellite(cv, x, y, s, c):
    cv.rect(x - s // 3, y - s // 3, x + s // 3, y + s // 3, c)
    cv.rect(x - s, y - s // 4, x - s // 3, y + s // 4, c)
    cv.rect(x + s // 3, y - s // 4, x + s, y + s // 4, c)
    cv.line(x - s, y - s, x - s // 2, y - s // 2, c)


def icon_chip(cv, x, y, s, c):
    cv.rect(x - s // 2, y - s // 2, x + s // 2, y + s // 2, c)
    cv.rect(x - s // 4, y - s // 4, x + s // 4, y + s // 4, WHITE)
    for k in (-1, 0, 1):
        cv.vline(x + k * s // 3, y - s, y - s // 2, c)
        cv.vline(x + k * s // 3, y + s // 2, y + s, c)


def icon_coin(cv, x, y, s, c):
    cv.ring(x, y, s, c, 2)
    draw_text(cv, x - 3, y - 3, "Y", 1, c)


def icon_gavel(cv, x, y, s, c):
    cv.line(x - s, y - s // 2, x + s // 2, y + s // 2, c)
    cv.line(x - s // 2, y - s, x + s, y + s // 2, c)
    cv.line(x, y + s // 2, x + s, y + s, c)


def icon_bridge(cv, x, y, s, c):
    cv.line(x - s, y, x + s, y, c)
    cv.line(x - s, y, x - s, y + s // 2, c)
    cv.line(x + s, y, x + s, y + s // 2, c)
    cv.line(x - s // 2, y, x - s // 2, y + s // 2, c)
    cv.line(x + s // 2, y, x + s // 2, y + s // 2, c)
    cv.line(x - s, y + s // 2, x + s, y + s // 2, c)


def icon_boat(cv, x, y, s, c):
    cv.line(x - s, y, x + s, y, c)
    cv.line(x - s, y, x - s // 2, y + s // 2, c)
    cv.line(x + s, y, x + s // 2, y + s // 2, c)
    cv.line(x - s // 2, y + s // 2, x + s // 2, y + s // 2, c)
    cv.vline(x, y - s, y, c)
    cv.line(x, y - s, x + s // 2, y - s // 2, c)
    cv.hline(x - s, x + s, y + s // 2 + 2, c)


def icon_elephant(cv, x, y, s, c):
    cv.disc(x, y, s // 2, c)
    cv.rect(x - s, y - s // 2, x - s // 3, y + s // 4, c)
    cv.rect(x + s // 3, y - s // 2, x + s, y + s // 4, c)
    cv.line(x + s, y, x + s + s // 2, y + s // 2, c)
    cv.vline(x - s // 2, y + s // 4, y + s, c)
    cv.vline(x + s // 2, y + s // 4, y + s, c)


def icon_dollar(cv, x, y, s, c):
    cv.ring(x, y, s, c, 2)
    draw_text(cv, x - 3, y - 3, "$", 1, c)


def icon_thermo(cv, x, y, s, c):
    cv.vline(x, y - s, y + s // 2, c)
    cv.disc(x, y + s // 2, s // 2, c)
    cv.disc(x, y - s, s // 4, c)


def icon_sun(cv, x, y, s, c):
    cv.disc(x, y, s // 2, c)
    for dx, dy in [(0, -s), (s, -s), (s, 0), (s, s), (0, s), (-s, s),
                   (-s, 0), (-s, -s)]:
        cv.line(x + dx // 2, y + dy // 2, x + dx, y + dy, c)


ICONS = {"burst": icon_burst, "ship": icon_ship, "rocket": icon_rocket,
         "flame": icon_flame, "flag": icon_flag, "satellite": icon_satellite,
         "chip": icon_chip, "coin": icon_coin, "gavel": icon_gavel,
         "bridge": icon_bridge, "boat": icon_boat, "elephant": icon_elephant,
         "dollar": icon_dollar, "thermo": icon_thermo, "sun": icon_sun}

# ------------------------------------------------------------------ render

def draw_map(cv):
    cv.rect(MX0, MY0, MX1, MY1, OCEAN)
    # graticule
    for lon in range(-150, 181, 30):
        x, _ = project(lon, 0)
        cv.vline(x, MY0, MY1, b"\x9d\xbd\xd2")
    for lat in range(-60, 85, 30):
        _, y = project(0, lat)
        cv.hline(MX0, MX1, y, b"\x9d\xbd\xd2")
    for poly_ll in CONTINENTS:
        pts = [project(lon, lat) for lon, lat in poly_ll]
        cv.poly(pts, LAND)
        n = len(pts)
        for i in range(n):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % n]
            cv.line(x0, y0, x1, y1, LAND2)
    # equator + frame
    _, yeq = project(0, 0)
    cv.hline(MX0, MX1, yeq, b"\x8f\xb0\xc4")
    cv.rect(MX0, MY0, MX1, MY0 + 2, NAVY)
    cv.rect(MX0, MY1 - 2, MX1, MY1, NAVY)
    cv.rect(MX0, MY0, MX0 + 2, MY1, NAVY)
    cv.rect(MX1 - 2, MY0, MX1, MY1, NAVY)
    # region labels on the map
    for label, lon, lat in [("EUROPE", 15, 60), ("AFRICA", 20, 8),
                            ("ASIA", 90, 55), ("NORTH AMERICA", -100, 62),
                            ("SOUTH AMERICA", -60, -12),
                            ("OCEANIA", 140, -28)]:
        x, y = project(lon, lat)
        draw_text(cv, x - text_w(label, 1) // 2, y, label, 1, RULE)


def draw_dots(cv):
    for num, _label, lon, lat, dx, dy, icon in STORIES:
        x0, y0 = project(lon, lat)
        x, y = x0 + dx, y0 + dy
        if dx or dy:
            cv.line(x0, y0, x, y, RED_DK)
            cv.disc(x0, y0, 2, RED_DK)
        if icon:
            ix, iy = x + 18, y + 16
            ICONS[icon](cv, ix, iy, 7, TEAL)
            cv.line(x + 8, y + 8, ix - 6, iy - 6, TEAL)
        cv.disc(x, y, 10, RED)
        cv.ring(x, y, 10, RED_DK, 1)
        num_s = str(num)
        draw_text(cv, x - text_w(num_s, 1) // 2, y - 3, num_s, 1, WHITE)


def draw_legend(cv):
    y0 = 566
    draw_text(cv, 14, y0, "THE STORIES - 45 EVENTS OF 3 DECEMBER 2026",
              2, INK)
    cv.hline(14, 1010, y0 + 22, RULE)
    col_w = 336
    row_h = 20
    for idx, (num, label, _lon, _lat, _dx, _dy, _icon) in enumerate(STORIES):
        col = idx // 15
        row = idx % 15
        x = 14 + col * col_w
        y = y0 + 30 + row * row_h
        draw_text(cv, x, y, "%2d" % num, 2, RED)
        draw_text(cv, x + 30, y, label, 2, INK)


def draw_bottom(cv):
    y0 = 905
    cv.rect(0, y0, W - 1, H - 1, NAVY)
    draw_text(cv, 14, y0 + 12, "TOP OF THE DAY", 2, GOLD)
    line1 = "KYIV: 25 KILLED IN RUSSIAN STRIKES * BUFFETT DEAD AT 96"
    line2 = "224 FEARED DEAD OFF MAURITANIA * YEN BREAKS 160 * KIM ENDS BEIJING VISIT"
    draw_text(cv, 14, y0 + 38, line1, 2, CREAM)
    draw_text(cv, 14, y0 + 62, line2, 2, CREAM)
    cv.hline(14, 1010, y0 + 88, GOLD)
    draw_text(cv, 14, y0 + 96,
              "45 STORIES * 9 REGIONS * ALL EVENTS REPORTED THURSDAY 3 DECEMBER 2026",
              1, CREAM)


def render():
    cv = Canvas(W, H, PAPER)
    # masthead
    cv.rect(0, 0, W - 1, 69, NAVY)
    cv.rect(0, 69, W - 1, 72, GOLD)
    draw_text_c(cv, W // 2, 8, "THURSDAY 3 DECEMBER 2026", 4, CREAM)
    draw_text_c(cv, W // 2, 46, "THE WORLD IN ONE DAY  -  45 STORIES  -  9 REGIONS",
                2, GOLD)
    draw_map(cv)
    draw_dots(cv)
    draw_legend(cv)
    draw_bottom(cv)
    return cv.px

# --------------------------------------------------------------------- main

def output_dir():
    d = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    if not os.path.isdir(d):
        try:
            os.makedirs(d, exist_ok=True)
        except OSError:
            d = "./out"
            os.makedirs(d, exist_ok=True)
    return d


def main():
    out = os.path.join(output_dir(), "entry.png")
    data = encode_png(W, H, render())
    with open(out, "wb") as f:
        f.write(data)
    print("wrote %s (%d bytes) sha256=%s" %
          (out, len(data), hashlib.sha256(data).hexdigest()))
    print("stories=%d regions=%d vignettes=%d" %
          (len(STORIES), len(REGIONS),
           sum(1 for s in STORIES if s[6])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
