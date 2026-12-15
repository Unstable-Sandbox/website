"""Four takes (python3 takes.py) and the owner's pick from them (python3 takes.py E); clean.py ships."""
import math, os, random, sys
import numpy as np
from PIL import Image
from scipy import ndimage
from kit import *
import mock

DEV = mock.DEV


def face(c, letters, grad, edge=0xFFFFFF, edge_alpha=0.9, low=None, rim=0.45):
    """Fills lettering with a gradient, a lit upper edge and a tinted lower one."""
    m = cover(c, letters)
    c.paint(m, grad)
    px = int(rim * D + 0.5)
    lit = np.clip(m - ndimage.shift(m, (px, 0), order=1), 0, 1)
    c.paint(lit, edge, edge_alpha)
    if low is not None:
        under = np.clip(m - ndimage.shift(m, (-px, 0), order=1), 0, 1)
        c.paint(under, low, 0.9)
    return m


def arc(cx, cy, rx, ry, tilt, a0, a1, width, taper=0.0, n=160):
    """A band along part of a tilted ellipse (angles in degrees, 90 is nearest), thinner at its ends by taper."""
    t = math.radians(tilt)
    outer, inner = [], []
    for i in range(n + 1):
        u = i / n
        a = math.radians(a0 + (a1 - a0) * u)
        x, y = rx * math.cos(a), ry * math.sin(a)
        nx, ny = ry * math.cos(a), rx * math.sin(a)
        k = math.hypot(nx, ny)
        nx, ny = nx / k, ny / k
        w = width / 2 * (1 - taper + taper * math.sin(math.pi * u))
        w *= 0.75 + 0.25 * math.sin(a)
        for out, s in ((outer, w), (inner, -w)):
            px, py = x + nx * s, y + ny * s
            out.append((cx + px * math.cos(t) - py * math.sin(t), cy + px * math.sin(t) + py * math.cos(t)))
    return outer + inner[::-1]


def spectrum_ring(c, cx, cy, rx, ry, tilt, a0, a1, width, taper=0.9, alpha=1.0, glow=True, keep=None):
    """The thin chromatic ring of the server art: amber outside, white hot, then cyan inside."""
    keep = 1.0 if keep is None else keep
    if glow:
        halo = c.mask([arc(cx, cy, rx, ry, tilt, a0, a1, width * 2.6, taper)])
        c.paint(c.blur(halo, 1.1) * keep, 0x8A5CF0, 0.75 * alpha)
    for dr, colour, w, a in ((width * .55, 0xFF8A4C, .55, .95), (width * .25, 0xFFD890, .45, 1),
                             (-width * .5, 0x46C8FF, .55, .95), (-width * .85, 0x5A55E8, .5, .8),
                             (0, 0xFFFFFF, .7, 1)):
        m = c.mask([arc(cx, cy, rx + dr, ry + dr * .8, tilt, a0, a1, width * w, taper)])
        c.paint(m * keep, colour, a * alpha)


# ------------------------------------------------------------------------- A, the ringed words

