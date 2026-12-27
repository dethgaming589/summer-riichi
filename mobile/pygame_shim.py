"""A small stand-in for pygame that draws on an HTML canvas.

It covers only what Summer Riichi uses, so the same game code can run inside
the Android app.  The JavaScript half is in index.html.
"""
import math
import sys
import types

import json

import js

J = js.riichi                           # helpers defined in index.html
SRCALPHA, RESIZABLE, BLEND_RGBA_MULT = 65536, 16, 8
QUIT, KEYDOWN, MOUSEBUTTONDOWN = 256, 768, 1025
error = type("error", (Exception,), {})
NAMED = {"white": (255, 255, 255, 255), "black": (0, 0, 0, 255)}


class Color:
    __slots__ = ("r", "g", "b", "a")

    def __init__(self, c, *rest):
        if rest:
            c = (c, *rest)
        self.r, self.g, self.b, self.a = parse(c)

    def __iter__(self):
        return iter((self.r, self.g, self.b, self.a))

    def lerp(self, other, t):
        return Color(tuple(round(a + (b - a) * t) for a, b in zip(self, parse(other))))


def parse(c):
    if isinstance(c, Color):
        return c.r, c.g, c.b, c.a
    if isinstance(c, str):
        if c in NAMED:
            return NAMED[c]
        v = [int(c[i:i + 2], 16) for i in range(1, len(c), 2)]
        return tuple(v) if len(v) == 4 else (*v, 255)
    return tuple(c) if len(c) == 4 else (*c, 255)


_css = {}


def css(c):
    if isinstance(c, str) and len(c) == 7:
        return c
    key = parse(c)
    if key not in _css:
        r, g, b, a = key
        _css[key] = f"rgba({r},{g},{b},{a / 255:.3f})" if a else "erase"
    return _css[key]


