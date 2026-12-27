"""Thirty little moving scenes for the screen in the middle of the table.  They follow the music.

Each one is a function that draws a whole picture:  scene(p, t, L, b)
    p  a Pen: p.w and p.h are the size, and it draws circles, lines, boxes and shapes
    t  the time in seconds
    L  eight levels from 0 to 1, low notes to high notes
    b  1 on a beat, fading to 0
To add one, write the function and put it in VISUALS at the bottom."""
import math

import pygame

TAU = math.tau
sin, cos = math.sin, math.cos
_colors = {}


def rgb(c):
    if isinstance(c, tuple):
        return c
    if c not in _colors:
        _colors[c] = tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))
    return _colors[c]


def mix(a, b, t):
    a, b, t = rgb(a), rgb(b), min(1.0, max(0.0, t))
    return tuple(int(x + (y - x) * t) for x, y in zip(a, b))


def hue(h, light=1.0, grey=0.0):
    """A colour of the rainbow; h goes round once from 0 to 1."""
    parts = (min(1, max(0, abs((h + k) % 1 * 6 - 3) - 1)) for k in (0, 2 / 3, 1 / 3))
    return tuple(int(255 * light * (v + (1 - v) * grey)) for v in parts)


def rnd(n):
    """Always the same 'random' number, 0 to 1, for the same n."""
    return sin(n * 12.9898 + 4.1) * 43758.5453 % 1


def lev(L, x):
    """The level at x, from 0 (lowest notes) to 1 (highest)."""
    x = min(.9999, max(0, x)) * 7
    i = int(x)
    return L[i] + (L[i + 1] - L[i]) * (x - i)


class Pen:
    def __init__(self, surface, k):
        self.s, self.k = surface, k
        self.w, self.h = surface.get_width() / k, surface.get_height() / k

    def done(self):
        pass

    def fill(self, c):
        self.s.fill(rgb(c))

    def circle(self, c, x, y, r, line=0):
        if r * self.k >= .5:
            pygame.draw.circle(self.s, rgb(c), (x * self.k, y * self.k), r * self.k, max(1, round(line * self.k)) if line else 0)

    def rect(self, c, x, y, w, h, round_=0):
        k = self.k
        if w > 0 and h > 0:
            left, top = round(x * k), round(y * k)
            pygame.draw.rect(self.s, rgb(c), (left, top, max(1, round((x + w) * k) - left), max(1, round((y + h) * k) - top)),
                             border_radius=int(round_ * k))

    def line(self, c, x0, y0, x1, y1, width=1):
        k = self.k
        pygame.draw.line(self.s, rgb(c), (x0 * k, y0 * k), (x1 * k, y1 * k), max(1, round(width * k)))

    def poly(self, c, pts, line=0):
        pygame.draw.polygon(self.s, rgb(c), [(x * self.k, y * self.k) for x, y in pts], max(1, round(line * self.k)) if line else 0)

    def path(self, c, pts, width=1):
        for a, b in zip(pts, pts[1:]):
            self.line(c, *a, *b, width)

    def sky(self, top, bottom, to=None, bands=8):
        """A sky that changes colour in steps, like a painted cartoon."""
        to = to or self.h
        for i in range(bands):
            self.rect(mix(top, bottom, i / (bands - 1)), 0, to * i / bands, self.w, to / bands + 1)


class PhonePen(Pen):
    """In the phone apps: collects the whole picture and hands it over in one go, which is far quicker."""
    def __init__(self, surface, k):
        super().__init__(surface, k)
        self.todo = []

    def fill(self, c):
        self.todo.append("r%d,%d,%d,0,0,%.1f,%.1f,0" % (*rgb(c), self.w, self.h))

    def circle(self, c, x, y, r, line=0):
        if r > 0:
            self.todo.append("c%d,%d,%d,%.1f,%.1f,%.1f,%.1f" % (*rgb(c), x, y, r, line))

    def rect(self, c, x, y, w, h, round_=0):
        if w > 0 and h > 0:
            self.todo.append("r%d,%d,%d,%.1f,%.1f,%.1f,%.1f,%.1f" % (*rgb(c), x, y, w, h, round_))

    def line(self, c, x0, y0, x1, y1, width=1):
        self.todo.append("l%d,%d,%d,%.1f,%.1f,%.1f,%.1f,%.1f" % (*rgb(c), width, x0, y0, x1, y1))

    def path(self, c, pts, width=1):
        self.todo.append("l%d,%d,%d,%.1f," % (*rgb(c), width) + ",".join(["%.1f,%.1f" % q for q in pts]))

    def poly(self, c, pts, line=0):
        self.todo.append("p%d,%d,%d,%.1f," % (*rgb(c), line) + ",".join(["%.1f,%.1f" % q for q in pts]))

    def done(self):
        pygame.paint(self.s, ";".join(self.todo), self.k)


# ---------------------------------------------------------------- the scenes
def bars(p, t, L, b):
    p.fill("#0a0f24")
    n = max(10, int(p.w / 13))
    step = p.w / n
    for i in range(n):
        v = lev(L, i / (n - 1)) * (.82 + .18 * sin(t * 7 + i * 2.1))
        rows = int(v * p.h / 9)
        for j in range(int(p.h / 9)):
            on = j <= rows
            c = hue(.42 - .42 * j * 9 / p.h) if on else "#18224a"
            p.rect(c, i * step + 1.5, p.h - 8 - j * 9, step - 3, 7, 1.5)


def wave(p, t, L, b):
    p.fill("#04160f")
    for i in range(1, 8):
        p.line("#0b3324", 0, p.h * i / 8, p.w, p.h * i / 8, .6)
        p.line("#0b3324", p.w * i / 8, 0, p.w * i / 8, p.h, .6)
    for c, k, width in (("#0f6b44", .7, 4), ("#7dffb8", 1, 1.6)):
        pts = []
        for i in range(37):
            x = i / 36
            a = sum(L[j] * sin(x * (5 + j * 5.3) + t * (5 + j * 1.7)) / (1.3 + j * .35) for j in range(6))
            pts.append((x * p.w, p.h / 2 + a * k * p.h * .19 * sin(math.pi * x)))
        p.path(c, pts, width)