def take_a():
    c = Canvas(204, 55)
    top = Style(h=12.5, t=2.9, b=2.5, r=3.2, a="chevron", e="bars", gap=1.2)
    big = Style(h=23, t=5.4, b=4.7, r=6.0, a="chevron", e="joined")
    one = word("UNSTABLE:", top, 11.2, 102, 4, 3.8, colon=3.0, kern={4: -1.4, 5: -1.2, 7: -.6})
    two = word("SANDBOX", big, 19.8, 102, 23.5, 3.6, kern={1: -1.5, 2: -1.6})

    cx, cy, rx, ry, tilt = 102, 36.4, 97, 14.2, -4.6
    ground = np.maximum(cover(c, one), cover(c, two))
    # violet dust lying along the ring's plane
    t = math.radians(tilt)
    u = (c.x - cx) * math.cos(t) + (c.y - cy) * math.sin(t)
    v = -(c.x - cx) * math.sin(t) + (c.y - cy) * math.cos(t)
    dust = np.exp(-((u / 80) ** 2 + (v / 11) ** 2) * 1.3) * (0.7 + 0.6 * noise(c, 3, 14, 3))
    solid = ndimage.binary_fill_holes(ground > 0.5).astype(float)
    c.paint(dust * c.edges(5) * (1 - c.blur(solid, 0.6)), c.hgrad([(20, 0x2E3F9C), (102, 0x5A2EA8), (185, 0x8A3EAE)]), 0.45)

    spectrum_ring(c, cx, cy, rx, ry, tilt, 178, 362, 1.35, taper=0.75, alpha=0.85)
    c.shadow(ground, grow=1.0, blur=0.9, alpha=0.88)
    face(c, one, c.vgrad([(4, 0xFFFFFF), (10, 0xF2F0FF), (16.5, 0xB9C6F5)]), edge_alpha=0.6)
    face(c, two, c.vgrad([(23.5, 0xFFFFFF), (30, 0xF3EDFF), (38, 0xC4A6FF), (46.5, 0x7A52E0)]), low=0x8FD6FF)
    # the near side passes in front, knocking a gap out of whatever letter it crosses
    near = c.mask([arc(cx, cy, rx, ry, tilt, -4, 184, 1.7, 0.8)])
    c.paint(c.grow(near, 0.75) * cover(c, two), 0x0A0620, 0.95)
    spectrum_ring(c, cx, cy, rx, ry, tilt, -4, 184, 1.7, taper=0.8)
    # one meteor falling in from the upper right
    meteor(c, (182, 18.5), (201, 3), 4.9, 12)
    meteor(c, (19.5, 17.5), (31, 8.2), 1.9, 7)
    for x, y, r in ((10, 13, 2.3), (17, 5, 1.1), (172, 5, 1.2), (192, 48, 1.8)):
        star(c, x, y, r)
    for x, y in ((36, 14), (8, 28), (172, 17), (197, 25), (165, 8), (38, 3), (10, 49), (30, 51)):
        dot(c, x, y, 0.55, 0xCFD8FF, 0.9)
    rock(c, 14, 43.5, 2.9, 5, light=(.8, -.5), rim=0x46C8FF)
    rock(c, 8.5, 39, 1.2, 9, light=(.8, -.5))
    return c.image()


# ------------------------------------------------------------------------- B, the meteor

def take_b():
    c = Canvas(206, 55)
    lean = 0.26
    top = Style(h=13, t=3.3, b=2.7, r=3.0, cut=True, a="peak", e="joined")
    big = Style(h=24, t=6.0, b=5.0, r=5.6, cut=True, a="peak", e="joined")
    one = word("UNSTABLE:", top, 11.6, 116, 6, 2.7, slant=lean, colon=3.2, kern={4: -.5, 5: -.4, 7: -.5})
    two = word("SANDBOX", big, 20.0, 112, 25, 2.6, slant=lean)
    words = np.maximum(cover(c, one), cover(c, two))

    head = np.array((17.0, 40.0))
    way = np.array((1.0, -0.36))
    way /= np.linalg.norm(way)
    side = np.array((-way[1], way[0]))
    fade = c.edges(6)
    before = c.rgb.copy(), c.a.copy()
    trail(c, tuple(head), tuple(head + way * 120), 21, [(0, 0xC080FF, 1), (.4, 0x6B46D8, .75), (1, 0x2A2A90, 0)])
    c.soften_layer(1.0)
    rnd = random.Random(8)
    for i in range(26):
        off = rnd.gauss(0, 4.2)
        start = rnd.uniform(0, 34) + abs(off) * 1.4
        reach = rnd.uniform(18, 75) * (1 - abs(off) / 16)
        p = head + side * off + way * start
        colour = rnd.choice((0xFFD9B0, 0xD9A6FF, 0x9FC4FF, 0xFFFFFF, 0x8A6BF0))
        trail(c, tuple(p), tuple(p + way * reach), rnd.uniform(.55, 1.25), [(0, colour, .95), (1, colour, 0)])
    trail(c, tuple(head), tuple(head + way * 46), 9, [(0, 0xFFFFFF, 1), (.2, 0xFFC08A, .9), (1, 0xC060E0, 0)])
    c.paint(np.exp(-(((c.x - head[0]) ** 2 + (c.y - head[1]) ** 2) / 55)), 0xC879F0, 0.8)
    c.fade_new(before, fade)

    c.shadow(words, grow=1.1, blur=0.8, alpha=0.92)
    face(c, one, c.vgrad([(6, 0xFFFFFF), (19, 0xD6D0FA)]), edge_alpha=0.7)
    m = face(c, two, c.vgrad([(25, 0xFFFFFF), (33, 0xF3ECFF), (49, 0x9A74F0)]), low=0x6B3FD0)
    # a thin speed cut through the big word
    cut = m * np.clip((0.55 - np.abs(c.y - 39.0)) * D + .5, 0, 1)
    c.paint(cut, 0x1B0F40, 0.95)

    meteor(c, tuple(head), None, 8.4, 4, turn=.3)
    for x, y, r, s in ((5.5, 51, 1.8, 61), (5, 29, 1.2, 7), (27, 50.5, 1.4, 19), (195, 44, 2.6, 23),
                       (200, 38, 1.2, 29)):
        rock(c, x, y, r, s, light=(.6, -.6), rim=0xFF9A55)
    for x, y, r in ((194, 12, 2.6), (30, 9, 1.6), (201, 26, 1.2)):
        star(c, x, y, r)
    for x, y in ((188, 4), (10, 17), (42, 9), (203, 50), (178, 52), (48, 3)):
        dot(c, x, y, 0.55, 0xCFD8FF, 0.9)
    return c.image()


