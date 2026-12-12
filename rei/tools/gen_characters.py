#!/usr/bin/env python3
"""Generates the pixel-art sprite sheets for the heroine and the Husk enemy.

The heroine is an ORIGINAL character: white-silver hair with a cyan streak,
cyan eyes, dark slate coat, crimson scarf, glowing electric guitar.
Rows of a sheet = animation x direction (down, up, side). 'side' faces right;
the engine flips it for left.
"""
import math
import os
from PIL import Image
from pxl import Canvas, hexc, outline, tint, checker, save, ROOT

CELL = 64
DIRS = ["down", "up", "side"]

# ---------------------------------------------------------------- palette
SKIN = hexc("#f7e6dc")
SKIN_S = hexc("#d3aea6")
HAIR = hexc("#eef1ff")
HAIR_S = hexc("#aab5e2")
HAIR_D = hexc("#7480b6")
CYAN = hexc("#59e6ff")
EYE = hexc("#8ffaff")
COAT = hexc("#2d3756")
COAT_L = hexc("#46527c")
COAT_D = hexc("#1b2038")
TRIM = hexc("#cfd9ff")
SCARF = hexc("#ee3550")
SCARF_D = hexc("#9f1c38")
PANTS = hexc("#1f2438")
PANTS_D = hexc("#141828")
BOOT = hexc("#10131f")
BOOT_L = hexc("#56628f")
METAL = hexc("#c6d3e8")
OUT = (5, 6, 11, 255)


# ---------------------------------------------------------------- guitar
def make_guitar():
    """40x13 electric guitar. Heavy body end on the right (+x), grip at (11, 6)."""
    c = Canvas(40, 13)
    dark = hexc("#0b1a22")
    mid = hexc("#17313f")
    mid_l = hexc("#245066")
    wood = hexc("#5a4a72")
    wood_l = hexc("#8e7cae")
    glow = hexc("#bffcff")
    # neck
    c.rect(4, 5, 20, 7, wood)
    c.rect(4, 5, 20, 5, wood_l)
    for x in (7, 10, 13, 16):
        c.px(x, 6, CYAN)
    # headstock
    c.rect(0, 4, 4, 8, dark)
    c.px(1, 4, METAL)
    c.px(3, 8, METAL)
    c.px(0, 6, CYAN)
    # body with cutaways (solid, lit from the top)
    body_hi = hexc("#46a8cc")
    body_mid = hexc("#2a7396")
    body_lo = hexc("#123a52")
    pts = [(20, 3), (25, 1), (32, 1), (37, 3), (39, 6), (37, 9), (32, 11), (25, 11), (20, 9), (18, 7), (18, 5)]
    c.poly(pts, body_mid, outline=CYAN)
    c.rect(21, 2, 35, 3, body_hi)
    c.rect(20, 4, 37, 5, body_mid)
    c.rect(20, 8, 37, 9, body_lo)
    c.rect(22, 10, 33, 10, body_lo)
    for (x, y) in ((19, 4), (19, 8)):
        c.px(x, y, body_lo)
    # pickups + bridge
    c.rect(26, 5, 27, 7, METAL)
    c.rect(30, 5, 31, 7, METAL)
    c.rect(35, 4, 35, 8, CYAN)
    # strings glow
    for x in range(5, 35):
        c.px(x, 6, glow if x % 3 else CYAN)
    c.px(26, 6, dark)
    c.px(27, 6, dark)
    c.px(30, 6, dark)
    c.px(31, 6, dark)
    return c.im


GUITAR = make_guitar()
GRIP = (11, 6)


def paste_guitar(cv, hand, theta, ghost=False):
    big = Image.new("RGBA", (112, 112), (0, 0, 0, 0))
    big.paste(GUITAR, (56 - GRIP[0], 56 - GRIP[1]), GUITAR)
    rot = big.rotate(theta, resample=Image.NEAREST)
    if ghost:
        rot = checker(tint(rot, (110, 235, 255, 255)))
    x = int(round(hand[0])) - 56
    y = int(round(hand[1])) - 56
    cv.im.paste(rot, (x, y), rot)


