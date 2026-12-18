#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
The empty swing  -  adegan pixel sedih: ayunan di taman saat senja musim gugur.

Hanya memakai pustaka bawaan Python (tkinter), tidak perlu memasang apa pun.
Jalankan:   python ayunan_kosong.py

Tombol:  M = musik nyala/mati    R = ulang    Esc = keluar
         klik pada gambar = ulang (setelah adegan selesai)
"""
import math
import os
import random
import tempfile
import threading
import time
import wave
from array import array
from math import sin, cos, pi, floor, hypot, exp

# =====================================================================
#  PENGATURAN - ubah teksnya sesukamu (huruf A-Z, angka, dan . , ' ? ! : ♥)
# =====================================================================
NARASI = [                       # kalimat di atas layar, berurutan
    'WE USED TO COME HERE',
    'EVERY AUTUMN',
    'YOU ALWAYS SWUNG HIGHER',
    "NOW IT'S JUST ME",
    'I STILL SAVE YOUR SEAT',
    'THE SWING STILL MOVES FOR YOU',
    "MAYBE IT'S TIME",
    'TO LET YOU GO',
]
KECEPATAN = 1.0                  # 0.5 = lebih lambat, 2 = lebih cepat
SKALA = 0                        # ukuran piksel di layar; 0 = otomatis
JUDUL_JENDELA = 'The empty swing'

# ---------------------------------------------------------------------
W, H = 224, 160
GROUND = 126                     # garis atas rumput
PIV = ((104, 56), (150, 56))     # titik gantung ayunan kiri & kanan
CHAIN_L = 58
CH_OFF = 5
LAMP_X, LAMP_Y = 182, 48
STAND_Y = 132                    # garis kaki tokoh saat berdiri

# ---------- alur waktu (detik) ----------
T_FADE = 1.5
NARASI_T = [2.0, 7.0, 11.5, 19.0, 25.0, 30.0, 39.0, 45.0]
T_MEM_IN0, T_MEM_IN1 = 4.5, 6.0      # masuk ke kenangan
T_MEM_OUT0, T_MEM_OUT1 = 17.0, 19.0  # kembali ke masa kini
T_LAMP0, T_LAMP1 = 22.0, 23.2
T_GUST0, T_GUST1 = 28.0, 34.0
T_GHOST0, T_GHOST1 = 29.0, 33.5
T_STAND, T_WALK = 36.0, 37.5
WALK_SPEED = 13.0
T_REPLAY = 49.0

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


def rint(x):
    return floor(x + 0.5)


def bump(t, a, b):
    return sin(pi * (t - a) / (b - a)) ** 2 if a < t < b else 0.0


# ---------- palet: masa kini (senja dingin) & kenangan (sore keemasan) ----------
def pal(d):
    return {k: ([C(c) for c in v] if isinstance(v, (list, tuple)) else C(v)) for k, v in d.items()}


PRES = pal(dict(
    sky=['#141126', '#1b1631', '#241d3e', '#2f244a', '#3d2c55', '#4e3459', '#623d5a', '#7a4858', '#93565a'],
    hill='#221c33', hill2='#1c172b', house='#18142a', win='#e8b860',
    g1='#1d2626', g2='#212c2c', gtop='#2c3a36', tuft='#34463f',
    trunk='#251c2a', trunk_hi='#30243a', frame='#463e56', frame_hi='#5c5470',
    chain=['#6c6a7c', '#4c4a5c'], seat='#4a3426', seat_d='#33241b', shadow='#161d1d',
    leaf=['#c2662e', '#a84a2a', '#d8843a', '#8a3c26'],
))
MEM = pal(dict(
    sky=['#e9a24e', '#efb15a', '#f3bf66', '#f6ca72', '#f8d47f', '#fadc8c', '#fbe29a', '#fce7a8', '#fdeab2'],
    hill='#c98f52', hill2='#b9804a', house='#a8703f', win='#f7d48a',
    g1='#86a03c', g2='#94b046', gtop='#a8c452', tuft='#b8d060',
    trunk='#5e4030', trunk_hi='#7a5640', frame='#b8503a', frame_hi='#dc7650',
    chain=['#9a8a78', '#c2b29e'], seat='#a5643c', seat_d='#7c4a2c', shadow='#6f8a30',
    leaf=['#f0b040', '#e89a30', '#f8cc58', '#d8782a'],
))
CANOPY_MEM = [C(c) for c in ('#e8a838', '#f0c050', '#d88a2a', '#c8702a', '#f6d060')]
MOON, MOON_D = C('#e8e2c8'), C('#141126')
SUN, SUN_HALO, CLOUD_M = C('#fff4cf'), C('#ffe9a8'), C('#fde6b0')
STAR, STAR_D = C('#d8d4ec'), C('#6a6290')
BIRD = C('#7a4a30')
WARM_L = (255, 214, 150)
POLE_D, POLE_L = C('#2e2a3a'), C('#423d52')
BULB_ON, BULB_OFF = C('#fff0c4'), C('#3a3846')
HEART_COLS = [C(c) for c in ('#ff5c8a', '#ff7aa2', '#ff8fb8')]
NOTE_C = C('#fff6e0')
BLACK = C('#000000')
NAR = dict(c=C('#c9c2dd'), s=C('#120f20'))
NAR_MEM = dict(c=C('#fff3d6'), s=C('#8a4e22'))
NAR_END = dict(c=C('#f3eefb'), s=C('#120f20'))
GHOST_L, GHOST_D = C('#d6d0ee'), C('#9a94bb')

FIG_A = {k: C(v) for k, v in dict(h='#2a1f2d', s='#d9a88f', E='#1c1520', r='#a8394a', c='#4a5168',
                                    C='#363b4f', p='#262a3a', b='#15161e', m='#8a3a3a').items()}
FIG_B = {k: C(v) for k, v in dict(h='#7a4a30', s='#e6b89c', E='#2a1a1a', r='#4a7ab0', c='#e0b040',
                                    C='#b8862a', p='#3a3a55', b='#2a1e1e', m='#9a3a3a').items()}

# ---------- font piksel 5x7 ----------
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
    ':': '0,0,1,0,0,1,0', '?': '01110,10001,00001,00010,00100,00000,00100',
    '♥': '0000000,0110110,1111111,1111111,0111110,0011100,0001000',
}
FONT = {k: v.split(',') for k, v in FONT.items()}


def glyph(ch):
    return FONT.get(ch, FONT[' '])


def text_width(s, sc):
    return sum((len(glyph(ch)[0]) + 1) * sc for ch in s.upper()) - sc


def wrap_lines(s):
    """Pecah kalimat jadi 1-2 baris berukuran besar; kalau tidak muat, pakai huruf kecil."""
    s = s.upper()
    if text_width(s, 2) <= W - 8:
        return [s], 2
    words, lines, cur = s.split(' '), [], ''
    for w in words:
        test = (cur + ' ' + w).strip()
        if text_width(test, 2) <= W - 8:
            cur = test
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    if len(lines) <= 2 and all(text_width(l, 2) <= W - 8 for l in lines):
        return lines, 2
    return [s], 1


# ---------- sprite tokoh (menghadap kanan) ----------
HEAD_UP = ['..hhhh..', '.hhhhhh.', '.hhhhhss', '.hhhhsEs', '.hhhhssm', '..hhss..']
HEAD_DOWN = ['..hhhh..', '.hhhhhh.', '.hhhhhhh', '.hhhhhss', '.hhhhsEs', '..hhsss.']
HEAD_B = ['..hhhh..', '.hhhhhh.', 'hhhhhhss', 'hhhhhsEs', 'hhhhhssm', 'hh.hss..']
TORSO_SIT = ['..rrrr..', '.rccccc.', '.rcCccc.', '..cCccc.', '..cCccc.', '..cCccc.', '.ccCcccc']
THIGH = ['..pppppp', '..pppppp']
LOWER = {
    'hang': [(4, 0, 'p'), (4, 1, 'p'), (4, 2, 'p'), (4, 3, 'p'), (4, 4, 'b'), (5, 4, 'b')],
    'ext': [(5, -2, 'p'), (6, -2, 'p'), (7, -2, 'p'), (5, -1, 'p'), (6, -1, 'p'), (7, -1, 'p'),
            (8, -3, 'b'), (8, -2, 'b'), (8, -1, 'b')],
    'tuck': [(4, 0, 'p'), (3, 1, 'p'), (3, 2, 'p'), (2, 3, 'p'), (1, 4, 'b'), (2, 4, 'b')],
}
TORSO = ['..rrrr..', '.rccccc.', '.rcCccc.', '.rcCccc.', '..cCccc.',
         '..cCccc.', '..cCccc.', '..cCccc.', '.ccCcccc', '.CCccccC']
LEGS_STAND = ['..pppp..', '..pp.p..', '..p..p..', '..p..p..', '..p..p..', '..bb.bb.']
LEGS_A = ['..pppp..', '.pp..pp.', '.p....p.', 'pp.....p', 'p......p', 'bb....bb']
LEGS_B = ['..pppp..', '...ppp..', '...pp...', '...pp...', '...pp...', '...bbb..']
LEGS_WALK = [LEGS_A, LEGS_B, LEGS_A, LEGS_B]
HEART_SPR = [['0110110', '1111111', '1111111', '0111110', '0011100', '0001000'], ['01010', '11111', '01110', '00100']]
NOTE_SPR = ['0011', '0010', '0010', '1110', '1110']


def to_runs(pix):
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


# ---------- gerak ayunan ----------
def th_mem_a(t):
    return 0.55 * sin(1.9 * t)


def th_mem_b(t):
    return 0.64 * sin(1.9 * t + 0.45)


def th_pres_left(t):
    if t < T_STAND:
        return 0.045 * sin(0.9 * t)
    s = t - T_STAND
    return 0.24 * exp(-s * 0.07) * sin(1.7 * s) + 0.04 * sin(1.3 * t)


def th_pres_right(t):
    amp = 0.07 + 0.3 * bump(t, T_GUST0, T_GUST1)
    if t > 47:
        amp += 0.12 * max(0.0, sin((t - 47) * 0.4))
    return amp * sin(1.7 * t + 1)


def mem_alpha(t):
    if t < T_MEM_IN0 or t >= T_MEM_OUT1:
        return 0.0
    if t < T_MEM_IN1:
        return (t - T_MEM_IN0) / (T_MEM_IN1 - T_MEM_IN0)
    if t < T_MEM_OUT0:
        return 1.0
    return 1 - (t - T_MEM_OUT0) / (T_MEM_OUT1 - T_MEM_OUT0)


class Scene:
    """Seluruh animasi. update(dt) memajukan waktu, render() mengisi self.buf (RGB)."""

    def __init__(self):
        self.cache = {}
        self.build_tree()
        self.bg_mem = self.build_bg(MEM, memory=True, lamp=False)
        self.bg_off = self.build_bg(PRES, memory=False, lamp=False)
        self.bg_on = self.build_bg(PRES, memory=False, lamp=True)
        self.buf = bytearray(self.bg_off)
        lv = [[] for _ in range(16)]
        dis = [[] for _ in range(16)]
        for y in range(H):
            for x in range(W):
                i = (y * W + x) * 3
                lv[BM[(y & 3) * 4 + (x & 3)]].append(i)
                dis[min(15, int(16 * (0.45 * bayer(x, y) + 0.55 * hash2(x // 2, y // 2))))].append(i)
        self.bayer_idx = lv
        self.dissolve_idx = dis
        r = random.Random(4).random
        self.stars = [(int(r() * W), int(r() * 70), r() * 6.28, 0.5 + r() * 2) for _ in range(22)]
        self.reset()

    # ----- pohon (bentuknya sama di kedua masa) -----
    def build_tree(self):
        r = random.Random(77).random
        segs, tips = [], []

        def grow(x, y, ang, ln, wd, depth):
            x1, y1 = x + cos(ang) * ln, y - sin(ang) * ln
            segs.append((x, y, x1, y1, wd))
            if depth == 0 or ln < 4:
                tips.append((x1, y1))
                return
            for da in (-0.42 - r() * 0.25, 0.32 + r() * 0.25):
                grow(x1, y1, ang + da, ln * (0.68 + r() * 0.12), max(1.0, wd * 0.62), depth - 1)
            if depth >= 3 and r() < 0.5:
                grow(x1, y1, ang + (r() - 0.5) * 0.3, ln * 0.55, max(1.0, wd * 0.5), depth - 2)

        grow(30, GROUND + 1, pi / 2 - 0.06, 30, 5.0, 5)
        self.segs, self.tips = segs, tips

    def build_bg(self, P, memory, lamp):
        r = random.Random(1112).random
        px = [P['g1']] * (W * H)

        def setp(x, y, c):
            if 0 <= x < W and 0 <= y < H:
                px[y * W + x] = c

        sky = P['sky']
        hill = [GROUND - 14 - 7 * sin(x * 0.03 + 1.2) - 4 * sin(x * 0.075 + 0.3) for x in range(W)]
        for y in range(H):
            for x in range(W):
                if y < GROUND:
                    t = (y / GROUND) * (len(sky) - 1)
                    i = int(t)
                    c = sky[min(len(sky) - 1, i + (1 if t - i > bayer(x, y) else 0))]
                    if memory and y < 60:
                        cv = sin(x * 0.05 + y * 0.18) + sin(x * 0.023 - y * 0.07 + 2)
                        if cv > 1.35 and bayer(x, y) < (cv - 1.35) * 1.6:
                            c = CLOUD_M
                    if y >= hill[x]:
                        c = P['hill2'] if (y - hill[x]) / 16 > bayer(x, y) else P['hill']
                else:
                    c = P['g2'] if ((y - GROUND) / (H - GROUND)) * 0.8 > bayer(x, y) else P['g1']
                    if y <= GROUND + 1:
                        c = P['gtop']
                px[y * W + x] = c
        if memory:                                     # matahari sore
            for y in range(40, 100):
                for x in range(170, W):
                    d = hypot(x - 202, y - 70)
                    if d < 9.3:
                        setp(x, y, SUN)
                    elif d < 24 and (1 - (d - 9) / 15) ** 1.5 * 0.9 > bayer(x, y):
                        setp(x, y, SUN_HALO)
        else:                                          # bulan sabit
            for y in range(28, 50):
                for x in range(200, 222):
                    if hypot(x - 211, y - 39) < 5.5 and hypot(x - 213.5, y - 37.5) >= 4.6:
                        setp(x, y, MOON)
        for hx in (8, 58, 120, 196):                   # rumah kecil jauh di bukit
            base = int(hill[hx + 3]) + 4
            for y in range(base - 4, base + 1):
                for x in range(hx, hx + 7):
                    setp(x, y, P['house'])
            for j, (a0, a1) in enumerate(((-1, 8), (0, 7), (1, 6), (2, 5))):
                for x in range(hx + a0, hx + a1):
                    setp(x, base - 5 - j, P['house'])
            setp(hx + 2, base - 2, P['win'])
        for x in range(W):                             # rumput & daun kering
            h = 1 + int(r() * 3) + (2 if r() < 0.12 else 0)
            for k in range(h):
                setp(x, GROUND - k, P['tuft'] if k == h - 1 else P['gtop'])
        for _ in range(120 if not memory else 40):
            x, y = int(r() * W), GROUND + 3 + int(r() * (H - GROUND - 4))
            c = P['leaf'][int(r() * 4)]
            setp(x, y, c)
            if r() < 0.5:
                setp(x + 1, y, c)
        # pohon
        for x0, y0, x1, y1, wd in self.segs:
            n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
            rad = wd / 2
            for i in range(n + 1):
                cx, cy = lerp(x0, x1, i / n), lerp(y0, y1, i / n)
                ir = int(rad + 1)
                for dy in range(-ir, ir + 1):
                    for dx in range(-ir, ir + 1):
                        if dx * dx + dy * dy <= rad * rad + 0.3:
                            setp(rint(cx + dx), rint(cy + dy), P['trunk_hi'] if dx < -rad * 0.3 and wd > 2 else P['trunk'])
        rt = random.Random(9).random
        for tx, ty in self.tips:
            if memory:
                for _ in range(26):
                    a, d = rt() * 6.28, rt() * 7
                    setp(rint(tx + cos(a) * d * 1.2), rint(ty + sin(a) * d), CANOPY_MEM[int(rt() * 5)])
            else:
                for _ in range(int(rt() * 3)):
                    setp(rint(tx + rt() * 4 - 2), rint(ty + rt() * 3), P['leaf'][int(rt() * 4)])
        # rangka ayunan
        for (ax, ay), (bx, by) in (((84, 54), (76, GROUND + 2)), ((84, 54), (92, GROUND + 2)),
                                   ((170, 54), (162, GROUND + 2)), ((170, 54), (178, GROUND + 2))):
            n = by - ay
            for i in range(n + 1):
                x = rint(lerp(ax, bx, i / n))
                setp(x, ay + i, P['frame'])
                setp(x + 1, ay + i, P['frame_hi'] if ax > bx else P['frame'])
        for x in range(82, 173):
            setp(x, 53, P['frame_hi'])
            setp(x, 54, P['frame'])
            setp(x, 55, P['frame'])
        for px0, py0 in PIV:
            for side in (-CH_OFF, CH_OFF):
                setp(px0 + side, py0, P['chain'][1])
        # tiang lampu (masa kini saja)
        if not memory:
            for y in range(LAMP_Y - 4, GROUND + 4):
                setp(190, y, POLE_D)
                setp(191, y, POLE_L)
            for x in range(188, 194):
                for y in range(GROUND + 1, GROUND + 4):
                    setp(x, y, POLE_D)
            for i in range(10):
                setp(190 - i, LAMP_Y - 5 - (1 if i < 3 else 0), POLE_D)
            for x in range(177, 188):
                setp(x, LAMP_Y - 4, POLE_D)
                setp(x, LAMP_Y - 3, POLE_D)
            for x in range(178, 187):
                setp(x, LAMP_Y - 2, POLE_L)
        out = bytearray(b''.join(px))
        if lamp:
            for y in range(LAMP_Y - 18, H):
                for x in range(LAMP_X - 60, min(W, LAMP_X + 60)):
                    if x < 0:
                        continue
                    a = 0.0
                    dy = y - LAMP_Y
                    if dy > 0:
                        hw = dy * 0.42 + 3
                        ax = abs(x - LAMP_X)
                        if ax < hw:
                            a += 0.16 * (1 - dy / 150) * min(1.0, (1 - ax / hw) * 2.5)
                    dp = ((x - LAMP_X) / 40) ** 2 + ((y - (GROUND + 8)) / 9) ** 2
                    if dp < 1 and y >= GROUND:
                        a += 0.38 * (1 - dp)
                    dh = hypot(x - LAMP_X, (y - LAMP_Y + 1) * 1.2)
                    if dh < 15:
                        a += 0.55 * (1 - dh / 15) ** 1.5
                    if a <= 0:
                        continue
                    q = min(0.65, floor(a * 7 + bayer(x, y)) / 7)
                    if q > 0:
                        i = (y * W + x) * 3
                        for ch in range(3):
                            out[i + ch] = int(out[i + ch] * (1 - q) + WARM_L[ch] * q)
        return bytes(out)

    # ----- keadaan -----
    def reset(self):
        self.t = 0.0
        self.layer_off = bytearray(self.bg_off)
        self.layer_on = bytearray(self.bg_on)
        self.stamped = 0
        self.leaves = [self.new_leaf(True) for _ in range(44)]
        self.floaties = []
        self.next_float = T_MEM_IN1
        self.lamp_on = False
        self.wind = 12.0

    def new_leaf(self, initial=False):
        if rnd() < 0.6:
            tx, ty = random.choice(self.tips)
            x, y = tx + rnd() * 8 - 4, ty + rnd() * 4
        else:
            x, y = rnd() * W * 0.7 - 30, -3.0
        if initial:
            x, y = rnd() * W, rnd() * GROUND
        return [x, y, 8 + rnd() * 9, rnd() * 6.28, int(rnd() * 4), 2 + rnd() * 3,
                GROUND + 2 + rnd() * (H - GROUND - 4)]

    def update(self, dt):
        self.t = t = self.t + dt
        if t < T_LAMP0:
            self.lamp_on = False
        elif t < T_LAMP1:
            self.lamp_on = hash2(int(t * 15), 5) > 0.5
        else:
            self.lamp_on = True
        wind = 12 + 45 * bump(t, T_GUST0, T_GUST1)
        if t > 47:
            wind += 14 * max(0.0, sin((t - 47) * 0.4))
        self.wind = wind
        for i, lf in enumerate(self.leaves):
            lf[3] += lf[5] * dt
            lf[0] += (wind * (0.7 + 0.3 * sin(lf[3] * 0.7)) + sin(lf[3]) * 9) * dt
            lf[1] += lf[2] * (0.6 + 0.4 * abs(sin(lf[3]))) * dt
            if lf[1] >= lf[6]:
                if self.stamped < 700:
                    x, y = rint(lf[0]), rint(lf[1])
                    if 0 <= x < W and 0 <= y < H:
                        j = (y * W + x) * 3
                        c = PRES['leaf'][lf[4]]
                        self.layer_off[j:j + 3] = c
                        self.layer_on[j:j + 3] = c
                        self.stamped += 1
                self.leaves[i] = self.new_leaf()
            elif lf[0] > W + 6:
                self.leaves[i] = self.new_leaf()
        if mem_alpha(t) > 0.3 and t >= self.next_float:
            k = int(rnd() * 2)
            th = th_mem_a(t) if k == 0 else th_mem_b(t)
            px0, py0 = PIV[k]
            cx, cy = px0 + sin(th) * CHAIN_L, py0 + cos(th) * CHAIN_L
            self.floaties.append([cx + 1, cy - 18, 0.0, 0 if rnd() < 0.55 else 1, random.choice(HEART_COLS),
                                  rnd() * 6.28])
            self.next_float = t + 0.45 + rnd() * 0.4
        for f in self.floaties:
            f[2] += dt
            f[1] -= 11 * dt
            f[0] += sin(f[5] + f[2] * 2.5) * 6 * dt
        self.floaties = [f for f in self.floaties if f[2] < 2.6]

    # ----- alat gambar -----
    def put(self, x, y, c):
        x = floor(x + 0.5)
        y = floor(y + 0.5)
        if 0 <= x < W and 0 <= y < H:
            i = (y * W + x) * 3
            self.buf[i:i + 3] = c

    def text_sprite(self, s, sc, col, sh):
        key = ('txt', s, sc, col, sh)
        hit = self.cache.get(key)
        if hit:
            return hit
        pix = {}
        o = sc - 1 if sc > 1 else 1
        for c0, off in ((sh, o), (col, 0)):
            x = 0
            for ch in s:
                g = glyph(ch)
                c = HEART_COLS[0] if ch == '♥' else c0
                for r, row in enumerate(g):
                    for k, bit in enumerate(row):
                        if bit == '1':
                            for yy in range(sc):
                                for xx in range(sc):
                                    pix[(x + k * sc + xx + off, r * sc + yy + off)] = c
                x += (len(g[0]) + 1) * sc
        hit = (pix, to_runs(pix), text_width(s, sc))
        self.cache[key] = hit
        return hit

    def draw_text(self, s, cx, y0, sc, pal_, a):
        if not s or a <= 0:
            return
        pix, runs, w = self.text_sprite(s, sc, pal_['c'], pal_['s'])
        x0 = rint(cx - w / 2)
        if a >= 1:
            blit(self.buf, runs, x0, y0)
        else:
            for (x, y), c in pix.items():
                if hash2(x + x0, y + y0) < a:
                    self.put(x + x0, y + y0, c)

    def sitter_pix(self, fig, head, ghost):
        key = ('sit', id(fig), id(head), ghost)
        hit = self.cache.get(key)
        if hit is None:
            hit = []
            for row, line in enumerate(head + TORSO_SIT + THIGH):
                for col, ch in enumerate(line):
                    if ch != '.':
                        c = fig[ch]
                        if ghost:
                            c = GHOST_D if ch in 'hCpb' else GHOST_L
                        hit.append((col - 3, row - 15, c))
            self.cache[key] = hit
        return hit

    # ----- ayunan & tokoh -----
    def seat_pos(self, k, th):
        px0, py0 = PIV[k]
        return rint(px0 + sin(th) * CHAIN_L), rint(py0 + cos(th) * CHAIN_L)

    def draw_swing(self, k, th, P):
        px0, py0 = PIV[k]
        s, c = sin(th), cos(th)
        put = self.put
        ch = P['chain']
        for side in (-CH_OFF, CH_OFF):
            ax = px0 + side
            for j in range(1, CHAIN_L):
                put(ax + s * j, py0 + c * j, ch[j & 1])
        cx, cy = self.seat_pos(k, th)
        for dx in range(-6, 7):
            put(cx + dx, cy, P['seat'])
            if abs(dx) < 6:
                put(cx + dx, cy + 1, P['seat_d'])
        return cx, cy

    def draw_sitter(self, cx, cy, th, fig, head, pose, alpha=1.0, ghost=False):
        put = self.put
        if alpha < 1:
            def P(x, y, c):
                if hash2(cx + x, cy + y) < alpha:
                    put(cx + x, cy + y, c)
        else:
            def P(x, y, c):
                put(cx + x, cy + y, c)
        hd = rint(-sin(th) * 8)
        sleeve = GHOST_D if ghost else fig['C']
        skin = GHOST_L if ghost else fig['s']
        for x in range(-4 + hd, 0):                    # lengan belakang
            P(x, -8, sleeve)
        P(-5 + hd, -8, skin)
        for x, y, c in self.sitter_pix(fig, head, ghost):
            P(x, y, c)
        for x, y, ch in LOWER[pose]:
            P(x, y, (GHOST_D if ghost else fig[ch]))
        for x in range(3, 5 + hd):                     # lengan depan
            P(x, -8, sleeve)
        P(5 + hd, -8, skin)

    def draw_walker(self):
        t = self.t
        if t >= T_WALK:
            wt = t - T_WALK
            fx = 100 - wt * WALK_SPEED
            facing = -1
        else:
            wt, fx, facing = -1.0, 100, 1
        if fx < -16:
            return
        fx = rint(fx)
        walking = wt > 0
        frame = int(wt * 5) % 4 if walking else 0
        top = STAND_Y - 21 - (1 if walking and frame % 2 else 0)
        rows = HEAD_DOWN + TORSO + (LEGS_WALK[frame] if walking else LEGS_STAND)
        put = self.put
        for y, line in enumerate(rows):
            for x, ch in enumerate(line):
                if ch != '.':
                    put(fx + (x if facing > 0 else 7 - x), top + y, FIG_A[ch])

    # ----- gambar -----
    def render_mode(self, memory):
        t = self.t
        buf = self.buf
        put = self.put
        P = MEM if memory else PRES
        if memory:
            buf[:] = self.bg_mem
            for k in range(3):                         # burung
                x = (t * 14 + k * 70) % (W + 40) - 20
                y = 18 + k * 8 + sin(t * 1.3 + k) * 2
                up = int(t * 5 + k) % 2
                put(x, y, BIRD)
                put(x - 1, y - up, BIRD)
                put(x + 1, y - up, BIRD)
                put(x - 2, y - 1 + up, BIRD)
                put(x + 2, y - 1 + up, BIRD)
        else:
            buf[:] = self.layer_on if self.lamp_on else self.layer_off
            for x, y, ph, sp in self.stars:
                b = 0.5 + 0.5 * sin(t * sp + ph)
                if b > 0.35:
                    put(x, y, STAR if b > 0.8 else STAR_D)
            for x in range(179, 186):
                put(x, LAMP_Y - 1, BULB_ON if self.lamp_on else BULB_OFF)

        if memory:
            thl, thr = th_mem_a(t), th_mem_b(t)
        else:
            thl, thr = th_pres_left(t), th_pres_right(t)
        for k, th in ((0, thl), (1, thr)):             # bayangan kursi di rumput
            cx, _ = self.seat_pos(k, th)
            for dx in range(-5, 6):
                if (dx + k) % 2 == 0 or abs(dx) < 4:
                    put(cx + dx, GROUND + 6, P['shadow'])

        cx, cy = self.draw_swing(0, thl, P)
        if memory:
            pose = 'ext' if thl > 0.2 else 'tuck' if thl < -0.2 else 'hang'
            self.draw_sitter(cx, cy, thl, FIG_A, HEAD_UP, pose)
        elif t < T_STAND:
            self.draw_sitter(cx, cy, thl, FIG_A, HEAD_DOWN, 'hang')
        cx, cy = self.draw_swing(1, thr, P)
        if memory:
            pose = 'ext' if thr > 0.2 else 'tuck' if thr < -0.2 else 'hang'
            self.draw_sitter(cx, cy, thr, FIG_B, HEAD_B, pose)
        else:
            ga = 0.5 * bump(t, T_GHOST0, T_GHOST1)
            if ga > 0.02:
                pose = 'ext' if thr > 0.2 else 'tuck' if thr < -0.2 else 'hang'
                self.draw_sitter(cx, cy, thr, FIG_B, HEAD_B, pose, ga, ghost=True)
        if not memory and t >= T_STAND:
            self.draw_walker()

        if memory:
            for x, y, age, kind, col, _ in self.floaties:
                a = 1 - age / 2.6
                spr = HEART_SPR[1] if kind == 0 else NOTE_SPR
                c = col if kind == 0 else NOTE_C
                x0, y0 = rint(x), rint(y)
                for r, row in enumerate(spr):
                    for k, bit in enumerate(row):
                        if bit == '1' and hash2(k + int(x * 7), r + 3) < a:
                            put(x0 + k, y0 + r, c)

        lc = P['leaf']
        for lf in self.leaves:
            c = lc[lf[4]]
            put(lf[0], lf[1], c)
            if sin(lf[3]) > 0.2:
                put(lf[0] + 1, lf[1], c)
            else:
                put(lf[0], lf[1] + 1, c)

    def render(self):
        t = self.t
        a = mem_alpha(t)
        if a >= 1:
            self.render_mode(True)
        elif a <= 0:
            self.render_mode(False)
        else:                                          # kenangan larut / muncul
            self.render_mode(True)
            mem = bytes(self.buf)
            self.render_mode(False)
            buf = self.buf
            for lvl in range(int(a * 16)):
                for j in self.dissolve_idx[lvl]:
                    buf[j:j + 3] = mem[j:j + 3]

        i = 0
        while i < len(NARASI) and t >= NARASI_T[i]:
            i += 1
        i -= 1
        if i >= 0:
            p = clamp((t - NARASI_T[i]) / 0.7)
            if p < 1 and i > 0:
                self.draw_narasi(i - 1, 1 - p)
            self.draw_narasi(i, p)

        if t < T_FADE:
            fa = t / T_FADE
            for lvl in range(int(fa * 16), 16):
                for j in self.bayer_idx[lvl]:
                    self.buf[j:j + 3] = BLACK

    def draw_narasi(self, i, a):
        lines, sc = wrap_lines(NARASI[i])
        if i == len(NARASI) - 1:
            pal_ = NAR_END
        else:
            pal_ = NAR_MEM if mem_alpha(NARASI_T[i] + 0.01) > 0.5 else NAR
        for k, line in enumerate(lines):
            y = (6 + k * 16) if sc == 2 else 9
            self.draw_text(line, W / 2, y, sc, pal_, a)


# =====================================================================
#  Musik kotak musik yang sedih + desir angin (WAV, diputar lewat winsound)
# =====================================================================
BARS = [[50, 57, 62, 65, 69, 65], [46, 53, 58, 62, 65, 62], [41, 48, 57, 60, 65, 60], [48, 55, 60, 64, 67, 64],
        [43, 50, 55, 58, 62, 58], [50, 57, 62, 65, 69, 65], [45, 52, 57, 61, 64, 61], [50, 57, 62, 65, 69, 65]]
MEL = [[74, 0, 0, 77, 0, 0], [76, 0, 0, 74, 0, 0], [72, 0, 0, 0, 69, 0], [72, 0, 0, 0, 0, 0],
       [70, 0, 0, 74, 0, 0], [72, 0, 0, 69, 0, 0], [73, 0, 0, 0, 76, 0], [74, 0, 0, 0, 0, 0]]
MUSIC_PATH = os.path.join(tempfile.gettempdir(), 'ayunan_musik_v1.wav')


def build_music(path):
    sr, step = 22050, 0.42
    total = int(len(BARS) * 6 * step * sr)
    mix = [0.0] * total

    def note(m, start, vol, dur, bright):
        f = 440 * 2 ** ((m - 69) / 12)
        k = math.log(vol / 0.0001) / dur
        n = int(min(dur, math.log(vol / 0.0015) / k) * sr)
        dec = exp(-k / sr)
        w = 2 * pi * f / sr
        c1, s0, s1 = 2 * cos(w), -sin(w), 0.0
        c3, t0, t1 = 2 * cos(3 * w), -sin(3 * w), 0.0
        env = vol
        i0 = int(start * sr)
        for j in range(n):
            idx = (i0 + j) % total
            mix[idx] += env * (j / 120 if j < 120 else 1.0) * (s1 + bright * t1)
            s0, s1 = s1, c1 * s1 - s0
            t0, t1 = t1, c3 * t1 - t0
            env *= dec

    for b in range(len(BARS)):
        for k in range(6):
            t = (b * 6 + k) * step
            note(BARS[b][k], t, 0.10 if k == 0 else 0.06, 2.0, 0.05)
            if MEL[b][k]:
                note(MEL[b][k], t, 0.10, 2.6, 0.18)
    d = int(0.42 * sr)
    out = mix[:]
    for i in range(total):
        out[i] = mix[i] + 0.32 * out[i - d]
    rr = random.Random(8).random
    lp = lp2 = 0.0
    for i in range(total):                         # desir angin yang naik-turun
        lp += ((rr() * 2 - 1) - lp) * 0.05
        lp2 += (lp - lp2) * 0.05
        swell = 0.55 + 0.45 * sin(2 * pi * i / total * 2 + 1)
        out[i] += lp2 * 0.9 * swell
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
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass
        try:
            import winsound
            self.winsound = winsound
        except ImportError:
            self.winsound = None

        self.root = root = tk.Tk()
        root.title(JUDUL_JENDELA)
        root.configure(bg='#07060c')
        root.resizable(False, False)
        self.scale = SKALA or max(2, min(6, (root.winfo_screenheight() - 170) // H,
                                         (root.winfo_screenwidth() - 60) // W))
        self.scene = Scene()
        self.small = tk.PhotoImage(width=W, height=H)
        self.big = tk.PhotoImage(width=W * self.scale, height=H * self.scale)
        self.view = tk.Label(root, image=self.big, bd=0, highlightthickness=0, cursor='hand2')
        self.view.pack()
        # self.hint = tk.Label(root, text=self.HINT.format('mati'), bg='#07060c', fg='#6a6290',
        #                      font=('Courier New', 9), pady=5)
        # self.hint.pack(fill='x')
        self.hint = None              # label petunjuk dimatikan; lihat set_hint()
        self.header = b'P6 %d %d 255\n' % (W, H)

        self.music_on = False
        self.music_playing = False
        self.music_state = 'none'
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
        if self.scene.t > T_REPLAY:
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

        self.due += 1 / 30
        now = time.perf_counter()
        if self.due < now - 0.1:
            self.due = now
        self.root.after(max(1, int((self.due - now) * 1000) - 1), self.tick)

    def run(self):
        self.root.mainloop()


if __name__ == '__main__':
    App().run()