# ------------------------------------------------------------------------- C, the fracture

def take_c():
    c = Canvas(202, 55)
    big = Style(h=25, t=5.0, b=4.3, r=2.6, cut=True, a="peak", e="joined")
    small = Style(h=9.5, t=2.3, b=2.0, r=2.6, cut=True, a="chevron", e="bars", gap=1.0)
    one = word("UNSTABLE:", big, 17.6, 100, 8.4, 2.8, colon=4.6, kern={4: -1.2, 5: -1.0, 7: -.7})
    two = word("SANDBOX", small, 10.4, 100, 42.5, 8.6)
    whole = cover(c, one)

    # one clean break rising across the word; the half above it has slid back along it
    seam = [(-20, 27.2), (62, 21.2), (66, 22.5), (132, 17.7), (137, 18.9), (222, 12.8)]
    xs, ys = [p[0] for p in seam], [p[1] for p in seam]
    line = np.interp(c.x, xs, ys)
    above = whole * np.clip((line - c.y - 0.4) * D + .5, 0, 1)
    below = whole * np.clip((c.y - line - 0.4) * D + .5, 0, 1)
    slide = (-1.3, -1.5)          # x, y
    upper = ndimage.shift(above, (slide[1] * D, slide[0] * D), order=1)
    top_seam = [(x + slide[0], y + slide[1] - 0.4) for x, y in seam]
    low_seam = [(x, y + 0.4) for x, y in seam]

    streak = c.mask(lines=[([(x - 1.3, y - .6) for x, y in seam], 1.4)])
    c.paint(c.blur(streak, 1.7) * 1.7 * c.edges(5), 0x7A40E0, 0.85)
    two_cover = cover(c, two)
    pieces = np.maximum(upper, below)
    c.shadow(np.maximum(pieces, two_cover), grow=1.0, blur=0.9, alpha=0.9)

    grad = c.vgrad([(6, 0xFFFFFF), (17, 0xEDEBFF), (26, 0xC3C4EE), (33, 0x8F86CC)])
    for part in (upper, below):
        c.paint(part, grad)
        lit = np.clip(part - ndimage.shift(part, (2, 0), order=1), 0, 1)
        c.paint(lit, 0xFFFFFF, 1)
    for part, pts in ((upper, top_seam), (below, low_seam)):
        near = np.interp(c.x, [p[0] for p in pts], [p[1] for p in pts])
        c.paint(part * np.clip(1 - np.abs(c.y - near) / 1.9, 0, 1), 0xA45CFF, 0.95)
        c.paint(part * np.clip(1 - np.abs(c.y - near) / 0.7, 0, 1), 0xFFE6FF, 1.0)

    rnd = random.Random(2)
    for x, y, r, s in ((8, 22.5, 2.0, 3), (13, 35, 1.3, 6), (3.5, 33.5, 0.9, 4), (189.5, 19.5, 1.4, 13),
                       (195, 24, 0.9, 17), (184, 25, 0.9, 27)):
        rock(c, x, y, r, s, light=(.7, -.6), lit=0xB7A6F0, rim=0xE08CFF, turn=rnd.random())
    for x0, x1 in ((188, 171), (10, 1)):
        trail(c, (x0, np.interp(x0, xs, ys) - .6), (x1, np.interp(x1, xs, ys) - .6), 1.6,
              [(0, 0xFFE6FF, 1), (1, 0x8A5CF0, 0)])
    meteor(c, (192.5, 10.6), (172, 13.0), 4.6, 9, turn=.5)

    face(c, two, c.vgrad([(42.5, 0xF4F2FF), (52, 0xBBA6F8)]), edge_alpha=0.8)
    first, last = two[0][3], two[-1][3] + two[-1][4]
    for a, b in ((first - 4.5, 6), (last + 4.5, 194)):
        trail(c, (a, 47.25), (b, 47.25), 1.5, [(0, 0xE7D8FF, 1), (1, 0x6B42C9, .25)])
    for i in range(6):
        a, b = two[i][3] + two[i][4], two[i + 1][3]
        dot(c, (a + b) / 2, 47.25, 0.8, 0xA880FF)
    for x, y, r in ((9, 9, 2.2), (184, 35, 2.6), (116, 2.8, 1.2)):
        star(c, x, y, r)
    for x, y in ((3, 17), (20, 3), (198, 44), (160, 3), (6, 48)):
        dot(c, x, y, 0.55, 0xCFD8FF, 0.9)
    return c.image()


