#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Loves me, loves me not  -  bunga pixel romantis.

Hanya memakai pustaka bawaan Python (tkinter), tidak perlu memasang apa pun.
Jalankan:   python bunga_pixel.py

Tombol:  M = musik nyala/mati    R = ulang    Esc = keluar
         klik pada gambar = ulang (setelah pesan terakhir muncul)
"""
import math
import os
import random
import tempfile
import threading
import time
import wave
from array import array
from math import sin, cos, pi, floor, ceil, hypot, exp

# =====================================================================
#  PENGATURAN - ubah bagian ini sesukamu
# =====================================================================
NAMA = ''                    # nama pasanganmu, mis. 'SARAH' -> muncul "FOR SARAH" di akhir
JUMLAH_KELOPAK = 11          # ganjil = berakhir di "LOVES ME"
TEKS_YA = 'LOVES ME'
TEKS_TIDAK = 'LOVES ME NOT'
TEKS_AKHIR = ['MORE THAN', 'ALL THE STARS', 'I LOVE YOU ♥']
AWALAN_NAMA = 'FOR '
KECEPATAN = 2             # 0.5 = lebih lambat, 2 = lebih cepat
SKALA = 0                    # ukuran piksel di layar; 0 = otomatis mengikuti layar
JUDUL_JENDELA = 'Loves me, loves me not'

# ---------------------------------------------------------------------
W, H, GY, BX, STEM = 180, 260, 222, 90, 97
HEADY = GY - STEM
N = max(3, JUMLAH_KELOPAK | 1)
rnd = random.random


def C(h):
    return bytes.fromhex(h.lstrip('#'))


BM = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5]


def bayer(x, y):
    return (BM[(y & 3) * 4 + (x & 3)] + 0.5) / 16


def hash2(x, y):
    n = (x * 374761393 + y * 668265263) & 0xffffffff
    n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff
    return (n ^ (n >> 16)) / 4294967296


def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def lerp(a, b, t):
    return a + (b - a) * t


def ease_out(x):
    return 1 - (1 - x) ** 3


def ease_in_out(x):
    return 4 * x * x * x if x < 0.5 else 1 - (-2 * x + 2) ** 3 / 2


def ease_back(x):
    return 1 + 2.70158 * (x - 1) ** 3 + 1.70158 * (x - 1) ** 2


def rint(x):
    return floor(x + 0.5)


# ---------- palet ----------
SKY = [C(c) for c in ('#060a2c', '#0a1140', '#0f1a58', '#142672', '#1a338e',
                      '#2040a6', '#2749b4', '#3350b6', '#4354ae', '#5a56a2')]
MOON, MOON_SH, MOON_CR = C('#f1f2b6'), C('#dde09c'), C('#cfd48c')
HALO1, HALO2 = C('#3f6bd8'), C('#8fb4ff')
HILL_F, HILL_F2, HILL_FE = C('#262c84'), C('#1d2270'), C('#3a429e')
HILL_N, HILL_N2, HILL_NE = C('#141a52'), C('#0f1442'), C('#1d2568')
G0, G1, G2, G3, G4, G5 = (C(c) for c in ('#0c3615', '#124a1e', '#1f7a2e', '#2c9a3a', '#3cc04a', '#63dd6c'))
ST_D, ST_M, ST_L = C('#1d742b'), C('#34a843'), C('#2a9038')
LF_L, LF_D, LF_RIB, LF_E = C('#45c257'), C('#2b9340'), C('#1f7a2e'), C('#1d742b')
P_WHITE = dict(m=C('#f3f7ff'), m2=C('#e2ebfb'), s=C('#c3d8f3'), b=C('#a5c2e8'), e=C('#93b3e0'))
P_PINK = dict(m=C('#ffd3e3'), m2=C('#ffc1d7'), s=C('#ff9dc0'), b=C('#f07aa8'), e=C('#e2649a'))
P_GROUND = dict(m=C('#dde7f7'), m2=C('#cfdcf2'), s=C('#b3c7e6'), b=C('#9fb5d8'), e=C('#8ea6cf'))
CT_M, CT_H, CT_S, CT_DOT, CT_RING = C('#f2a024'), C('#ffc85a'), C('#d2801a'), C('#bb6812'), C('#f7e7a3')
STAR_COLS = [C(c) for c in ('#ffffff', '#cfe0ff', '#fff3b8', '#9fc0ff')]
STAR_DIM, STAR_X = C('#5f78d0'), C('#8fb0ff')
WHITE, TR1, TR2, TR3 = C('#ffffff'), C('#cfe0ff'), C('#7fa2ff'), C('#4666d8')
HEART_COLS = [C(c) for c in ('#ff5c8a', '#ff7aa2', '#ff3d74', '#ff8fb8')]
HEART_HI = C('#ffd0de')
FLY1, FLY2 = C('#f4ff8a'), C('#a9c94a')
SAK = [C(c) for c in ('#ffb7d0', '#ff8fb8', '#ffd9e6')]
CONS_W, CONS_P, CONS_T = C('#fff0f6'), C('#ff9cc2'), C('#c66aa8')
GLOW1, GLOW2 = C('#d0609e'), C('#7d4aa6')
MEADOW_COLS = [C(c) for c in ('#ff9cc2', '#f4f8ff', '#c9a6ff', '#ffb37a')]
MEADOW_C = C('#ffe26a')
PAL_YES = dict(c=C('#ff8fbd'), s=C('#6e1a4a'))
PAL_NO = dict(c=C('#77b6ff'), s=C('#14296e'))
PAL_END = dict(c=C('#ffe0ec'), s=C('#8a2a5c'))
PAL_DIM = dict(c=C('#aab6f0'), s=C('#10184a'))

FONT = {
    'A': '01110,10001,10001,11111,10001,10001,10001', 'B': '11110,10001,10001,11110,10001,10001,11110',
    'C': '01110,10001,10000,10000,10000,10001,01110', 'D': '11110,10001,10001,10001,10001,10001,11110',
    'E': '11111,10000,10000,11110,10000,10000,11111', 'F': '11111,10000,10000,11110,10000,10000,10000',
    'G': '01110,10001,10000,10111,10001,10001,01111', 'H': '10001,10001,10001,11111,10001,10001,10001',
    'I': '111,010,010,010,010,010,111', 'J': '00111,00010,00010,00010,00010,10010,01100',
    'K': '10001,10010,10100,11000,10100,10010,10001', 'L': '10000,10000,10000,10000,10000,10000,11111',
    'M': '10001,11011,10101,10101,10001,10001,10001', 'N': '10001,11001,10101,10011,10001,10001,10001',
    'O': '01110,10001,10001,10001,10001,10001,01110', 'P': '11110,10001,10001,11110,10000,10000,10000',
    'Q': '01110,10001,10001,10001,10101,10010,01101', 'R': '11110,10001,10001,11110,10100,10010,10001',
    'S': '01111,10000,10000,01110,00001,00001,11110', 'T': '11111,00100,00100,00100,00100,00100,00100',
    'U': '10001,10001,10001,10001,10001,10001,01110', 'V': '10001,10001,10001,10001,10001,01010,00100',
    'W': '10001,10001,10001,10101,10101,11011,10001', 'X': '10001,10001,01010,00100,01010,10001,10001',
    'Y': '10001,10001,01010,00100,00100,00100,00100', 'Z': '11111,00001,00010,00100,01000,10000,11111',
    '0': '01110,10001,10011,10101,11001,10001,01110', '1': '010,110,010,010,010,010,111',
    '2': '01110,10001,00001,00110,01000,10000,11111', '3': '11110,00001,00001,01110,00001,00001,11110',
    '4': '00010,00110,01010,10010,11111,00010,00010', '5': '11111,10000,11110,00001,00001,10001,01110',
    '6': '01110,10000,10000,11110,10001,10001,01110', '7': '11111,00001,00010,00100,01000,01000,01000',
    '8': '01110,10001,10001,01110,10001,10001,01110', '9': '01110,10001,10001,01111,00001,00001,01110',
    ' ': '000,000,000,000,000,000,000', '!': '1,1,1,1,1,0,1', '.': '0,0,0,0,0,0,1',
    ',': '00,00,00,00,00,01,10', "'": '1,1,0,0,0,0,0', '-': '000,000,000,111,000,000,000',
    '?': '01110,10001,00001,00010,00100,00000,00100', '&': '01100,10010,10100,01000,10101,10010,01101',
    '♥': '0000000,0110110,1111111,1111111,0111110,0011100,0001000',
}
FONT = {k: v.split(',') for k, v in FONT.items()}


def glyph(ch):
    return FONT.get(ch, FONT[' '])


HEART_SPR = [
    ['0110110', '1111111', '1111111', '0111110', '0011100', '0001000'],
    ['01010', '11111', '01110', '00100'],
    ['101', '111', '010'],
]

# ---------- sprite: kumpulan potongan baris piksel ----------


def to_runs(pix):
    """Ubah {(x, y): warna} menjadi daftar (y, x_awal, data_rgb) supaya cepat digambar."""
    rows = {}
    for (x, y), c in pix.items():
        rows.setdefault(y, []).append((x, c))
    runs = []
    for y, items in rows.items():
        items.sort(key=lambda t: t[0])
        start = items[0][0]
        prev = start - 1
        data = bytearray()
        for x, c in items:
            if x != prev + 1:
                runs.append((y, start, bytes(data)))
                start = x
                data = bytearray()
            data += c
            prev = x
        runs.append((y, start, bytes(data)))
    return runs


def blit(buf, runs, ox, oy):
    for y, x, data in runs:
        yy = y + oy
        if yy < 0 or yy >= H:
            continue
        xx = x + ox
        n = len(data) // 3
        if xx < 0:
            if xx + n <= 0:
                continue
            data = data[-xx * 3:]
            n += xx
            xx = 0
        if xx + n > W:
            if xx >= W:
                continue
            n = W - xx
            data = data[:n * 3]
        i = (yy * W + xx) * 3
        buf[i:i + n * 3] = data


def petal_prof(u):
    return math.sqrt(max(0.0, sin(pi * u ** 1.3)))


def leaf_prof(u):
    return sin(pi * u ** 0.8)


def blade_pix(pix, bx, by, ang, ln, hw, prof, shade):
    """Rasterisasi bentuk kelopak/daun (pangkal di bx,by, mengarah ke sudut ang)."""
    if ln < 1:
        return
    dx, dy = cos(ang), sin(ang)
    ex, ey = bx + dx * ln, by + dy * ln
    x0, x1 = floor(min(bx, ex) - hw - 1), ceil(max(bx, ex) + hw + 1)
    y0, y1 = floor(min(by, ey) - hw - 1), ceil(max(by, ey) + hw + 1)
    tip = 1 - 1.1 / ln
    for y in range(y0, y1 + 1):
        py = y + 0.5 - by
        for x in range(x0, x1 + 1):
            px = x + 0.5 - bx
            u = (px * dx + py * dy) / ln
            if u < 0 or u > 1:
                continue
            v = -px * dy + py * dx
            w = hw * prof(u)
            av = -v if v < 0 else v
            if av > w:
                continue
            pix[(x, y)] = shade(u, v / hw, av > w - 0.95 or u > tip)


def petal_shade(pal, alt):
    e, b, s, m = pal['e'], pal['b'], pal['s'], pal['m2'] if alt else pal['m']

    def shade(u, vn, edge):
        return e if edge else b if u < 0.2 else s if vn > 0.25 else m
    return shade


def leaf_shade(u, vn, edge):
    return LF_E if edge else LF_RIB if abs(vn) < 0.14 else LF_L if vn < 0 else LF_D


PLEN, PHW = 25, 4.6

# ---------- latar: langit, bulan, bukit, rumput ----------
MX, MY, MR = 148, 46, 9


def hill_far(x):
    return 170 + sin(x * 0.034 + 0.8) * 9 + sin(x * 0.083 + 2) * 3


def hill_near(x):
    return 190 + sin(x * 0.047 + 3.4) * 8 + sin(x * 0.019 + 1) * 5


def build_background():
    r = random.Random(20261111).random
    bg = bytearray(W * H * 3)

    def setp(x, y, c):
        i = (y * W + x) * 3
        bg[i:i + 3] = c

    for y in range(H):
        for x in range(W):
            if y < GY:
                t = (y / GY) ** 1.15 * (len(SKY) - 1)
                i = int(t)
                c = SKY[min(len(SKY) - 1, i + (1 if (t - i) > bayer(x, y) else 0))]
                dx, dy = x - MX, y - MY
                d = hypot(dx, dy)
                if d < MR + 0.3:
                    c = MOON
                    if dx + dy > MR * 0.7:
                        c = MOON_SH
                    if hypot(dx + 3, dy - 2) < 1.8 or hypot(dx - 2, dy + 4) < 1.3 or hypot(dx - 4, dy - 1) < 1.1:
                        c = MOON_CR
                elif d < MR + 20:
                    k = (1 - (d - MR) / 20) ** 1.6
                    if k * 0.95 > bayer(x, y):
                        c = HALO2 if (k > 0.5 and ((x + y) & 1)) else HALO1
                hf, hn = hill_far(x), hill_near(x)
                if y >= hf:
                    c = HILL_FE if y - hf < 1 else (HILL_F2 if (y - hf) / 34 > bayer(x, y) else HILL_F)
                if y >= hn:
                    c = HILL_NE if y - hn < 1 else (HILL_N2 if (y - hn) / 30 > bayer(x, y) else HILL_N)
            else:
                c = G0 if ((y - GY) / (H - GY)) * 0.9 > bayer(x, y) else G1
                if y <= GY + 1:
                    c = G3
                elif r() < 0.07:
                    c = G2
            setp(x, y, c)
    for x in range(W):
        h = 1 + int(r() * 5) + (4 if r() < 0.14 else 0)
        col = (G3, G4, G2)[int(r() * 3)]
        for k in range(h):
            setp(x, GY - 1 - k, G5 if (k == h - 1 and r() < 0.35) else col)
    for _ in range(26):
        x, y, h = int(r() * W), GY + 4 + int(r() * (H - GY - 6)), 1 + int(r() * 3)
        for k in range(h):
            setp(x, y - k, G3 if k == h - 1 else G2)
    stars = []
    while len(stars) < 84:
        x = int(r() * W)
        y = int(r() * (hill_far(x) - 6))
        if hypot(x - MX, y - MY) < MR + 5:
            continue
        stars.append((x, y, r() * 6.28, 0.6 + r() * 2.2, r() < 0.16, STAR_COLS[int(r() * 4)]))
    return bg, stars


# ---------- alur waktu ----------
ORDER = [(i * 8) % N for i in range(N)]
T_STEM, T_GROW, T_BUD, T_BLOOM, BLOOM_GAP = 0.4, 2.4, 2.9, 3.4, 0.08
S1, S2, S3, S_FINAL, S_PINK, S_SAK, S_MEADOW, S_NAME = 3, 5.5, 8.5, 12, 9.5, 11.5, 12, 14.5
HN, HS = 52, 3.6
LEAVES = ((GY - 30, pi + 0.62, -1), (GY - 50, -0.62, 1))


def petal_ang(i):
    return -pi / 2 + i * 2 * pi / N


def beat(t):
    c = (t % 1.3) / 1.3
    return exp(-((c - 0.08) / 0.05) ** 2) + 0.7 * exp(-((c - 0.3) / 0.06) ** 2)


def gap_after(k):
    if k < 2:
        return 1.5
    if k <= N - 6:
        return 1.0
    return {N - 5: 1.3, N - 4: 1.6, N - 3: 2.0}.get(k, 2.6)


def stem_x(s, hx):
    return BX + (hx - BX) * s * s + sin(s * pi) * 2.5


class Scene:
    """Seluruh animasi. update(dt) memajukan waktu, render() mengisi self.buf (RGB)."""

    def __init__(self):
        self.bg, self.stars = build_background()
        self.buf = bytearray(self.bg)
        self.cache = {}
        self.reset()

    # ----- alat gambar -----
    def put(self, x, y, c):
        x = floor(x + 0.5)
        y = floor(y + 0.5)
        if 0 <= x < W and 0 <= y < H:
            i = (y * W + x) * 3
            self.buf[i:i + 3] = c

    def draw_pix(self, pix, ox, oy):
        buf = self.buf
        for (x, y), c in pix.items():
            x += ox
            y += oy
            if 0 <= x < W and 0 <= y < H:
                i = (y * W + x) * 3
                buf[i:i + 3] = c

    def text_sprite(self, s, sc, pal):
        key = ('txt', s, sc, id(pal))
        hit = self.cache.get(key)
        if hit:
            return hit
        pix = {}
        o = sc - 1 if sc > 1 else 1
        x = 0
        for col, off, heart in ((pal['s'], o, None), (pal['c'], 0, HEART_COLS[0])):
            x = 0
            for ch in s:
                g = glyph(ch)
                c = heart if (ch == '♥' and heart) else col
                for r, row in enumerate(g):
                    for k, bit in enumerate(row):
                        if bit == '1':
                            for yy in range(sc):
                                for xx in range(sc):
                                    pix[(x + k * sc + xx + off, r * sc + yy + off)] = c
                x += (len(g[0]) + 1) * sc
        hit = (pix, to_runs(pix), x - sc)
        self.cache[key] = hit
        return hit

    def text_width(self, s, sc):
        return sum((len(glyph(ch)[0]) + 1) * sc for ch in s.upper()) - sc

    def draw_text(self, s, cx, y, sc, pal, a):
        if not s or a <= 0:
            return
        pix, runs, w = self.text_sprite(s.upper(), sc, pal)
        x0 = rint(cx - w / 2)
        if a >= 1:
            blit(self.buf, runs, x0, y)
        else:
            buf = self.buf
            for (x, yy), c in pix.items():
                x += x0
                yy += y
                if 0 <= x < W and 0 <= yy < H and hash2(x, yy) < a:
                    i = (yy * W + x) * 3
                    buf[i:i + 3] = c

    def petal_pix(self, ang, ln, hw, pal, alt):
        pix = {}
        blade_pix(pix, cos(ang) * 4, sin(ang) * 4, ang, ln, hw, petal_prof, petal_shade(pal, alt))
        return pix

    def center_sprite(self, r):
        key = ('ctr', r)
        hit = self.cache.get(key)
        if hit is None:
            pix = {}
            for dy in range(-r - 2, r + 3):
                for dx in range(-r - 2, r + 3):
                    d = hypot(dx, dy)
                    if d <= r + 0.2:
                        c = CT_M
                        if dx + dy < -r * 0.55:
                            c = CT_H
                        elif dx + dy > r * 0.75:
                            c = CT_S
                        if (dy & 1) == 0 and ((dx + (1 if dy & 2 else 0)) & 1) == 0 and d < r - 0.8:
                            c = CT_DOT
                        pix[(dx, dy)] = c
                    elif d <= r + 2.2 and ((dx + dy) & 1) == 0 and r > 4:
                        pix[(dx, dy)] = CT_RING
            hit = self.cache[key] = to_runs(pix)
        return hit

    def fall_sprite(self, ang, alt):
        q = rint(ang / (2 * pi) * 64) % 64
        key = ('fall', q, alt)
        hit = self.cache.get(key)
        if hit is None:
            a = q / 64 * 2 * pi
            pix = {}
            blade_pix(pix, -cos(a) * PLEN / 2, -sin(a) * PLEN / 2, a, PLEN, PHW, petal_prof, petal_shade(P_WHITE, alt))
            hit = self.cache[key] = to_runs(pix)
        return hit

    def leaf_sprite(self, base_ang, side, q):
        key = ('leaf', side, q)
        hit = self.cache.get(key)
        if hit is None:
            pix = {}
            blade_pix(pix, 0.5, 0.5, base_ang + q / 200, 23, 5.2, leaf_prof, leaf_shade)
            hit = self.cache[key] = to_runs(pix)
        return hit

    # ----- keadaan -----
    def reset(self):
        self.T = 0.0
        self.tp = 0.0
        self.phase = 'grow'
        self.ground = bytearray(self.bg)
        self.petals = [dict(i=i, ang=petal_ang(i), st='on', grow=0.0, born=T_BLOOM + i * BLOOM_GAP, pix=None)
                       for i in range(N)]
        self.pinks = [dict(i=i, ang=petal_ang(i) + pi / N, born=S_PINK + i * 0.18, done=False) for i in range(N)]
        self.pink_pix = {}
        self.pink_runs = []
        self.head_runs = []
        self.hearts, self.shoots, self.sakura, self.flies = [], [], [], []
        for _ in range(5):
            self.add_fly()
        self.pluck_k = 0
        self.next_pluck = 0.0
        self.kick_t, self.kick_x, self.kick_y = -9.0, 0.0, 0.0
        self.txt = ('', PAL_YES)
        self.prev_txt = self.txt
        self.txt_t = -9.0
        self.emit_acc = 0.0
        self.sak_acc = 0.0
        self.next_shoot = 3 + rnd() * 5
        self.build_heart()
        self.meadow = []
        while len(self.meadow) < 18:
            x = 4 + int(rnd() * (W - 8))
            if abs(x - BX) < 9:
                continue
            self.meadow.append((x, 3 + int(rnd() * 5), random.choice(MEADOW_COLS), S_MEADOW + rnd() * 9))
        self.head = self.calc_head()

    def build_heart(self):
        pts = []
        self.cons = []
        for k in range(HN):
            a = k / HN * 2 * pi
            ox = 16 * sin(a) ** 3 * HS
            oy = -(13 * cos(a) - 5 * cos(2 * a) - 2 * cos(3 * a) - cos(4 * a) + 2.5) * HS
            pts.append((BX + ox, HEADY + oy))
            self.cons.append(dict(ox=ox, oy=oy, sx=rnd() * W, sy=rnd() * 64, cv=(rnd() - 0.5) * 50,
                                  delay=((k * 7) % HN) * 0.045, ph=rnd() * 6.28, sp=1.5 + rnd() * 2.5))
        # piksel di dalam hati, dikelompokkan per tingkat dither (hanya 3 tingkat terendah yang dipakai)
        self.glow = [[], [], []]
        for y in range(HEADY - 58, HEADY + 59):
            for x in range(BX - 62, BX + 63):
                if x < 0 or x >= W or y < 0 or y >= H:
                    continue
                lvl = BM[(y & 3) * 4 + (x & 3)]
                if lvl > 2:
                    continue
                inside = False
                j = HN - 1
                for i in range(HN):
                    xi, yi = pts[i]
                    xj, yj = pts[j]
                    if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
                        inside = not inside
                    j = i
                if inside:
                    self.glow[lvl].append((y * W + x) * 3)

    def add_fly(self):
        self.flies.append(dict(x=rnd() * W, y=GY - 30 + rnd() * 40, tx=rnd() * W, ty=GY - 30 + rnd() * 40,
                               ph=rnd() * 6.28, sp=1.5 + rnd() * 2))

    def add_heart(self, x, y, burst):
        self.hearts.append(dict(
            x=x, y=y, vx=(rnd() - 0.5) * (46 if burst else 10),
            vy=-(28 + rnd() * 36 if burst else 12 + rnd() * 12), life=0.0, max=3.2 + rnd() * 2.6,
            sz=0 if rnd() < 0.45 else 1 if rnd() < 0.6 else 2, ph=rnd() * 6.28,
            col=random.choice(HEART_COLS), seed=int(rnd() * 999)))

    def set_text(self, s, pal):
        if s == self.txt[0]:
            return
        self.prev_txt = self.txt
        self.txt = (s, pal)
        self.txt_t = self.T

    def ant_dur(self):
        return 1.4 if self.pluck_k == N - 1 else 0.45

    def calc_head(self):
        g = ease_out(clamp((self.tp - T_STEM) / T_GROW)) if self.phase == 'grow' else 1.0
        sway = sin(self.T * 0.9) * 2.2 + sin(self.T * 0.37 + 1) * 1.2
        kt = self.T - self.kick_t
        k = exp(-kt * 5) * cos(kt * 22) * 2.2
        x = BX + sway * g * g + self.kick_x * k
        y = GY - STEM * g + self.kick_y * k
        if self.phase == 'pluck' and self.pluck_k == N - 1:
            w = clamp(1 - (self.next_pluck - self.tp) / self.ant_dur())
            x += (rnd() - 0.5) * 1.6 * w
            y += (rnd() - 0.5) * 1.2 * w
        return x, y, g

    def rebuild_head(self):
        target = ORDER[self.pluck_k] if (self.phase == 'pluck' and self.pluck_k < N) else -1
        pix = {}
        for p in self.petals:
            if p['st'] == 'on' and p['pix'] is not None and p['i'] != target:
                pix.update(p['pix'])
        self.head_runs = to_runs(pix) if pix else []

    def do_pluck(self, k):
        p = self.petals[ORDER[k]]
        hx, hy, _ = self.head
        dx, dy = cos(p['ang']), sin(p['ang'])
        p.update(st='fall', t=0.0, ang0=p['ang'], ph=rnd() * 6.28, r=rnd(),
                 cx=hx + dx * (4 + PLEN / 2), cy=hy + dy * (4 + PLEN / 2),
                 vx=dx * 24 + (rnd() - 0.5) * 8, vy=dy * 24 - 8,
                 wind=(rnd() - 0.5) * 14, spin=(rnd() - 0.5) * 1.6, landY=GY + 5 + rnd() * 28)
        self.kick_t, self.kick_x, self.kick_y = self.T, dx, dy
        yes = k % 2 == 0
        self.set_text(TEKS_YA if yes else TEKS_TIDAK, PAL_YES if yes else PAL_NO)
        if k == N - 1:
            for _ in range(18):
                self.add_heart(hx + (rnd() - 0.5) * 8, hy + (rnd() - 0.5) * 8, True)

    # ----- logika -----
    def update(self, dt):
        self.T += dt
        self.tp += dt
        tp = self.tp
        if self.phase == 'grow':
            changed = False
            for p in self.petals:
                if tp >= p['born'] and p['grow'] < 1:
                    p['grow'] = min(1.0, p['grow'] + dt / 0.6)
                    if p['grow'] >= 1:
                        p['pix'] = self.petal_pix(p['ang'], PLEN, PHW, P_WHITE, p['i'] & 1)
                        changed = True
            if changed:
                self.rebuild_head()
            if tp >= T_BLOOM + N * BLOOM_GAP + 0.6 + 0.6:
                self.phase = 'pluck'
                self.tp = tp = 0.0
                self.next_pluck = 0.6
                self.rebuild_head()
        self.head = self.calc_head()
        if self.phase == 'pluck' and tp >= self.next_pluck:
            self.do_pluck(self.pluck_k)
            self.pluck_k += 1
            if self.pluck_k >= N:
                self.phase = 'finale'
                self.tp = tp = 0.0
            else:
                self.next_pluck = tp + gap_after(self.pluck_k - 1)
            self.rebuild_head()

        for p in self.petals:
            if p['st'] != 'fall':
                continue
            p['t'] += dt
            p['ph'] += dt * (3 + p['r'])
            p['vy'] = min(p['vy'] + 42 * dt, 27 + p['r'] * 9)
            p['vx'] *= 1 - min(1.0, 1.5 * dt)
            p['cx'] = clamp(p['cx'] + (p['vx'] + p['wind'] + cos(p['ph']) * 16) * dt, 12, W - 12)
            p['cy'] += p['vy'] * dt * (0.7 + 0.3 * abs(sin(p['ph'])))
            p['ang'] = p['ang0'] + sin(p['ph']) * 0.8 + p['spin'] * p['t']
            if p['cy'] >= p['landY']:
                # mendarat: dicap permanen ke lapisan tanah
                p['st'] = 'ground'
                a = (0.0 if cos(p['ang']) >= 0 else pi) + (rnd() - 0.5) * 0.5
                pix = {}
                blade_pix(pix, p['cx'] - cos(a) * 11, p['landY'] - sin(a) * 11, a, 22, 3.4,
                          petal_prof, petal_shade(P_GROUND, p['i'] & 1))
                g = self.ground
                for (x, y), c in pix.items():
                    if 0 <= x < W and 0 <= y < H:
                        i = (y * W + x) * 3
                        g[i:i + 3] = c

        hx, hy, _ = self.head
        if self.phase == 'finale':
            if tp > S_FINAL:
                self.set_text(TEKS_AKHIR[2], PAL_END)
            elif tp > S2:
                self.set_text(TEKS_AKHIR[1], PAL_END)
            elif tp > S1:
                self.set_text(TEKS_AKHIR[0], PAL_YES)
            self.emit_acc += dt * (3.2 if tp < 8 else 1.3)
            while self.emit_acc >= 1:
                self.emit_acc -= 1
                self.add_heart(hx + (rnd() - 0.5) * 10, hy - 2 + (rnd() - 0.5) * 8, False)
            if tp > S_SAK:
                self.sak_acc += dt * 4
                while self.sak_acc >= 1:
                    self.sak_acc -= 1
                    if len(self.sakura) < 30:
                        self.sakura.append(dict(x=rnd() * (W + 70), y=-3.0, vx=-10 - rnd() * 12,
                                                vy=13 + rnd() * 11, ph=rnd() * 6.28, col=random.choice(SAK)))
            if len(self.flies) < 13 and tp > 2 + len(self.flies) * 1.3:
                self.add_fly()
            changed = False
            for p in self.pinks:
                if not p['done'] and tp - p['born'] >= 0.7:
                    p['done'] = True
                    self.pink_pix.update(self.petal_pix(p['ang'], PLEN, PHW, P_PINK, p['i'] & 1))
                    changed = True
            if changed:
                self.pink_runs = to_runs(self.pink_pix)

        for h in self.hearts:
            h['life'] += dt
            h['vx'] *= 1 - min(1.0, 1.8 * dt)
            h['vy'] += (-15 - h['vy']) * min(1.0, 1.2 * dt)
            h['x'] += (h['vx'] + sin(h['ph'] + h['life'] * 2.6) * 9) * dt
            h['y'] += h['vy'] * dt
        self.hearts = [h for h in self.hearts if h['life'] <= h['max'] and h['y'] >= -8]
        for s in self.sakura:
            s['ph'] += dt * 4
            s['x'] += (s['vx'] + sin(s['ph']) * 8) * dt
            s['y'] += s['vy'] * dt
        self.sakura = [s for s in self.sakura if s['y'] <= H - 2 and s['x'] >= -4]
        for f in self.flies:
            dx, dy = f['tx'] - f['x'], f['ty'] - f['y']
            d = hypot(dx, dy)
            if d < 2:
                f['tx'] = 4 + rnd() * (W - 8)
                f['ty'] = GY - 44 + rnd() * 60
            else:
                f['x'] += dx / d * 7 * dt
                f['y'] += dy / d * 7 * dt
        self.next_shoot -= dt
        star_show = self.phase == 'finale' and S2 < tp < S3 + 1
        if self.next_shoot <= 0:
            self.shoots.append(dict(x=50 + rnd() * (W - 20), y=4 + rnd() * 60, vx=-(70 + rnd() * 45),
                                    vy=32 + rnd() * 22, life=0.0))
            self.next_shoot = (0.45 + rnd() * 0.4 if star_show
                               else 3 + rnd() * 4 if self.phase == 'finale' else 6 + rnd() * 8)
        if star_show and self.next_shoot > 1:
            self.next_shoot = 0.3
        for s in self.shoots:
            s['life'] += dt
            s['x'] += s['vx'] * dt
            s['y'] += s['vy'] * dt
        self.shoots = [s for s in self.shoots if s['life'] <= 0.9]

    # ----- gambar -----
    def render(self):
        buf = self.buf
        buf[:] = self.ground
        put = self.put
        T, tp, phase = self.T, self.tp, self.phase
        fin = phase == 'finale'
        hx, hy, g = self.head
        rx, ry = rint(hx), rint(hy)

        # bintang
        boost = (0.4 if S2 < tp < S3 + 2 else 0.12) if fin else 0.0
        for x, y, ph, sp, big, col in self.stars:
            b = 0.5 + 0.5 * sin(T * sp + ph) + boost
            if b > 0.3:
                i = (y * W + x) * 3
                buf[i:i + 3] = col
            elif b > 0.1:
                i = (y * W + x) * 3
                buf[i:i + 3] = STAR_DIM
            if big and b > 0.78:
                put(x - 1, y, STAR_X)
                put(x + 1, y, STAR_X)
                put(x, y - 1, STAR_X)
                put(x, y + 1, STAR_X)
        for s in self.shoots:
            limit = hill_far(clamp(s['x'], 0, W - 1)) - 2
            for k in range(11, -1, -1):
                if k >= 8 and (k & 1):
                    continue
                y = s['y'] - s['vy'] * k * 0.012
                if y < limit:
                    put(s['x'] - s['vx'] * k * 0.012, y, WHITE if k < 2 else TR1 if k < 5 else TR2 if k < 8 else TR3)

        # rasi bintang berbentuk hati
        if fin and tp > S3:
            b = beat(T)
            sc = 1 + 0.045 * b
            gd = clamp((tp - S3 - 3) / 2.5) * (0.09 + 0.11 * b)
            for lvl in range(3):
                if (lvl + 0.5) / 16 < gd:
                    c = GLOW1 if lvl == 0 else GLOW2
                    for i in self.glow[lvl]:
                        buf[i:i + 3] = c
            for c in self.cons:
                p = clamp((tp - S3 - c['delay']) / 2)
                if p <= 0:
                    continue
                tx, ty = BX + c['ox'] * sc, HEADY + c['oy'] * sc
                if p < 1:
                    for j in range(4, -1, -1):
                        q = ease_in_out(clamp(p - j * 0.035))
                        put(lerp(c['sx'], tx, q) + sin(q * pi) * c['cv'], lerp(c['sy'], ty, q),
                            WHITE if j == 0 else CONS_P if j < 3 else CONS_T)
                else:
                    tw = 0.5 + 0.5 * sin(T * c['sp'] + c['ph'])
                    if tw > 0.5 or b > 0.45:
                        put(tx - 1, ty, CONS_P)
                        put(tx + 1, ty, CONS_P)
                        put(tx, ty - 1, CONS_P)
                        put(tx, ty + 1, CONS_P)
                    put(tx, ty, CONS_W)

        # bunga-bunga kecil di padang
        if fin:
            for x, h, col, at in self.meadow:
                a = tp - at
                if a < 0:
                    continue
                sh = min(h, int(a * 8))
                top = GY - 1 - sh
                for k in range(sh + 1):
                    put(x, GY - 1 - k, G4)
                if a > h / 8 + 0.15:
                    put(x, top, MEADOW_C)
                if a > h / 8 + 0.45:
                    put(x - 1, top, col)
                    put(x + 1, top, col)
                    put(x, top - 1, col)
                    put(x, top + 1, col)

        # batang & daun
        y0 = GY + 3
        n = y0 - hy
        if n > 1:
            for y in range(y0, int(ceil(hy)) - 1, -1):
                if y < hy:
                    break
                x = rint(stem_x((y0 - y) / n, hx))
                if 1 <= x < W - 1 and 0 <= y < H:
                    i = (y * W + x - 1) * 3
                    buf[i:i + 9] = ST_D + ST_M + ST_L
            for ly, la, side in LEAVES:
                lp = ease_out(clamp((ly - hy) / 26))
                if lp <= 0.05:
                    continue
                lx = stem_x((y0 - ly) / n, hx) + side
                swing = sin(T * 1.3 + side) * 0.07
                if lp >= 0.999:
                    blit(buf, self.leaf_sprite(la, side, rint(swing * 200)), rint(lx - 0.5), ly)
                else:
                    pix = {}
                    blade_pix(pix, lx, ly, la + swing, 23 * lp, 5.2 * lp, leaf_prof, leaf_shade)
                    self.draw_pix(pix, 0, 0)
            if phase == 'grow' and tp < T_BUD:
                put(hx, hy - 1, LF_L)
                put(hx - 1, hy, LF_D)
                put(hx + 1, hy, LF_L)

        # kelopak yang masih menempel
        if self.head_runs:
            blit(buf, self.head_runs, rx, ry)
        if phase == 'grow':
            for p in self.petals:
                if 0.05 < p['grow'] < 1:
                    s = ease_back(p['grow'])
                    self.draw_pix(self.petal_pix(p['ang'], PLEN * s, PHW * s, P_WHITE, p['i'] & 1), rx, ry)
        elif phase == 'pluck' and self.pluck_k < N:
            p = self.petals[ORDER[self.pluck_k]]
            wig = clamp(1 - (self.next_pluck - tp) / self.ant_dur())
            a = p['ang'] + sin(T * 38) * 0.075 * wig
            self.draw_pix(self.petal_pix(a, PLEN * (1 + 0.07 * wig), PHW, P_WHITE, p['i'] & 1), rx, ry)
        if fin:
            if self.pink_runs:
                blit(buf, self.pink_runs, rx, ry)
            for p in self.pinks:
                if p['done']:
                    continue
                gr = clamp((tp - p['born']) / 0.7)
                if gr > 0.05:
                    s = ease_back(gr)
                    self.draw_pix(self.petal_pix(p['ang'], PLEN * s, PHW * s, P_PINK, p['i'] & 1), rx, ry)
        cr = rint(7 * ease_back(clamp((tp - T_BUD) / 0.6))) if phase == 'grow' else 7
        if cr >= 1:
            blit(buf, self.center_sprite(cr), rx, ry)

        # kelopak yang sedang melayang jatuh
        for p in self.petals:
            if p['st'] == 'fall':
                blit(buf, self.fall_sprite(p['ang'], p['i'] & 1), rint(p['cx']), rint(p['cy']))

        # hati
        for h in self.hearts:
            spr = HEART_SPR[h['sz']]
            w = len(spr[0])
            x0, y0h = rint(h['x'] - w / 2), rint(h['y'] - len(spr) / 2)
            fade = h['max'] * 0.65
            a = 1 - (h['life'] - fade) / (h['max'] * 0.35) if h['life'] > fade else 1.0
            for r, row in enumerate(spr):
                for k, bit in enumerate(row):
                    if bit != '1':
                        continue
                    if a < 1 and hash2(k + h['seed'], r) >= a:
                        continue
                    put(x0 + k, y0h + r, HEART_HI if (h['sz'] == 0 and r == 1 and k == 1) else h['col'])

        for s in self.sakura:
            put(s['x'], s['y'], s['col'])
            if sin(s['ph']) > 0:
                put(s['x'] + 1, s['y'], s['col'])
            else:
                put(s['x'], s['y'] + 1, s['col'])
        for f in self.flies:
            b = sin(T * f['sp'] + f['ph'])
            if b > 0:
                put(f['x'], f['y'], FLY1)
            if b > 0.7:
                put(f['x'] - 1, f['y'], FLY2)
                put(f['x'] + 1, f['y'], FLY2)
                put(f['x'], f['y'] - 1, FLY2)
                put(f['x'], f['y'] + 1, FLY2)

        # teks
        if phase == 'grow':
            a = min(clamp((tp - 0.3) / 0.5), clamp((3.2 - tp) / 0.5))
            self.draw_text(TEKS_YA + ', ' + TEKS_TIDAK, BX, 16, 1, PAL_DIM, a)
        ty = 12 + rint(sin(T * 1.6))
        p = clamp((T - self.txt_t) / 0.5)
        if p < 1:
            self.draw_text(self.prev_txt[0], BX, ty, 2, self.prev_txt[1], 1 - p)
        self.draw_text(self.txt[0], BX, ty, 2, self.txt[1], p)
        if fin and NAMA and tp > S_NAME:
            s = AWALAN_NAMA + NAMA
            sc = 2 if self.text_width(s, 2) <= W - 8 else 1
            self.draw_text(s, BX, ty + 20, sc, PAL_YES, clamp((tp - S_NAME) / 0.9))


# =====================================================================
#  Musik kotak musik (dibuat sendiri jadi file WAV, diputar lewat winsound)
# =====================================================================
BARS = [[48, 55, 64, 67, 71, 67], [45, 52, 60, 64, 67, 64], [41, 48, 57, 60, 64, 60], [43, 50, 59, 62, 67, 62],
        [40, 47, 55, 59, 62, 59], [45, 52, 60, 64, 67, 64], [38, 45, 53, 57, 60, 57], [43, 50, 59, 62, 65, 62]]
MEL = [[76, 0, 0, 0, 79, 0], [72, 0, 0, 0, 76, 0], [69, 0, 0, 0, 72, 0], [74, 0, 0, 71, 0, 0],
       [71, 0, 0, 0, 67, 0], [72, 0, 0, 0, 76, 0], [77, 0, 0, 74, 0, 0], [71, 0, 0, 0, 74, 0]]
MUSIC_PATH = os.path.join(tempfile.gettempdir(), 'bunga_pixel_musik_v1.wav')


def build_music(path):
    sr, step = 22050, 0.3
    total = int(len(BARS) * 6 * step * sr)
    mix = [0.0] * total

    def note(m, start, vol, dur):
        f = 440 * 2 ** ((m - 69) / 12)
        k = math.log(vol / 0.0001) / dur
        n = int(min(dur, math.log(vol / 0.0015) / k) * sr)
        dec = exp(-k / sr)
        w = 2 * pi * f / sr
        c1, s0, s1 = 2 * cos(w), -sin(w), 0.0
        c2, t0, t1 = 2 * cos(2 * w), -sin(2 * w), 0.0
        env = vol
        i0 = int(start * sr)
        for j in range(n):
            idx = (i0 + j) % total
            mix[idx] += env * (j / 176 if j < 176 else 1.0) * (s1 + 0.2 * t1)
            s0, s1 = s1, c1 * s1 - s0
            t0, t1 = t1, c2 * t1 - t0
            env *= dec

    for b in range(len(BARS)):
        for k in range(6):
            t = (b * 6 + k) * step
            note(BARS[b][k], t, 0.15 if k == 0 else 0.085, 1.6)
            if MEL[b][k]:
                note(MEL[b][k], t, 0.12, 2.2)
    d = int(0.36 * sr)
    out = mix[:]
    for i in range(total):
        out[i] = mix[i] + 0.28 * out[i - d]
    peak = max(max(out), -min(out)) or 1.0
    k = 0.7 * 32767 / peak
    data = array('h', [int(v * k) for v in out])
    tmp = path + '.tmp'
    with wave.open(tmp, 'wb') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(data.tobytes())
    os.replace(tmp, path)


# =====================================================================
#  Jendela (tkinter)
# =====================================================================
class App:
    HINT = 'M = musik {}    R = ulang    Esc = keluar'

    def __init__(self):
        import tkinter as tk
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)   # supaya piksel tajam di layar ber-skala
        except Exception:
            pass
        try:
            import winsound
            self.winsound = winsound
        except ImportError:
            self.winsound = None

        self.root = root = tk.Tk()
        root.title(JUDUL_JENDELA)
        root.configure(bg='#04051a')
        root.resizable(False, False)
        self.scale = SKALA or max(2, min(5, (root.winfo_screenheight() - 170) // H))
        self.scene = Scene()
        self.small = tk.PhotoImage(width=W, height=H)
        self.big = tk.PhotoImage(width=W * self.scale, height=H * self.scale)
        self.view = tk.Label(root, image=self.big, bd=0, highlightthickness=0, cursor='hand2')
        self.view.pack()
        # self.hint = tk.Label(root, text=self.HINT.format('mati'), bg='#04051a', fg='#6f7fd6',
        #                      font=('Courier New', 9), pady=5)
        # self.hint.pack(fill='x')
        self.hint = None              # label petunjuk dimatikan; lihat set_hint()
        self.header = b'P6 %d %d 255\n' % (W, H)

        self.music_on = False
        self.music_playing = False
        self.music_state = 'none'      # none -> building -> ready
        root.bind('<Key-r>', lambda e: self.scene.reset())
        root.bind('<Key-R>', lambda e: self.scene.reset())
        root.bind('<Key-m>', self.toggle_music)
        root.bind('<Key-M>', self.toggle_music)
        root.bind('<Escape>', lambda e: self.close())
        self.view.bind('<Button-1>', self.click)
        root.protocol('WM_DELETE_WINDOW', self.close)
        self.last = self.due = time.perf_counter()
        self.running = True
        self.tick()

    def click(self, _e=None):
        if self.scene.phase == 'finale' and self.scene.tp > 15:
            self.scene.reset()

    def set_hint(self, text):
        if self.hint is not None:
            self.hint.config(text=text)

    def toggle_music(self, _e=None):
        if self.winsound is None:
            self.set_hint('musik hanya tersedia di Windows    R = ulang    Esc = keluar')
            return
        self.music_on = not self.music_on
        if self.music_on:
            if self.music_state == 'none':
                self.music_state = 'building'
                threading.Thread(target=self._build_music, daemon=True).start()
            self.set_hint(self.HINT.format('menyiapkan...' if self.music_state != 'ready' else 'nyala'))
        else:
            self.stop_music()
            self.set_hint(self.HINT.format('mati'))

    def _build_music(self):
        try:
            if not os.path.exists(MUSIC_PATH):
                build_music(MUSIC_PATH)
            self.music_state = 'ready'
        except Exception:
            self.music_state = 'error'

    def stop_music(self):
        if self.music_playing:
            try:
                self.winsound.PlaySound(None, 0)
            except Exception:
                pass
            self.music_playing = False

    def close(self):
        self.running = False
        self.stop_music()
        self.root.destroy()

    def tick(self):
        if not self.running:
            return
        now = time.perf_counter()
        dt = min(0.05, now - self.last) * KECEPATAN
        self.last = now
        self.scene.update(dt)
        self.scene.render()
        self.small.configure(data=self.header + self.scene.buf)
        self.root.tk.call(self.big, 'copy', self.small, '-zoom', self.scale, self.scale)

        if self.music_on and not self.music_playing:
            if self.music_state == 'ready':
                ws = self.winsound
                try:
                    ws.PlaySound(MUSIC_PATH, ws.SND_FILENAME | ws.SND_ASYNC | ws.SND_LOOP | ws.SND_NODEFAULT)
                    self.music_playing = True
                    self.set_hint(self.HINT.format('nyala'))
                except Exception:
                    self.music_state = 'error'
            if self.music_state == 'error':
                self.music_on = False
                self.set_hint('musik gagal diputar    R = ulang    Esc = keluar')

        # jadwal berdasarkan jam mutlak supaya tetap ~30 fps walau timer Windows kasar
        self.due += 1 / 30
        now = time.perf_counter()
        if self.due < now - 0.1:
            self.due = now
        self.root.after(max(1, int((self.due - now) * 1000) - 1), self.tick)

    def run(self):
        self.root.mainloop()


if __name__ == '__main__':
    App().run()
