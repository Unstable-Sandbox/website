"""The flat round, kept for comparison (ring.py ships): flat letters in two colours, the black hole, the slice and the meteor colon."""
import math, os, random
import numpy as np
from scipy import ndimage
import kit, mock
from kit import Canvas, Style, D, rgb, word, cover, trail, star

W, H = 180, 51
INK = 0x0C0720


def edge(c, m, colour, r):
    """A hard outline r GUI pixels wide, measured four times finer than a texel so that it stays smooth."""
    up = ndimage.zoom(m, 4, order=1) > 0.5
    dist = ndimage.distance_transform_edt(~up) / (4 * D)
    a = np.clip((r - dist) * 4 * D + 0.5, 0, 1)
    a = a.reshape(c.th, 4, c.tw, 4).mean((1, 3))
    c.paint(a, colour)


def disc(c, x, y, r):
    return np.clip((r - np.hypot(c.x - x, c.y - y)) * D + .5, 0, 1)


def black_hole(c, x, y):
    """The hole with its one ring: amber outside, white hot, then cyan inside."""
    R = 12.8
    edge(c, disc(c, x, y, R + .45), INK, 0.5)
    r = np.hypot(c.x - x, c.y - y)
    c.paint(disc(c, x, y, R + .45), 0xFF7A48)
    for at, colour in ((R - .2, 0xFFD27A), (R - .85, 0xFFFFFF), (R - 1.8, 0x58D4FF), (R - 2.45, 0x4A48D8)):
        c.paint(disc(c, x, y, at), colour)
    c.paint(disc(c, x, y, R - 3.0), 0x03010A)


def meteor(c, x, y, r, wake, seed=12):
    """Take A's meteor, faceted with a burning face, without its haze."""
    fx, fy = -0.834, 0.552               # the way it flies
    tail = (x - fx * 12.5, y - fy * 12.5)
    rnd = random.Random(seed)
    n = 11
    pts = []
    for i in range(n):
        a = 2 * math.pi * (i + rnd.uniform(-.25, .25)) / n
        d = r * rnd.uniform(.82, 1.14)
        pts.append((x + d * math.cos(a), y + d * math.sin(a) * .9))
    body = c.mask([pts])
    trail(c, (x, y), tail, r * 1.9, [(0, wake, 1), (.55, wake, .85), (1, wake, .25)])
    trail(c, (x, y), ((x + tail[0]) / 2, (y + tail[1]) / 2), r * .95,
          [(0, 0xFFFFFF, 1), (.5, 0xFFD9B0, 1), (1, 0xFFD9B0, .3)])
    edge(c, body, INK, 0.5)
    stone = (0x45307A, 0x8266C4, 0xD2B8FA, 0xFFE4D0)
    c.paint(body, stone[1])
    ridge = [(x + (px - x) * rnd.uniform(.38, .62), y + (py - y) * rnd.uniform(.38, .62)) for px, py in pts]
    for i in range(n):
        j = (i + 1) % n
        for f in ([pts[i], pts[j], ridge[i]], [pts[j], ridge[j], ridge[i]], [ridge[i], ridge[j], (x, y)]):
            mx, my = sum(p[0] for p in f) / 3 - x, sum(p[1] for p in f) / 3 - y
            lit = min(1, max(0, .42 + (mx * fx + my * fy) / r * .62 - my / r * .15 + rnd.uniform(-.2, .2)))
            colour = np.array([np.interp(lit, [0, .4, .72, 1], [rgb(v)[k] for v in stone]) for k in range(3)])
            c.paint(c.mask([f]) * (body > 0), colour)
    front = ((c.x - x) * fx + (c.y - y) * fy) / r
    inside = ndimage.distance_transform_edt(body > 0.5) / D
    burn = body * np.clip(front - 0.1, 0, 1) * 1.5
    c.paint(burn * np.clip(1 - inside / (r * .3), 0, 1), 0xFF8A50)
    c.paint(burn * np.clip(1 - inside / (r * .13), 0, 1), 0xFFF2D8)