# ------------------------------------------------------------------------- D, the black hole

def disc(c, ox, oy):
    # an accretion disc swirling out of the hole, behind the words
    dx, dy = c.x - ox, (c.y - oy) * 2.6
    rad = np.hypot(dx, dy)
    ang = np.arctan2(dy, dx)
    swirl = 0.5 + 0.5 * np.sin(3 * ang + rad * 0.3 + 4 * noise(c, 5, 16, 3))
    disc = np.exp(-((rad / 50) ** 2)) * (0.45 + 0.75 * swirl ** 2) * c.edges(6)
    hue = np.stack([np.interp(rad, [0, 16, 32, 60], [rgb(v)[i] for v in (0xF6ECFF, 0xC09AFF, 0x7048D8, 0x2C3C90)])
                    for i in range(3)], -1)
    c.paint(disc, hue, 0.95)
    for k, (rx, w, colour) in enumerate(((44, .55, 0xC9A6FF), (58, .45, 0x7A8CF0), (72, .4, 0x6B55D0))):
        for a0, a1 in ((10 + 25 * k, 150 + 10 * k), (195 + 20 * k, 330)):
            band = c.mask([arc(ox, oy, rx, rx * .27, -7, a0, a1, w, 1.0)])
            c.paint(band * c.edges(5), colour, 0.85)


def black_hole(c, ox, oy, ground=True):
    R = 12.8
    if ground:
        c.shadow(np.clip((R - np.hypot(c.x - ox, c.y - oy)) * D + .5, 0, 1), grow=1.0, blur=0.9, alpha=0.9)
    r = np.hypot(c.x - ox, c.y - oy)
    around = np.arctan2(c.y - oy, c.x - ox)
    bright = 0.72 + 0.28 * np.cos(around - 2.2)
    c.paint(np.exp(-((r - R) / 2.3) ** 2), 0xB48CFF, 0.95)
    for at, colour, w in ((R + .1, 0xFF7A48, .75), (R - .55, 0xFFD27A, .7), (R - 1.2, 0xFFFFFF, .95),
                          (R - 1.95, 0x58D4FF, .7), (R - 2.55, 0x4A48D8, .65)):
        c.paint(np.clip((w / 2 - np.abs(r - at)) * D + .5, 0, 1) * bright, colour)
    c.paint(np.clip((R - 2.8 - r) * D + .5, 0, 1), 0x03010A)
    spectrum_ring(c, ox, oy + 1.5, 29, 5.2, -13, 8, 172, 0.95, taper=1.0, alpha=0.95, glow=False)


