#!/usr/bin/env python3
"""Summer Riichi - riichi mahjong in the style of an early-90s TV anime."""
import array
import contextlib
import copy
import json
import math
import os
import random
import sys
import time
import warnings

import pygame

import ai
import beats
import engine
import music
import online
import pads
import rules as R
import table3d
import upscale
import visuals
from scenery import EVERY, LABELS, LIGHT, NEW, PLACES, weather
from splash import CUES, LENGTH as SPLASH_LENGTH, Splash
from rules import kind, tile_name
from wardrobe import BODY, COLOURS, OUTFITS, PEOPLE, SEATS, checked, colour_of, seated
from yaku import YAKU, english

HERE = os.path.dirname(os.path.abspath(__file__))
VERSION = "2.12"                       # shown on the title screen; the same on every system
CREDIT = "Created by: DethDatGamer A.K.A Jarron Person"
W, H = 1280, 960                       # the stage; wider screens get more garden on both sides
CX, CY = 640, 374                      # middle of the table
PINK, GOLD, CYAN, RED, GREEN = "#ff4f8b", "#ffd24a", "#4fe0ff", "#d8323c", "#5cf0a0"
INK, CREAM = "#16241f", "#fff4dc"
# who sits in each of the four seats; seat_people() fills these in
NAMES, CAST, COLORS = ["You"] * 4, list(SEATS), [""] * 4
AI_DELAY = 0.55

KANA = {"Riichi": "リーチ", "Ron": "ロン", "Tsumo": "ツモ", "Pon": "ポン",
        "Chi": "チー", "Kan": "カン"}
LINES = {
    "you": {"Riichi": ["This is it. I'm betting everything!", "One more tile. I can feel it!"],
            "Ron": ["That tile is mine!", "I've been waiting for that one!"],
            "Tsumo": ["The wall answered me!", "I drew it with my own hand!"]},
    "reika": {"Riichi": ["How dull. You never saw it coming.", "Do be careful with your next tile."],
              "Ron": ["Careless. Thank you for the gift.", "Checkmate, darling."],
              "Tsumo": ["Naturally.", "The garden always favours me."],
              "Pon": ["I'll be taking that."], "Chi": ["That will do nicely."], "Kan": ["Shall we raise the stakes?"]},
    "goro": {"Riichi": ["Heh. Sweat a little, kid.", "Thirty years I've played this wait."],
             "Ron": ["Gotcha! Pay the old man!", "Bwahaha! Straight into the trap!"],
             "Tsumo": ["Still got the magic fingers!", "That's experience, kid!"],
             "Pon": ["Hand it over!"], "Chi": ["Don't mind if I do."], "Kan": ["Go big or go home!"]},
    "kaede": {"Riichi": ["Riiiichi! No take-backs!", "My super special wait, go!"],
              "Ron": ["Got you, got you, got you!", "Ehehe! That's my tile!"],
              "Tsumo": ["I did it! I drew it!", "Lucky, lucky!"],
              "Pon": ["Yoink!"], "Chi": ["Ooh, I need that!"], "Kan": ["Four of them! Wow!"]},
    "julian": {"Riichi": ["Riichi. Nice and easy.", "Watch this. I've got rhythm today."],
               "Ron": ["Smooth, right? That's mine!", "Right on the beat!"],
               "Tsumo": ["And that's how it's done!", "Called it. Drew it."],
               "Pon": ["I'll take that, thanks."], "Chi": ["That fits just right."], "Kan": ["Turn it up! Four!"]},
    "maya": {"Riichi": ["Okay, here we go. Riichi!", "I did the maths. You're in trouble."],
             "Ron": ["Yes! Exactly the one I needed!", "Thanks, that was sweet of you!"],
             "Tsumo": ["I knew it was coming!", "Right into my hand!"],
             "Pon": ["Ooh, mine!"], "Chi": ["Perfect, thank you!"], "Kan": ["All four? Lucky me!"]},
    "terrence": {"Riichi": ["Riichi. Clock's running, y'all.", "One tile from the crown!"],
                 "Ron": ["Nothing but net!", "You walked right into it!"],
                 "Tsumo": ["Called my own shot!", "That's how champs do it!"],
                 "Pon": ["Give me that!"], "Chi": ["Smooth pass!"], "Kan": ["Four on the floor!"]},
    "imani": {"Riichi": ["Riichi. I speak this win into being.", "Patience. My tile is on its way."],
              "Ron": ["And that is my tile. Thank you.", "The answer was yours all along."],
              "Tsumo": ["Everything comes in its season.", "I drew it myself, as I should."],
              "Pon": ["That belongs with me."], "Chi": ["A lovely fit."], "Kan": ["Four corners. Balanced."]},
    "andre": {"Riichi": ["Riichi. No rush, no stress.", "Just waiting on one more, fam."],
              "Ron": ["Appreciate you!", "Yep. That's the one."],
              "Tsumo": ["Worth the wait.", "Easy does it. I win."],
              "Pon": ["I'll hold that."], "Chi": ["Right on time."], "Kan": ["Well, look at that. Four!"]},
    "nia": {"Riichi": ["Riichi! Watch and learn!", "Game on. I'm one away!"],
            "Ron": ["Buzzer beater!", "Oh, you shouldn't have!"],
            "Tsumo": ["All me, baby!", "Did you see that draw?"],
            "Pon": ["Rebound!"], "Chi": ["Assist, thank you!"], "Kan": ["Quad! Let's go!"]},
    "dante": {"Riichi": ["Riichi. Try and stop me.", "Keep your eyes on your own tiles."],
              "Ron": ["Got you cold!", "Too easy!"],
              "Tsumo": ["Luck? No. Skill.", "Boom. Right off the wall!"],
              "Pon": ["Mine now."], "Chi": ["I needed that."], "Kan": ["All four, all mine!"]},
    "simone": {"Riichi": ["Riichi. Shall we dance?", "I have a good feeling about this."],
               "Ron": ["Merci! I'll take that.", "What perfect timing!"],
               "Tsumo": ["And the curtain falls!", "Beautiful, isn't it?"],
               "Pon": ["That's my colour."], "Chi": ["Just what I ordered."], "Kan": ["An encore! Four!"]},
    "miguel": {"Riichi": ["Riichi! Here we go!", "One more and it's mine!"],
               "Ron": ["Panalo! I win!", "Thanks, friend. That's my tile!"],
               "Tsumo": ["Ayos! Drew it myself!", "Did I tell you or did I tell you?"],
               "Pon": ["Sige, I'll take it!"], "Chi": ["Nice, that connects!"], "Kan": ["Four of a kind, wow!"]},
    "amihan": {"Riichi": ["Riichi. The wind has changed.", "Listen. It's nearly here."],
               "Ron": ["The breeze carried it to me.", "Salamat. That was kind of you."],
               "Tsumo": ["It came to me by itself.", "As gentle as the morning."],
               "Pon": ["May I? Thank you."], "Chi": ["It was meant to be here."], "Kan": ["All four winds together."]},
    "ramon": {"Riichi": ["Riichi. My lola taught me this one.", "Watch closely, young ones."],
              "Ron": ["Panalo! Pay your elders!", "Fifty years of practice!"],
              "Tsumo": ["Still got it!", "Ay, what a tile!"],
              "Pon": ["Ah, I was saving a place for it."], "Chi": ["Come here, little one."], "Kan": ["Four! Like the old days!"]},
    "ligaya": {"Riichi": ["Riichi! I'm so excited!", "Eee! Only one more!"],
               "Ron": ["Yay! That's mine!", "Sorry! Not sorry!"],
               "Tsumo": ["I did it! I did it!", "Best tile ever!"],
               "Pon": ["Yay, matching ones!"], "Chi": ["Ooh, cute set!"], "Kan": ["Four? No way!"]},
    "paolo": {"Riichi": ["Riichi. Ride the wave.", "It's coming. I can hear it."],
              "Ron": ["Surf's up. I win.", "Caught it!"],
              "Tsumo": ["Smooth ride all the way in.", "Ayos. Nice and clean."],
              "Pon": ["I'll catch that one."], "Chi": ["Right in the pocket."], "Kan": ["Big wave! Four!"]},
    "tala": {"Riichi": ["Riichi! Reach for the stars!", "My lucky star is out tonight!"],
             "Ron": ["A falling star, and I caught it!", "Bright and early, I win!"],
             "Tsumo": ["Written in the stars!", "Shine! That's the one!"],
             "Pon": ["Come to me!"], "Chi": ["That lines right up!"], "Kan": ["A whole constellation!"]},
}
TITLES = ["{d} Deals the Cards of Fate!", "The Tile That Never Came", "Cicadas Over the Garden Table",
          "{d}'s Secret Wait!", "Don't Look Back at the River", "One Thousand Points of Resolve",
          "A Promise by the Lily Pond", "{d} Never Folds!", "The Dragon Sleeps in the Wall",
          "Tears of the Last Discard", "Showdown at the Summer Garden", "Who Took the Red Five?!"]


def seat_people(cast):
    """Puts four people in the seats.  Seat 0 is always called You."""
    CAST[:] = cast
    NAMES[:] = ["You"] + [PEOPLE[c][0] for c in cast[1:]]
    COLORS[:] = [PEOPLE[c][1] for c in cast]


seat_people(SEATS)


def asset(*parts):
    return os.path.join(HERE, *parts)


# the tile designs: folder in tiles/, name on screen, short description
DESIGNS = [("classic", "CLASSIC", "Ivory and orange"), ("midnight", "MIDNIGHT", "Neon on black"),
           ("jade", "JADE", "Pale green stone"), ("sakura", "SAKURA", "Blossoms and leaves"),
           ("numbers", "BIG NUMBERS", "Easy to read"), ("wood", "WOOD", "Carved and grained"),
           ("ocean", "OCEAN", "Fish and seashells"), ("space", "SPACE", "Planets and rockets"),
           ("candy", "CANDY", "Lollipops and canes"), ("autumn", "AUTUMN", "Maple and acorns"),
           ("pixel", "PIXEL", "Old game console"), ("gold", "ROYAL GOLD", "Gold on red lacquer"),
           ("brush", "BRUSH", "Black ink on paper"), ("cards", "CARDS", "Hearts, spades, clubs"),
           ("fruit", "FRUIT", "Oranges and cherries"), ("ice", "ICE", "Snowflakes and pines"),
           ("hoops", "HOOPS", "Basketball stars"), ("gridiron", "GRIDIRON", "Football stars")]
# window sizes to choose from; the picture fills any shape
SIZES = [(1024, 768), (1280, 720), (1280, 960), (1366, 768), (1600, 900), (1920, 1080), (1920, 1200), (2560, 1080),
         (2560, 1440), (3200, 1800), (3440, 1440), (3840, 2160)]
FULL_HD = 1920, 1080
ARROWS = {pygame.K_UP: "up", pygame.K_DOWN: "down", pygame.K_LEFT: "left", pygame.K_RIGHT: "right"}
# AMD's names for how much bigger the picture gets
FSR_STEPS = {1.3: "FSR Ultra Quality", 1.5: "FSR Quality", 1.7: "FSR Balanced", 2: "FSR Performance"}


def settings_file():
    home = os.path.expanduser("~")
    base = os.environ.get("APPDATA") or os.environ.get("XDG_CONFIG_HOME") or os.path.join(home, ".config")
    return os.path.join(base, "summer-riichi.json")


