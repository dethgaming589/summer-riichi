"""The places you can play in, and what drifts through the air there.  Pictures are in scenes/."""
import math
import random

import pygame

# folder name, name on screen, short description
PLACES = [("garden", "SUMMER GARDEN", "Flowers by the lake"), ("moon", "MOONLIT POND", "Fireflies at night"),
          ("beach", "SUNSET BEACH", "Palms and warm sand"), ("fest", "LANTERN FESTIVAL", "Stalls and fireworks"),
          ("sakura", "CHERRY BLOSSOMS", "Petals in spring"), ("maple", "MAPLE TEMPLE", "Autumn leaves"),
          ("snow", "SNOW VILLAGE", "Quiet and white"), ("city", "CITY ROOFTOP", "Neon after dark"),
          ("bamboo", "BAMBOO FOREST", "Green light and quiet"),
          ("fuji", "MOUNTAIN LAKE", "A snowy peak at dawn"),
          ("wisteria", "WISTERIA WALK", "Purple flowers overhead"),
          ("lavender", "LAVENDER HILLS", "Rows and rows of purple"),
          ("sunflower", "SUNFLOWER FIELD", "A windmill in summer"),
          ("rice", "RICE TERRACES", "Steps of green and water"),
          ("waterfall", "HIDDEN WATERFALL", "Cool mist in the jungle"),
          ("onsen", "HOT SPRING", "Steam under the moon"),
          ("zen", "ZEN GARDEN", "Raked sand and stones"),
          ("shrine", "THOUSAND GATES", "A path of red gates"),
          ("rainy", "RAINY PAGODA", "Lamps on wet stone"),
          ("castle", "WHITE CASTLE", "Blossoms by the moat"),
          ("harbor", "FISHING HARBOR", "Boats coming home"),
          ("lighthouse", "LIGHTHOUSE POINT", "The sun going down"),
          ("reef", "CORAL REEF", "Under the sea"),
          ("oasis", "DESERT OASIS", "Palms and cool water"),
          ("pyramids", "PYRAMID SUNSET", "Old stones, gold light"),
          ("savanna", "SAVANNA SUNRISE", "Giraffes at first light"),
          ("canyon", "RED CANYON", "A river through rock"),
          ("aurora", "NORTHERN LIGHTS", "Colours over the snow"),
          ("icecave", "ICE CAVE", "Blue and glittering"),
          ("volcano", "VOLCANO ISLAND", "Mind the lava"),
          ("ruins", "JUNGLE RUINS", "A temple in the trees"),
          ("mushroom", "MUSHROOM GROVE", "It glows in the dark"),
          ("crystal", "CRYSTAL CAVERN", "Deep underground"),
          ("space", "SPACE STATION", "A window on the world"),
          ("lunar", "MOON BASE", "One small step"),
          ("mars", "RED PLANET", "Gardens under glass"),
          ("sky", "SKY ISLANDS", "Above the clouds"),
          ("station", "COUNTRY STATION", "The slow train is here"),
          ("arcade", "RETRO ARCADE", "Insert coin"),
          ("dojo", "OLD DOJO", "Bow before you play"),
          ("teahouse", "TEA HOUSE", "Matcha is ready"),
          ("library", "GRAND LIBRARY", "Quiet, please"),
          ("cafe", "RAINY DAY CAFE", "Coffee and cake"),
          ("jazz", "JAZZ CLUB", "The band is on a break"),
          ("barber", "BARBERSHOP", "Fresh cuts all day"),
          ("court", "STREET COURT", "Next bucket wins"),
          ("records", "RECORD SHOP", "Soul, funk and lofi"),
          ("school", "SCHOOL ROOFTOP", "Lunch break"),
          ("ramen", "RAMEN ALLEY", "Open till late"),
          ("bridge", "CITY BRIDGE", "Lights on the river"),
          ("night_train", "NIGHT TRAIN", "Last one home"),
          ("bazaar", "SPICE BAZAAR", "Colour everywhere"),
          ("pier", "SEASIDE PIER", "The big wheel is lit"),
          ("highway", "NEON HIGHWAY", "Drive into the sun"),
          ("manor", "SPOOKY MANOR", "Somebody is home"),
          ("candy", "CANDY KINGDOM", "Do not eat the table"),
          ("dragon", "DRAGON PEAKS", "He is only curious"),
          ("tower", "TOWER LOOKOUT", "The city from above")]
LABELS = {p[0]: p[1] for p in PLACES}
FIRST = 8                               # the rest have only a view and a ground; the table is laid on top
NEW = {p[0] for p in PLACES[FIRST:]}
# the colour of the light that falls on the table there
LIGHT = {"moon": "#ccdbff", "beach": "#ffebdb", "fest": "#f5d6e0", "maple": "#fff2db", "snow": "#f2faff", "city": "#e6d6ff",
         "bamboo": "#f2ffeb", "onsen": "#c7c2fa", "rainy": "#c7d6fa", "lighthouse": "#ffe0e6", 
         "reef": "#b8f0ff", "pyramids": "#ffe0c7", "savanna": "#ffebbd", "aurora": "#a8d6f5", 
         "icecave": "#d1faff", "volcano": "#ffa89e", "mushroom": "#add6f0", "crystal": "#d6c2ff", 
         "space": "#d1e6ff", "lunar": "#dbe6ff", "mars": "#ffd6bd", "arcade": "#d1b8ff", 
         "library": "#fae0c2", "cafe": "#ffe6c7", "jazz": "#fab8b8", "court": "#ffe6d6", 
         "records": "#fadbd1", "ramen": "#d1b8eb", "bridge": "#d1c2ff", "pier": "#f0ccf5", 
         "highway": "#dba8ff", "manor": "#9e99d6", "candy": "#fff5ff", "tower": "#d1bdfa", 
         "canyon": "#fff0db", "dragon": "#fafaf0"}
