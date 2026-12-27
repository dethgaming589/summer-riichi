"""The 3D table: a tilted camera and solid tiles, drawn with plain pygame.

The world is flat table coordinates (x to the right, y towards you) plus z for
height.  Things that don't move are drawn once and kept as pictures.
"""
import math

import pygame

INK = "#16241f"
# each design's edges: the side of the face half, the side of the back half, the back
SIDES = {"classic": ("#e2d8c8", "#d07c1e", "#ffb545"), "midnight": ("#2c3462", "#0c0f22", "#3a3c66"),
         "jade": ("#cfe2c6", "#127a55", "#1f8d65"), "sakura": ("#ecd0d6", "#c8507c", "#ee9cb8"),
         "numbers": ("#d6dce6", "#123f78", "#2f74b8"), "wood": ("#cfa870", "#5a3018", "#8a5630"),
         "ocean": ("#cfe2ea", "#0f3a6a", "#6fb4e0"), "space": ("#40297c", "#140a30", "#3a2470"),
         "candy": ("#f2d8e6", "#e05a9c", "#ffb0d4"), "autumn": ("#ead8b8", "#8a3a14", "#c4602a"),
         "pixel": ("#b4cc88", "#1c4a24", "#3f8a3a"), "gold": ("#6c0e1a", "#3a0810", "#7a1420"),
         "brush": ("#ddd4c0", "#8f8570", "#e6dccb"), "cards": ("#d8dbe6", "#14206a", "#3f58cc"),
         "fruit": ("#dcebc4", "#3a8a3c", "#8fd060"), "ice": ("#cfe4f2", "#2a6aa8", "#80ccf8")}
# the phone's browser smooths edges by itself; pygame needs drawing big and shrinking
SS = 1 if hasattr(pygame, "warp") else 3


class Camera:
    def __init__(self, cx, cy, tilt, dist, zoom):
        a = math.radians(tilt)
        self.cx, self.cy, self.dist, self.zoom = cx, cy, dist, zoom
        self.sin, self.cos = math.sin(a), math.cos(a)

    def at(self, x, y, z=0):
        """Where a point of the world lands on the screen, and how far away it is."""
        d = self.dist - y * self.sin - z * self.cos
        k = self.zoom / d
        return self.cx + x * k, self.cy + (y * self.cos - z * self.sin) * k, d


def hull(points):
    """The outline around a set of points."""
    points = sorted(set((round(p[0], 2), round(p[1], 2)) for p in points))
    out = []
    for run in (points, points[::-1]):
        half = []
        for p in run:
            while len(half) > 1 and ((half[-1][0] - half[-2][0]) * (p[1] - half[-2][1])
                                     - (half[-1][1] - half[-2][1]) * (p[0] - half[-2][0])) <= 0:
                half.pop()
            half.append(p)
        out += half[:-1]
    return out


def rounded(u0, v0, u1, v1, r):
    """Corner points of a rounded rectangle."""
    out = []
    for cu, cv, start in ((u1 - r, v1 - r, 0), (u0 + r, v1 - r, 90), (u0 + r, v0 + r, 180), (u1 - r, v0 + r, 270)):
        for a in (0, 45, 90):
            a = math.radians(start + a)
            out.append((cu + r * math.cos(a), cv + r * math.sin(a)))
    return out


def warp(dst, src, top, bottom, far, near):
    """Lays a picture on a plane seen from above: every screen row is one row of it.

    top and bottom are (x left, x right, y); far and near are their distances."""
    if hasattr(pygame, "warp"):
        pygame.warp(dst, src, top, bottom, far, near)
        return
    (x0, x1, y0), (x2, x3, y1) = top, bottom
    sw, sh = src.get_size()
    for y in range(math.ceil(y0 - .5), math.ceil(y1 - .5)):
        t = (y + .5 - y0) / (y1 - y0)
        v = t * far / (near + t * (far - near))
        left, right = x0 + (x2 - x0) * t, x1 + (x3 - x1) * t
        row = src.subsurface((0, min(sh - 1, int(v * sh)), sw, 1))
        width = max(1, round(right) - round(left))
        dst.blit(pygame.transform.smoothscale(row, (width, 1)), (round(left), y))


