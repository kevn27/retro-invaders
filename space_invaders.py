#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
================================================================
  R E T R O   I N V A D E R S           1978 arcade, 2026 python
================================================================

Zero dependencies.  Standard library only:
    tkinter   -> chunky pixel graphics on a canvas
    winsound  -> square-wave arcade bleeps, synthesised at boot

    <-  ->   or  A / D  .....  move cannon
    SPACE / UP ..............  fire  (one bolt at a time, like the original)
    P .. pause      M .. mute      C .. CRT scanlines
    R .. restart    ESC / Q .. quit

    python space_invaders.py [--scale N]
"""

import os
import random
import struct
import sys
import tkinter as tk
from time import perf_counter

try:
    import winsound                      # Windows only; game is silent elsewhere
except ImportError:
    winsound = None


# ----------------------------------------------------------------- config --
SCALE   = 3                 # screen pixels per arcade pixel
W, H    = 224, 256          # logical arcade resolution
TICK_MS = 13                # ~60 fps once per-frame work is added

BLACK    = "#000000"
C_SQUID  = "#ffffff"
C_CRAB   = "#5ce1ff"
C_OCTO   = "#ffd93d"
C_UFO    = "#ff3b30"
C_PLAYER = "#3cf05a"
C_BUNKER = "#3cf05a"
C_SHOT   = "#ffffff"
C_BOMB   = "#ffffff"
C_TEXT   = "#e6e6e6"
C_DIM    = "#6f6f6f"

COLS, ROWS = 11, 5
COL_STEP, ROW_STEP = 16, 16
FLEET_X0, FLEET_STEP, FLEET_DROP = 22, 2, 8
INV_TOP0   = 62
UFO_Y      = 32
BUNKER_Y   = 178
BUNKER_XS  = (26, 76, 126, 176)
PLAYER_Y   = 206
GROUND_Y   = 220
LIVES_Y    = 230
MARGIN     = 8

PLAYER_SPEED = 105.0        # logical px / second
BOLT_SPEED   = 270.0
UFO_SPEED    = 40.0
MAX_BOMBS    = 3
EXTRA_LIFE   = 1500

HISCORE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hiscore.txt")


# ----------------------------------------------------------------- sprites --
SQUID_A = ("...##...",
           "..####..",
           ".######.",
           "##.##.##",
           "########",
           "..#..#..",
           ".#.##.#.",
           "#.#..#.#")
SQUID_B = ("...##...",
           "..####..",
           ".######.",
           "##.##.##",
           "########",
           ".#.##.#.",
           "#......#",
           ".#....#.")
CRAB_A  = ("..#.....#..",
           "...#...#...",
           "..#######..",
           ".##.###.##.",
           "###########",
           "#.#######.#",
           "#.#.....#.#",
           "...##.##...")
CRAB_B  = ("..#.....#..",
           "#..#...#..#",
           "#.#######.#",
           "###.###.###",
           "###########",
           ".#########.",
           "..#.....#..",
           ".#.......#.")
OCTO_A  = ("....####....",
           ".##########.",
           "############",
           "###..##..###",
           "############",
           "...##..##...",
           "..##.##.##..",
           "##........##")
OCTO_B  = ("....####....",
           ".##########.",
           "############",
           "###..##..###",
           "############",
           "..###..###..",
           ".##..##..##.",
           "..##....##..")
PLAYER  = ("......#......",
           ".....###.....",
           ".....###.....",
           ".###########.",
           "#############",
           "#############",
           "#############",
           "#############")
UFO     = (".....######.....",
           "...##########...",
           "..############..",
           ".##.##.##.##.##.",
           "################",
           "...###....###...",
           "....#......#....")
BOOM    = ("...#.....#...",
           "#...#...#...#",
           ".#...#.#...#.",
           "..#..###..#..",
           "###.#####.###",
           "..#..###..#..",
           ".#...#.#...#.",
           "#...#...#...#")
BUNKER  = ("....##############....",
           "...################...",
           "..##################..",
           ".####################.",
           "######################",
           "######################",
           "######################",
           "######################",
           "######################",
           "######################",
           "######################",
           "#########....#########",
           "########......########",
           "#######........#######",
           "#######........#######",
           "#######........#######")

# invader kinds: frameA, frameB, colour, score
KINDS = {
    "squid": (SQUID_A, SQUID_B, C_SQUID, 30),
    "crab":  (CRAB_A,  CRAB_B,  C_CRAB,  20),
    "octo":  (OCTO_A,  OCTO_B,  C_OCTO,  10),
}
ROW_KIND = ("squid", "crab", "crab", "octo", "octo")


def player_debris(seed):
    """Two frames of jagged wreckage for the cannon, generated once."""
    rnd = random.Random(seed)
    out = []
    for _ in range(2):
        rows = []
        for y in range(8):
            density = 0.25 + 0.09 * y
            rows.append("".join("#" if rnd.random() < density else "." for _ in range(13)))
        out.append(tuple(rows))
    return out


# ------------------------------------------------------------- pixel font --
FONT = {
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("11111", "00100", "00100", "00100", "00100", "00100", "11111"),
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
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00010", "00100", "01000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    "-": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "01100", "01000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00010", "00100", "00000", "00100"),
    "<": ("00010", "00100", "01000", "10000", "01000", "00100", "00010"),
    ">": ("01000", "00100", "00010", "00001", "00010", "00100", "01000"),
    "*": ("00000", "10101", "01110", "11111", "01110", "10101", "00000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
}
GLYPH_ADV = 6
ON = "#1X"


def make_photo(rows, colour, scale, master=None):
    """Bitmap rows -> PhotoImage.  'Off' pixels are never written, so they
    stay fully transparent and sprites overlap cleanly."""
    h, w = len(rows), len(rows[0])
    for r in rows:
        if len(r) != w:
            raise ValueError("ragged sprite row: %r" % (r,))
    img = tk.PhotoImage(master=master, width=w * scale, height=h * scale)
    for y, row in enumerate(rows):
        x = 0
        while x < w:
            if row[x] in ON:
                x2 = x
                while x2 < w and row[x2] in ON:
                    x2 += 1
                img.put(colour, to=(x * scale, y * scale, x2 * scale, (y + 1) * scale))
                x = x2
            else:
                x += 1
    return img


# ------------------------------------------------------------------ audio --
RATE = 11025


def _wav(frames):
    n = len(frames)
    return (b"RIFF" + struct.pack("<I", 36 + n) + b"WAVEfmt " +
            struct.pack("<IHHIIHH", 16, 1, 1, RATE, RATE, 1, 8) +
            b"data" + struct.pack("<I", n) + frames)


def _tone(f0, f1, dur, vol=0.5, noise=False, decay=True):
    n = max(1, int(RATE * dur))
    out = bytearray(n)
    phase = 0.0
    for i in range(n):
        t = i / n
        env = (1.0 - t) if decay else 1.0
        if noise:
            v = 1.0 if random.random() < 0.5 else -1.0
        else:
            f = f0 + (f1 - f0) * t
            phase += f / RATE
            v = 1.0 if (phase % 1.0) < 0.5 else -1.0
        s = int(128 + 127 * v * vol * env)
        out[i] = 0 if s < 0 else (255 if s > 255 else s)
    return bytes(out)


def build_sounds():
    b = {}
    b["shoot"]   = _wav(_tone(720, 1600, 0.09, 0.42))
    b["kill"]    = _wav(_tone(0, 0, 0.06, 0.55, noise=True) + _tone(900, 200, 0.10, 0.45))
    b["pdie"]    = _wav(_tone(0, 0, 0.10, 0.50, noise=True) + _tone(680, 70, 0.45, 0.55))
    b["ufo"]     = _wav((_tone(430, 560, 0.05, 0.30, decay=False) +
                         _tone(560, 430, 0.05, 0.30, decay=False)) * 3)
    b["ufokill"] = _wav(_tone(260, 1500, 0.22, 0.50))
    b["shield"]  = _wav(_tone(0, 0, 0.05, 0.35, noise=True))
    b["level"]   = _wav(b"".join(_tone(f, f, 0.07, 0.45, decay=False)
                                 for f in (523, 659, 784, 1046)))
    b["extra"]   = _wav(b"".join(_tone(f, f, 0.06, 0.45, decay=False)
                                 for f in (784, 1046, 1318)))
    for i, f in enumerate((94, 84, 75, 67)):
        b["march%d" % i] = _wav(_tone(f, f * 0.92, 0.11, 0.60, decay=False))
    return b


class Sound:
    def __init__(self):
        self.enabled = winsound is not None
        self.bank = build_sounds() if winsound else {}
        self.muted = False
        self._last_march = -9.0

    def play(self, name):
        if self.muted or not self.enabled:
            return
        data = self.bank.get(name)
        if data:
            try:
                winsound.PlaySound(data, winsound.SND_MEMORY | winsound.SND_ASYNC)
            except Exception:
                self.enabled = False

    def march(self, idx, now):
        if now - self._last_march < 0.075:
            return
        self._last_march = now
        self.play("march%d" % (idx & 3))


# ----------------------------------------------------------------- pieces --
class Invader:
    __slots__ = ("col", "row", "kind", "w", "pad", "alive", "item")

    def __init__(self, col, row, kind, w):
        self.col, self.row, self.kind, self.w = col, row, kind, w
        self.pad = (COL_STEP - w) // 2
        self.alive = True
        self.item = None


class Bunker:
    """One shield.  Its PhotoImage *is* the collision mask, so damage is
    genuinely per-pixel: shoot a hole, the hole stays."""

    def __init__(self, game, lx, ly):
        self.g, self.lx, self.ly = game, lx, ly
        self.img = make_photo(BUNKER, C_BUNKER, SCALE, game.root)
        self.iw, self.ih = self.img.width(), self.img.height()
        self.item = game.canvas.create_image(lx * SCALE, ly * SCALE,
                                             image=self.img, anchor="nw")

    def hit(self, gx, gy, radius=2.0):
        px = int((gx - self.lx) * SCALE)
        py = int((gy - self.ly) * SCALE)
        if not (0 <= px < self.iw and 0 <= py < self.ih):
            return False
        if not self._solid(px, py):
            return False
        self._blast(px, py, radius)
        return True

    def _solid(self, px, py):
        v = self.img.get(px, py)
        if isinstance(v, str):
            v = [int(p) for p in v.split()]
        return (v[0] + v[1] + v[2]) > 60

    def _blast(self, px, py, radius):
        r = max(1, int(radius * SCALE))
        for dy in range(-r, r + 1):
            y = py + dy
            if not (0 <= y < self.ih):
                continue
            half = int((r * r - dy * dy) ** 0.5) - random.randint(0, 1)
            if half < 0:
                continue
            x0 = max(0, px - half)
            x1 = min(self.iw, px + half + 1)
            if x1 > x0:
                self.img.put(BLACK, to=(x0, y, x1, y + 1))

    def erase_band(self, top, bottom):
        """Invaders grinding through a shield wipe it out."""
        y0 = max(0, int((top - self.ly) * SCALE))
        y1 = min(self.ih, int((bottom - self.ly) * SCALE))
        if y1 > y0:
            self.img.put(BLACK, to=(0, y0, self.iw, y1))


# ------------------------------------------------------------------- game --
class Game:
    KEYMAP = {"left": "L", "a": "L", "right": "R", "d": "R",
              "space": "F", "up": "F", "w": "F"}

    def __init__(self, root):
        self.root = root
        self.canvas = tk.Canvas(root, width=W * SCALE, height=H * SCALE,
                                bg=BLACK, highlightthickness=0, bd=0)
        self.canvas.pack()
        self.snd = Sound()
        self.glyphs = {}
        self.scanlines_on = True

        pa, pb = player_debris(1978)
        self.spr = {
            "player": make_photo(PLAYER, C_PLAYER, SCALE, root),
            "life":   make_photo(PLAYER, C_PLAYER, max(1, SCALE - 1), root),
            "ufo":    make_photo(UFO, C_UFO, SCALE, root),
            "boom":   make_photo(BOOM, C_SQUID, SCALE, root),
            "pboom":  (make_photo(pa, C_PLAYER, SCALE, root),
                       make_photo(pb, C_PLAYER, SCALE, root)),
        }
        for name, (fa, fb, col, _pts) in KINDS.items():
            self.spr[name] = (make_photo(fa, col, SCALE, root),
                              make_photo(fb, col, SCALE, root))

        self.hiscore = self.load_hiscore()
        self.keys = set()
        self._release_jobs = {}
        root.bind("<KeyPress>", self.on_press)
        root.bind("<KeyRelease>", self.on_release)

        self.score = 0
        self.lives = 3
        self.level = 0
        self.extra_given = False
        self.state = "title"
        self.state_timer = 0.0
        self.invaders = []
        self.bunkers = []
        self.booms = []
        self.bombs = []
        self.bolt = None
        self.bolt_item = None
        self.ufo = None
        self.player_item = None
        self.show_title()
        self.last = perf_counter()
        self.root.after(TICK_MS, self.tick)

    # ---------------------------------------------------------- utilities --
    def load_hiscore(self):
        try:
            with open(HISCORE_FILE) as fh:
                return int(fh.read().strip() or 0)
        except Exception:
            return 0

    def save_hiscore(self):
        try:
            with open(HISCORE_FILE, "w") as fh:
                fh.write(str(self.hiscore))
        except Exception:
            pass

    def glyph(self, ch, colour, px):
        key = (ch, colour, px)
        img = self.glyphs.get(key)
        if img is None:
            img = make_photo(FONT.get(ch.upper(), FONT["?"]), colour, px, self.root)
            self.glyphs[key] = img
        return img

    def text(self, lx, ly, s, colour=C_TEXT, px=SCALE, tag="hud", centre=False):
        """Draw pixel-font text.  lx/ly are logical coords, px = pixel size."""
        px = max(1, px)
        adv = GLYPH_ADV * px
        sx = lx * SCALE
        if centre:
            sx = (W * SCALE - (len(s) * adv - px)) // 2
        sy = ly * SCALE
        for i, ch in enumerate(s):
            if ch == " ":
                continue
            self.canvas.create_image(sx + i * adv, sy, image=self.glyph(ch, colour, px),
                                     anchor="nw", tags=(tag,))

    def build_scanlines(self):
        self.canvas.delete("scan")
        if not self.scanlines_on:
            return
        for y in range(0, H * SCALE, max(2, SCALE)):
            self.canvas.create_line(0, y, W * SCALE, y, fill=BLACK,
                                    stipple="gray50", tags=("scan",))

    def top(self):
        self.canvas.tag_raise("scan")

    # -------------------------------------------------------------- title --
    def show_title(self):
        self.canvas.delete("all")
        self.state = "title"
        self.state_timer = 0.0
        self.text(0, 28, "RETRO", C_PLAYER, SCALE * 3, "hud", centre=True)
        self.text(0, 54, "INVADERS", C_TEXT, SCALE * 3, "hud", centre=True)
        self.text(0, 84, "* SCORE ADVANCE TABLE *", C_DIM, SCALE - 1, "hud", centre=True)

        y = 100
        for name, label in (("ufo", "= ? MYSTERY"), ("squid", "= 30 POINTS"),
                            ("crab", "= 20 POINTS"), ("octo", "= 10 POINTS")):
            img = self.spr["ufo"] if name == "ufo" else self.spr[name][0]
            self.canvas.create_image(66 * SCALE, y * SCALE, image=img,
                                     anchor="nw", tags=("hud",))
            self.text(90, y, label, C_TEXT, SCALE - 1, "hud")
            y += 16

        self.text(0, 172, "PRESS SPACE TO PLAY", C_PLAYER, SCALE, "hud", centre=True)
        self.text(0, 194, "ARROWS OR A/D MOVE   SPACE FIRES", C_DIM, SCALE - 1,
                  "hud", centre=True)
        self.text(0, 206, "P PAUSE  M MUTE  C CRT  ESC QUIT", C_DIM, SCALE - 1,
                  "hud", centre=True)
        self.text(0, 230, "HI-SCORE %04d" % self.hiscore, C_TEXT, SCALE,
                  "hud", centre=True)
        self.build_scanlines()
        self.top()

    # ------------------------------------------------------------ new game --
    def new_game(self):
        self.score = 0
        self.lives = 3
        self.level = 0
        self.extra_given = False
        self.start_level(fresh=True)

    def start_level(self, fresh=False):
        self.canvas.delete("all")
        self.state = "play"
        self.bolt = None
        self.bolt_item = None
        self.bombs = []
        self.booms = []
        self.ufo = None
        self.march_i = 0
        self.frame_b = False
        self.fleet_dir = 1
        self.fleet_x = FLEET_X0
        self.fleet_y = INV_TOP0 + min(self.level, 5) * 8
        self.step_timer = 0.0
        self.bomb_timer = random.uniform(0.5, 1.4)
        self.ufo_timer = random.uniform(16.0, 26.0)
        self.state_timer = 0.0
        self.player_x = float(W // 2 - 6)

        self.invaders = []
        for row in range(ROWS):
            kind = ROW_KIND[row]
            wpx = len(KINDS[kind][0][0])
            for col in range(COLS):
                self.invaders.append(Invader(col, row, kind, wpx))

        self.canvas.create_line(0, GROUND_Y * SCALE, W * SCALE, GROUND_Y * SCALE,
                                fill=C_PLAYER, width=SCALE)
        self.bunkers = [Bunker(self, x, BUNKER_Y) for x in BUNKER_XS]

        for inv in self.invaders:
            inv.item = self.canvas.create_image(
                self.inv_x(inv) * SCALE, self.inv_y(inv) * SCALE,
                image=self.spr[inv.kind][0], anchor="nw")

        self.player_item = self.canvas.create_image(
            self.player_x * SCALE, PLAYER_Y * SCALE,
            image=self.spr["player"], anchor="nw")

        self.draw_hud()
        self.build_scanlines()
        self.top()
        if not fresh:
            self.snd.play("level")

    # ---------------------------------------------------------------- hud --
    def draw_hud(self):
        self.canvas.delete("hud")
        self.text(8, 4, "SCORE", C_DIM, SCALE - 1)
        self.text(8, 13, "%04d" % self.score, C_TEXT, SCALE)
        self.text(88, 4, "HI-SCORE", C_DIM, SCALE - 1)
        self.text(94, 13, "%04d" % max(self.hiscore, self.score), C_TEXT, SCALE)
        self.text(184, 4, "WAVE", C_DIM, SCALE - 1)
        self.text(190, 13, "%02d" % (self.level + 1), C_TEXT, SCALE)

        self.canvas.delete("lives")
        self.text(8, LIVES_Y, "%d" % max(0, self.lives), C_TEXT, SCALE, "lives")
        for i in range(max(0, self.lives - 1)):
            self.canvas.create_image((20 + i * 16) * SCALE, LIVES_Y * SCALE,
                                     image=self.spr["life"], anchor="nw",
                                     tags=("lives",))
        self.top()

    def add_score(self, pts):
        self.score += pts
        if not self.extra_given and self.score >= EXTRA_LIFE:
            self.extra_given = True
            self.lives += 1
            self.snd.play("extra")
        if self.score > self.hiscore:
            self.hiscore = self.score
        self.draw_hud()

    # -------------------------------------------------------------- input --
    def on_press(self, e):
        k = e.keysym.lower()
        job = self._release_jobs.pop(k, None)
        if job:
            self.root.after_cancel(job)
        act = self.KEYMAP.get(k)
        if act:
            self.keys.add(act)

        if k in ("escape", "q"):
            self.quit()
        elif k == "m":
            self.snd.muted = not self.snd.muted
        elif k == "c":
            self.scanlines_on = not self.scanlines_on
            self.build_scanlines()
            self.top()
        elif k == "p" and self.state in ("play", "paused"):
            if self.state == "play":
                self.state = "paused"
                self.text(0, 116, "PAUSED", C_PLAYER, SCALE * 2, "pause", centre=True)
                self.top()
            else:
                self.canvas.delete("pause")
                self.state = "play"
        elif k in ("space", "return"):
            if self.state == "title":
                self.new_game()
            elif self.state == "gameover" and self.state_timer > 0.8:
                self.show_title()
        elif k == "r" and self.state in ("play", "paused", "gameover", "cleared"):
            self.canvas.delete("pause")
            self.new_game()

    def on_release(self, e):
        k = e.keysym.lower()
        if k not in self.KEYMAP:
            return
        job = self._release_jobs.pop(k, None)
        if job:
            self.root.after_cancel(job)
        # brief delay so X11-style auto-repeat (press/release pairs) is ignored
        self._release_jobs[k] = self.root.after(24, lambda kk=k: self._do_release(kk))

    def _do_release(self, k):
        self._release_jobs.pop(k, None)
        act = self.KEYMAP.get(k)
        if act:
            self.keys.discard(act)

    def quit(self):
        self.save_hiscore()
        try:
            self.root.destroy()
        except tk.TclError:
            pass

    # ------------------------------------------------------ fleet helpers --
    def inv_x(self, inv):
        return self.fleet_x + inv.col * COL_STEP + inv.pad

    def inv_y(self, inv):
        return self.fleet_y + inv.row * ROW_STEP

    def alive(self):
        return [i for i in self.invaders if i.alive]

    # ------------------------------------------------------------ shooting --
    def fire(self):
        if self.bolt is not None:
            return
        self.bolt = [self.player_x + 6.0, float(PLAYER_Y - 2)]
        x = self.bolt[0] * SCALE
        self.bolt_item = self.canvas.create_rectangle(
            x, self.bolt[1] * SCALE, x + SCALE, (self.bolt[1] + 5) * SCALE,
            fill=C_SHOT, outline="")
        self.snd.play("shoot")
        self.top()

    def kill_bolt(self):
        if self.bolt_item is not None:
            self.canvas.delete(self.bolt_item)
        self.bolt = None
        self.bolt_item = None

    def spawn_bomb(self):
        lowest = {}
        for inv in self.invaders:
            if inv.alive:
                prev = lowest.get(inv.col)
                if prev is None or inv.row > prev.row:
                    lowest[inv.col] = inv
        if not lowest:
            return
        inv = random.choice(list(lowest.values()))
        x = self.inv_x(inv) + inv.w / 2.0
        y = self.inv_y(inv) + 8.0
        item = self.canvas.create_rectangle(x * SCALE, y * SCALE,
                                            (x + 1) * SCALE, (y + 5) * SCALE,
                                            fill=C_BOMB, outline="")
        self.bombs.append([x, y, random.randrange(3), item, 0.0])
        self.top()

    def boom(self, lx, ly, img, life=0.28):
        item = self.canvas.create_image(lx * SCALE, ly * SCALE, image=img, anchor="nw")
        self.booms.append([item, life])
        self.top()

    # ---------------------------------------------------------- main loop --
    def tick(self):
        now = perf_counter()
        dt = min(0.05, now - self.last)
        self.last = now
        try:
            self.update(dt, now)
            self.root.after(TICK_MS, self.tick)
        except tk.TclError:
            return

    def update(self, dt, now):
        if self.state in ("title", "paused"):
            return

        self.state_timer += dt

        for b in self.booms:
            b[1] -= dt
        for b in [b for b in self.booms if b[1] <= 0]:
            self.canvas.delete(b[0])
            self.booms.remove(b)

        if self.state == "dying":
            self.canvas.itemconfig(self.player_item,
                                   image=self.spr["pboom"][int(self.state_timer * 12) & 1])
            if self.state_timer > 1.3:
                self.after_death()
            return

        if self.state == "cleared":
            if self.state_timer > 1.7:
                self.level += 1
                self.start_level()
            return

        if self.state == "gameover":
            return

        # -- cannon --
        vx = ("R" in self.keys) - ("L" in self.keys)
        if vx:
            self.player_x = min(W - MARGIN - 13,
                                max(MARGIN, self.player_x + vx * PLAYER_SPEED * dt))
            self.canvas.coords(self.player_item, self.player_x * SCALE, PLAYER_Y * SCALE)
        if "F" in self.keys:
            self.fire()

        # -- player bolt --
        if self.bolt:
            self.bolt[1] -= BOLT_SPEED * dt
            bx, by = self.bolt
            if by < 26:
                self.kill_bolt()
            else:
                self.canvas.coords(self.bolt_item, bx * SCALE, by * SCALE,
                                   bx * SCALE + SCALE, (by + 5) * SCALE)
                self.bolt_hits(bx, by)

        # -- bombs --
        speed = 72.0 + 6.0 * self.level
        for bomb in list(self.bombs):
            bomb[1] += speed * dt
            bomb[4] += dt
            x, y, kind, item, age = bomb
            if kind == 0:
                wob = 1.0 if int(age * 14) & 1 else -1.0
            elif kind == 1:
                wob = 0.6 if int(age * 9) & 1 else -0.6
            else:
                wob = 0.0
            sx = (x + wob) * SCALE
            self.canvas.coords(item, sx, y * SCALE, sx + SCALE, (y + 5) * SCALE)

            if y > GROUND_Y - 2:
                self.drop_bomb(bomb)
                continue
            if self.hit_bunkers(x, y + 5, 2.2):
                self.drop_bomb(bomb)
                continue
            if (PLAYER_Y <= y + 5 <= PLAYER_Y + 8 and
                    self.player_x - 1 <= x <= self.player_x + 13):
                self.drop_bomb(bomb)
                self.player_hit()
                return
            if self.bolt and abs(x - self.bolt[0]) < 2.5 and abs(y - self.bolt[1]) < 5:
                self.drop_bomb(bomb)
                self.kill_bolt()

        # -- fleet --
        alive = self.alive()
        if not alive:
            self.state = "cleared"
            self.state_timer = 0.0
            self.add_score(50 + 25 * self.level)
            self.text(0, 116, "WAVE CLEARED", C_PLAYER, SCALE * 2, "hud", centre=True)
            self.snd.play("level")
            self.top()
            return

        frac = len(alive) / float(COLS * ROWS)
        interval = (0.05 + 0.45 * frac) * (0.88 ** min(self.level, 6))
        self.step_timer += dt
        if self.step_timer >= interval:
            self.step_timer = 0.0
            self.step_fleet(alive, now)
            if self.state != "play":
                return

        # -- bomb cadence --
        self.bomb_timer -= dt
        if self.bomb_timer <= 0:
            if len(self.bombs) < MAX_BOMBS:
                self.spawn_bomb()
            self.bomb_timer = (random.uniform(0.45, 1.7) * (0.55 + 0.45 * frac)
                               * (0.9 ** min(self.level, 6)))

        self.update_ufo(dt)

    def step_fleet(self, alive, now):
        minx = min(self.inv_x(i) for i in alive)
        maxx = max(self.inv_x(i) + i.w for i in alive)
        if self.fleet_dir > 0:
            drop = maxx + FLEET_STEP > W - MARGIN
        else:
            drop = minx - FLEET_STEP < MARGIN

        if drop:
            self.fleet_dir *= -1
            self.fleet_y += FLEET_DROP
            dx, dy = 0, FLEET_DROP
        else:
            self.fleet_x += self.fleet_dir * FLEET_STEP
            dx, dy = self.fleet_dir * FLEET_STEP, 0

        self.frame_b = not self.frame_b
        idx = 1 if self.frame_b else 0
        for inv in alive:
            self.canvas.move(inv.item, dx * SCALE, dy * SCALE)
            self.canvas.itemconfig(inv.item, image=self.spr[inv.kind][idx])

        self.march_i = (self.march_i + 1) & 3
        self.snd.march(self.march_i, now)

        bottom = max(self.inv_y(i) for i in alive) + 8
        if bottom >= BUNKER_Y:
            for bunk in self.bunkers:
                bunk.erase_band(bottom - 10, bottom)
        if bottom >= PLAYER_Y:      # invasion: last cannon is lost
            self.lives = 1
            self.player_hit()

    def update_ufo(self, dt):
        if self.ufo is None:
            self.ufo_timer -= dt
            if self.ufo_timer <= 0 and len(self.alive()) > 6:
                from_left = random.random() < 0.5
                x = -18.0 if from_left else float(W + 2)
                item = self.canvas.create_image(x * SCALE, UFO_Y * SCALE,
                                                image=self.spr["ufo"], anchor="nw")
                self.ufo = [x, 1 if from_left else -1, item]
                self.snd.play("ufo")
                self.top()
                self.ufo_timer = random.uniform(20.0, 32.0)
            return

        x = self.ufo[0] + self.ufo[1] * UFO_SPEED * dt
        self.ufo[0] = x
        self.canvas.coords(self.ufo[2], x * SCALE, UFO_Y * SCALE)
        if x < -20 or x > W + 4:
            self.canvas.delete(self.ufo[2])
            self.ufo = None

    # --------------------------------------------------------- collisions --
    def bolt_hits(self, bx, by):
        if self.ufo is not None:
            ux = self.ufo[0]
            if ux <= bx <= ux + 16 and UFO_Y <= by <= UFO_Y + 7:
                self.canvas.delete(self.ufo[2])
                self.boom(ux + 1, UFO_Y - 1, self.spr["boom"], 0.35)
                self.ufo = None
                self.kill_bolt()
                self.add_score(random.choice((50, 100, 150, 300)))
                self.snd.play("ufokill")
                return

        for inv in self.invaders:
            if not inv.alive:
                continue
            ix, iy = self.inv_x(inv), self.inv_y(inv)
            if ix <= bx <= ix + inv.w and iy <= by <= iy + 8:
                inv.alive = False
                self.canvas.delete(inv.item)
                self.boom(ix + inv.w / 2.0 - 6, iy, self.spr["boom"])
                self.kill_bolt()
                self.add_score(KINDS[inv.kind][3])
                self.snd.play("kill")
                return

        if self.hit_bunkers(bx, by, 2.0):
            self.kill_bolt()

    def hit_bunkers(self, x, y, radius):
        for bunk in self.bunkers:
            if bunk.lx <= x < bunk.lx + 22 and bunk.ly <= y < bunk.ly + 16:
                if bunk.hit(x, y, radius):
                    self.snd.play("shield")
                    return True
        return False

    def drop_bomb(self, bomb):
        if bomb in self.bombs:
            self.canvas.delete(bomb[3])
            self.bombs.remove(bomb)

    # ------------------------------------------------------------- death --
    def player_hit(self):
        if self.state != "play":
            return
        self.state = "dying"
        self.state_timer = 0.0
        self.lives -= 1
        self.kill_bolt()
        self.snd.play("pdie")

    def after_death(self):
        self.draw_hud()
        if self.lives <= 0:
            self.state = "gameover"
            self.state_timer = 0.0
            self.canvas.itemconfig(self.player_item, image=self.spr["pboom"][0])
            self.text(0, 104, "GAME OVER", C_UFO, SCALE * 2, "hud", centre=True)
            self.text(0, 130, "SCORE %04d" % self.score, C_TEXT, SCALE, "hud", centre=True)
            if self.score >= self.hiscore and self.score > 0:
                self.text(0, 144, "NEW HI-SCORE!", C_PLAYER, SCALE, "hud", centre=True)
            self.text(0, 162, "SPACE FOR TITLE   R TO RETRY", C_DIM, SCALE - 1,
                      "hud", centre=True)
            self.save_hiscore()
            self.top()
            return

        for bomb in list(self.bombs):
            self.drop_bomb(bomb)
        self.player_x = float(W // 2 - 6)
        self.canvas.itemconfig(self.player_item, image=self.spr["player"])
        self.canvas.coords(self.player_item, self.player_x * SCALE, PLAYER_Y * SCALE)
        self.state = "play"
        self.state_timer = 0.0


# ------------------------------------------------------------------- main --
def main(argv):
    global SCALE
    if "--scale" in argv:
        try:
            SCALE = max(1, min(8, int(argv[argv.index("--scale") + 1])))
        except (IndexError, ValueError):
            pass

    root = tk.Tk()
    root.title("RETRO INVADERS")
    root.configure(bg=BLACK)
    root.resizable(False, False)
    game = Game(root)
    try:
        root.eval("tk::PlaceWindow . center")
    except tk.TclError:
        pass
    root.protocol("WM_DELETE_WINDOW", game.quit)
    root.mainloop()


if __name__ == "__main__":
    main(sys.argv[1:])