def arm(cv, shoulder, hand, color=COAT, cuff=True):
    cv.line(shoulder[0], shoulder[1], hand[0], hand[1], color, 3)
    cv.line(shoulder[0], shoulder[1], hand[0], hand[1], COAT_L if color == COAT else color, 1)
    hx, hy = int(round(hand[0])), int(round(hand[1]))
    cv.rect(hx - 1, hy - 1, hx, hy, SKIN)
    if cuff:
        cv.px(hx - 1, hy - 2, TRIM)
        cv.px(hx, hy - 2, TRIM)


# ---------------------------------------------------------------- hero
def draw_hero(P, view):
    c = Canvas()
    bob = P.get("bob", 0)
    crouch = P.get("crouch", 0)
    top = bob + crouch
    lean = P.get("lean", 0)
    s = P.get("step", 0.0)
    sc = P.get("scarf", 0)
    gz = P.get("gz", "mid")
    default_theta = {"down": 68, "up": 112, "side": 122}[view]
    theta = P.get("theta", default_theta)
    default_hr = {"down": (9, -2), "up": (-9, -3), "side": (4, -2)}[view]
    hr = P.get("hr", default_hr)
    two = P.get("two", True)
    tx = 32 + lean
    hip = 44 + top

    def guitar():
        center = (tx + hr[0], 38 + top + hr[1])
        for g in P.get("ghost", []):
            paste_guitar(c, center, g, ghost=True)
        paste_guitar(c, center, theta)
        return center

    center_hand = (tx + hr[0], 38 + top + hr[1])
    off = 4
    second_hand = (center_hand[0] - off * math.cos(math.radians(theta)),
                   center_hand[1] + off * math.sin(math.radians(theta)))

    if view == "down" or view == "up":
        front = view == "down"
        # legs
        for i, (x0, x1) in enumerate([(27, 30), (33, 36)]):
            lift = int(round(2 * max(0, s if i == 0 else -s)))
            fy = 56 - lift
            c.rect(x0, hip, x1, fy - 3, PANTS if i == 0 else PANTS_D)
            c.rect(x0, fy - 3, x1, fy, BOOT)
            c.rect(x0, fy - 3, x1, fy - 3, BOOT_L)
        if gz == "back":
            guitar()
        # off arm (screen left in front view)
        sh_l = (tx - 7, 33 + top)
        sh_r = (tx + 6, 33 + top)
        if two:
            hl = second_hand
        else:
            hl = (tx - 8, 42 + top + int(round(-s * 1)))
        if front:
            arm(c, sh_l, hl if two and hr[0] < 0 else (hl if two else hl))
        # torso
        c.poly([(tx - 6, 31 + top), (tx + 5, 31 + top), (tx + 6, 47 + top), (tx - 7, 47 + top)], COAT)
        c.rect(tx - 7, 44 + top, tx + 6, 47 + top, COAT_D)
        c.rect(tx - 7, 47 + top, tx + 6, 47 + top, COAT_L)
        c.rect(tx - 6, 32 + top, tx - 5, 46 + top, COAT_D)
        c.rect(tx + 4, 32 + top, tx + 5, 43 + top, COAT_L)
        c.rect(tx - 6, 40 + top, tx + 5, 40 + top, COAT_D)
        if front:
            c.rect(tx - 1, 32 + top, tx, 47 + top, TRIM)
            c.rect(tx - 1, 40 + top, tx, 41 + top, METAL)
        else:
            c.rect(tx - 2, 33 + top, tx + 1, 38 + top, COAT_D)
            c.rect(tx - 2, 33 + top, tx - 2, 38 + top, COAT_L)
        # scarf
        c.rect(tx - 4, 29 + top, tx + 3, 31 + top, SCARF)
        c.rect(tx - 4, 31 + top, tx + 3, 31 + top, SCARF_D)
        c.rect(tx + 3 + sc, 30 + top, tx + 5 + sc, 39 + top, SCARF)
        c.rect(tx + 5 + sc, 32 + top, tx + 5 + sc, 39 + top, SCARF_D)
        # head
        hx, hy = tx, 22 + top
        if gz == "mid":
            guitar()
        c.rect(hx - 6, hy - 7, hx + 5, hy + 5, HAIR_S)
        c.rect(hx - 5, hy - 7, hx + 4, hy - 6, HAIR)
        for (qx, qy) in ((hx - 6, hy - 7), (hx + 5, hy - 7), (hx - 6, hy - 6), (hx + 5, hy - 6), (hx - 6, hy + 5), (hx + 5, hy + 5)):
            c.px(qx, qy, (0, 0, 0, 0))
        if front:
            c.rect(hx - 4, hy - 2, hx + 3, hy + 5, SKIN)
            c.rect(hx - 5, hy - 5, hx + 4, hy - 2, HAIR)
            for dx in (-4, -1, 2):
                c.px(hx + dx, hy - 1, HAIR)
            c.rect(hx + 3, hy - 5, hx + 4, hy + 1, CYAN)
            c.rect(hx - 3, hy, hx - 2, hy, HAIR_D)
            c.rect(hx + 1, hy, hx + 2, hy, HAIR_D)
            c.rect(hx - 3, hy + 1, hx - 2, hy + 2, EYE)
            c.rect(hx + 1, hy + 1, hx + 2, hy + 2, EYE)
            c.px(hx - 4, hy + 3, SKIN_S)
            c.px(hx + 3, hy + 3, SKIN_S)
            c.px(hx - 1, hy + 4, SKIN_S)
            c.px(hx, hy + 4, SKIN_S)
            c.rect(hx - 6, hy - 2, hx - 5, hy + 5, HAIR_S)
            c.rect(hx + 4, hy - 2, hx + 5, hy + 5, HAIR_S)
            c.rect(hx - 6, hy + 4, hx - 5, hy + 5, HAIR_D)
            c.rect(hx + 4, hy + 4, hx + 5, hy + 5, HAIR_D)
        else:
            c.rect(hx - 5, hy - 5, hx + 4, hy + 5, HAIR_S)
            c.rect(hx - 4, hy - 5, hx + 3, hy - 3, HAIR)
            c.rect(hx - 6, hy - 1, hx + 5, hy + 5, HAIR_S)
            c.rect(hx - 6, hy + 3, hx + 5, hy + 5, HAIR_D)
            c.rect(hx - 4, hy + 5, hx + 3, hy + 6, SKIN_S)
            c.rect(hx + 2, hy - 4, hx + 3, hy + 3, CYAN)
        # grip arm
        if front:
            arm(c, sh_r, center_hand)
        else:
            arm(c, sh_l, center_hand)
            arm(c, sh_r, second_hand)
        if gz == "front":
            guitar()
    else:  # side view, facing right
        foot_f = int(round(4 * s))
        far_fx = tx - 2 - foot_f
        near_fx = tx - 2 + foot_f
        for i, fx in enumerate((far_fx, near_fx)):
            lift = int(round(2 * max(0, (s if i == 1 else -s))))
            fy = 56 - lift
            col = PANTS_D if i == 0 else PANTS
            c.line(tx, hip, fx + 1, fy - 3, col, 4)
            c.rect(fx - 1, fy - 3, fx + 3, fy, BOOT)
            c.rect(fx - 1, fy - 3, fx + 3, fy - 3, BOOT_L)
        if gz == "back":
            guitar()
        sh = (tx, 33 + top)
        # far arm
        arm(c, (tx - 1, 33 + top), second_hand, color=COAT_D)
        # torso
        c.poly([(tx - 4, 31 + top), (tx + 3, 31 + top), (tx + 4, 47 + top), (tx - 5, 47 + top)], COAT)
        c.rect(tx - 5, 44 + top, tx + 4, 47 + top, COAT_D)
        c.rect(tx - 5, 47 + top, tx + 4, 47 + top, COAT_L)
        c.rect(tx - 4, 32 + top, tx - 4, 46 + top, COAT_D)
        c.rect(tx + 2, 32 + top, tx + 3, 44 + top, COAT_L)
        c.rect(tx - 4, 40 + top, tx + 3, 40 + top, COAT_D)
        c.rect(tx + 3, 40 + top, tx + 3, 41 + top, METAL)
        # scarf with tail behind
        c.rect(tx - 4, 29 + top, tx + 3, 31 + top, SCARF)
        c.rect(tx - 4, 31 + top, tx + 3, 31 + top, SCARF_D)
        c.rect(tx - 9 + sc, 30 + top, tx - 4, 32 + top, SCARF)
        c.rect(tx - 11 + sc, 32 + top, tx - 7 + sc, 34 + top, SCARF_D)
        # head (profile)
        hx, hy = tx, 22 + top
        if gz == "mid":
            guitar()
        c.rect(hx - 5, hy - 7, hx + 3, hy + 5, HAIR_S)
        c.rect(hx - 4, hy - 7, hx + 3, hy - 6, HAIR)
        c.rect(hx - 1, hy - 2, hx + 4, hy + 5, SKIN)
        c.px(hx + 5, hy + 1, SKIN)
        c.rect(hx - 2, hy - 5, hx + 4, hy - 2, HAIR)
        c.rect(hx + 4, hy - 3, hx + 4, hy - 2, HAIR)
        c.rect(hx - 6, hy - 3, hx - 4, hy + 5, HAIR_S)
        c.rect(hx - 6, hy + 3, hx - 4, hy + 6, HAIR_D)
        c.rect(hx - 3, hy - 5, hx - 2, hy + 2, CYAN)
        c.rect(hx + 2, hy + 1, hx + 3, hy + 1, EYE)
        c.px(hx + 3, hy + 4, SKIN_S)
        # near arm gripping guitar
        arm(c, sh, center_hand)
        if gz == "front":
            guitar()
    return c.im