class Box:
    """One tile on the table.  how: flat, back (across from you) or side."""
    __slots__ = ("tile", "how", "x", "y", "w", "h", "t", "z", "angle", "glow", "tag")

    def __init__(self, tile, how, x, y, w, h, t, angle=0, glow=False, tag=None, z=0):
        self.tile, self.how, self.x, self.y, self.w, self.h, self.t = tile, how, x, y, w, h, t
        self.angle, self.glow, self.tag, self.z = angle, glow, tag, z

    def key(self):
        return self.tile, self.how, round(self.x, 1), round(self.y, 1), self.w, self.h, self.angle, self.glow

    def order(self):
        """Far things first; in one row, the ones at the sides first."""
        return round(self.y + (self.h if self.how == "flat" else self.t if self.how == "back" else self.w) / 2), -abs(self.x)

    def slices(self):
        """Three outlines through the tile: its face, the seam and its back."""
        x, y, z, w, h, t = self.x, self.y, self.z, self.w, self.h, self.t
        r = min(w, h) * .13
        if self.how == "flat":
            ring = rounded(x - w / 2, y - h / 2, x + w / 2, y + h / 2, r)
            up, down = (z + t, z) if self.tile is not None else (z, z + t)
            return [[(u, v, k) for u, v in ring] for k in (up, z + t * .5, down)]
        if self.how == "back":
            ring = rounded(x - w / 2, z, x + w / 2, z + h, r)
            return [[(u, k, v) for u, v in ring] for k in (y - t / 2, y, y + t / 2)]
        ring = rounded(y - w / 2, z, y + w / 2, z + h, r)
        s = 1 if x > 0 else -1
        return [[(k, u, v) for u, v in ring] for k in (x + s * t / 2, x, x - s * t / 2)]

    def shadow(self, cam):
        reach = self.t * .5 if self.how == "flat" else self.t * .7
        w, h = {"flat": (self.w, self.h), "back": (self.w, self.t), "side": (self.t, self.w)}[self.how]
        x, y = self.x + self.z * .4, self.y + self.z * .3
        ring = rounded(x - w / 2, y - h / 2, x + w / 2, y + h / 2, 4)
        return hull([cam.at(u, v)[:2] for u, v in ring]
                    + [cam.at(u + reach, v + reach * .8)[:2] for u, v in ring])

    def top(self, cam):
        """The four screen corners of the face you can see."""
        x, y, w, h, z = self.x, self.y, self.w / 2, self.h / 2, self.z + self.t
        return [cam.at(x - w, y - h, z)[:2], cam.at(x + w, y - h, z)[:2],
                cam.at(x + w, y + h, z)[:2], cam.at(x - w, y + h, z)[:2]]


def picture(cam, art, box):
    """Draws one solid tile.  Returns the picture and where it goes."""
    face_side, back_side, back = SIDES.get(art.design, SIDES["classic"])
    rings = [[cam.at(*p)[:2] for p in ring] for ring in box.slices()]
    whole = hull(rings[0] + rings[2])
    x0, y0 = math.floor(min(p[0] for p in whole)) - 2, math.floor(min(p[1] for p in whole)) - 2
    w = math.ceil(max(p[0] for p in whole)) + 3 - x0
    h = math.ceil(max(p[1] for p in whole)) + 3 - y0
    s = pygame.Surface((w * SS, h * SS), pygame.SRCALPHA)
    move = lambda pts: [((p[0] - x0) * SS, (p[1] - y0) * SS) for p in pts]
    pygame.draw.polygon(s, INK, move(whole), round(2.6 * SS))
    pygame.draw.polygon(s, INK, move(whole))
    front, rear = hull(rings[0] + rings[1]), hull(rings[1] + rings[2])
    halves = [(front, face_side), (rear, back_side)]
    if box.how == "flat" and box.tile is not None:
        halves.reverse()                # lying face up: the back half is underneath
    for shape, color in halves:
        pygame.draw.polygon(s, color, move(shape))
    if box.how == "side":
        ring = rings[2]
        pygame.draw.polygon(s, back, move(ring))
        mid = [sum(p[i] for p in ring) / len(ring) for i in (0, 1)]
        shine = [(mid[0] + (p[0] - mid[0]) * .6, mid[1] + (p[1] - mid[1]) * .66) for p in ring]
        pygame.draw.polygon(s, pygame.Color(back).lerp("white", .28), move(shine))
        pygame.draw.polygon(s, INK, move(ring), SS)
    else:
        b, x, y = box, box.x, box.y
        if box.how == "flat":
            far = [cam.at(x + k * b.w / 2, y - b.h / 2, b.z + b.t) for k in (-1, 1)]
            near = [cam.at(x + k * b.w / 2, y + b.h / 2, b.z + b.t) for k in (-1, 1)]
        else:
            far = [cam.at(x + k * b.w / 2, y + b.t / 2, b.z + b.h) for k in (-1, 1)]
            near = [cam.at(x + k * b.w / 2, y + b.t / 2, b.z) for k in (-1, 1)]
        row = lambda e: ((e[0][0] - x0) * SS, (e[1][0] - x0) * SS, (e[0][1] - y0) * SS)
        src = art.tile(box.tile, 96, box.angle, box.glow)
        warp(s, src, row(far), row(near), far[0][2], near[0][2])
    if SS > 1:
        s = pygame.transform.smoothscale(s, (w, h))
    return s, (x0, y0)


