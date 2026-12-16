#!/usr/bin/env python3
"""Exports the shipped wordmark (ring.py, violet-3) as vector SVG, one group per letter.
Run in the claude box: python3 -B export.py   (patches ../../index.html and ../../404.html)
The O is left out; the page's live black hole canvas takes its place."""
import math, os, random, re, sys
from kit import Style, word, rgb, shape
from takes import arc

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.abspath(os.path.join(HERE, '..', '..'))
W, H = 200, 56
f2 = lambda v: ('%.2f' % v).rstrip('0').rstrip('.')
pts_d = lambda p: 'M' + 'L'.join('%s %s' % (f2(x), f2(y)) for x, y in p) + 'Z'
pts_s = lambda p: ' '.join('%s,%s' % (f2(x), f2(y)) for x, y in p)
hexc = lambda v: '#%06x' % v

thin = Style(h=18.5, t=4.3, b=3.7, r=5.6, a="square", e="joined")
big = Style(h=25, t=6.2, b=5.3, r=8.5, a="square", e="joined")
y0, y1 = 4.0, 25.5
one = word("UNSTABLE", thin, 15.0, 93.5, y0, 3.4, kern={7: -.4})
two = word("SANDBOX", big, 21.0, 100, y1, 2.8)
o = [i for i, l in enumerate(two) if l[0] == "O"][0]
ox, oy = two[o][3] + two[o][4] / 2, y1 + 12.5
low_letters = two[:o] + two[o + 1:]
# the cut is one straight line, y = 20.65 - 0.0726 x (a least-squares straightening of the old hand-set seam, at most 1 unit off it);
# logo-fx.js fires its beam along exactly this line
seam = [(-10, 21.376), (230, 3.952)]
slide = (-1.2, -1.05)
WAKE = (0xC080FF, 0x6B42C9, 0x3A2A90)

defs, groups = [], []
whole_letters = []
n = 0

def letter_defs(i, polys, holes):
    d = ''.join(pts_d(p) for p in polys + holes)
    defs.append('<path id="g%d" fill-rule="evenodd" d="%s"/>' % (i, d))
    defs.append('<clipPath id="c%d"><use href="#g%d" clip-rule="evenodd"/></clipPath>' % (i, i))
    defs.append('<mask id="h%d" maskUnits="userSpaceOnUse" x="-10" y="-10" width="%d" height="%d"><use href="#g%d" fill="#fff"/>'
                '<use href="#g%d" fill="#000" transform="translate(0 .5)"/></mask>' % (i, W + 20, H + 20, i, i))
    defs.append('<mask id="u%d" maskUnits="userSpaceOnUse" x="-10" y="-10" width="%d" height="%d"><use href="#g%d" fill="#fff"/>'
                '<use href="#g%d" fill="#000" transform="translate(0 -.5)"/></mask>' % (i, W + 20, H + 20, i, i))

def poly_clip(cid, edge, above, grow):
    """Clip polygon on one side of the seam; edge is the offset of the cut, grow widens it."""
    line = [(x, y + edge) for x, y in seam]
    if above:
        line = [(x, y + grow) for x, y in line]
        p = line + [(seam[-1][0], -20), (seam[0][0], -20)]
    else:
        line = [(x, y - grow) for x, y in line]
        p = line + [(seam[-1][0], 80), (seam[0][0], 80)]
    defs.append('<clipPath id="%s"><polygon points="%s"/></clipPath>' % (cid, pts_s(p)))

poly_clip('cuF', -0.4, True, 0)
poly_clip('cuO', -0.4, True, 0.55)
poly_clip('cbF', 0.4, False, 0)
poly_clip('cbO', 0.4, False, 0.55)
upper_seam = ' '.join('%s,%s' % (f2(x), f2(y - 0.4)) for x, y in seam)
lower_seam = ' '.join('%s,%s' % (f2(x), f2(y + 0.4)) for x, y in seam)

def stops(cid, y_a, y_b, ca, cb, shift=0.0):
    defs.append('<linearGradient id="%s" gradientUnits="userSpaceOnUse" x1="0" y1="%s" x2="0" y2="%s">'
                '<stop offset="0" style="stop-color:var(--%s)"/><stop offset="1" style="stop-color:var(--%s)"/></linearGradient>'
                % (cid, f2(y_a + shift), f2(y_b + shift), ca, cb))
