"""Drawing tools for the space wordmarks. Everything is laid out in GUI pixels and rasterised fine."""
import math, random
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

D = 4    # texels to a GUI pixel
SS = 8   # samples to a texel, each way


class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.tw, self.th = w * D, h * D
        self.rgb = np.zeros((self.th, self.tw, 3))   # premultiplied
        self.a = np.zeros((self.th, self.tw))
        ys, xs = np.mgrid[0:self.th, 0:self.tw]
        self.x, self.y = (xs + 0.5) / D, (ys + 0.5) / D

    def mask(self, polys=(), holes=(), lines=()):
        """Coverage per texel of polygons, less holes; lines are (points, width)."""
        k = D * SS
        img = Image.new("L", (self.tw * SS, self.th * SS), 0)
        d = ImageDraw.Draw(img)
        for p in polys:
            d.polygon([(x * k, y * k) for x, y in p], fill=255)
        for pts, width in lines:
            d.line([(x * k, y * k) for x, y in pts], fill=255, width=max(1, int(width * k)), joint="curve")
        for p in holes:
            d.polygon([(x * k, y * k) for x, y in p], fill=0)
        return np.asarray(img.reduce(SS), float) / 255

    def paint(self, cover, colour, alpha=1.0, mode="over"):
        """colour is 0xRRGGBB or an (h, w, 3) array; cover is coverage per texel."""
        if isinstance(colour, int):
            colour = rgb(colour)
        c = np.broadcast_to(colour, self.rgb.shape)
        a = np.clip(cover * alpha, 0, 1)
        if mode == "atop":          # only where something is already drawn
            self.rgb = c * (a * self.a)[..., None] + self.rgb * (1 - a)[..., None]
            return
        if mode == "add":
            self.rgb = np.minimum(self.rgb + c * a[..., None], 1)
            self.a = np.maximum(self.a, np.minimum(1, self.a + a * (1 - self.a)))
            self.rgb = np.minimum(self.rgb, self.a[..., None])
            return
        self.rgb = c * a[..., None] + self.rgb * (1 - a)[..., None]
        self.a = a + self.a * (1 - a)

    def vgrad(self, stops):
        """A colour per texel from (y, 0xRRGGBB) stops."""
        ys = [s[0] for s in stops]
        out = np.stack([np.interp(self.y, ys, [rgb(s[1])[i] for s in stops]) for i in range(3)], -1)
        return out

    def hgrad(self, stops, lean=0.0):
        xs = [s[0] for s in stops]
        at = self.x + lean * self.y
        return np.stack([np.interp(at, xs, [rgb(s[1])[i] for s in stops]) for i in range(3)], -1)

    def edges(self, m):
        """Falls to nothing over the last m GUI pixels, so that no glow ends in a straight cut."""
        x = np.clip(np.minimum(self.x, self.w - self.x) / m, 0, 1)
        y = np.clip(np.minimum(self.y, self.h - self.y) / (m * .6), 0, 1)
        return x * x * (3 - 2 * x) * y * y * (3 - 2 * y)

    def soften_layer(self, r):
        self.a = ndimage.gaussian_filter(self.a, r * D)
        self.rgb = np.stack([ndimage.gaussian_filter(self.rgb[..., i], r * D) for i in range(3)], -1)

    def fade_new(self, before, keep):
        rgb0, a0 = before
        self.rgb = rgb0 + (self.rgb - rgb0) * keep[..., None]
        self.a = a0 + (self.a - a0) * keep

    def blur(self, cover, r):
        return ndimage.gaussian_filter(cover, r * D)

    def grow(self, cover, r):
        """Coverage widened by r GUI pixels, with a smooth edge."""
        dist = ndimage.distance_transform_edt(cover < 0.5) / D
        return np.clip((r - dist) * D + 0.5, 0, 1)

    def shadow(self, cover, grow=0.7, blur=0.9, alpha=0.8, colour=0x07041A, offset=(0.0, 0.6)):
        """A soft dark ground that holds pale shapes off a bright sky."""
        base = self.grow(cover, grow)
        base = ndimage.shift(base, (offset[1] * D, offset[0] * D), order=1)
        self.paint(self.blur(base, blur), colour, alpha)

    def image(self, soften=0.5):
        """The finished picture; a hair of blur keeps GUI scales that skip texels from stair-stepping."""
        a = ndimage.gaussian_filter(self.a, soften)
        p = np.stack([ndimage.gaussian_filter(self.rgb[..., i], soften) for i in range(3)], -1)
        out = np.where(a[..., None] > 1e-4, p / np.maximum(a, 1e-4)[..., None], 0)
        # the client's text shader throws away anything fainter than a tenth
        a = np.where(a < 0.1, 0, a)
        arr = np.dstack([np.clip(out, 0, 1), np.clip(a, 0, 1)])
        return Image.fromarray((arr * 255 + 0.5).astype(np.uint8), "RGBA")


