#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
The corner  -  adegan pixel "gamon" (gagal move on).

Seseorang menunggu di sudut jalan tempat mereka pertama bertemu, dengan kantong tidur
dan papan karton. Hari berganti, hujan, masuk berita, sampai musim dingin.

Hanya memakai pustaka bawaan Python (tkinter), tidak perlu memasang apa pun.
Jalankan:   python sudut_jalan.py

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
from math import sin, cos, pi, floor, hypot

# =====================================================================
#  PENGATURAN - ubah teksnya sesukamu (huruf A-Z, angka, dan . , ' ? ! : ♥)
# =====================================================================
NARASI = [
    'THIS IS THE CORNER WHERE WE MET',
    "SO THIS IS WHERE I'LL WAIT",
    'STRANGERS OFFER COINS',
    "I'M ONLY WAITING FOR YOU",
    'THEY TELL ME TO GO HOME',
    'BUT YOU WERE MY HOME',
    "NOW I'M ON THE NEWS",
    "MAYBE YOU'LL SEE ME",
    'THEN YOU WALKED RIGHT PAST',
    'WITH SOMEONE NEW',
    'SAME CORNER. STILL HERE.',
]
PAPAN = ['HAVE YOU', 'SEEN HER?']      # tulisan di papan karton (huruf kecil 3x5)
TEKS_HARI = 'DAY'
KECEPATAN = 1.0
SKALA = 0
JUDUL_JENDELA = 'The corner'

# ---------------------------------------------------------------------
W, H = 224, 160
WALK_Y = 141                     # garis kaki pejalan kaki
SIDE_Y, CURB_Y, ROAD_Y = 124, 140, 142
MX, MY = 96, 108                 # posisi tokoh duduk (kiri-atas)
LAMP_HX, LAMP_HY = 123, 35       # kepala lampu jalan
TVS = [(142, 82, 16, 11), (164, 78, 22, 15), (192, 82, 16, 11)]

# ---------- alur waktu (detik) ----------
T_FADE = 1.5
NARASI_T = [1.5, 7.0, 14.0, 17.5, 21.0, 25.5, 29.5, 32.5, 41.0, 44.0, 47.5]
T_SIGN0, T_SIGN1 = 3.0, 4.0
T_PHOTO0, T_PHOTO1 = 4.5, 8.5
LAPSES = [(9.0, 12.5, 1, 12), (18.5, 20.0, 12, 37), (27.0, 28.5, 37, 102), (34.0, 36.0, 102, 214)]
BG_KEYS = [(0, 'day'), (9.0, 'day'), (12.5, 'dusk'), (18.5, 'dusk'), (20.0, 'night'), (34.0, 'night'), (36.0, 'winter')]
T_RAIN0, T_RAIN1 = 19.5, 27.0
T_SNOW = 34.5
T_COIN_IN, COIN_STOP, T_COIN_GO = 12.6, 124, 17.3
T_SHAKE0, T_SHAKE1 = 16.2, 17.0
T_COP_IN, COP_STOP, T_COP_GO = 20.3, 118, 26.0
T_TALK0, T_TALK1 = 23.0, 25.5
T_HAND0, T_HAND1 = 25.0, 26.0
T_CAM_IN, CAM_STOP, T_CAM_GO = 27.8, 70, 32.8
FLASHES = [30.2, 30.9]
T_LIVE0, T_LIVE1 = 30.5, 40.0
T_COUPLE = 36.6
T_STAND0, T_STAND1 = 40.6, 45.0
T_ARM0, T_ARM1 = 41.0, 44.0
T_REPLAY = 51.0
BUSY = [(12.4, 17.8), (20.1, 27.0), (27.6, 33.6), (36.2, 46.0)]

rnd = random.Random()


def C(h):
    return bytes.fromhex(h.lstrip('#'))


def T3(h):
    b = C(h)
    return (b[0], b[1], b[2])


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


def dim(c, k):
    return bytes(int(v * k) for v in c)


# ---------- palet ----------
SKY_MODES = {
    'day': (T3('#7fb6ee'), T3('#d4e9ff')),
    'dusk': (T3('#3b2a5a'), T3('#ff9a6a')),
    'night': (T3('#090d22'), T3('#1e2648')),
    'winter': (T3('#0b1128'), T3('#28304f')),
}
TINT = {'day': (1, 1, 1), 'dusk': (0.8, 0.62, 0.66), 'night': (0.3, 0.34, 0.5), 'winter': (0.34, 0.38, 0.56)}
LAMP_K = {'day': 0.0, 'dusk': 0.6, 'night': 1.0, 'winter': 1.0}
WARM = (255, 206, 150)
SNOW_GROUND = (205, 214, 236)

# tokoh utama
BEANIE, BEANIE_D = C('#a33a3a'), C('#7a2a2a')
SKIN, SKIN_D = C('#e2b294'), C('#b88468')
HAIR = C('#3a2a22')
EYE = C('#2a1a18')
COAT, COAT_D = C('#6b4a36'), C('#4f3626')
SCARF = C('#8a8f9a')
BAG, BAG_L, BAG_D = C('#3f5a3a'), C('#56744d'), C('#2b3f28')
PANTS, SHOE = C('#34343f'), C('#1d1d22')
PHOTO_B, PHOTO_P = C('#f4f0e6'), C('#e88aa0')
CARD, CARD_D, CARD_INK = C('#c49a6c'), C('#9a7448'), C('#3a2a1e')
SNOWC = C('#eef2fb')
# lain-lain
COP_COAT, COP_CAP, COP_BADGE = T3('#2a3550'), T3('#1c2438'), T3('#e0c060')
LIGHT_C = C('#f0dca0')
CAM_BODY, CAM_RED = C('#2a2a30'), C('#ff3a3a')
WOMAN_COAT, WOMAN_HAIR = T3('#b0303e'), T3('#5a3424')
PARTNER_COAT = T3('#2e3448')
UMB_COLS = [T3(c) for c in ('#2e2e38', '#3a5a8a', '#7a2a3a', '#4a6a4a', '#8a6a2a')]
COATS = [T3(c) for c in ('#5a6a8a', '#8a5a4a', '#4a6a5a', '#7a7a82', '#9a6a3a', '#5a4a6a', '#b0884a', '#6a8a9a')]
PANTS_C = [T3(c) for c in ('#2e3038', '#3a3a4a', '#4a4036', '#25252c')]
HAIRS = [T3(c) for c in ('#2a1e18', '#4a3424', '#1a1a1a', '#8a6a3a', '#6a6a6a')]
SKINS = [T3(c) for c in ('#e8bc9c', '#c98e6c', '#8a5a3e', '#f0c8a8')]
CAR_COLS = [T3(c) for c in ('#b03a3a', '#3a5a9a', '#d0d0d8', '#2a2a30', '#d9a03a', '#4a7a5a')]
RAIN, RAIN_H, SPLASH = C('#6a7aa0'), C('#9aaad0'), C('#8a9ac0')
FLAKE, FLAKE2 = C('#ffffff'), C('#c8d2ea')
BUBBLE, BUBBLE_D = C('#f4f4f8'), C('#5a5a6a')
NAR_C, NAR_S, END_C, END_S = C('#f2eee8'), C('#14121c'), C('#ffd8c8'), C('#3a1a24')
CNT_C, CNT_S = C('#f0e6c8'), C('#101018')
BLACK = C('#000000')
TV_BG, TV_GROUND, TV_WHITE = C('#3a4a6a'), C('#5a5a64'), C('#ffffff')
TV_BARS = tuple(C(c) for c in ('#c8c8c8', '#c8c83a', '#3ac8c8', '#3ac83a', '#c83ac8', '#c83a3a', '#3a3ac8'))
TV_N1, TV_N2 = C('#d0d0d8'), C('#4a4a52')
CAR_GLASS, CAR_GLASS_N, TIRE = C('#9ab8d0'), C('#2a3448'), C('#141418')
HEAD_N, HEAD_D, BEAM_C, TAIL = C('#fff4c0'), C('#e8e8e8'), C('#d8c890'), C('#ff3a3a')
COIN_C, LENS, POLE_C, UMB_DARK = C('#f0d060'), C('#6a7a9a'), C('#8a8a94'), C('#2a2a34')
PLATE = C('#101018')
CAR_W, CAR_H = 64, 22

