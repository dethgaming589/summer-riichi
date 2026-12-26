"""The places you can play in, and what drifts through the air there.  Pictures are in scenes/."""
import math
import random

import pygame

# folder name, name on screen, short description
PLACES = [("garden", "SUMMER GARDEN", "Flowers by the lake"), ("moon", "MOONLIT POND", "Fireflies at night"),
          ("beach", "SUNSET BEACH", "Palms and warm sand"), ("fest", "LANTERN FESTIVAL", "Stalls and fireworks"),
          ("sakura", "CHERRY BLOSSOMS", "Petals in spring"), ("maple", "MAPLE TEMPLE", "Autumn leaves"),
          ("snow", "SNOW VILLAGE", "Quiet and white"), ("city", "CITY ROOFTOP", "Neon after dark")]
LABELS = {p[0]: p[1] for p in PLACES}
EVERY = "every"                         # the choice that visits a new place every hand
PETALS = {"sakura": ("#ffd0e0", "#f8a8c8", "#fff0f4"), "maple": ("#e0602a", "#f0a03c", "#c83c20")}
BURSTS = ("#ff5a7a", "#ffd24a", "#6ae0ff", "#b07aff", "#7af08a")


def weather(surface, place, now, w, h, amount=1.0, sky=0):
    """Draws the moving things.  sky > 0 is how far down fireworks may go."""
    if place in PETALS:
        r = random.Random(7)
        for i in range(int(34 * amount)):
            size, fall, wind = r.uniform(5, 11), r.uniform(28, 62), r.uniform(14, 40)
            x = (r.random() * w + now * wind + 26 * math.sin(now * r.uniform(.6, 1.3) + i)) % (w + 40) - 20
            y = (r.random() * h + now * fall) % (h + 40) - 20
            a = now * r.uniform(-1.6, 1.6) + i
            ca, sa = math.cos(a) * size, math.sin(a) * size
            flat = .35 + .3 * abs(math.sin(now * 1.7 + i))      # it tumbles as it falls
            pygame.draw.polygon(surface, PETALS[place][i % 3], [
                (x - ca, y - sa), (x + sa * flat, y - ca * flat), (x + ca, y + sa), (x - sa * flat, y + ca * flat)])
    elif place == "snow":
        r = random.Random(9)
        for i in range(int(70 * amount)):
            size = r.uniform(1.6, 5)
            x = (r.random() * w + now * 9 + 22 * math.sin(now * r.uniform(.4, 1) + i)) % (w + 20) - 10
            y = (r.random() * h + now * size * 13) % (h + 20) - 10
            pygame.draw.circle(surface, "#ffffff", (int(x), int(y)), max(1, round(size)))
    elif place == "moon":
        r = random.Random(3)
        for i in range(int(22 * amount)):
            x = r.random() * w + 60 * math.sin(now * r.uniform(.15, .4) + i * 2)
            y = h * .45 + r.random() * h * .5 + 34 * math.sin(now * r.uniform(.2, .5) + i)
            if math.sin(now * r.uniform(1, 2.2) + i * 1.7) > -.2:
                pygame.draw.circle(surface, "#7f9c3c", (int(x), int(y)), 5)
                pygame.draw.circle(surface, "#eaff9a", (int(x), int(y)), 3)
    elif place == "fest" and sky:
        for k in range(3):                  # three rockets taking turns
            turn, t = divmod(now * .42 + k / 3, 1)
            r = random.Random(int(turn) * 3 + k)
            x, y, color = r.uniform(.12, .88) * w, r.uniform(.25, .8) * sky, BURSTS[r.randrange(5)]
            if t < .3:                      # going up
                up = sky * 1.6 + (y - sky * 1.6) * (t / .3)
                pygame.draw.line(surface, "#ffe9b0", (x, up), (x, up + 16), 3)
            elif t < .9:
                u = (t - .3) / .6
                reach = 105 * (1 - (1 - u) ** 3) * (.7 + .3 * (k % 2))
                for ring, share in ((14, 1), (9, .55)):
                    for i in range(ring):
                        a = i * math.tau / ring + k
                        px, py = x + reach * share * math.cos(a), y + reach * share * math.sin(a) + 46 * u * u
                        q = max(1, round(5 * (1 - u)))
                        pygame.draw.circle(surface, color if share == 1 else "#fff4d0", (int(px), int(py)), q)
