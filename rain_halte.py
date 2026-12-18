#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
The last bus  -  adegan pixel sedih: menunggu di halte saat hujan malam.

Hanya memakai pustaka bawaan Python (tkinter), tidak perlu memasang apa pun.
Jalankan:   python halte_hujan.py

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
from math import sin, cos, pi, floor, hypot, sqrt, exp

# =====================================================================
#  PENGATURAN - ubah teksnya sesukamu (huruf A-Z, angka, dan . , ' ? ! : ♥)
# =====================================================================
NARASI = [                       # kalimat besar di atas layar, berurutan
    "YOU SAID YOU'D COME",
    '11:58 PM',
    'NO REPLY',
    'THE LAST BUS',
    "YOU WEREN'T ON IT",
    'MAYBE YOU NEVER MEANT IT',
    'I WAITED ANYWAY',
    'GOODBYE',
]
PESAN = ["I'M HERE ♥", 'ARE YOU COMING?', "OK. I'LL WAIT"]   # pesan yang dikirim
TEKS_DIBACA = 'READ 11:59'
KECEPATAN = 1.0                  # 0.5 = lebih lambat, 2 = lebih cepat
SKALA = 0                        # ukuran piksel di layar; 0 = otomatis
JUDUL_JENDELA = 'The last bus'

# ---------------------------------------------------------------------
W, H = 224, 160
HORIZON, CURB = 96, 122
WALK_Y = 142                     # garis kaki tokoh
FIG_TOP = WALK_Y - 21
FX0 = 136                        # posisi tokoh saat menunggu
LAMP_X, LAMP_Y = 168, 36
BUS_Y, BUS_STOP_X = 75, 118
WIND = -0.22                     # kemiringan hujan

# ---------- alur waktu (detik) ----------
T_FADE = 1.5
NARASI_T = [1.5, 7.0, 15.5, 20.0, 23.5, 30.0, 36.5, 46.8]
T_PHONE_UP, T_PHONE_DOWN = 5.0, 18.5
T_BUB = [6.0, 9.0, 17.0]
T_READ = 11.0
T_TYP0, T_TYP1 = 12.0, 15.0
T_CHAT_OUT = 19.0
T_BUS_IN, BUS_IN_DUR = 19.5, 3.0
T_DOOR0, T_DOOR1 = 23.0, 25.0
T_BUS_OUT, BUS_OUT_DUR = 25.5, 3.5
T_HEAD_DOWN = 28.5
T_CLOSE_UMB = 29.5
T_FLICK0, T_FLICK1 = 30.1, 30.5
T_TEAR = 31.0
T_ARM_OUT, T_DROP = 32.5, 33.5
T_TURN = 35.0
WALK_SPEED = 15.0
T_LAMP_DIE, T_LAMP_OFF = 45.0, 46.3
T_PETALS = 48.5
T_REPLAY = 50.0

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


# ---------- palet ----------
SKY = [C(c) for c in ('#07080f', '#0b0d17', '#10131f', '#151927', '#1a1f2f', '#202638', '#262d41')]
CLOUD1, CLOUD2 = C('#232a3d'), C('#2c344b')
FAR, NEAR = C('#141a29'), C('#0d111c')
FAR_WIN = C('#3b3526')
WIN_WARM, WIN_COOL = C('#d9b45a'), C('#8ea6c6')
ROAD1, ROAD2, LANE, ROAD_SHEEN = C('#1b1f2a'), C('#161922'), C('#57533f'), C('#262b39')
CURB_T, CURB_S = C('#4b5163'), C('#353a49')
SIDE, SIDE2, SIDE_J = C('#23262f'), C('#272b35'), C('#1a1c24')
PUDDLE = C('#121520')
WARM_L = (255, 214, 150)
POLE_D, POLE_L = C('#2b2f3a'), C('#474d5c')
BULB_ON, BULB_OFF = C('#fff2c8'), C('#3a3a40')
SIGN_BG, SIGN_FG = C('#2d6a8a'), C('#d8e4ec')
BENCH, BENCH_D = C('#4a3a2e'), C('#2f251d')
BEAM = C('#bfb283')
RAIN, RAIN_H = C('#4d5c7c'), C('#7586a8')
RAIN_LIT, RAIN_LIT_H = C('#b7a27a'), C('#f0dcac')
SPLASH, SPLASH_LIT = C('#7f90b3'), C('#e6cf9c')
RIPPLE = C('#7d8db0')
BLACK = C('#000000')

FIG = {k: C(v) for k, v in dict(h='#2a1f2d', s='#d9a88f', L='#f2d6c8', E='#1c1520', r='#a8394a',
                                  c='#4a5168', C='#363b4f', p='#262a3a', b='#15161e').items()}