def rgb(v):
    return np.array([(v >> 16) & 255, (v >> 8) & 255, v & 255], float) / 255


def shape(points, cut=False, steps=14):
    """A polygon whose corners (x, y, r) are rounded by r, or chamfered when cut."""
    out = []
    n = len(points)
    for i, p in enumerate(points):
        x, y = p[0], p[1]
        r = p[2] if len(p) > 2 else 0
        chamfer = cut if len(p) < 4 else p[3]
        if r <= 0:
            out.append((x, y))
            continue
        ends = []
        for j in (i - 1, (i + 1) % n):
            qx, qy = points[j][0], points[j][1]
            length = math.hypot(qx - x, qy - y)
            k = min(r, length) / length
            ends.append((x + (qx - x) * k, y + (qy - y) * k))
        (ax, ay), (bx, by) = ends
        if chamfer:
            out += ends
            continue
        for s in range(steps + 1):
            t = s / steps
            # a cubic close to a quarter circle
            c = 0.45
            c1 = (ax + (x - ax) * (1 - c), ay + (y - ay) * (1 - c))
            c2 = (bx + (x - bx) * (1 - c), by + (y - by) * (1 - c))
            u = 1 - t
            out.append(tuple(u ** 3 * a + 3 * u * u * t * b + 3 * u * t * t * cc + t ** 3 * e
                             for a, b, cc, e in zip((ax, ay), c1, c2, (bx, by))))
    return out


# ---------------------------------------------------------------- letters

class Style:
    def __init__(self, h, t, b, r=0.0, cut=False, gap=0.0, a="peak", e="joined", o=None):
        self.h, self.t, self.b, self.r, self.cut, self.gap = h, t, b, r, cut, gap
        self.a, self.e = a, e