class Rect:
    __slots__ = ("x", "y", "w", "h")

    def __init__(self, *a):
        if len(a) == 1:
            a = a[0]
        if isinstance(a, Rect):
            a = (a.x, a.y, a.w, a.h)
        elif len(a) == 2:
            a = (*a[0], *a[1])
        self.x, self.y, self.w, self.h = (int(v) for v in a)

    def __iter__(self):
        return iter((self.x, self.y, self.w, self.h))

    left = property(lambda s: s.x)
    top = property(lambda s: s.y)
    right = property(lambda s: s.x + s.w)
    bottom = property(lambda s: s.y + s.h)
    size = property(lambda s: (s.w, s.h))
    centerx = property(lambda s: s.x + s.w // 2)
    centery = property(lambda s: s.y + s.h // 2)
    topleft = property(lambda s: (s.x, s.y))
    topright = property(lambda s: (s.right, s.y))
    bottomleft = property(lambda s: (s.x, s.bottom))
    bottomright = property(lambda s: (s.right, s.bottom))

    @property
    def center(self):
        return self.centerx, self.centery

    @center.setter
    def center(self, p):
        self.place("center", p)

    def place(self, anchor, p):
        x, y = p
        fx, fy = {"topleft": (0, 0), "topright": (1, 0), "center": (.5, .5), "midleft": (0, .5),
                  "midright": (1, .5), "bottomright": (1, 1), "bottomleft": (0, 1)}[anchor]
        self.x, self.y = int(x - math.floor(self.w * fx)), int(y - math.floor(self.h * fy))
        return self

    def move(self, dx, dy):
        return Rect(self.x + dx, self.y + dy, self.w, self.h)

    def inflate(self, dx, dy):
        return Rect(self.x - dx // 2, self.y - dy // 2, self.w + dx, self.h + dy)

    def collidepoint(self, *p):
        x, y = p if len(p) == 2 else p[0]
        return self.x <= x < self.x + self.w and self.y <= y < self.y + self.h


sharpness = 1


def set_sharpness(value):
    global sharpness
    sharpness = value


class Surface:
    def __init__(self, size, flags=0, depth=0, canvas=None):
        self.w, self.h = max(1, int(size[0])), max(1, int(size[1]))
        # pictures are drawn at `q` times their nominal size, for sharper screens
        self.q = 1 if canvas else sharpness
        self.mine = canvas is None
        self.cv = canvas or J.canvas(self.w, self.h, bool(flags & SRCALPHA), self.q)
        self._cx = None
        self.alpha = 1
        self.root, self.at, self.now_at = self, (0, 0), (0, 0)

    def __del__(self):
        """Gives a picture's memory back at once.  Left to itself the page keeps old ones for a
        while, and a phone can run out."""
        if getattr(self, "mine", False):
            J.free(self.cv)

    @property
    def cx(self):
        root = self.root
        if root._cx is None:
            root._cx = J.context(root.cv, root.q)
        if root.now_at != self.at:      # parts of a picture share its canvas, each with its own corner
            J.corner(root._cx, root.q, *self.at)
            root.now_at = self.at
        return root._cx

    def subsurface(self, area):
        """A part of this picture.  Unlike pygame's, it doesn't cut off what hangs over the edge."""
        part = object.__new__(Surface)
        x, y, part.w, part.h = Rect(area)
        part.q, part.cv, part.alpha, part._cx, part.mine = self.q, self.cv, 1, None, False
        part.root, part.at, part.now_at = self.root, (self.at[0] + x, self.at[1] + y), None
        return part

    def convert(self):
        return self

    convert_alpha = convert

    def set_alpha(self, alpha):
        self.alpha = alpha / 255

    def get_width(self):
        return self.w

    def get_height(self):
        return self.h

    def get_size(self):
        return self.w, self.h

    def get_rect(self, **kw):
        r = Rect(0, 0, self.w, self.h)
        for k, v in kw.items():
            r.place(k, v)
        return r

    def fill(self, color, special_flags=0):
        if special_flags:
            J.tint(self.cx, self.cv, css(color), self.w, self.h)
            return
        J.fill(self.cx, css(color), self.w, self.h)

    def blit(self, src, dest, area=None):
        if isinstance(dest, Rect):
            x, y = dest.x, dest.y
        else:
            x, y = dest[0], dest[1]
        if area:
            if src.alpha < 1:
                self.cx.globalAlpha = src.alpha
            J.part(self.cx, src.cv, int(x), int(y), *area, src.q)
            if src.alpha < 1:
                self.cx.globalAlpha = 1
        else:
            if src.alpha < 1:
                self.cx.globalAlpha = src.alpha
            self.cx.drawImage(src.cv, int(x), int(y), src.w, src.h)
            if src.alpha < 1:
                self.cx.globalAlpha = 1


def _rect(s, color, rect, width=0, border_radius=0):
    x, y, w, h = Rect(rect)
    if w > 0 and h > 0:
        J.rect(s.cx, css(color), x, y, w, h, width, min(border_radius, w / 2, h / 2))


def _polygon(s, color, pts, width=0):
    J.poly(s.cx, css(color), width, *[round(v, 1) for p in pts for v in p])


def _circle(s, color, c, r, width=0):
    J.circle(s.cx, css(color), c[0], c[1], r)


def _line(s, color, a, b, width=1):
    J.line(s.cx, css(color), a[0], a[1], b[0], b[1], width)


def _scale(s, size):
    out = Surface(size, SRCALPHA)
    J.scaled(out.cx, s.cv, out.w, out.h, out.q)
    return out


def _blocky(s, size):
    out = Surface(size, SRCALPHA)
    J.blocky(out.cx, s.cv, out.w, out.h)
    return out


def _flip(s, x, y):
    out = Surface((s.w, s.h), SRCALPHA)
    J.flipped(out.cx, s.cv, s.w, s.h, bool(x), bool(y))
    return out


def _rotate(s, angle):
    a = angle % 360
    out = Surface((s.h, s.w) if a in (90, 270) else (s.w, s.h), SRCALPHA)
    J.rotated(out.cx, s.cv, a, out.w, out.h, s.w, s.h)
    return out


def warp(dst, src, top, bottom, far, near):
    """Lays a picture on a tilted plane; see table3d.py."""
    J.warp(dst.cx, src.cv, *top, *bottom, far, near, dst.q)


def paint(dst, todo, k):
    """Draws many shapes at once (see PhonePen in visuals.py)."""
    J.paint(dst.cx, todo, k)


def film(name, dst):
    """Copies the picture a film is showing now.  Returns how far along it is, or -1 if it isn't playing."""
    return J.film(name, dst.cx, dst.w, dst.h)


def window_shape():
    """Width, height, and how much to keep clear for a camera hole: at each end, and at the top."""
    return tuple(J.shape().to_py())


set_stage = J.stage
pad_state = J.padState
K_UP, K_DOWN, K_LEFT, K_RIGHT = 1, 2, 3, 4      # keys come in as controller buttons here
set_turn, density, set_tv = J.turn, J.density, J.tv


class Font:
    def __init__(self, path, size):
        self.css = f"{size}px {'Dela' if 'Dela' in path else 'Mplus'}"
        self.up, self.down = J.metrics(self.css).to_py()

    def size(self, text):
        return math.ceil(J.width(self.css, text)), self.up + self.down

    def render(self, text, aa, color):
        out = Surface(self.size(text), SRCALPHA)
        J.text(out.cx, self.css, css(color), text, self.up)
        return out


class Sound:
    def __init__(self, buffer):
        self.id = J.sound(buffer.tobytes(), RATE)

        self.volume = 1

    def set_volume(self, volume):
        self.volume = volume

    def play(self):
        J.play(self.id, self.volume, -1, 'speakers')


RATE = 11025


class Clock:
    def tick(self, fps=0):
        return 0


def _module(name, **kw):
    m = types.ModuleType("pygame." + name)
    m.__dict__.update(kw)
    globals()[name] = m
    sys.modules["pygame." + name] = m


def _screen(size):
    s = Surface(size)
    J.screen(s.cv)
    return s


nothing = lambda *a, **k: None
_module("storage", load=J.load, save=J.save)
_module("draw", rect=_rect, polygon=_polygon, circle=_circle, line=_line)
_module("transform", smoothscale=_scale, scale=_blocky, rotate=_rotate, flip=_flip)
_module("font", Font=Font)
_module("image", load=lambda path: Surface(J.size(path).to_py(), canvas=J.image(path)))
class songs:
    """Music on the phone: the page plays it and keeps copies of your own songs."""
    play = staticmethod(lambda where: J.songPlay(where))
    stop = staticmethod(lambda: J.songStop())
    loudness = staticmethod(lambda v: J.songVolume(v))
    state = staticmethod(lambda: J.songState())
    fresh = staticmethod(lambda: J.songFresh())
    pick = staticmethod(lambda: J.songPick())
    forget = staticmethod(lambda key: J.songForget(int(key)))
    pause = staticmethod(lambda: J.songRest(True))
    at = staticmethod(lambda: J.songAt())               # how far along the song is

    @staticmethod
    def levels():
        """Eight loudness levels of your own song at this moment, or None."""
        got = J.songLevels()
        return got.to_py() if got else None

    carry_on = staticmethod(lambda: J.songRest(False))
    ask = staticmethod(lambda: J.linkAsk())             # shows a box to type or paste a link in
    typed = staticmethod(lambda: J.linkTyped())
    page = staticmethod(lambda url: J.linkPage(url))    # None until the page has been fetched
    open = staticmethod(lambda url: J.linkOpen(url))    # in the phone's browser

    @staticmethod
    def mine():
        return json.loads(J.songMine())


_module("net",      # the connection for online games lives in the page
        open=lambda url: J.netOpen(url), close=lambda: J.netClose(), state=lambda: J.netState(),
        send=lambda data: J.netSend(data), read=lambda: bytes(J.netRead().to_py()))
_module("mixer", init=nothing, quit=nothing,
        play_at=lambda sound, volume, seat, mode: J.play(sound.id, volume, seat, mode),
        get_init=lambda: (RATE, -16, 1), Sound=Sound)
_module("time", Clock=Clock)
_module("mouse", get_pos=lambda: (-1, -1))
_module("display", set_mode=lambda size, flags=0: _screen(size), set_caption=nothing,
        set_icon=nothing, get_desktop_sizes=lambda: [(9999, 9999)], toggle_fullscreen=nothing, flip=nothing)
init = quit = nothing