EVERY = "every"                         # the choice that visits a new place every hand
PETALS = {"sakura": ("#ffd0e0", "#f8a8c8", "#fff0f4"), "maple": ("#e0602a", "#f0a03c", "#c83c20"),
          "bamboo": ("#a8d468", "#78b048", "#d8f0a0"), "wisteria": ("#c8a0f0", "#a878e0", "#f0e0ff"),
          "lavender": ("#b088e0", "#d0b0f4", "#8c60c8"), "manor": ("#8c5c3c", "#6c4434", "#a87c4c"),
          "ruins": ("#6cac50", "#a8d070", "#3f8448"), "shrine": ("#7cb458", "#b8d880", "#4c8c50"),
          "onsen": ("#e0602a", "#f0a03c", "#c83c20")}
PETALS.update({k: PETALS["sakura"] for k in ("fuji", "castle", "station", "sky", "school")})
SNOW = "snow", "aurora", "icecave"
# drifting lights: a dark ring and a bright middle
FLIES = {"moon": ("#7f9c3c", "#eaff9a"), "mushroom": ("#2c9c98", "#b0fff0"), "zen": ("#c8b478", "#fff4c8"),
         "crystal": ("#8c5cd0", "#f0d8ff"), "teahouse": ("#c8b478", "#fff4c8"), "dojo": ("#d8b070", "#fff4d0"),
         "library": ("#a87840", "#ffe0a0"), "waterfall": ("#7cc4c8", "#f0ffff"), "rice": ("#9cb040", "#f4ffb0")}
EMBERS = {"volcano": ("#ff5a1c", "#ffd070"), "bazaar": ("#d89040", "#ffe8a8"), "savanna": ("#d87828", "#ffe090"),
          "pyramids": ("#c87840", "#ffe0a8"), "canyon": ("#c86c3c", "#ffd8a0"), "ramen": ("#e87830", "#ffe0a0")}
RAIN = "rainy", "cafe"
STARS = "space", "lunar", "highway", "tower", "bridge", "arcade", "jazz"
FIREWORKS = "fest", "pier"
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
    elif place in SNOW:
        r = random.Random(9)
        for i in range(int(70 * amount)):
            size = r.uniform(1.6, 5)
            x = (r.random() * w + now * 9 + 22 * math.sin(now * r.uniform(.4, 1) + i)) % (w + 20) - 10
            y = (r.random() * h + now * size * 13) % (h + 20) - 10
            pygame.draw.circle(surface, "#ffffff", (int(x), int(y)), max(1, round(size)))
    elif place in FLIES:
        ring, middle = FLIES[place]
        r = random.Random(3)
        for i in range(int(22 * amount)):
            x = r.random() * w + 60 * math.sin(now * r.uniform(.15, .4) + i * 2)
            y = h * .45 + r.random() * h * .5 + 34 * math.sin(now * r.uniform(.2, .5) + i)
            if math.sin(now * r.uniform(1, 2.2) + i * 1.7) > -.2:
                pygame.draw.circle(surface, ring, (int(x), int(y)), 5)
                pygame.draw.circle(surface, middle, (int(x), int(y)), 3)
    elif place in EMBERS:                   # sparks and dust on warm air
        r = random.Random(5)
        for i in range(int(30 * amount)):
            x = (r.random() * w + now * r.uniform(6, 26) + 30 * math.sin(now * r.uniform(.5, 1.2) + i)) % (w + 20) - 10
            y = h - (r.random() * h + now * r.uniform(24, 70)) % (h + 20) + 10
            size = r.uniform(1.6, 3.6)
            pygame.draw.circle(surface, EMBERS[place][0], (int(x), int(y)), round(size + 1))
            pygame.draw.circle(surface, EMBERS[place][1], (int(x), int(y)), max(1, round(size - .6)))
    elif place == "reef":
        r = random.Random(8)
        for i in range(int(30 * amount)):
            size = r.uniform(3, 11)
            x = r.random() * w + 14 * math.sin(now * r.uniform(.8, 1.8) + i)
            y = h - (r.random() * h + now * (30 + size * 5)) % (h + 40) + 20
            pygame.draw.circle(surface, "#c8f4ff", (int(x), int(y)), round(size), 2)
            pygame.draw.circle(surface, "#ffffff", (int(x - size * .35), int(y - size * .35)), max(1, round(size * .22)))
    elif place in RAIN:
        r = random.Random(6)
        for i in range(int((90 if place == "rainy" else 0) * amount)):
            x = (r.random() * (w + 200) - now * 130) % (w + 60) - 30
            y = (r.random() * h + now * r.uniform(700, 1000)) % (h + 60) - 40
            long = r.uniform(16, 34)
            pygame.draw.line(surface, "#a8bcd8", (int(x), int(y)), (int(x - long * .17), int(y + long)), 1 if i % 3 else 2)
    elif place in STARS:                    # little lights that come and go
        r = random.Random(4)
        for i in range(int(26 * amount)):
            x, y = r.random() * w, r.random() * (sky * 1.4 if sky else h)
            on = math.sin(now * r.uniform(.8, 2.4) + i * 2.1)
            if on > .3:
                size = round(2 + 5 * (on - .3))
                pygame.draw.line(surface, "#ffffff", (int(x) - size, int(y)), (int(x) + size, int(y)), 1)
                pygame.draw.line(surface, "#ffffff", (int(x), int(y) - size), (int(x), int(y) + size), 1)
                pygame.draw.circle(surface, "#fff4d8", (int(x), int(y)), 2)
    elif place in FIREWORKS and sky:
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