# ---------------------------------------------------------------- hero poses
def lerp(a, b, u):
    return a + (b - a) * u


def ease(u):
    return u * u * (3 - 2 * u)


SWING = {
    # view: (windup theta, windup hand, strike theta, strike hand)
    "side": (150, (-4, -12), -50, (9, 0)),
    "down": (110, (9, -12), 285, (3, 6)),
    "up": (250, (-8, 2), 75, (-3, -12)),
}


def swing_pose(view, u, reverse=False, **extra):
    a0, h0, a1, h1 = SWING[view]
    if reverse:
        a0, h0, a1, h1 = a1, h1, a0, h0
    uu = ease(u)
    P = dict(theta=lerp(a0, a1, uu), hr=(lerp(h0[0], h1[0], uu), lerp(h0[1], h1[1], uu)))
    P["gz"] = "front" if view != "up" else "back"
    P.update(extra)
    return P


def anim_poses(view):
    A = {}
    gz_idle = {"down": "mid", "up": "mid", "side": "back"}[view]
    # idle
    A["idle"] = [dict(bob=b, scarf=sc, gz=gz_idle, theta=t_off)
                 for b, sc, t_off in [(0, 0, None), (0, 1, None), (1, 1, None), (0, 0, None)]]
    for p in A["idle"]:
        if p["theta"] is None:
            del p["theta"]
    # walk
    walk = []
    for i in range(6):
        ph = i / 6 * 2 * math.pi
        walk.append(dict(step=math.sin(ph), bob=1 if i % 3 == 1 else 0, scarf=int(round(math.sin(ph))), gz=gz_idle))
    A["walk"] = walk
    # light attacks
    def atk(n, rev, ghost_steps, lean_a, lean_b):
        frames = []
        for i in range(n):
            u = i / (n - 1)
            extra = dict(lean=int(round(lerp(lean_a, lean_b, u))) if view == "side" else 0,
                         crouch=1 if i in (1, 2) else 0)
            if 1 <= i <= n - 2:
                a0, _, a1, _ = SWING[view]
                if rev:
                    a0, a1 = a1, a0
                extra["ghost"] = [lerp(a0, a1, ease(max(0, (i - k * 0.5) / (n - 1)))) for k in (1, 2)]
            frames.append(swing_pose(view, u, reverse=rev, **extra))
        return frames
    A["light1"] = atk(4, False, 2, -1, 2)
    A["light2"] = atk(4, True, 2, 2, -1)
    # spin attack
    spin = []
    base = {"down": 270, "up": 90, "side": 0}[view]
    for i in range(5):
        u = i / 4
        th = base + 360 * u
        r = 7
        hand = (r * math.cos(math.radians(th - 90)) * 0.7, -r * math.sin(math.radians(th - 90)) * 0.5 - 2)
        ghosts = [th - 40, th - 80] if 0 < i < 4 else []
        spin.append(dict(theta=th, hr=hand, crouch=1, gz="front", ghost=ghosts, lean=0))
    A["light3"] = spin
    # heavy charge (2 frames loop)
    wind = {"down": (95, (7, -16)), "up": (255, (-8, 0)), "side": (125, (-3, -16))}[view]
    A["charge"] = [dict(theta=wind[0], hr=wind[1], crouch=1, gz="front" if view != "up" else "back", lean=-1 if view == "side" else 0),
                   dict(theta=wind[0] + 4, hr=(wind[1][0], wind[1][1] + 1), crouch=2, gz="front" if view != "up" else "back", lean=-2 if view == "side" else 0)]
    # heavy strike (4 frames)
    heavy = []
    hs = {"down": (95, (7, -16), 275, (4, 8)), "up": (255, (-8, 0), 82, (-2, -16)), "side": (125, (-3, -16), -18, (11, 3))}[view]
    for i, u in enumerate([0.0, 0.45, 0.85, 1.0]):
        uu = ease(u)
        P = dict(theta=lerp(hs[0], hs[2], uu), hr=(lerp(hs[1][0], hs[3][0], uu), lerp(hs[1][1], hs[3][1], uu)),
                 crouch=[1, 1, 3, 3][i], gz="front" if view != "up" else "back",
                 lean=[-2, 0, 3, 3][i] if view == "side" else 0)
        if i in (1, 2):
            P["ghost"] = [lerp(hs[0], hs[2], ease(max(0, u - 0.25))), lerp(hs[0], hs[2], ease(max(0, u - 0.5)))]
        heavy.append(P)
    A["heavy"] = heavy
    # dodge / dash (4 frames)
    dodge = []
    for i in range(4):
        P = dict(crouch=[2, 4, 4, 2][i], step=[0.8, -1, 1, -0.6][i], gz=gz_idle,
                 lean={"side": [2, 5, 5, 3][i], "down": 0, "up": 0}[view], scarf=-2 if view == "side" else 1,
                 theta={"down": 40, "up": 140, "side": 160}[view], hr={"down": (9, 2), "up": (-9, 2), "side": (2, 1)}[view])
        P["trail"] = True
        dodge.append(P)
    A["dodge"] = dodge
    # parry (3 frames): guitar held across the body
    parry = []
    for i in range(3):
        th = [30, 8, 0][i]
        hand = {"down": (2, -3), "up": (2, -6), "side": (7, -4)}[view]
        parry.append(dict(theta=th, hr=hand, crouch=1, gz="front" if view != "up" else "back", lean=1 if view == "side" else 0,
                          flash=(i == 2)))
    A["parry"] = parry
    # hurt (2 frames)
    hurt = [dict(lean=-3 if view == "side" else 0, bob=1, crouch=1, gz=gz_idle, scarf=2, theta=170 if view == "side" else None, flash=True),
            dict(lean=-2 if view == "side" else 0, bob=2, crouch=2, gz=gz_idle, scarf=1)]
    for p in hurt:
        if p.get("theta") is None:
            p.pop("theta", None)
    A["hurt"] = hurt
    # death handled specially (rotation of a standing pose)
    A["death"] = [dict(fall=a) for a in (0, 14, 36, 62, 84, 90)]
    return A