def sunset(p, t, L, b):
    mid = p.h * .56
    p.sky("#1b0b3a", "#ff5a7a", mid, 9)
    r = p.h * (.33 + .03 * b)
    p.circle("#ffd24a", p.w / 2, mid - r * .25, r)
    for i in range(5):
        p.rect(mix("#d0406f", "#ff5a7a", i / 4), p.w / 2 - r, mid - r * .1 - i * r * .19, r * 2, 1 + (4 - i) * .8)
    n = 14
    pts = [(0, mid)] + [(p.w * i / n, mid - 4 - lev(L, abs(i / n - .5) * 2) * p.h * .2 * (.5 + rnd(i))) for i in range(n + 1)] + [(p.w, mid)]
    p.poly("#2a0f4e", pts)
    p.rect("#160a30", 0, mid, p.w, p.h - mid)
    for i in range(-9, 10):
        p.line("#ff4fb0", p.w / 2 + i * 7, mid, p.w / 2 + i * p.w * .17, p.h, 1)
    for i in range(7):
        z = ((i + t * 1.1) % 7) / 7
        p.line(mix("#7a2a9a", "#5ce8ff", z), 0, mid + (p.h - mid) * z * z, p.w, mid + (p.h - mid) * z * z, .6 + z * 1.4)


def starfield(p, t, L, b):
    p.fill("#05060f")
    for i in range(70):
        z = (rnd(i) - t * (.16 + .12 * L[1])) % 1
        a, r = rnd(i + 200) * TAU, (.05 + rnd(i + 90)) * p.w * .16
        d = r / (z + .06)
        far = r / (z + .1)
        x, y = p.w / 2 + cos(a) * d, p.h / 2 + sin(a) * d
        c = mix("#20306a", ("#ffffff", "#9fd8ff", "#ffd9a0")[i % 3], 1 - z)
        p.line(c, p.w / 2 + cos(a) * far, p.h / 2 + sin(a) * far, x, y, .6 + (1 - z) * 1.8)
    p.circle(mix("#1b2a6a", "#ffffff", .3 + b * .7), p.w / 2, p.h / 2, 2 + b * 4)


def vinyl(p, t, L, b):
    p.sky("#5a2f1c", "#3a1c12", bands=5)
    x, y, r = p.w * .45, p.h * .52, min(p.h * .45, p.w * .4)
    p.circle("#1c0f0a", x, y + 2, r + 4)
    p.circle("#121016", x, y, r)
    for i in range(6):
        p.circle(mix("#26222e", "#8a7ab0", lev(L, i / 5) * .8), x, y, r * (.94 - i * .09), .8)
    for i in range(2):                  # the light turning on it
        a = t * 3.5 + i * math.pi
        p.poly("#3a3546", [(x, y), (x + cos(a) * r * .95, y + sin(a) * r * .95), (x + cos(a + .22) * r * .95, y + sin(a + .22) * r * .95)])
    p.circle("#e8433a", x, y, r * (.33 + .03 * b))
    a = t * 3.5
    p.circle("#ffd24a", x + cos(a) * r * .2, y + sin(a) * r * .2, r * .06)
    p.circle("#fff6e0", x, y, r * .05)
    ax, ay = x + r * 1.12, y - r * .8
    p.path("#d8dce6", [(ax, ay), (ax + r * .03, y + r * .2), (x + r * .72, y + r * .42)], 2.4)
    p.circle("#a8b0c0", ax, ay, r * .12)
    for i in range(4):
        v = L[i * 2]
        p.rect("#ffb04a", p.w - 7 - i * 6, p.h - 6 - v * p.h * .4, 4, v * p.h * .4 + 2, 1)


def cassette(p, t, L, b):
    p.fill("#2c8c94")
    for i in range(-2, 9):
        x = (i * 26 + t * 10) % (p.w + 60) - 40
        p.poly("#37a2a8", [(x, 0), (x + 13, 0), (x - 13, p.h), (x - 26, p.h)])
    w, h = min(p.w * .8, p.h * 1.35), min(p.h * .82, p.w * .56)
    x, y = (p.w - w) / 2, (p.h - h) / 2 - b * 1.5
    p.rect("#101820", x - 2, y - 2, w + 4, h + 4, 7)
    p.rect("#f4ead2", x, y, w, h, 6)
    for i, c in enumerate(("#e8433a", "#f59a2c", "#f7d04a")):
        p.rect(c, x, y + h * (.12 + i * .08), w, h * .08)
    p.rect("#17202c", x + w * .15, y + h * .42, w * .7, h * .34, 5)
    for k, side in enumerate((.32, .68)):
        cx, cy, r = x + w * side, y + h * .59, h * .13
        full = .5 + .5 * sin(t * .05 + k * math.pi)
        p.circle("#5a3a2a", cx, cy, r * (1.05 + .3 * full))
        p.circle("#f4ead2", cx, cy, r * .85)
        for j in range(6):
            a = -t * 3 + j * TAU / 6
            p.line("#17202c", cx + cos(a) * r * .4, cy + sin(a) * r * .4, cx + cos(a) * r * .8, cy + sin(a) * r * .8, 2)
    for i in range(12):
        v = lev(L, i / 11)
        p.rect(mix("#3a9a6a", "#e8433a", v), x + w * (.16 + i * .057), y + h * .95 - v * h * .14, w * .04, v * h * .14 + 1)


