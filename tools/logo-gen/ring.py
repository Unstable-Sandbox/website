"""The shipped logo: two-colour words, D's black hole, the slice and the meteor colon, at three levels of detail."""
import os
import numpy as np
from PIL import Image
from scipy import ndimage
import mock
from kit import Canvas, Style, D, word, cover, trail, star, dot, meteor
from takes import disc, black_hole, spectrum_ring
from clean import edge, meteor as plain_meteor, INK

VIOLET = dict(top=(0xFFFFFF, 0xE9E4FF), bottom=(0xB183FF, 0x8E58EE), light=0xE2D2FF, under=0x6B3FD0,
              cut=(0xA45CFF, 0xFFE6FF), wake=(0xC080FF, 0x6B42C9, 0x3A2A90))
CYAN = dict(top=(0xFFFFFF, 0xEAF2FF), bottom=(0x78E4FF, 0x36B6F0), light=0xE4FBFF, under=0x2A78D0,
            cut=(0x35B8FF, 0xE4FBFF), wake=(0x70D0FF, 0x3A6CD0, 0x2A2A90))


def draw(pair, level):
    c = Canvas(200, 56)
    thin = Style(h=18.5, t=4.3, b=3.7, r=5.6, a="square", e="joined")
    big = Style(h=25, t=6.2, b=5.3, r=8.5, a="square", e="joined")
    y0, y1 = 4.0, 25.5
    one = word("UNSTABLE", thin, 15.0, 93.5, y0, 3.4, kern={7: -.4})
    two = word("SANDBOX", big, 21.0, 100, y1, 2.8)
    o = [i for i, l in enumerate(two) if l[0] == "O"][0]
    ox, oy = two[o][3] + two[o][4] / 2, y1 + 12.5
    whole, low = cover(c, one), cover(c, two[:o] + two[o + 1:])

    disc(c, ox, oy)

    # the break rises across the upper word, between the bars of the letters; the half above has slid back
    seam = [(x + 10, y + y0 - 2.4) for x, y in
            ((-20, 18.6), (28, 16.4), (60, 15.0), (98, 10.4), (146, 7.9), (220, 4.0))]
    xs, ys = [p[0] for p in seam], [p[1] for p in seam]
    line = np.interp(c.x, xs, ys)
    above = whole * np.clip((line - c.y - 0.4) * D + .5, 0, 1)
    below = whole * np.clip((c.y - line - 0.4) * D + .5, 0, 1)
    slide = (-1.2, -1.05)          # x, y
    upper = ndimage.shift(above, (slide[1] * D, slide[0] * D), order=1)

    edge(c, np.maximum(upper, below), INK, 0.55)
    edge(c, low, INK, 0.55)
    for part, (head, foot), y, h in ((upper, pair["top"], y0, thin.h), (below, pair["top"], y0, thin.h),
                                     (low, pair["bottom"], y1, big.h)):
        c.paint(part, c.vgrad([(y + h * .3, head), (y + h, foot)]))
        if level > 1:
            c.paint(np.clip(part - ndimage.shift(part, (2, 0), order=1), 0, 1), pair["light"], 0.9)
    if level > 2:
        c.paint(np.clip(low - ndimage.shift(low, (-2, 0), order=1), 0, 1), pair["under"], 0.9)

    top_seam = [(x + slide[0], y + slide[1] - 0.4) for x, y in seam]
    low_seam = [(x, y + 0.4) for x, y in seam]
    glow, core = pair["cut"]
    for part, pts in ((upper, top_seam), (below, low_seam)):
        near = np.abs(c.y - np.interp(c.x, [p[0] for p in pts], [p[1] for p in pts]))
        if level == 1:
            c.paint(part * np.clip((0.75 - near) * D + .5, 0, 1), glow)
        else:
            c.paint(part * np.clip(1 - near / 1.7, 0, 1), glow, 0.95)
            c.paint(part * np.clip(1 - near / 0.7, 0, 1), core)

    black_hole(c, ox, oy, ground=False)
    spectrum_ring(c, ox, oy + 1.5, 29, 5.2, -13, 8, 172, 0.95, taper=1.0, alpha=0.95, glow=False)

    x = one[-1][3] + one[-1][4] + 5.4
    for y in (y0 + 5.2, y0 + 14.8):
        if level == 1:
            plain_meteor(c, x, y, 3.6, pair["wake"][1])
            continue
        meteor(c, (x, y), (x + 15, y - 9.9), 3.6, 12, stone=(0x45307A, 0x8266C4, 0xD2B8FA, 0xFFE4D0),
               wake=pair["wake"], ground=False)
        if level > 2:
            for dx, dy, reach in ((2.5, 1.6, 9), (-.5, -3.6, 7)):
                trail(c, (x + dx, y + dy), (x + dx + reach * .83, y + dy - reach * .55), 0.8,
                      [(0, 0xFFE0C0, 1), (1, pair["wake"][0], .2)])

    if level > 1:
        star(c, 12, 11, 2.4)
        star(c, 188, 17, 1.9)
    if level > 2:
        for x, y, r in ((8, 44, 1.6), (193, 5, 1.3), (20, 3.5, 1.1)):
            star(c, x, y, r)
        for x, y in ((5, 24), (15, 3), (195, 34), (182, 4), (17, 51)):
            dot(c, x, y, 0.55, 0xCFD8FF, 0.9)
    return c.image(soften=0.45)


SHOWN = (("1 LIGHT", "violet-1", VIOLET, 1), ("2 MIDDLE (SHIPPED)", "violet-2", VIOLET, 2),
         ("3 RICH", "violet-3", VIOLET, 3), ("2 IN CYAN", "cyan-2", CYAN, 2))

if __name__ == "__main__":
    blocks = []
    for title, name, pair, level in SHOWN:
        logo = draw(pair, level)
        kept = os.path.join(mock.DEV, "wordmark-ring-%s.png" % name)
        if name == "violet-2":
            kept = os.path.join(mock.tab.ROOT, "src/main/resources/tab/wordmark.png")
        logo.save(kept)
        one = os.path.join(mock.HERE, "one.png")
        mock.sheet([(title, logo)], one)
        blocks.append(Image.open(one).copy())
        os.remove(one)
    w, h = blocks[0].size
    out = Image.new("RGB", (w * 2 + 24, h * 2 + 24))
    for i, block in enumerate(blocks):
        out.paste(block, ((i % 2) * (w + 24), (i // 2) * (h + 24)))
    out.save(os.path.join(mock.DEV, "space-ring.png"))
    print(out.size)