def finish_frame(im, P, flash=False):
    outline(im, OUT)
    if flash or P.get("flash"):
        im = tint_white(im)
    return im


def tint_white(im):
    out = im.copy()
    p = out.load()
    for y in range(out.height):
        for x in range(out.width):
            r, g, b, a = p[x, y]
            if a and (r, g, b) != (5, 6, 11):
                p[x, y] = (min(255, r // 3 + 175), min(255, g // 3 + 175), min(255, b // 3 + 185), a)
    return out


def render_hero_frame(view, name, P):
    if name == "death":
        base = draw_hero(dict(gz={"down": "mid", "up": "mid", "side": "back"}[view]), view)
        ang = P["fall"]
        rot = base.rotate(ang, resample=Image.NEAREST, center=(32, 56))
        out = Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))
        shift = int(round(18 * ang / 90))
        out.paste(rot, (shift, 0), rot)
        outline(out, OUT)
        if ang >= 62:
            # darken as the light fades
            pass
        return out
    im = draw_hero(P, view)
    if P.get("trail"):
        ghost = checker(tint(im, (90, 210, 255, 255)))
        dxy = {"down": (0, -5), "up": (0, 5), "side": (-6, 0)}[view]
        ghost2 = checker(tint(im, (60, 140, 200, 255)), 1)
        dxy2 = (dxy[0] * 2, dxy[1] * 2)
        canvas = Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))
        canvas.paste(ghost2, dxy2, ghost2)
        canvas.paste(ghost, dxy, ghost)
        canvas.paste(im, (0, 0), im)
        im = canvas
    return finish_frame(im, P)