def boombox(p, t, L, b):
    p.sky("#ff8a5a", "#ffd08a", bands=5)
    w, h = min(p.w * .92, p.h * 1.9), min(p.h * .7, p.w * .5)
    x, y = (p.w - w) / 2, p.h - h - 5
    p.path("#20222c", [(x + w * .12, y + 2), (x + w * .12, y - h * .2), (x + w * .88, y - h * .2), (x + w * .88, y + 2)], 4)
    p.rect("#20222c", x - 1.5, y - 1.5, w + 3, h + 3, 6)
    p.rect("#c8cdd8", x, y, w, h, 5)
    r = min(h * .36, w * .2)
    for i, side in enumerate((.2, .8)):
        cx, cy, v = x + w * side, y + h * .58, L[0] * .5 + b * .5
        p.circle("#20222c", cx, cy, r + 2)
        p.circle("#4a4f60", cx, cy, r)
        p.circle("#14161e", cx, cy, r * (.68 + .1 * v))
        p.circle("#8a90a4", cx, cy, r * (.26 + .1 * v))
        for j in range(2):
            wide = (t * 26 + j * 14) % 28
            if v > .3:
                p.circle(mix("#ffe6a8", "#ffc07a", wide / 28), cx, cy - r * .1, r + 3 + wide, .8)
    p.rect("#17202c", x + w * .38, y + h * .3, w * .24, h * .34, 2)
    for i in range(8):
        v = L[i]
        p.rect(hue(.45 - v * .45), x + w * (.39 + i * .0285), y + h * (.62 - v * .28), w * .02, h * v * .28 + 1)
    for i in range(5):
        p.rect("#e8433a" if i == int(t * 2) % 5 else "#5a6072", x + w * (.385 + i * .048), y + h * .76, w * .036, h * .09, 1)
    p.rect("#5a6072", x + w * .1, y + h * .1, w * .8, h * .05, 1)
    p.rect("#e8433a", x + w * (.12 + .7 * (.5 + .5 * sin(t * .2))), y + h * .06, 2.5, h * .13)


def city(p, t, L, b):
    p.sky("#0c1036", "#6a3a7a", bands=7)
    p.circle("#ffe9b0", p.w * .8, p.h * .2, p.h * .09)
    n = max(7, int(p.w / 20))
    w = p.w / n
    for i in range(n):
        p.rect("#231d4e", i * w - 4, p.h * (.5 - .22 * rnd(i + 40)), w + 1, p.h)
    for i in range(n):
        v = lev(L, i / (n - 1))
        floors = 7
        top = p.h * (.42 + .28 * rnd(i + 3))
        p.rect("#0e0e26", i * w + 1, top, w - 2, p.h - top)
        step = (p.h - top) / floors
        for f in range(floors):
            for c in range(3):
                on = (floors - f) / floors <= v + .06 or rnd(i * 31 + f * 7 + c + int(t / 4)) > .86
                p.rect(("#ffd86a", "#ff9ad0", "#8fe8ff")[(i + c) % 3] if on else "#1c1c40", i * w + 3 + c * (w - 5) / 3, top + 2.5 + f * step,
                       (w - 5) / 3 - 1.5, step - 3)


def rain(p, t, L, b):
    p.sky("#12263a", "#2f6a7a", bands=6)
    water = p.h * .62
    p.rect("#0f3444", 0, water, p.w, p.h - water)
    for i in range(34):
        fall = (rnd(i) + t * (1.1 + rnd(i + 9) * .5)) % 1
        x, y = rnd(i + 60) * p.w * 1.1 - fall * 6, fall * p.h
        p.line("#8fd0e0", x, y, x - 1.6, y + 6 + 4 * L[6], .8)
    for i in range(9):
        age = (rnd(i + 5) + t * .7) % 1
        turn = int(rnd(i + 5) + t * .7)
        x, y = rnd(i * 7 + turn) * p.w, water + 4 + rnd(i * 13 + turn) * (p.h - water - 8)
        r = age * (6 + 10 * L[i % 8])
        _ring(p, mix("#c8f4ff", "#0f3444", age), x, y, r, r * .36)
    x = p.w * .5
    y = water + 2 + sin(t * 1.3) * 1.5
    p.poly("#1f7a4a", [(x - 22, y), (x - 12, y - 4), (x + 12, y - 4), (x + 22, y), (x + 10, y + 5), (x - 10, y + 5)])
    s = 1 + .25 * b
    for a in (-.9, -.45, 0, .45, .9):
        p.poly("#ff9ac8", [(x, y - 1), (x + sin(a - .22) * 11 * s, y - cos(a - .22) * 11 * s - 1), (x + sin(a) * 15 * s, y - cos(a) * 15 * s - 1),
                           (x + sin(a + .22) * 11 * s, y - cos(a + .22) * 11 * s - 1)])
    p.circle("#ffe27a", x, y - 3, 2.4)


def _ring(p, c, x, y, rx, ry, width=.9):
    pts = [(x + cos(i * TAU / 14) * rx, y + sin(i * TAU / 14) * ry) for i in range(15)]
    p.path(c, pts, width)


def aurora(p, t, L, b):
    p.sky("#050b22", "#0f2a44", bands=6)
    for i in range(26):
        p.circle("#cfe4ff", rnd(i) * p.w, rnd(i + 50) * p.h * .6, .5 + .5 * rnd(i + 3) * (1 + sin(t * 3 + i)))
    n = 26
    for k, (c, high) in enumerate((("#2a5ac8", .34), ("#7a3ad0", .27), ("#2fe0a0", .22))):
        for i in range(n):
            x = i / (n - 1)
            y = p.h * (high + .1 * sin(x * 5 + t * .6 + k * 1.7) + .05 * sin(x * 11 - t * .9 + k))
            tall = p.h * (.14 + .34 * lev(L, (x + k * .3) % 1))
            for j in range(4):
                p.rect(mix("#0f2a44", c, (4 - j) / 4.4), x * p.w - p.w / n * .5, y + tall * j / 4, p.w / n + .8, tall / 4 + .6)
    pts = [(0, p.h)] + [(p.w * i / 9, p.h * (.86 - .17 * rnd(i + 11))) for i in range(10)] + [(p.w, p.h)]
    p.poly("#04101c", pts)
    for i in range(9):
        x = (i + .5) * p.w / 9
        h = 9 + 9 * rnd(i + 70)
        p.poly("#020810", [(x - 5, p.h), (x, p.h * .97 - h), (x + 5, p.h)])


def fireworks(p, t, L, b):
    p.sky("#070a26", "#2a1a4e", bands=6)
    for i in range(5):
        life = 1.7
        turn, age = divmod(t + i * .37, life)
        seed = i * 17 + turn * 5
        x, y = p.w * (.12 + .76 * rnd(seed)), p.h * (.14 + .34 * rnd(seed + 1))
        age /= life
        c = hue(rnd(seed + 2), 1, .25)
        if age < .3:
            z = age / .3
            p.line("#ffe6a8", x, p.h - (p.h - y) * z, x, p.h - (p.h - y) * z + 7 * (1 - z), 1.2)
        else:
            z = (age - .3) / .7
            r = p.h * (.2 + .24 * lev(L, i / 4)) * (1 - (1 - z) ** 3)
            for j in range(14):
                a = j * TAU / 14 + seed
                for q in (1, .62):
                    px, py = x + cos(a) * r * q, y + sin(a) * r * q + z * z * 9
                    p.circle(mix(c, "#070a26", z ** 2), px, py, 1.7 * (1 - z * .6))
            if z < .12:
                p.circle("#ffffff", x, y, 5)
    for i in range(12):
        h = p.h * (.07 + .1 * rnd(i + 30))
        p.rect("#0a0618", i * p.w / 12, p.h - h, p.w / 12 + 1, h)