stops('gtU', y0 + thin.h * .3, y0 + thin.h, 'top-a', 'top-b', -slide[1])
stops('gtB', y0 + thin.h * .3, y0 + thin.h, 'top-a', 'top-b')
stops('gb', y1 + big.h * .3, y1 + big.h, 'bot-a', 'bot-b')

def cut_lines(seam_pts):
    return ('<polyline class="gl1" points="%s"/><polyline class="gl2" points="%s"/><polyline class="gc" points="%s"/>'
            % (seam_pts, seam_pts, seam_pts))

for ch, polys, holes, left, wide in one:
    if ch == ':':
        continue
    letter_defs(n, polys, holes)
    ink = '<use href="#g%d" class="ink"/>' % n
    whole_letters.append(n)
    def piece(clipO, clipF, grad, seam_pts, tr):
        t = ' transform="translate(%s %s)"' % (f2(slide[0]), f2(slide[1])) if tr else ''
        return ('<g%s><g clip-path="url(#%s)">%s</g></g>' % (t, clipO, ink),
                '<g%s><g clip-path="url(#%s)"><use href="#g%d" style="fill:url(#%s)"/>'
                '<g clip-path="url(#c%d)">%s</g>'
                '<g mask="url(#h%d)"><rect class="lt-light" x="0" y="0" width="%d" height="%d"/></g></g></g>'
                % (t, clipF, n, grad, n, cut_lines(seam_pts), n, W, H))
    uo, uf = piece('cuO', 'cuF', 'gtU', upper_seam, True)
    bo, bf = piece('cbO', 'cbF', 'gtB', lower_seam, False)
    groups.append((left, 'u', '<g class="lt u" style="--i:%%d"><g class="lf"><g class="fl">%s%s%s%s</g></g></g>' % (uo, bo, uf, bf)))
    n += 1

for ch, polys, holes, left, wide in low_letters:
    letter_defs(n, polys, holes)
    body = ('<use href="#g%d" class="ink"/><use href="#g%d" style="fill:url(#gb)"/>'
            '<g mask="url(#h%d)"><rect class="lt-light" x="0" y="0" width="%d" height="%d"/></g>'
            '<g mask="url(#u%d)"><rect class="lt-under" x="0" y="0" width="%d" height="%d"/></g>') % (n, n, n, W, H, n, W, H)
    groups.append((left, 's', '<g class="lt s" style="--i:%%d;--j:%%%%d"><g class="lf"><g class="fl">%s</g></g></g>' % body))
    n += 1

lett, js = [], 0
for i, (x, kind, g) in enumerate(sorted(groups, key=lambda t: t[0])):
    # --j counts the SANDBOX letters only (the intro runs on those; UNSTABLE is always there)
    # the first four SANDBOX letters (S, A, N, D) carry class sd: the page's sand intro fills them in
    lett.append(g % i if kind == 'u' else ((g % i) % js).replace('class="lt s"', 'class="lt s sd"' if js < 4 else 'class="lt s"'))
    js += kind == 's'
lett = ''.join(lett)

# the word before the cut: whole, unshifted letters on top of the cut pieces. Hidden unless the page's script
# plays the carve intro (html.fxcarve); the clip rect is moved by that script as the beam passes.
defs.append('<clipPath id="cw"><rect x="-60" y="-20" width="360" height="100"/></clipPath>')
whole = '<g class="whole" clip-path="url(#cw)">%s</g>' % ''.join(
    '<g><use href="#g%d" class="ink"/><use href="#g%d" style="fill:url(#gtB)"/><g mask="url(#h%d)"><rect class="lt-light" x="0" y="0" width="%d" height="%d"/></g></g>' % (k, k, k, W, H)
    for k in whole_letters)

# trails and meteors (kit.trail / kit.meteor, as polygons)
def trail(head, tail, width, st, uid):
    (hx, hy), (tx, ty) = head, tail
    dx, dy = tx - hx, ty - hy
    length = math.hypot(dx, dy)
    nx, ny = -dy / length, dx / length
    left, right = [], []
    for i in range(33):
        u = i / 32
        w = width / 2 * (1 - u) ** 0.8
        left.append((hx + dx * u + nx * w, hy + dy * u + ny * w))
        right.append((hx + dx * u - nx * w, hy + dy * u - ny * w))
    defs.append('<linearGradient id="%s" gradientUnits="userSpaceOnUse" x1="%s" y1="%s" x2="%s" y2="%s">%s</linearGradient>' % (
        uid, f2(hx), f2(hy), f2(tx), f2(ty),
        ''.join('<stop offset="%s" stop-color="%s" stop-opacity="%s"/>' % (f2(s[0]), hexc(s[1]), f2(s[2])) for s in st)))
    return '<polygon points="%s" fill="url(#%s)"/>' % (pts_s(left + right[::-1]), uid)