UMB_U, UMB_V, UMB_D, UMB_K, UMB_POLE = C('#6b2633'), C('#8a3444'), C('#4a1922'), C('#b9b9c4'), C('#8d8d99')
PHONE, PHONE_D = C('#d6ecff'), C('#7fa6d6')
PETAL, CENTER, STEM = C('#ff9cc2'), C('#ffe26a'), C('#3f8a47')
TEAR = C('#a9d8ff')
NAR_C, NAR_S, END_C = C('#bcc6dd'), C('#0e1220'), C('#f1f4fb')
SENT_BG, SENT_TX, HEART_C = C('#2d3f66'), C('#dfe7ff'), C('#ff7aa2')
RECV_BG, DOTS, READ_C = C('#2a2f3d'), C('#9aa3b8'), C('#6d7894')

# per-kanal: menggelapkan & membirukan pantulan di genangan
DARK = [bytes(int(v * 0.45) for v in range(256)),
        bytes(int(v * 0.5) for v in range(256)),
        bytes(min(255, int(v * 0.62) + 10) for v in range(256))]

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


# ---------- sprite tokoh (menghadap kanan, 8 x 22) ----------
HEAD_UP = ['..hhhh..', '.hhhhhh.', '.hhhhhss', '.hhhhsEs', '.hhhhsss', '..hhss..']
HEAD_DOWN = ['..hhhh..', '.hhhhhh.', '.hhhhhhh', '.hhhhhss', '.hhhhsEs', '..hhsss.']
TORSO = ['..rrrr..', '.rccccc.', '.rcCccc.', '.rcCccc.', '..cCccc.',
         '..cCccc.', '..cCccc.', '..cCccc.', '.ccCcccc', '.CCccccC']
LEGS_STAND = ['..pppp..', '..pp.p..', '..p..p..', '..p..p..', '..p..p..', '..bb.bb.']
LEGS_A = ['..pppp..', '.pp..pp.', '.p....p.', 'pp.....p', 'p......p', 'bb....bb']
LEGS_B = ['..pppp..', '...ppp..', '...pp...', '...pp...', '...pp...', '...bbb..']
LEGS_WALK = [LEGS_A, LEGS_B, LEGS_A, LEGS_B]
CANOPY_W = [1, 7, 11, 15, 17, 19]
PETAL_OFF = [(0, -1), (1, 0), (0, 1), (1, -1), (1, 1)]


def to_runs(pix):
    """Ubah {(x, y): warna} menjadi daftar (y, x_awal, data_rgb) supaya cepat digambar."""
    rows = {}
    for (x, y), c in pix.items():
        rows.setdefault(y, []).append((x, c))
    runs = []
    for y, items in rows.items():
        items.sort(key=lambda t: t[0])
        start = prev = items[0][0]
        data = bytearray()
        prev -= 1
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


def build_bus(door_open):
    pix = {}
    BW = 92
    body, roof, dark = C('#3f6b6d'), C('#4f8183'), C('#28474a')
    stripe, frame = C('#c9952f'), C('#22383a')
    glass, glass2, pas = C('#d9c27b'), C('#c7ae66'), C('#2a2933')
    for y in range(38):
        for x in range(BW):
            if (y == 0 and (x < 2 or x > BW - 3)) or (y == 1 and (x < 1 or x > BW - 2)):
                continue
            c = roof if y < 4 else body
            if 30 <= y <= 32:
                c = stripe
            elif y >= 33:
                c = dark
            pix[(x, y)] = c
    for y in range(8, 25):                       # kaca depan + sopir
        for x in range(1, 17):
            pix[(x, y)] = glass2 if (x + y) % 7 == 0 else glass
    for y in range(13, 25):
        for x in range(8, 15):
            if (y < 18 and hypot(x - 11, y - 15) <= 2.2) or (y >= 19 and 8 <= x <= 14):
                pix[(x, y)] = pas
    for y in range(2, 7):                        # papan tujuan
        for x in range(2, 20):
            pix[(x, y)] = C('#141414')
    for x in range(4, 18):
        if x % 3 != 2:
            pix[(x, 4)] = C('#ffb347')
    for y in range(8, 38):                       # pintu
        for x in range(19, 30):
            if door_open:
                c = C('#e9d58e') if y < 34 else C('#b89c55')
            else:
                c = frame if x in (19, 24, 29) or y in (8, 37) else C('#9fb6aa')
            pix[(x, y)] = c
    for i, wx in enumerate(range(32, 88, 12)):  # jendela samping, hampir kosong
        for y in range(9, 22):
            for x in range(wx, min(wx + 10, BW - 2)):
                pix[(x, y)] = glass if y > 10 else glass2
        if i == 2:
            for y in range(12, 22):
                for x in range(wx + 2, wx + 9):
                    if (y < 17 and hypot(x - (wx + 5), y - 14) <= 2.2) or (y >= 18 and wx + 3 <= x <= wx + 8):
                        pix[(x, y)] = pas
    for wx in (17, 73):                          # roda
        for dy in range(-7, 7):
            for dx in range(-7, 8):
                d = hypot(dx, dy)
                if dy <= 0 and d <= 6.6:
                    pix[(wx + dx, 37 + dy)] = C('#141418')
        for dy in range(-6, 7):
            for dx in range(-6, 7):
                d = hypot(dx, dy)
                if d <= 5.3:
                    pix[(wx + dx, 38 + dy)] = C('#5a5a64') if d <= 2.1 else C('#1b1b22')
    for y in range(27, 30):
        pix[(0, y)] = pix[(1, y)] = C('#fff4c0')
    for y in range(26, 30):
        pix[(BW - 2, y)] = pix[(BW - 1, y)] = C('#ff4b4b')
    return to_runs(pix)