def lava(p, t, L, b):
    p.sky("#2a0a3a", "#7a1a4a", bands=5)
    n = 11
    for layer, (c, grow) in enumerate((("#ff5a2c", 1.0), ("#ffa03a", .72), ("#ffe06a", .4))):
        for i in range(n):
            v = lev(L, i / (n - 1))
            y = p.h * (.5 + .46 * sin(t * (.25 + .22 * rnd(i)) + i * 2.4))
            x = p.w * (.5 + .42 * sin(i * 1.9 + .3 * sin(t * .3 + i)))
            p.circle(c, x, y, (p.h * (.07 + .07 * rnd(i + 8)) + p.h * .07 * v) * grow)
    p.rect("#ff5a2c", 0, p.h - 5 - 4 * L[0], p.w, 12, 3)
    p.rect("#ff5a2c", 0, -6, p.w, 9 + 3 * L[1], 3)


def koi(p, t, L, b):
    p.fill("#0f5a6a")
    for i in range(8):
        p.circle("#126677", rnd(i) * p.w, rnd(i + 20) * p.h, 9 + 9 * rnd(i + 6))
    for i in range(3):
        z = (t * .5 + i / 3) % 1
        _ring(p, mix("#7fd8e0", "#0f5a6a", z), p.w / 2, p.h / 2, z * p.w * .5, z * p.h * .55)
    for i in range(4):
        a = t * (.5 + .12 * i + .1 * L[2]) * (1 if i % 2 else -1) + i * 1.7
        way = 1 if i % 2 else -1
        rx, ry = p.w * (.2 + .06 * i), p.h * (.2 + .055 * i)
        pts = []
        for j in range(8):
            q = a - way * j * .13
            sway = sin(t * 6 + i - j * .8) * j * .32
            pts.append((p.w / 2 + cos(q) * (rx + sway), p.h / 2 + sin(q) * (ry + sway)))
        body = ("#ff7a2c", "#fff4ea", "#e8323a", "#ffc84a")[i]
        size = 1 + .25 * b
        for j, r in reversed(list(enumerate((3.4, 4.4, 4.6, 4, 3.2, 2.2, 1.4, 2.6)))):
            p.circle(body if j not in (2, 3) or i == 3 else ("#fff4ea", "#ff5a2c", "#fff4ea")[i], *pts[j], r * size)
    for i, (x, y) in enumerate(((.12, .2), (.9, .78), (.85, .15))):
        p.circle("#2f9a5a", x * p.w, y * p.h, 10)
        p.poly("#0f5a6a", [(x * p.w, y * p.h), (x * p.w + 11, y * p.h - 4), (x * p.w + 11, y * p.h + 3)])
    p.circle("#ff9ac8", .12 * p.w - 3, .2 * p.h, 3)


def petals(p, t, L, b):
    p.sky("#1c1f55", "#e07aa8", bands=8)
    p.circle("#fff0c8", p.w * .72, p.h * .34, p.h * (.2 + .015 * b))
    p.path("#3a1c2a", [(-2, p.h * .2), (p.w * .2, p.h * .24), (p.w * .42, p.h * .15), (p.w * .62, p.h * .2)], 3)
    p.path("#3a1c2a", [(p.w * .2, p.h * .24), (p.w * .32, p.h * .4)], 2)
    for i in range(13):
        x, y = p.w * (.02 + .05 * i), p.h * (.2 + .06 * sin(i * 1.4)) + (p.h * .1 if i % 4 == 2 else 0)
        p.circle("#ffc2da" if i % 2 else "#ff9ac0", x, y, 4.5 + 2.5 * lev(L, i / 12))
    for i in range(26):
        fall = (rnd(i) + t * (.1 + .07 * rnd(i + 4))) % 1
        x = (rnd(i + 33) + t * .05 + .05 * sin(t * 1.6 + i)) % 1.1 * p.w - 4
        a = t * 2 + i
        s = 2.6 + 1.4 * L[i % 8]
        y = fall * (p.h + 10) - 5
        p.poly("#ffe0ec" if i % 3 else "#ff9ac0", [(x + cos(a) * s, y + sin(a) * s), (x - sin(a) * s * .5, y + cos(a) * s * .5),
                                                 (x - cos(a) * s, y - sin(a) * s), (x + sin(a) * s * .5, y - cos(a) * s * .5)])


def ocean(p, t, L, b):
    p.sky("#ffb87a", "#ff6f91", p.h * .5, 6)
    p.circle("#fff2b8", p.w * .5, p.h * .4, p.h * (.17 + .02 * b))
    for i in range(3):
        x = (p.w * (.2 + i * .3) + t * 5) % (p.w + 20) - 10
        y = p.h * (.13 + .07 * i)
        f = sin(t * 6 + i) * 2.4
        p.path("#5a2a4a", [(x - 5, y - f), (x, y), (x + 5, y - f)], 1.2)
    for k, c in enumerate(("#3f7ac8", "#2f5fb0", "#234a96", "#173574")):
        base = p.h * (.5 + .13 * k)
        pts = [(0, p.h)]
        for i in range(17):
            x = i / 16
            pts.append((x * p.w, base - (2 + 11 * L[k * 2]) * (.5 + .5 * sin(x * (9 - k) + t * (1 + .35 * k) * (1 if k % 2 else -1) + k))))
        p.poly(c, pts + [(p.w, p.h)])
        p.path(mix(c, "#ffffff", .45), pts[1:], 1)