def meteor(head, tail, r, seed, uid):
    x, y = head
    stone = (0x45307A, 0x8266C4, 0xD2B8FA, 0xFFE4D0)
    tails = (trail(head, tail, r * 1.9, [(0, WAKE[0], .9), (.5, WAKE[1], .5), (1, WAKE[2], 0)], uid + 'a') +
             trail(head, ((x + tail[0]) / 2, (y + tail[1]) / 2), r * .9,
                   [(0, 0xFFFFFF, 1), (.35, 0xFFC08A, .85), (1, 0xC060E0, 0)], uid + 'b'))
    out = []
    dx, dy = tail[0] - x, tail[1] - y
    nn = math.hypot(dx, dy)
    fx, fy = -dx / nn, -dy / nn
    rnd = random.Random(seed)
    k = 11
    pts = []
    for i in range(k):
        a = 2 * math.pi * (i + rnd.uniform(-.25, .25)) / k
        d = r * rnd.uniform(.74, 1.18)
        pts.append((x + d * math.cos(a), y + d * math.sin(a) * .88))
    ridge = [(x + (px - x) * rnd.uniform(.38, .62), y + (py - y) * rnd.uniform(.38, .62)) for px, py in pts]
    out.append('<polygon points="%s" fill="#1c1236"/>' % pts_s(pts))
    cid = uid + 'c'
    defs.append('<clipPath id="%s"><polygon points="%s"/></clipPath>' % (cid, pts_s(pts)))
    faces = []
    for i in range(k):
        j = (i + 1) % k
        faces += [[pts[i], pts[j], ridge[i]], [pts[j], ridge[j], ridge[i]], [ridge[i], ridge[j], (x, y)]]
    fs = ''
    for fc in faces:
        mx, my = sum(p[0] for p in fc) / 3 - x, sum(p[1] for p in fc) / 3 - y
        lit = min(1, max(0, .42 + (mx * fx + my * fy) / r * .62 - my / r * .15 + rnd.uniform(-.2, .2)))
        col = [sum(0 for _ in ())] * 0
        ramp = [0, .4, .72, 1]
        rgbs = [rgb(v) for v in stone]
        import numpy as np
        c3 = [float(np.interp(lit, ramp, [q[c] for q in rgbs])) for c in range(3)]
        fs += '<polygon points="%s" fill="#%02x%02x%02x"/>' % (pts_s(fc), *[int(v * 255 + .5) for v in c3])
    # burning leading edge, strongest on the side it flies toward
    mid = uid + 'm'
    p0 = (x + fx * r * .1, y + fy * r * .1)
    p1 = (x + fx * r * .8, y + fy * r * .8)
    defs.append('<linearGradient id="%sg" gradientUnits="userSpaceOnUse" x1="%s" y1="%s" x2="%s" y2="%s"><stop offset="0" stop-color="#000"/><stop offset="1" stop-color="#fff"/></linearGradient>'
                % (mid, f2(p0[0]), f2(p0[1]), f2(p1[0]), f2(p1[1])))
    defs.append('<mask id="%s" maskUnits="userSpaceOnUse" x="-10" y="-10" width="%d" height="%d"><rect width="%d" height="%d" fill="url(#%sg)"/></mask>' % (mid, W + 20, H + 20, W, H, mid))
    fs += ('<g mask="url(#%s)"><polygon points="%s" fill="none" stroke="#ff8a50" stroke-width="%s" stroke-linejoin="round"/>'
           '<polygon points="%s" fill="none" stroke="#fff2d8" stroke-width="%s" stroke-linejoin="round"/></g>'
           % (mid, pts_s(pts), f2(r * .52), pts_s(pts), f2(r * .24)))
    out.append('<g clip-path="url(#%s)">%s</g>' % (cid, fs))
    return tails, ''.join(out)