# ---------- font 5x7 ----------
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
# font kecil 3x5 untuk papan karton & layar TV
FONT3 = {
    'A': '010,101,111,101,101', 'C': '011,100,100,100,011', 'D': '110,101,101,101,110',
    'E': '111,100,110,100,111', 'F': '111,100,110,100,100', 'H': '101,101,111,101,101',
    'I': '111,010,010,010,111', 'L': '100,100,100,100,111', 'M': '101,111,111,101,101',
    'N': '110,101,101,101,101', 'O': '010,101,101,101,010', 'R': '110,101,110,101,101',
    'S': '011,100,010,001,110', 'T': '111,010,010,010,010', 'U': '101,101,101,101,111',
    'V': '101,101,101,101,010', 'W': '101,101,111,111,101', 'Y': '101,101,010,010,010',
    'G': '011,100,101,101,011', 'B': '110,101,110,101,110', 'K': '101,110,100,110,101',
    'P': '110,101,110,100,100', '?': '110,001,010,000,010', '!': '010,010,010,000,010',
    "'": '010,010,000,000,000', '.': '000,000,000,000,010', ' ': '000,000,000,000,000',
}
FONT3 = {k: v.split(',') for k, v in FONT3.items()}


def glyph(ch):
    return FONT.get(ch, FONT[' '])


def text_width(s, sc):
    return sum((len(glyph(ch)[0]) + 1) * sc for ch in s.upper()) - sc


def wrap2(s):
    s = s.upper()
    if text_width(s, 2) <= W - 8:
        return [s], 2
    words = s.split(' ')
    best = None
    for k in range(1, len(words)):
        pair = [' '.join(words[:k]), ' '.join(words[k:])]
        wd = max(text_width(x, 2) for x in pair)
        if best is None or wd < best[0]:
            best = (wd, pair)
    if best and best[0] <= W - 8:
        return best[1], 2
    return [s], 1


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


def make_style(coat, pants, hair, skin, **kw):
    """Gaya pejalan kaki: warna siang + versi malam yang lebih gelap."""
    st = dict(kw)
    for name, c in (('coat', coat), ('pants', pants), ('hair', hair), ('skin', skin)):
        st[name] = bytes(c)
        st[name + '_n'] = bytes(int(v * k) for v, k in zip(c, (0.5, 0.52, 0.66)))
    st['coat_d'] = bytes(int(v * 0.75) for v in c_or(coat))
    st['coat_d_n'] = bytes(int(v * k * 0.75) for v, k in zip(coat, (0.5, 0.52, 0.66)))
    if 'umb' in st:
        u = st['umb']
        st['umb'] = bytes(u)
        st['umb_n'] = bytes(int(v * k) for v, k in zip(u, (0.55, 0.58, 0.7)))
    return st


def c_or(c):
    return c