def load_settings():
    try:
        if hasattr(pygame, "storage"):  # the Android app keeps them itself
            return json.loads(pygame.storage.load())
        with open(settings_file(), encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save_settings(data):
    try:
        if hasattr(pygame, "storage"):
            pygame.storage.save(json.dumps(data))
            return
        os.makedirs(os.path.dirname(settings_file()), exist_ok=True)
        with open(settings_file(), "w", encoding="utf-8") as f:
            json.dump(data, f)
    except OSError:
        pass                            # not worth stopping the game for


# ------------------------------------------------------------------ sounds ---
class Sounds:
    """Little synthesised effects, placed around the table.

    Nothing here is Dolby: these are the game's own speaker, headphone and 5.1
    mixes.  A device with Dolby switched on can process them like any other sound.
    """
    RATE = 44100                        # good enough for music; the effects are made at half that
    MODES = [("speakers", "SPEAKERS", "Clear left and right"),
             ("headphones", "HEADPHONES", "3D sound around you"),
             ("surround", "SURROUND 5.1", "For home cinema speakers")]

    def __init__(self, mode="speakers", device=None):
        self.on = True
        self.volume = .8
        self.mode, self.device = mode, device
        self.base = {}                  # each effect as plain mono samples
        self.ready = {}                 # the same, mixed for a seat and a mode
        self.works = False
        self.placed = hasattr(pygame.mixer, "play_at")  # the Android app places sounds itself
        self.open()

    def modes(self):
        return self.MODES[:2] if self.placed else self.MODES

    def open(self):
        """(Re)starts the sound system for the chosen mode and device."""
        self.ready = {}
        channels = 6 if self.mode == "surround" else 2
        pygame.mixer.quit()
        for device in dict.fromkeys((self.device, None)):
            for ch in dict.fromkeys((channels, 2)):
                try:
                    pygame.mixer.init(self.RATE, -16, ch, 1024, devicename=device, allowedchanges=0)
                    self.works = True
                    break
                except pygame.error:    # no such device, or no sound card at all
                    self.works = False
            if self.works:
                break
        if self.works and not self.base:
            self.make_all()

    def devices(self):
        """Names of the speakers and headphones this computer can play through."""
        if not self.works:
            return []
        try:
            from pygame._sdl2 import audio
            return list(audio.get_audio_device_names(False))
        except Exception:               # this part of pygame has error types of its own
            return []

    def make_all(self):
        rate = pygame.mixer.get_init()[0] // (1 if self.placed else 2)
        rnd = random.Random(3)

        def make(length, fn):
            return [max(-1, min(1, fn(i / rate))) for i in range(int(rate * length))]

        noise = lambda: rnd.uniform(-1, 1)
        tone = lambda f, t: math.sin(2 * math.pi * f * t)
        saw = lambda f, t: 2 * (f * t % 1) - 1
        self.base = {
            "clack": make(.07, lambda t: (noise() * .5 + tone(1900, t) * .5) * math.exp(-t * 75)),
            "blip": make(.09, lambda t: tone(880 if t < .04 else 1320, t) * .35 * math.exp(-t * 18)),
            "call": make(.3, lambda t: (noise() * .4 + saw(220 + 900 * t, t) * .4) * math.exp(-t * 9)),
            "sting": make(1.1, lambda t: (noise() * .6 * math.exp(-t * 16)
                          + sum(saw(f, t) for f in (110, 220, 329.6, 440, 659.3)) * .13) * math.exp(-t * 3)),
            "poof": make(.5, lambda t: (noise() * .7 + tone(150 - 170 * t, t) * .6) * min(1, t * 90) * math.exp(-t * 9)),
            "card": make(1.3, lambda t: sum(tone(f, t) for f in (392, 587.3, 784)) * .2 * math.exp(-t * 2.6)),
        }

    @staticmethod
    def soften(samples, amount):
        """Takes the edge off, like a sound that has gone round your head."""
        out, last = [], 0
        for v in samples:
            last += (v - last) * amount
            out.append(last)
        return out

    def mix(self, name, seat, channels):
        """One list of samples per loudspeaker.  Seats: 0 you, 1 right, 2 across, 3 left."""
        dry = self.base[name]
        n = len(dry)
        if channels == 6:               # front left, front right, centre, bass, back left, back right
            gain = {0: (.2, .2, .6, .3, .4, .4), 1: (0, .7, 0, .3, 0, .9), 2: (.35, .35, .9, .3, 0, 0),
                    3: (.7, 0, 0, .3, .9, 0)}.get(seat, (.7, .7, .5, .4, .2, .2))
            bass = self.soften(dry, .05)
            return [[v * g for v in (bass if c == 3 else dry)] for c, g in enumerate(gain)]
        if self.mode != "headphones":
            left, right = {1: (.4, 1), 3: (1, .4)}.get(seat, (.85, .85))
            return [[v * left for v in dry], [v * right for v in dry]]
        # headphones: the far ear hears it later, quieter and duller, then the room answers
        far = self.soften(dry, .35)
        lag = 14 if seat in (1, 3) else 0
        near_g, far_g = (.95, .5) if lag else (.8, .8)
        room = {0: .08, 1: .2, 2: .32, 3: .2}.get(seat, .12)
        if seat == 2:                   # across the table: softer and further away
            dry = self.soften(dry, .6)
            far = dry
        total = n + 700
        ears = []
        for g, src, delay, echo in ((near_g, dry, 0, 340), (far_g, far if lag else dry, lag, 505)):
            ear = [0.0] * total
            for i in range(n):
                ear[i + delay] += src[i] * g
                ear[i + echo] += far[i] * room
            ears.append(ear)
        return ears if seat == 3 else ears[::-1]

    def render(self, name, seat):
        channels = 2 if not self.works else pygame.mixer.get_init()[2]
        parts = self.mix(name, seat, channels)
        data = array.array("h", bytes(2 * len(parts) * len(parts[0])))
        data = data + data              # twice the rate: a halfway step goes between every two samples
        for c, part in enumerate(parts):
            whole = [int(max(-1, min(1, v)) * 16000) for v in part]
            n = len(parts)
            data[c::n * 2] = array.array("h", whole)
            data[c + n::n * 2] = array.array("h", [(a + b) // 2 for a, b in zip(whole, whole[1:] + whole[-1:])])
        return data

    def play(self, name, seat=None):
        if not (self.on and self.works and self.volume > 0 and name in self.base):
            return
        key = (name, None if self.placed else seat)
        if key not in self.ready:
            if self.placed:
                data = array.array("h", [int(v * 16000) for v in self.base[name]])
            else:
                data = self.render(name, seat)
            self.ready[key] = pygame.mixer.Sound(buffer=data)
        sound = self.ready[key]
        if self.placed:
            pygame.mixer.play_at(sound, self.volume, -1 if seat is None else seat, self.mode)
        else:
            sound.set_volume(self.volume)
            sound.play()


# ----------------------------------------------------------------- drawing ---
MOODS = "_back", "_neutral", "_fierce", "_happy", "_cut"


class Pictures(dict):
    """The pictures in art/.  One that isn't here yet is loaded when it's asked for."""

    def __missing__(self, name):
        self[name] = im = pygame.image.load(asset("art", name + ".png")).convert_alpha()
        return im


class Art:
    def __init__(self):
        self.cache = {}
        self.fonts = {}
        t = asset("tiles")
        face = {}
        names = [f"Man{i}" for i in range(1, 10)] + [f"Pin{i}" for i in range(1, 10)] + \
                [f"Sou{i}" for i in range(1, 10)] + ["Ton", "Nan", "Shaa", "Pei", "Haku", "Hatsu", "Chun"]
        for k, n in enumerate(names):
            face[k] = pygame.image.load(f"{t}/{n}.png").convert_alpha()
        for k, n in ((4, "Man5-Dora"), (13, "Pin5-Dora"), (22, "Sou5-Dora")):
            face[k, "red"] = pygame.image.load(f"{t}/{n}.png").convert_alpha()
        self.faces = face
        self.design = "classic"
        self.place, self.phone, self.views = "garden", False, {}
        self.sets = {}                  # loaded when first needed
        self.names = {k: n for k, n in enumerate(names)}
        self.names.update({(4, "red"): "Man5-Dora", (13, "red"): "Pin5-Dora", (22, "red"): "Sou5-Dora"})
        self.wear = checked(None)       # who wears what
        self.img = Pictures()
        self.wides, self.tops = {}, {}
        self.tall, self.shelf = False, 0    # a phone held upright, and where the wood in front of you starts
        for f in os.listdir(asset("art")):
            if f[:-4].endswith(MOODS):  # people are loaded when they're first needed
                continue
            im = pygame.image.load(asset("art", f))
            self.img[f[:-4]] = im.convert() if f.startswith(("title", "table", "cover")) else im.convert_alpha()

    def keep_top(self, place, im):
        """The phone's table pictures are taller than the stage.  The extra is for squarer screens."""
        self.tops[place] = im
        low = pygame.Surface((W, H))
        low.blit(im, (0, H - im.get_height()))
        return low

    def lay_table(self, what):
        """Puts the table on the ground of a place.  In 3D the ground is tilted like the table is."""
        ground = pygame.image.load(asset("scenes", self.place + "_ground.webp")).convert()
        up = 184 if self.phone and what == "table3d" else 0     # see keep_top
        out = pygame.Surface((W, H + up))
        if what == "table3d":
            flip = pygame.transform.flip
            for back in (1, 0):         # the ground goes on, mirrored, further back and at the sides
                at = lambda x, y: self.camera.at(x, y - 1000 * back, -150)
                (x0, y0, far), (x1, _, _), (x2, y1, near), (x3, _, _) = at(-800, -560), at(800, -560), at(-800, 440), at(800, 440)
                for i in (-1, 1, 0):
                    x, dx = i * (x1 - x0), i * (x3 - x2)
                    table3d.warp(out, flip(ground, bool(i), bool(back)) if i or back else ground,
                                 (x0 + x, x1 + x, y0 + up), (x2 + dx, x3 + dx, y1 + up), far, near)
        else:
            out.blit(ground, (0, 0))
            out.blit(pygame.transform.flip(ground, False, True), (0, ground.get_height()))
        name = f"over_{what}" + ("_phone" if self.phone else "") + ".webp"
        table = pygame.image.load(asset("scenes", name)).convert_alpha()
        if self.place in LIGHT:
            lit = pygame.Surface(table.get_size(), pygame.SRCALPHA)
            lit.blit(table, (0, 0))
            c = pygame.Color(LIGHT[self.place])
            lit.fill((c.r, c.g, c.b, 255), special_flags=pygame.BLEND_RGBA_MULT)
            table = lit
        out.blit(table, (0, up))
        return out

    def view(self, what):
        """The title, table or table3d picture of the place being shown."""
        if self.place == "garden" and not self.phone:
            return self.img[what]
        key = self.place, what
        if key not in self.views:
            while len(self.views) > 5:  # they're big: keep the last few
                del self.views[next(iter(self.views))]
            if self.place == "garden":
                im = self.img[what + "_phone"]
            elif self.place in NEW and what != "title":
                im = self.lay_table(what)
            else:
                name = f"{self.place}_{what}" + ("_phone" if self.phone and what != "title" else "")
                im = pygame.image.load(asset("scenes", name + (".webp" if self.place in NEW else ".jpg"))).convert()
            if self.phone and what == "table3d":
                im = self.keep_top(self.place, im)
            if self.phone and what == "title" and self.place != "garden":     # a wide slice of the tall picture
                wide = pygame.Surface((W, H))
                wide.blit(im, (0, -60))
                im = wide
            self.views[key] = im
        return self.views[key]

    def wide(self, what, size):
        """The same picture for a screen of another shape.  Views are enlarged to cover it.
        The table has to stay where it is, so the ground around it carries on instead."""
        w, h = size
        if self.tall:
            return self.upright(what, w, h)
        if (w, h) == (W, H):
            return self.view(what)
        key = self.place, what, w, h
        if key in self.wides:
            return self.wides[key]
        while len(self.wides) > 2:
            del self.wides[next(iter(self.wides))]
        im, out = self.view(what), pygame.Surface((w, h))
        if what == "title":
            k = max(w / W, h / H)
            bw, bh = math.ceil(W * k), math.ceil(H * k)
            out.blit(pygame.transform.smoothscale(im, (bw, bh)), ((w - bw) // 2, int((h - bh) * .3)))
        else:
            ox, oy = (w - W) // 2, (h - H) // 2
            tall = pygame.Surface((W, h))
            if self.phone:
                self.view("table3d")    # makes sure its top is loaded
            sky = self.tops.get(self.place) if self.phone else None
            if sky:                     # the phone's pictures have more above
                up, deep = 184, 100
                tall.blit(sky, (0, oy - up))
            else:
                up, deep = 0, 200
            tall.blit(im, (0, oy))
            for i in range(math.ceil((oy - up) / 100)):     # neighbours are mirrored, so no seams show
                strip = pygame.Surface((W, 100))
                strip.blit(sky or im, (0, 0))
                tall.blit(strip if i % 2 else pygame.transform.flip(strip, False, True), (0, oy - up - 100 * (i + 1)))
            for i in range(math.ceil(oy / deep)):
                strip = pygame.Surface((W, deep))
                strip.blit(im, (0, deep - H))
                tall.blit(strip if i % 2 else pygame.transform.flip(strip, False, True), (0, oy + H + deep * i))
            out.blit(tall, (ox, 0))
            for side, x in ((0, 0), (1, 230 - W)):
                strip = pygame.Surface((230, h))
                strip.blit(tall, (x, 0))
                other = pygame.transform.flip(strip, True, False)
                for i in range(math.ceil(ox / 230)):
                    out.blit(strip if i % 2 else other, (ox + W + 230 * i if side else ox - 230 * (i + 1), 0))
        self.wides[key] = out
        return out

    def upright(self, what, w, h):
        """The view for a phone held upright: the middle of a menu picture, or the table on its ground."""
        key = self.place, what, w, h, self.shelf
        if key in self.wides:
            return self.wides[key]
        while len(self.wides) > 2:
            del self.wides[next(iter(self.wides))]
        out = pygame.Surface((w, h))
        if what == "title":
            im = self.img["title"] if self.place == "garden" else pygame.image.load(
                asset("scenes", self.place + ("_title.webp" if self.place in NEW else "_title.jpg"))).convert()
            iw, ih = im.get_size()
            k = max(w / iw, h / ih)
            out.blit(pygame.transform.smoothscale(im, (math.ceil(iw * k), math.ceil(ih * k))),
                     (int((w - iw * k) / 2), int((h - ih * k) * .3)))
        else:
            ground = pygame.image.load(asset("scenes", self.place + "_ground.webp")).convert()
            ox, oy = (w - W) // 2, (h - H) // 2
            for back in (2, 1, 0):      # mirrored further back and at the sides, so it goes on without seams
                at = lambda x, y: self.camera.at(x, y - 1000 * back, -150)
                (x0, y0, far), (x1, _, _), (x2, y1, near), (x3, _, _) = at(-800, -560), at(800, -560), at(-800, 440), at(800, 440)
                if y1 + oy < 0:
                    continue
                for i in (-1, 1, 0) if x2 + ox > 0 else (0,):
                    x, dx = i * (x1 - x0), i * (x3 - x2)
                    table3d.warp(out, pygame.transform.flip(ground, bool(i), bool(back % 2)) if i or back % 2 else ground,
                                 (x0 + x + ox, x1 + x + ox, y0 + oy), (x2 + dx + ox, x3 + dx + ox, y1 + oy + 1), far, near)
            table = pygame.transform.smoothscale(
                pygame.image.load(asset("scenes", "over_table3d_tall.webp")).convert_alpha(), (720, 660))
            if self.place in LIGHT:
                c = pygame.Color(LIGHT[self.place])
                table.fill((c.r, c.g, c.b, 255), special_flags=pygame.BLEND_RGBA_MULT)
            out.blit(table, (ox, oy + self.camera.cy - 300))
            y, planks = oy + self.shelf, ("#4f3226", "#472c22", "#543628")
            pygame.draw.rect(out, INK, (0, y - 4, w, 4))
            for i in range(math.ceil((h - y) / 56)):
                pygame.draw.rect(out, planks[i % 3], (0, y + i * 56, w, 56))
                grain = random.Random(i)
                for _ in range(16):
                    gy, gx = y + i * 56 + grain.randrange(8, 52), grain.randrange(-100, w)
                    pygame.draw.line(out, "#3d251c", (gx, gy), (gx + grain.randrange(80, 320), gy), 2)
                pygame.draw.rect(out, "#2c1a14", (0, y + i * 56 + 53, w, 3))
            pygame.draw.rect(out, "#d09a62", (0, y, w, 5))
        self.wides[key] = out
        return out

    def eyes(self, name, wide):
        im = self.img[name + "_cut"]
        if wide == im.get_width():
            return im
        key = "eyes", name, wide
        if key not in self.cache:
            for k in [k for k in self.cache if k[0] == "eyes" and k[2] != wide]:
                del self.cache[k]
            self.cache[key] = pygame.transform.smoothscale(im, (wide, 360 * wide // 1280))
        return self.cache[key]

    def screen_glass(self, size):
        """The old TV's scan lines and dark corners."""
        if size == self.img["tv"].get_size():
            return self.img["tv"]
        key = "tv", *size
        if key not in self.cache:
            for k in [k for k in self.cache if k[0] == "tv"]:
                del self.cache[k]
            self.cache[key] = pygame.transform.smoothscale(self.img["tv"], size)
        return self.cache[key]

    def font(self, size, big=False):
        key = (size, big)
        if key not in self.fonts:
            name = "DelaGothicOne-Regular.ttf" if big else "MPLUSRounded1c-Bold.ttf"
            self.fonts[key] = pygame.font.Font(asset("fonts", name), size)
        return self.fonts[key]

    def look(self, design):
        """The pictures of one tile design: front, glow, back and any faces of its own."""
        if design not in self.sets:
            here = set(os.listdir(asset("tiles", design)))
            load = lambda n: pygame.image.load(asset("tiles", design, n + ".png")).convert_alpha()
            pictures = {n: load(n) for n in ("front", "glow", "back")}
            pictures.update({k: load(n) for k, n in self.names.items() if n + ".png" in here})
            self.sets[design] = pictures
        return self.sets[design]

    def outfit(self, outfit, body, number):
        """An outfit in the chosen colour, ready to lay over a character."""
        key = ("outfit", outfit, body, number)
        if key not in self.cache:
            cloth = pygame.image.load(asset("outfits", f"{outfit}_{body}.png")).convert_alpha()
            trim = pygame.image.load(asset("outfits", f"{outfit}_{body}_trim.png")).convert_alpha()
            c = pygame.Color(colour_of(outfit, number))
            c = tuple(min(255, int(v * 1.12)) for v in (c.r, c.g, c.b))
            s = pygame.Surface(cloth.get_size(), pygame.SRCALPHA)
            s.blit(cloth, (0, 0))
            s.fill((*c, 255), special_flags=pygame.BLEND_RGBA_MULT)
            s.blit(trim, (0, 0))
            self.cache[key] = s
        return self.cache[key]

    def tile(self, tile, w, angle=0, glow=False, design=None):
        """A tile picture `w` pixels wide.  tile=None gives the back."""
        design = design or self.design
        key = ("tile", None if tile is None else (kind(tile), tile in R.RED_FIVES), w, angle, glow, design)
        if key in self.cache:
            return self.cache[key]
        look = self.look(design)
        big = pygame.Surface((180, 240), pygame.SRCALPHA)
        if tile is None:
            big.blit(look["back"], (0, 0))
        else:
            big.blit(look["glow" if glow else "front"], (0, 0))
            face = kind(tile) if tile not in R.RED_FIVES else (kind(tile), "red")
            if face in look:            # this design has faces of its own
                big.blit(look[face], (0, 0))
            else:
                big.blit(pygame.transform.smoothscale(self.faces[face], (150, 200)), (15, 13))
        s = pygame.transform.smoothscale(big, (w, round(w * 4 / 3)))
        if angle:
            s = pygame.transform.rotate(s, angle)
        self.cache[key] = s
        return s

    def text(self, text, size, color=CREAM, big=False, outline=0, edge=INK, slant=0, shadow=None):
        key = ("text", text, size, str(color), big, outline, str(edge), slant, str(shadow))
        if key in self.cache:
            return self.cache[key]
        if len(self.cache) > 3000:
            self.cache = {k: v for k, v in self.cache.items() if k[0] != "text"}
        f = self.font(size, big)
        core = f.render(text, True, color)
        off = max(2, size // 14) if shadow else 0
        w, h = core.get_width() + outline * 2 + off, core.get_height() + outline * 2 + off
        s = pygame.Surface((w, h), pygame.SRCALPHA)
        if shadow:
            sh = f.render(text, True, shadow)
            for a in range(12):
                s.blit(sh, (outline + off + outline * math.cos(a * math.pi / 6),
                            outline + off + outline * math.sin(a * math.pi / 6)))
        if outline:
            o = f.render(text, True, edge)
            n = max(8, outline * 4)
            for a in range(n):
                s.blit(o, (outline + round(outline * math.cos(a * 2 * math.pi / n)),
                           outline + round(outline * math.sin(a * 2 * math.pi / n))))
        s.blit(core, (outline, outline))
        if slant:                       # lean it to the right, row by row
            lean = pygame.Surface((w + int(h * slant), h), pygame.SRCALPHA)
            for y in range(h):
                lean.blit(s, (int((h - y) * slant), y), (0, y, w, 1))
            s = lean
        self.cache[key] = s
        return s

    def portrait(self, name, mood, size):
        """Body and back hair, then the outfit, then the face and front hair."""
        outfit, number = self.wear[name]
        key = ("face", name, mood, size, outfit, number)
        if key not in self.cache:
            whole = ("person", name, mood, outfit, number)
            if whole not in self.cache:
                for k in [k for k in self.cache if k[0] == "person" and k[1:3] == (name, mood)]:
                    del self.cache[k]   # keep only the outfit being worn
                s = pygame.Surface((500, 600), pygame.SRCALPHA)
                s.blit(self.img[f"{name}_back"], (0, 0))
                s.blit(self.outfit(outfit, BODY[name], number), (0, 420))
                s.blit(self.img[f"{name}_{mood}"], (0, 0))
                self.cache[whole] = s
            self.cache[key] = pygame.transform.smoothscale(self.cache[whole], (round(size * 5 / 6), size))
        return self.cache[key]

    def forget_portraits(self):
        """Called after a change of clothes, so old pictures don't pile up."""
        for k in [k for k in self.cache if k[0] in ("face", "person") and self.wear[k[1]] != k[-2:]]:
            del self.cache[k]


def rotate(x, y, seat):
    """Turn table coordinates so that each player sees their own side below."""
    for _ in range(seat):
        x, y = y, -x
    return x, y


def slab(surface, rect, fill, border=PINK, lean=14):
    """A leaning panel, the building block of every 90s title sequence."""
    x, y, w, h = rect
    pts = [(x + lean, y), (x + w, y), (x + w - lean, y + h), (x, y + h)]
    if len(fill) == 4 and not isinstance(fill, str):
        layer = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.polygon(layer, fill, [(a - x, b - y) for a, b in pts])
        surface.blit(layer, (x, y))
    else:
        (tlx, tly), (trx, try_), (brx, bry), (blx, bly) = pts
        for d, color in ((9, INK), (6, pygame.Color(fill).lerp("black", .45))):     # the panel's thickness
            pygame.draw.polygon(surface, color, [(tlx, tly), (trx, try_), (trx + d, try_ + d), (brx + d, bry + d),
                                                 (blx + d, bly + d), (blx, bly)])
        pygame.draw.polygon(surface, fill, pts)
    if border:
        pygame.draw.polygon(surface, border, pts, 3)


# --------------------------------------------------------------------- app ---
class App:
    camera = table3d.Camera(640, 348, 40, 1420, 1410)   # looks down on the 3D table
    board = 204, 204                    # the screen in the middle
    auto = False                        # auto-play: the coach's moves are made for you
    flash = None                        # (seat, words, until) lit up on it for a moment

    def __init__(self, seed=None, headless=False):
        pygame.init()
        self.settings = load_settings()
        mode, device = self.settings.get("sound"), self.settings.get("device")
        self.sounds = Sounds(mode if mode in ("speakers", "headphones", "surround") else "speakers",
                             device if isinstance(device, str) else None)
        self.testing = []               # the sound test: [(when, seat)]
        self.device_list = []
        try:
            self.desktop = pygame.display.get_desktop_sizes()[0]
        except (pygame.error, IndexError):
            self.desktop = (W, H)
        self.headless = headless
        self.art = None
        self.apply_size()
        self.art = Art()
        self.art.camera = self.camera
        pygame.display.set_icon(self.art.img["icon"])
        self.clock = pygame.time.Clock()
        self.now = 0.0
        self.scene = "cover" if headless else "splash"
        self.splash, self.splash_at = None, None
        self.demo = None                # the preview playing on the launcher screen
        self.place_page = 0
        self.cover_at = 0.0
        self.pictures = None            # the gallery, loaded when first opened
        self.picture = 0
        self.back_to = "title"
        self.page = 0
        self.buttons = []               # [(rect, action)] rebuilt every frame
        self.mouse = (0, 0)
        self.tv, self.coach = True, True
        self.seed = seed
        if self.settings.get("tiles") in [d[0] for d in DESIGNS]:
            self.art.design = self.settings["tiles"]
        if self.settings.get("place") in LABELS:
            self.art.place = self.settings["place"]
        self.art.wear = checked(self.settings.get("outfits"))
        seat_people(seated(self.settings.get("seats")))
        volume = self.settings.get("volume")
        if isinstance(volume, (int, float)) and 0 <= volume <= 1:
            self.sounds.volume = volume
        self.music = music.Music(asset("music"), self.settings)
        self.beats, self.heard = beats.Beats(), self.music     # what the visualizers listen to
        self.music.master = self.sounds.volume
        self.slider_for, self.music_at = "sounds", 0.0
        self.song_page = 0
        self.tv = self.settings.get("tv") is not False
        self.solid = self.settings.get("solid") is not False   # the 3D table
        self.boxes, self.marks, self.pictures3d = [], [], {}
        self.layer = self.layer_key = self.flying = None
        self.rivers = set()
        self.centre_at = CX, CY
        self.person = 0                 # whose clothes the wardrobe is showing
        self.tile_page = 0
        self.slider = None              # the volume bar, while it's on screen
        self.dragging = False
        self.game = None
        self.net = None                 # the online table, while you're at one
        self.typed = ""                 # the code being typed in
        self.running = True
        # game controllers
        self.pads = pads.Pads()
        self.pad_on = False             # was a controller the last thing used?
        self.named = {}                 # where each button is, by its label
        self.focus_at = None            # what the highlight was last placed for
        self.tip = None                 # (words, when) shown at the top for a moment

    def remember(self, **changes):
        self.settings.update(changes)
        save_settings(self.settings)

    # ---------------------------------------------------------- window size
    upscaler, upscale_failed = None, False
    win = None                          # the window itself, for changing its size in place
    fitted = None
    full, ox, oy, slack = None, 0, 0, 0
    notch = 0                           # kept clear at the top of an upright phone

    def size_choices(self):
        """Full screen, a window, and every size that fits this screen."""
        dw, dh = self.desktop
        return ["full", "auto"] + [s for s in SIZES if s == FULL_HD or s[0] <= dw and s[1] <= dh]

    def current_size(self):
        size = self.settings.get("size", "full")
        size = tuple(size) if isinstance(size, list) else size
        return size if size in self.size_choices() else "full"

    def fills(self, size):
        """Sizes as big as the screen itself are shown without a window frame."""
        return size == "full" or size != "auto" and (size[0] >= self.desktop[0] or size[1] >= self.desktop[1])

    def apply_size(self):
        size = self.current_size()
        if self.headless:
            self.window = pygame.display.set_mode((W, H))
        elif self.win is None:
            self.open_window(size)
        else:
            self.shape_window(size)
        self.fit()

    def shape_window(self, size):
        """Changes the window that's already there.  Opening another would flicker."""
        dw, dh = self.desktop
        if self.fills(size):
            self.win.set_fullscreen(True)
            return
        self.win.set_windowed()
        self.win.restore()
        self.win.size = (int(dw * .82), int(dh * .82)) if size == "auto" else size
        self.win.position = pygame.WINDOWPOS_CENTERED

    def open_window(self, size):
        """The graphics card draws the window if it can; otherwise pygame does.  The same window
        is kept while upscaling or the size is changed."""
        flags, start = pygame.RESIZABLE | pygame.HIDDEN, (1280, 720)
        if self.settings.get("gl") == "trying":     # it crashed the game last time
            self.remember(gl=False, upscale="off")
        self.upscaler = None
        if self.settings.get("gl") is not False:
            try:
                import moderngl     # noqa: F401  (only to see that it's there)
                self.remember(gl="trying")
                self.window = pygame.display.set_mode(start, flags | pygame.OPENGL | pygame.DOUBLEBUF)
                self.upscaler = upscale.Upscaler(self.upscale_kind(), (W, H))
                self.upscaler.show(pygame.Surface((W, H), 0, 32), start, pygame.Rect(0, 0, *start))
                pygame.display.flip()
                self.remember(gl=True, upscale_error=None)
            except ImportError as e:
                self.remember(upscale_error=repr(e)[:300])
            except Exception as e:      # no OpenGL 3.3
                self.upscaler = None
                self.remember(gl=False, upscale_error=repr(e)[:300])
                pygame.display.quit()   # leave the OpenGL window behind completely
                pygame.display.init()
        if self.upscaler is None:
            self.window = pygame.display.set_mode(start, flags)
        pygame.display.set_caption("Summer Riichi")
        if self.art:
            pygame.display.set_icon(self.art.img["icon"])
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            self.win = pygame.Window.from_display_module()
        self.win.minimum_size = 480, 320
        self.shape_window(size)
        self.win.show()

    def window_shape(self):
        """Width, height, and how much to keep clear at each end for a camera hole."""
        return *self.window_size(), 0

    def fit(self):
        """Makes the picture the same shape as the window, so it reaches every edge.  The stage,
        W x H, stays in the middle; ox and oy are the extra on each side of it."""
        shape = self.window_shape()
        if shape == self.fitted or min(shape[:2]) < 1:
            return False
        self.fitted = shape
        ww, wh, safe = shape
        k = min((ww - 2 * safe) / W, wh / H)
        self.ox = max(0, min(W, round((ww / k - W) / 2)))
        self.oy = max(0, min(H, round((wh / k - H) / 2)))
        self.slack = max(0, self.ox - math.ceil(safe / k))      # how far the side panels may move out
        self.new_picture()
        return True

    def new_picture(self):
        self.full = pygame.Surface((W + 2 * self.ox, H + 2 * self.oy), 0, 32)
        self.screen = self.full.subsurface((self.ox, self.oy, W, H))
        self.layer = self.layer_key = None
        if self.upscaler:
            self.upscaler.resize(self.full.get_size())

    def upscale_kind(self):
        kind = self.settings.get("upscale")
        return kind if kind in upscale.NAMES else "off"

    def change_upscale(self, step):
        kinds = list(upscale.NAMES)
        kind = kinds[(kinds.index(self.upscale_kind()) + step) % len(kinds)]
        self.upscale_failed = False
        if self.upscaler is None and not self.headless:     # it didn't work before: try once more
            self.remember(gl=None)
            self.win = None
            self.apply_size()
            self.fitted = None
            self.fit()
        if self.upscaler:
            try:
                self.upscaler.choose(kind)
            except Exception as e:
                self.remember(upscale_error=repr(e)[:300])
                kind, self.upscale_failed = "off", True
                self.upscaler.choose(kind)
        elif not self.headless:
            kind, self.upscale_failed = "off", True
        self.remember(upscale=kind)

    def upscale_about(self):
        if self.upscale_failed:
            return "This computer's graphics can't run it, so it's off."
        if self.upscale_kind() == "off":
            return "Sharper big screens, on AMD, Intel or NVIDIA graphics."
        scale = self.viewport().h / self.full.get_height()
        if scale <= 1:
            return "It starts working when the window is taller than 960."
        name = FSR_STEPS.get(round(scale, 2)) if self.upscale_kind() == "fsr" else None
        return f"On: the picture is made {scale:.3g} times bigger" + (f" ({name})" if name else "")

    def change_size(self, step):
        choices = self.size_choices()
        self.choose_size(choices[(choices.index(self.current_size()) + step) % len(choices)])

    def choose_size(self, size):
        self.remember(size=size)
        self.apply_size()

    def size_name(self):
        size = self.current_size()
        return {"auto": "WINDOW", "full": "FULL SCREEN"}.get(size) or f"{size[0]} x {size[1]}"

    # ----------------------------------------------------- the whole picture
    def backdrop(self, amount=0, sky=0):
        """The view behind a menu, from edge to edge."""
        self.full.blit(self.art.wide("title", self.full.get_size()), (0, 0))
        if amount:
            self.air(amount, sky)

    def air(self, amount, sky=0, place=None):
        fw, fh = self.full.get_size()
        weather(self.full, place or self.art.place, self.now, fw, fh, amount * fw / W, sky and sky + self.oy)

    def shade(self, color):
        """Darkens everything."""
        dark = pygame.Surface(self.full.get_size(), pygame.SRCALPHA)
        dark.fill(color)
        self.full.blit(dark, (0, 0))

    def stand_out(self, picture, x, y, push=None):
        """Someone standing at the bottom of the picture.  push: how far to the side they move on
        a wide screen, -1 to 1."""
        if push is None:
            push = max(-1, min(1, (x + picture.get_width() / 2) / (W / 2) - 1))
        self.full.blit(picture, (int(self.ox + x + push * self.ox), y + 2 * self.oy))

    @contextlib.contextmanager
    def slid(self, side):
        """Draws at the left (-1) or right (1) edge of a wide screen instead of on the stage."""
        dx = side * self.slack
        if not dx:
            yield
            return
        before = self.screen, self.mouse, len(self.buttons)
        self.screen = self.full.subsurface((self.ox + dx, self.oy, W, H))
        self.mouse = self.mouse[0] - dx, self.mouse[1]
        yield
        self.screen, self.mouse, n = before
        self.buttons[n:] = [(rect.move(dx, 0), act) for rect, act in self.buttons[n:]]

    # --------------------------------------------------------- small helpers
    def put(self, text, pos, size=20, anchor="topleft", **kw):
        s = self.art.text(text, size, **kw)
        r = s.get_rect(**{anchor: pos})
        self.screen.blit(s, r)
        return r

    def button(self, rect, label, action, color=PINK, size=24, tiles=(), kana=""):
        rect = pygame.Rect(rect)
        hot = rect.collidepoint(self.mouse)
        r = rect.move(0, -3 if hot else 0)
        slab(self.screen, r, GOLD if hot else color, CREAM)
        ink = INK if hot else CREAM
        x = r.centerx - sum(40 for _ in tiles) // 2
        if kana:
            self.put(kana, (x, r.y + 15), 13, "center", color=ink)
            t = self.put(label, (x, r.y + 38), size, "center", color=ink, big=True)
        else:
            t = self.put(label, (x, r.centery), size, "center", color=ink, big=True)
        for i, tile in enumerate(tiles):
            self.screen.blit(self.art.tile(tile, 36), (t.right + 10 + i * 38, r.centery - 24))
        self.named[label] = rect
        self.buttons.append((rect, action))

    def click(self, action):
        self.sounds.play("blip")
        action()

    def goto(self, scene):
        if self.scene == "visuals" and scene == self.back_to:
            self.close_visuals()
            return
        if self.net:
            if scene == "title":
                self.leave_table()
            elif scene == "wardrobe" and self.net.state == "playing":
                self.tip = "Change clothes before or after an online game", self.now
                return
        if scene in ("help", "tiles", "wardrobe", "settings", "places"):
            self.back_to = self.scene
            self.page = 0
            self.tile_page = [d[0] for d in DESIGNS].index(self.art.design) // 6
            self.place_page = self.page_of_place()
        self.scene = scene

    # ----------------------------------------------------------------- game
    def new_game(self, rounds):
        if self.net and not self.net.hosting:
            self.tip = "The host starts the next game", self.now
            return
        if self.net:
            self.sit_down(self.net.begin())
        self.game = engine.Game(list(NAMES), rounds, self.seed, human=0)
        self.flow = self.game.run()
        self.open_table()
        self.request(next(self.flow))

    def open_table(self):
        self.flash, self.auto = None, False
        self.shows = []                 # cut-ins and cards waiting to be shown
        self.show_start = None
        self.subtitle = None
        self.bubbles = []
        self.riichi_mode = False
        self.advice = None
        self.no_calls = False
        self.win_page = 0
        self.episode = 0
        self.seen_river = 0
        self.moods = {}
        self.scene = "game"
        self.new_hand = True

    def request(self, req):
        if self.net and self.net.hosting:
            self.net.show(self.game, req, self.new_hand and req.type == "turn")
        self.req = req
        self.act_at = self.now + AI_DELAY
        self.riichi_mode = False
        self.advice = None
        if self.new_hand and req.type == "turn":
            self.new_hand = False
            self.episode += 1
            if self.settings.get("place") == EVERY and self.episode > 1:
                self.travel()
            self.seen_river = 0
            self.moods = {}
            self.bubbles = []
            title = random.choice(TITLES).format(d="Our Hero" if self.game.dealer == 0
                                                 else NAMES[self.game.dealer])
            self.shows.append(dict(type="card", title=title, length=2.3))
        count = sum(len(p.river) for p in self.game.players)
        if count > self.seen_river:
            self.sounds.play("clack", self.game.last_discard)
        self.seen_river = count
        for seat, text in self.game.events:
            if text in ("Riichi", "Ron", "Tsumo"):
                self.shows.append(dict(type="cutin", seat=seat, text=text, length=1.7))
            elif text in KANA:
                self.bubbles.append((seat, text, self.now + 1.1))
                self.act_at = self.now + 1.0
                self.sounds.play("call", seat)
                self.speak(seat, text)
            if text in KANA:
                self.flash = seat, text, self.now + (2 if text not in ("Riichi", "Ron", "Tsumo") else 4)
            if text in ("Ron", "Tsumo", "Riichi"):
                self.moods[seat] = "fierce"
        self.game.events.clear()
        if req.type == "hand_over":
            self.win_page = 0
            for w in req.result.get("wins", []):
                self.moods[w["seat"]] = "happy"

    def speak(self, seat, text):
        lines = LINES[CAST[seat]].get(text)
        if lines:
            self.subtitle = (f"{NAMES[seat]}: {random.choice(lines)}", self.now + 2.6)

    def answer(self, action):
        if self.net and not self.net.hosting:
            self.tell_host(action)
            return
        if self.req.type == "hand_over":
            self.new_hand = True
        self.request(self.flow.send(action))

    def my_go(self):
        return ((not self.net or self.net.hosting or self.net_req is self.req)
                and self.req.type in ("turn", "call") and self.req.seat == 0 and not self.shows
                and self.scene == "game")

    def update(self):
        if self.scene != "splash":     # music starts once the splash is over
            if self.music.tick(self.now, min(.2, max(0, self.now - self.music_at))):
                self.remember(**self.music.saved())
        self.music_at = self.now
        if self.net:
            self.play_online()
        while self.testing and self.now >= self.testing[0][0]:
            self.sounds.play("call", self.testing.pop(0)[1])
        if self.scene != "game" and not (self.net and self.net.state == "playing" and self.game):
            return                      # an online game doesn't stop for menus
        if self.shows:
            show = self.shows[0]
            if self.show_start is None:
                self.show_start = self.now
                if show["type"] == "cutin":
                    self.sounds.play("sting", show["seat"])
                    self.speak(show["seat"], show["text"])
                else:
                    self.sounds.play("card")
            if self.now - self.show_start > show["length"]:
                self.end_show()
            return
        req, net = self.req, self.net
        if net and not net.hosting:
            if self.net_req is not req:
                return                  # already answered: the host has it now
        elif net and req.type == "hand_over" and net.left() < 0:
            self.answer(None)           # the host has wandered off
            return
        if self.auto and req.type == "hand_over" and self.scene == "game" and self.now > self.act_at + 4:
            more = self.win_page + 1 < len(req.result.get("wins", []))
            if more or not net or net.hosting:      # a guest waits for the host
                self.act_at = self.now
                self.next_page()
            return
        if req.type not in ("turn", "call") or self.now < self.act_at:
            return
        if req.seat != 0:
            if net:
                if net.hosting and (act := net.action(req.seat)):
                    self.answer(act)
                    return
                if not net.hosting or net.waiting(req.seat):
                    return
            self.answer(ai.rival(self.game, req))
            return
        if net and net.hosting and net.left() < 0:
            self.answer(ai.choose(self.game, req))
            return
        if self.auto and self.my_go():
            if self.now > self.act_at + .35:
                self.answer(ai.choose(self.game, req))
            return
        o = req.options
        if req.type == "turn":          # after riichi the drawn tile goes by itself
            if self.game.players[0].riichi and not (o["tsumo"] or o["ankan"]):
                self.answer(("discard", o["discard"][0]))
        elif self.no_calls and not o["ron"]:
            self.answer(("pass",))
        if self.coach and self.my_go() and self.advice is None:
            self.advice = self.get_advice()

    def end_show(self):
        self.shows.pop(0)
        self.show_start = None
        self.act_at = self.now + AI_DELAY

    def get_advice(self):
        """The coach thinks exactly like the computer players do."""
        a = ai.choose(self.game, self.req)
        if self.req.type == "call":
            return a, {"ron": "Take the win!", "pass": "Let this one go."}.get(
                a[0], f"Call {a[0]}, it speeds up your hand.")
        if a[0] == "tsumo":
            return a, "You've won! Press Tsumo."
        if a[0] == "kyuushu":
            return a, "Terrible hand. Ask for a redraw."
        if a[0] in ("ankan", "kakan"):
            return a, "Kan is safe here."
        if self.game.players[0].riichi:
            return a, "Discard what you drew."
        row = next((r for r in ai.rate_discards(self.game, 0, self.req.options["discard"])
                    if r[0] == a[1]), None)
        text = f"Discard {tile_name(kind(a[1]))}"
        if row:
            _, sh, useful, _ = row
            s = "" if useful == 1 else "s"
            if a[0] == "riichi":
                text = f"Riichi! Discard {tile_name(kind(a[1]))}, {useful} winning tile{s} left"
            elif sh <= 0:
                text += f": you'll be ready, {useful} winning tile{s} left"
            else:
                text += f": then {sh} away from ready"
                if useful:
                    text += f", {useful} tile{s} help"
        return a, text

    # --------------------------------------------------------------- scenes
    def draw(self):
        self.buttons, self.named = [], {}
        {"splash": self.draw_splash, "people": self.draw_people, "online": self.draw_online, "join": self.draw_join, "lobby": self.draw_lobby,
         "places": self.draw_places, "music": self.draw_music, "link": self.draw_link, "visuals": self.draw_visuals, "cover": self.draw_cover, "tiles": self.draw_designs,
         "wardrobe": self.draw_wardrobe, "settings": self.draw_settings, "sound": self.draw_sound, "gallery": self.draw_gallery,
         "title": self.draw_title, "game": self.draw_game, "help": self.draw_help}[self.scene]()
        if self.scene in ("cover", "title", "settings"):
            im = self.art.text("Version " + VERSION, 24, color=GOLD)
            r = im.get_rect(bottomleft=(self.ox - self.slack + 24, self.full.get_height() - 14))
            pygame.draw.rect(self.full, INK, r.inflate(24, 12), border_radius=12)
            self.full.blit(im, r)
        if self.scene == "cover":
            im = self.art.text(CREDIT, 24, color=GOLD)
            r = im.get_rect(bottomright=(self.full.get_width() - self.ox + self.slack - 24, self.full.get_height() - 14))
            if W < 1000:                # an upright phone is too narrow for both in one row
                r = im.get_rect(bottomleft=(self.ox - self.slack + 24, self.full.get_height() - 66))
            pygame.draw.rect(self.full, INK, r.inflate(24, 12), border_radius=12)
            self.full.blit(im, r)
        self.draw_song_note()
        if self.net and self.scene == "game":
            self.draw_net()
        self.draw_focus()
        if self.tv and not self.card_draws_tv():
            tick = int(self.now * 12)   # film grain moves at animation speed
            r = random.Random(tick)
            g = self.art.img["grain"]
            ox, oy = -r.randrange(32), -r.randrange(32)
            fw, fh = self.full.get_size()
            for gx in range(0, fw + 32, 672):
                for gy in range(0, fh + 32, 512):
                    self.full.blit(g, (gx + ox, gy + oy))
            self.full.blit(self.art.screen_glass((fw, fh)), (0, 0))

    def card_draws_tv(self):
        return self.upscaler is not None

    slices = 6

    def draw_splash(self):
        """DETH MEDIA.  Any click or key skips it."""
        if self.splash is None:
            self.splash = Splash(asset("splash"), (W, H), self.slices)
            self.splash_at = self.now
            self.splash_cues = [(when / 60, sound) for when, sound in CUES]
        elif (self.splash.w, self.splash.h) != (W, H):  # the screen was turned while it played
            self.splash = Splash(asset("splash"), (W, H), self.slices)
        t = self.now - self.splash_at
        while self.splash_cues and t >= self.splash_cues[0][0]:
            self.sounds.play(self.splash_cues.pop(0)[1])
        if t >= SPLASH_LENGTH:
            self.end_splash()
            self.draw_cover()
            return
        place, self.art.place = self.art.place, "moon"
        self.backdrop()
        self.art.place = place
        self.shade(self.splash.night(t))
        self.splash.draw(self.screen, t)
        self.air(.8, 0, "moon")

    def end_splash(self):
        self.scene, self.splash, self.cover_at = "cover", None, self.now

    # the launcher: where the video window goes, the logo's middle and size, and who stands where
    video = pygame.Rect(312, 208, 656, 492)
    logo = (640, 58, 74), (640, 148, 92)
    crowd = tuple((-8 + i * 208, 694, 306) for i in range(6))
    # who stands there: three groups take turns
    GROUPS = ((("goro", "fierce"), ("you", "fierce"), ("julian", "happy"), ("maya", "happy"), ("reika", "neutral"), ("kaede", "happy")),
              (("miguel", "fierce"), ("imani", "happy"), ("terrence", "fierce"), ("amihan", "happy"), ("dante", "happy"), ("nia", "happy")),
              (("ramon", "happy"), ("simone", "happy"), ("andre", "neutral"), ("ligaya", "happy"), ("paolo", "happy"), ("tala", "happy")))
    GROUP_TIME = 5.0

    def draw_cover(self):
        """The launcher screen: everybody, and a preview of the game.  Any click goes on to the menu."""
        s = self.screen
        self.backdrop(1, self.video.y)
        turn, t = divmod(self.now - self.cover_at, self.GROUP_TIME)
        for i, ((x, y, size), (name, mood)) in enumerate(zip(self.crowd, self.GROUPS[int(turn) % len(self.GROUPS)])):
            up = min(1, max(0, (t - i * .05) / .3)) if turn else 1      # they pop up one after another
            down = max(0, (t - self.GROUP_TIME + .3) / .3)
            hide = size * ((1 - up) ** 2 + down ** 2)
            self.stand_out(self.art.portrait(name, mood, size), x, y + int(hide + 4 * math.sin(self.now * 1.5 + x)))
        if self.demo is None:
            self.demo = self.preview()
        shown = self.demo.picture(self.now, self.video.size)
        v = self.video
        pygame.draw.rect(s, INK, v.inflate(34, 34), border_radius=22)
        pygame.draw.rect(s, "#c98a54", v.inflate(26, 26), border_radius=18)
        pygame.draw.rect(s, "#ecc48c", v.inflate(26, 26), 3, border_radius=18)
        pygame.draw.rect(s, INK, v.inflate(8, 8), border_radius=6)
        s.blit(shown, v)
        self.put(self.demo.caption, (v.centerx, v.y + (26 if H > 700 else 18)), 26 if H > 700 else 18, "center", big=True, color=CYAN,
                 outline=5, slant=.15)
        for word, (x, y, size), color, edge, shadow in (("SUMMER", self.logo[0], GOLD, INK, PINK),
                                                        ("RIICHI", self.logo[1], CREAM, "#a01848", INK)):
            self.put(word, (x, y), size, "center", big=True, color=color, outline=7, slant=.22, edge=edge, shadow=shadow)
        tall = H > 700
        r = pygame.Rect(0, 0, min(v.w - 16, 400 if tall else 290), 54 if tall else 38)
        r.center = v.centerx, v.bottom - (34 if tall else 23)
        lit = int(self.now * 2.5) % 3
        slab(s, r, RED if lit else "#8a2028", GOLD if lit else CREAM, 12)
        self.put("PRESS TO START", r.center, 29 if tall else 20, "center", big=True, outline=3)

    def preview(self):
        return Demo(self)

    def open_gallery(self):
        if self.pictures is None:
            self.pictures = [pygame.image.load(asset("gallery", f)).convert()
                             for f in sorted(os.listdir(asset("gallery")))]
        self.picture = 0
        self.scene = "gallery"

    def turn_page(self, step):
        self.picture = (self.picture + step) % len(self.pictures)

    def draw_gallery(self):
        s = self.screen
        self.full.fill("#0d1a18")
        key = ("picture", self.picture)
        if key not in self.art.cache:
            im = self.pictures[self.picture]
            k = min((W - 260) / im.get_width(), (H - 110) / im.get_height())
            self.art.cache[key] = pygame.transform.smoothscale(
                im, (int(im.get_width() * k), int(im.get_height() * k)))
        im = self.art.cache[key]
        r = im.get_rect(center=(W // 2, (H - 84) // 2))
        pygame.draw.rect(s, CREAM, r.inflate(12, 12))
        s.blit(im, r)
        self.button((14, H // 2 - 80, 96, 110), "<", lambda: self.turn_page(-1), "#7d3fa0", 44)
        self.button((W - 110, H // 2 - 80, 96, 110), ">", lambda: self.turn_page(1), "#7d3fa0", 44)
        self.button((W // 2 - 110, H - 74, 220, 64), "BACK", lambda: self.goto("title"), RED, 28)
        self.put(f"{self.picture + 1} / {len(self.pictures)}", (W - 30, H - 42), 22, "midright")

    def draw_title(self):
        s = self.screen
        self.backdrop(1, 330)
        bob = lambda i: int(3 * math.sin(int(self.now * 8) / 8 * 1.6 + i))
        for seat, x, size, y, mood in ((2, -20, 420, 546, "fierce"), (1, 742, 420, 546, "neutral"),
                                       (3, 990, 400, 566, "happy"), (0, 160, 400, 566, "fierce")):
            self.stand_out(self.art.portrait(CAST[seat], mood, size), x, y + bob(x), {0: -.8, 1: .8, 2: -1, 3: 1}[seat])
        self.put("SUMMER", (640, 118), 104, "center", big=True, color=GOLD, outline=7, slant=.22,
                 edge=INK, shadow=PINK)
        self.put("RIICHI", (640, 236), 128, "center", big=True, color=CREAM, outline=8, slant=.22,
                 edge="#a01848", shadow=INK)
        self.put("夏 休 み リ ー チ", (640, 330), 30, "center", big=True, color=PINK, outline=4, edge=CREAM)
        self.put(CREDIT, (640, 374), 24, "center", color=GOLD, outline=4)
        for i, (label, sub, act) in enumerate((
                ("SHORT GAME", "East round, about 15 minutes", lambda: self.new_game(1)),
                ("FULL GAME", "East and South rounds", lambda: self.new_game(2)),
                ("HOW TO PLAY", "Rules and winning hands", lambda: self.goto("help")),
                ("QUIT", "", self.quit))):
            y = (545 if self.is_online() else 535) + i * 94
            self.button((480, y, 320, 74 if sub else 56), label, act, (RED, "#7d3fa0", "#17666b", "#5b4030")[i], 28)
            if sub:
                self.put(sub, (640, y + 64), 14, "center", color=INK if self.buttons[-1][0].collidepoint(self.mouse) else CREAM)
        if self.is_online():
            self.button((480, 440, 320, 84), "PLAY ONLINE", self.open_online, "#2c7fb0", 30)
        self.draw_gallery_button()

    def draw_gallery_button(self):
        with self.slid(-1):
            self.button((22, 20, 210, 62), "GALLERY", self.open_gallery, "#c2453a", 25)
            self.button((22, 92, 210, 62), "TILES", lambda: self.goto("tiles"), "#17666b", 25)
            self.button((22, 164, 210, 62), "PLACES", lambda: self.goto("places"), "#2f7f56", 25)
        with self.slid(1):
            self.button((1048, 20, 210, 62), "CHARACTERS", lambda: self.goto("wardrobe"), "#7d3fa0", 20)
            self.button((1048, 92, 210, 62), "SETTINGS", lambda: self.goto("settings"), "#5b4030", 25)

    # -------------------------------------------------------------- places
    def choose_place(self, name):
        self.remember(place=name)
        if name == EVERY:
            self.travel()
        else:
            self.art.place = name

    def travel(self):
        """Somewhere else, at random."""
        self.art.place = random.choice([p[0] for p in PLACES if p[0] != self.art.place])

    def next_place(self):
        names = [p[0] for p in PLACES]
        self.choose_place(names[(names.index(self.art.place) + 1) % len(names)])
        self.tip = LABELS[self.art.place], self.now

    # the first page has the original eight and SURPRISE ME; the rest follow
    ALL_PLACES = PLACES[:8] + [(EVERY, "SURPRISE ME", "A new place every hand")] + PLACES[8:]

    def places_per_page(self):
        return 9 if H > 700 else 10

    def page_of_place(self):
        chosen = self.settings.get("place", "garden")
        at = next((i for i, p in enumerate(self.ALL_PLACES) if p[0] == chosen), 0)
        return at // self.places_per_page()

    def turn_places(self, way):
        self.place_page = (self.place_page + way) % math.ceil(len(self.ALL_PLACES) / self.places_per_page())

    def places_grid(self):
        """Columns, width and height of each place, and where they start."""
        return (3, 392, 232, 104) if H > 700 else (5, 246, 212, 62)

    def pager(self, y, h, turn, page, pages):
        """The buttons under a list with several pages."""
        self.button((290, y, 210, h), "< BACK A PAGE", lambda: turn(-1), "#7d3fa0", 18)
        self.button((530, y, 220, h), "DONE", lambda: self.goto(self.back_to), RED, 30)
        self.button((780, y, 210, h), "MORE >", lambda: turn(1), "#7d3fa0", 26)
        self.put(f"Page {page + 1} of {pages}", (1010, y + h // 2), 22, "midleft", outline=3)

    def draw_places(self):
        s = self.screen
        self.backdrop(1, 300)
        tall = H > 700
        self.put("PLACES TO PLAY", (W // 2, self.notch + (54 if tall else 30)), 54 if tall else 36, "center", big=True, color=GOLD, outline=5, slant=.2)
        cols, cw, ch, top = self.places_grid()
        chosen = self.settings.get("place", "garden")
        n = self.places_per_page()
        for i, (name, label, about) in enumerate(self.ALL_PLACES[self.place_page * n:][:n]):
            r = pygame.Rect((W // 2 - cols * cw // 2) + i % cols * cw + 6, top + i // cols * ch, cw - 12, ch - 12)
            on, hot = name == chosen, r.collidepoint(self.mouse)
            pygame.draw.rect(s, INK, r.inflate(8, 8), border_radius=12)
            pygame.draw.rect(s, "#286152" if on or hot else "#173d36", r, border_radius=8)
            box = pygame.Rect(r.x + 5, r.y + 5, r.w - 10, r.h - 64)
            if name == EVERY:
                pygame.draw.rect(s, "#7d3fa0", box, border_radius=6)
                self.put("?", box.center, 90, "center", big=True, color=GOLD, outline=6, slant=.15)
            else:
                key = "small", name, box.w
                if key not in self.art.cache:
                    im = pygame.image.load(asset("scenes", name + ("_small.webp" if name in NEW else "_small.jpg"))).convert()
                    k = max(box.w / 400, box.h / 225)
                    im = pygame.transform.smoothscale(im, (int(400 * k) + 1, int(225 * k) + 1))
                    cut = pygame.Surface(box.size)
                    cut.blit(im, ((box.w - im.get_width()) // 2, (box.h - im.get_height()) // 2))
                    self.art.cache[key] = cut
                s.blit(self.art.cache[key], box)
            self.put(label, (r.centerx, r.bottom - 42), 20 if tall else 15, "center", big=True, color=GOLD if on else CREAM)
            self.put("in use" if on else about, (r.centerx, r.bottom - 16), 16 if tall else 15, "center", color=CYAN if on else "#cfe6bf")
            if on:
                pygame.draw.rect(s, GOLD, r, 4, border_radius=8)
            self.buttons.append((r, lambda n=name: self.choose_place(n)))
        y, h = (H - 118, 80) if tall else (H - 88, 74)
        self.pager(y, h, self.turn_places, self.place_page, math.ceil(len(self.ALL_PLACES) / n))

    # --------------------------------------------------------- tile designs
    def choose_design(self, name):
        self.art.design = name
        self.remember(tiles=name)

    def next_design(self):
        names = [d[0] for d in DESIGNS]
        self.choose_design(names[(names.index(self.art.design) + 1) % len(names)])

    def designs_grid(self):
        """Columns, width and height of each design, the space between rows, where they start, tile width."""
        return (3, 400, 240, 24, 120, 62) if H > 700 else (3, 400, 206, 12, 66, 60)

    def draw_designs(self):
        s = self.screen
        self.backdrop()
        tall = H > 700
        pages = (len(DESIGNS) + 5) // 6
        self.put("TILE DESIGNS", (W // 2, self.notch + (60 if tall else 32)), 54 if tall else 38, "center", big=True,
                 color=GOLD, outline=5, slant=.2)
        cols, cw, ch, gap, top, w = self.designs_grid()
        for i, (name, label, about) in enumerate(DESIGNS[self.tile_page * 6:][:6]):
            x, y = W // 2 - (cols * (cw + 14) - 14) // 2 + i % cols * (cw + 14), top + i // cols * (ch + gap)
            r = pygame.Rect(x, y, cw, ch)
            on = self.art.design == name
            hot = r.collidepoint(self.mouse)
            slab(s, r, "#286152" if on or hot else "#173d36", GOLD if on else CREAM, 16)
            self.put(label, (x + 28, y + 12), 25, big=True, color=GOLD if on else CREAM)
            self.put("in use" if on else about, (x + 28, y + 46), 18, color=CYAN if on else "#cfe6bf")
            for j, t in enumerate((None, 12, 60, 100, 132)):    # back, 4 man, 7 pin, 8 sou, red dragon
                s.blit(self.art.tile(t, w, design=name), (x + 26 + j * (w + 8), y + (98 if tall else 88)))
            self.buttons.append((r, lambda n=name: self.choose_design(n)))
        y = H - (130 if tall else 88)
        self.pager(y, 76, lambda d: setattr(self, "tile_page", (self.tile_page + d) % pages), self.tile_page, pages)

    # ------------------------------------------------------------- wardrobe
    def dress(self, outfit=None, colour=None):
        name = CAST[self.person]
        old = self.art.wear[name]
        # a new outfit starts in its usual colour
        self.art.wear[name] = (outfit, 0) if outfit else (old[0], colour)
        self.art.forget_portraits()
        self.remember(outfits={k: list(v) for k, v in self.art.wear.items()})

    def change_person(self, step):
        """Puts the next character in this seat.  If they're sitting elsewhere, the two swap."""
        everyone = list(PEOPLE)
        self.seat_person(everyone[(everyone.index(CAST[self.person]) + step) % len(everyone)])

    def seat_person(self, new):
        """Puts somebody in the seat being dressed.  If they're sitting elsewhere, the two swap."""
        cast = list(CAST)
        if new in cast:
            cast[cast.index(new)] = cast[self.person]
        cast[self.person] = new
        seat_people(cast)
        self.remember(seats=cast)

    def people_grid(self):
        """Columns, width and height of each person, where they start, and how big the pictures are."""
        return (6, 204, 252, 86, 226) if H > 700 else (9, 138, 220, 52, 158)

    def draw_people(self):
        """Everybody at once, to pick who sits in a seat."""
        s = self.screen
        self.backdrop()
        tall = H > 700
        who = "PICK WHO YOU PLAY AS" if self.person == 0 else f"PICK RIVAL {self.person}"
        self.put(who, (W // 2, self.notch + (46 if tall else 26)), (46 if W > 1000 else 40) if tall else 32, "center", big=True, color=GOLD, outline=5, slant=.2)
        cols, cw, ch, top, size = self.people_grid()
        for i, (name, (label, color)) in enumerate(PEOPLE.items()):
            r = pygame.Rect(W // 2 - cols * cw // 2 + i % cols * cw + 5, top + i // cols * ch, cw - 10, ch - 10)
            on, hot = CAST[self.person] == name, r.collidepoint(self.mouse)
            pygame.draw.rect(s, INK, r.inflate(8, 8), border_radius=12)
            pygame.draw.rect(s, color, r, border_radius=8)
            face = self.art.portrait(name, "happy" if hot else "neutral", size)
            box = pygame.Rect(r.x, r.y, r.w, r.h - 36)
            x = (face.get_width() - box.w) // 2
            s.blit(face, (max(box.x, box.x - x), box.bottom - min(size, box.h)), (max(0, x), 0, min(face.get_width(), box.w), min(size, box.h)))
            pygame.draw.rect(s, INK, (r.x, r.bottom - 38, r.w, 38), border_radius=8)
            seat = CAST.index(name) if name in CAST else -1
            self.put(label, (r.centerx, r.bottom - 19), 23 if tall else 19, "center", color=GOLD if on else CREAM)
            if seat >= 0:               # already at the table
                self.put("YOU" if seat == 0 else f"RIVAL {seat}", (r.centerx, r.y + 14), 15, "center", outline=3, color=CYAN)
            if on or hot:
                pygame.draw.rect(s, GOLD, r, 5, border_radius=8)
            self.buttons.append((r, lambda n=name: (self.seat_person(n), setattr(self, "scene", "wardrobe"))))
        self.button((W // 2 - 110, H - 100, 220, 76) if tall else (530, H - 88, 220, 74), "DONE", lambda: setattr(self, "scene", "wardrobe"), RED, 30)

    def draw_wardrobe(self):
        s = self.screen
        self.backdrop()
        tall = H > 700
        name = CAST[self.person]
        outfit, number = self.art.wear[name]
        # who are we dressing?
        for i, who in enumerate(NAMES):
            r = pygame.Rect(20 + i * 100, 20 if tall else 8, 96, 56 if tall else 50)
            on = i == self.person
            slab(s, r, COLORS[i] if on else "#173d36", GOLD if on else CREAM, 8)
            self.put(who, r.center, 21, "center", color=CREAM)
            self.buttons.append((r, lambda n=i: setattr(self, "person", n)))
        # the mirror
        frame = pygame.Rect(20, 90, 396, 560) if tall else pygame.Rect(20, 66, 396, 434)
        pygame.draw.rect(s, INK, frame.inflate(12, 12), border_radius=14)
        pygame.draw.rect(s, COLORS[self.person], frame, border_radius=10)
        look = self.art.portrait(name, "happy" if int(self.now) % 6 == 5 else "neutral", 470 if tall else 390)
        s.blit(look, look.get_rect(center=(frame.centerx, frame.bottom - look.get_height() // 2)))
        pygame.draw.rect(s, GOLD, frame, 4, border_radius=10)
        label = next(o[1] for o in OUTFITS if o[0] == outfit)
        self.put(label, (frame.centerx, frame.y + 28), 27 if tall else 22, "center", big=True, color=GOLD, outline=4)
        # who sits here?
        y = 706 if tall else 541
        self.button((20, y - 34, 72, 68), "<", lambda: self.change_person(-1), "#7d3fa0", 34)
        pygame.draw.rect(s, INK, (112, y - 32, 212, 64), border_radius=14)
        self.put(PEOPLE[name][0], (218, y), 27, "center", big=True, color=CYAN)
        self.button((344, y - 34, 72, 68), ">", lambda: self.change_person(1), "#7d3fa0", 34)
        see = lambda: setattr(self, "scene", "people")
        if tall:
            self.button((66, y + 48, 304, 60), f"SEE ALL {len(PEOPLE)}", see, "#c2453a", 24)
        else:
            self.button((250, 450, 160, 44), f"SEE ALL {len(PEOPLE)}", see, "#c2453a", 16)
        # the outfits
        cols, cw, ch = (4, 200, 101) if tall else (6, 137, 98)
        x0, y0 = (446, 16) if tall else (440, 8)
        for i, (oid, title, usual) in enumerate(OUTFITS):
            r = pygame.Rect(x0 + i % cols * cw, y0 + i // cols * ch, cw - 8, ch - 8)
            on, hot = oid == outfit, r.collidepoint(self.mouse)
            pygame.draw.rect(s, INK, r.inflate(4, 4), border_radius=12)
            pygame.draw.rect(s, "#cfe0c4" if on else "#a9c4a4" if hot else "#8fae92", r, border_radius=10)
            key = ("peg", oid, BODY[name], number if on else 0, cw)
            if key not in self.art.cache:
                w = cw - 34
                self.art.cache[key] = pygame.transform.smoothscale(
                    self.art.outfit(oid, BODY[name], number if on else 0), (w, w * 180 // 500))
            peg = self.art.cache[key]
            s.blit(peg, peg.get_rect(center=(r.centerx, r.y + peg.get_height() // 2 + 4)))
            pygame.draw.rect(s, INK, (r.x, r.bottom - 27, r.w, 27), border_radius=8)
            self.put(self.short(title, 17 if tall else 14, r.w - 4), (r.centerx, r.bottom - 14), 17 if tall else 14, "center", color=GOLD if on else CREAM)
            if on:
                pygame.draw.rect(s, GOLD, r, 4, border_radius=10)
            self.buttons.append((r, lambda o=oid: self.dress(outfit=o)))
        # colours
        y = 647 if tall else 408
        size, gap = (54, 66) if tall else (56, 68)
        if tall:
            self.put("COLOUR", (450, y - 14), 20, color=GOLD, outline=3)
            y += 14
        for i in range(len(COLOURS)):
            r = pygame.Rect((450 if tall else 444) + i * gap, y, size, size)
            pygame.draw.rect(s, INK, r.inflate(8, 8), border_radius=14)
            pygame.draw.rect(s, colour_of(outfit, i), r, border_radius=10)
            if i == 0:
                self.put("usual", r.center, 15, "center", outline=2)
            if i == number:
                pygame.draw.rect(s, GOLD, r.inflate(6, 6), 5, border_radius=13)
            self.buttons.append((r, lambda n=i: self.dress(colour=n)))
        y = 760 if tall else 508
        self.button((450, y, 250, 72), "SURPRISE ME", self.surprise, "#17666b", 24)
        self.button((720, y, 250, 72), "RESET ALL", self.reset_clothes, "#5b4030", 24)
        self.button((990, y, 250, 72), "DONE", lambda: self.goto(self.back_to), RED, 28)

    def surprise(self):
        self.dress(outfit=random.choice(OUTFITS)[0])
        self.dress(colour=random.randrange(len(COLOURS)))

    def reset_clothes(self):
        self.art.wear = checked(None)
        self.art.forget_portraits()
        self.remember(outfits={})

    # ------------------------------------------------------------- settings
    def set_volume(self, volume):
        self.sounds.volume = max(0, min(1, round(volume, 2)))
        self.sounds.on = True
        self.music.master = self.sounds.volume
        self.music.set_loudness()

    def set_music_volume(self, volume):
        self.music.volume = max(0, min(1, round(volume, 2)))
        self.music.set_loudness()

    def step_volume(self, step):
        self.set_volume(self.sounds.volume + step)
        self.remember(volume=self.sounds.volume)

    def drag_volume(self, pos):
        amount = (pos[0] - self.slider.x) / self.slider.w
        self.set_music_volume(amount) if self.slider_for == "music" else self.set_volume(amount)

    def toggle_tv(self):
        self.tv = not self.tv
        self.remember(tv=self.tv)

    def size_about(self):
        return "The game fills any shape, edge to edge. F11: full screen on or off."

    def screen_rows(self):
        """The settings with arrows: title, what's chosen, what it means, and what the arrows do."""
        return [("RESOLUTION", self.size_name(), self.size_about(), self.change_size),
                ("UPSCALING", upscale.NAMES[self.upscale_kind()], self.upscale_about(), self.change_upscale)]

    def draw_settings(self):
        s = self.screen
        self.backdrop()
        tall = H > 700
        top = 150 if tall else 14
        slab(s, (150, top, 980, 566), (16, 44, 40, 240), GOLD, 30)
        self.put("SETTINGS", (640, top + 40), 44, "center", big=True, color=GOLD, outline=5, slant=.2)
        # volume
        y = top + 110
        self.put("VOLUME", (196, y), 25, "midleft", big=True)
        v = self.sounds.volume if self.sounds.on else 0
        self.button((450, y - 31, 74, 62), "-", lambda: self.step_volume(-.1), "#7d3fa0", 36)
        self.slider, self.slider_for = pygame.Rect(552, y - 14, 340, 28), "sounds"
        pygame.draw.rect(s, INK, self.slider.inflate(8, 8), border_radius=18)
        pygame.draw.rect(s, "#3a7a5c", self.slider, border_radius=14)
        if v > 0:
            pygame.draw.rect(s, GOLD, (self.slider.x, self.slider.y, max(28, int(self.slider.w * v)), 28), border_radius=14)
        knob = (int(self.slider.x + self.slider.w * v), self.slider.centery)
        pygame.draw.circle(s, INK, knob, 24)
        pygame.draw.circle(s, CREAM, knob, 19)
        self.button((920, y - 31, 74, 62), "+", lambda: self.step_volume(.1), "#7d3fa0", 32)
        self.put(f"{round(v * 100)}%" if v else "OFF", (1012, y), 28, "midleft", color=CYAN)
        rows = self.screen_rows()
        for y, (title, value, about, act) in zip((top + 194, top + 302) if len(rows) > 1 else (top + 240,), rows):
            self.put(title, (196, y), 25, "midleft", big=True)
            self.button((450, y - 31, 74, 62), "<", lambda act=act: act(-1), "#7d3fa0", 34)
            pygame.draw.rect(s, INK, (546, y - 28, 352, 56), border_radius=14)
            self.put(value, (722, y), 24 if len(value) < 18 else 20, "center", big=True, color=CYAN)
            self.button((920, y - 31, 74, 62), ">", lambda act=act: act(1), "#7d3fa0", 34)
            self.put(about, (722, y + 49), 18, "center", color="#cfe6bf")
        # the look
        y = top + 406
        self.put("LOOK", (196, y), 25, "midleft", big=True)
        self.button((330, y - 31, 248, 62), "3D TABLE: " + ("ON" if self.solid else "OFF"), self.toggle_solid, "#17666b", 21)
        self.button((592, y - 31, 232, 62), "OLD TV: " + ("ON" if self.tv else "OFF"), self.toggle_tv, "#17666b", 21)
        self.button((838, y - 31, 248, 62), "ONLINE: " + ("ON" if self.is_online() else "OFF"), self.toggle_online,
                    "#2c7fb0" if self.is_online() else "#5b4030", 21)
        self.button((236, top + 466, 250, 76), "MUSIC", self.open_music, "#7d3fa0", 30)
        self.button((516, top + 466, 250, 76), "SOUND", self.open_sound, "#c2453a", 30)
        self.button((796, top + 466, 250, 76), "DONE", lambda: self.goto(self.back_to), RED, 32)

    # -------------------------------------------------------------- online
    def is_online(self):
        return self.settings.get("online") is True

    def toggle_online(self):
        on = not self.is_online()
        self.remember(online=on)
        if on:
            self.tip = "PLAY ONLINE is on the title screen now", self.now
        else:
            self.tip = "Offline: the game never uses the internet", self.now
            if self.net:                # leaves the table at once
                self.goto("title")

    def own_relay(self):
        own = self.settings.get("online_server")
        return own if isinstance(own, str) and "://" in own else ""

    def open_online(self):
        self.typed = ""
        self.goto("online")

    def host_table(self):
        me, wear = CAST[0], self.art.wear
        others = [n for n in CAST[1:]] + [n for n in PEOPLE if n not in CAST]
        self.net = online.Host(me, wear[me], [(n, wear[n]) for n in others[:3]], self.own_relay())
        self.goto("lobby")

    def join_table(self):
        if len(self.typed) == 6:
            self.net = online.Guest(self.typed, CAST[0], self.art.wear[CAST[0]], self.own_relay())
            self.goto("lobby")

    def leave_table(self):
        """Back to your own rivals and wardrobe."""
        net, self.net = self.net, None
        net.close()
        self.game = None
        seat_people(seated(self.settings.get("seats")))
        self.art.wear = checked(self.settings.get("outfits"))
        self.art.forget_portraits()

    def sit_down(self, table):
        """Puts the people at an online table in the seats, in their own clothes."""
        cast = [who for who, _ in table]
        wear = {who: tuple(w) for who, w in table}
        if cast != CAST or any(self.art.wear[n] != w for n, w in wear.items()):
            seat_people(cast)
            self.art.wear.update(wear)
            self.art.forget_portraits()

    net_req, net_n = None, 0            # what the host is asking for right now

    def play_online(self):
        """Keeps up with the table.  Called every frame while there is one."""
        net = self.net
        net.poll()
        if net.state == "failed" and self.scene != "lobby":
            why = net.why
            self.goto("title")
            self.tip = why, self.now
            return
        if net.hosting or not net.waiting_states:
            return
        behind = len(net.waiting_states)
        first = self.game is None
        if behind > 5 and not first:    # fell behind: skip the show and catch up
            self.shows, self.show_start, self.act_at = [], None, 0
        if not first and (self.shows or self.now < self.act_at and behind < 3):
            return
        n, hand, game, req = net.next()
        again = self.game is not None and self.req.type == "game_over"
        self.sit_down(net.table())
        self.game = game
        if first or again:
            self.open_table()
            self.net_hand = hand
        elif hand != self.net_hand:
            self.net_hand, self.new_hand = hand, True
        self.net_n, self.net_req = n, req
        self.request(req)

    def tell_host(self, action):
        if self.net_req is not self.req or self.req.type not in ("turn", "call") or self.req.seat != 0:
            return
        self.net.answer(self.net_n, action)
        self.net_req, self.riichi_mode, self.advice = None, False, None
        if action[0] in ("discard", "riichi"):      # don't wait to hear back before moving the tile
            p, t = self.game.players[0], action[1]
            p.river.append(engine.RiverTile(t, action[0] == "riichi", t == p.drawn))
            p.hand.remove(t)
            p.hand.sort()
            p.drawn, self.game.last_discard = None, 0
            self.seen_river += 1
            self.sounds.play("clack", 0)

    def draw_net(self):
        """Who we're waiting for, and how long they have."""
        net, req, text, color = self.net, self.req, None, CREAM
        if not net.hosting and net.quiet() > 9:
            text, color = "Trying to reach the host...", PINK
        elif net.hosting and not net.link.ready:
            text, color = "Reconnecting...", PINK
        elif not self.shows and req.type in ("turn", "call"):
            if self.my_go():
                left = net.left() if net.hosting else online.LIMIT - (self.now - self.act_at)
                if left < 16:
                    text, color = f"Your turn: {max(0, int(left))} seconds", GOLD
            elif req.seat > 0 and net.humans()[req.seat] and self.now > self.act_at + 1.5:
                text = f"{NAMES[req.seat]} is thinking..."
        if text:
            im = self.art.text(text, 18, color=color)
            r = im.get_rect(center=(W // 2, self.note_at() + 20)).inflate(36, 12)
            pygame.draw.rect(self.screen, INK, r, border_radius=r.h // 2)
            self.screen.blit(im, im.get_rect(center=r.center))

    def real_person(self, seat, x, y):
        """A green light on the cards of the other real players."""
        if self.net and seat and len(self.net.humans()) == 4 and self.net.humans()[seat]:
            pygame.draw.circle(self.screen, INK, (x, y), 9)
            pygame.draw.circle(self.screen, "#6fe07a", (x, y), 6)

    def draw_online(self):
        tall = H > 700
        self.backdrop()
        top = 150 if tall else 14
        slab(self.screen, (190, top, 900, 566), (16, 44, 40, 240), GOLD, 30)
        self.put("PLAY ONLINE", (640, top + 52), 52, "center", big=True, color=GOLD, outline=5, slant=.2)
        self.put("Play with one, two or three friends. The computer fills empty seats.", (640, top + 108), 21, "center")
        self.button((250, top + 150, 380, 130), "HOST A GAME", self.host_table, RED, 34)
        self.button((650, top + 150, 380, 130), "JOIN A GAME", lambda: self.goto("join"), "#2c7fb0", 34)
        for x, line in ((440, "You get a code to share."), (840, "Type in your friend's code.")):
            self.put(line, (x, top + 302), 19, "center", color="#cfe6bf")
        for i, line in enumerate(("Games go through a free public relay, scrambled so nobody else can read them.",
                                  "No account, no names, no chat. Turn ONLINE off in Settings to stay offline.")):
            self.put(line, (640, top + 358 + i * 32), 19, "center", color=CYAN)
        self.button((530, top + 446, 220, 80), "BACK", lambda: self.goto("title"), "#5b4030", 30)

    def type_code(self, c):
        self.typed = self.typed[:-1] if c == "<" else (self.typed + c)[:6]

    def draw_join(self):
        s, tall = self.screen, H > 700
        self.backdrop()
        top = 110 if tall else 6
        slab(s, (190, top, 900, 580 if not tall else 700), (16, 44, 40, 240), GOLD, 30)
        cx = 640 if tall else 445
        self.put("TYPE THE CODE", (cx, top + 56), 44 if tall else 36, "center", big=True, color=GOLD, outline=5, slant=.2)
        for i in range(6):
            r = pygame.Rect(cx - 183 + i * 62, top + 104, 54, 70)
            pygame.draw.rect(s, INK, r.inflate(6, 6), border_radius=12)
            pygame.draw.rect(s, "#cfe0c4" if i < len(self.typed) else "#3a7a5c", r, border_radius=9)
            if i < len(self.typed):
                self.put(self.typed[i], r.center, 40, "center", big=True, color=INK)
        kx, ky, kw, kh = (460, top + 200, 116, 86) if tall else (690, top + 40, 112, 112)
        for i, c in enumerate("123456789<0"):
            x, y = kx + i % 3 * (kw + 6), ky + i // 3 * (kh + 6)
            self.button((x, y, kw, kh), c, lambda c=c: self.type_code(c), "#7d3fa0" if c == "<" else "#17666b", 34)
        x, y = kx + 2 * (kw + 6), ky + 3 * (kh + 6)
        ok = len(self.typed) == 6
        self.button((x, y, kw, kh), "JOIN", self.join_table if ok else lambda: None, RED if ok else "#5a6a5e", 28)
        if tall:
            self.button((530, top + 590, 220, 76), "BACK", lambda: self.goto("online"), "#5b4030", 28)
        else:
            self.put("The player who's hosting has it.", (cx, top + 214), 20, "center", color="#cfe6bf")
            self.button((335, top + 440, 220, 86), "BACK", lambda: self.goto("online"), "#5b4030", 28)

    def draw_lobby(self):
        """Who's at the table before the game starts."""
        s, tall, net = self.screen, H > 700, self.net
        self.backdrop()
        if net is None:
            self.goto("online")
            return
        if net.state != "lobby":
            slab(s, (290, H // 2 - 170, 700, 340), (16, 44, 40, 240), GOLD, 30)
            bad = net.state == "failed"
            self.put("NO GAME" if bad else "ONE MOMENT", (640, H // 2 - 100), 48, "center", big=True, color=PINK if bad else GOLD, outline=5, slant=.2)
            self.put(net.why if bad else "Opening a table" + "." * (1 + int(self.now * 2) % 3) if net.hosting
                     else "Looking for the game" + "." * (1 + int(self.now * 2) % 3), (640, H // 2 - 20), 22, "center")
            self.button((530, H // 2 + 50, 220, 80), "BACK", lambda: (self.goto("title"), self.goto("online")), "#5b4030", 28)
            return
        self.put("ROOM CODE", (640, 60 if tall else 26), 30 if tall else 22, "center", big=True, outline=4)
        self.put(" ".join((net.code[:3], net.code[3:])), (640, 130 if tall else 78), 92 if tall else 64, "center", big=True, color=GOLD, outline=7, shadow=PINK)
        seats, humans = net.table(), net.humans()
        me = 0 if net.hosting else net.seat
        w, h, y = 280, (420 if tall else 292), (214 if tall else 126)
        for i, (who, wear) in enumerate(seats):
            r = pygame.Rect(640 - 2 * w - 18 + i * (w + 12), y, w, h)
            label, color = PEOPLE[who]
            pygame.draw.rect(s, INK, r.inflate(10, 10), border_radius=16)
            pygame.draw.rect(s, color if humans[i] else "#4a5a50", r, border_radius=12)
            before, self.art.wear[who] = self.art.wear[who], tuple(wear)
            if before != tuple(wear):
                self.art.forget_portraits()
            size = 300 if tall else 234
            face = self.art.portrait(who, "happy" if humans[i] else "neutral", size)
            x = max(0, (face.get_width() - r.w) // 2)
            s.blit(face, (max(r.x, r.centerx - face.get_width() // 2), r.bottom - size - 56), (x, 0, min(face.get_width(), r.w), size))
            pygame.draw.rect(s, INK, (r.x, r.bottom - 58, r.w, 58), border_radius=10)
            self.put("You" if i == me else label, (r.centerx, r.bottom - 40), 25, "center", big=True, color=GOLD if i == me else CREAM)
            what = "HOST" if i == 0 else "PLAYER" if humans[i] else "computer, until someone joins"
            self.put(what, (r.centerx, r.bottom - 14), 16, "center", color=CYAN if humans[i] else "#9cc48a")
        y = 676 if tall else 440
        if net.hosting:
            self.put("Tell your friends the code. Start whenever you like.", (640, y), 21, "center", outline=3)
            self.button((250, y + 34, 300, 88), "SHORT GAME", lambda: self.new_game(1), RED, 28)
            self.button((570, y + 34, 300, 88), "FULL GAME", lambda: self.new_game(2), "#7d3fa0", 28)
            self.button((890, y + 34, 160, 88), "LEAVE", lambda: self.goto("title"), "#5b4030", 24)
        else:
            self.put("Waiting for the host to start...", (640, y), 24, "center", outline=3)
            self.button((540, y + 34, 200, 88), "LEAVE", lambda: self.goto("title"), "#5b4030", 26)

    def toggle_solid(self):
        self.solid = not self.solid
        self.layer_key = None
        self.remember(solid=self.solid)

    # --------------------------------------------------------------- music
    def open_music(self):
        self.music.look_for_songs()
        self.show_current_song()
        self.scene = "music"

    def show_current_song(self):
        songs = self.music.songs()
        self.song_page = songs.index(self.music.current) // 8 if self.music.current in songs else 0

    def music_do(self, what, *args):
        """Does something with the music, then remembers how things stand."""
        what(*args)
        self.remember(**self.music.saved())

    def next_song(self, way=1):
        if self.music.on:
            self.music.step(way, self.now)
        else:
            self.music_do(self.music.switch, True, self.now)
        self.show_current_song()

    def pick_song(self, song):
        self.music.on = True
        self.music.bad.discard(song[1])
        self.music_do(self.music.play, song, self.now)

    def pick_source(self, source):
        self.music_do(self.music.choose_source, source, self.now)
        self.show_current_song()

    # ---- playing a link
    typed = ""

    def open_link(self):
        if self.music.phone:
            self.music.phone.ask()      # the phone's own keyboard, with its paste button
            return
        self.typed, self.scene = "", "link"
        pygame.key.start_text_input()
        pygame.key.set_repeat(400, 40)

    def close_link(self):
        pygame.key.set_repeat()
        self.scene = "music"

    def type_link(self, text):
        self.typed = (self.typed + "".join(c for c in text if c.isprintable())).lstrip()[:1990]

    def paste_link(self):
        try:
            self.type_link(pygame.scrap.get_text())
        except (pygame.error, AttributeError):
            self.music.message = "Nothing to paste. Copy a link first."

    def play_link(self):
        if self.typed.strip() and self.music.add_link(self.typed, self.now):
            self.remember(**self.music.saved())
            self.close_link()

    def draw_link(self):
        s, m = self.screen, self.music
        self.backdrop(.8, 200)
        top = H // 2 - 230
        slab(s, (140, top, 1000, 460), (16, 44, 40, 245), GOLD, 26)
        self.put("PLAY A LINK", (640, top + 52), 44, "center", big=True, color=GOLD, outline=5, slant=.2)
        box = pygame.Rect(200, top + 104, 880, 74)
        pygame.draw.rect(s, INK, box, border_radius=14)
        pygame.draw.rect(s, CYAN, box, 3, border_radius=14)
        shown, size = self.typed, 24
        while shown and self.art.font(size).size(shown)[0] > 830:
            shown = shown[1:]           # the end is what's being typed
        r = self.put(shown or "https://", (box.x + 22, box.centery), size, "midleft", color=CREAM if shown else "#54706a")
        if int(self.now * 2) % 2:
            pygame.draw.rect(s, CYAN, (r.right + 3 if shown else box.x + 18, box.centery - 16, 3, 32))
        lines = ["Paste a link to a song, a radio station, a podcast feed or a page with music on it.",
                 "YouTube, Spotify and sites like them only play in their own page, so those open in your browser."]
        if m.message and "link" in m.message:
            lines[0] = m.message
        for i, line in enumerate(lines):
            self.put(line, (640, top + 212 + i * 32), 19, "center", color=GOLD if line == m.message else "#cfe6bf")
        y = top + 290
        self.button((200, y, 250, 72), "PASTE", self.paste_link, "#7d3fa0", 26)
        self.button((470, y, 250, 72), "CLEAR", lambda: setattr(self, "typed", ""), "#5b4030", 26)
        self.button((740, y, 340, 72), "PLAY", self.play_link, RED, 30)
        self.button((470, y + 88, 250, 58), "BACK", self.close_link, "#17666b", 22)

    # --------------------------------------------------------- visualizers
    visual_page, visual_at, visual_frame, visual_small, before = 0, -9.0, None, {}, ("title", "title")
    VISUAL_RATE = 1 / 20                # how often the moving picture is drawn again

    def visual_choice(self):
        pick = self.settings.get("visual", "change")
        return pick if pick in visuals.SCENES or pick == "off" else "change"

    def visual_label(self):
        pick = self.visual_choice()
        return {"off": "OFF", "change": "A NEW ONE EVERY 30 S"}.get(pick) or visuals.LABELS[pick]

    def visual_now(self):
        """The visualizer to show at this moment, or None."""
        pick = self.visual_choice()
        if pick == "off":
            return None
        if pick != "change":
            return pick
        return visuals.VISUALS[int(self.now / 30) * 11 % len(visuals.VISUALS)][0]      # 11 steps on: all 30 get a turn

    def pick_visual(self, name):
        self.remember(visual=name)

    def next_visual(self):
        names = [v[0] for v in visuals.VISUALS]
        on = self.visual_now()
        self.remember(visual=names[(names.index(on) + 1) % len(names)] if on else names[0])
        self.tip = "Visualizer: " + self.visual_label().capitalize(), self.now

    def open_visuals(self):
        self.before = self.scene, self.back_to
        self.back_to = self.scene
        on = self.visual_now()
        self.visual_page = [v[0] for v in visuals.VISUALS].index(on) // 6 if on else 0
        self.visual_small = {}
        self.scene = "visuals"

    def close_visuals(self):
        self.scene, self.back_to = self.before
        self.visual_small = {}

    def visuals_grid(self):
        """Columns, width and height of each, the space between rows, where they start, and where the two switches go."""
        if H > 700:
            return 3, 400, 268, 24, 132, ((40, 30, 300, 62), (940, 30, 300, 62))
        return 3, 400, 206, 12, 70, ((40, 10, 300, 50), (940, 10, 300, 50))

    def draw_visuals(self):
        s = self.screen
        self.backdrop(.8, 300)
        cols, cw, ch, gap, top, switches = self.visuals_grid()
        self.put("VISUALIZERS", (W // 2, top - (71 if W > 1000 and H > 700 else 36)), 46 if W > 1000 and H > 700 else 36, "center", big=True, color=GOLD, outline=5, slant=.2)
        pick, page = self.visual_choice(), self.visual_page
        level, pulse = self.beats.now(self.heard, self.now)
        shown = visuals.VISUALS[page * 6:][:6]
        turn = int(self.now * 40) % 6   # one small picture at a time, so that even slow phones keep up
        for i, (name, label, _) in enumerate(shown):
            x, y = W // 2 - (cols * (cw + 14) - 14) // 2 + i % cols * (cw + 14), top + i // cols * (ch + gap)
            r = pygame.Rect(x, y, cw, ch)
            on, hot = pick == name, r.collidepoint(self.mouse)
            if name not in self.visual_small or i == turn or self.VISUAL_RATE < .06:
                if name not in self.visual_small:
                    self.visual_small[name] = pygame.Surface((cw - 16, ch - 52))
                visuals.draw(self.visual_small[name], name, self.now, level, pulse, (ch - 52) / 100)
            pygame.draw.rect(s, GOLD if on else CREAM if hot else INK, r, border_radius=14)
            pygame.draw.rect(s, "#286152" if on or hot else "#173d36", r.inflate(-8, -8), border_radius=10)
            s.blit(self.visual_small[name], (x + 8, y + 8))
            self.put(label, (r.centerx, r.bottom - 25), 21, "center", big=True, color=GOLD if on else CREAM)
            self.buttons.append((r, lambda n=name: self.pick_visual(n)))
        self.button(switches[0], "CHANGE: " + ("ON" if pick == "change" else "OFF"),
                    lambda: self.pick_visual("change" if pick != "change" else shown[0][0]), "#2c7fb0" if pick == "change" else "#5b4030", 21)
        self.button(switches[1], "VISUALS: " + ("OFF" if pick == "off" else "ON"),
                    lambda: self.pick_visual("off" if pick != "off" else "change"), "#5b4030" if pick == "off" else "#2c7fb0", 21)
        pages = (len(visuals.VISUALS) + 5) // 6
        y = H - (130 if H > 700 else 88)
        self.pager(y, 76, lambda d: setattr(self, "visual_page", (self.visual_page + d) % pages), page, pages)

    def screen_glass(self):
        """The part of the table's screen that a visualizer can fill, measured from its middle."""
        w, h = self.board
        return -w / 2 + 29, -h / 2 + 29, w - 58, h - 58

    def moving_picture(self, name):
        """The visualizer as it looks now, lying on the table's screen."""
        info = self.settings.get("screen_info") is not False
        key = name, self.solid, info, self.camera, self.fitted
        if self.visual_frame and self.visual_frame[0] == key and 0 <= self.now - self.visual_at < self.VISUAL_RATE:
            return self.visual_frame[1]
        self.visual_at = self.now
        x, y, w, h = self.screen_glass()
        k = 1 if self.PHONE else 1.4
        face = pygame.Surface((round(w * k), round(h * k)))
        level, pulse = self.beats.now(self.heard, self.now)
        visuals.draw(face, name, self.now, level, pulse, k)
        if info:                        # darker, so that the words in front stay easy to read
            if hasattr(pygame, "paint"):
                pygame.draw.rect(face, (0, 6, 14, 100), face.get_rect())
            else:
                face.fill((150, 156, 166, 255), special_flags=pygame.BLEND_RGBA_MULT)
        if self.solid:
            done = table3d.on_screen(self.camera, face, x, y, w, h)
        else:
            done = pygame.transform.smoothscale(face, (w, h)), (CX + x, CY + y)
        self.visual_frame = key, done
        return done

    def flip_info(self):
        """A tap on the screen hides the round's details, so that the whole picture shows."""
        self.remember(screen_info=self.settings.get("screen_info") is False)

    # ---- the buttons on the table's own screen
    def play_pause(self):
        self.music_do(self.music.play_pause, self.now)

    def stop_music(self):
        self.music_do(self.music.switch, False)

    def flip_shuffle(self):
        self.music.shuffle = not self.music.shuffle
        self.remember(shuffle=self.music.shuffle)

    def short(self, text, size, width):
        """Cuts a long name so it fits."""
        if self.art.font(size).size(text)[0] <= width:
            return text
        while text and self.art.font(size).size(text + "...")[0] > width:
            text = text[:-1]
        return text + "..."

    def draw_music(self):
        s, m = self.screen, self.music
        self.backdrop(.8, 200)
        tall = H > 700
        top = 150 if tall else 8
        slab(s, (40, top, 1200, 576), (16, 44, 40, 240), GOLD, 30)
        self.put("MUSIC", (350, top + 40), 44, "center", big=True, color=GOLD, outline=5, slant=.2)
        # what's playing, with buttons round it
        box = pygame.Rect(96, top + 80, 510, 92)
        pygame.draw.rect(s, INK, box, border_radius=14)
        name = m.current[0] if m.current else "Nothing to play"
        self.put("Paused" if m.on and m.paused else "Now playing" if m.on and m.started else "Music is off" if not m.on else "", (box.x + 20, box.y + 12), 17, color=GOLD)
        self.put(self.short(name, 25, 400), (box.x + 20, box.y + 40), 25, color=CREAM if m.on else "#8fb09a")
        if m.playing():                 # little bars that dance
            for i in range(5):
                h = 10 + int(18 * abs(math.sin(self.now * (3 + i * .7) + i)))
                pygame.draw.rect(s, CYAN, (box.right - 70 + i * 11, box.bottom - 18 - h, 7, h), border_radius=2)
        y = top + 188
        self.button((96, y, 110, 64), "BACK", lambda: self.next_song(-1), "#7d3fa0", 22)
        self.button((222, y, 258, 64), "MUSIC: " + ("ON" if m.on else "OFF"),
                    lambda: self.music_do(m.switch, not m.on, self.now), "#17666b", 24)
        self.button((496, y, 110, 64), "NEXT", self.next_song, "#7d3fa0", 22)
        y = top + 282
        self.put("VOLUME", (96, y), 21, "midleft", big=True)
        self.slider, self.slider_for = pygame.Rect(236, y - 13, 280, 26), "music"
        pygame.draw.rect(s, INK, self.slider.inflate(8, 8), border_radius=18)
        pygame.draw.rect(s, "#3a7a5c", self.slider, border_radius=13)
        if m.volume > 0:
            pygame.draw.rect(s, GOLD, (self.slider.x, self.slider.y, max(26, int(280 * m.volume)), 26), border_radius=13)
        knob = (int(self.slider.x + 280 * m.volume), self.slider.centery)
        pygame.draw.circle(s, INK, knob, 22)
        pygame.draw.circle(s, CREAM, knob, 17)
        self.put(f"{round(m.volume * 100)}%", (606, y), 23, "midright", color=CYAN)
        y = top + 310
        for i, (key, label) in enumerate(music.SOURCES):
            r = pygame.Rect(96 + i * 172, y, 162, 54)
            self.button(r, label, lambda k=key: self.pick_source(k), "#286152" if m.source == key else "#173d36", 19)
            if m.source == key:
                pygame.draw.polygon(s, GOLD, [(r.x + 14, r.y), (r.right, r.y), (r.right - 14, r.bottom), (r.x, r.bottom)], 5)
        y = top + 372
        self.button((96, y + 62, 510, 54), "VISUALIZER: " + self.visual_label(), self.open_visuals, "#7d3fa0", 20)
        self.button((96, y, 162, 54), "ADD SONGS", lambda: self.music_do(m.add), "#c2453a", 17)
        self.button((268, y, 162, 54), "PLAY A LINK", self.open_link, "#2c7fb0", 17)
        self.button((440, y, 166, 54), "SHUFFLE " + ("ON" if m.shuffle else "OFF"), self.flip_shuffle, "#17666b", 14)
        if m.phone:
            lines = ["Pick songs from your phone. The game keeps its own copies.", "Tap X next to one of your songs to take it out."]
        else:
            where = m.my_folder().replace(os.path.expanduser("~"), "~", 1)
            lines = ["Drop songs or a folder on this window, or put them in:", self.short(where, 17, 500)]
        for i, line in enumerate([m.message, lines[1]] if m.message else lines):
            self.put(self.short(line, 17, 512), (351, top + 508 + i * 24), 17, "center", color=GOLD if m.message and not i else "#cfe6bf")
        # the list
        songs = m.songs()
        pages = max(1, (len(songs) + 7) // 8)
        self.song_page = min(self.song_page, pages - 1)
        for i, song in enumerate(songs[self.song_page * 8:][:8]):
            r = pygame.Rect(650, top + 28 + i * 54, 536, 48)
            on, hot = song == m.current, r.collidepoint(self.mouse)
            pygame.draw.rect(s, "#286152" if on or hot else "#173d36", r, border_radius=10)
            number = self.song_page * 8 + i + 1
            self.put(str(number), (r.x + 44, r.centery), 19, "midright", color=GOLD if on else "#8fb09a")
            own = m.own(song)
            self.put(self.short(song[0], 21, 372 if own else 440), (r.x + 60, r.centery), 21, "midleft",
                     color=PINK if song[1] in m.bad else GOLD if on else CREAM)
            if on:
                pygame.draw.rect(s, GOLD, r, 3, border_radius=10)
            self.buttons.append((r, lambda q=song: self.pick_song(q)))
            if own and (m.phone or m.is_link(song)):
                x = pygame.Rect(r.right - 52, r.y + 4, 44, 40)
                pygame.draw.rect(s, "#5b4030", x, border_radius=8)
                self.put("X", x.center, 20, "center")
                self.buttons.append((x, lambda q=song: self.take_out(q)))
            elif own:
                self.put("mine", (r.right - 16, r.centery), 16, "midright", color=CYAN)
        if not songs:
            self.put("No songs of yours yet", (918, top + 190), 26, "center", color=GOLD)
            self.put("Press ADD MY SONGS to get started", (918, top + 230), 20, "center")
        y = top + 482
        if pages > 1:
            turn = lambda d: setattr(self, "song_page", (self.song_page + d) % pages)
            self.button((650, y, 74, 64), "<", lambda: turn(-1), "#7d3fa0", 32)
            self.put(f"{self.song_page + 1} / {pages}", (782, y + 32), 22, "center")
            self.button((840, y, 74, 64), ">", lambda: turn(1), "#7d3fa0", 32)
        self.button((940, y, 246, 64), "DONE", lambda: setattr(self, "scene", "settings"), RED, 30)

    def take_out(self, song):
        """Forgets a link, or on a phone the app's copy of a song."""
        if self.music.is_link(song):
            self.music.forget_link(song)
            self.remember(**self.music.saved())
        else:
            self.music.phone.forget(song[1][5:])
        if song == self.music.current:
            self.music.current = None
            self.music.step(1, self.now)

    PHONE = False

    def note_at(self):
        """How far down short messages appear."""
        return -5 if self.PHONE else 6

    def draw_song_note(self):
        """The name of a new song slides in for a few seconds."""
        t = self.now - self.music.changed
        if not (self.music.on and self.music.current and 0 <= t < 4.2) or self.scene in ("splash", "cover", "music", "lobby") \
                or self.PHONE and self.scene != "game":    # a phone has no room to spare elsewhere
            return
        name = "♪ " + self.short(self.music.current[0], 19, 330)
        w = self.art.font(19).size(name)[0] + 48
        out = max(0, 1 - t / .3) ** 2 + max(0, (t - 3.9) / .3)
        r = pygame.Rect(W // 2 - w // 2, int(self.note_at() - (60 + self.note_at()) * out), w, 40)
        slab(self.screen, r, "#17322c", GOLD, 10)
        self.put(name, r.center, 19, "center", color=CREAM)

    def open_sound(self):
        self.device_list = self.sounds.devices()
        self.scene = "sound"

    def choose_sound(self, mode):
        self.sounds.mode = mode
        self.sounds.open()
        self.music.resume()
        self.remember(sound=mode)
        self.test_sound()

    def change_device(self, step):
        names = [None] + self.device_list
        at = names.index(self.sounds.device) if self.sounds.device in names else 0
        self.sounds.device = names[(at + step) % len(names)]
        self.sounds.open()
        self.music.resume()
        self.remember(device=self.sounds.device)
        self.test_sound()

    def test_sound(self):
        """Goes round the table: left, across, right, you."""
        self.testing = [(self.now + .25 + i * .6, seat) for i, seat in enumerate((3, 2, 1, 0))]

    def draw_sound(self):
        s = self.screen
        self.backdrop()
        top = 150 if H > 700 else 14
        slab(s, (110, top, 1060, 562), (16, 44, 40, 240), GOLD, 30)
        self.put("SOUND", (640, top + 44), 46, "center", big=True, color=GOLD, outline=5, slant=.2)
        modes = self.sounds.modes()
        w = 306
        x0 = 640 - (len(modes) * (w + 16) - 16) // 2
        for i, (mode, label, about) in enumerate(modes):
            r = pygame.Rect(x0 + i * (w + 16), top + 86, w, 176)
            on = self.sounds.mode == mode
            slab(s, r, "#286152" if on or r.collidepoint(self.mouse) else "#173d36", GOLD if on else CREAM, 14)
            self.draw_sound_icon(mode, r.centerx, r.y + 52, GOLD if on else CREAM)
            self.put(label, (r.centerx, r.y + 114), 25, "center", big=True, color=GOLD if on else CREAM)
            self.put(about, (r.centerx, r.y + 146), 18, "center", color=CYAN if on else "#cfe6bf")
            self.buttons.append((r, lambda m=mode: self.choose_sound(m)))
        y = top + 318
        if not self.sounds.works:
            self.put("No sound device was found", (640, y), 24, "center", color=PINK)
        elif not self.sounds.placed:    # a phone picks its own output
            self.put("PLAY THROUGH", (180, y), 24, "midleft", big=True)
            self.button((430, y - 32, 70, 64), "<", lambda: self.change_device(-1), "#7d3fa0", 32)
            pygame.draw.rect(s, INK, (516, y - 28, 500, 56), border_radius=14)
            name = self.sounds.device or "Automatic"
            self.put(name if len(name) < 40 else name[:38] + "...", (766, y), 21, "center", color=CYAN)
            self.button((1032, y - 32, 70, 64), ">", lambda: self.change_device(1), "#7d3fa0", 32)
        else:
            self.put("Plays through whatever your phone is connected to.", (640, y), 22, "center")
        self.put("Each player's sounds come from their side of the table.", (640, top + 384), 20, "center", color="#cfe6bf")
        self.put("Dolby or other surround effects are switched on in your device's own sound settings.",
                 (640, top + 414), 18, "center", color="#cfe6bf")
        self.button((370, top + 456, 260, 80), "TEST", self.test_sound, "#17666b", 30)
        self.button((660, top + 456, 260, 80), "DONE", lambda: setattr(self, "scene", "settings"), RED, 32)

    def draw_sound_icon(self, mode, x, y, color):
        s = self.screen
        if mode == "headphones":
            pts = [(x + 34 * math.cos(a), y + 6 - 34 * math.sin(a)) for a in [i * math.pi / 16 for i in range(17)]]
            for a, b in zip(pts, pts[1:]):
                pygame.draw.line(s, color, a, b, 7)
            for side in (-1, 1):
                pygame.draw.rect(s, color, (x + side * 34 - 9, y + 2, 18, 32), border_radius=7)
            return
        spots = [(x - 44, y), (x + 44, y)] if mode == "speakers" else [(x + d, y) for d in (-88, -44, 0, 44, 88)]
        for cx, cy in spots:
            pygame.draw.rect(s, color, (cx - 17, cy - 30, 34, 62), border_radius=7)
            pygame.draw.circle(s, INK, (cx, cy + 10), 12)
            pygame.draw.circle(s, INK, (cx, cy - 16), 6)
            pygame.draw.circle(s, color, (cx, cy + 10), 5)

    def draw_game(self):
        s, g = self.screen, self.game
        if self.solid:
            self.draw_solid()
            self.press_keys()
        else:
            self.full.blit(self.art.wide("table", self.full.get_size()), (0, 0))
            vis = self.visual_now()
            if vis:
                self.draw_centre(1, "glass")
                s.blit(*self.moving_picture(vis))
            self.draw_centre(1, "words" if vis else "all", self.settings.get("screen_info") is not False or not vis)
            self.press_keys()
            for seat in range(4):
                self.draw_side(seat)
            for box in self.marks:
                pygame.draw.rect(s, PINK, box.inflate(4, 4), 3, border_radius=5)
        self.marks = []
        self.air(.45)
        self.draw_cards()
        self.draw_hand()
        for seat, text, until in self.bubbles:
            if until > self.now:
                self.draw_bubble(seat, text)
        if self.my_go() and self.now >= self.act_at - AI_DELAY:
            self.draw_choices()
        if self.shows:
            show, t = self.shows[0], self.now - (self.show_start or self.now)
            if show["type"] == "cutin":
                self.draw_cutin(show, t)
            else:
                self.draw_episode(show, t)
        elif self.req.type == "hand_over":
            self.draw_result()
        elif self.req.type == "game_over":
            self.draw_final()
        if self.subtitle and self.subtitle[1] > self.now and (
                self.req.type in ("turn", "call") or self.shows) and not (
                self.shows and self.shows[0]["type"] == "card"):
            self.put(self.subtitle[0], (640, 700 if not self.shows else 640), 30, "center",
                     color="#ffee55", outline=3, edge="#101010", slant=.15)

    def draw_solid(self):
        """The 3D table.  It's redrawn only when a tile moves."""
        s, cam, art = self.screen, self.camera, self.art
        self.boxes = []
        for seat in range(4):
            self.draw_side(seat)
        rivers = {b.tag for b in self.boxes if b.tag}
        fresh = rivers - self.rivers
        if len(fresh) == 1 and len(rivers) > 1 and not self.shows:
            self.flying = fresh.pop(), self.now
        self.rivers = rivers
        if self.flying and (self.now - self.flying[1] > .24 or self.flying[0] not in rivers):
            self.flying = None
        moving = [b for b in self.boxes if self.flying and b.tag == self.flying[0]]
        still = sorted((b for b in self.boxes if b not in moving), key=lambda b: b.order())
        key = art.design, art.place, tuple(b.key() for b in still)
        if key != self.layer_key:
            self.layer_key = key
            if len(self.pictures3d) > 700:
                self.pictures3d = {}
            whole = self.layer or pygame.Surface(self.full.get_size())
            whole.blit(art.wide("table3d", self.full.get_size()), (0, 0))
            layer = whole.subsurface((self.ox, self.oy, W, H))
            shade = pygame.Surface((W, H), pygame.SRCALPHA)
            bw, bh = self.board
            for shape in [table3d.Box(1, "flat", 0, 0, bw + 10, bh + 10, 0).shadow(cam)] + [b.shadow(cam) for b in still]:
                pygame.draw.polygon(shade, "#062420", shape)
            shade.set_alpha(105)
            layer.blit(shade, (0, 0))
            for b in still:
                k = art.design, b.key()
                if k not in self.pictures3d:
                    self.pictures3d[k] = table3d.picture(cam, art, b)
                layer.blit(*self.pictures3d[k])
            self.layer = whole
        self.full.blit(self.layer, (0, 0))
        vis = self.visual_now()
        info = self.settings.get("screen_info") is not False or not vis
        key = ("console", self.screen_state(), bool(vis), info)
        if key not in art.cache:
            for old in [c for c in art.cache if c[0] == "console" and c[1][:5] != key[1][:5]]:
                del art.cache[old]
            w, h = self.board
            face = pygame.Surface((w * 2, h * 2), pygame.SRCALPHA)
            self.screen, self.centre_at = face, (w, h)
            self.draw_centre(2, "glass" if vis else "all")
            if vis:                  # the words lie in front of the picture
                front = pygame.Surface((w * 2, h * 2), pygame.SRCALPHA)
                self.screen = front
                self.draw_centre(2, "words", info)
            self.screen, self.centre_at = s, (CX, CY)
            art.cache[key] = (table3d.console(cam, face, w, h),
                              table3d.on_screen(cam, front, -w / 2, -h / 2, w, h, k=1 if self.PHONE else 2) if vis else None)
        glass, front = art.cache[key]
        s.blit(*glass)
        if vis:
            s.blit(*self.moving_picture(vis))
            s.blit(*front)
        for b in moving:                # a discard flies in from its player
            t = min(1, (self.now - self.flying[1]) / .2)
            fx, fy = rotate(0, self.throw[b.tag[0] % 2], b.tag[0])
            b.x, b.y = fx + (b.x - fx) * t, fy + (b.y - fy) * t
            b.z = 90 * math.sin(math.pi * t) * (1 - t * .3)
            pts = b.shadow(cam)         # only as big as the shadow is, since this is made for every picture
            left, top = int(min(p[0] for p in pts)) - 1, int(min(p[1] for p in pts)) - 1
            shade = pygame.Surface((max(p[0] for p in pts) - left + 2, max(p[1] for p in pts) - top + 2), pygame.SRCALPHA)
            pygame.draw.polygon(shade, "#062420", [(x - left, y - top) for x, y in pts])
            shade.set_alpha(90)
            s.blit(shade, (left, top))
            s.blit(*table3d.picture(cam, art, b))
        for b in self.marks:
            if b not in moving:
                pts = b.top(cam)
                pygame.draw.polygon(s, PINK, pts, 4)

    throw = 270, 270                    # how far away a thrown tile starts: ends, sides

    # ---- the screen in the middle of the table
    def seat_name(self, seat, end=""):
        """YOUR for you, IMANI'S for Imani; without an ending, YOU and IMANI."""
        if seat == 0:
            return "YOUR" if end else "YOU"
        return NAMES[seat].upper() + end

    def screen_news(self):
        """(words, colour) for the line that changes at the bottom of the screen."""
        g = self.game
        if self.flash and self.now < self.flash[2]:
            seat, text, _ = self.flash
            return f"{self.seat_name(seat)}: {text.upper()}!", COLORS[seat]
        if self.req.type == "hand_over":
            wins = self.req.result.get("wins")
            return (" + ".join(self.seat_name(w["seat"]) for w in wins) + (" WIN!" if len(wins) > 1 or wins[0]["seat"] == 0 else " WINS!")
                    if wins else "DRAW"), RED
        if self.auto and (self.my_go() or int(self.now / 3) % 2):
            return "AUTO-PLAY", "#2c7fb0"
        if self.my_go():
            return ("YOUR TURN" if self.req.type == "turn" else "TAKE IT?"), "#c2453a"
        page = int(self.now / 3) % (5 if self.music.playing() else 4)
        order = g.ranking()
        me = order.index(0)
        if page == 1:
            gap = abs(g.players[order[1 if me == 0 else 0]].score - g.players[0].score)
            return (f"1ST BY {gap:,}" if me == 0 else f"YOU'RE {('', '2ND', '3RD', '4TH')[me]}: -{gap:,}"), None
        if page == 4:
            return "♪ " + self.short(self.music.current[0], 14, 190), None
        if page == 3:
            return f"HONBA {g.honba}    BETS {g.sticks}", None
        if page == 2:
            return f"YOUR WIND: {R.WIND_NAMES[g.seat_wind(0) - 27].upper()}", None
        return f"{self.seat_name(g.turn, chr(39) + 'S')} TURN", None

    def screen_state(self):
        """Everything the screen shows.  It's drawn again only when this changes."""
        g = self.game
        up = None if self.shows else g.turn
        return (g.round_name, len(g.live), g.honba, g.sticks, tuple(g.dora), up, int(self.now * 3) % 2 if up is not None else 0,
                g.dealer, self.screen_news(), tuple((p.score, bool(p.riichi)) for p in g.players),
                self.music.playing(), bool(self.music.on and self.music.started))

    def draw_centre(self, k=1, part="all", info=True):
        """The table's screen, drawn k times its size so that it stays sharp when tilted.
        part: the glass with everyone's points, the words, or all of it.  Without info, only the buttons and news."""
        g, s, art = self.game, self.screen, self.art
        round_name, left, honba, sticks, dora, up, lit, dealer, (news, banner), people, playing, music_on = self.screen_state()
        w, h = self.board
        wide = w > h * 1.5
        cx, cy = self.centre_at
        x0, y0 = cx - w * k // 2, cy - h * k // 2
        box = lambda x, y, bw, bh: pygame.Rect(round(x0 + x * k), round(y0 + y * k), round(bw * k), round(bh * k))
        fill = lambda color, *r, round_=0: pygame.draw.rect(s, color, box(*r), border_radius=int(round_ * k))
        alarm = any(riichi for _, riichi in people)
        low = left <= 10
        glass, line, glow = ("#1c0c14", "#2b121d", "#ff5a6e") if alarm else ("#04181d", "#08252c", CYAN)
        if part != "words":
            fill("#05080a", 0, 0, w, h, round_=9)
            fill(glass, 4, 4, w - 8, h - 8, round_=7)
            for y in range(6, h - 6, 4):        # the lines you see on any screen
                fill(line, 6, y, w - 12, 2)
        edge = round(1.7 * k) if part == "words" else 0     # an outline, to stand out from the picture

        def words(text, x, y, size, color=CREAM, big=False, room=None):
            im = art.text(text, round(size * k), color=color, big=big, outline=edge)
            while room and im.get_width() - 2 * edge > room * k and size > 9:
                size -= 1
                im = art.text(text, round(size * k), color=color, big=big, outline=edge)
            s.blit(im, im.get_rect(center=(round(x0 + x * k), round(y0 + y * k))))

        # each player's wind, points and riichi light along their own side
        deep = 28 if wide else 27
        for seat, (score, riichi) in enumerate(people if part != "words" else ()):
            side = seat % 2
            long = (h if side else w) - 2 * deep - 6
            strip = pygame.Surface((round(long * k), round((deep - 5) * k)), pygame.SRCALPHA)
            on = up == seat
            paper = GOLD if on and lit else "#c9962c" if on else "#b3283a" if riichi else "#0f3a42"
            ink = INK if on else CREAM
            pygame.draw.rect(strip, paper, strip.get_rect(), border_radius=int(5 * k))
            size = (17 if side else 21) if wide else 19
            chip = pygame.Rect(round(3 * k), round(3 * k), round((deep - 11) * k), round((deep - 11) * k))
            pygame.draw.rect(strip, "#d8323c" if seat == dealer else "#05181c", chip, border_radius=int(4 * k))
            im = art.text(R.WIND_NAMES[g.seat_wind(seat) - 27][0], round(15 * k), color=CREAM, big=True)
            strip.blit(im, im.get_rect(center=chip.center))
            im = art.text(str(score) if side and wide else f"{score:,}", round(size * k), color=ink)
            mid = (chip.right + strip.get_width()) // 2 - (0 if not riichi or side and wide else round(10 * k))
            strip.blit(im, im.get_rect(center=(mid, strip.get_height() // 2)))
            if riichi:                          # their 1,000-point stick
                r = pygame.Rect(strip.get_width() - round(25 * k), strip.get_height() // 2 - round(4 * k), round(20 * k), round(8 * k))
                if not (side and wide):
                    pygame.draw.rect(strip, "#fffaf0", r, border_radius=int(3 * k))
                    pygame.draw.circle(strip, RED, r.center, max(2, round(2.4 * k)))
            if seat:
                strip = pygame.transform.rotate(strip, 90 * seat)
            dx, dy = rotate(0, ((w if side else h) / 2 - deep / 2 - 2) * k, seat)
            s.blit(strip, strip.get_rect(center=(round(cx + dx), round(cy + dy))))
        if part == "glass":
            return

        def tiles_left(x, y, room):
            color = "#ff5a6e" if low else glow
            fill("#0b2e35" if not alarm else "#3a1622", x, y, room, 7, round_=3)
            if left:
                fill(color, x, y, max(4, room * min(left, 70) / 70), 7, round_=3)

        def bonus(x, y, tw):
            """The bonus tiles themselves, middle at x."""
            kinds = list(dict.fromkeys(dora))
            step = tw + 2
            start = x - (len(kinds) * step - 2) / 2
            for i, kd in enumerate(kinds):
                s.blit(art.tile(kd * 4 + 1, round(tw * k), 0, True), (round(x0 + (start + i * step) * k), round(y0 + y * k)))

        mx, my = w / 2, h / 2
        if not info:
            ty, tw_, th_, size, nx = (my + 32, w - 2 * deep - 134, 24, 17, mx - 58) if wide else (my + 56, w - 2 * deep - 12, 23, 14, mx)
        elif wide:
            a = mx - 72
            words(round_name, a, my - 30, 25, GOLD, True, 130)
            words(f"{left} TILES LEFT", a, my - 7, 16, "#ff8a98" if low else CREAM, room=130)
            tiles_left(a - 64, my + 7, 128)
            n = max(1, len(set(dora)))
            tw = (32, 30, 25, 19, 15)[n - 1]
            row = 48 + n * (tw + 2)             # the word and the tiles, side by side
            words("DORA", mx + 72 - row / 2 + 21, my - 14, 16, GOLD)
            bonus(mx + 72 + row / 2 - n * (tw + 2) / 2, my - 14 - tw * 2 / 3, tw)
            ty, tw_, th_, size, nx = my + 32, w - 2 * deep - 134, 24, 17, mx - 58
        else:
            words(round_name, mx, my - 61, 23, GOLD, True, 148)
            words(f"{left} TILES LEFT", mx, my - 40, 14, "#ff8a98" if low else CREAM)
            tiles_left(mx - 66, my - 30, 132)
            n = max(1, len(set(dora)))
            tw = (27, 27, 27, 22, 17)[n - 1]
            row = 44 + n * (tw + 2)             # the word and the tiles, side by side
            words("DORA", mx - row / 2 + 18, my + 1, 13, GOLD)
            bonus(mx + row / 2 - n * (tw + 2) / 2, my + 1 - tw * 2 / 3, tw)
            ty, tw_, th_, size, nx = my + 56, w - 2 * deep - 12, 23, 14, mx
        if info or banner:
            fill(banner or ("#0b2e35" if not alarm else "#3a1622"), nx - tw_ / 2, ty - th_ / 2, tw_, th_, round_=5)
            words(news, nx, ty, size, CREAM if banner else glow, room=tw_ - 10)
        # the music: play or pause, and stop
        for i, (x, y, bw, bh) in enumerate(self.music_keys()):
            fill("#1f7a86" if i == 0 or music_on else "#12343a", mx + x, my + y, bw, bh, round_=6)
            ix, iy, ink = mx + x + bw / 2, my + y + bh / 2, CREAM if i == 0 or music_on else "#4c6c70"
            if i:
                fill(ink, ix - 6, iy - 6, 12, 12, round_=1)
            elif playing:
                fill(ink, ix - 7, iy - 7, 5, 14, round_=1)
                fill(ink, ix + 2, iy - 7, 5, 14, round_=1)
            else:
                pygame.draw.polygon(s, ink, [(round(x0 + (ix + a) * k), round(y0 + (iy + b) * k)) for a, b in ((-6, -8), (8, 0), (-6, 8))])

    def music_keys(self):
        """The two music buttons on the screen: x, y, width and height, measured from its middle."""
        if self.board[0] > self.board[1] * 1.5:
            return (28, 19, 52, 26), (86, 19, 52, 26)
        return (-69, 20, 67, 23), (2, 20, 67, 23)

    def press_keys(self):
        """Makes the music buttons work where they appear on the table."""
        if self.shows or self.req.type not in ("turn", "call") or self.scene != "game":
            return
        if self.visual_now():           # the rest of the screen: a tap hides or shows the round's details
            x, y, w, h = self.screen_glass()
            a, b = (self.camera.at(u, v, 2)[:2] for u, v in ((x, y), (x + w, y + h * .6))) if self.solid else ((CX + x, CY + y), (CX + x + w, CY + y + h * .6))
            self.buttons.append((pygame.Rect(a[0], a[1], b[0] - a[0], b[1] - a[1]), self.flip_info))
        for (x, y, w, h), act in zip(self.music_keys(), (self.play_pause, self.stop_music)):
            if self.solid:
                pts = [self.camera.at(u, v, 2)[:2] for u in (x, x + w) for v in (y, y + h)]
                left, top = min(p[0] for p in pts), min(p[1] for p in pts)
                r = pygame.Rect(left, top, max(p[0] for p in pts) - left, max(p[1] for p in pts) - top)
            else:
                r = pygame.Rect(CX + x, CY + y, w, h)
            self.buttons.append((r.inflate(4, 30 if self.PHONE else 12), act))
            if r.collidepoint(self.mouse):
                pygame.draw.rect(self.screen, GOLD, r.inflate(4, 4), 3, border_radius=7)

    def table_tile(self, tile, x, y, seat, w, sideways=False, stand=False, tag=None):
        glow = tile is not None and kind(tile) in self.game.dora
        angle = (90 * seat + (90 if sideways else 0)) % 360
        if self.solid:
            x, y = rotate(x, y, seat)
            h = round(w * 4 / 3)
            if stand:
                box = table3d.Box(None, "side" if seat % 2 else "back", x, y, w, h, w * .62)
            else:
                box = table3d.Box(tile, "flat", x, y, *((h, w) if angle % 180 else (w, h)), w * .5, angle, glow, tag)
            self.boxes.append(box)
            return box
        im = self.art.tile(tile, w, angle, glow)
        x, y = rotate(x, y, seat)
        r = im.get_rect(center=(round(CX + x), round(CY + y)))
        self.screen.blit(im, r)
        return r

    def draw_side(self, seat):
        p = self.game.players[seat]
        w, h = 36, 48
        # the river: rows of six, riichi tile sideways
        shown = [r for r in p.river if not r.called]
        riichi_gone = next((i for i, r in enumerate(p.river) if r.riichi and r.called), None)
        turned = next((r for r in shown if r.riichi), None)
        if riichi_gone is not None:     # riichi tile was called: turn the next one
            turned = next((r for r in p.river[riichi_gone:] if not r.called), None)
        x, row = -w * 3, 0
        r = None
        for i, rt in enumerate(shown):
            if i % 6 == 0 and i < 18:
                x, row = -w * 3, i // 6
            side = rt is turned
            tw = h if side else w
            r = self.table_tile(rt.tile, x + tw / 2, (146 if self.solid else 133) + row * (h + 1) + (5 if side else 0),
                                seat, w, side, tag=(seat, i, rt.tile))
            x += tw + 1
        if r and self.game.last_discard == seat and p.river and not p.river[-1].called \
                and self.req.type in ("turn", "call"):
            self.marks.append(r)
        if seat == 0:
            return
        # their hand (face down until it's shown) and melds
        res = self.req.result if self.req.type == "hand_over" and not self.shows else None
        show = res and (any(v["seat"] == seat for v in res.get("wins", []))
                        or res.get("tenpai", [0] * 4)[seat])
        w = 28
        depth = 291 if self.solid else 310
        x = -262
        for t in p.hand:
            gap = 6 if t == p.drawn else 0
            self.table_tile(t if show else None, x + gap + w / 2, depth, seat, w, stand=not show)
            x += w + 1
        x = 264
        for m in p.melds:
            for tile, side in reversed(self.meld_layout(m, seat)):
                tw = 37 if side else w
                self.table_tile(tile, x - tw / 2, depth + (4 if side else 0), seat, w, side)
                x -= tw + 1
            x -= 5

    def meld_layout(self, m, seat):
        """[(tile or None, sideways)] - the turned tile points at who gave it."""
        if m.type == "ankan":
            return [(None, False), (m.tiles[1], False), (m.tiles[2], False), (None, False)]
        rest = [(t, False) for t in m.tiles if t != m.called]
        pos = {3: 0, 2: 1, 1: len(rest)}[(m.source - seat) % 4]
        rest.insert(pos, (m.called, True))
        return rest

    def draw_cards(self):
        """The panels either side of the table."""
        for side in (-1, 1):
            with self.slid(side):
                self.draw_column(side)

    def draw_column(self, side):
        g, s = self.game, self.screen
        if side < 0:
            self.draw_dora()
        for seat, x, y in ((3, 14, 196), (0, 14, 470)) if side < 0 else ((2, 1022, 20), (1, 1022, 262)):
            self.draw_player(seat, x, y)
        if side > 0:
            self.draw_side_buttons()

    def draw_dora(self):
        g, s = self.game, self.screen
        slab(s, (14, 20, 244, 156), (16, 44, 40, 225), GOLD)
        self.put("DORA INDICATORS", (40, 30), 16, color=GOLD)
        for i in range(5):
            t = g.indicators[i] if i < len(g.indicators) else None
            self.stand(t, 40, (30 + i * 42, 58 if self.solid else 54))
        d = ", ".join(dict.fromkeys(tile_name(k) for k in g.dora))
        self.put("Bonus: " + d, (32, 116), 17)
        self.put(f"Round wind: {R.WIND_NAMES[g.round_wind - 27]}", (30, 142), 15, color="#cfe6bf")

    def draw_player(self, seat, x, y):
        g, s = self.game, self.screen
        p = g.players[seat]
        up = g.turn == seat
        slab(s, (x, y, 244, 222), COLORS[seat], GOLD if up else CREAM, 18)
        mood = self.moods.get(seat, "fierce" if p.riichi else "neutral")
        face = pygame.Surface((244, 222), pygame.SRCALPHA)
        if up:                      # sunburst behind the face
            for i in range(9):
                a = i * math.tau / 9 + int(self.now * 6) / 40
                pygame.draw.polygon(face, GOLD, [
                    (122, 90), (122 + 200 * math.cos(a), 90 + 200 * math.sin(a)),
                    (122 + 200 * math.cos(a + .16), 90 + 200 * math.sin(a + .16))])
        face.blit(self.art.portrait(CAST[seat], mood, 212), (34, 2))
        for corner in ([(0, 0), (18, 0), (0, 222)], [(244, 0), (244, 222), (226, 222)]):
            pygame.draw.polygon(face, (0, 0, 0, 0), corner)
        s.blit(face, (x, y))
        pygame.draw.polygon(s, INK, [(x + 5, y + 166), (x + 230, y + 166), (x + 226, y + 218), (x + 1, y + 218)])
        pygame.draw.polygon(s, GOLD if up else CREAM, [(x + 18, y), (x + 244, y), (x + 226, y + 222), (x, y + 222)], 3)
        self.put(NAMES[seat], (x + 16, y + 168), 20, big=True)
        self.real_person(seat, x + 28, y + 18)
        wind = R.WIND_NAMES[g.seat_wind(seat) - 27] + (" (dealer)" if seat == g.dealer else "")
        self.put(wind, (x + 16, y + 195), 14, color=GOLD if seat == g.dealer else "#cfe6bf")
        self.put(f"{p.score:,}", (x + 218, y + 180), 22, "midright", color=GOLD)
        if p.riichi:
            self.put("RIICHI!", (x + 126, y + 26), 26, "center", big=True, color=CREAM, outline=4, edge=RED, slant=.2)

    def draw_side_buttons(self):
        s = self.screen
        for i, (label, on, act) in enumerate((
                ("Auto-play (A)", self.auto, self.toggle_auto),
                ("Coach (H)", self.coach, self.toggle_coach),
                ("Auto-pass calls (N)", self.no_calls, self.toggle_calls),
                ("Yaku list (Y)", None, lambda: self.goto("help")),
                ("Tile design (D)", None, lambda: self.goto("tiles")),
                ("Next place (P)", None, self.next_place),
                ("Next visualizer (V)", None, self.next_visual),
                ("Characters (O)", None, lambda: self.goto("wardrobe")),
                ("Settings (S)", None, lambda: self.goto("settings")),
                ("Quit to title", None, lambda: self.goto("title")))):
            r = pygame.Rect(1030, 489 + i * 28, 230, 25)
            hot = r.collidepoint(self.mouse)
            slab(s, r, "#3a7a5c" if hot else "#1d4a40", CYAN if on else "#9cc48a", 10)
            state = "" if on is None else ": on" if on else ": off"
            self.put(label + state, r.center, 16, "center", color=CYAN if on else CREAM)
            self.buttons.append((r, act))

    # ------------------------------------------------------------ your hand
    def stand(self, tile, w, pos, angle=0, glow=False):
        """A tile outside the table: solid if the 3D look is on."""
        x, y = pos[:2] if isinstance(pos, tuple) else (pos.x, pos.y)
        if not self.solid:
            self.screen.blit(self.art.tile(tile, w, angle, glow), (x, y))
            return
        lean = round((W / 2 - x - w / 2) / (W / 2) * w * .16)
        s, (dx, dy) = table3d.block(self.art, tile, w, angle, glow, lean)
        self.screen.blit(s, (x + dx, y + dy))

    def hand_layout(self):
        p = self.game.players[0]
        n, w = len(p.hand), 64
        x = 40 if p.melds else 190
        out = []
        for t in [t for t in p.hand if t != p.drawn] + ([p.drawn] if p.drawn is not None else []):
            gap = 16 if t == p.drawn else 0
            out.append((t, pygame.Rect(x + gap, 854, w, 85)))
            x += w + 1
        return out

    def draw_hand(self):
        s, g, p = self.screen, self.game, self.game.players[0]
        turn = self.my_go() and self.req.type == "turn"
        legal = self.req.options.get("discard", []) if turn else []
        if turn and self.riichi_mode:
            legal = self.req.options["riichi"]
        tip = self.advice[0] if self.coach and self.advice and turn else None
        for t, r in sorted(self.hand_layout(), key=lambda q: -abs(q[1].centerx - 640)):
            ok = t in legal
            hot = ok and r.collidepoint(self.mouse)
            pos = r.move(0, -14 if hot else 0)
            self.stand(t, 64, pos, glow=kind(t) in g.dora)
            if turn and not ok:
                dim = pygame.Surface(r.size, pygame.SRCALPHA)
                pygame.draw.rect(dim, (16, 44, 40, 150), dim.get_rect(), border_radius=8)
                s.blit(dim, pos)
            if tip and tip[0] in ("discard", "riichi") and tip[1] == t:
                y = pos.y - (26 if self.solid else 12) + int(4 * math.sin(int(self.now * 12) / 2))
                pygame.draw.polygon(s, INK, [(r.centerx - 14, y - 17), (r.centerx + 14, y - 17), (r.centerx, y + 4)])
                pygame.draw.polygon(s, CYAN, [(r.centerx - 9, y - 14), (r.centerx + 9, y - 14), (r.centerx, y)])
            if r.collidepoint(self.mouse):
                self.put(tile_name(kind(t)), (r.centerx, 949), 15, "center", outline=2)
        x = 1262
        for m in p.melds:
            for tile, side in reversed(self.meld_layout(m, 0)):
                im = self.art.tile(tile, 42, 90 if side else 0, tile is not None and kind(tile) in g.dora)
                x -= im.get_width()
                self.stand(tile, 42, (x, 940 - im.get_height()), 90 if side else 0, tile is not None and kind(tile) in g.dora)
                x -= 1
            x -= 8
        # what am I waiting for?
        if self.req.type in ("turn", "call") and not self.shows:
            w = p.waits()
            if w and not (turn and p.drawn is None):
                seen = g.visible_to(0)
                x = 20
                self.put("FURITEN - no ron" if p.furiten(w) else "WAITING FOR", (x + 2, 772), 15,
                         color=PINK if p.furiten(w) else GOLD)
                for k in w[:9]:
                    s.blit(self.art.tile(k * 4 + 1, 30), (x, 792))
                    self.put(f"x{4 - seen[k]}", (x + 15, 841), 13, "center")
                    x += 35
            if self.coach and self.advice and self.my_go():
                self.put("Coach: " + self.advice[1], (1262, 814), 17, "bottomright", color=CYAN, outline=2)

    def draw_choices(self):
        o = self.req.options
        items = []                      # label, kana, action, colour, tiles
        send = lambda a: (lambda: self.answer(a))
        if self.req.type == "turn":
            if o["tsumo"]:
                items.append(("TSUMO", "ツモ", send(("tsumo",)), RED, ()))
            if o["riichi"]:
                items.append(("CANCEL" if self.riichi_mode else "RIICHI", "リーチ", self.toggle_riichi,
                              "#e0642c", ()))
            for k in o["ankan"]:
                items.append(("KAN", "カン", send(("ankan", k)), "#17666b", (k * 4 + 1,)))
            for t in o["kakan"]:
                items.append(("KAN", "カン", send(("kakan", t)), "#17666b", (t,)))
            if o["kyuushu"]:
                items.append(("REDRAW", "九種九牌", send(("kyuushu",)), "#3a4fa8", ()))
        else:
            if o["ron"]:
                items.append(("RON", "ロン", send(("ron",)), RED, ()))
            for own in o["pon"]:
                items.append(("PON", "ポン", send(("pon", own)), "#7d3fa0", tuple(own)))
            for own in o["chi"]:
                items.append(("CHI", "チー", send(("chi", own)), "#17666b", tuple(sorted(own))))
            if o["minkan"]:
                items.append(("KAN", "カン", send(("minkan",)), "#b07a2a", (o["tile"],)))
            items.append(("PASS", "", send(("pass",)), "#5b4030", ()))
        widths = [118 + 40 * len(i[4]) + (30 if len(i[0]) > 4 else 0) for i in items]
        x = 640 - (sum(widths) + 12 * (len(items) - 1)) // 2
        for (label, kana, act, col, tiles), w in zip(items, widths):
            self.button((x, 748, w, 58), label, act, col, 22, tiles, kana)
            x += w + 12
        if self.riichi_mode:
            self.put("Choose the tile to discard with riichi", (640, 826), 18, "center", color=GOLD, outline=2)

    # ---------------------------------------------------------- the anime bits
    def draw_bubble(self, seat, text):
        x, y = rotate(0, 190, seat)
        x, y = CX + x, CY + y
        r = random.Random(int(self.now * 12) // 2 + seat)
        pts = []
        for i in range(28):
            a = i * math.tau / 28
            d = (96 if i % 2 else 64) + r.randrange(10)
            pts.append((x + d * 1.25 * math.cos(a), y + d * .8 * math.sin(a)))
        pygame.draw.polygon(self.screen, CREAM, pts)
        pygame.draw.polygon(self.screen, INK, pts, 5)
        self.put(KANA[text], (x, y - 12), 44, "center", big=True, color=RED, outline=2, edge=INK, slant=.15)
        self.put(text.upper() + "!", (x, y + 32), 20, "center", big=True, color=INK)

    def cut_places(self):
        """Top of the band, middle of the big word, middle of the small one."""
        return 210, (640, 520), (900, 590)

    def cut_size(self, wide):
        """How wide the picture of the eyes is, and how high the band."""
        return wide, int(360 * min(wide / 1280, 1.34))

    def draw_cutin(self, show, t):
        s = self.screen
        self.shade((10, 30, 30, min(150, int(t * 900))))
        frame = int(self.now * 12)      # animated on twos
        rnd = random.Random(frame)
        wide = self.full.get_width()
        span, high = self.cut_size(wide)
        k = span / 1280                 # on a wide screen the eyes are bigger
        band = pygame.Surface((wide, high), pygame.SRCALPHA)
        base = pygame.Color(COLORS[show["seat"]])
        band.fill(base)
        for _ in range(int(46 * k)):    # speed lines
            y = rnd.randrange(high)
            x, l, h = rnd.randrange(-200, wide), rnd.randrange(200, 800), rnd.randrange(2, 12)
            c = base.lerp("white", rnd.choice((.3, .55, .9))) if rnd.random() < .7 else base.lerp("black", .5)
            pygame.draw.polygon(band, c, [(x, y), (x + l, y + h / 2), (x, y + h)])
        jolt = rnd.randrange(-3, 4) if t < .5 else 0
        eyes = self.art.eyes(CAST[show["seat"]], span)
        band.blit(eyes, (int((40 - t * 30) * k) + (wide - span) // 2 + jolt, jolt - int((eyes.get_height() - high) * .3)))
        for pts in ([(0, 0), (wide, 0), (wide, 2), (0, 62)], [(0, high), (wide, high), (wide, high - 62), (0, high - 2)]):
            pygame.draw.polygon(band, (0, 0, 0, 0), pts)
        pygame.draw.line(band, CREAM, (0, 62), (wide, 2), 9)
        pygame.draw.line(band, CREAM, (0, high - 4), (wide, high - 64), 9)
        slide = max(0, 1 - t / .16)
        out = max(0, (t - show["length"] + .16) / .16)
        self.full.blit(band, (int(wide * slide * (1 if show["seat"] % 2 else -1) + wide * out),
                              self.oy + self.cut_places()[0] - (high - 360) // 2))
        if t > .22:
            _, (cx, cy), small = self.cut_places()
            zoom = 1 + 2.2 * max(0, 1 - (t - .22) / .13)
            word = self.art.text(KANA[show["text"]] + "!!", 150 if W > 1000 else 112, GOLD, True, 10, RED, .2, INK)
            if zoom > 1.01:
                word = pygame.transform.scale(word, (int(word.get_width() * zoom), int(word.get_height() * zoom)))
            j = rnd.randrange(-5, 6) if t < .6 else 0
            s.blit(word, word.get_rect(center=(cx + j, cy + j)))
            self.put(show["text"].upper(), small, 40, "center", big=True, outline=5, slant=.2)

    def episode_card(self, a, b, lines, reach):
        """Dark on the left, the dealer's colour on the right.  a, b: where they meet, top and bottom."""
        f, (fw, fh), ox = self.full, self.full.get_size(), self.ox
        f.fill("#0d1a18")
        col = pygame.Color(COLORS[self.game.dealer])
        pygame.draw.polygon(f, col, [(ox + a, 0), (fw, 0), (fw, fh), (ox + b, fh)])
        r = random.Random(int(self.now * 12))
        for _ in range(lines):
            y = r.randrange(fh)
            pygame.draw.polygon(f, col.lerp("white", .4), [(fw, y), (r.randrange(ox + a, ox * 2 + reach), y + 3), (fw, y + 8)])

    def episode_words(self, a, b):
        """The dark half again, over anybody leaning out of theirs."""
        f, fh, ox = self.full, self.full.get_height(), self.ox
        pygame.draw.polygon(f, "#0d1a18", [(0, 0), (ox + a, 0), (ox + b, fh), (0, fh)])
        pygame.draw.line(f, CREAM, (ox + a, 0), (ox + b, fh), 8)

    def draw_episode(self, show, t):
        s, g = self.screen, self.game
        slide = max(0, 1 - t / .25) ** 2
        self.episode_card(760, 560, 16, 1100)
        self.full.blit(self.art.portrait(CAST[g.dealer], "fierce", 860),
                       (self.ox + 600 + int(500 * slide) + self.ox // 2, 170 + 2 * self.oy))
        self.episode_words(760, 560)
        self.put(f"第{self.episode}話", (70, 170), 86, big=True, color=CREAM, outline=4, edge=RED)
        self.put(f"EPISODE {self.episode}", (76, 300), 30, big=True, color=GOLD)
        y = 400
        for line in self.wrap(f"“{show['title']}”", 40, 500):
            self.put(line, (76, y), 40, big=True, slant=.12)
            y += 62
        self.put(g.round_name + (f"  Honba {g.honba}" if g.honba else ""), (76, y + 40), 28, color=PINK)
        self.put(f"{'You deal' if g.dealer == 0 else NAMES[g.dealer] + ' deals'} this hand", (76, y + 82), 22)

    def wrap(self, text, size, width, big=True):
        lines, line = [], ""
        for word in text.split():
            if self.art.font(size, big).size(line + " " + word)[0] > width and line:
                lines.append(line)
                line = word
            else:
                line = (line + " " + word).strip()
        return lines + [line]

    # -------------------------------------------------------------- results
    def draw_result(self):
        s, res = self.screen, self.req.result
        self.shade((10, 30, 30, 175))
        if res["type"] != "win":
            slab(s, (240, 210, 800, 470), "#1d4a40", GOLD, 40)
            head = "Hand aborted" if res["type"] == "abort" else "The wall runs out"
            self.put(head, (640, 270), 44, "center", big=True, color=GOLD, outline=4, slant=.15)
            if res["type"] == "abort":
                sub = res["reason"]
            elif res["nagashi"]:
                sub = "Nagashi mangan: " + ", ".join(NAMES[i] for i in res["nagashi"])
            else:
                ready = [NAMES[i] for i in range(4) if res["tenpai"][i]]
                sub = "Ready hands: " + (", ".join(ready) or "nobody")
            self.put(sub, (640, 330), 24, "center")
            self.draw_changes(res["change"], 330, 390, 620)
            self.button((490, 590, 300, 64), "NEXT EPISODE", self.next_page, RED, 24)
            return
        w = res["wins"][self.win_page]
        seat, sc = w["seat"], w["score"]
        slab(s, (40, 60, 1200, 840), "#173d36", GOLD, 40)
        pygame.draw.polygon(s, COLORS[seat], [(84, 63), (440, 63), (400, 897), (46, 897)])
        for i in range(12):
            a = i * math.tau / 12 + int(self.now * 6) / 40
            clip = s.get_clip()
            s.set_clip((62, 64, 338, 832))
            pygame.draw.polygon(s, pygame.Color(COLORS[seat]).lerp("white", .25), [
                (240, 480), (240 + 700 * math.cos(a), 480 + 700 * math.sin(a)),
                (240 + 700 * math.cos(a + .2), 480 + 700 * math.sin(a + .2))])
            s.set_clip(clip)
        clip = s.get_clip()
        s.set_clip((56, 64, 356, 832))
        s.blit(self.art.portrait(CAST[seat], "happy", 520), (18, 378))
        s.set_clip(clip)
        self.put(KANA["Tsumo" if sc.tsumo else "Ron"] + "!", (236, 150), 76, "center", big=True,
                 color=GOLD, outline=6, edge=RED, slant=.2)
        self.put(NAMES[seat] + (" win!" if seat == 0 else " wins!"), (236, 236), 32, "center", big=True, outline=4)
        self.put("Drew the winning tile" if sc.tsumo else f"from {NAMES[w['source']]}", (236, 280), 20, "center", outline=2)
        # the winning hand
        hand = sorted(w["hand"])
        x, tw = 440, 46
        dora = self.game.dora + [R.next_dora(kind(t)) for t in w["ura"]]
        for t in hand:
            self.stand(t, tw, (x, 100), glow=kind(t) in dora)
            x += tw + 1
        x += 12
        self.stand(w["tile"], tw, (x, 100), glow=kind(w["tile"]) in dora)
        pygame.draw.rect(s, PINK, (x - 3, 97, tw + 6, 67), 3, border_radius=7)
        x = 440
        for m in w["melds"]:
            for tile, side in self.meld_layout(m, seat):
                im = self.art.tile(tile, 36, 90 if side else 0)
                s.blit(im, (x, 220 - im.get_height()))
                x += im.get_width() + 1
            x += 10
        self.put("Dora", (440, 238), 16, color=GOLD)
        for i, t in enumerate(self.game.indicators):
            s.blit(self.art.tile(t, 32), (490 + i * 34, 230))
        if w["ura"]:
            self.put("Ura dora", (690, 238), 16, color=GOLD)
            for i, t in enumerate(w["ura"]):
                s.blit(self.art.tile(t, 32), (770 + i * 34, 230))
        y = 288
        step = min(38, 340 // max(1, len(sc.yaku)))
        for i, (name, han) in enumerate(sc.yaku):
            if i % 2 == 0:
                pygame.draw.rect(s, "#245447", (436, y, 760, step - 2), border_radius=6)
            self.put(name, (448, y + step // 2 - 1), 20, "midleft")
            self.put(english(name), (740, y + step // 2 - 1), 17, "midleft", color="#cfe6bf")
            self.put("Yakuman" if sc.yakuman else f"{han} han", (1186, y + step // 2 - 1), 19, "midright", color=GOLD)
            y += step
        line = "" if sc.yakuman else f"{sc.han} han, {sc.fu} fu"
        self.put(line, (448, 662), 24, "midleft")
        if sc.limit:
            self.put(sc.limit.upper() + "!", (768, 662), 32 if len(sc.limit) < 11 else 20, "center", big=True, color=PINK, outline=4, edge=CREAM, slant=.2)
        self.put(f"{sc.total:,} points", (1180, 662), 34, "midright", big=True, color=GOLD, outline=3)
        self.draw_changes(res["change"], 440, 696, 750, 27)
        more = self.win_page + 1 < len(res["wins"])
        self.button((900, 818, 290, 58), "NEXT WINNER" if more else "NEXT EPISODE", self.next_page, RED, 24)

    def draw_changes(self, change, x, y, width, step=42):
        for seat, c in enumerate(change):
            size = 24 if step > 30 else 19
            self.put(NAMES[seat], (x, y), size)
            self.put(f"{self.game.players[seat].score:,}", (x + width * .62, y), size, "topright")
            col = GREEN if c > 0 else PINK if c < 0 else "#8fb09a"
            self.put(f"{c:+,}" if c else "-", (x + width, y), size, "topright", color=col)
            y += step

    def next_page(self):
        res = self.req.result
        if self.win_page + 1 < len(res.get("wins", [])):
            self.win_page += 1
        elif self.net and not self.net.hosting:
            self.tip = "The host deals the next hand", self.now
        else:
            self.answer(None)

    def draw_final(self):
        s, g = self.screen, self.game
        self.backdrop()
        order = g.ranking()
        for place in (2, 3, 1, 0):
            seat = order[place]
            size = (560, 440, 400, 300)[place]
            x = (407, 30, 820, 1040)[place]
            mood = "happy" if place == 0 else "neutral"
            self.stand_out(self.art.portrait(CAST[seat], mood, size), x, H - size)
        self.put("YOU WIN!" if order[0] == 0 else f"{NAMES[order[0]]} wins!".upper(), (640, 110), 92, "center",
                 big=True, color=GOLD, outline=7, slant=.2, shadow=PINK)
        self.put("おわり  THE END", (640, 200), 30, "center", big=True, outline=4)
        slab(s, (330, 240, 620, 230), (16, 44, 40, 235), GOLD, 24)
        for place, seat in enumerate(order):
            y = 256 + place * 50
            c = GOLD if place == 0 else CREAM
            self.put(("1st", "2nd", "3rd", "4th")[place], (380, y), 28, color=c)
            self.put(NAMES[seat], (480, y), 28, color=c)
            self.put(f"{g.players[seat].score:,}", (900, y), 28, "topright", color=c)
        self.button((400, 876, 230, 58), "PLAY AGAIN", lambda: self.new_game(g.rounds), RED, 24)
        self.button((650, 876, 230, 58), "TITLE", lambda: self.goto("title"), "#5b4030", 24)

    # ----------------------------------------------------------------- help
    def draw_help(self):
        s = self.screen
        self.backdrop()
        slab(s, (30, 30, 1220, 900), (16, 44, 40, 240), PINK, 30)
        if self.page == 0:
            self.put("HOW TO PLAY", (80, 50), 40, big=True, color=GOLD, slant=.15)
            y = 122
            for head, body in (
                ("Goal", ["Finish a hand of 14 tiles: four groups of three and one pair.",
                          "A group is a run (3-4-5 in one suit) or a triplet (three the same)."]),
                ("You need a yaku", ["A complete hand only wins if it has at least one yaku (a scoring pattern).",
                                     "Easiest ones: Riichi, Tanyao (only 2 to 8), Yakuhai (a triplet of dragons)."]),
                ("Your turn", ["You draw a tile, then click one to discard. TSUMO wins on your own draw,",
                               "RON wins on somebody's discard."]),
                ("Riichi", ["One tile from winning with no calls made? Press RIICHI and pick a discard.",
                            "It costs 1,000 points, locks your hand, and is worth extra."]),
                ("Calls", ["PON takes a discard to make a triplet. CHI makes a run, only from the player on",
                           "your left. KAN makes four of a kind. Calling opens your hand: no more riichi,",
                           "and some yaku disappear."]),
                ("Dora", ["Bonus tiles shine gold. Each adds 1 han, but dora alone is not a yaku.",
                          "Red fives count as dora too."]),
                ("Furiten", ["If you ever discarded any tile you are waiting for, you cannot win by RON.",
                             "You can still win by TSUMO."])):
                self.put(head, (80, y), 21, color=PINK)
                for line in body:
                    self.put(line, (290, y), 20)
                    y += 29
                y += 15
            x = 290
            for t in (4, 8, 12, 52, 56, 60, 72, 76, 80, 125, 126, 127, 45, 46):
                s.blit(self.art.tile(t, 42), (x, y + 6))
                x += 43 + (14 if t in (12, 60, 80, 127) else 0)
            self.put("A finished hand", (80, y + 20), 19, color=CYAN)
        else:
            self.put("WINNING HANDS (YAKU)", (80, 46), 34, big=True, color=GOLD, slant=.15)
            self.put("han closed / open     - closed only     Y = yakuman, the maximum", (1210, 62), 16, "topright", color="#cfe6bf")
            items = list(YAKU.items())
            half = 19
            for i, (name, (eng, c, o, how)) in enumerate(items):
                x, y = 66 + (i // half) * 590, 106 + (i % half) * 39
                self.put(name, (x, y), 17, color=GOLD if c != "Y" else PINK)
                self.put(f"{c} / {o}", (x + 214, y), 16, "topright", color=CYAN)
                self.put(eng, (x + 226, y - 2), 14)
                self.put(how, (x + 226, y + 14), 13, color="#cfe6bf")
        other = 1 - self.page
        self.button((700, 862, 300, 52), "YAKU LIST" if other else "HOW TO PLAY",
                    lambda: setattr(self, "page", other), "#7d3fa0", 22)
        self.button((1020, 862, 180, 52), "BACK", lambda: self.goto(self.back_to), RED, 22)

    # ---------------------------------------------------------- controllers
    PAD_HELP = "Controller ready:  A choose   B back   X riichi   Y yaku   START menu"

    def use_pads(self):
        pressed = self.pads.poll(self.now)
        if self.pads.fresh:
            self.pads.fresh = False
            self.tip = self.PAD_HELP, self.now
        for name in pressed:
            self.pad(name)

    def touched(self, pos=None):
        """The mouse or a finger was used: the highlight goes away."""
        if self.pad_on:
            self.pad_on = False
            self.show_pointer(True)
        if pos:
            self.mouse = pos

    def show_pointer(self, on):
        pygame.mouse.set_visible(on)

    def pad(self, name):
        """One press on a controller."""
        if not self.pad_on:
            self.pad_on, self.focus_at = True, None
            self.show_pointer(False)
            self.find_focus()
            if name in pads.WAYS and self.scene not in ("splash", "cover"):
                return                  # the first push only shows where you are
        if self.scene in ("splash", "cover"):
            if name in ("a", "b", "x", "y", "start"):
                self.mouse_down((0, 0))
        elif self.scene == "game" and self.shows:
            if name in ("a", "b", "x", "start"):
                self.mouse_down((0, 0))
        elif name in pads.WAYS:
            self.move_focus(name)
        elif name == "a":
            self.press_focus()
        elif name == "b":
            self.pad_back()
        elif name in ("lb", "rb"):
            self.pad_page(1 if name == "rb" else -1)
        elif self.scene == "game":
            if name == "x" and self.my_go() and self.req.type == "turn" and self.req.options["riichi"]:
                self.sounds.play("blip")
                self.toggle_riichi()
            elif name == "y":
                self.goto("help")
                self.page = 1
            elif name == "start":
                self.open_menu()
            elif name == "select":
                self.toggle_coach()
        elif name in ("start", "y"):
            self.pad_back()

    def open_menu(self):
        self.goto("settings")

    def pad_back(self):
        if self.scene == "game":
            if self.my_go() and self.req.type == "call":
                self.answer(("pass",))
            elif self.riichi_mode:
                self.toggle_riichi()
        elif self.scene in ("gallery", "online", "lobby"):
            self.goto("title")
        elif self.scene == "join":
            self.goto("online")
        elif self.scene == "link":
            self.close_link()
        elif self.scene == "visuals":
            self.close_visuals()
        elif self.scene in ("sound", "music"):
            self.scene = "settings"
        elif self.scene != "title":
            self.scene = self.back_to if self.scene != "people" else "wardrobe"

    def pad_page(self, way):
        """The shoulder buttons."""
        if self.scene == "gallery":
            self.turn_page(way)
        elif self.scene == "tiles":
            self.tile_page = (self.tile_page + way) % ((len(DESIGNS) + 5) // 6)
        elif self.scene == "visuals":
            self.visual_page = (self.visual_page + way) % 5
        elif self.scene == "places":
            self.turn_places(way)
        elif self.scene == "music":
            self.song_page = max(0, min((len(self.music.songs()) - 1) // 8, self.song_page + way))
        elif self.scene == "wardrobe":
            self.change_person(way)
        elif self.scene == "help":
            self.turn_help(way)
        elif self.scene == "game":
            self.next_song() if way > 0 else self.toggle_calls()

    def turn_help(self, way):
        self.page = 1 - self.page

    def targets(self):
        """Everything the highlight can be on."""
        spots = [r for r, _ in self.buttons]
        if self.scene in ("settings", "music") and self.slider:
            spots.append(self.slider)
        if self.scene == "game" and not self.shows and self.my_go() and self.req.type == "turn":
            legal = self.req.options["riichi" if self.riichi_mode else "discard"]
            spots += [r for t, r in self.hand_layout() if t in legal]
        return spots

    def first_spot(self):
        """Where the highlight starts on this screen."""
        if self.scene == "game":
            if self.my_go() and self.req.type == "turn":
                if "TSUMO" in self.named:
                    return self.named["TSUMO"]
                legal = self.req.options["riichi" if self.riichi_mode else "discard"]
                tiles = [(t, r) for t, r in self.hand_layout() if t in legal]
                drawn = self.game.players[0].drawn
                return next((r for t, r in tiles if t == drawn), tiles[-1][1] if tiles else None)
            for label in ("RON", "PASS", "NEXT EPISODE", "NEXT WINNER", "NEXT WIN", "NEXT", "PLAY AGAIN", "AGAIN"):
                if label in self.named:
                    return self.named[label]
            return None
        return next((self.named[n] for n in ("PLAY ONLINE", "HOST A GAME", "SHORT GAME", "RESUME", "5", "DONE", "BACK", "LEAVE") if n in self.named), None)

    def find_focus(self):
        """Keeps the highlight on something that can be pressed."""
        if not self.pad_on or self.scene in ("splash", "cover"):
            return
        spots = self.targets()
        if self.scene == "game":
            at = "game", id(self.req), bool(self.shows), self.riichi_mode, self.win_page
            idle = self.shows or not self.my_go() and self.req.type not in ("hand_over", "game_over")
        else:
            at, idle = (self.scene,), False
        if at != self.focus_at:
            self.focus_at = at
            spot = None if idle else self.first_spot()
            if spot:
                self.mouse = spot.center
                return
        if any(r.collidepoint(self.mouse) for r in spots):
            return
        if idle or not spots:
            self.mouse = -1, -1
        else:
            x, y = self.mouse
            self.mouse = min(spots, key=lambda r: abs(r.centerx - x) + abs(r.centery - y)).center

    def focus(self):
        """The thing the highlight is on."""
        return next((r for r in reversed(self.targets()) if r.collidepoint(self.mouse)), None)

    def move_focus(self, way):
        now, spots = self.focus(), self.targets()
        if now is None:
            spot = self.first_spot() or (spots[0] if spots else None)
            if spot:
                self.mouse = spot.center
            return
        if now is self.slider and way in ("left", "right"):
            step = .05 if way == "right" else -.05
            if self.slider_for == "music":
                self.set_music_volume(self.music.volume + step)
            else:
                self.set_volume(self.sounds.volume + step)
            self.remember(volume=self.sounds.volume, music_volume=self.music.volume)
            return
        along = 0 if way in ("left", "right") else 1
        sign = 1 if way in ("right", "down") else -1
        best = None
        for r in spots:
            gap = (r.center[along] - now.center[along]) * sign
            if gap < 8 or r is now:
                continue
            # how far apart they are sideways, where they don't already line up
            lo, hi = (now.top, now.bottom) if along == 0 else (now.left, now.right)
            a, b = (r.top, r.bottom) if along == 0 else (r.left, r.right)
            aside = max(0, a - hi, lo - b)
            off = abs(r.center[1 - along] - now.center[1 - along])
            score = gap + aside * 4 + off * .3
            if best is None or score < best[0]:
                best = score, r
        if best:
            self.mouse = best[1].center
            self.sounds.play("blip")

    def press_focus(self):
        spot = self.focus()
        if spot is not None and spot is not self.slider:
            self.mouse_down(self.mouse)

    def draw_focus(self):
        """The highlight, and the words that appear when a controller is plugged in."""
        if self.pad_on:
            self.find_focus()
            spot = self.focus()
            if spot is not None:
                r = spot.move(self.ox, self.oy).inflate(14, 14)
                if self.scene == "game" and any(spot == q for _, q in self.hand_layout()):
                    r = r.move(0, -self.lift)
                wave = .5 + .5 * math.sin(self.now * 7)
                pygame.draw.rect(self.full, INK, r.inflate(4, 4), 9, border_radius=14)
                pygame.draw.rect(self.full, pygame.Color(CYAN).lerp("white", wave), r, 5, border_radius=12)
        # the controller help shows anywhere, the name of a new place only at the table
        place = self.tip and self.tip[0] in LABELS.values()
        if self.tip and 0 <= self.now - self.tip[1] < (2.5 if place else 5) and (
                self.scene == "game" or not place and self.scene != "splash"):
            w = self.art.font(19).size(self.tip[0])[0] + 56
            r = pygame.Rect(W // 2 - w // 2, 4 if self.PHONE else 52, w, 44)    # never over your tiles
            r.y += max(0, self.note_at())
            slab(self.screen, r, "#17322c", CYAN, 10)
            self.put(self.tip[0], r.center, 19, "center")

    lift = 14                           # a tile rises this much under the pointer

    # ---------------------------------------------------------------- input
    def toggle_coach(self):
        self.coach = not self.coach
        self.advice = None

    def toggle_auto(self):
        """Hands your seat to the computer, or takes it back."""
        self.auto = not self.auto
        self.riichi_mode, self.advice = False, None
        self.act_at = max(self.act_at, self.now)
        self.tip = "Auto-play is on. Press it again to take over" if self.auto else "Auto-play is off. You're playing", self.now

    def toggle_calls(self):
        self.no_calls = not self.no_calls

    def toggle_riichi(self):
        self.riichi_mode = not self.riichi_mode

    def quit(self):
        self.running = False

    def mouse_down(self, pos):
        if self.scene == "splash":
            if self.splash and self.now - self.splash_at > .35:
                self.end_splash()
            return
        if self.scene == "cover":
            self.demo = None
            self.sounds.play("card")
            self.goto("title")
            return
        if self.scene == "game" and self.shows:
            if self.show_start is not None and self.now - self.show_start > .25:
                self.end_show()
            return
        if self.scene in ("settings", "music") and self.slider and self.slider.inflate(40, 34).collidepoint(pos):
            self.dragging = True
            self.drag_volume(pos)
            return
        for rect, action in reversed(self.buttons):
            if rect.collidepoint(pos):
                self.click(action)
                return
        if self.scene == "game" and self.my_go() and self.req.type == "turn":
            for t, r in self.hand_layout():
                if r.collidepoint(pos):
                    if self.riichi_mode and t in self.req.options["riichi"]:
                        self.answer(("riichi", t))
                    elif not self.riichi_mode and t in self.req.options["discard"]:
                        self.answer(("discard", t))
                    return

    def mouse_move(self, pos):
        if self.dragging:
            self.drag_volume(pos)

    def mouse_up(self):
        if self.dragging:
            self.dragging = False
            self.sounds.play("blip")    # so you can hear how loud it is
            self.remember(volume=self.sounds.volume, music_volume=self.music.volume)

    def key(self, k):
        if self.scene == "link":        # letters are being typed, so they mean nothing else
            held = pygame.key.get_mods()
            if k == pygame.K_ESCAPE:
                self.close_link()
            elif k in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self.play_link()
            elif k == pygame.K_BACKSPACE:
                self.typed = "" if held & pygame.KMOD_CTRL else self.typed[:-1]
            elif k == pygame.K_v and held & (pygame.KMOD_CTRL | pygame.KMOD_META) or k == pygame.K_INSERT and held & pygame.KMOD_SHIFT:
                self.paste_link()
        elif k == pygame.K_F11:
            self.choose_size("auto" if self.fills(self.current_size()) else "full")
        elif k == pygame.K_t:
            self.toggle_tv()
        elif k == pygame.K_m:           # quiet: effects and music together
            self.sounds.on = not self.sounds.on
            self.music.master = self.sounds.volume if self.sounds.on else 0
            self.music.set_loudness()
        elif k == pygame.K_l and self.scene not in ("splash", "cover"):
            self.next_song()
        elif self.scene in ("cover", "splash"):
            self.mouse_down((0, 0))
        elif k in ARROWS and self.scene != "gallery":   # arrow keys work like a controller
            self.pad(ARROWS[k])
        elif k == pygame.K_RETURN and self.pad_on and self.scene != "gallery" \
                and not (self.scene == "join" and len(self.typed) == 6):
            self.pad("a")
        elif self.scene == "gallery":
            if k in (pygame.K_LEFT, pygame.K_RIGHT):
                self.turn_page(1 if k == pygame.K_RIGHT else -1)
            elif k == pygame.K_ESCAPE:
                self.goto("title")
        elif self.scene == "join" and pygame.K_0 <= k <= pygame.K_9:
            self.type_code(chr(k))
        elif self.scene == "join" and pygame.K_KP_1 <= k <= pygame.K_KP_0:
            self.type_code("1234567890"[k - pygame.K_KP_1])
        elif self.scene == "join" and k in (pygame.K_BACKSPACE, pygame.K_DELETE):
            self.type_code("<")
        elif self.scene == "join" and k in (pygame.K_RETURN, pygame.K_KP_ENTER):
            self.join_table()
        elif self.scene in ("join", "online", "lobby") and k == pygame.K_ESCAPE:
            self.pad_back()
        elif self.scene == "people" and k == pygame.K_ESCAPE:
            self.scene = "wardrobe"
        elif self.scene == "visuals" and k == pygame.K_ESCAPE:
            self.close_visuals()
        elif self.scene in ("sound", "music") and k == pygame.K_ESCAPE:
            self.scene = "settings"
        elif self.scene in ("tiles", "wardrobe", "settings", "places") and k == pygame.K_ESCAPE:
            self.scene = self.back_to
        elif self.scene == "help" and k in (pygame.K_ESCAPE, pygame.K_y):
            self.scene = self.back_to
        elif self.scene == "game":
            if k == pygame.K_h:
                self.toggle_coach()
            elif k == pygame.K_a:
                self.toggle_auto()
            elif k == pygame.K_v:
                self.next_visual()
            elif k == pygame.K_d:
                self.next_design()
            elif k == pygame.K_p:
                self.next_place()
            elif k in (pygame.K_o, pygame.K_s):
                self.goto("wardrobe" if k == pygame.K_o else "settings")
            elif k == pygame.K_n:
                self.toggle_calls()
            elif k == pygame.K_y:
                self.goto("help")
                self.page = 1
            elif k in (pygame.K_SPACE, pygame.K_RETURN):
                if self.shows:
                    self.mouse_down((-1, -1))
                elif self.req.type == "hand_over":
                    self.next_page()
                elif self.my_go() and self.req.type == "call" and not self.req.options["ron"]:
                    self.answer(("pass",))

    def window_size(self):
        return pygame.display.get_window_size() if self.win else self.window.get_size()

    def viewport(self):
        """The part of the window the picture covers: all of it, unless it's a very odd shape."""
        ww, wh = self.window_size()
        fw, fh = self.full.get_size()
        k = min(ww / fw, wh / fh)
        w, h = round(fw * k), round(fh * k)
        w, h = ww if abs(ww - w) < 5 else w, wh if abs(wh - h) < 5 else h
        return pygame.Rect((ww - w) // 2, (wh - h) // 2, w, h)

    def to_game(self, pos):
        v = self.viewport()
        fw, fh = self.full.get_size()
        return (pos[0] - v.x) * fw / max(1, v.w) - self.ox, (pos[1] - v.y) * fh / max(1, v.h) - self.oy

    def present(self):
        """Puts the finished picture in the window."""
        v = self.viewport()
        if self.upscaler:
            self.upscaler.show(self.full, self.window_size(), v, int(self.now * 12) % 997 if self.tv else -1)
        elif v.size == self.full.get_size():
            self.window.blit(self.full, v)
        else:
            self.window.fill("black")
            self.window.blit(pygame.transform.smoothscale(self.full, v.size), v)
        pygame.display.flip()

    def run(self):
        while self.running:
            self.now += min(.1, self.clock.tick(40) / 1000)
            self.fit()
            if not self.pad_on:
                self.mouse = self.to_game(pygame.mouse.get_pos())
            for e in pygame.event.get():
                if e.type == pygame.QUIT:
                    self.running = False
                elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                    self.touched(self.to_game(e.pos))
                    self.mouse_down(self.to_game(e.pos))
                elif e.type == pygame.MOUSEMOTION:
                    if max(map(abs, e.rel)) > 1:
                        self.touched(self.to_game(e.pos))
                    self.mouse_move(self.to_game(e.pos))
                elif e.type == pygame.MOUSEBUTTONUP and e.button == 1:
                    self.mouse_up()
                elif e.type == pygame.KEYDOWN:
                    self.key(e.key)
                elif e.type == pygame.TEXTINPUT and self.scene == "link":
                    self.type_link(e.text)
                elif e.type == pygame.DROPTEXT:     # a link dragged from the browser
                    self.music_do(self.music.add_link, e.text, self.now)
                elif e.type == pygame.DROPFILE:
                    self.music_do(self.music.dropped, e.file, self.now)
                    self.show_current_song()
            self.use_pads()
            self.update()
            self.draw()
            self.present()
        if self.net:
            self.net.close()            # lets the others know
            time.sleep(.15)
        pygame.quit()


# ------------------------------------------------------------ the preview ---
class Quiet:
    """Stands in for the sounds while the preview plays."""
    on, volume, mode, device, current = False, 0, "speakers", None, None
    changed = -99.0
    started = False

    def play(self, name, seat=None):
        pass

    def playing(self):
        return False

    def tick(self, now, step):
        pass


class Demo:
    """The launcher's preview.  It isn't a film: a second copy of the game plays itself,
    so it always shows the real thing."""
    # length, who sits down, places, designs, what to show, caption
    REEL = [(6.4, ("you", "imani", "miguel", "amihan"), ("castle", "ramen", "reef", "space"), ("classic",), "table",
             f"PLAY IN {len(PLACES)} PLACES"),
            (1.7, ("you", "imani", "julian", "kaede"), ("fest",), ("classic",), ("Riichi", 1), "NEW: IMANI"),
            (5.6, ("terrence", "ligaya", "ramon", "nia"), ("moon",), ("hoops", "gridiron", "gold", "space"), "table",
             f"{len(DESIGNS)} TILE DESIGNS"),
            (1.7, ("maya", "you", "miguel", "reika"), ("maple",), ("classic",), ("Ron", 2), "NEW: MIGUEL"),
            (6.0, ("julian", "maya", "goro", "you"), ("sakura",), ("classic",), "clothes",
             f"{len(PEOPLE)} CHARACTERS, {len(OUTFITS)} OUTFITS"),
            (5.0, ("dante", "tala", "paolo", "simone"), ("aurora", "jazz"), ("classic", "ice"), "table",
             "RIICHI IN 3D")]
    CLOTHES = [("terrence", "track", 0), ("amihan", "terno", 0), ("ramon", "barong", 0), ("nia", "kimono", 3),
               ("dante", "tux", 0), ("tala", "varsity", 8), ("ligaya", "puffer", 5), ("andre", "royal", 0)]

    def __init__(self, app):
        self.app, self.part, self.start, self.last = app, -1, -99, app.now
        self.play, self.shown, self.caption = None, None, ""

    def picture(self, now, size):
        """The preview as it looks now, in the size asked for."""
        seats = list(CAST)
        try:
            if self.play is None or now - self.start > self.REEL[self.part][0]:
                self.part = (self.part + 1) % len(self.REEL)
                self.start = now
                self.begin()
            elif self.shown and now - self.last < .045:
                return self.shown       # twenty pictures a second is plenty
            step, self.last = min(.12, now - self.last), now
            self.frame(now - self.start, step)
        finally:
            seat_people(seats)
        self.shown = pygame.transform.smoothscale(self.play.full, size)
        return self.shown

    def begin(self):
        length, cast, places, designs, what, self.caption = self.REEL[self.part]
        app = self.app
        d = self.play = object.__new__(type(app))
        d.__dict__.update(app.__dict__)
        d.settings, d.sounds, d.music, d.art = {}, Quiet(), Quiet(), copy.copy(app.art)
        d.beats, d.heard, d.visual_frame = beats.Beats(), app.music, None
        d.remember = lambda **k: None
        d.art.wear = checked(None)
        d.full = d.screen = pygame.Surface((W, H)) if self.shown is None else self.canvas
        self.canvas = d.screen
        d.ox = d.oy = d.slack = 0       # the preview keeps to the stage
        d.pad_on, d.tip = False, None
        d.mouse, d.tv, d.coach, d.solid, d.demo = (-1, -1), False, False, True, None
        d.layer = d.layer_key = d.flying = None
        d.rivers, d.marks, d.buttons, d.pictures3d, d.testing = set(), [], [], {}, []
        d.art.place, d.art.design = places[0], designs[0]
        d.seed = 40 + self.part
        seat_people(list(cast))
        d.new_game(1)
        d.shows = []
        if what == "clothes":
            d.scene = "wardrobe"
            d.back_to = "title"
            return
        dice = random.Random(self.part)
        for _ in range(170):            # a few quick turns, so there's something on the table
            if d.req.type == "hand_over" or sum(len(p.river) for p in d.game.players) >= 26:
                break
            if d.req.type == "turn":
                d.answer(("discard", dice.choice(d.req.options["discard"])))
            else:
                d.answer(("pass",))
        d.shows, d.bubbles, d.subtitle, d.moods = [], [], None, {}
        if isinstance(what, tuple):
            d.shows = [dict(type="cutin", seat=what[1], text=what[0], length=9)]
            d.show_start = None

    def frame(self, t, step):
        length, cast, places, designs, what, _ = self.REEL[self.part]
        d = self.play
        seat_people(list(cast))
        d.now += step * 1.5 if what == "table" else step
        d.art.place = places[min(len(places) - 1, int(t / length * len(places)))]
        d.art.design = designs[min(len(designs) - 1, int(t / length * len(designs)))]
        if what == "clothes":
            who, outfit, colour = self.CLOTHES[min(7, int(t / length * 8))]
            if who not in CAST:
                seat_people([who] + [c for c in cast if c != who][:3])
            d.person = CAST.index(who)
            d.art.wear[who] = outfit, colour
        elif what == "table" and d.req.type != "hand_over":
            d.shows = [x for x in d.shows if x["type"] != "card"]
            d.update()
            if d.my_go() and d.now >= d.act_at:
                d.answer(ai.choose(d.game, d.req))
        else:
            d.update()
        if d.req.type in ("hand_over", "game_over") and what == "table" and not d.shows:
            self.start = -99            # the hand ended early: on to the next part
        d.draw()
        if t < .16:                     # a quick flash between parts
            flash = pygame.Surface((W, H), pygame.SRCALPHA)
            flash.fill((255, 244, 220, int(220 * (1 - t / .16))))
            d.screen.blit(flash, (0, 0))


if __name__ == "__main__":
    if sys.version_info < (3, 9):
        sys.exit("Summer Riichi needs Python 3.9 or newer.")
    App().run()
