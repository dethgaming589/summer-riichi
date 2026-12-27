"""The DETH MEDIA card, brought over from Royal Rescue and moved to the moonlit pond.

A ninja summons the words, then a dragon and a monk fall asleep on top of them.
Everything is timed in sixtieths of a second, as in the original."""
import math
import os
import random

import pygame

LENGTH = 420 / 60
DOT = 3                                 # one pixel of the drawings is three on the original card
NINJA, SMOKE, CIRCLE = (112, 108), (128, 96), (176, 58)     # the size of one picture in each sheet
GROUND, SPOT, ASIDE = 588, 300, -62     # his feet, where he summons, and where he watches from
# when each picture of the ninja starts: he drops in, makes four signs, and slams the ground
MOVES = ((0, 0), (6, 1), (12, 2), (20, 3), (28, 4), (36, 5), (44, 6), (51, 7), (58, 8), (68, 9), (78, 10), (88, 9),
         (96, 11), (118, 12))
# puffs of smoke: when, where, how high, how big
PUFFS = ((11, SPOT, 0, .8), (59, SPOT - 90, 4, 1.2), (60, SPOT + 90, 4, 1.2), (63, SPOT, 30, 1.45),
         (74, SPOT, 90, 1.25), (117, ASIDE, 0, .7), (382, ASIDE, 50, 1.15))
CUES = ((11, "poof"), (58, "poof"), (70, "sting"), (172, "card"), (384, "poof"))


def clamp(v):
    return max(0.0, min(1.0, v))