HERO_ANIMS = [
    ("idle", 4, 5.0, True),
    ("walk", 6, 10.0, True),
    ("light1", 4, 12.0, False),
    ("light2", 4, 12.0, False),
    ("light3", 5, 14.0, False),
    ("charge", 2, 6.0, True),
    ("heavy", 4, 11.0, False),
    ("dodge", 4, 14.0, False),
    ("parry", 3, 12.0, False),
    ("hurt", 2, 8.0, False),
    ("death", 6, 7.0, False),
]


# ---------------------------------------------------------------- Husk enemy
H_SKIN = hexc("#5d6680")
H_SKIN_L = hexc("#7b86a3")
H_SKIN_D = hexc("#3a4157")
H_BONE = hexc("#b9bdca")
H_RAG = hexc("#5a1c2c")
H_RAG_D = hexc("#35101c")
H_EYE = hexc("#ff3347")
H_DARK = hexc("#171320")


def draw_husk(P, view):
    c = Canvas()
    bob = P.get("bob", 0)
    s = P.get("step", 0.0)
    lean = P.get("lean", 0)
    arms = P.get("arms", (0, 0))   # (dx, dy) offset for hand targets (attack raise/slam)
    arm_y = P.get("arm_y", 0)
    top = bob
    if view in ("down", "up"):
        front = view == "down"
        tx = 32 + lean
        # legs (thin, bent)
        for i, x in enumerate((28, 34)):
            lift = int(round(2 * max(0, s if i == 0 else -s)))
            fy = 56 - lift
            c.line(x + 1, 45 + top, x + (-1 if i == 0 else 3), fy - 2, H_SKIN_D, 3)
            c.rect(x - 1, fy - 2, x + 3, fy, H_DARK)
        # long arms
        for i, sx in enumerate((tx - 9, tx + 8)):
            hand = (sx + (-2 if i == 0 else 2) + arms[0] * (1 if i else -1), 52 + arm_y + top - (0 if arm_y == 0 else 0))
            c.line(sx, 33 + top, hand[0], hand[1], H_SKIN_D if i == 0 else H_SKIN, 3)
            for k in (-1, 0, 1):
                c.px(hand[0] + k * 1, hand[1] + 2, H_BONE)
                c.px(hand[0] + k * 1, hand[1] + 3, H_BONE)
        # torso (hunched ribcage)
        c.poly([(tx - 8, 31 + top), (tx + 7, 31 + top), (tx + 5, 47 + top), (tx - 6, 47 + top)], H_SKIN)
        c.rect(tx - 8, 31 + top, tx - 6, 46 + top, H_SKIN_D)
        for yy in (35, 38, 41):
            c.rect(tx - 4, yy + top, tx + 3, yy + top, H_SKIN_D if front else H_SKIN_L)
        # rags
        c.poly([(tx - 7, 43 + top), (tx + 6, 43 + top), (tx + 7, 51 + top), (tx + 3, 49 + top), (tx, 52 + top), (tx - 4, 49 + top), (tx - 8, 51 + top)], H_RAG)
        c.rect(tx - 7, 43 + top, tx + 6, 44 + top, H_RAG_D)
        # head
        hy = 22 + top + (2 if arm_y < 0 else 0)
        hx = tx
        c.rect(hx - 5, hy - 6, hx + 4, hy + 4, H_SKIN)
        c.rect(hx - 5, hy - 6, hx + 4, hy - 5, H_SKIN_L)
        if front:
            c.rect(hx - 4, hy - 1, hx - 2, hy + 1, H_DARK)
            c.rect(hx + 1, hy - 1, hx + 3, hy + 1, H_DARK)
            c.px(hx - 3, hy, H_EYE)
            c.px(hx + 2, hy, H_EYE)
            c.rect(hx - 3, hy + 3, hx + 2, hy + 4, H_DARK)
            for xx in (-2, 0, 2):
                c.px(hx + xx, hy + 3, H_BONE)
        else:
            c.rect(hx - 4, hy - 4, hx + 3, hy + 3, H_SKIN_D)
            for k in range(4):
                c.px(hx - 3 + k * 2, hy + 6, H_SKIN_D)
        # spine bumps for back view
        if not front:
            for yy in (33, 37, 41):
                c.rect(tx - 1, yy + top, tx, yy + top + 1, H_BONE)
    else:
        tx = 32 + lean
        foot = int(round(4 * s))
        for i, fx in enumerate((tx - 3 - foot, tx - 3 + foot)):
            lift = int(round(2 * max(0, (s if i == 1 else -s))))
            fy = 56 - lift
            c.line(tx - 1, 45 + top, fx + 1, fy - 2, H_SKIN_D if i == 0 else H_SKIN, 3)
            c.rect(fx - 1, fy - 2, fx + 3, fy, H_DARK)
        # far arm
        hand_far = (tx + 8 + arms[0], 50 + arm_y + top)
        c.line(tx + 1, 34 + top, hand_far[0], hand_far[1], H_SKIN_D, 3)
        # hunched torso leaning forward
        c.poly([(tx - 7, 32 + top), (tx + 3, 33 + top), (tx + 5, 47 + top), (tx - 4, 47 + top)], H_SKIN)
        c.rect(tx - 8, 32 + top, tx - 6, 40 + top, H_SKIN_D)
        for yy in (36, 39, 42):
            c.rect(tx - 2, yy + top, tx + 3, yy + top, H_SKIN_D)
        c.poly([(tx - 5, 43 + top), (tx + 5, 43 + top), (tx + 6, 51 + top), (tx + 1, 49 + top), (tx - 3, 52 + top)], H_RAG)
        for yy in (34, 38):
            c.rect(tx - 7, yy + top, tx - 6, yy + top + 1, H_BONE)
        # head thrust forward
        hx, hy = tx + 4, 24 + top + (2 if arm_y < 0 else 0)
        c.rect(hx - 4, hy - 5, hx + 4, hy + 4, H_SKIN)
        c.rect(hx - 4, hy - 5, hx + 4, hy - 4, H_SKIN_L)
        c.rect(hx + 1, hy - 1, hx + 3, hy + 1, H_DARK)
        c.px(hx + 2, hy, H_EYE)
        c.rect(hx, hy + 3, hx + 4, hy + 4, H_DARK)
        c.px(hx + 2, hy + 3, H_BONE)
        c.px(hx + 4, hy + 3, H_BONE)
        # near arm (long, claw)
        hand = (tx + 9 + arms[0], 52 + arm_y + top)
        c.line(tx + 1, 34 + top, hand[0], hand[1], H_SKIN, 3)
        for k in range(3):
            c.px(hand[0] + 1 + k, hand[1] + 1 + (k % 2), H_BONE)
    return c.im