def console(cam, face, w, h, z=2):
    """The screen set into the middle of the table, with `face` as its picture."""
    base = rounded(-w / 2 - 5, -h / 2 - 5, w / 2 + 5, h / 2 + 5, 14)
    low = [cam.at(u, v, 0)[:2] for u, v in base]
    high = [cam.at(u, v, z)[:2] for u, v in base]
    whole = hull(low + high)
    x0, y0 = math.floor(min(p[0] for p in whole)) - 2, math.floor(min(p[1] for p in whole)) - 2
    size = math.ceil(max(p[0] for p in whole)) + 3 - x0, math.ceil(max(p[1] for p in whole)) + 3 - y0
    k = min(SS, 2)
    s = pygame.Surface((size[0] * k, size[1] * k), pygame.SRCALPHA)
    move = lambda pts: [((p[0] - x0) * k, (p[1] - y0) * k) for p in pts]
    pygame.draw.polygon(s, INK, move(whole))
    middle = [cam.at(u, v, z * .5)[:2] for u, v in base]
    pygame.draw.polygon(s, "#0a0e12", move(hull(low + middle)))
    pygame.draw.polygon(s, "#2b343c", move(hull(middle + high)))
    pygame.draw.polygon(s, "#93a3ae", move(high), 2 * k)
    far = [cam.at(m * w / 2, -h / 2, z) for m in (-1, 1)]
    near = [cam.at(m * w / 2, h / 2, z) for m in (-1, 1)]
    row = lambda e: ((e[0][0] - x0) * k, (e[1][0] - x0) * k, (e[0][1] - y0) * k)
    warp(s, face, row(far), row(near), far[0][2], near[0][2])
    if k > 1:
        s = pygame.transform.smoothscale(s, size)
    return s, (x0, y0)


def on_screen(cam, face, x, y, w, h, z=2, k=1):
    """A picture lying on part of that screen, measured from the middle of the table."""
    far = [cam.at(u, y, z) for u in (x, x + w)]
    near = [cam.at(u, y + h, z) for u in (x, x + w)]
    x0, y0 = math.floor(min(far[0][0], near[0][0])), math.floor(far[0][1])
    size = math.ceil(max(far[1][0], near[1][0])) + 1 - x0, math.ceil(near[0][1]) + 1 - y0
    s = pygame.Surface((size[0] * k, size[1] * k), pygame.SRCALPHA)
    row = lambda e: ((e[0][0] - x0) * k, (e[1][0] - x0) * k, (e[0][1] - y0) * k)
    warp(s, face, row(far), row(near), far[0][2], near[0][2])
    if k > 1:
        s = pygame.transform.smoothscale(s, size)
    return s, (x0, y0)


def block(art, tile, w, angle=0, glow=False, lean=0, deep=None):
    """A tile standing in front of you: the picture plus its top edge.

    lean moves the far edge sideways, towards the middle of the screen."""
    deep = deep or round(w * .2)
    key = ("block", None if tile is None else tile, w, angle, glow, lean, deep, art.design)
    if key not in art.cache:
        face = art.tile(tile, w, angle, glow)
        face_side, back_side, _ = SIDES.get(art.design, SIDES["classic"])
        if tile is None:
            face_side, back_side = back_side, face_side
        fw, fh = face.get_size()
        pad = abs(lean) + 2
        s = pygame.Surface(((fw + pad * 2) * SS, (fh + deep + 4) * SS), pygame.SRCALPHA)

        def ring(k):                    # k = 0 at the face, 1 at the back
            q = 1 - .05 * k
            cx, top = pad + fw / 2 + lean * k, 2 + deep * (1 - k)
            pts = rounded(cx - fw * q / 2 + .5, top + .5, cx + fw * q / 2 - .5, top + fh * q - 1, w * .13)
            return [(x * SS, y * SS) for x, y in pts]
        whole = hull(ring(0) + ring(1))
        pygame.draw.polygon(s, INK, whole, round(2.4 * SS))
        pygame.draw.polygon(s, INK, whole)
        pygame.draw.polygon(s, back_side, hull(ring(.5) + ring(1)))
        pygame.draw.polygon(s, face_side, hull(ring(0) + ring(.5)))
        if SS > 1:
            s = pygame.transform.smoothscale(s, (fw + pad * 2, fh + deep + 4))
        s.blit(face, (pad, 2 + deep))
        art.cache[key] = s, (-pad, -deep - 2)
    return art.cache[key]