mx = one[-1][3] + one[-1][4] + 5.4
met = []
for k, yy in enumerate((y0 + 5.2, y0 + 14.8)):
    tails, rock = meteor((mx, yy), (mx + 15, yy - 9.9), 3.6, 12, 'mt%d' % k)
    streaks = ''.join(trail((mx + dx, yy + dy), (mx + dx + reach * .83, yy + dy - reach * .55), 0.8,
                            [(0, 0xFFE0C0, 1), (1, WAKE[0], .2)], 'tr%d%d' % (k, j))
                      for j, (dx, dy, reach) in enumerate(((2.5, 1.6, 9), (-.5, -3.6, 7))))
    org = 'transform-origin:%spx %spx' % (f2(mx), f2(yy))
    met.append('<g class="mt mt%d"><g class="tl" style="%s">%s</g><g class="ws" style="%s">%s</g><g class="rk" style="%s">%s</g></g>'
               % (k, org, tails, org, streaks, org, rock))
met = '<g class="cm">%s</g>' % ''.join(met)

def star(x, y, r, thin_=0.16):
    k = r * thin_
    p = [(x, y - r), (x + k, y - k), (x + r, y), (x + k, y + k), (x, y + r), (x - k, y + k), (x - r, y), (x - k, y - k)]
    return p
sp = []
for i, (x, y, r) in enumerate(((12, 11, 2.4), (188, 17, 1.9), (8, 44, 1.6), (193, 5, 1.3), (20, 3.5, 1.1))):
    sp.append('<polygon class="sp k%d" points="%s"/>' % (i % 3 + 1, pts_s(star(x, y, r))))
for x, y in ((5, 24), (15, 3), (195, 34), (182, 4), (17, 51)):
    sp.append('<circle class="dt" cx="%s" cy="%s" r=".55"/>' % (x, y))
spark = '<g class="sk">%s</g>' % ''.join(sp)

# diagonal glint across the lettering: crosses UNSTABLE, then SANDBOX
defs.append('<mask id="lm" maskUnits="userSpaceOnUse" x="-10" y="-10" width="%d" height="%d">%s</mask>' % (W + 20, H + 20, ''.join('<use href="#g%d" fill="#fff"/>' % i for i in range(n))))
defs.append('<clipPath id="cr1"><rect x="-60" y="-10" width="320" height="34"/></clipPath><clipPath id="cr2"><rect x="-60" y="24" width="320" height="40"/></clipPath>')
defs.append('<linearGradient id="gl1"><stop offset="0" stop-color="#b08cff" stop-opacity="0"/><stop offset=".5" stop-color="#b08cff" stop-opacity=".85"/><stop offset="1" stop-color="#b08cff" stop-opacity="0"/></linearGradient>')
defs.append('<linearGradient id="gl2"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".85"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>')
glint = ('<g class="gt" mask="url(#lm)"><g clip-path="url(#cr1)"><g transform="skewX(-25)"><rect class="gb gb1" x="0" y="-6" width="16" height="70" fill="url(#gl1)"/></g></g>'
         '<g clip-path="url(#cr2)"><g transform="skewX(-25)"><rect class="gb gb2" x="0" y="-6" width="16" height="70" fill="url(#gl2)"/></g></g></g>')

# the near arc of the ring, in front of the words (takes.spectrum_ring without its glow)
width, alpha = 0.95, 0.95
sw = []
for dr, colour, w, a in ((width * .55, 0xFF8A4C, .55, .95), (width * .25, 0xFFD890, .45, 1),
                         (-width * .5, 0x46C8FF, .55, .95), (-width * .85, 0x5A55E8, .5, .8), (0, 0xFFFFFF, .7, 1)):
    poly = arc(ox, oy + 1.5, 29 + dr, 5.2 + dr * .8, -13, 8, 172, width * w, 1.0)
    sw.append('<polygon points="%s" fill="%s" fill-opacity="%s"/>' % (pts_s(poly), hexc(colour), f2(a * alpha)))
swoosh = '<g class="sw">%s</g>' % ''.join(sw)

svg = ('<svg class="lm" viewBox="0 0 %d %d" aria-hidden="true" focusable="false"><defs>%s</defs>%s%s%s%s%s</svg>'
       % (W, H, ''.join(defs), spark, met, lett + whole, glint, swoosh))
open(os.path.join(HERE, 'logo.svg.frag'), 'w').write(svg)
hole = dict(left=ox / W * 100, top=oy / H * 100)
print(len(svg), 'hole', hole, 'meteor x', mx, file=sys.stderr)
for p in ('index.html', '404.html'):
    path = os.path.join(SITE, p)
    s = open(path).read()
    s = re.sub(r'<svg class="lm".*?</svg>', lambda m: svg, s, flags=re.S)
    open(path, 'w').write(s)