def campfire(p, t, L, b):
    p.sky("#070b1f", "#1c2a4a", bands=6)
    for i in range(22):
        p.circle("#dfe8ff", rnd(i) * p.w, rnd(i + 9) * p.h * .6, .4 + .5 * rnd(i + 2))
    for i in range(8):
        x = (i + .3) * p.w / 8
        p.poly("#0a1424", [(x - 12, p.h * .86), (x, p.h * (.36 + .2 * rnd(i))), (x + 12, p.h * .86)])
    x, y = p.w / 2, p.h * .84
    p.rect("#141a14", 0, y, p.w, p.h)
    for r, c in ((.62, "#2a2418"), (.44, "#3f2e18")):
        _blob(p, c, x, y + 3, p.h * r * (1 + .1 * b), p.h * .1)
    for a in (-1, 1):
        p.line("#5a3420", x - a * 15, y + 5, x + a * 13, y - 1, 5)
    for k, (c, wide, high) in enumerate((("#e8432c", 15, .5), ("#ff9a2c", 10, .36), ("#ffe27a", 5.5, .22))):
        pts = [(x - wide, y)]
        for i in range(9):
            u = i / 8
            v = lev(L, abs(u - .5) * 2)
            tall = sin(math.pi * u) * (.6 + .5 * v) * (1 + .22 * sin(t * 9 + i * 2.2 + k))
            pts.append((x - wide + 2 * wide * u + sin(t * 5 + u * 6) * 1.6, y - p.h * high * tall))
        p.poly(c, pts + [(x + wide, y)])
    for i in range(12):
        z = (rnd(i) + t * (.35 + .2 * rnd(i + 5))) % 1
        p.circle(mix("#ffd86a", "#7a2a1a", z), x + sin(i * 5 + t * 2) * (4 + 14 * z), y - 8 - z * p.h * .75, 1.3 * (1 - z) + .3)


def _blob(p, c, x, y, rx, ry):
    p.poly(c, [(x + cos(i * TAU / 18) * rx, y + sin(i * TAU / 18) * ry) for i in range(18)])


def disco(p, t, L, b):
    p.fill("#170a2e")
    floor = p.h * .66
    for j in range(3):
        for i in range(8):
            y0, y1 = floor + (p.h - floor) * (j / 3) ** 1.2, floor + (p.h - floor) * ((j + 1) / 3) ** 1.2
            spread0, spread1 = 1 + j * .3, 1.3 + j * .3
            f = lambda q, s: p.w / 2 + (q / 8 - .5) * p.w * s
            v = L[(i * 3 + j * 5 + int(t * 2)) % 8]
            p.poly(hue((i * .13 + j * .2 + t * .1) % 1, .25 + .75 * v), [(f(i, spread0) + .6, y0), (f(i + 1, spread0) - .6, y0), (f(i + 1, spread1) - .6, y1 - .8), (f(i, spread1) + .6, y1 - .8)])
    x, y, r = p.w / 2, p.h * .27, p.h * .17
    for i in range(9):
        a = t * .5 + i * TAU / 9
        p.poly(mix("#170a2e", hue(i / 9), .24 + .3 * b), [(x, y), (x + cos(a) * p.w, y + sin(a) * p.w), (x + cos(a + .13) * p.w, y + sin(a + .13) * p.w)])
    p.line("#cfd4e6", x, 0, x, y - r, 1)
    p.circle("#2a2a44", x, y, r + 1.2)
    p.circle("#9aa4c4", x, y, r)
    for j in range(-3, 4):
        wide = math.sqrt(max(0, 1 - (j / 3.6) ** 2)) * r
        for i in range(6):
            u = ((i + t * 1.2) % 6) / 6
            px = x - cos(u * math.pi) * wide
            c = mix("#6a749a", "#ffffff", rnd(i * 5 + j * 11 + int(t * 5)))
            s = r * .2 * (.35 + .65 * sin(u * math.pi))
            p.rect(c, px - s / 2, y + j * r * .27 - r * .1, s, r * .2)


def piano(p, t, L, b):
    p.sky("#1a1030", "#3a1f5a", bands=6)
    top, n = p.h * .6, 14
    w = p.w / n
    for i in range(n):
        v = lev(L, i / (n - 1))
        down = v > .55
        p.rect("#0e0a18", i * w, top, w, p.h - top)
        p.rect(hue(i / n * .8, 1, .45) if down else "#fff8ec", i * w + .7, top + (2 if down else 0), w - 1.4, p.h - top - (1 if down else 3), 1.5)
        for j in range(3):              # notes float up from the keys
            z = (rnd(i * 3 + j) + t * .32) % 1
            if v * .9 + .1 > rnd(i * 3 + j + int(rnd(i * 3 + j) + t * .32) * 7):
                x, y = (i + .5) * w + sin(t * 2 + i + j) * 2.4, top - 3 - z * top
                c = mix(hue(i / n * .8, 1, .3), "#1a1030", z)
                p.circle(c, x, y, 2.3)
                p.line(c, x + 2, y, x + 2, y - 7, 1)
    for i in range(n):
        if i % 7 not in (2, 6):
            v = lev(L, (i + .5) / (n - 1))
            p.rect(hue(i / n * .8, .7) if v > .75 else "#16121e", (i + .68) * w, top, w * .62, (p.h - top) * .6, 1)


def tiles(p, t, L, b):
    p.sky("#14604e", "#0c3f34", bands=5)
    n = max(6, int(p.w / 21))
    w = min(18, p.w / n - 2.5)
    h = w * 1.34
    step = p.w / n
    for i in range(n):
        v = lev(L, i / (n - 1))
        x, y = (i + .5) * step - w / 2, p.h - h - 6 - v * (p.h - h - 14)
        p.rect("#0a3128", x + 1, p.h - 6, w, 4, 2)
        p.rect("#16241f", x - 1, y - 1, w + 2, h + 4.5, 3)
        p.rect("#e08a2c", x, y + 2, w, h + 1, 2.5)
        p.rect("#fffaf0", x, y, w, h, 2.5)
        cx, cy, kind_ = x + w / 2, y + h / 2, i % 5
        if kind_ == 0:
            for c, r in (("#2458a8", .36), ("#fffaf0", .26), ("#d8323c", .17)):
                p.circle(c, cx, cy, w * r)
        elif kind_ == 1:
            for d in (-1, 0, 1):
                p.rect("#1f8a4a", cx + d * w * .27 - w * .07, cy - h * .3, w * .14, h * .6, 1)
        elif kind_ == 2:
            p.rect("#d8323c", cx - w * .3, cy - h * .16, w * .6, h * .3, 1)
            p.rect("#fffaf0", cx - w * .2, cy - h * .09, w * .4, h * .15)
            p.rect("#d8323c", cx - w * .05, cy - h * .34, w * .1, h * .7)
        elif kind_ == 3:
            for a, q, c in ((-1, -1, "#2458a8"), (1, -1, "#1f8a4a"), (-1, 1, "#1f8a4a"), (1, 1, "#2458a8"), (0, 0, "#d8323c")):
                p.circle(c, cx + a * w * .24, cy + q * h * .24, w * .14)
        else:
            p.rect("#3a6ab8", x + w * .16, y + h * .13, w * .68, h * .74, 1)
            p.rect("#fffaf0", x + w * .26, y + h * .21, w * .48, h * .58)