def glyph(c, w, s):
    """(polygons, holes) of one capital w wide, its top left at the origin."""
    h, t, b, R, cut = s.h, s.t, s.b, s.r, s.cut
    ri = max(R - t * 0.8, min(R, 0.35))
    mid0, mid1 = (h - b) / 2, (h + b) / 2
    P = lambda pts: shape(pts, cut)
    if c == "U":
        return [P([(0, 0), (t, 0), (t, h - b, ri), (w - t, h - b, ri), (w - t, 0), (w, 0), (w, h, R), (0, h, R)])], []
    if c == "N":
        d = t * 1.12
        return [P([(0, h), (0, 0), (d, 0), (w - t, h - b * 1.35), (w - t, 0), (w, 0), (w, h), (w - d, h),
                   (t, b * 1.35), (t, h)])], []
    if c == "S":
        return [P([(w, 0), (w, b), (t, b, ri * .6), (t, mid0, ri * .6), (w, mid0, R), (w, h, R), (0, h), (0, h - b),
                   (w - t, h - b, ri * .6), (w - t, mid1, ri * .6), (0, mid1, R), (0, 0, R)])], []
    if c == "T":
        a, z = (w - t) / 2, (w + t) / 2
        return [P([(0, 0), (w, 0), (w, b), (z, b), (z, h), (a, h), (a, b), (0, b)])], []
    if c == "A":
        if s.a == "square":
            outer = P([(0, h), (0, 0, R), (w, 0, R), (w, h), (w - t, h), (w - t, mid1 + b * .3),
                       (t, mid1 + b * .3), (t, h)])
            return [outer], [P([(t, b, ri), (w - t, b, ri), (w - t, mid1 - b * .7), (t, mid1 - b * .7)])]
        flat = t * 1.25                      # the apex is a narrow flat
        left, right = (w - flat) / 2, (w + flat) / 2
        lean = left / h                      # x of the outer edge gained per unit of height
        leg = t * math.hypot(1, lean)
        edge = lambda y: left - lean * y     # outer left edge
        inner = lambda y: edge(y) + leg
        outer = [(0, h), (left, 0), (right, 0), (w, h), (w - leg, h)]
        if s.a == "chevron":                 # no crossbar, a slot instead
            top = (leg - left) / lean if lean else 0
            peak = max(b * 1.2, -top)
            outer += [(w / 2, (leg - (w / 2 - left)) / lean), (leg, h)]
            return [outer], []
        bar = h * 0.70
        outer += [(w - inner(bar + b * .5), bar + b * .5), (inner(bar + b * .5), bar + b * .5), (leg, h)]
        meet = (w / 2 - left - leg) / -lean  # where the inner edges cross
        top, low = max(b * 1.1, meet), bar - b * .5
        hole = [(max(inner(top), w / 2 - .01), top), (min(w - inner(top), w / 2 + .01), top), (w - inner(low), low),
                (inner(low), low)]
        if inner(top) < w / 2:
            hole = [(inner(top), top), (w - inner(top), top), (w - inner(low), low), (inner(low), low)]
        return [outer], [hole]
    if c == "B":
        n = w * 0.93
        br = min(R, h * .22)
        outer = P([(0, 0), (n, 0, br), (n, h * .47, br * .6), (n - t * .35, h * .5), (w, h * .53, br * .6),
                   (w, h, br), (0, h)])
        return [outer], [P([(t, b), (n - t, b, ri * .6), (n - t, mid0, ri * .6), (t, mid0)]),
                         P([(t, mid1), (w - t, mid1, ri * .6), (w - t, h - b, ri * .6), (t, h - b)])]
    if c == "L":
        return [P([(0, 0), (t, 0), (t, h - b, ri), (w, h - b), (w, h), (0, h, R)])], []
    if c == "E":
        if s.e == "bars":
            g = max(s.gap, b * .55)
            third = (h - 2 * g) / 3
            return [P([(0, 0, R), (w, 0), (w, b), (0, b)]), P([(0, mid0), (w * .9, mid0), (w * .9, mid1), (0, mid1)]),
                    P([(0, h - b), (w, h - b), (w, h), (0, h, R)])], []
        return [P([(0, 0, R), (w, 0), (w, b), (t, b, ri * .6), (t, mid0), (w * .9, mid0), (w * .9, mid1), (t, mid1),
                   (t, h - b, ri * .6), (w, h - b), (w, h), (0, h, R)])], []
    if c == "D":
        return [P([(0, 0), (w, 0, R), (w, h, R), (0, h)])], [P([(t, b), (w - t, b, ri), (w - t, h - b, ri),
                                                               (t, h - b)])]
    if c == "O":
        return [P([(0, 0, R), (w, 0, R), (w, h, R), (0, h, R)])], [
            P([(t, b, ri), (w - t, b, ri), (w - t, h - b, ri), (t, h - b, ri)])]
    if c == "X":
        d = t * 1.22
        m = w / 2
        q = h / 2 * (1 - d / w) if w else 0
        return [[(0, 0), (d, 0), (m, h / 2 - (h / 2) * d / (w - d)), (w - d, 0), (w, 0),
                 (m + d / 2, h / 2), (w, h), (w - d, h), (m, h / 2 + (h / 2) * d / (w - d)), (d, h), (0, h),
                 (m - d / 2, h / 2)]], []
    if c == ":":
        q = w
        return [P([(0, h * .2), (q, h * .2), (q, h * .2 + q), (0, h * .2 + q)]),
                P([(0, h * .86 - q), (q, h * .86 - q), (q, h * .86), (0, h * .86)])], []
    raise KeyError(c)


WIDTHS = {"U": 1.0, "N": 1.02, "S": .94, "T": .94, "A": 1.16, "B": .96, "L": .84, "E": .9, "D": 1.0, "O": 1.04,
          "X": 1.08, ":": None}