HUSK_ANIMS = [
    ("idle", 4, 4.0, True),
    ("walk", 6, 7.0, True),
    ("attack", 5, 8.0, False),
    ("hurt", 2, 8.0, False),
    ("death", 5, 7.0, False),
]


def husk_poses(view):
    A = {}
    A["idle"] = [dict(bob=b, arms=(a, 0)) for b, a in [(0, 0), (0, 1), (1, 1), (0, 0)]]
    A["walk"] = [dict(step=math.sin(i / 6 * 2 * math.pi), bob=1 if i % 3 == 1 else 0, arms=(int(round(math.sin(i / 6 * 6.28))), 0)) for i in range(6)]
    # attack: raise both arms (negative arm_y), slam
    A["attack"] = [dict(arm_y=-18, arms=(0, 0), bob=-1, lean=-1 if view == "side" else 0),
                   dict(arm_y=-22, arms=(0, 0), bob=-2, lean=-2 if view == "side" else 0),
                   dict(arm_y=2, arms=(2, 0), bob=2, lean=3 if view == "side" else 0),
                   dict(arm_y=4, arms=(2, 0), bob=3, lean=3 if view == "side" else 0),
                   dict(arm_y=0, arms=(0, 0), bob=1, lean=1 if view == "side" else 0)]
    A["hurt"] = [dict(bob=1, lean=-3 if view == "side" else 0, flash=True), dict(bob=2, lean=-2 if view == "side" else 0)]
    A["death"] = [dict(fall=a) for a in (0, 18, 45, 75, 90)]
    return A