def kaleidoscope(p, t, L, b):
    p.fill("#120a26")
    x, y, R = p.w / 2, p.h / 2, math.hypot(p.w, p.h) / 2
    for ring in range(5, 0, -1):
        n, r = 12, R * ring / 5 * (1 + .08 * b)
        v = L[ring]
        turn = t * (.2 if ring % 2 else -.2)
        for i in range(n):
            a = turn + i * TAU / n
            d = TAU / n * (.32 + .4 * v)
            c = hue((ring * .17 + (i % 3) * .11 + t * .05) % 1, .45 + .5 * v, .15)
            q = r * (.42 + .2 * sin(t * .8 + ring))
            p.poly(c, [(x + cos(a) * q * .5, y + sin(a) * q * .5), (x + cos(a - d) * r * .76, y + sin(a - d) * r * .76), (x + cos(a) * r, y + sin(a) * r),
                       (x + cos(a + d) * r * .76, y + sin(a + d) * r * .76)])
    p.circle("#fff6e0", x, y, 4 + 5 * b)


def tunnel(p, t, L, b):
    p.fill("#08041a")
    x, y = p.w / 2, p.h / 2
    for i in range(13, 0, -1):
        z = ((i - t * 2.2) % 13) / 13
        r = 4 + (1 - z) ** 2.2 * p.w * .75
        a, n = t * .5 + z * 2.5, 6
        v = L[i % 8]
        c = mix("#08041a", hue((z * .6 + t * .08) % 1), (1 - z) * (.45 + .55 * v))
        sway = z * 8
        p.poly(c, [(x + sin(t) * sway + cos(a + j * TAU / n) * r, y + cos(t * .8) * sway + sin(a + j * TAU / n) * r) for j in range(n)], 1 + (1 - z) * 4)


def galaxy(p, t, L, b):
    p.fill("#060518")
    x, y = p.w / 2, p.h / 2
    for i in range(24):
        p.circle("#5a6aa0", rnd(i + 300) * p.w, rnd(i + 400) * p.h, .6)
    for r in (5, 4, 3, 2, 1):
        _blob(p, mix("#ffe8b8", "#1a1040", r / 6), x, y, p.h * .05 * r * (1 + .15 * b), p.h * .032 * r * (1 + .15 * b))
    for i in range(110):
        arm, u = i % 3, (i / 110) ** .8
        a = arm * TAU / 3 + u * 5.2 - t * (.5 - .2 * u) + (rnd(i) - .5) * .5
        r = u * p.w * .52
        v = lev(L, u)
        p.circle(mix(("#ffb0d8", "#9fc8ff", "#d0a8ff")[arm], "#ffffff", v * .6), x + cos(a) * r, y + sin(a) * r * min(1, p.h / p.w + .2) * .8, .7 + 1.5 * v * rnd(i + 7))


def fireflies(p, t, L, b):
    p.sky("#0a1a2a", "#143a34", bands=5)
    for i in range(14):
        x = rnd(i + 80) * p.w
        p.path("#0c2a22", [(x, p.h), (x + sin(t + i) * 3, p.h * .8), (x + 6 * sin(i) + sin(t + i) * 5, p.h * (.6 + .2 * rnd(i)))], 1.6)
    w, h = min(p.w * .36, p.h * .62), p.h * .72
    x, y = (p.w - w) / 2, p.h - h - 4
    p.rect("#8fb8c0", x - 1.4, y + h * .12, w + 2.8, h * .88 + 1.4, 10)
    p.rect("#1c4844", x, y + h * .13, w, h * .87, 9)
    p.rect("#c89a5a", x + w * .1, y, w * .8, h * .14, 3)
    for i in range(20):
        inside = i < 13
        a, c = t * (.5 + .4 * rnd(i)) + i * 2.4, t * (.7 + .3 * rnd(i + 4)) + i
        if inside:
            fx, fy = p.w / 2 + sin(a) * w * .38, y + h * .57 + cos(c) * h * .34
        else:
            fx, fy = p.w * (.5 + .48 * sin(a * .5 + i)), p.h * (.4 + .34 * cos(c * .6))
        v = L[i % 8] * (.6 + .4 * sin(t * 4 + i))
        p.circle(mix("#1c4844" if inside else "#10302e", "#ffe86a", .1 + .32 * v), fx, fy, 3 + 4 * v)
        p.circle(mix("#8a8a3a", "#fffbd0", v + b * .3), fx, fy, 1.4 + .8 * v)
    p.line("#cfe8ea", x + w * .12, y + h * .26, x + w * .12, y + h * .8, 1.4)


def lanterns(p, t, L, b):
    p.sky("#0d1030", "#4a2a5a", bands=6)
    for i in range(16):
        p.circle("#ffe9b0", rnd(i + 5) * p.w, rnd(i + 25) * p.h * .5, .5)
    for i in sorted(range(11), key=lambda i: rnd(i + 2)):
        near = .45 + .75 * rnd(i + 2)
        z = (rnd(i + 14) + t * .045 * near) % 1.25
        x, y = p.w * (.06 + .088 * i) + sin(t * .8 + i * 2) * 4, p.h * (1.12 - z)
        v = lev(L, i / 10)
        w, h = 8.5 * near, 11 * near
        p.circle(mix("#33204c", "#ff9a3a", .2 + .3 * v), x, y, w * (1.15 + .2 * v))
        p.poly(mix("#c8502c", "#ffd86a", .25 + .6 * v), [(x - w * .62, y - h * .6), (x + w * .62, y - h * .6), (x + w * .5, y + h * .6), (x - w * .5, y + h * .6)])
        p.rect("#fff2b0", x - w * .2, y + h * .2, w * .4, h * .34, 1)
        p.line("#7a2a1a", x - w * .5, y + h * .6, x + w * .5, y + h * .6, 1.3)
    pts = [(0, p.h)] + [(p.w * i / 8, p.h * (.93 - .08 * sin(i * 1.3))) for i in range(9)] + [(p.w, p.h)]
    p.poly("#0a0a1e", pts)