class Scene:
    """Seluruh animasi. update(dt) memajukan waktu, render() mengisi self.buf (RGB)."""

    def __init__(self):
        self.cache = {}
        lv = [[] for _ in range(16)]
        for y in range(H):
            for x in range(W):
                lv[BM[(y & 3) * 4 + (x & 3)]].append((y * W + x) * 3)
        self.bayer_idx = lv
        self.build_world()
        # pergantian waktu disiapkan di awal: 17 tahap dither untuk tiap pasangan latar
        self.trans = {}
        for (_, a), (_, b) in zip(BG_KEYS, BG_KEYS[1:]):
            if a != b and (a, b) not in self.trans:
                cur = bytearray(self.bgs[a])
                src = self.bgs[b]
                steps = [bytes(cur)]
                for lvl in range(16):
                    for j in lv[lvl]:
                        cur[j:j + 3] = src[j:j + 3]
                    steps.append(bytes(cur))
                self.trans[(a, b)] = steps
        self.buf = bytearray(self.bgs['day'])
        for k, s_ in enumerate(NARASI):           # siapkan teks di awal supaya tidak tersendat
            lines, sc = wrap2(s_)
            last = k == len(NARASI) - 1
            for line in lines:
                self.text_sprite(line, sc, END_C if last else NAR_C, END_S if last else NAR_S)
        self.reset()

    # ----- dunia statis (4 versi waktu: siang, senja, malam, musim dingin) -----
    def build_world(self):
        r = random.Random(77).random
        base = [None] * (W * H)
        emis = [None] * (W * H)
        snowy = bytearray(W * H)

        def S(x, y, c, e=None, snow=False):
            if 0 <= x < W and 0 <= y < H:
                i = y * W + x
                base[i] = c
                emis[i] = e
                snowy[i] = 1 if snow else 0

        def rect(x0, y0, x1, y1, c, e=None):
            for y in range(y0, y1):
                for x in range(x0, x1):
                    S(x, y, c, e)

        # gedung-gedung jauh
        for x in range(W):
            top = 10 + rint(5 * sin(x * 0.21) + 4 * sin(x * 0.07 + 2)) + (6 if (x // 9) % 3 == 1 else 0)
            for y in range(top, 30):
                lit = (x % 4 == 2 and y % 5 == 3 and hash2(x, y) < 0.35)
                S(x, y, T3('#5a6a8a') if not lit else T3('#8a9ab8'), T3('#d8b060') if lit else None)
        # kafe (tempat pertama bertemu)
        rect(4, 26, 92, SIDE_Y, T3('#cdb79a'))
        for x in range(4, 92):
            S(x, 26, T3('#8a7660'), snow=True)
            S(x, 27, T3('#a8927a'))
            S(x, 28, T3('#a8927a'))
        for wx in (14, 52):
            rect(wx, 34, wx + 22, 50, T3('#4a5a6a'))
            lit = wx == 52
            for y in range(36, 49):
                for x in range(wx + 2, wx + 20):
                    if x != wx + 11:
                        S(x, y, T3('#5a6e82'), T3('#e8b46a') if lit else T3('#2a3048'))
            for x in range(wx - 1, wx + 23):
                S(x, 50, T3('#a8927a'), snow=True)
        rect(28, 54, 68, 64, T3('#2f4a3a'))
        for x in range(28, 68):
            S(x, 53, T3('#24382c'), snow=True)
        rect(12, 66, 90, 72, T3('#ffffff'))
        for y in range(66, 74):
            for x in range(12, 90):
                if y < 72 or (x % 6) < 3:
                    stripe = ((x - 12) // 6) % 2 == 0
                    S(x, y, T3('#c0383a') if stripe else T3('#f2ece2'), snow=(y == 66))
        rect(14, 76, 68, 117, T3('#7a6a5a'))
        for y in range(78, 115):                  # jendela besar kafe
            for x in range(16, 66):
                d = hypot(x - 40, (y - 96) * 1.3)
                glow = T3('#f0b878') if bayer(x, y) < 1 - d / 34 else T3('#d08a52')
                S(x, y, T3('#5a6e80') if (x + y) % 17 else T3('#9ab0c4'), glow)
        for (px_, flip) in ((30, 1), (48, -1)):  # pasangan di dalam kafe (siluet, malam)
            for y in range(92, 113):
                for x in range(px_ - 3, px_ + 4):
                    inside = (y < 99 and hypot(x - px_, y - 95) <= 3.2) or (y >= 99 and abs(x - px_) <= 3 - (1 if y < 101 else 0))
                    if inside:
                        i = y * W + x
                        emis[i] = T3('#3a2418')
        for x in range(34, 46):
            S(x, 104, T3('#5a4030'), T3('#4a2c1c'))
        for x in range(14, 68):
            S(x, 117, T3('#8a7660'), snow=True)
        rect(72, 78, 88, SIDE_Y, T3('#6a4630'))
        for y in range(80, 98):
            for x in range(74, 86):
                S(x, y, T3('#5a6e80'), T3('#e8a860'))
        S(84, 104, T3('#e0c060'))
        rect(28, 55, 68, 63, T3('#2f4a3a'))
        word = 'CAFE'
        cx = 48 - text_width(word, 1) // 2
        for ch in word:
            g = glyph(ch)
            for ry, row in enumerate(g):
                for k, bit in enumerate(row):
                    if bit == '1':
                        S(cx + k, 56 + ry, T3('#f2e6c8'), T3('#ffe8b0'))
            cx += len(g[0]) + 1
        # dinding bata di antara kedua toko (tempat dia duduk)
        for y in range(26, SIDE_Y):
            for x in range(92, 128):
                c = T3('#6e4e48') if (y % 4 == 0 or (x + (y // 4) * 3) % 7 == 0) else T3('#84605a')
                S(x, y, c)
        for x in range(92, 128):
            S(x, 26, T3('#5a3e3a'), snow=True)
        # toko elektronik
        rect(128, 30, 220, SIDE_Y, T3('#4a5068'))
        for x in range(128, 220):
            S(x, 30, T3('#2e3448'), snow=True)
        for wx in (136, 178):
            rect(wx, 36, wx + 30, 50, T3('#2a3044'))
            for y in range(38, 49):
                for x in range(wx + 2, wx + 28):
                    S(x, y, T3('#3e4c64'), T3('#c8d0e8') if wx == 178 and x < wx + 14 else T3('#202436'))
        rect(138, 54, 210, 64, T3('#1e2232'))
        word = 'ELECTRONICS'
        cx = 174 - text_width(word, 1) // 2
        for ch in word:
            g = glyph(ch)
            for ry, row in enumerate(g):
                for k, bit in enumerate(row):
                    if bit == '1':
                        S(cx + k, 56 + ry, T3('#9ab0c8'), T3('#7fe0ff'))
            cx += len(g[0]) + 1
        rect(134, 70, 214, 117, T3('#1c2232'))
        for x in range(134, 214):
            S(x, 96, T3('#3a3a44'))
            S(x, 117, T3('#2e3448'), snow=True)
        for tx, ty, tw, th in TVS:
            rect(tx - 1, ty - 1, tx + tw + 1, ty + th + 1, T3('#101014'))
            rect(tx + tw // 2 - 2, ty + th + 1, tx + tw // 2 + 2, 96, T3('#26262c'))
        # tiang lampu jalan
        for y in range(LAMP_HY, SIDE_Y + 2):
            S(154, y, T3('#2c2e38'))
            S(155, y, T3('#454856'))
        for x in range(LAMP_HX + 3, 155):
            S(x, LAMP_HY - 3 + (1 if x > 146 else 0), T3('#2c2e38'))
        for x in range(LAMP_HX - 5, LAMP_HX + 6):
            S(x, LAMP_HY - 3, T3('#2c2e38'), snow=True)
            S(x, LAMP_HY - 2, T3('#3a3c48'))
        for x in range(LAMP_HX - 3, LAMP_HX + 4):
            S(x, LAMP_HY - 1, T3('#c8c0a0'), T3('#fff2c8'))
        # trotoar, trotoar tepi, jalan
        for y in range(SIDE_Y, H):
            for x in range(W):
                if y < CURB_Y:
                    yy = y - SIDE_Y
                    c = T3('#7c7c84') if (yy % 8 == 0 or (x + (yy // 8) * 6) % 16 == 0) else T3('#90909a')
                    S(x, y, c, snow=True)
                elif y < ROAD_Y:
                    S(x, y, T3('#b4b4bc') if y == CURB_Y else T3('#8a8a92'), snow=(y == CURB_Y))
                else:
                    c = T3('#34343e') if bayer(x, y) < 0.6 else T3('#3c3c46')
                    if y == 151 and x % 16 < 8:
                        c = T3('#c8b060')
                    S(x, y, c)

        def lamp_a(x, y):
            a = 0.0
            dy = y - LAMP_HY
            if dy > 0:
                hw = dy * 0.5 + 2
                ax = abs(x - LAMP_HX)
                if ax < hw:
                    a += 0.22 * (1 - dy / 120) * min(1.0, (1 - ax / hw) * 2.5)
            dp = ((x - LAMP_HX) / 38) ** 2 + ((y - 132) / 11) ** 2
            if dp < 1 and y >= SIDE_Y - 4:
                a += 0.42 * (1 - dp)
            dh = hypot(x - LAMP_HX, (y - LAMP_HY) * 1.3)
            if dh < 12:
                a += 0.5 * (1 - dh / 12)
            return a

        self.bgs = {}
        for mode in ('day', 'dusk', 'night', 'winter'):
            out = bytearray(W * H * 3)
            top, bot = SKY_MODES[mode]
            tint = TINT[mode]
            lk = LAMP_K[mode]
            for y in range(H):
                for x in range(W):
                    i = y * W + x
                    b = base[i]
                    if b is None:
                        u = clamp(y / 30)
                        c = [lerp(top[k], bot[k], u) for k in range(3)]
                        c = [min(255, floor(v / 10 + bayer(x, y)) * 10) for v in c]
                        if mode != 'day' and hash2(x, y) < 0.012 and y < 20:
                            c = [230, 230, 245]
                    else:
                        e = emis[i]
                        if e is not None and mode != 'day':
                            c = list(e)
                        else:
                            c = [b[k] * tint[k] for k in range(3)]
                            if mode == 'winter' and snowy[i]:
                                c = [SNOW_GROUND[k] * tint[k] * 1.25 for k in range(3)]
                            if lk > 0:
                                a = lamp_a(x, y) * lk
                                q = min(0.7, floor(a * 6 + bayer(x, y)) / 6)
                                if q > 0:
                                    c = [c[k] * (1 - q) + WARM[k] * q for k in range(3)]
                    out[i * 3:i * 3 + 3] = bytes(int(clamp(v, 0, 255)) for v in c)
            self.bgs[mode] = bytes(out)

        # papan karton
        pix = {}
        for y in range(117, 132):
            for x in range(114, 152):
                edge = x in (114, 151) or y in (117, 131)
                pix[(x, y)] = CARD_D if edge else (CARD if (x * 7 + y * 3) % 13 else CARD_D)
        for li, line in enumerate(PAPAN):
            w = len(line) * 4 - 1
            cx = 133 - w // 2
            for ch in line.upper():
                g = FONT3.get(ch, FONT3[' '])
                for ry, row in enumerate(g):
                    for k, bit in enumerate(row):
                        if bit == '1':
                            pix[(cx + k, 119 + li * 6 + ry)] = CARD_INK
                cx += 4
        self.sign_pix = pix
        self.sign_runs = to_runs(pix)
        self.sign_runs_n = to_runs({k: dim(v, 0.55) for k, v in pix.items()})
        # TV "LIVE" kecil
        self.tv_noise = [[(rnd.random() < 0.5) for _ in range(22 * 15)] for _ in range(4)]

    # ----- keadaan -----
    def reset(self):
        self.t = 0.0
        self.walkers = []
        self.cars = []
        self.next_walker = 0.5
        self.next_car = 2.0
        self.rain = [[rnd.random() * (W + 40), rnd.random() * H, 170 + rnd.random() * 70, SIDE_Y + rnd.random() * (H - SIDE_Y)] for _ in range(130)]
        self.flakes = [[rnd.random() * W, rnd.random() * H, 10 + rnd.random() * 12, rnd.random() * 6.28] for _ in range(100)]
        self.splashes = []
        self.coin = self.mk_scripted('coin')
        self.cop = self.mk_scripted('cop')
        self.cam = self.mk_scripted('cam')
        self.couple = self.mk_scripted('couple')

    def mk_scripted(self, kind):
        if kind == 'coin':
            return make_style(T3('#9a6a3a'), T3('#3a3a4a'), T3('#8a6a3a'), T3('#f0c8a8'))
        if kind == 'cop':
            return make_style(COP_COAT, T3('#1c2438'), T3('#2a1e18'), T3('#c98e6c'), cap=True)
        if kind == 'cam':
            return make_style(T3('#5a5a62'), T3('#2e3038'), T3('#1a1a1a'), T3('#e8bc9c'), camera=True)
        return (make_style(WOMAN_COAT, T3('#2a2a32'), WOMAN_HAIR, T3('#f0c8a8'), long_hair=True),
                make_style(PARTNER_COAT, T3('#25252c'), T3('#1a1a1a'), T3('#e2b294'), h=34))

    def lapse(self):
        t = self.t
        for a, b, _, _ in LAPSES:
            if a <= t < b:
                return True
        return False

    def busy(self):
        t = self.t
        return any(a - 8 <= t < b for a, b in BUSY)

    def day_count(self):
        t = self.t
        n = 1
        for a, b, v0, v1 in LAPSES:
            if t >= b:
                n = v1
            elif t >= a:
                return int(lerp(v0, v1, (t - a) / (b - a)))
        if t >= 36:
            n = 214 + int((t - 36) / 3)
        return n

    def raining(self):
        return T_RAIN0 <= self.t < T_RAIN1

    def snowing(self):
        return self.t >= T_SNOW

    def update(self, dt):
        self.t += dt
        t = self.t
        fast = 3.0 if self.lapse() else 1.0
        if t >= self.next_walker:
            if not self.busy():
                d = 1 if rnd.random() < 0.5 else -1
                umb = self.raining() or (self.snowing() and rnd.random() < 0.6)
                kw = {'umb': rnd.choice(UMB_COLS)} if umb else {}
                if rnd.random() < 0.3:
                    kw['long_hair'] = True
                st = make_style(rnd.choice(COATS), rnd.choice(PANTS_C), rnd.choice(HAIRS), rnd.choice(SKINS),
                                h=30 + int(rnd.random() * 5), **kw)
                self.walkers.append(dict(x=-12.0 if d > 0 else W + 12.0, d=d, sp=18 + rnd.random() * 10,
                                         ph=rnd.random() * 6.28, st=st))
            self.next_walker = t + (0.45 if fast > 1 else 2.2 + rnd.random() * 2.5)
        for w in self.walkers:
            w['x'] += w['d'] * w['sp'] * dt * fast
            w['ph'] += w['sp'] * 0.32 * dt * fast
        self.walkers = [w for w in self.walkers if -20 < w['x'] < W + 20]
        if t >= self.next_car:
            d = 1 if rnd.random() < 0.5 else -1
            self.cars.append(dict(x=-CAR_W if d > 0 else W + CAR_W, d=d, y=159 if d > 0 else 155,
                                  col=rnd.choice(CAR_COLS)))
            self.next_car = t + (0.8 if fast > 1 else 3 + rnd.random() * 3)
        for c in self.cars:
            c['x'] += c['d'] * 110 * dt * fast
        self.cars = [c for c in self.cars if -CAR_W - 10 < c['x'] < W + CAR_W + 10]
        if self.raining():
            for d in self.rain:
                d[1] += d[2] * dt
                d[0] -= d[2] * dt * 0.15
                if d[1] >= d[3]:
                    self.splashes.append([rint(d[0]), rint(d[3]), 0.0])
                    d[0] = rnd.random() * (W + 40)
                    d[1] = -rnd.random() * 20
                    d[3] = SIDE_Y + rnd.random() * (H - SIDE_Y)
        if self.snowing():
            for f in self.flakes:
                f[3] += dt * 1.5
                f[1] += f[2] * dt
                f[0] += sin(f[3]) * 8 * dt - 3 * dt
                if f[1] > H:
                    f[1] = -2
                    f[0] = rnd.random() * (W + 20)
        for s in self.splashes:
            s[2] += dt
        self.splashes = [s for s in self.splashes if s[2] < 0.15]

    # ----- alat gambar -----
    def put(self, x, y, c):
        x = floor(x + 0.5)
        y = floor(y + 0.5)
        if 0 <= x < W and 0 <= y < H:
            i = (y * W + x) * 3
            self.buf[i:i + 3] = c

    def line(self, x0, y0, x1, y1, c):
        n = max(abs(x1 - x0), abs(y1 - y0), 1)
        for i in range(n + 1):
            self.put(lerp(x0, x1, i / n), lerp(y0, y1, i / n), c)

    def text_sprite(self, s, sc, col, sh):
        key = (s, sc, col, sh)
        hit = self.cache.get(key)
        if hit:
            return hit
        pix = {}
        o = sc - 1 if sc > 1 else 1
        for c0, off in ((sh, o), (col, 0)):
            x = 0
            for ch in s:
                g = glyph(ch)
                for r, row in enumerate(g):
                    for k, bit in enumerate(row):
                        if bit == '1':
                            for yy in range(sc):
                                for xx in range(sc):
                                    pix[(x + k * sc + xx + off, r * sc + yy + off)] = c0
                x += (len(g[0]) + 1) * sc
        hit = (pix, to_runs(pix), text_width(s, sc))
        self.cache[key] = hit
        return hit

    def draw_text(self, s, x0, y0, sc, col, sh, a, center=True):
        if not s or a <= 0:
            return
        pix, runs, w = self.text_sprite(s.upper(), sc, col, sh)
        if center:
            x0 = rint(x0 - w / 2)
        if a >= 1:
            blit(self.buf, runs, x0, y0)
        else:
            for (x, y), c in pix.items():
                if hash2(x + x0, y + y0) < a:
                    self.put(x + x0, y + y0, c)

    def text3(self, s, x0, y0, c):
        x = x0
        for ch in s.upper():
            g = FONT3.get(ch, FONT3[' '])
            for ry, row in enumerate(g):
                for k, bit in enumerate(row):
                    if bit == '1':
                        self.put(x + k, y0 + ry, c)
            x += 4

    def car_sprite(self, col, night, d):
        """Mobil tampak samping 64x22, disimpan supaya tidak digambar ulang tiap frame."""
        key = ('car', col, night, d)
        hit = self.cache.get(key)
        if hit:
            return hit
        k = (0.45, 0.47, 0.6) if night else (1, 1, 1)
        body = bytes(int(v * kk) for v, kk in zip(col, k))
        dark = dim(body, 0.7)
        light = bytes(min(255, int(v * 1.18) + 12) for v in body)
        glass = CAR_GLASS_N if night else CAR_GLASS
        glass_hi = dim(glass, 0.8) if night else C('#c8dcec')
        pix = {}
        for y in range(1, 9):                      # kabin & kaca
            left = 22 - (y - 1) * 1.2
            right = 44 + (y - 1) * 1.6
            for x in range(int(left), int(right) + 1):
                c = light if y == 1 else body
                if 3 <= y <= 8 and left + 2 <= x <= right - 2 and not (32 <= x <= 34):
                    c = glass_hi if (x + y) % 9 == 0 else glass
                pix[(x, y)] = c
        for y in range(9, 18):                     # badan bawah
            x_a, x_b = (3, 60) if y == 9 else (1, 62)
            for x in range(x_a, x_b + 1):
                c = body
                if y == 9:
                    c = light
                elif y == 13 or x == 33:
                    c = dark
                elif y >= 16:
                    c = dark
                pix[(x, y)] = c
        for x in (60, 61, 62):
            for y in (10, 11):
                pix[(x, y)] = HEAD_N if night else HEAD_D
        for x in (1, 2):
            for y in (10, 11):
                pix[(x, y)] = TAIL
        for wx in (15, 50):                        # roda
            for dy in range(-7, 6):
                for dx in range(-7, 8):
                    dd = hypot(dx, dy)
                    x, y = wx + dx, 16 + dy
                    if y >= CAR_H:
                        continue
                    if dd <= 4.8:
                        pix[(x, y)] = C('#7a7a84') if dd <= 1.8 else TIRE
                    elif dd <= 6.4 and dy <= 0:
                        pix[(x, y)] = C('#0c0c10')
        if d < 0:
            pix = {(CAR_W - 1 - x, y): c for (x, y), c in pix.items()}
        hit = to_runs(pix)
        self.cache[key] = hit
        return hit

    # ----- pejalan kaki -----
    def draw_walker(self, x, fy, facing, ph, st, night, moving=True, arm_out=0, item=None):
        put = self.put
        sfx = '_n' if night else ''
        coat, coat_d, pants = st['coat' + sfx], st['coat_d' + sfx], st['pants' + sfx]
        hair, skin = st['hair' + sfx], st['skin' + sfx]
        h = st.get('h', 32)
        top = fy - h + 1
        x = rint(x)
        f = facing
        torso_h = 13
        leg_h = h - 6 - torso_h
        s = sin(ph) if moving else 0.0
        hip = top + 6 + torso_h
        for hx, sg in ((-2, 1), (0, -1)):
            sw = 3 * s * sg
            for k in range(leg_h):
                u = k / max(1, leg_h - 1)
                lx = rint(x + hx + sw * u)
                c = SHOE if k == leg_h - 1 else pants
                put(lx, hip + k, c)
                put(lx + 1, hip + k, c)
            put(rint(x + hx + sw) + (2 if f > 0 else -1), hip + leg_h - 1, SHOE)
        if st.get('long_hair'):
            for y in range(top + 2, top + 11):
                put(x - f * 2, y, hair)
                put(x - f * 3, y, hair)
        for y in range(top + 6, hip):
            for xx in range(x - 3, x + 4):
                put(xx, y, coat_d if xx == x - 3 * f else coat)
        if st.get('cap'):
            put(x + f, top + 9, bytes(COP_BADGE))
        for y in range(top, top + 6):
            for xx in range(x - 2, x + 3):
                if y < top + 2 or xx == x - 2 * f:
                    c = hair
                else:
                    c = skin
                put(xx, y, c)
        put(x + f * 1, top + 3, EYE)
        if st.get('cap'):
            cap = dim(bytes(COP_CAP), 0.6 if night else 1)
            for xx in range(x - 3, x + 4):
                put(xx, top, cap)
                put(xx, top + 1, cap)
            put(x + f * 4, top + 2, cap)
        # lengan depan
        sx, sy = x, top + 7
        if arm_out:
            hx, hy = x + f * (3 + arm_out), top + 10
        else:
            hx, hy = x - rint(3 * s), top + 16
        self.line(sx, sy, hx, hy - 1, coat_d)
        put(hx, hy, skin)
        if item == 'coin':
            put(hx + f, hy - 1, COIN_C)
        if item == 'light':
            put(hx + f, hy, LIGHT_C)
        if st.get('camera'):
            cb = CAM_BODY
            for yy in range(top + 4, top + 9):
                for xx in range(min(x + f * 2, x + f * 9), max(x + f * 2, x + f * 9) + 1):
                    put(xx, yy, cb)
            put(x + f * 10, top + 6, LENS)
            if int(self.t * 3) % 2 == 0:
                put(x + f * 3, top + 4, CAM_RED)
        if 'umb' in st:
            u = st['umb' + sfx]
            for k, wd in enumerate((5, 11, 15)):
                for xx in range(x - wd // 2, x + wd // 2 + 1):
                    put(xx, top - 6 + k, u)
            for y in range(top - 3, top + 9):
                put(x + f * 1, y, POLE_C)
        return hx, hy

    # ----- tokoh utama -----
    def man_pose(self):
        t = self.t
        if T_STAND0 <= t < T_STAND1:
            return 'stand', False
        if T_PHOTO0 <= t < T_PHOTO1:
            return 'photo', True
        if T_TALK0 + 0.5 <= t < T_TALK1:
            return 'raise', False
        if 30.0 <= t < 32.6:
            return 'raise', False
        if t >= T_STAND1:
            return 'photo', True
        return 'sit', False

    def draw_man(self, night):
        t = self.t
        put = self.put
        pose, down = self.man_pose()
        if pose == 'stand':
            self.draw_man_standing(night)
            return
        ox, oy = MX, MY
        shake = (1 if int(t * 10) % 2 else -1) if T_SHAKE0 <= t < T_SHAKE1 else 0
        bag, bag_l, bag_d = (BAG, BAG_L, BAG_D)
        # kantong tidur
        for y in range(12, 25):
            if y < 16:
                xs = range(4, 14)
            else:
                xs = range(0 if y > 16 else 1, 18 if y > 16 else 17)
            for x in xs:
                c = bag_l if y in (12, 16) else (bag_d if y > 21 or x in (0, 17) else bag)
                put(ox + x, oy + y, c)
        # badan
        for y in range(8, 16):
            for x in range(3, 15):
                if y >= 12 and 4 <= x <= 13:
                    continue
                put(ox + x, oy + y, COAT_D if x == 3 else COAT)
        for x in range(5, 13):
            put(ox + x, oy + 8, SCARF)
        # kepala
        hx = ox + shake
        hy = oy + (1 if down else 0)
        for x in range(6, 12):
            put(hx + x, hy, BEANIE)
        for y in (1, 2):
            for x in range(5, 13):
                put(hx + x, hy + y, BEANIE if y == 1 else BEANIE_D)
        for y in range(3, 8):
            for x in range(6, 12):
                put(hx + x, hy + y, SKIN)
            if y < 6:
                put(hx + 5, hy + y, HAIR)
                put(hx + 12, hy + y, HAIR)
        if down:
            for x in range(5, 13):
                put(hx + x, hy + 3, BEANIE_D)
            put(hx + 7, hy + 5, EYE)
            put(hx + 10, hy + 5, EYE)
        else:
            put(hx + 7, hy + 4, EYE)
            put(hx + 10, hy + 4, EYE)
        put(hx + 8, hy + 6, SKIN_D)
        put(hx + 9, hy + 6, SKIN_D)
        # lengan & foto
        if pose == 'sit':
            self.line(ox + 4, oy + 9, ox + 6, oy + 12, COAT_D)
            self.line(ox + 13, oy + 9, ox + 11, oy + 12, COAT_D)
            for x in (6, 7, 10, 11):
                put(ox + x, oy + 13, SKIN)
        elif pose == 'photo':
            self.line(ox + 4, oy + 9, ox + 6, oy + 12, COAT_D)
            self.line(ox + 13, oy + 9, ox + 11, oy + 12, COAT_D)
            self.photo(ox + 6, oy + 10)
            put(ox + 6, oy + 13, SKIN)
            put(ox + 11, oy + 13, SKIN)
        elif pose == 'raise':
            self.line(ox + 4, oy + 9, ox + 6, oy + 12, COAT_D)
            put(ox + 6, oy + 13, SKIN)
            put(ox + 7, oy + 13, SKIN)
            self.line(ox + 13, oy + 9, ox + 16, oy + 8, COAT_D)
            self.photo(ox + 17, oy + 4)
            put(ox + 17, oy + 9, SKIN)
        # salju menumpuk di musim dingin
        if t >= 36:
            n = int(min(40, (t - 36) * 4))
            for k in range(n):
                sx, sy = self.snow_spots[k % len(self.snow_spots)]
                put(ox + sx + (shake if sy < 3 else 0), oy + sy + (1 if (down and sy < 3) else 0), SNOWC)

    snow_spots = [(6, -1), (8, -1), (10, -1), (7, -1), (9, -1), (11, -1), (5, 0), (12, 0), (3, 7), (4, 7), (13, 7),
                  (14, 7), (5, 11), (8, 11), (11, 11), (6, 11), (12, 11), (1, 15), (3, 15), (15, 15), (16, 15),
                  (9, 11), (7, 11), (10, 11), (2, 15), (14, 15), (0, 16), (17, 16), (4, 11), (13, 11)]

    def photo(self, x, y):
        put = self.put
        for yy in range(4):
            for xx in range(5):
                put(x + xx, y + yy, PHOTO_B if xx in (0, 4) or yy in (0, 3) else PHOTO_P)
        put(x + 2, y + 1, SKIN)
        put(x + 1, y + 1, C('#5a3424'))
        put(x + 3, y + 1, C('#5a3424'))
        put(x + 2, y + 2, C('#b0303e'))

    def draw_man_standing(self, night):
        t = self.t
        put = self.put
        ox, top = MX + 1, 101
        for y in range(128, 133):               # kantong tidur tergeletak
            for x in range(-2, 20):
                put(MX + x, y, BAG_L if y == 128 else BAG)
        for y in range(top + 20, top + 32):
            for x in (4, 5, 6, 9, 10, 11):
                put(ox + x, y, SHOE if y >= top + 30 else PANTS)
        for y in range(top + 8, top + 20):
            for x in range(2, 14):
                put(ox + x, y, COAT_D if x == 2 else COAT)
        for x in range(4, 12):
            put(ox + x, top + 8, SCARF)
        for x in range(5, 11):
            put(ox + x, top, BEANIE)
        for y in (1, 2):
            for x in range(4, 12):
                put(ox + x, top + y, BEANIE if y == 1 else BEANIE_D)
        for y in range(3, 8):
            for x in range(5, 11):
                put(ox + x, top + y, SKIN)
        put(ox + 6, top + 4, EYE)
        put(ox + 9, top + 4, EYE)
        put(ox + 7, top + 6, SKIN_D)
        self.line(ox + 2, top + 9, ox + 1, top + 18, COAT_D)
        put(ox + 1, top + 19, SKIN)
        if T_ARM0 <= t < T_ARM1:
            p = ease_out(clamp((t - T_ARM0) / 0.5))
            hx, hy = rint(lerp(ox + 13, ox + 20, p)), rint(lerp(top + 18, top + 10, p))
        else:
            hx, hy = ox + 13, top + 19
        self.line(ox + 13, top + 9, hx, hy - 1, COAT_D)
        put(hx, hy, SKIN)
        self.photo(hx, hy - 4)
        if t >= 36:
            for k in range(int(min(12, (t - 36) * 2))):
                put(ox + 5 + (k % 6), top - 1, SNOWC)

    # ----- gambar satu frame -----
    def bg_now(self):
        t = self.t
        prev = BG_KEYS[0]
        for k in BG_KEYS[1:]:
            if t < k[0]:
                if prev[1] == k[1]:
                    return prev[1], None, 0
                return prev[1], k[1], (t - prev[0]) / (k[0] - prev[0])
            prev = k
        return prev[1], None, 0

    def render(self):
        t = self.t
        buf = self.buf
        a, b, p = self.bg_now()
        buf[:] = self.trans[(a, b)][int(p * 16)] if b else self.bgs[a]
        night = (b or a) in ('night', 'winter') or (a == 'dusk' and b == 'night' and p > 0.5)
        put = self.put

        # layar TV di toko
        live = T_LIVE0 <= t < T_LIVE1
        frame = int(t * 8) % 4
        for n_, (tx, ty, tw, th) in enumerate(TVS):
            if live:
                for y in range(th):
                    for x in range(tw):
                        put(tx + x, ty + y, TV_BG if y < th - 3 else TV_GROUND)
                cx, by = tx + tw // 2, ty + th - 3
                for x in range(-3, 4):
                    put(cx + x, by, BAG)
                    put(cx + x, by - 1, BAG)
                for x in range(-2, 3):
                    put(cx + x, by - 2, COAT)
                    put(cx + x, by - 3, COAT)
                put(cx, by - 4, SKIN)
                put(cx - 1, by - 5, BEANIE)
                put(cx, by - 5, BEANIE)
                if int(t * 2) % 2 == 0:
                    put(tx + 1, ty + 1, CAM_RED)
                    put(tx + 2, ty + 1, CAM_RED)
                if tw >= 20:
                    self.text3('LIVE', tx + 4, ty + 1, TV_WHITE)
            else:
                noise = self.tv_noise[(frame + n_) % 4]
                bars = TV_BARS
                for y in range(th):
                    for x in range(tw):
                        if (n_ + int(t * 0.3)) % 2 == 0:
                            c = bars[x * 7 // tw]
                            if y == (int(t * 20) % th):
                                c = TV_WHITE
                        else:
                            c = TV_N1 if noise[y * 22 + x] else TV_N2
                        put(tx + x, ty + y, c)

        # tokoh utama + papan karton
        self.draw_man(night)
        if t >= T_SIGN0:
            sp = ease_out(clamp((t - T_SIGN0) / (T_SIGN1 - T_SIGN0)))
            blit(buf, self.sign_runs_n if night else self.sign_runs, 0, rint((1 - sp) * 18))
            if t >= 36:
                for k in range(int(min(30, (t - 36) * 5))):
                    put(114 + (k * 7) % 38, 116, SNOWC)

        # senter polisi
        cop_x = self.scripted_x(T_COP_IN, -1, COP_STOP, T_COP_GO, 40)
        if cop_x is not None and night and T_COP_IN + 2 <= t < T_COP_GO and int(t * 30) % 17:
            hx, hy = rint(cop_x) - 5, WALK_Y - 21
            for dx in range(1, 34):
                for dy in range(-rint(dx * 0.35), rint(dx * 0.35) + 1):
                    x, y = hx - dx, hy + rint(dx * 0.25) + dy
                    if bayer(x & 255, y & 255) < 0.35 * (1 - dx / 34):
                        put(x, y, LIGHT_C)

        # pejalan kaki biasa
        for w in self.walkers:
            self.draw_walker(w['x'], WALK_Y, w['d'], w['ph'], w['st'], night)

        # pejalan yang menawarkan koin
        x = self.scripted_x(T_COIN_IN, -1, COIN_STOP, T_COIN_GO, 34)
        if x is not None:
            stopped = T_COIN_IN + (W + 10 - COIN_STOP) / 34 <= t < T_COIN_GO
            going = t >= T_COIN_GO
            self.draw_walker(x, WALK_Y, 1 if going else -1, t * 10, self.coin, night, moving=not stopped,
                             arm_out=6 if stopped else 0, item='coin' if stopped else None)
        # polisi
        if cop_x is not None:
            stopped = T_COP_IN + (W + 10 - COP_STOP) / 40 <= t < T_COP_GO
            going = t >= T_COP_GO
            hand = T_HAND0 <= t < T_HAND1
            self.draw_walker(cop_x, WALK_Y, 1 if going else -1, t * 11, self.cop, night, moving=not stopped,
                             arm_out=6 if (hand or (stopped and night)) else 0,
                             item='light' if (stopped and night and not hand) else None)
            if T_TALK0 <= t < T_TALK1:
                bx, by = cop_x - 6, WALK_Y - 42
                for y in range(7):
                    for x2 in range(13):
                        if (x2 in (0, 12)) and (y in (0, 6)):
                            continue
                        put(bx + x2, by + y, BUBBLE)
                put(bx + 9, by + 7, BUBBLE)
                for k in range(3):
                    if int(t * 3) % 4 > k:
                        put(bx + 3 + k * 3, by + 3, BUBBLE_D)
        # kru kamera berita
        x = self.scripted_x(T_CAM_IN, 1, CAM_STOP, T_CAM_GO, 40)
        if x is not None:
            stopped = T_CAM_IN + (CAM_STOP + 10) / 40 <= t < T_CAM_GO
            going = t >= T_CAM_GO
            self.draw_walker(x, WALK_Y, -1 if going else 1, t * 11, self.cam, night, moving=not stopped)
            for ft in FLASHES:
                if ft <= t < ft + 0.12:
                    fx, fy = rint(x) + 10, WALK_Y - 31 + 6
                    for dy in range(-6, 7):
                        for dx in range(-6, 7):
                            if hypot(dx, dy) < 6 and bayer((fx + dx) & 255, (fy + dy) & 255) < 1 - hypot(dx, dy) / 6:
                                put(fx + dx, fy + dy, TV_WHITE)
        # pasangan yang lewat
        if t >= T_COUPLE:
            wx = -24 + (t - T_COUPLE) * 24
            if wx < W + 30:
                woman, partner = self.couple
                ph = (t - T_COUPLE) * 7.5
                self.draw_walker(wx + 9, WALK_Y - 1, 1, ph + 1.6, partner, night)
                hx, hy = self.draw_walker(wx, WALK_Y, 1, ph, woman, night)
                self.line(hx, hy, hx + 5, hy, woman['skin_n' if night else 'skin'])
                ux = rint(wx + 4)
                top = WALK_Y - 38
                umb = UMB_DARK
                for k, wd in enumerate((7, 15, 21)):
                    for xx in range(ux - wd // 2, ux + wd // 2 + 1):
                        put(xx, top + k, umb)
                if t >= 36:
                    for xx in range(ux - 9, ux + 10, 2):
                        put(xx, top + 2, SNOWC)
                for y in range(top + 3, WALK_Y - 18):
                    put(ux, y, POLE_C)

        # mobil di jalan (lajur jauh digambar dulu)
        for c in sorted(self.cars, key=lambda c: c['y']):
            x0, y0 = rint(c['x']) - CAR_W // 2, c['y'] - CAR_H + 1
            blit(buf, self.car_sprite(c['col'], night, c['d']), x0, y0)
            if night:
                front = x0 + CAR_W if c['d'] > 0 else x0 - 1
                for k in range(1, 34):
                    for dy in range(-1, 2 + k // 8):
                        if bayer(k, y0 + 11 + dy) < 0.55 - k / 60:
                            put(front + c['d'] * (k - 1), y0 + 11 + dy, BEAM_C)

        # hujan / salju
        if self.raining():
            for d in self.rain:
                for k in range(4):
                    put(d[0] + k * 0.15, d[1] - k, RAIN_H if k == 0 else RAIN)
            for x, y, age in self.splashes:
                k = 1 if age < 0.07 else 2
                put(x - k, y - k, SPLASH)
                put(x + k, y - k, SPLASH)
        if self.snowing():
            for f in self.flakes:
                put(f[0], f[1], FLAKE if f[2] > 15 else FLAKE2)

        # hitungan hari
        label = '%s %d' % (TEKS_HARI, self.day_count())
        for y in range(144, 157):
            for x in range(3, 10 + text_width(label, 1) + (12 if self.lapse() else 0)):
                put(x, y, PLATE)
        self.draw_text(label, 6, 147, 1, CNT_C, CNT_S, 1, center=False)
        if self.lapse():
            for k in range(2):
                bx = 50 + k * 5
                for dy in range(-3, 4):
                    for dx in range(0, 4 - abs(dy)):
                        put(bx + dx - 50 + 12 + text_width(label, 1), 150 + dy, CNT_C)

        i = 0
        while i < len(NARASI) and t >= NARASI_T[i]:
            i += 1
        i -= 1
        if i >= 0:
            q = clamp((t - NARASI_T[i]) / 0.6)
            if q < 1 and i > 0:
                self.draw_narasi(i - 1, 1 - q)
            self.draw_narasi(i, q)

        if t < T_FADE:
            fa = t / T_FADE
            for lvl in range(int(fa * 16), 16):
                for j in self.bayer_idx[lvl]:
                    buf[j:j + 3] = BLACK

    def scripted_x(self, t_in, d, stop, t_go, sp):
        """Posisi tokoh berskrip: masuk dari tepi, berhenti di `stop`, lalu pergi ke arah datang."""
        t = self.t
        if t < t_in:
            return None
        start = W + 10 if d < 0 else -10
        arrive = t_in + abs(stop - start) / sp
        if t < arrive:
            return start + d * sp * (t - t_in)
        if t < t_go:
            return stop
        x = stop - d * sp * (t - t_go)
        return x if -20 < x < W + 20 else None

    def draw_narasi(self, i, a):
        lines, sc = wrap2(NARASI[i])
        last = i == len(NARASI) - 1
        col, sh = (END_C, END_S) if last else (NAR_C, NAR_S)
        for k, line in enumerate(lines):
            self.draw_text(line, W / 2, (4 + k * 16) if sc == 2 else 8, sc, col, sh, a)


# =====================================================================
#  Musik gitar akustik sedih (dibuat jadi file WAV, diputar lewat winsound)
# =====================================================================
BARS = [[45, 52, 57, 60, 64, 60], [41, 48, 53, 57, 60, 57], [48, 55, 60, 64, 67, 64], [43, 50, 55, 59, 62, 59],
        [45, 52, 57, 60, 64, 60], [41, 48, 53, 57, 60, 57], [40, 47, 52, 55, 59, 55], [45, 52, 57, 60, 64, 57]]
MEL = [[72, 0, 0, 71, 0, 69], [69, 0, 0, 0, 0, 0], [67, 0, 0, 72, 0, 71], [71, 0, 0, 0, 67, 0],
       [72, 0, 0, 74, 0, 76], [77, 0, 0, 76, 0, 74], [71, 0, 0, 72, 0, 74], [69, 0, 0, 0, 0, 0]]
MUSIC_PATH = os.path.join(tempfile.gettempdir(), 'sudut_jalan_musik_v1.wav')


def build_music(path):
    sr, step = 22050, 0.42
    total = int(len(BARS) * 6 * step * sr)
    mix = [0.0] * total
    rr = random.Random(9).random

    def pluck(m, start, vol, dur, damp):
        """Senar dipetik (Karplus-Strong) - bunyinya mirip gitar."""
        f = 440 * 2 ** ((m - 69) / 12)
        n = max(2, int(sr / f))
        ring = [rr() * 2 - 1 for _ in range(n)]
        i0 = int(start * sr)
        idx = 0
        for j in range(int(dur * sr)):
            a = ring[idx]
            nxt = idx + 1 if idx + 1 < n else 0
            ring[idx] = damp * 0.5 * (a + ring[nxt])
            mix[(i0 + j) % total] += a * vol
            idx = nxt

    for b in range(len(BARS)):
        for k in range(6):
            t = (b * 6 + k) * step + (0.012 * k if k else 0)
            pluck(BARS[b][k], t, 0.10 if k == 0 else 0.06, 1.8, 0.996)
            if MEL[b][k]:
                pluck(MEL[b][k], t, 0.09, 2.2, 0.997)
    d = int(0.33 * sr)
    out = mix[:]
    for i in range(total):
        out[i] = mix[i] + 0.25 * out[i - d]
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
        root.configure(bg='#08080c')
        root.resizable(False, False)
        self.scale = SKALA or max(2, min(6, (root.winfo_screenheight() - 170) // H,
                                         (root.winfo_screenwidth() - 60) // W))
        self.scene = Scene()
        self.small = tk.PhotoImage(width=W, height=H)
        self.big = tk.PhotoImage(width=W * self.scale, height=H * self.scale)
        self.view = tk.Label(root, image=self.big, bd=0, highlightthickness=0, cursor='hand2')
        self.view.pack()
        # self.hint = tk.Label(root, text=self.HINT.format('mati'), bg='#08080c', fg='#7a7a8a',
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