class Scene:
    """Seluruh animasi. update(dt) memajukan waktu, render() mengisi self.buf (RGB)."""

    def __init__(self):
        self.cache = {}
        self.build_world()
        self.buf = bytearray(self.bg_on)
        lv = [[] for _ in range(16)]
        for y in range(H):
            for x in range(W):
                lv[BM[(y & 3) * 4 + (x & 3)]].append((y * W + x) * 3)
        self.bayer_idx = lv
        self.reset()

    # ----- dunia statis -----
    def build_world(self):
        r = random.Random(1112).random
        px = [SIDE] * (W * H)

        def setp(x, y, c):
            if 0 <= x < W and 0 <= y < H:
                px[y * W + x] = c

        for y in range(H):
            for x in range(W):
                if y < HORIZON:
                    t = (y / HORIZON) * (len(SKY) - 1)
                    i = int(t)
                    c = SKY[min(len(SKY) - 1, i + (1 if t - i > bayer(x, y) else 0))]
                    if y < 72:
                        cv = sin(x * 0.045 + y * 0.11) + sin(x * 0.021 - y * 0.05 + 1.3) + 0.6 * sin(x * 0.09 + y * 0.2 + 2)
                        if cv > 1.9 and bayer(x, y) < 0.7:
                            c = CLOUD2
                        elif cv > 1.2 and bayer(x, y) < (cv - 1.2) * 1.4:
                            c = CLOUD1
                elif y < CURB:
                    c = ROAD2 if (y - HORIZON) / 26 * 0.6 > bayer(x, y) else ROAD1
                    if y == 109 and x % 16 < 8:
                        c = LANE
                elif y < CURB + 2:
                    c = CURB_T if y == CURB else CURB_S
                else:
                    yy = y - CURB - 2
                    c = SIDE2 if r() < 0.06 else SIDE
                    if yy % 12 == 0 or (x + (yy // 12) * 12) % 24 == 0:
                        c = SIDE_J
                px[y * W + x] = c
        for _ in range(30):
            y = HORIZON + 2 + int(r() * 24)
            x0 = int(r() * W)
            for x in range(x0, x0 + 3 + int(r() * 8)):
                if y != 109:
                    setp(x, y, ROAD_SHEEN)
        x = -4
        while x < W:                                   # gedung jauh
            w, top = 8 + int(r() * 14), HORIZON - 24 - int(r() * 34)
            for yy in range(top, HORIZON):
                for xx in range(x, x + w):
                    setp(xx, yy, FAR)
            if r() < 0.3:
                for yy in range(top - 6, top):
                    setp(x + w // 2, yy, FAR)
            for _ in range(int(r() * 3)):
                setp(x + 2 + int(r() * (w - 3)), top + 3 + int(r() * (HORIZON - top - 6)), FAR_WIN)
            x += w + int(r() * 3)
        self.windows = []
        x = -2
        while x < W:                                   # gedung dekat + jendela yang menyala
            w, top = 10 + int(r() * 12), HORIZON - 12 - int(r() * 30)
            for yy in range(top, HORIZON):
                for xx in range(x, x + w):
                    setp(xx, yy, NEAR)
            for wy in range(top + 3, HORIZON - 4, 5):
                for wx in range(x + 2, x + w - 2, 3):
                    if 0 <= wx < W and r() < 0.4:
                        self.windows.append((wx, wy, WIN_WARM if r() < 0.7 else WIN_COOL, 3 + r() * 62))
            x += w + 1 + int(r() * 4)
        self.puddles = []
        self.puddle_set = set()
        for cx, cy, rx, ry in ((146, 148, 15, 3), (62, 152, 12, 2), (196, 154, 13, 3), (100, 138, 8, 2), (20, 156, 10, 2)):
            rows = []
            for y in range(cy - ry, cy + ry + 1):
                dy = (y - cy) / (ry + 0.5)
                half = rx * sqrt(max(0.0, 1 - dy * dy))
                x0, x1 = max(0, rint(cx - half)), min(W - 1, rint(cx + half))
                rows.append((y, x0, x1))
                for xx in range(x0, x1 + 1):
                    setp(xx, y, PUDDLE)
                    self.puddle_set.add((xx, y))
            self.puddles.append(rows)
        self.bg_off = b''.join(px)
        out = bytearray(self.bg_off)                  # versi dengan lampu jalan menyala
        for y in range(H):
            for x in range(W):
                a = 0.0
                dy = y - LAMP_Y
                if dy > 0:
                    hw = dy * 0.45 + 3
                    ax = abs(x - LAMP_X)
                    if ax < hw:
                        a += 0.20 * (1 - dy / 150) * min(1.0, (1 - ax / hw) * 2.5)
                dp = ((x - LAMP_X) / 46) ** 2 + ((y - (WALK_Y + 2)) / 10) ** 2
                if dp < 1 and y >= CURB:
                    a += 0.40 * (1 - dp)
                dh = hypot(x - LAMP_X, (y - LAMP_Y + 1) * 1.2)
                if dh < 16:
                    a += 0.55 * (1 - dh / 16) ** 1.5
                if a <= 0:
                    continue
                q = min(0.65, floor(a * 7 + bayer(x, y)) / 7)
                if q > 0:
                    i = (y * W + x) * 3
                    for ch in range(3):
                        out[i + ch] = int(out[i + ch] * (1 - q) + WARM_L[ch] * q)
        self.bg_on = bytes(out)
        fg = {}                                        # tiang lampu, rambu halte, bangku
        for y in range(LAMP_Y - 2, WALK_Y + 1):
            fg[(186, y)] = POLE_D
            fg[(187, y)] = POLE_L
        for y in range(WALK_Y - 3, WALK_Y + 1):
            for x in range(184, 190):
                fg[(x, y)] = POLE_D
        for i in range(16):
            fg[(186 - i, LAMP_Y - 3 - rint(2 * sin(min(1.0, i / 10) * pi / 2)))] = POLE_D
        for x in range(163, 174):
            fg[(x, LAMP_Y - 4)] = POLE_D
            fg[(x, LAMP_Y - 3)] = POLE_D
        for x in range(164, 173):
            fg[(x, LAMP_Y - 2)] = POLE_L
        for y in range(92, WALK_Y + 1):
            fg[(52, y)] = POLE_L
        for y in range(84, 94):
            for x in range(46, 59):
                fg[(x, y)] = SIGN_BG
        for y in range(86, 91):
            for x in range(49, 56):
                if not (y == 87 and x in (50, 52, 54)):
                    fg[(x, y)] = SIGN_FG
        fg[(50, 91)] = fg[(54, 91)] = SIGN_FG
        for x in range(16, 41):
            fg[(x, 127)] = BENCH_D
            fg[(x, 129)] = BENCH_D
            fg[(x, 133)] = BENCH
        for x in (18, 38):
            for y in range(127, 139):
                fg[(x, y)] = BENCH_D
        self.fg_runs = to_runs(fg)
        self.bus_closed = build_bus(False)
        self.bus_open = build_bus(True)

    # ----- keadaan -----
    def reset(self):
        self.t = 0.0
        self.drops = [self.new_drop(rnd() * H) for _ in range(150)]
        self.drips, self.splashes, self.ripples, self.free_petals = [], [], [], []
        self.flower = None
        self.petals_left = len(PETAL_OFF)
        self.next_drip = 0.0
        self.next_petal = T_PETALS
        self.umb_cols = {}
        self.lamp_on = True

    @staticmethod
    def new_drop(y):
        land = CURB + 2 + rnd() * (H - CURB - 2) if rnd() < 0.75 else HORIZON + rnd() * 26
        return [rnd() * (W + 50) - 5, y, 170 + rnd() * 80, land, 3 + int(rnd() * 3)]

    def in_light(self, x, y):
        return self.lamp_on and y > LAMP_Y and abs(x - LAMP_X) <= (y - LAMP_Y) * 0.45 + 3

    def land(self, x, y):
        xi, yi = rint(x), rint(y)
        if (xi, yi) in self.puddle_set:
            self.ripples.append([xi, yi, 0.0, 0.5])
        else:
            self.splashes.append([xi, yi, 0.0])

    def update(self, dt):
        t0 = self.t
        self.t = t = t0 + dt
        if T_FLICK0 <= t < T_FLICK1:
            self.lamp_on = hash2(int(t * 20), 7) > 0.5
        elif T_LAMP_DIE <= t < T_LAMP_OFF:
            self.lamp_on = hash2(int(t * 14), 3) > 0.55
        else:
            self.lamp_on = t < T_LAMP_OFF

        umb = self.umb_cols
        for d in self.drops:
            y0 = d[1]
            d[1] += d[2] * dt
            d[0] += d[2] * dt * WIND
            if umb:
                xi = rint(d[0])
                ty = umb.get(xi)
                if ty is not None and d[1] >= ty and y0 < ty + 3:
                    self.splashes.append([xi, ty - 1, 0.0])
                    d[:] = self.new_drop(-rnd() * 20)
                    continue
            if d[1] >= d[3]:
                self.land(d[0], d[3])
                d[:] = self.new_drop(-rnd() * 20)

        if t < T_CLOSE_UMB and t >= self.next_drip:
            self.drips.append([FX0 + random.choice((-9, 9)), FIG_TOP - 4.0, 25.0, WALK_Y + 1 + rnd() * 5])
            self.next_drip = t + 0.15 + rnd() * 0.35
        for d in self.drips:
            d[2] += 300 * dt
            d[1] += d[2] * dt
        for d in [d for d in self.drips if d[1] >= d[3]]:
            self.land(d[0], d[3])
        self.drips = [d for d in self.drips if d[1] < d[3]]

        for s in self.splashes:
            s[2] += dt
        self.splashes = [s for s in self.splashes if s[2] < 0.18]
        for rp in self.ripples:
            rp[2] += dt
        self.ripples = [rp for rp in self.ripples if rp[2] < rp[3]]

        if t0 < T_DROP <= t and self.flower is None:      # bunga dilepas
            self.flower = dict(x=float(FX0 + 10), y=float(FIG_TOP + 13), vy=0.0, landed=False)
        f = self.flower
        if f and not f['landed']:
            f['vy'] += 160 * dt
            f['y'] += f['vy'] * dt
            f['x'] += 6 * dt
            if f['y'] >= 148:
                f['y'] = 148.0
                f['landed'] = True
                self.ripples.append([rint(f['x']), 148, 0.0, 1.3])
                self.ripples.append([rint(f['x']), 148, -0.35, 1.3])
        if f and f['landed'] and t >= self.next_petal and self.petals_left > 0:
            self.petals_left -= 1
            dx, dy = PETAL_OFF[self.petals_left]
            self.free_petals.append([f['x'] + dx, f['y'] + dy, 0.0])
            self.ripples.append([rint(f['x']) + dx, rint(f['y']) + dy, 0.0, 0.7])
            self.next_petal = t + 2.4
        for p in self.free_petals:
            p[0] += 2.5 * dt
            p[2] += dt
        self.free_petals = [p for p in self.free_petals if p[2] < 7]

    # ----- alat gambar -----
    def put(self, x, y, c):
        x = floor(x + 0.5)
        y = floor(y + 0.5)
        if 0 <= x < W and 0 <= y < H:
            i = (y * W + x) * 3
            self.buf[i:i + 3] = c

    def put_a(self, x, y, c, a):
        if a >= 1 or hash2(x, y) < a:
            self.put(x, y, c)

    def text_sprite(self, s, sc, col, sh):
        key = ('txt', s, sc, col, sh)
        hit = self.cache.get(key)
        if hit:
            return hit
        pix = {}
        o = sc - 1 if sc > 1 else 1
        passes = ((sh, o, None), (col, 0, HEART_C)) if sh else ((col, 0, HEART_C),)
        for c0, off, heart in passes:
            x = 0
            for ch in s:
                g = glyph(ch)
                c = heart if (ch == '♥' and heart) else c0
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

    def draw_text(self, s, x0, y0, sc, col, sh, a, center=False):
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

    def bubble(self, x0, y0, w, h, c, a):
        for y in range(h):
            for x in range(w):
                if (x in (0, w - 1)) and (y in (0, h - 1)):
                    continue
                self.put_a(x0 + x, y0 + y, c, a)

    def canopy(self, wf):
        key = ('can', round(wf * 20))
        hit = self.cache.get(key)
        if hit is None:
            hit = []
            for r, wd in enumerate(CANOPY_W):
                w = max(1, int(round(wd * wf)))
                if w % 2 == 0:
                    w += 1
                half = w // 2
                for dx in range(-half, half + 1):
                    if r == len(CANOPY_W) - 1 and half > 2 and (dx + half) % 3 == 1:
                        continue
                    if r == 0:
                        c = UMB_K
                    elif dx < -half * 0.45:
                        c = UMB_V
                    elif dx > half * 0.45 or dx % 4 == 0:
                        c = UMB_D
                    else:
                        c = UMB_U
                    hit.append((dx, r - 9, c))
            self.cache[key] = hit
        return hit

    def body(self, head_down, phone, frame, walking):
        key = ('body', head_down, phone, frame if walking else -1)
        hit = self.cache.get(key)
        if hit is None:
            rows = (HEAD_DOWN if head_down else HEAD_UP) + TORSO + (LEGS_WALK[frame] if walking else LEGS_STAND)
            hit = []
            for y, row in enumerate(rows):
                for x, ch in enumerate(row):
                    if ch != '.':
                        hit.append((x, y, FIG['L'] if (phone and ch == 's' and y < 6) else FIG[ch]))
            self.cache[key] = hit
        return hit

    # ----- tokoh -----
    def draw_figure(self):
        t = self.t
        self.umb_cols = {}
        if t >= T_TURN:
            wt = t - T_TURN - 0.5
            fx = FX0 - max(0.0, wt) * WALK_SPEED
            facing = -1
        else:
            wt, fx, facing = -1.0, FX0, 1
        if fx < -16:
            return
        fx = rint(fx)
        walking = wt > 0
        frame = int(wt * 6) % 4 if walking else 0
        top = FIG_TOP - (1 if walking and frame % 2 else 0)
        put = self.put
        if facing > 0:
            def P(x, y, c):
                put(fx + x, top + y, c)
        else:
            def P(x, y, c):
                put(fx + 7 - x, top + y, c)

        def line(x0, y0, x1, y1, c):
            n = max(abs(x1 - x0), abs(y1 - y0))
            for i in range(n + 1):
                P(rint(lerp(x0, x1, i / n)) if n else x0, rint(lerp(y0, y1, i / n)) if n else y0, c)

        phone = T_PHONE_UP <= t < T_PHONE_DOWN
        head_down = phone or t >= T_HEAD_DOWN
        skin, sleeve = FIG['s'], FIG['C']

        # payung (di belakang badan)
        if t < T_CLOSE_UMB + 0.5:
            wf = 1.0 if t < T_CLOSE_UMB else max(0.1, 1 - (t - T_CLOSE_UMB) / 0.5)
            cols = {}
            for dx, dy, c in self.canopy(wf):
                P(dx, dy, c)
                X = fx + dx if facing > 0 else fx + 7 - dx
                Y = top + dy
                if X not in cols or Y < cols[X]:
                    cols[X] = Y
            if wf >= 1:
                self.umb_cols = cols
            for y in range(-3, 11):
                P(0, y, UMB_POLE)
            P(0, 12, UMB_K)
            P(1, 10, sleeve)
            P(1, 11, sleeve)
            P(0, 11, skin)
        else:
            for x, y in ((0, 13), (-1, 14), (-1, 15), (-1, 16), (-2, 17), (-2, 18), (-2, 19), (-3, 20), (-3, 21)):
                P(x, y, UMB_U)
                if y < 20:
                    P(x + 1, y, UMB_D)
            P(1, 10, sleeve)
            P(1, 11, sleeve)
            P(1, 12, sleeve)
            P(0, 12, skin)

        for x, y, c in self.body(head_down, phone, frame, walking):
            P(x, y, c)

        # lengan depan, ponsel, bunga
        if phone:
            line(6, 8, 7, 9, sleeve)
            P(7, 10, skin)
            P(8, 9, PHONE)
            P(8, 10, PHONE_D)
            hx, hy = 7, 10
        elif T_ARM_OUT <= t < T_DROP:
            p = ease_out(clamp((t - T_ARM_OUT) / 0.6))
            hx, hy = rint(lerp(7, 9, p)), rint(lerp(13, 10, p))
            line(6, 8, hx, hy - 1, sleeve)
            P(hx, hy, skin)
        else:
            hx, hy = 7 + ((0, 1, 0, -1)[frame] if walking else 0), 13
            line(6, 8, hx, hy - 1, sleeve)
            P(hx, hy, skin)
        if self.flower is None:                      # bunga tergantung lesu di tangan
            P(hx, hy + 1, STEM)
            P(hx + 1, hy + 2, STEM)
            for dx, dy in ((0, 3), (2, 3), (0, 4), (1, 4), (2, 4)):
                P(hx + dx, hy + dy, PETAL)
            P(hx + 1, hy + 3, CENTER)

        if facing > 0 and T_TEAR <= t < T_TEAR + 1.4:
            P(6, 5 + int((t - T_TEAR) / 1.4 * 5), TEAR)

    def bus_x(self):
        t = self.t
        if t < T_BUS_IN:
            return None
        if t < T_BUS_IN + BUS_IN_DUR:
            return rint(lerp(W + 4, BUS_STOP_X, ease_out((t - T_BUS_IN) / BUS_IN_DUR)))
        if t < T_BUS_OUT:
            return BUS_STOP_X
        p = (t - T_BUS_OUT) / BUS_OUT_DUR
        return None if p >= 1 else rint(lerp(BUS_STOP_X, -96, p * p))

    # ----- gambar satu frame -----
    def render(self):
        t = self.t
        buf = self.buf
        buf[:] = self.bg_on if self.lamp_on else self.bg_off
        put = self.put

        for x, y, c, off in self.windows:          # jendela kota padam satu per satu
            if t < off:
                i = (y * W + x) * 3
                buf[i:i + 3] = c
                i += W * 3
                buf[i:i + 3] = c

        bx = self.bus_x()
        if bx is not None:
            for y in range(100, CURB):
                fy = 1 - abs(y - 112) / 11
                if fy <= 0:
                    continue
                for dx in range(1, 44):
                    x = bx - dx
                    if 0 <= x < W and bayer(x, y) < (1 - dx / 44) * 0.55 * fy:
                        i = (y * W + x) * 3
                        buf[i:i + 3] = BEAM
            blit(buf, self.bus_open if T_DOOR0 <= t < T_DOOR1 else self.bus_closed, bx, BUS_Y)

        blit(buf, self.fg_runs, 0, 0)
        for x in range(165, 172):
            put(x, LAMP_Y - 1, BULB_ON if self.lamp_on else BULB_OFF)

        self.draw_figure()

        for rows in self.puddles:                  # pantulan di genangan
            top = rows[0][0]
            for y, x0, x1 in rows:
                ys = top - 1 - (y - top) * 3
                off = rint(sin(t * 2.7 + y * 1.9) * 0.9)
                if x0 + off < 0 or x1 + off >= W:
                    off = 0
                n = (x1 - x0 + 1) * 3
                src = (ys * W + x0 + off) * 3
                dst = (y * W + x0) * 3
                for ch in range(3):
                    buf[dst + ch:dst + n:3] = buf[src + ch:src + n:3].translate(DARK[ch])

        f = self.flower
        if f:
            fx, fy = rint(f['x']), rint(f['y'])
            if not f['landed']:
                put(fx, fy - 2, STEM)
                put(fx, fy - 1, STEM)
                for dx, dy in PETAL_OFF + [(-1, 0)]:
                    put(fx + dx, fy + dy, PETAL)
            else:
                for k in range(1, 5):
                    put(fx - k, fy + (1 if k > 2 else 0), STEM)
                for dx, dy in PETAL_OFF[:self.petals_left]:
                    put(fx + dx, fy + dy, PETAL)
            put(fx, fy, CENTER)
        for p in self.free_petals:
            if hash2(int(p[0] * 3), 9) < 1 - p[2] / 7:
                put(p[0], p[1], PETAL)

        for rp in self.ripples:
            age, dur = rp[2], rp[3]
            if age < 0:
                continue
            pr = age / dur
            rr = 1 + pr * (5 if dur > 0.8 else 3)
            seed = rp[0] * 7 + rp[1]
            for k in range(14):
                if hash2(k, seed) < 1 - pr:
                    ang = k * pi / 7
                    put(rp[0] + cos(ang) * rr * 1.5, rp[1] + sin(ang) * rr * 0.45, RIPPLE)
        for x, y, age in self.splashes:
            c = SPLASH_LIT if self.in_light(x, y) else SPLASH
            k = 1 if age < 0.08 else 2
            put(x - k, y - k, c)
            put(x + k, y - k, c)

        lamp = self.lamp_on
        for d in self.drops:
            x, y, L = d[0], d[1], d[4]
            lit = lamp and y > LAMP_Y and abs(x - LAMP_X) <= (y - LAMP_Y) * 0.45 + 3
            c1, c2 = (RAIN_LIT_H, RAIN_LIT) if lit else (RAIN_H, RAIN)
            for k in range(L):
                put(x - WIND * k, y - k, c1 if k == 0 else c2)
        for d in self.drips:
            put(d[0], d[1], RAIN_LIT_H if lamp else RAIN_H)
            put(d[0], d[1] - 1, RAIN_LIT if lamp else RAIN)

        self.draw_chat()

        i = 0
        while i < len(NARASI) and t >= NARASI_T[i]:
            i += 1
        i -= 1
        if i >= 0:
            p = clamp((t - NARASI_T[i]) / 0.6)
            if p < 1 and i > 0:
                self.draw_narasi(i - 1, 1 - p)
            self.draw_narasi(i, p)

        if t < T_FADE:
            a = t / T_FADE
            for lvl in range(int(a * 16), 16):
                for j in self.bayer_idx[lvl]:
                    buf[j:j + 3] = BLACK

    def draw_narasi(self, i, a):
        s = NARASI[i]
        sc = 2 if text_width(s, 2) <= W - 8 else 1
        col = END_C if i == len(NARASI) - 1 else NAR_C
        self.draw_text(s, W / 2, 6 if sc == 2 else 9, sc, col, NAR_S, a, center=True)

    def draw_chat(self):
        t = self.t
        ga = 1 - clamp((t - T_CHAT_OUT) / 1.0)
        if ga <= 0 or t < T_BUB[0]:
            return
        right, left = 118, 8
        ys = [26, 39, 58]
        for i, (tb, txt) in enumerate(zip(T_BUB, PESAN)):
            p = clamp((t - tb) / 0.4)
            if p <= 0:
                continue
            a = min(p, ga)
            w = text_width(txt, 1) + 6
            y = ys[i] + rint((1 - ease_out(p)) * 3)
            self.bubble(right - w, y, w, 11, SENT_BG, a)
            self.draw_text(txt, right - w + 3, y + 2, 1, SENT_TX, None, a)
        if t >= T_READ:
            a = min(clamp((t - T_READ) / 0.5), ga)
            self.draw_text(TEKS_DIBACA, right - text_width(TEKS_DIBACA, 1) - 1, 51, 1, READ_C, None, a)
        if T_TYP0 <= t < T_TYP1:
            a = min(clamp((t - T_TYP0) / 0.3), clamp((T_TYP1 - t) / 0.3), ga)
            self.bubble(left, ys[2], 17, 9, RECV_BG, a)
            for k in range(3):
                dy = -1 if int(t * 4) % 3 == k else 0
                self.put_a(left + 4 + k * 4, ys[2] + 4 + dy, DOTS, a)


# =====================================================================
#  Musik piano sedih + suara hujan (dibuat jadi file WAV, diputar lewat winsound)
# =====================================================================
BARS = [[45, 52, 57, 60, 64, 60], [41, 48, 53, 57, 60, 57], [48, 55, 60, 64, 67, 64], [43, 50, 55, 59, 62, 59],
        [45, 52, 57, 60, 64, 60], [41, 48, 53, 57, 60, 57], [38, 45, 50, 53, 57, 53], [40, 47, 52, 56, 59, 56]]
MEL = [[76, 0, 0, 0, 72, 0], [74, 0, 0, 0, 69, 0], [72, 0, 0, 71, 0, 0], [67, 0, 0, 0, 0, 0],
       [76, 0, 0, 0, 77, 0], [76, 0, 0, 74, 0, 0], [72, 0, 0, 0, 74, 0], [71, 0, 0, 0, 0, 0]]
MUSIC_PATH = os.path.join(tempfile.gettempdir(), 'halte_hujan_musik_v1.wav')


def build_music(path):
    sr, step = 22050, 0.5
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
            mix[idx] += env * (j / 220 if j < 220 else 1.0) * (s1 + 0.15 * t1)
            s0, s1 = s1, c1 * s1 - s0
            t0, t1 = t1, c2 * t1 - t0
            env *= dec

    for b in range(len(BARS)):
        for k in range(6):
            t = (b * 6 + k) * step
            note(BARS[b][k], t, 0.11 if k == 0 else 0.07, 2.2)
            if MEL[b][k]:
                note(MEL[b][k], t, 0.10, 3.0)
    d = int(0.5 * sr)
    out = mix[:]
    for i in range(total):
        out[i] = mix[i] + 0.3 * out[i - d]
    rr = random.Random(5).random
    lp = 0.0
    for i in range(total):                       # desis hujan
        lp += ((rr() * 2 - 1) - lp) * 0.15
        out[i] += lp * 0.22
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
        root.configure(bg='#05060b')
        root.resizable(False, False)
        self.scale = SKALA or max(2, min(6, (root.winfo_screenheight() - 170) // H,
                                         (root.winfo_screenwidth() - 60) // W))
        self.scene = Scene()
        self.small = tk.PhotoImage(width=W, height=H)
        self.big = tk.PhotoImage(width=W * self.scale, height=H * self.scale)
        self.view = tk.Label(root, image=self.big, bd=0, highlightthickness=0, cursor='hand2')
        self.view.pack()
        # self.hint = tk.Label(root, text=self.HINT.format('mati'), bg='#05060b', fg='#5d6a8a',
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