def render_husk_frame(view, name, P):
    if name == "death":
        base = draw_husk(dict(), view)
        ang = P["fall"]
        rot = base.rotate(ang, resample=Image.NEAREST, center=(32, 56))
        out = Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))
        out.paste(rot, (int(round(18 * ang / 90)), 0), rot)
        outline(out, OUT)
        return out
    im = draw_husk(P, view)
    outline(im, OUT)
    if P.get("flash"):
        im = tint_white(im)
    return im


# ---------------------------------------------------------------- sheet writer
def build_sheet(anims, pose_fn, render_fn, filename):
    max_frames = max(a[1] for a in anims)
    rows = len(anims) * len(DIRS)
    sheet = Image.new("RGBA", (max_frames * CELL, rows * CELL), (0, 0, 0, 0))
    for ai, (name, n, fps, loop) in enumerate(anims):
        for di, view in enumerate(DIRS):
            poses = pose_fn(view)[name]
            assert len(poses) == n, (name, len(poses), n)
            for fi, P in enumerate(poses):
                im = render_fn(view, name, P)
                sheet.paste(im, (fi * CELL, (ai * len(DIRS) + di) * CELL))
    path = os.path.join(ROOT, "assets", "sprites", filename)
    sheet.save(path)
    return path


def write_data(anims, const_prefix, sheet_res, out_name):
    lines = ["# Generated by tools/gen_characters.py - do not edit by hand.", "extends RefCounted", ""]
    lines.append("const CELL = %d" % CELL)
    lines.append("const FEET_Y = 56")
    lines.append('const SHEET = "%s"' % sheet_res)
    lines.append('const DIRS = ["down", "up", "side"]')
    lines.append("const ORDER = [%s]" % ", ".join('"%s"' % a[0] for a in anims))
    lines.append("const ANIMS = {")
    for name, n, fps, loop in anims:
        lines.append('\t"%s": {"frames": %d, "fps": %.1f, "loop": %s},' % (name, n, fps, "true" if loop else "false"))
    lines.append("}")
    path = os.path.join(ROOT, "scripts", "data", out_name)
    with open(path, "w") as f:
        f.write("\n".join(lines) + "\n")


def main():
    build_sheet(HERO_ANIMS, anim_poses, render_hero_frame, "hero_sheet.png")
    write_data(HERO_ANIMS, "HERO", "res://assets/sprites/hero_sheet.png", "hero_data.gd")
    build_sheet(HUSK_ANIMS, husk_poses, render_husk_frame, "husk_sheet.png")
    write_data(HUSK_ANIMS, "HUSK", "res://assets/sprites/husk_sheet.png", "husk_data.gd")
    # standalone preview of the guitar (used by the icon / UI)
    g = GUITAR.copy()
    outline(g, OUT)
    g.save(os.path.join(ROOT, "assets", "sprites", "guitar.png"))
    print("characters done")


if __name__ == "__main__":
    main()