def draw(top, bottom, seam_colour, wake, rims=(INK, INK), stars=False):
    """top and bottom are each the colour at the head and at the foot of a word; rims its outline."""
    c = Canvas(W, H)
    mid = W / 2
    thin = Style(h=18.5, t=4.3, b=3.7, r=5.6, a="square", e="joined")
    big = Style(h=25, t=6.2, b=5.3, r=8.5, a="square", e="joined")
    y0, y1 = 2.4, 24.2
    one = word("UNSTABLE", thin, 15.0, mid - 6.5, y0, 3.4, kern={7: -.4})
    two = word("SANDBOX", big, 21.0, mid, y1, 2.8)
    o = [i for i, l in enumerate(two) if l[0] == "O"][0]
    ox, oy = two[o][3] + two[o][4] / 2, y1 + 12.5
    whole, low = cover(c, one), cover(c, two[:o] + two[o + 1:])

    # the break rises across the upper word; the half above it has slid back along it
    # placed to run between the bars of the letters, so that the cut leaves no slivers
    seam = [(x + mid - 90, y) for x, y in ((-20, 18.6), (28, 16.4), (60, 15.0), (98, 10.4), (146, 7.9), (220, 4.0))]
    xs, ys = [p[0] for p in seam], [p[1] for p in seam]
    line = np.interp(c.x, xs, ys)
    above = whole * np.clip((line - c.y - 0.4) * D + .5, 0, 1)
    below = whole * np.clip((c.y - line - 0.4) * D + .5, 0, 1)
    slide = (-1.2, -1.05)          # x, y
    upper = ndimage.shift(above, (slide[1] * D, slide[0] * D), order=1)

    edge(c, np.maximum(upper, below), rims[0], 0.55)
    edge(c, low, rims[1], 0.55)
    for part, (head, foot), y, h in ((upper, top, y0, thin.h), (below, top, y0, thin.h), (low, bottom, y1, big.h)):
        c.paint(part, c.vgrad([(y + h * .3, head), (y + h, foot)]))
    top_seam = [(x + slide[0], y + slide[1] - 0.4) for x, y in seam]
    low_seam = [(x, y + 0.4) for x, y in seam]
    for part, pts in ((upper, top_seam), (below, low_seam)):
        near = np.interp(c.x, [p[0] for p in pts], [p[1] for p in pts])
        c.paint(part * np.clip((0.75 - np.abs(c.y - near)) * D + .5, 0, 1), seam_colour)

    black_hole(c, ox, oy)

    x = one[-1][3] + one[-1][4] + 5.4
    for y in (y0 + 5.2, y0 + 14.8):
        meteor(c, x, y, 3.6, wake)

    if stars:
        star(c, 7, 9, 2.4)
        star(c, W - 6, 20, 1.8)
    return c.image(soften=0.45)


PAIRS = {
    "violet": ("1 WHITE / VIOLET", dict(top=(0xFFFFFF, 0xEEEAFF), bottom=(0xB183FF, 0x9560F5), seam_colour=0xA56BFF,
                                        wake=0x9560F5)),
    "purple": ("2 LAVENDER / PURPLE", dict(top=(0xDCCBFF, 0xC9B2FF), bottom=(0x6E35D0, 0x55249F),
                                           seam_colour=0x7A40DC, wake=0x7A40DC, rims=(INK, 0xE4D8FF))),
    "cyan": ("3 WHITE / CYAN", dict(top=(0xFFFFFF, 0xEEF2FF), bottom=(0x6FE0FF, 0x3DBDF5), seam_colour=0x3DBDF5,
                                    wake=0x4A8CF0, stars=True)),
    "orange": ("4 VIOLET / ORANGE", dict(top=(0xC2A0FF, 0xA77BF8), bottom=(0xFFAD55, 0xFF8A3C),
                                         seam_colour=0xFF9A48, wake=0x8A55E8)),
}
CHOSEN = "violet"

if __name__ == "__main__":
    drawn = []
    for name, (title, colours) in PAIRS.items():
        logo = draw(**colours)
        kept = os.path.join(mock.DEV, "wordmark-clean-%s.png" % name)
        if name == CHOSEN:
            kept = os.path.join(mock.DEV, "wordmark-clean-violet.png")
        logo.save(kept)
        drawn.append((title, logo))
    print(mock.sheet(drawn, os.path.join(mock.DEV, "space-clean.png")))
