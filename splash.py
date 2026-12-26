"""The DETH MEDIA card, brought over from Royal Rescue and moved to the moonlit pond.

The void monster speaks the words, then a dragon and a monk fall asleep on top of them.
Everything is timed in sixtieths of a second, as in the original."""
import math
import os
import random

import pygame

LENGTH = 420 / 60
FRAMES, CELL = 40, (200, 233)           # the monster: 12 pictures a second, 200 x 233 each


def clamp(v):
    return max(0.0, min(1.0, v))


class Splash:
    def __init__(self, folder, size):
        self.w, self.h = size
        # the original card is 600 x 700; it's drawn in the middle of the wide screen
        self.k = 1.25 if self.h > 700 else .84
        self.left, self.top = self.w / 2 - 300 * self.k, (24 if self.h > 700 else -6)
        load = lambda n: pygame.image.load(os.path.join(folder, n + ".png")).convert_alpha()
        self.monster = load("monster")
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
        self.cell = None                # the monster picture on show now

    def spot(self, x, y):
        return self.left + x * self.k, self.top + y * self.k

    def draw(self, s, view, now):
        """now is seconds since the splash began."""
        t = now * 60
        fade = clamp((420 - t) / 36)
        s.blit(view, (0, 0))
        shade = pygame.Surface((self.w, self.h), pygame.SRCALPHA)
        dark = 70 + int(110 * (1 - clamp(t / 40)))      # the night comes up out of the dark
        shade.fill((6, 8, 26, dark))
        s.blit(shade, (0, 0))
        self.draw_monster(s, int(t // 5))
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
        if t >= 172:
            self.draw_sleepers(s, t, fade)

    def draw_monster(self, s, n):
        if not 0 <= n < FRAMES:
            return
        if self.cell is None or self.cell[0] != n:
            cut = pygame.Surface(CELL, pygame.SRCALPHA)
            cut.blit(self.monster, (0, 0), (n % 8 * CELL[0], n // 8 * CELL[1], *CELL))
            self.cell = n, pygame.transform.scale(cut, (int(600 * self.k), int(700 * self.k)))
        s.blit(self.cell[1], (self.left, self.top))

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
                for row in range(0, h, 6):
                    s.blit(ghost, (x + shift + math.sin(age / 6 + row / 17) * wave, y + row), (0, row, w, 6))
        im.set_alpha(int(255 * solid * fade))
        s.blit(im, (x, y))