def word(text, s, width, x, y, gap, slant=0.0, kern=None, colon=None):
    """
    Sets a word centred on x with its top at y, each letter's (character, polygons, holes, left, wide).
    width is the wide of a U; kern adds to the space before the letter of that index.
    """
    kern = kern or {}
    wides = [(colon or s.t) if c == ":" else WIDTHS[c] * width for c in text]
    total = sum(wides) + gap * (len(text) - 1) + sum(kern.values())
    at = x - total / 2
    out = []
    for i, (c, w) in enumerate(zip(text, wides)):
        at += kern.get(i, 0)
        polys, holes = glyph(c, w, s)
        move = lambda p: [(px + at + slant * (s.h - py), py + y) for px, py in p]
        out.append((c, [move(p) for p in polys], [move(p) for p in holes], at, w))
        at += w + gap
    return out


def cover(canvas, letters):
    total = np.zeros((canvas.th, canvas.tw))
    for _, polys, holes, _, _ in letters:
        total = np.maximum(total, canvas.mask(polys, holes))
    return total


# ---------------------------------------------------------------- space

def star(canvas, x, y, r, colour=0xFFFFFF, alpha=1.0, thin=0.16):
    """A four point glint."""
    k = r * thin
    pts = [(x, y - r), (x + k, y - k), (x + r, y), (x + k, y + k), (x, y + r), (x - k, y + k), (x - r, y),
           (x - k, y - k)]
    canvas.paint(canvas.mask([pts]), colour, alpha)


def dot(canvas, x, y, r, colour=0xFFFFFF, alpha=1.0):
    d = np.hypot(canvas.x - x, canvas.y - y)
    canvas.paint(np.clip((r - d) * D + 0.5, 0, 1), colour, alpha)


def rock(canvas, x, y, r, seed, light=(-0.7, -0.7), dark=0x1C1436, lit=0x9C86D8, rim=None, squash=1.0, turn=0.0,
         ground=True):
    """A faceted fragment: an irregular outline fanned into flat faces, each shaded by where it looks."""
    rnd = random.Random(seed)
    n = rnd.randint(7, 9)
    pts = []
    for i in range(n):
        a = 2 * math.pi * (i + rnd.uniform(-.3, .3)) / n
        d = r * rnd.uniform(.68, 1.12)
        px, py = d * math.cos(a), d * math.sin(a) * squash
        pts.append((x + px * math.cos(turn) - py * math.sin(turn), y + px * math.sin(turn) + py * math.cos(turn)))
    core = (x + rnd.uniform(-.25, .25) * r, y + rnd.uniform(-.25, .25) * r)
    whole = canvas.mask([pts])
    if ground:
        canvas.shadow(whole, grow=0.35, blur=0.5, alpha=0.6)
    canvas.paint(whole, dark)
    lx, ly = light
    norm = math.hypot(lx, ly)
    for i in range(n):
        p, q = pts[i], pts[(i + 1) % n]
        mx, my = (p[0] + q[0]) / 2 - x, (p[1] + q[1]) / 2 - y
        facing = (mx * lx + my * ly) / (math.hypot(mx, my) * norm + 1e-9)
        k = min(1, max(0, 0.5 + 0.55 * facing + rnd.uniform(-.12, .12)))
        colour = rgb(dark) * (1 - k) + rgb(lit) * k
        canvas.paint(canvas.mask([[core, p, q]]) * (whole > 0), colour)
        if rim is not None and facing < -0.5:
            canvas.paint(canvas.mask(lines=[([p, q], 0.35)]) * whole, rim, 0.9)


def trail(canvas, head, tail, width, stops, alpha=1.0, bend=0.0):
    """A tapering wake from head to tail; stops are (share of the way, 0xRRGGBB, alpha)."""
    (hx, hy), (tx, ty) = head, tail
    dx, dy = tx - hx, ty - hy
    length = math.hypot(dx, dy)
    nx, ny = -dy / length, dx / length
    left, right = [], []
    for i in range(33):
        u = i / 32
        w = width / 2 * (1 - u) ** 0.8
        cx = hx + dx * u + nx * bend * math.sin(math.pi * u)
        cy = hy + dy * u + ny * bend * math.sin(math.pi * u)
        left.append((cx + nx * w, cy + ny * w))
        right.append((cx - nx * w, cy - ny * w))
    m = canvas.mask([left + right[::-1]])
    u = np.clip(((canvas.x - hx) * dx + (canvas.y - hy) * dy) / length ** 2, 0, 1)
    at = [s[0] for s in stops]
    colour = np.stack([np.interp(u, at, [rgb(s[1])[i] for s in stops]) for i in range(3)], -1)
    a = np.interp(u, at, [s[2] for s in stops])
    canvas.paint(m * a, colour, alpha)