def take_d():
    c = Canvas(200, 56)
    top = Style(h=13, t=2.5, b=2.2, r=4.6, a="chevron", e="bars", gap=1.3)
    big = Style(h=25, t=6.2, b=5.3, r=8.5, a="square", e="joined")
    one = word("UNSTABLE:", top, 11.4, 100, 4.5, 6.0, colon=2.6, kern={4: -1.2, 5: -1.0, 7: -.8})
    two = word("SANDBOX", big, 21.0, 100, 25.5, 2.8)
    o = [i for i, l in enumerate(two) if l[0] == "O"][0]
    ox, ow = two[o][3] + two[o][4] / 2, two[o][4]
    oy = 25.5 + 12.5
    rest = two[:o] + two[o + 1:]
    words = np.maximum(cover(c, one), cover(c, rest))

    disc(c, ox, oy)
    c.shadow(words, grow=1.1, blur=0.9, alpha=0.9)

    face(c, one, c.vgrad([(4.5, 0xFFFFFF), (17.5, 0xC9D4FF)]), edge_alpha=0.6)
    face(c, rest, c.vgrad([(25.5, 0xFFFFFF), (37, 0xE6DCFF), (50.5, 0x9C86EC)]), low=0x6B4BD0)

    black_hole(c, ox, oy)

    rock(c, ox + 22, 21.0, 2.3, 8, light=(-.8, .6), rim=0xFFB070)
    rock(c, ox - 19, 22.0, 1.3, 15, light=(.8, .6))
    rock(c, 9, 21, 3.3, 33, light=(.9, .3), rim=0x46C8FF)
    rock(c, 14.5, 14, 1.4, 35, light=(.9, .3))
    rock(c, 188, 12, 2.0, 37, light=(-.9, .4), rim=0xFFB070)
    for x, y, rr in ((20, 6, 2.6), (182, 22, 2.0), (193, 4, 1.1), (5, 45, 1.4)):
        star(c, x, y, rr)
    for x, y in ((10, 9), (28, 14), (174, 5), (196, 34), (6, 34), (170, 16), (3, 14)):
        dot(c, x, y, 0.55, 0xCFD8FF, 0.9)
    return c.image()

# ------------------------------------------------------------------- the owner's pick of all four