class Splash:
    def __init__(self, folder, size, slices=6):
        self.slices = slices            # how fine the wavering shadows are cut; phones use bigger pieces
        self.w, self.h = size
        # the original card is 600 x 700; it's drawn in the middle of the wide screen
        self.k = .8 if self.w < 1000 else 1.25 if self.h > 700 else .84
        self.left, self.top = self.w / 2 - 300 * self.k, (24 if self.h > 700 else -6)
        if self.w < 1000:               # a phone held upright
            self.left, self.top = self.left + 60, self.h / 2 - 360 * self.k
        load = lambda n: pygame.image.load(os.path.join(folder, n + ".png")).convert_alpha()
        self.sheets = {n: load(n) for n in ("ninja", "smoke", "circle")}
        self.cells = {}
        shrink = self.k / 1.25
        self.words = []
        for n in ("deth", "media"):
            im = load(n)
            self.words.append(im if shrink == 1 else pygame.transform.smoothscale(
                im, (int(im.get_width() * shrink), int(im.get_height() * shrink))))
        grow = 4.6 * self.k
        self.sleepers = {n: pygame.transform.scale(im, (int(im.get_width() * grow), int(im.get_height() * grow)))
                         for n, im in ((n, load(n)) for n in (
                             "dragon0", "dragon1", "dragon_shade", "dragon_edge",
                             "monk0", "monk1", "monk_shade", "monk_edge"))}
        self.puffs = {}

    def spot(self, x, y):
        return self.left + x * self.k, self.top + y * self.k

    def night(self, now):
        """How dark the view behind is: the night comes up out of the dark."""
        return 6, 8, 26, 70 + int(110 * (1 - clamp(now * 60 / 40)))

    def draw(self, s, now):
        """now is seconds since the splash began."""
        t = now * 60
        fade = clamp((420 - t) / 36)
        self.draw_circle(s, t)
        if t < 96:
            self.draw_ninja(s, t)
        for i, (word, home) in enumerate(zip(self.words, (290, 440))):
            out = clamp((t - 70 - i * 22) / 50)
            if not out:
                continue
            ease = 1 - (1 - out) ** 3
            size = .08 + .92 * ease
            im = word if out == 1 else pygame.transform.smoothscale(
                word, (max(1, int(word.get_width() * size)), max(1, int(word.get_height() * size))))
            im.set_alpha(int(255 * fade))
            x, y = self.spot(300, 570 + (home - 570) * ease - math.sin(out * math.pi) * 40)
            s.blit(im, (x - im.get_width() / 2, y - im.get_height() / 2))
        if t >= 96:                     # by now he's in front of the words
            self.draw_ninja(s, t)
        self.draw_smoke(s, t)
        if t >= 172:
            self.draw_sleepers(s, t, fade)

    def cell(self, sheet, size, n, scale=1.0):
        """One picture from a sheet, blown up into square pixels.  Recent ones are kept."""
        key = sheet, n, round(scale, 2)
        if key not in self.cells:
            if len(self.cells) > 24:
                del self.cells[next(iter(self.cells))]
            cut = pygame.Surface(size, pygame.SRCALPHA)
            cut.blit(self.sheets[sheet], (0, 0), (n % 8 * size[0], n // 8 * size[1], *size))
            k = DOT * self.k * scale
            self.cells[key] = pygame.transform.scale(cut, (max(1, int(size[0] * k)), max(1, int(size[1] * k))))
        return self.cells[key]

    def draw_circle(self, s, t):
        """The summoning circle: it opens under his palm and closes once the words are out."""
        size = clamp((t - 58) / 12) - clamp((t - 170) / 20)
        if size <= 0:
            return
        im = self.cell("circle", CIRCLE, int(t // 5) % 8, max(.1, round(size * 6) / 6) * 1.05)
        x, y = self.spot(SPOT, GROUND + 4)
        s.blit(im, (x - im.get_width() / 2, y - im.get_height() / 2))

    def draw_ninja(self, s, t):
        if t >= 394:                    # gone in a puff of smoke
            return
        n = [m for start, m in MOVES if t >= start][-1]
        x, y = SPOT, GROUND
        if t < 12:                      # dropping in
            y -= 420 * (1 - t / 12)
        elif 96 <= t < 118:             # a leap to the side, out of the way
            u = (t - 96) / 22
            x, y = SPOT + (ASIDE - SPOT) * u, y - 150 * math.sin(math.pi * u)
        elif t >= 118:
            x = ASIDE
            n = 15 if t % 130 < 7 else 12 + int(t // 9) % 3     # watching, scarf in the wind
        im = self.cell("ninja", NINJA, n)
        x, y = self.spot(x, y)
        s.blit(im, (x - im.get_width() * 48 / 112, y - im.get_height() * 103 / 108))

    def draw_smoke(self, s, t):
        for start, x, high, scale in PUFFS:
            n = int((t - start) // 5)
            if 0 <= n < 7:
                im = self.cell("smoke", SMOKE, n, scale)
                px, py = self.spot(x, GROUND + 12 - high)
                s.blit(im, (px - im.get_width() / 2, py - im.get_height() * .86))

    def draw_sleepers(self, s, t, fade):
        breath = int(t // 45) % 2
        roof = 204                      # the top edge of the big word
        for name, foot in (("dragon", 222), ("monk", 434)):
            self.shadow_form(s, name, breath, foot, roof + 14, t - 172, fade)
        light = clamp(min(fade, (t - 252) / 20))
        if not light:
            return
        for foot, lift in ((96, 108), (446, 138)):      # Z Z Z
            for j in range(3):
                age = (t - 172 + j * 30) % 90
                side = (8 + age / 12) * self.k
                x, y = self.spot(foot + age / 3, roof - lift - age / 2)
                z = pygame.Surface((30, 30), pygame.SRCALPHA)
                for color, d in (("#160a28", 2), ("#96ffaa", 0)):
                    a, b = 2 + d, 2 + d + side
                    for p, q in (((a, a), (b, a)), ((b, a), (a, b)), ((a, b), (b, b))):
                        pygame.draw.line(z, color, p, q, 3)
                z.set_alpha(int(255 * light * (1 - age / 90)))
                s.blit(z, (x, y))

    def shadow_form(self, s, name, breath, foot, floor, age, fade):
        """Rises as a wavering shadow with smoke, then turns solid."""
        rise, solid = clamp(age / 50), clamp((age - 55) / 45)
        im = self.sleepers[f"{name}{breath}"]
        w, h = im.get_size()
        x, y = self.spot(foot, floor + 34 * (1 - rise) ** 2)
        x, y = x - w / 2, y - h
        dice = random.Random(foot)
        smoke = 1 - solid * .8
        for _ in range(34):
            start, speed, reach = dice.random(), dice.uniform(.008, .016), dice.uniform(-.55, .55)
            color = dice.choice(((20, 6, 34), (62, 28, 96), (110, 70, 160)))
            q = (start + age * speed) % 1
            size = int(4 * max(1, round((1 - q) * 4)) * self.k)
            alpha = int(210 * (1 - q) * rise * smoke * fade) // 16 * 16
            if alpha:
                key = size, color, alpha
                if key not in self.puffs:
                    self.puffs[key] = pygame.Surface((size, size), pygame.SRCALPHA)
                    self.puffs[key].fill((*color, alpha))
                fx, fy = self.spot(foot, floor - 8)
                s.blit(self.puffs[key], (fx + reach * w + math.sin(age / 9 + start * 9) * 10 * self.k, fy - q * h))
        if solid < 1:
            wave = 14 * (1 - solid) * self.k
            for part, shift, light in (("edge", -5, 170), ("edge", 5, 170), ("shade", 0, 235)):
                ghost = self.sleepers[f"{name}_{part}"]
                ghost.set_alpha(int(light * rise * (1 - solid) * fade))
                for row in range(0, h, self.slices):
                    s.blit(ghost, (x + shift + math.sin(age / 6 + row / 17) * wave, y + row), (0, row, w, self.slices))
        if solid:
            im.set_alpha(int(255 * solid * fade))
            s.blit(im, (x, y))