def noise(canvas, seed, scale, octaves=4):
    rng = np.random.default_rng(seed)
    out = np.zeros((canvas.th, canvas.tw))
    amp, total = 1.0, 0.0
    for o in range(octaves):
        cell = max(1.0, scale * D / 2 ** o)
        grid = rng.random((int(canvas.th / cell) + 4, int(canvas.tw / cell) + 4))
        out += amp * ndimage.zoom(grid, cell, order=3)[:canvas.th, :canvas.tw]
        total += amp
        amp *= 0.55
    return out / total


def meteor(canvas, head, tail, r, seed, turn=0.0, stone=(0x150D2A, 0x35265C, 0x75589E, 0xE0A0A8),
           wake=(0xC080FF, 0x6B42C9, 0x3A2A90), ground=True):
    """A cratered rock with its leading face burning; with a tail it also leaves a wake."""
    x, y = head
    if tail is not None:
        trail(canvas, head, tail, r * 1.9, [(0, wake[0], .9), (.5, wake[1], .5), (1, wake[2], 0)])
        trail(canvas, head, ((x + tail[0]) / 2, (y + tail[1]) / 2), r * .9,
              [(0, 0xFFFFFF, 1), (.35, 0xFFC08A, .85), (1, 0xC060E0, 0)])
        dx, dy = tail[0] - x, tail[1] - y
    else:
        dx, dy = 1.0, -0.36
    n = math.hypot(dx, dy)
    fx, fy = -dx / n, -dy / n            # the way it flies
    canvas.paint(np.exp(-(((canvas.x - x - fx * r * .4) ** 2 + (canvas.y - y - fy * r * .4) ** 2) / (r * r))),
                 0xFF9A66, 0.75)
    rnd = random.Random(seed)
    n = 11
    pts = []
    for i in range(n):
        a = 2 * math.pi * (i + rnd.uniform(-.25, .25)) / n + turn
        d = r * rnd.uniform(.74, 1.18)
        pts.append((x + d * math.cos(a), y + d * math.sin(a) * .88))
    body = canvas.mask([pts])
    if ground:
        canvas.shadow(body, grow=0.3, blur=0.5, alpha=0.7)
    canvas.paint(body, 0x1C1236)
    # broken stone: a ridge of inner corners, each face lit by how far it looks forward
    ridge = [(x + (px - x) * rnd.uniform(.38, .62), y + (py - y) * rnd.uniform(.38, .62)) for px, py in pts]
    faces = []
    for i in range(n):
        j = (i + 1) % n
        faces += [[pts[i], pts[j], ridge[i]], [pts[j], ridge[j], ridge[i]], [ridge[i], ridge[j], (x, y)]]
    for f in faces:
        mx, my = sum(p[0] for p in f) / 3 - x, sum(p[1] for p in f) / 3 - y
        lit = min(1, max(0, .42 + (mx * fx + my * fy) / r * .62 - my / r * .15 + rnd.uniform(-.2, .2)))
        colour = np.array([np.interp(lit, [0, .4, .72, 1], [rgb(v)[c] for v in stone]) for c in range(3)])
        canvas.paint(canvas.mask([f]) * (body > 0), colour)
    # the burning edge
    front = ((canvas.x - x) * fx + (canvas.y - y) * fy) / r          # 1 at the leading edge
    dist = ndimage.distance_transform_edt(body > 0.5) / D
    burn = body * np.clip(front - 0.1, 0, 1) * 1.5
    canvas.paint(burn * np.clip(1 - dist / (r * .26), 0, 1), 0xFF8A50, 1.0)
    canvas.paint(burn * np.clip(1 - dist / (r * .12), 0, 1), 0xFFF2D8, 1.0)