def take_e(ring=False):
    c = Canvas(200, 56)
    top = Style(h=18.5, t=4.3, b=3.7, r=5.6, a="square", e="joined")
    big = Style(h=25, t=6.2, b=5.3, r=8.5, a="square", e="joined")
    y0, y1 = 4.0, 25.8
    one = word("UNSTABLE", top, 15.0, 93.5, y0, 3.4, kern={7: -.4})
    two = word("SANDBOX", big, 21.0, 100, y1, 2.8)
    o = [i for i, l in enumerate(two) if l[0] == "O"][0]
    ox, oy = two[o][3] + two[o][4] / 2, y1 + 12.5
    rest = two[:o] + two[o + 1:]
    whole, low_word = cover(c, one), cover(c, rest)

    disc(c, ox, oy)
    if ring:
        cx, cy, rx, ry, tilt = 100, 41.2, 96, 12.6, -3.6
        spectrum_ring(c, cx, cy, rx, ry, tilt, 178, 362, 1.35, taper=0.75, alpha=0.85)

    # C's one clean break, rising across the upper word; the half above it has slid back along it
    seam = [(-20, 17.3), (60, 13.3), (64, 14.3), (128, 9.5), (133, 10.4), (222, 5.6)]
    xs, ys = [p[0] for p in seam], [p[1] for p in seam]
    line = np.interp(c.x, xs, ys)
    above = whole * np.clip((line - c.y - 0.35) * D + .5, 0, 1)
    below = whole * np.clip((c.y - line - 0.35) * D + .5, 0, 1)
    slide = (-1.2, -1.05)          # x, y
    upper = ndimage.shift(above, (slide[1] * D, slide[0] * D), order=1)
    left, right = one[0][3], one[-1][3] + one[-1][4]
    streak = c.mask(lines=[([(x - 1.0, y - .5) for x, y in seam], 1.2)])
    ends = np.clip((c.x - left + 16) / 12, 0, 1) * np.clip((right + 3 - c.x) / 4, 0, 1)
    c.paint(c.blur(streak, 1.4) * 1.7 * ends, 0x7A40E0, 0.85)

    pieces = np.maximum(upper, below)
    c.shadow(np.maximum(pieces, low_word), grow=1.1, blur=0.9, alpha=0.9)
    grad = c.vgrad([(y0 - 1, 0xFFFFFF), (13, 0xF1F0FF), (y0 + top.h, 0xBFC6F4)])
    for part in (upper, below):
        c.paint(part, grad)
        c.paint(np.clip(part - ndimage.shift(part, (2, 0), order=1), 0, 1), 0xFFFFFF, 1)
    top_seam = [(x + slide[0], y + slide[1] - 0.35) for x, y in seam]
    low_seam = [(x, y + 0.35) for x, y in seam]
    for part, pts in ((upper, top_seam), (below, low_seam)):
        near = np.interp(c.x, [p[0] for p in pts], [p[1] for p in pts])
        c.paint(part * np.clip(1 - np.abs(c.y - near) / 1.6, 0, 1), 0xA45CFF, 0.95)
        c.paint(part * np.clip(1 - np.abs(c.y - near) / 0.65, 0, 1), 0xFFE6FF, 1.0)
    trail(c, (left - 3, np.interp(left - 3, xs, ys) - .5), (left - 17, np.interp(left - 17, xs, ys) - .5), 1.5,
          [(0, 0xFFE6FF, 1), (1, 0x8A5CF0, 0)])

    face(c, rest, c.vgrad([(y1, 0xFFFFFF), (37, 0xE6DCFF), (50.8, 0x9C86EC)]), low=0x6B4BD0)
    black_hole(c, ox, oy)
    if ring:
        near = c.mask([arc(cx, cy, rx, ry, tilt, -4, 184, 1.7, 0.8)])
        c.paint(c.grow(near, 0.75) * low_word, 0x0A0620, 0.95)
        spectrum_ring(c, cx, cy, rx, ry, tilt, -4, 184, 1.7, taper=0.8)

    # the colon: two of A's meteors, one over the other, falling the same way
    x = right + 5.4
    for y in (y0 + 5.2, y0 + 15.0):
        meteor(c, (x, y), (x + 13, y - 8.6), 3.6, 12, stone=(0x45307A, 0x8266C4, 0xD2B8FA, 0xFFE4D0))

    rock(c, 9, 29, 3.0, 33, light=(.9, .3), rim=0x46C8FF)
    rock(c, 13.5, 23.5, 1.3, 35, light=(.9, .3))
    rock(c, 189, 27, 2.0, 37, light=(-.9, .4), rim=0xFFB070)
    for x, y, rr in ((8, 6, 2.6), (188, 17, 2.0), (193, 4, 1.1), (5, 45, 1.4)):
        star(c, x, y, rr)
    for x, y in ((3, 12), (15, 3), (195, 34), (6, 37), (182, 4), (196, 47)):
        dot(c, x, y, 0.55, 0xCFD8FF, 0.9)
    return c.image()


TAKES = {"A": take_a, "B": take_b, "C": take_c, "D": take_d, "E": take_e}
SHIPPED = os.path.join(mock.tab.ROOT, "src/main/resources/tab/wordmark.png")
KEPT = {"A": os.path.join(DEV, "wordmark-a.png"), "E": os.path.join(DEV, "wordmark-e.png"), "B": os.path.join(DEV, "wordmark-b.png"), "C": os.path.join(DEV, "wordmark-c.png"),
        "D": os.path.join(DEV, "wordmark-d.png")}

if __name__ == "__main__":
    wanted = sys.argv[1] if len(sys.argv) > 1 else "ABCD"
    if wanted == "E":
        plain, ringed = take_e(), take_e(ring=True)
        plain.save(os.path.join(DEV, "wordmark-e.png"))
        ringed.save(os.path.join(DEV, "wordmark-ring.png"))
        print(mock.sheet([("NO RING", plain), ("RING", ringed)], os.path.join(DEV, "space-combined.png")))
        sys.exit()
    drawn = []
    for name in wanted:
        logo = TAKES[name]()
        logo.save(KEPT[name])
        drawn.append((name, logo))
    out = "space-options.png" if wanted == "ABCD" else "space/some.png"
    print(mock.sheet(drawn, os.path.join(DEV, out)), [(n, l.width / D, l.height / D) for n, l in drawn])