def code(p, t, L, b):
    p.fill("#03100a")
    cols = max(9, int(p.w / 11))
    w, rows = p.w / cols, int(p.h / 9)
    for i in range(cols):
        v = lev(L, i / (cols - 1))
        head = (rnd(i) * 2 + t * (.35 + .4 * rnd(i + 9))) % 1.6 * rows
        for j in range(rows):
            d = head - j
            if 0 <= d < 9:
                c = "#e8ffe8" if d < 1 else mix("#2aff7a", "#03100a", d / 9 - v * .35)
                kind_ = int(rnd(i * 13 + j * 7 + int(t * 3 + rnd(j)) * 3) * 5)
                x, y = i * w + w * .2, j * 9 + 1.5
                if kind_ in (0, 1, 3):
                    p.line(c, x, y + 1, x + 6, y + 1, 1)
                if kind_ in (0, 2, 4):
                    p.line(c, x + 3, y, x + 3, y + 6, 1)
                if kind_ in (1, 2):
                    p.line(c, x, y + 5.5, x + 6, y + 5.5, 1)
                if kind_ in (3, 4):
                    p.line(c, x + 5.5, y, x + 1, y + 6, 1)


def heartbeat(p, t, L, b):
    p.fill("#1a0610")
    for i in range(1, 12):
        p.line("#38101f", p.w * i / 12, 0, p.w * i / 12, p.h, .6)
    for i in range(1, 7):
        p.line("#38101f", 0, p.h * i / 7, p.w, p.h * i / 7, .6)
    s = p.h * (.2 + .06 * b)
    x, y = p.w / 2, p.h * .42
    pts = []
    for i in range(24):
        a = i * TAU / 24
        pts.append((x + s * 1.02 * sin(a) ** 3, y - s * (.81 * cos(a) - .31 * cos(2 * a) - .13 * cos(3 * a) - .06 * cos(4 * a))))
    p.poly(mix("#c8203c", "#ff5a78", b), pts)
    p.circle("#ffb0c0", x - s * .42, y - s * .35, s * .13)
    line, head = [], (t * .45) % 1
    for i in range(49):
        u = i / 48
        beat = (u * 3) % 1
        spike = {8: -.28, 9: .9, 10: -.45, 5: .16}.get(int(beat * 16), 0) * (.35 + .75 * L[int(u * 3)])
        line.append((u * p.w, p.h * (.8 - .22 * spike)))
    for i, (q, r) in enumerate(zip(line, line[1:])):
        gone = (head - i / 48) % 1
        p.line(mix("#ff7a90", "#38101f", gone * 1.1), *q, *r, 1.8)
    p.circle("#ffffff", head * p.w, line[int(head * 48)][1], 2.2)


def train(p, t, L, b):
    p.sky("#141c4a", "#8a4a7a", bands=7)
    p.circle("#ffe9b8", p.w * .24, p.h * .22, p.h * .1)
    for k, (c, speed, base) in enumerate((("#3a2f6a", 6, .56), ("#2a2454", 14, .68))):
        pts = [(0, p.h)]
        for i in range(15):
            u = i / 14 * p.w
            pts.append((u, p.h * (base - .07 * sin((u + t * speed) * .045 + k * 2) - .05 * sin((u + t * speed) * .11))))
        p.poly(c, pts + [(p.w, p.h)])
    for i in range(6):
        x = (i * p.w / 5 - t * 46) % (p.w * 1.2) - 10
        p.line("#14122e", x, p.h * .4, x, p.h * .8, 1.6)
        p.line("#14122e", x - 6, p.h * .45, x + 6, p.h * .45, 1.2)
    p.rect("#14122e", 0, p.h * .86, p.w, p.h)
    n, w = 4, p.w * .27
    for i in range(n):
        x, y = p.w * .5 - n * w / 2 + i * w + sin(t * .4) * 8, p.h * .6 - abs(sin(t * 7 + i)) * 1.2 * (.4 + b)
        p.rect("#0c0b20", x - 1, y - 1, w - 1, p.h * .24 + 2, 3)
        p.rect("#e8433a", x, y, w - 3, p.h * .24, 3)
        p.rect("#fff0d0", x, y + p.h * .165, w - 3, p.h * .03)
        for j in range(4):
            v = lev(L, (i * 4 + j) / 15)
            p.rect(mix("#7a5a3a", "#fff0a0", .2 + v), x + 3 + j * (w - 8) / 4, y + p.h * .045, (w - 8) / 4 - 2, p.h * .09, 1)
        for j in (.22, .72):
            p.circle("#0c0b20", x + w * j, y + p.h * .25, p.h * .035)
    p.line("#8a90a8", 0, p.h * .885, p.w, p.h * .885, 1.4)


