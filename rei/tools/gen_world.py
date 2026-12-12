#!/usr/bin/env python3
"""Generates environment props, the Dead City ground, UI sprites, glow/rain/fog textures and the app icon."""
import math
import os
import random
import numpy as np
from PIL import Image, ImageDraw
from pxl import Canvas, hexc, outline, tint, save, ROOT, SPR

OUT = (4, 5, 9, 255)
WORLD_W, WORLD_H = 1536, 960


def noisy(c, rnd, amount=5, mask_alpha=True):
    px = c.im.load()
    for y in range(c.h):
        for x in range(c.w):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            d = rnd.randint(-amount, amount)
            px[x, y] = (max(0, min(255, r + d)), max(0, min(255, g + d)), max(0, min(255, b + d + (1 if d > 0 else 0))), a)


def crack(c, rnd, x, y, n, col):
    for _ in range(n):
        nx = x + rnd.randint(-2, 2)
        ny = y + rnd.randint(0, 3)
        c.line(x, y, nx, ny, col)
        x, y = nx, ny


# ------------------------------------------------------------------ buildings
def building(w, h, seed, style):
    rnd = random.Random(seed)
    c = Canvas(w, h)
    walls = [hexc("#1d2233"), hexc("#232a3e"), hexc("#191d2c")]
    wall = walls[style % 3]
    wall_l = tuple(min(255, v + 14) for v in wall[:3]) + (255,)
    wall_d = tuple(max(0, v - 9) for v in wall[:3]) + (255,)
    tops = [rnd.randint(2, 26) for _ in range(w // 8 + 1)]
    for i in range(1, len(tops)):
        tops[i] = max(2, min(30, tops[i - 1] + rnd.randint(-9, 9)))
    colt = []
    for x in range(w):
        t = tops[x // 8]
        colt.append(t)
        c.rect(x, t, x, h - 1, wall)
        c.rect(x, t, x, t + 2, wall_l)  # roof edge highlight
    # courses of brick
    for y in range(8, h - 14, 6):
        for x in range(w):
            if y > colt[x] + 4 and rnd.random() < 0.55:
                c.px(x, y, wall_d)
    # cornice bands
    for yb in (h // 3, 2 * h // 3):
        for x in range(w):
            if yb > colt[x] + 6:
                c.px(x, yb, wall_l)
                c.px(x, yb + 1, wall_d)
    # windows
    cols = w // 32
    gx0 = (w - cols * 32) // 2 + 9
    for ci in range(cols):
        wx = gx0 + ci * 32
        for wy in range(34, h - 54, 40):
            if wy < colt[min(w - 1, wx)] + 8 or wy < colt[min(w - 1, wx + 13)] + 8:
                continue
            c.rect(wx - 1, wy - 1, wx + 14, wy + 22, hexc("#2d3550"))
            kind = rnd.random()
            inner = hexc("#05060b")
            c.rect(wx, wy, wx + 13, wy + 21, inner)
            if kind < 0.2:
                c.rect(wx + 2, wy + 3, wx + 11, wy + 18, hexc("#3a1220"))
                c.rect(wx + 4, wy + 6, wx + 9, wy + 14, hexc("#5a1c2c"))
            elif kind < 0.5:
                crack(c, rnd, wx + rnd.randint(2, 10), wy + 1, 9, hexc("#46557a"))
                c.line(wx, wy + rnd.randint(4, 17), wx + 13, wy + rnd.randint(4, 17), hexc("#2c3452"))
            elif kind < 0.62:
                c.rect(wx, wy, wx + 13, wy + 8, hexc("#0c0f19"))
            c.rect(wx - 2, wy + 22, wx + 15, wy + 23, wall_l)
            c.line(wx + 6, wy, wx + 6, wy + 21, hexc("#2d3550"))
    # door + base
    c.rect(0, h - 14, w, h - 1, hexc("#0e111a"))
    dx = w // 2 - 12
    c.rect(dx - 2, h - 46, dx + 25, h - 1, hexc("#2d3550"))
    c.rect(dx, h - 44, dx + 23, h - 1, hexc("#04050a"))
    c.rect(dx + 11, h - 44, dx + 12, h - 1, hexc("#171b29"))
    # drainpipe
    px_ = rnd.randint(10, w - 10)
    for y in range(colt[px_] + 4, h - 14):
        c.px(px_, y, hexc("#313a55"))
        c.px(px_ + 1, y, hexc("#141827"))
    # right-hand shade (depth)
    for x in range(w - 7, w):
        for y in range(colt[x], h):
            r, g, b, a = c.im.getpixel((x, y))
            c.im.putpixel((x, y), (int(r * 0.7), int(g * 0.7), int(b * 0.75), a))
    # big structural cracks and scorch
    for _ in range(3):
        crack(c, rnd, rnd.randint(6, w - 6), rnd.randint(colt[w // 2] + 8, h // 2), rnd.randint(10, 26), hexc("#090b13"))
    # rubble at the base
    for _ in range(26):
        rx = rnd.randint(0, w - 6)
        ry = h - rnd.randint(2, 11)
        s = rnd.randint(2, 5)
        c.rect(rx, ry, rx + s, ry + s // 2, rnd.choice([hexc("#2b3248"), hexc("#171b29"), hexc("#3a4260")]))
    noisy(c, rnd, 4)
    outline(c.im, OUT)
    return c.im


# ------------------------------------------------------------------ other props
def dead_tree(seed):
    rnd = random.Random(seed)
    c = Canvas(80, 112)
    dark = hexc("#0b0d15")
    light = hexc("#252d44")

    def branch(x, y, ang, ln, wd, depth):
        if depth == 0 or ln < 4:
            return
        x2 = x + math.cos(ang) * ln
        y2 = y - math.sin(ang) * ln
        c.line(x, y, x2, y2, dark, max(1, wd))
        if wd >= 2:
            c.line(x - 1, y, x2 - 1, y2, light, 1)
        n = 2 if rnd.random() < 0.8 else 3
        for _ in range(n):
            branch(x2, y2, ang + rnd.uniform(-0.8, 0.8), ln * rnd.uniform(0.62, 0.8), wd - 1, depth - 1)

    c.rect(35, 80, 43, 111, dark)
    c.rect(35, 80, 36, 111, light)
    c.poly([(30, 111), (35, 98), (43, 98), (50, 111)], dark)
    branch(39, 82, math.pi / 2, 24, 4, 5)
    branch(39, 92, math.pi / 2 + 0.9, 16, 3, 4)
    branch(39, 90, math.pi / 2 - 0.9, 16, 3, 4)
    outline(c.im, OUT)
    return c.im


def lamp():
    c = Canvas(28, 68)
    pole = hexc("#343d58")
    pole_l = hexc("#5b678a")
    c.rect(11, 18, 14, 66, pole)
    c.rect(11, 18, 11, 66, pole_l)
    c.rect(7, 60, 18, 67, hexc("#232a3f"))
    c.rect(7, 60, 18, 60, pole_l)
    c.line(12, 20, 22, 12, pole, 3)
    c.rect(18, 12, 26, 18, hexc("#232a3f"))
    c.rect(19, 15, 25, 17, hexc("#6b1c30"))
    c.px(22, 18, hexc("#ff4a63"))
    c.px(20, 18, hexc("#2c0a14"))
    outline(c.im, OUT)
    return c.im


def rubble(seed, w=48, h=24):
    rnd = random.Random(seed)
    c = Canvas(w, h)
    for _ in range(14):
        cx = rnd.randint(6, w - 6)
        cy = rnd.randint(8, h - 3)
        r = rnd.randint(3, 7)
        col = rnd.choice([hexc("#262c40"), hexc("#1a1e2e"), hexc("#343c58"), hexc("#2c1a26")])
        pts = [(cx + math.cos(a) * r * rnd.uniform(0.6, 1.1), cy + math.sin(a) * r * 0.55 * rnd.uniform(0.6, 1.1))
               for a in [i * math.pi / 3 for i in range(6)]]
        c.poly(pts, col)
        c.px(int(cx - r // 2), int(cy - 2), hexc("#4a5578"))
    for _ in range(40):
        c.px(rnd.randint(2, w - 3), rnd.randint(h - 8, h - 2), hexc("#1d2233"))
    outline(c.im, OUT)
    return c.im


def car():
    c = Canvas(72, 40)
    c.rect(2, 16, 68, 32, hexc("#3a1c28"))
    c.rect(2, 16, 68, 18, hexc("#55283a"))
    c.poly([(16, 16), (22, 5), (50, 5), (58, 16)], hexc("#2f1621"))
    c.poly([(20, 15), (25, 8), (35, 8), (35, 15)], hexc("#06070c"))
    c.poly([(38, 15), (38, 8), (48, 8), (54, 15)], hexc("#06070c"))
    c.line(27, 9, 32, 14, hexc("#3a456a"))
    c.line(42, 9, 40, 14, hexc("#3a456a"))
    c.rect(2, 26, 68, 29, hexc("#1a0d14"))
    for wx in (12, 52):
        c.ellipse(wx - 1, 26, wx + 11, 38, hexc("#07080d"))
        c.ellipse(wx + 2, 29, wx + 8, 35, hexc("#3a4260"))
    c.rect(2, 20, 5, 24, hexc("#7a2336"))
    c.rect(64, 20, 68, 24, hexc("#1a0d14"))
    for _ in range(14):
        c.px(random.randint(6, 62), random.randint(18, 28), hexc("#6a3a1c"))
    outline(c.im, OUT)
    return c.im


def crate():
    c = Canvas(22, 24)
    c.rect(1, 3, 20, 22, hexc("#3b2c33"))
    for y in (3, 9, 15, 21):
        c.rect(1, y, 20, y + 1, hexc("#241a20"))
    c.rect(1, 3, 2, 22, hexc("#241a20"))
    c.rect(19, 3, 20, 22, hexc("#241a20"))
    c.line(2, 4, 19, 21, hexc("#241a20"))
    c.rect(1, 3, 20, 3, hexc("#5a4650"))
    outline(c.im, OUT)
    return c.im


def barrel():
    c = Canvas(18, 26)
    c.ellipse(1, 2, 16, 24, hexc("#2c2430"))
    c.rect(1, 8, 16, 18, hexc("#2c2430"))
    for y in (7, 13, 19):
        c.rect(1, y, 16, y + 1, hexc("#171a28"))
    c.rect(3, 4, 5, 22, hexc("#4a4058"))
    c.ellipse(2, 1, 15, 7, hexc("#171a28"))
    c.ellipse(4, 2, 13, 6, hexc("#5a1c2c"))
    outline(c.im, OUT)
    return c.im


def fence():
    c = Canvas(56, 28)
    for x in range(2, 56, 8):
        c.rect(x, 6, x + 1, 26, hexc("#1d2234"))
        c.poly([(x - 1, 7), (x + 2, 7), (x, 2)], hexc("#3a4466"))
    c.rect(0, 12, 55, 13, hexc("#2c3450"))
    c.rect(0, 21, 55, 22, hexc("#2c3450"))
    c.rect(18, 8, 21, 26, hexc("#06070c"))  # missing bars
    c.line(36, 22, 44, 27, hexc("#2c3450"), 2)
    outline(c.im, OUT)
    return c.im


def gravestone(seed):
    rnd = random.Random(seed)
    c = Canvas(26, 46)
    c.rect(4, 14, 21, 44, hexc("#2d3550"))
    c.ellipse(4, 4, 21, 26, hexc("#2d3550"))
    c.rect(4, 14, 6, 44, hexc("#434e75"))
    c.rect(19, 14, 21, 44, hexc("#1a1f33"))
    c.rect(12, 12, 13, 28, hexc("#14182a"))
    c.rect(8, 17, 17, 18, hexc("#14182a"))
    crack(c, rnd, 15, 24, 10, hexc("#0b0d16"))
    c.rect(1, 42, 24, 45, hexc("#1a1f33"))
    outline(c.im, OUT)
    return c.im


def gate():
    rnd = random.Random(5)
    w, h = 104, 128
    c = Canvas(w, h)
    stone = hexc("#2a3048")
    stone_l = hexc("#454f74")
    stone_d = hexc("#161a2a")
    # pillars
    c.rect(4, 28, 26, h - 1, stone)
    c.rect(w - 27, 28, w - 5, h - 1, stone)
    c.rect(4, 28, 8, h - 1, stone_l)
    c.rect(w - 27, 28, w - 23, h - 1, stone_l)
    c.rect(22, 28, 26, h - 1, stone_d)
    c.rect(w - 9, 28, w - 5, h - 1, stone_d)
    # pointed arch
    c.poly([(4, 40), (w // 2, 0), (w - 5, 40), (w - 5, 62), (w // 2, 24), (4, 62)], stone)
    c.line(4, 40, w // 2, 0, stone_l, 2)
    # inner portal glow
    for y in range(26, h - 1):
        t = (y - 26) / (h - 27)
        for x in range(26, w - 27):
            hw = (w - 53) / 2
            cx = (w - 1) / 2
            top_edge = 24 + abs(x - cx) * 0.9 if y < 62 else 0
            if y < top_edge:
                continue
            k = 1 - abs(x - cx) / hw
            r = int(10 + 30 * k * t)
            g = int(14 + 70 * k * t)
            b = int(40 + 130 * k * t)
            c.px(x, y, (r, g, b, 255))
    # vertical bars
    for x in range(30, w - 27, 10):
        c.rect(x, 30, x, h - 1, hexc("#0b0e18"))
    # carvings / spikes
    for x in (6, 20, w - 24, w - 10):
        c.poly([(x - 2, 28), (x + 2, 28), (x, 20)], stone_l)
    for _ in range(40):
        crack(c, rnd, rnd.randint(5, w - 5), rnd.randint(30, h - 10), 3, stone_d)
    noisy(c, rnd, 3)
    outline(c.im, OUT)
    return c.im


def shard():
    c = Canvas(14, 16)
    c.poly([(7, 1), (11, 7), (7, 14), (3, 7)], hexc("#5fe9ff"))
    c.poly([(7, 1), (11, 7), (7, 8)], hexc("#c8fbff"))
    c.poly([(7, 8), (3, 7), (7, 14)], hexc("#2c9ab8"))
    c.px(7, 3, (255, 255, 255, 255))
    outline(c.im, OUT)
    return c.im


def glow(size=128):
    im = Image.new("RGBA", (size, size), (255, 255, 255, 0))
    p = im.load()
    c = (size - 1) / 2
    for y in range(size):
        for x in range(size):
            d = math.hypot(x - c, y - c) / c
            a = max(0.0, 1.0 - d)
            a = a * a * 255
            p[x, y] = (255, 255, 255, int(a))
    return im


def rain_streak():
    c = Canvas(2, 8)
    for y in range(8):
        c.px(0, y, (150, 175, 225, int(40 + 25 * y)))
    return c.im


def fog_tex(size=128, seed=3):
    rng = np.random.default_rng(seed)
    acc = np.zeros((size, size), np.float32)
    for octave, amp in ((4, 1.0), (8, 0.55), (16, 0.3)):
        small = rng.random((octave, octave)).astype(np.float32)
        big = np.kron(small, np.ones((size // octave, size // octave), np.float32))
        # wrap-around box blur for tileability
        k = size // octave
        for _ in range(2):
            for ax in (0, 1):
                acc_b = np.zeros_like(big)
                for s in range(-k // 2, k // 2 + 1):
                    acc_b += np.roll(big, s, axis=ax)
                big = acc_b / (k + 1)
        acc += big * amp
    acc = (acc - acc.min()) / (acc.max() - acc.min())
    arr = np.zeros((size, size, 4), np.uint8)
    arr[..., 0:3] = 255
    arr[..., 3] = (np.clip((acc - 0.25) * 1.6, 0, 1) * 255).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


# ------------------------------------------------------------------ ground
def ground():
    rng = np.random.default_rng(11)
    rnd = random.Random(11)
    W, H = WORLD_W, WORLD_H
    arr = np.zeros((H, W, 3), np.float32)

    def fill(y0, y1, col):
        arr[y0:y1, :, :] = np.array(col, np.float32)

    fill(0, 330, (22, 25, 36))
    fill(330, 376, (30, 35, 50))
    fill(376, 640, (17, 20, 29))
    fill(640, 684, (30, 35, 50))
    fill(684, H, (23, 22, 27))
    coarse = rng.normal(0, 1, (H // 6, W // 6)).astype(np.float32)
    arr += np.kron(coarse, np.ones((6, 6), np.float32))[:H, :W, None] * 3.0
    arr += rng.normal(0, 2.2, (H, W, 1)).astype(np.float32)
    # dirt warmth on the south wasteland
    arr[684:, :, 0] += 3
    arr = np.clip(arr, 0, 255).astype(np.uint8)
    im = Image.fromarray(arr, "RGB").convert("RGBA")
    d = ImageDraw.Draw(im)

    # cobbles in the north strip / alley
    for y in range(0, 330, 10):
        off = (y // 10 % 2) * 6
        for x in range(-off, W, 12):
            d.line([(x, y), (x + 11, y)], fill=(14, 16, 24, 255))
            d.line([(x, y), (x, y + 9)], fill=(14, 16, 24, 255))
    # alley path (lighter flagstones) through the gap at x 718..842
    for y in range(0, 336, 14):
        for x in range(724, 836, 22):
            sh = rnd.randint(-4, 6)
            d.rectangle([x, y, x + 20, y + 12], fill=(32 + sh, 37 + sh, 52 + sh, 255), outline=(12, 14, 22, 255))
    # sidewalk tiles
    for (y0, y1) in ((330, 376), (640, 684)):
        for x in range(0, W, 24):
            d.line([(x, y0), (x, y1)], fill=(20, 24, 36, 255))
        for y in range(y0, y1, 23):
            d.line([(0, y), (W, y)], fill=(20, 24, 36, 255))
        d.line([(0, y0), (W, y0)], fill=(44, 52, 74, 255))
        d.line([(0, y1 - 1), (W, y1 - 1)], fill=(10, 12, 18, 255))
    # kerbs
    d.line([(0, 376), (W, 376)], fill=(46, 54, 78, 255), width=2)
    d.line([(0, 639), (W, 639)], fill=(46, 54, 78, 255), width=2)
    # lane markings
    for x in range(20, W, 70):
        d.rectangle([x, 506, x + 34, 509], fill=(48, 56, 78, 255))
    # drains
    for x in (300, 900, 1300):
        d.rectangle([x, 624, x + 18, 632], fill=(5, 6, 10, 255))
        for k in range(4):
            d.line([(x + 3 + k * 4, 624), (x + 3 + k * 4, 632)], fill=(34, 40, 58, 255))
    # cracks
    for _ in range(90):
        x = rnd.randint(0, W)
        y = rnd.randint(0, H)
        pts = [(x, y)]
        for _ in range(rnd.randint(6, 18)):
            x += rnd.randint(-5, 5)
            y += rnd.randint(-3, 5)
            pts.append((x, y))
        d.line(pts, fill=(6, 7, 11, 255))
    # puddles
    for _ in range(26):
        x = rnd.randint(30, W - 30)
        y = rnd.randint(384, 900)
        rx = rnd.randint(12, 34)
        ry = rnd.randint(4, 10)
        d.ellipse([x - rx, y - ry, x + rx, y + ry], fill=(22, 32, 52, 255))
        d.ellipse([x - rx + 3, y - ry + 1, x + rx - 5, y + ry - 3], fill=(30, 44, 72, 255))
        d.line([(x - rx // 2, y - ry // 2), (x, y - ry // 2)], fill=(70, 96, 140, 255))
    # old stains
    for _ in range(14):
        x = rnd.randint(40, W - 40)
        y = rnd.randint(390, 880)
        d.ellipse([x - 12, y - 5, x + 12, y + 5], fill=(40, 14, 24, 255))
        d.ellipse([x - 6, y - 3, x + 4, y + 2], fill=(56, 18, 32, 255))
    # debris & ash
    for _ in range(2200):
        x = rnd.randint(0, W - 1)
        y = rnd.randint(0, H - 1)
        v = rnd.randint(40, 70)
        d.point((x, y), fill=(v, v + 4, v + 14, 255))
    # dead grass tufts on the wasteland
    for _ in range(220):
        x = rnd.randint(0, W)
        y = rnd.randint(692, H - 4)
        col = rnd.choice([(40, 38, 46, 255), (30, 28, 36, 255), (56, 26, 38, 255)])
        d.line([(x, y), (x - 1, y - 3)], fill=col)
        d.line([(x, y), (x + 2, y - 4)], fill=col)
    # hidden courtyard: darker, rune circle
    d.ellipse([722, 90, 838, 190], outline=(40, 52, 84, 255), width=2)
    d.ellipse([732, 100, 828, 180], outline=(28, 36, 60, 255))
    for a in range(0, 360, 45):
        x = 780 + math.cos(math.radians(a)) * 52
        y = 140 + math.sin(math.radians(a)) * 38
        d.rectangle([x - 2, y - 2, x + 2, y + 2], fill=(52, 70, 110, 255))
    return im


# ------------------------------------------------------------------ UI
def circle_button(icon, name, size=40, accent=(210, 222, 255, 255)):
    c = Canvas(size, size)
    r = size / 2 - 1
    cx = cy = (size - 1) / 2
    for y in range(size):
        for x in range(size):
            dd = math.hypot(x - cx, y - cy)
            if dd <= r:
                shade = 28 + int(14 * (1 - dd / r))
                c.px(x, y, (shade, shade + 5, shade + 22, 215))
            if r - 1.4 <= dd <= r:
                c.px(x, y, accent)
    icon(c, size, accent)
    save(c.im, name)


def icon_light(c, s, col):
    c.line(10, 29, 28, 11, col, 3)
    c.line(26, 9, 31, 14, (255, 255, 255, 255), 2)
    c.line(8, 31, 12, 27, hexc("#59e6ff"), 3)


def icon_heavy(c, s, col):
    c.line(11, 30, 28, 13, col, 4)
    c.poly([(24, 7), (34, 17), (28, 23), (18, 13)], hexc("#59e6ff"))
    c.line(7, 33, 12, 28, (255, 255, 255, 255), 2)
    c.px(33, 8, (255, 255, 255, 255))
    c.px(35, 11, (255, 255, 255, 255))


def icon_dodge(c, s, col):
    c.line(9, 20, 26, 20, col, 3)
    c.poly([(24, 11), (33, 20), (24, 29)], col)
    c.line(8, 14, 16, 14, hexc("#59e6ff"), 2)
    c.line(8, 26, 16, 26, hexc("#59e6ff"), 2)


def icon_parry(c, s, col):
    c.poly([(20, 7), (31, 11), (30, 22), (20, 33), (10, 22), (9, 11)], col)
    c.poly([(20, 11), (27, 14), (26, 21), (20, 28), (14, 21), (13, 14)], (30, 36, 62, 255))
    c.line(20, 13, 20, 26, hexc("#59e6ff"), 2)
    c.line(15, 18, 25, 18, hexc("#59e6ff"), 2)


def icon_use(c, s, col):
    c.poly([(20, 8), (23, 16), (32, 17), (25, 23), (27, 32), (20, 27), (13, 32), (15, 23), (8, 17), (17, 16)], col)


def joystick_assets():
    base = Canvas(80, 80)
    r = 38
    for y in range(80):
        for x in range(80):
            dd = math.hypot(x - 39.5, y - 39.5)
            if dd <= r:
                base.px(x, y, (22, 26, 44, 120))
            if r - 1.5 <= dd <= r:
                base.px(x, y, (190, 205, 255, 190))
            if 17 <= dd <= 18:
                base.px(x, y, (120, 140, 200, 90))
    for (x, y) in ((39, 6), (39, 72), (6, 39), (72, 39)):
        base.rect(x - 1, y - 1, x + 1, y + 1, (200, 215, 255, 220))
    save(base.im, "ui_joy_base.png")
    knob = Canvas(32, 32)
    for y in range(32):
        for x in range(32):
            dd = math.hypot(x - 15.5, y - 15.5)
            if dd <= 14:
                t = 1 - dd / 14
                knob.px(x, y, (70 + int(60 * t), 82 + int(70 * t), 130 + int(90 * t), 235))
            if 12.5 <= dd <= 14:
                knob.px(x, y, (220, 232, 255, 255))
    save(knob.im, "ui_joy_knob.png")


def bar_frames():
    hp = Canvas(124, 14)
    hp.rect(0, 0, 123, 13, (8, 9, 15, 255))
    hp.rect(2, 2, 121, 11, (0, 0, 0, 0))
    hp.rect(0, 0, 123, 0, (150, 165, 215, 255))
    hp.rect(0, 13, 123, 13, (60, 68, 100, 255))
    hp.rect(0, 0, 0, 13, (150, 165, 215, 255))
    hp.rect(123, 0, 123, 13, (60, 68, 100, 255))
    hp.rect(1, 1, 122, 1, (8, 9, 15, 255))
    hp.rect(1, 12, 122, 12, (8, 9, 15, 255))
    hp.rect(1, 1, 1, 12, (8, 9, 15, 255))
    hp.rect(122, 1, 122, 12, (8, 9, 15, 255))
    for (x, y) in ((0, 0), (123, 0), (0, 13), (123, 13)):
        hp.rect(x - 1, y - 1, x + 1, y + 1, (200, 215, 255, 255))
    save(hp.im, "ui_bar_frame.png")
    # fills (1px wide strips stretched in code are fine, but also provide gradients)
    for name, top, bot in (("ui_fill_hp.png", (240, 70, 96), (150, 24, 52)), ("ui_fill_stam.png", (110, 240, 170), (40, 140, 110))):
        f = Canvas(4, 10)
        for y in range(10):
            t = y / 9
            f.rect(0, y, 3, y, tuple(int(top[i] * (1 - t) + bot[i] * t) for i in range(3)) + (255,))
        f.rect(0, 0, 3, 0, (255, 255, 255, 120))
        save(f.im, name)


def app_icon():
    sheet = Image.open(os.path.join(SPR, "hero_sheet.png"))
    frame = sheet.crop((0, 0, 64, 64))
    bg = Image.new("RGBA", (64, 64), (9, 10, 18, 255))
    g = glow(64)
    gl = tint(g, (60, 190, 235, 255))
    bg.paste(gl, (0, 6), gl)
    p = bg.load()
    for y in range(64):
        for x in range(64):
            r, gg, b, a = p[x, y]
            v = (x + y) % 2
            p[x, y] = (r, gg, b, 255)
    bg.paste(frame, (0, 0), frame)
    big = bg.resize((256, 256), Image.NEAREST)
    big.save(os.path.join(ROOT, "icon.png"))


def main():
    for i, (w, h) in enumerate(((176, 196), (176, 214), (176, 176), (150, 188))):
        save(building(w, h, 100 + i, i), "bld_%d.png" % (i + 1))
    save(dead_tree(1), "tree_1.png")
    save(dead_tree(2), "tree_2.png")
    save(lamp(), "lamp.png")
    save(rubble(1), "rubble_1.png")
    save(rubble(2, 40, 20), "rubble_2.png")
    save(car(), "car.png")
    save(crate(), "crate.png")
    save(barrel(), "barrel.png")
    save(fence(), "fence.png")
    save(gravestone(1), "grave_1.png")
    save(gravestone(2), "grave_2.png")
    save(gate(), "gate.png")
    save(shard(), "shard.png")
    save(glow(128), "glow.png")
    save(rain_streak(), "rain.png")
    save(fog_tex(), "fog.png")
    save(ground(), "ground_dead_city.png")
    circle_button(icon_light, "ui_btn_light.png")
    circle_button(icon_heavy, "ui_btn_heavy.png", 46)
    circle_button(icon_dodge, "ui_btn_dodge.png")
    circle_button(icon_parry, "ui_btn_parry.png")
    circle_button(icon_use, "ui_btn_use.png", 34)
    joystick_assets()
    bar_frames()
    app_icon()
    print("world done")


if __name__ == "__main__":
    main()