def snowglobe(p, t, L, b):
    p.sky("#2a3a7a", "#8aa8e0", bands=5)
    r = min(p.h * .43, p.w * .4)
    x, y = p.w / 2, p.h * .46
    p.poly("#7a4a2a", [(x - r * .8, p.h - 2), (x - r * .62, y + r * .78), (x + r * .62, y + r * .78), (x + r * .8, p.h - 2)])
    p.circle("#eaf4ff", x, y, r + 1.6)
    p.circle("#1c2c5e", x, y, r)
    _blob(p, "#eef6ff", x, y + r * .62, r * .76, r * .24)
    for side, s in ((-.45, .8), (.5, .65)):
        for j in range(3):
            q = r * .3 * s * (1 - j * .22)
            p.poly("#1f8a5a", [(x + side * r - q, y + r * (.55 - j * .2 * s)), (x + side * r, y + r * (.55 - j * .2 * s) - q * 1.3), (x + side * r + q, y + r * (.55 - j * .2 * s))])
    hx, hy, q = x + r * .02, y + r * .55, r * .22
    p.rect("#d8323c", hx - q, hy - q * 1.3, q * 2, q * 1.3)
    p.poly("#fffaf0", [(hx - q * 1.3, hy - q * 1.2), (hx, hy - q * 2.3), (hx + q * 1.3, hy - q * 1.2)])
    p.rect(mix("#8a5a2a", "#ffe27a", .3 + .7 * b), hx - q * .35, hy - q * .95, q * .7, q * .7)
    for i in range(34):
        z = (rnd(i) + t * (.12 + .1 * rnd(i + 3))) % 1
        d = (rnd(i + 50) * 2 - 1 + .15 * sin(t * 1.5 + i)) * .9
        yy = z * 2 - 1
        if d * d + yy * yy < .88:
            p.circle("#ffffff", x + d * r, y + yy * r, .7 + 1.4 * L[i % 8])
    p.path("#ffffff", [(x - r * .72, y - r * .3), (x - r * .56, y - r * .56), (x - r * .3, y - r * .74)], 1.8)


def dancers(p, t, L, b):
    p.sky("#ff4f8b", "#ffb04a", bands=6)
    for i in range(10):
        a = t * .3 + i * TAU / 10
        p.poly("#ff7a7a", [(p.w / 2, p.h * .8), (p.w / 2 + cos(a) * p.w, p.h * .8 + sin(a) * p.w), (p.w / 2 + cos(a + .26) * p.w, p.h * .8 + sin(a + .26) * p.w)])
    p.rect("#2a1040", 0, p.h * .87, p.w, p.h)
    n = 5 if p.w > p.h * 1.5 else 3
    h = p.h * .58
    for i in range(n):
        x, v = p.w * (i + .5) / n, lev(L, i / (n - 1))
        beat = t * 4.4 + i * .5
        jump = abs(sin(beat)) * h * (.05 + .1 * v)
        lean = sin(beat * .5) * h * .07
        foot, hip = p.h * .87 - jump, p.h * .87 - h * .42 - jump
        neck = (x + lean, hip - h * .33)
        c = "#1c0a30"
        for s in (-1, 1):
            step = s * h * (.12 + .06 * sin(beat))
            p.path(c, [(x, hip), (x + step * 1.1, hip + h * .2), (x + step * 1.3, foot)], h * .085)
            up = sin(beat + s * 1.2 + i)
            elbow = neck[0] + s * h * .17, neck[1] + h * (.09 - .06 * up)
            p.path(c, [neck, elbow, (elbow[0] + s * h * .06 * up, elbow[1] - h * (.05 + .2 * (.5 + .5 * up) * (.4 + v)))], h * .065)
        p.path(c, [(x, hip), neck], h * .14)
        hx, hy = neck[0] + lean * .4, neck[1] - h * .13
        p.circle(c, hx, hy - h * .02, h * (.13 if i % 2 == 0 else .09))
        if i % 2:
            p.path(c, [(hx, hy), (hx - lean - h * .1, hy + h * .16)], h * .06)
        p.circle(hue(i / n, 1, .3), x, hip - h * .2, h * .03)


def sunburst(p, t, L, b):
    p.fill("#0c1024")
    x, y = p.w / 2, p.h / 2
    r, n = p.h * (.17 + .025 * b), 40
    for i in range(n):
        a = i * TAU / n + t * .15
        v = lev(L, abs(i / n * 2 - 1))
        far = r + 3 + v * p.h * .34
        c = hue((i / n + t * .04) % 1, 1, .1)
        p.line(mix(c, "#0c1024", .5), x + cos(a) * r, y + sin(a) * r, x + cos(a) * (far + 3) * 1.05, y + sin(a) * (far + 3) * 1.05, 3.4)
        p.line(c, x + cos(a) * (r + 2), y + sin(a) * (r + 2), x + cos(a) * far, y + sin(a) * far, 2)
    p.circle("#fff6e0", x, y, r)
    p.circle("#e8433a", x, y, r * .86)
    s = r * (.5 + .1 * b)
    p.poly("#fff6e0", [(x + sin(k * math.pi / 5) * s * (1 if k % 2 == 0 else .45), y - cos(k * math.pi / 5) * s * (1 if k % 2 == 0 else .45)) for k in range(10)])


VISUALS = [("bars", "BARS", bars), ("wave", "SOUND WAVE", wave), ("sunset", "SUNSET DRIVE", sunset), ("stars", "STAR SPEED", starfield),
           ("vinyl", "RECORD PLAYER", vinyl), ("cassette", "MIXTAPE", cassette), ("boombox", "BOOMBOX", boombox), ("city", "CITY LIGHTS", city),
           ("rain", "RAIN LOTUS", rain), ("aurora", "NORTHERN LIGHTS", aurora), ("fireworks", "FIREWORKS", fireworks), ("lava", "LAVA LAMP", lava),
           ("koi", "KOI POND", koi), ("petals", "CHERRY PETALS", petals), ("ocean", "SUNSET SEA", ocean), ("campfire", "CAMPFIRE", campfire),
           ("disco", "DISCO BALL", disco), ("piano", "PIANO KEYS", piano), ("tiles", "JUMPING TILES", tiles), ("kaleido", "KALEIDOSCOPE", kaleidoscope),
           ("tunnel", "TUNNEL", tunnel), ("galaxy", "GALAXY", galaxy), ("fireflies", "FIREFLY JAR", fireflies), ("lanterns", "SKY LANTERNS", lanterns),
           ("code", "CODE RAIN", code), ("heart", "HEARTBEAT", heartbeat), ("train", "NIGHT TRAIN", train), ("globe", "SNOW GLOBE", snowglobe),
           ("dancers", "DANCE CREW", dancers), ("sunburst", "SUNBURST", sunburst)]
SCENES = {name: draw for name, _, draw in VISUALS}
LABELS = {name: label for name, label, _ in VISUALS}


def draw(surface, name, t, levels, beat, k=1.0):
    """Paints one moment of a scene over the whole surface."""
    pen = (PhonePen if hasattr(pygame, "paint") else Pen)(surface, k)
    SCENES[name](pen, t, levels, beat)
    pen.done()
