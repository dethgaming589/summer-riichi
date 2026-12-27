"""The game on a phone held upright.  These replace the sideways layouts in phone.py.

The stage is 720 wide and as high as the phone's shape makes it, 1280 or more.
Everything is placed from main.H, so it settles into any of those heights.
"""
import math
import random

import pygame

import main
import music
import table3d
import rules as R
from main import (App, CAST, COLORS, COLOURS, CREAM, CYAN, GOLD, INK, KANA, NAMES, OUTFITS, PEOPLE, PINK, RED,
                  colour_of, slab)
from rules import kind
from wardrobe import BODY
from yaku import YAKU, english

W, CX = 720, 360
PANEL = (16, 44, 40, 240)
PALE = "#cfe6bf"


class Upright:
    GROUPS = tuple(half for group in App.GROUPS for half in (group[:3], group[3:]))     # three at a time
    board = 204, 204
    throw = 270, 270
    solid = property(lambda self: True, lambda self, on: self.__dict__.update(solid=on))    # the table is always 3D here

    def stand_up(self, ww, wh, top=0):
        """Makes the stage fit an upright screen.  Returns how many of its pixels each step takes."""
        k = min(ww / W, wh / 1280)
        self.notch = math.ceil(top / k)
        main.W, main.H, main.CX = W, max(1280, min(1760, int(wh / k))), CX
        self.ox, self.oy, self.slack = max(0, round((ww / k - W) / 2)), max(0, round((wh / k - main.H) / 2)), 0
        self.measure()
        return k

    def measure(self):
        """Works out where everything goes for this height."""
        H, top = main.H, self.notch
        extra = max(0, H - 1280 - top)
        self.cards_y, self.card_h = top + 6, 117 + min(120, int(extra * .4))
        self.dora_y = self.cards_y + self.card_h + 8
        self.row2 = H - 10 - int(extra * .1) - 131
        self.row1 = self.row2 - 151
        self.choices_y = self.row1 - 108
        self.strip_y = self.choices_y - 118
        room = self.dora_y + 94, self.strip_y - 6
        main.CY = sum(room) // 2 - 38
        self.camera = table3d.Camera(CX, main.CY, 34, 1400, 1290)
        # the launcher
        high = H - 460 - top - 206
        self.video = pygame.Rect(0, 0, high * W // H, high)
        self.video.center = CX, top + 206 + high // 2
        self.logo = (CX, top + 54, 66), (CX, top + 134, 84)
        self.crowd = tuple((x - 175, H - 420, 420) for x in (125, 360, 595))
        if getattr(self, "art", None):
            self.art.shelf = self.strip_y - 4

    def forget_pictures(self):
        super().forget_pictures()
        if self.art:
            self.art.shelf = self.strip_y - 4

    def note_at(self):
        return self.dora_y + 90 if self.scene == "game" else self.notch      # never over anybody's face

    # ------------------------------------------------------------- helpers
    def heading(self, text, y, size=46):
        while size > 20 and self.art.font(size, True).size(text)[0] > 640:
            size -= 2
        self.put(text, (CX, y), size, "center", big=True, color=GOLD, outline=5, slant=.2)

    def panel(self, high):
        """A panel in the middle of the screen.  Returns where it starts."""
        top = self.notch + max(8, (main.H - self.notch - high) // 2)
        slab(self.screen, (14, top, 692, high), PANEL, GOLD, 20)
        return top

    def lines(self, text, y, size=20, width=620, step=None, **kw):
        """Centred words on as many lines as they need.  Returns where the next would go."""
        for line in self.wrap(text, size, width, False):
            self.put(line, (CX, y), size, "center", **kw)
            y += step or size + 9
        return y

    def pager(self, y, h, turn, page, pages):
        self.button((24, y, 170, h), "<", lambda: turn(-1), "#7d3fa0", 34)
        self.button((214, y, 292, h), "DONE", lambda: self.goto(self.back_to), RED, 30)
        self.button((526, y, 170, h), ">", lambda: turn(1), "#7d3fa0", 34)
        self.put(f"Page {page + 1} of {pages}", (CX, y - 20), 19, "center", outline=3)

    # --------------------------------------------------------------- menus
    def draw_title(self):
        H, top = main.H, self.notch
        self.backdrop(.7, 420)
        bob = lambda i: int(3 * math.sin(int(self.now * 8) / 8 * 1.6 + i))
        for seat, x, size, mood in ((2, 110, 360, "fierce"), (3, 610, 360, "happy"), (1, 455, 350, "neutral")):
            self.stand_out(self.art.portrait(CAST[seat], mood, size), x - size * 5 // 12, H - size + 8 + bob(x))
        self.stand_out(self.art.portrait(CAST[0], "fierce", 380), 115, H - 366 + bob(3))
        gap = max(0, H - 1280 - top)
        y = top + 86 + gap // 8
        self.put("SUMMER", (CX, y), 92, "center", big=True, color=GOLD, outline=7, slant=.22, edge=INK, shadow=PINK)
        self.put("RIICHI", (CX, y + 108), 116, "center", big=True, color=CREAM, outline=8, slant=.22, edge="#a01848", shadow=INK)
        self.put(main.CREDIT, (CX, y + 188), 25, "center", color=GOLD, outline=4)
        choices = [("SHORT GAME", lambda: self.new_game(1), RED), ("FULL GAME", lambda: self.new_game(2), "#7d3fa0"),
                   ("HOW TO PLAY", lambda: self.goto("help"), "#17666b")]
        if self.is_online():
            choices.insert(0, ("PLAY ONLINE", self.open_online, "#2c7fb0"))
        y += 214 + gap // 8
        step = 122 if len(choices) < 4 else 100
        for label, act, color in choices:
            self.button((130, y, 460, step - 14), label, act, color, 36)
            y += step
        y += 10 + gap // 10
        for i, (label, act, color, size) in enumerate((
                ("CHARACTERS", lambda: self.goto("wardrobe"), "#7d3fa0", 21), ("TILES", lambda: self.goto("tiles"), "#17666b", 24),
                ("PLACES", lambda: self.goto("places"), "#2f7f56", 24), ("GALLERY", self.open_gallery, "#c2453a", 24),
                ("SETTINGS", lambda: self.goto("settings"), "#5b4030", 24))):
            w = 218 if i < 3 else 334
            x = 24 + (i * 227 if i < 3 else (i - 3) * 340)
            self.button((x, y + (0 if i < 3 else 82), w, 72), label, act, color, size)

    def draw_gallery(self):
        s, H = self.screen, main.H
        self.full.fill("#0d1a18")
        key = "picture", self.picture
        if key not in self.art.cache:
            im = self.pictures[self.picture]
            k = min(684 / im.get_width(), (H - self.notch - 180) / im.get_height())
            self.art.cache[key] = pygame.transform.smoothscale(im, (int(im.get_width() * k), int(im.get_height() * k)))
        im = self.art.cache[key]
        r = im.get_rect(center=(CX, self.notch + (H - self.notch - 130) // 2))
        pygame.draw.rect(s, CREAM, r.inflate(12, 12))
        s.blit(im, r)
        y = H - 112
        self.button((24, y, 170, 88), "<", lambda: self.turn_page(-1), "#7d3fa0", 40)
        self.button((214, y, 292, 88), "BACK", lambda: self.goto("title"), RED, 30)
        self.button((526, y, 170, 88), ">", lambda: self.turn_page(1), "#7d3fa0", 40)
        self.put(f"{self.picture + 1} / {len(self.pictures)}", (CX, y - 22), 22, "center")

    def places_per_page(self):
        return 8

    def places_grid(self):
        top = self.notch + 92
        return 2, 346, min(300, (main.H - top - 150) // 4), top

    def designs_grid(self):
        top = self.notch + 104
        high = min(300, (main.H - top - 170) // 3 - 22)
        return 2, 333, high, 22, top, 50

    def visuals_grid(self):
        top, H = self.notch + 78, main.H
        high = min(330, (H - top - 262) // 3 - 14)
        return 2, 333, high, 14, top, ((24, H - 236, 326, 62), (370, H - 236, 326, 62))

    def people_grid(self):
        top = self.notch + 80
        high = (main.H - top - 112) // 6
        return 3, 230, high, top, min(260, high + 30)

    def draw_wardrobe(self):
        s, H, y = self.screen, main.H, self.notch + 8
        self.backdrop()
        name = CAST[self.person]
        outfit, number = self.art.wear[name]
        for i, who in enumerate(NAMES):
            r = pygame.Rect(16 + i * 174, y, 166, 60)
            on = i == self.person
            slab(s, r, COLORS[i] if on else "#173d36", GOLD if on else CREAM, 10)
            self.put(who, r.center, 24, "center", color=CREAM)
            self.buttons.append((r, lambda n=i: setattr(self, "person", n)))
        y += 80
        spare = max(0, H - self.notch - 1280)
        frame = pygame.Rect(20, y, 340, 404 + spare // 3)
        pygame.draw.rect(s, INK, frame.inflate(12, 12), border_radius=14)
        pygame.draw.rect(s, COLORS[self.person], frame, border_radius=10)
        size = min(400, frame.h - 34)
        look = self.art.portrait(name, "happy" if int(self.now) % 6 == 5 else "neutral", size)
        s.blit(look, look.get_rect(center=(frame.centerx, frame.bottom - look.get_height() // 2)))
        pygame.draw.rect(s, GOLD, frame, 4, border_radius=10)
        label = next(o[1] for o in OUTFITS if o[0] == outfit)
        self.put(label, (frame.centerx, frame.y + 26), 25, "center", big=True, color=GOLD, outline=4)
        # who sits here, and the rest of the buttons, beside the mirror
        x, step = 384, frame.h // 5
        self.button((x, y, 74, step - 10), "<", lambda: self.change_person(-1), "#7d3fa0", 34)
        box = pygame.Rect(x + 84, y, 152, step - 10)
        pygame.draw.rect(s, INK, box, border_radius=14)
        self.put(PEOPLE[name][0], box.center, 24 if len(PEOPLE[name][0]) < 8 else 20, "center", big=True, color=CYAN)
        self.button((x + 246, y, 74, step - 10), ">", lambda: self.change_person(1), "#7d3fa0", 34)
        for i, (label, act, color) in enumerate((
                (f"SEE ALL {len(PEOPLE)}", lambda: setattr(self, "scene", "people"), "#c2453a"), ("SURPRISE ME", self.surprise, "#17666b"),
                ("RESET ALL", self.reset_clothes, "#5b4030"), ("DONE", lambda: self.goto(self.back_to), RED))):
            self.button((x, y + step * (i + 1), 320, step - 10), label, act, color, 26)
        # the outfits
        y = frame.bottom + 18
        rows = -(-len(OUTFITS) // 4)
        cw, ch = 172, min(120, (H - 150 - y) // rows)
        for i, (oid, title, usual) in enumerate(OUTFITS):
            r = pygame.Rect(16 + i % 4 * cw, y + i // 4 * ch, cw - 8, ch - 8)
            on, hot = oid == outfit, r.collidepoint(self.mouse)
            pygame.draw.rect(s, INK, r.inflate(4, 4), border_radius=12)
            pygame.draw.rect(s, "#cfe0c4" if on else "#a9c4a4" if hot else "#8fae92", r, border_radius=10)
            key = "peg", oid, BODY[name], number if on else 0, cw
            if key not in self.art.cache:
                self.art.cache[key] = pygame.transform.smoothscale(self.art.outfit(oid, BODY[name], number if on else 0), (138, 50))
            peg = self.art.cache[key]
            s.blit(peg, peg.get_rect(center=(r.centerx, r.y + (r.h - 24) // 2)))
            pygame.draw.rect(s, INK, (r.x, r.bottom - 26, r.w, 26), border_radius=8)
            self.put(self.short(title, 17, r.w - 4), (r.centerx, r.bottom - 13), 17, "center", color=GOLD if on else CREAM)
            if on:
                pygame.draw.rect(s, GOLD, r, 4, border_radius=10)
            self.buttons.append((r, lambda o=oid: self.dress(outfit=o)))
        # colours, in two rows
        y += rows * ch + 8
        for i in range(len(COLOURS)):
            r = pygame.Rect(18 + i % 6 * 116, y + i // 6 * 66, 104, 54)
            pygame.draw.rect(s, INK, r.inflate(8, 8), border_radius=14)
            pygame.draw.rect(s, colour_of(outfit, i), r, border_radius=10)
            if i == 0:
                self.put("usual", r.center, 18, "center", outline=2)
            if i == number:
                pygame.draw.rect(s, GOLD, r.inflate(6, 6), 5, border_radius=13)
            self.buttons.append((r, lambda n=i: self.dress(colour=n)))

    def volume_bar(self, y, v, which):
        s = self.screen
        self.slider, self.slider_for = pygame.Rect(140, y - 16, 440, 32), which
        pygame.draw.rect(s, INK, self.slider.inflate(8, 8), border_radius=20)
        pygame.draw.rect(s, "#3a7a5c", self.slider, border_radius=16)
        if v > 0:
            pygame.draw.rect(s, GOLD, (140, y - 16, max(32, int(440 * v)), 32), border_radius=16)
        knob = int(140 + 440 * v), y
        pygame.draw.circle(s, INK, knob, 27)
        pygame.draw.circle(s, CREAM, knob, 22)

    def draw_settings(self):
        self.backdrop()
        s, top = self.screen, self.panel(810)
        self.heading("SETTINGS", top + 54, 50)
        v = self.sounds.volume if self.sounds.on else 0
        y = top + 128
        self.put("VOLUME", (50, y), 27, "midleft", big=True)
        self.put(f"{round(v * 100)}%" if v else "OFF", (670, y), 28, "midright", color=CYAN)
        y += 68
        self.button((44, y - 36, 76, 72), "-", lambda: self.step_volume(-.1), "#7d3fa0", 38)
        self.volume_bar(y, v, "sounds")
        self.button((600, y - 36, 76, 72), "+", lambda: self.step_volume(.1), "#7d3fa0", 34)
        y += 80
        for title, value, about, act in self.screen_rows():
            self.put(title, (50, y), 27, "midleft", big=True)
            y += 62
            self.button((44, y - 36, 90, 72), "<", lambda act=act: act(-1), "#7d3fa0", 36)
            pygame.draw.rect(s, INK, (150, y - 32, 420, 64), border_radius=14)
            self.put(value, (CX, y), 27, "center", big=True, color=CYAN)
            self.button((586, y - 36, 90, 72), ">", lambda act=act: act(1), "#7d3fa0", 36)
            self.put(about, (CX, y + 56), 19, "center", color=PALE)
            y += 96
        on = self.is_online()
        for i, (label, act, color) in enumerate((
                ("OLD TV: " + ("ON" if self.tv else "OFF"), self.toggle_tv, "#17666b"),
                ("ONLINE: " + ("ON" if on else "OFF"), self.toggle_online, "#2c7fb0" if on else "#5b4030"),
                ("MUSIC", self.open_music, "#7d3fa0"), ("SOUND", self.open_sound, "#c2453a"))):
            self.button((44 + i % 2 * 322, y + 14 + i // 2 * 102, 310, 88), label, act, color, 27)
        self.button((44, y + 232, 632, 96), "DONE", lambda: self.goto(self.back_to), RED, 36)

    def draw_music(self):
        s, m, H = self.screen, self.music, main.H
        self.backdrop(.8, 200)
        spare = max(0, H - self.notch - 1280)
        per = 8
        top = self.panel(min(H - self.notch - 16, 1250 + spare // 2))
        self.heading("MUSIC", top + 42, 44)
        box = pygame.Rect(44, top + 82, 632, 88)
        pygame.draw.rect(s, INK, box, border_radius=14)
        name = m.current[0] if m.current else "Nothing to play"
        self.put("Paused" if m.on and m.paused else "Now playing" if m.on and m.started else "Music is off" if not m.on else "", (box.x + 20, box.y + 10), 17, color=GOLD)
        self.put(self.short(name, 26, 510), (box.x + 20, box.y + 38), 26, color=CREAM if m.on else "#8fb09a")
        if m.playing():
            for i in range(5):
                h = 10 + int(18 * abs(math.sin(self.now * (3 + i * .7) + i)))
                pygame.draw.rect(s, CYAN, (box.right - 74 + i * 11, box.bottom - 18 - h, 7, h), border_radius=2)
        y = top + 184
        self.button((44, y, 150, 72), "BACK", lambda: self.next_song(-1), "#7d3fa0", 24)
        self.button((206, y, 308, 72), "MUSIC: " + ("ON" if m.on else "OFF"), lambda: self.music_do(m.switch, not m.on, self.now), "#17666b", 26)
        self.button((526, y, 150, 72), "NEXT", self.next_song, "#7d3fa0", 24)
        y = top + 302
        self.put("VOL", (48, y), 24, "midleft", big=True)
        self.volume_bar(y, m.volume, "music")
        self.put(f"{round(m.volume * 100)}%", (676, y), 24, "midright", color=CYAN)
        y = top + 346
        for i, (key, label) in enumerate(music.SOURCES):
            r = pygame.Rect(44 + i * 213, y, 206, 66)
            self.button(r, label, lambda k=key: self.pick_source(k), "#286152" if m.source == key else "#173d36", 21)
            if m.source == key:
                pygame.draw.polygon(s, GOLD, [(r.x + 14, r.y), (r.right, r.y), (r.right - 14, r.bottom), (r.x, r.bottom)], 5)
        y = top + 424
        self.button((44, y, 206, 66), "ADD SONGS", lambda: self.music_do(m.add), "#c2453a", 21)
        self.button((257, y, 206, 66), "PLAY A LINK", self.open_link, "#2c7fb0", 21)
        self.button((470, y, 206, 66), "SHUFFLE " + ("ON" if m.shuffle else "OFF"), self.flip_shuffle, "#17666b", 18)
        self.button((44, y + 76, 632, 60), "VISUALIZER: " + self.visual_label(), self.open_visuals, "#7d3fa0", 23)
        self.put(self.short(m.message or "Pick songs from your phone. Tap X to take one out.", 18, 620), (CX, top + 580), 18, "center",
                 color=GOLD if m.message else PALE)
        songs = m.songs()
        pages = max(1, (len(songs) + per - 1) // per)
        self.song_page = min(self.song_page, pages - 1)
        bottom = top + min(H - self.notch - 16, 1250 + spare // 2)
        step = (bottom - 104 - (top + 602)) // per
        for i, song in enumerate(songs[self.song_page * per:][:per]):
            r = pygame.Rect(44, top + 602 + i * step, 632, step - 8)
            on, hot = song == m.current, r.collidepoint(self.mouse)
            pygame.draw.rect(s, "#286152" if on or hot else "#173d36", r, border_radius=10)
            self.put(str(self.song_page * per + i + 1), (r.x + 48, r.centery), 21, "midright", color=GOLD if on else "#8fb09a")
            own = m.own(song)
            self.put(self.short(song[0], 24, 460 if own else 530), (r.x + 66, r.centery), 24, "midleft",
                     color=PINK if song[1] in m.bad else GOLD if on else CREAM)
            if on:
                pygame.draw.rect(s, GOLD, r, 3, border_radius=10)
            self.buttons.append((r, lambda q=song: self.pick_song(q)))
            if own and (m.phone or m.is_link(song)):
                x = pygame.Rect(r.right - 76, r.y + 5, 68, r.h - 10)
                pygame.draw.rect(s, "#5b4030", x, border_radius=8)
                self.put("X", x.center, 24, "center")
                self.buttons.append((x, lambda q=song: self.take_out(q)))
        if not songs:
            self.put("No songs of yours yet", (CX, top + 700), 28, "center", color=GOLD)
            self.put("Press ADD MY SONGS to get started", (CX, top + 744), 21, "center")
        y = bottom - 92
        if pages > 1:
            turn = lambda d: setattr(self, "song_page", (self.song_page + d) % pages)
            self.button((44, y, 90, 74), "<", lambda: turn(-1), "#7d3fa0", 34)
            self.put(f"{self.song_page + 1} / {pages}", (184, y + 37), 22, "center")
            self.button((236, y, 90, 74), ">", lambda: turn(1), "#7d3fa0", 34)
        self.button((366, y, 310, 74), "DONE", lambda: setattr(self, "scene", "settings"), RED, 32)

    def draw_sound(self):
        self.backdrop()
        s, top = self.screen, self.panel(800)
        self.heading("SOUND", top + 54, 50)
        y = top + 108
        for mode, label, about in self.sounds.modes():
            r = pygame.Rect(44, y, 632, 126)
            on = self.sounds.mode == mode
            slab(s, r, "#286152" if on or r.collidepoint(self.mouse) else "#173d36", GOLD if on else CREAM, 14)
            self.draw_sound_icon(mode, r.x + 120, r.centery, GOLD if on else CREAM)
            self.put(label, (r.x + 250, r.y + 44), 30, "midleft", big=True, color=GOLD if on else CREAM)
            self.put(about, (r.x + 250, r.y + 84), 21, "midleft", color=CYAN if on else PALE)
            self.buttons.append((r, lambda m=mode: self.choose_sound(m)))
            y += 142
        y = top + 550 if len(self.sounds.modes()) > 2 else top + 430
        if not self.sounds.works:
            y = self.lines("No sound device was found", y, 22, color=PINK)
        else:
            y = self.lines("Plays through whatever your phone is connected to.", y, 22)
        y = self.lines("Each player's sounds come from their side of the table.", y + 12, 20, color=PALE)
        self.lines("Dolby or other surround effects are switched on in your phone's own sound settings.", y + 8, 19, color=PALE)
        self.button((44, top + 680, 310, 94), "TEST", self.test_sound, "#17666b", 32)
        self.button((366, top + 680, 310, 94), "DONE", lambda: setattr(self, "scene", "settings"), RED, 34)

    # -------------------------------------------------------------- online
    def draw_online(self):
        self.backdrop()
        top = self.panel(820)
        self.heading("PLAY ONLINE", top + 60, 54)
        self.lines("Play with one, two or three friends. The computer fills empty seats.", top + 124, 22)
        self.button((60, top + 200, 600, 120), "HOST A GAME", self.host_table, RED, 40)
        self.put("You get a code to share.", (CX, top + 346), 21, "center", color=PALE)
        self.button((60, top + 384, 600, 120), "JOIN A GAME", lambda: self.goto("join"), "#2c7fb0", 40)
        self.put("Type in your friend's code.", (CX, top + 530), 21, "center", color=PALE)
        y = self.lines("Games go through a free public relay, scrambled so nobody else can read them.", top + 580, 19, color=CYAN)
        self.lines("No account, no names, no chat. Turn ONLINE off in Settings to stay offline.", y + 4, 19, color=CYAN)
        self.button((210, top + 710, 300, 88), "BACK", lambda: self.goto("title"), "#5b4030", 32)

    def draw_join(self):
        self.backdrop()
        s, top = self.screen, self.panel(950)
        self.heading("TYPE THE CODE", top + 58, 48)
        for i in range(6):
            r = pygame.Rect(75 + i * 96, top + 118, 86, 104)
            pygame.draw.rect(s, INK, r.inflate(6, 6), border_radius=12)
            pygame.draw.rect(s, "#cfe0c4" if i < len(self.typed) else "#3a7a5c", r, border_radius=9)
            if i < len(self.typed):
                self.put(self.typed[i], r.center, 58, "center", big=True, color=INK)
        self.put("The player who's hosting has it.", (CX, top + 256), 21, "center", color=PALE)
        w, h = 194, 124
        spot = lambda i: (60 + i % 3 * 203, top + 290 + i // 3 * 132, w, h)
        for i, c in enumerate("123456789<0"):
            self.button(spot(i), c, lambda c=c: self.type_code(c), "#7d3fa0" if c == "<" else "#17666b", 46)
        ok = len(self.typed) == 6
        self.button(spot(11), "JOIN", self.join_table if ok else lambda: None, RED if ok else "#5a6a5e", 38)
        self.button((210, top + 838, 300, 88), "BACK", lambda: self.goto("online"), "#5b4030", 32)

    def draw_lobby(self):
        s, H, net = self.screen, main.H, self.net
        self.backdrop()
        if net is None:
            self.goto("online")
            return
        if net.state != "lobby":
            top, bad = self.panel(360), net.state == "failed"
            self.put("NO GAME" if bad else "ONE MOMENT", (CX, top + 70), 52, "center", big=True, color=PINK if bad else GOLD, outline=5, slant=.2)
            words = net.why if bad else ("Opening a table" if net.hosting else "Looking for the game") + "." * (1 + int(self.now * 2) % 3)
            self.lines(words, top + 144, 24)
            self.button((210, top + 246, 300, 88), "BACK", lambda: (self.goto("title"), self.goto("online")), "#5b4030", 32)
            return
        top = self.notch + max(0, H - self.notch - 1280) // 3
        self.put("ROOM CODE", (CX, top + 46), 30, "center", big=True, outline=4)
        self.put(net.code[:3] + " " + net.code[3:], (CX, top + 116), 92, "center", big=True, color=GOLD, outline=7, shadow=PINK)
        seats, humans = net.table(), net.humans()
        me = 0 if net.hosting else net.seat
        for i, (who, wear) in enumerate(seats):
            r = pygame.Rect(24 + i % 2 * 342, top + 196 + i // 2 * 412, 330, 396)
            label, color = PEOPLE[who]
            pygame.draw.rect(s, INK, r.inflate(10, 10), border_radius=16)
            pygame.draw.rect(s, color if humans[i] else "#4a5a50", r, border_radius=12)
            before, self.art.wear[who] = self.art.wear[who], tuple(wear)
            if before != tuple(wear):
                self.art.forget_portraits()
            face = self.art.portrait(who, "happy" if humans[i] else "neutral", 330)
            x = max(0, (face.get_width() - r.w) // 2)
            s.blit(face, (max(r.x, r.centerx - face.get_width() // 2), r.bottom - 390), (x, 0, min(face.get_width(), r.w), 330))
            pygame.draw.rect(s, INK, (r.x, r.bottom - 66, r.w, 66), border_radius=10)
            self.put("You" if i == me else label, (r.centerx, r.bottom - 46), 28, "center", big=True, color=GOLD if i == me else CREAM)
            what = "HOST" if i == 0 else "PLAYER" if humans[i] else "computer, until someone joins"
            self.put(what, (r.centerx, r.bottom - 17), 18, "center", color=CYAN if humans[i] else "#9cc48a")
        y = top + 1044
        if net.hosting:
            self.put("Tell your friends the code. Start whenever you like.", (CX, y), 23, "center", outline=3)
            self.button((24, y + 40, 260, 100), "SHORT GAME", lambda: self.new_game(1), RED, 28)
            self.button((296, y + 40, 236, 100), "FULL GAME", lambda: self.new_game(2), "#7d3fa0", 28)
            self.button((544, y + 40, 152, 100), "LEAVE", lambda: self.goto("title"), "#5b4030", 24)
        else:
            self.put("Waiting for the host to start...", (CX, y), 26, "center", outline=3)
            self.button((210, y + 40, 300, 100), "LEAVE", lambda: self.goto("title"), "#5b4030", 32)

    # ----------------------------------------------------------- the table
    def draw(self):
        if self.scene != "pause":
            super().draw()
            return
        self.buttons, self.named = [], {}
        self.backdrop()
        top = self.notch + max(20, (main.H - self.notch - 900) // 2)
        self.put("PAUSED", (CX, top + 60), 76, "center", big=True, color=GOLD, outline=6, slant=.2)
        for i, (label, act, color) in enumerate((
                ("RESUME", lambda: self.goto("game"), RED), ("CHARACTERS", lambda: self.goto("wardrobe"), "#7d3fa0"),
                ("TILES", lambda: self.goto("tiles"), "#17666b"), ("PLACES", lambda: self.goto("places"), "#2f7f56"),
                ("SETTINGS", lambda: self.goto("settings"), "#c2453a"), ("QUIT TO TITLE", lambda: self.goto("title"), "#5b4030"))):
            self.button((110, top + 150 + i * 122, 500, 106), label, act, color, 34)
        self.draw_focus()

    def draw_side(self, seat):
        App.draw_side(self, seat)       # rows of six, as on a computer

    def draw_cards(self):
        s, g = self.screen, self.game
        for i, seat in enumerate((3, 2, 1)):
            self.draw_rival(seat, 8 + i * 237, self.cards_y)
        self.draw_player(0, 8, self.strip_y + 4)
        # the bonus tiles
        y = self.dora_y
        slab(s, (8, y, 262, 86), (16, 44, 40, 225), GOLD)
        self.put("DORA", (30, y + 7), 16, color=GOLD)
        for i in range(5):
            self.stand(g.indicators[i] if i < len(g.indicators) else None, 30, (24 + i * 33, y + 35))
        for i, k in enumerate(dict.fromkeys(g.dora)):
            if i < 2:
                s.blit(self.art.tile(k * 4 + 1, 38, 0, True), (212 - i * 18, y + 22))
        self.draw_side_buttons()

    def draw_side_buttons(self):
        s, y = self.screen, self.dora_y
        for i, (label, on, act) in enumerate((
                ("Auto", self.auto, self.toggle_auto), ("Coach", self.coach, self.toggle_coach),
                ("No calls", self.no_calls, self.toggle_calls), ("Yaku", None, self.show_yaku),
                ("Menu", None, lambda: self.goto("pause")))):
            r = pygame.Rect(278 + i * 88, y, 84, 86)
            slab(s, r, "#1d4a40", CYAN if on else "#9cc48a", 9)
            self.put(label, (r.centerx, r.centery - (11 if on is not None else 0)), 18, "center", color=CYAN if on else CREAM)
            if on is not None:
                self.put("on" if on else "off", (r.centerx, r.centery + 16), 17, "center", color=CYAN if on else "#8fb09a")
            self.buttons.append((r, act))

    def draw_rival(self, seat, x, y):
        s, g, h = self.screen, self.game, self.card_h
        p, up = g.players[seat], g.turn == seat
        card = pygame.Surface((230, h), pygame.SRCALPHA)
        card.fill(COLORS[seat])
        if up:                          # sunburst behind the face
            for i in range(9):
                a = i * math.tau / 9 + int(self.now * 6) / 40
                pygame.draw.polygon(card, GOLD, [(115, h * .4), (115 + 240 * math.cos(a), h * .4 + 240 * math.sin(a)),
                                                 (115 + 240 * math.cos(a + .16), h * .4 + 240 * math.sin(a + .16))])
        size = int((h - 46) * 1.45)
        face = self.art.portrait(CAST[seat], self.moods.get(seat, "fierce" if p.riichi else "neutral"), size)
        card.blit(face, (115 - face.get_width() // 2, 0))
        pygame.draw.rect(card, INK, (0, h - 50, 230, 50))
        for corner in ([(0, 0), (12, 0), (0, h)], [(230, 0), (230, h), (218, h)]):
            pygame.draw.polygon(card, (0, 0, 0, 0), corner)
        s.blit(card, (x, y))
        pygame.draw.polygon(s, GOLD if up else CREAM, [(x + 12, y), (x + 230, y), (x + 218, y + h), (x, y + h)], 3)
        self.put(NAMES[seat], (x + 14, y + h - 46), 19 if len(NAMES[seat]) < 8 else 17, big=True)
        self.real_person(seat, x + 28, y + 18)
        wind = "Dealer" if seat == g.dealer else R.WIND_NAMES[g.seat_wind(seat) - 27]
        self.put(wind, (x + 14, y + h - 21), 15, color=GOLD if seat == g.dealer else PALE)
        self.put(f"{p.score:,}", (x + 212, y + h - 24), 23, "midright", color=GOLD)
        if p.riichi:
            self.put("RIICHI!", (x + 115, y + h - 64), 25, "center", big=True, outline=4, edge=RED, slant=.2)

    # ------------------------------------------------------------ your hand
    def hand_layout(self):
        """Two rows of seven, so that the tiles are big enough for a thumb."""
        p = self.game.players[0]
        full = [t for t in p.hand if t != p.drawn] + ([p.drawn] if p.drawn is not None else [])
        out = []
        for i, t in enumerate(full):
            gap = 14 if t == p.drawn and i % 7 else 0
            out.append((t, pygame.Rect(10 + i % 7 * 98 + gap, self.row1 if i < 7 else self.row2, 97, 129)))
        return out

    lift = 0

    def draw_hand(self):
        s, g, p = self.screen, self.game, self.game.players[0]
        turn = self.my_go() and self.req.type == "turn"
        legal = self.req.options.get("discard", []) if turn else []
        if turn and self.riichi_mode:
            legal = self.req.options["riichi"]
        tip = self.advice[0] if self.coach and self.advice and turn else None
        arrow = None
        for t, r in sorted(self.hand_layout(), key=lambda q: (q[1].y, -abs(q[1].centerx - CX))):
            pos = r.move(0, -18 if t == self.picked and t in legal else 0)
            self.stand(t, 97, pos, glow=kind(t) in g.dora)
            if turn and t not in legal:
                dim = pygame.Surface(r.size, pygame.SRCALPHA)
                pygame.draw.rect(dim, (16, 44, 40, 150), dim.get_rect(), border_radius=11)
                s.blit(dim, pos)
            if t == self.picked and t in legal:
                pygame.draw.rect(s, GOLD, pos, 5, border_radius=12)
            if tip and tip[0] in ("discard", "riichi") and tip[1] == t:
                arrow = r.centerx, pos.y - 8 + int(4 * math.sin(int(self.now * 12) / 2))
        if arrow:                       # last, so the row below doesn't cover it
            x, y = arrow
            pygame.draw.polygon(s, INK, [(x - 21, y - 21), (x + 21, y - 21), (x, y + 9)])
            pygame.draw.polygon(s, CYAN, [(x - 14, y - 17), (x + 14, y - 17), (x, y + 3)])
        # melds take the places their tiles left in the second row
        n, count = len(p.hand), sum(4 if m.is_kan else 3 for m in p.melds)
        if p.melds:
            left = 10 + max(0, n - 7) * 98 + (24 if n > 7 else 0)
            mw = min(70, int((706 - left - 12 * len(p.melds)) / (count + .34 * len(p.melds))))
            x = 710
            for m in p.melds:
                for tile, side in reversed(self.meld_layout(m, 0)):
                    glow = tile is not None and kind(tile) in g.dora
                    im = self.art.tile(tile, mw, 90 if side else 0, glow)
                    x -= im.get_width()
                    self.stand(tile, mw, (x, self.row2 + 129 - im.get_height()), 90 if side else 0, glow)
                    x -= 1
                x -= 10
        if self.req.type in ("turn", "call") and not self.shows:
            y = self.strip_y + 17
            if self.coach and self.advice and self.my_go():
                for line in self.wrap(self.advice[1], 20, 432, False)[:2]:
                    self.put(line, (278, y), 20, "midleft", color=CYAN, outline=3)
                    y += 25
            w = p.waits()
            if w and not (turn and p.drawn is None):
                seen = g.visible_to(0)
                bad = p.furiten(w)
                y = self.strip_y + 62
                self.put("FURITEN" if bad else "WAITING", (278, y + 24), 17, "midleft", color=PINK if bad else GOLD, outline=2)
                for i, k in enumerate(w[:6]):
                    s.blit(self.art.tile(k * 4 + 1, 34), (368 + i * 57, y))
                    self.put(str(4 - seen[k]), (406 + i * 57, y + 32), 18, "midleft", outline=2)

    def button_rows(self, items):
        """Puts as many buttons as fit on each row, from the bottom up."""
        rows, row, used = [], [], 0
        for item in items:
            w = 112 + 37 * len(item[4]) + (30 if len(item[0]) > 4 else 0)
            if row and used + w + 10 > 704:
                rows.append(row)
                row, used = [], 0
            row.append((item, w))
            used += w + 10
        rows.append(row)
        for up, row in enumerate(reversed(rows)):
            x = CX - (sum(w for _, w in row) + 10 * (len(row) - 1)) // 2
            for (label, kana, act, color, tiles), w in row:
                self.button((x, self.choices_y - 86 * up, w, 78), label, act, color, 27, tiles, kana)
                x += w + 10

    def draw_choices(self):
        """The sideways phone's choices, in rows that fit."""
        items = []
        self.button = lambda rect, label, act, color, size, tiles, kana: items.append((label, kana, act, color, tiles))
        try:
            super().draw_choices()
        finally:
            del self.button
        self.button_rows(items[::-1])

    # ---------------------------------------------------------- the anime bits
    def draw_game(self):
        subtitle, self.subtitle = self.subtitle, None
        super().draw_game()
        self.subtitle = subtitle
        if subtitle and subtitle[1] > self.now and (self.req.type in ("turn", "call") or self.shows) and not (
                self.shows and self.shows[0]["type"] == "card"):
            lines = self.wrap(subtitle[0], 32, 660, False)
            y = main.CY + 260 if self.shows else self.dora_y + 150
            for line in lines:
                self.put(line, (CX, y), 32, "center", color="#ffee55", outline=4, edge="#101010", slant=.15)
                y += 40

    def draw_bubble(self, seat, text):
        App.draw_bubble(self, seat, text)

    def cut_size(self, wide):
        return max(1040, wide * 13 // 9), 292

    def cut_places(self):
        return main.CY - 130, (CX, main.CY + 90), (CX + 170, main.CY + 168)

    def draw_episode(self, show, t):
        g, (f, ox) = self.game, (self.full, self.ox)
        fw, fh = f.get_size()
        slide = max(0, 1 - t / .25) ** 2
        a, b = int(fh * .56), int(fh * .46)             # where the colour starts, left and right
        f.fill("#0d1a18")
        col = pygame.Color(COLORS[g.dealer])
        pygame.draw.polygon(f, col, [(0, a), (fw, b), (fw, fh), (0, fh)])
        r = random.Random(int(self.now * 12))
        for _ in range(12):
            y = r.randrange(b, fh)
            pygame.draw.polygon(f, col.lerp("white", .4), [(fw, y), (r.randrange(0, fw), y + 3), (fw, y + 8)])
        size = min(820, int(fh * .54))
        face = self.art.portrait(CAST[g.dealer], "fierce", size)
        f.blit(face, ((fw - face.get_width()) // 2 + int(500 * slide), fh - size))
        pygame.draw.polygon(f, "#0d1a18", [(0, 0), (fw, 0), (fw, b), (0, a)])
        pygame.draw.line(f, CREAM, (0, a), (fw, b), 8)
        y = self.notch + 50
        self.put(f"第{self.episode}話", (50, y), 92, big=True, color=CREAM, outline=4, edge=RED)
        self.put(f"EPISODE {self.episode}", (56, y + 134), 34, big=True, color=GOLD)
        y += 206
        for line in self.wrap(f"“{show['title']}”", 42, 610):
            self.put(line, (54, y), 42, big=True, slant=.12)
            y += 60
        self.put(g.round_name + (f"  Honba {g.honba}" if g.honba else ""), (54, y + 14), 32, color=PINK)
        self.put(f"{'You deal' if g.dealer == 0 else NAMES[g.dealer] + ' deals'} this hand", (54, y + 60), 26)

    # -------------------------------------------------------------- results
    def draw_result(self):
        s, res, H = self.screen, self.req.result, main.H
        self.shade((10, 30, 30, 175))
        if res["type"] != "win":
            top = self.panel(560)
            self.heading("Hand aborted" if res["type"] == "abort" else "The wall runs out", top + 66)
            if res["type"] == "abort":
                sub = res["reason"]
            elif res["nagashi"]:
                sub = "Nagashi mangan: " + ", ".join(NAMES[i] for i in res["nagashi"])
            else:
                sub = "Ready hands: " + (", ".join(NAMES[i] for i in range(4) if res["tenpai"][i]) or "nobody")
            self.lines(sub, top + 130, 26)
            self.draw_changes(res["change"], 70, top + 196, 580, 54)
            self.button((160, top + 436, 400, 96), "NEXT", self.next_page, RED, 38)
            return
        w = res["wins"][self.win_page]
        seat, sc = w["seat"], w["score"]
        high = min(H - self.notch - 16, 830 + 48 * len(sc.yaku[:12]) + (76 if w["melds"] else 0))
        top = self.panel(high)
        # who won
        band = pygame.Surface((664, 250), pygame.SRCALPHA)
        band.fill(COLORS[seat])
        for i in range(12):
            a = i * math.tau / 12 + int(self.now * 6) / 40
            pygame.draw.polygon(band, pygame.Color(COLORS[seat]).lerp("white", .25), [
                (160, 150), (160 + 800 * math.cos(a), 150 + 800 * math.sin(a)), (160 + 800 * math.cos(a + .2), 150 + 800 * math.sin(a + .2))])
        band.blit(self.art.portrait(CAST[seat], "happy", 290), (14, 2))
        s.blit(band, (28, top + 14))
        self.put(KANA["Tsumo" if sc.tsumo else "Ron"] + "!", (490, top + 90), 88, "center", big=True, color=GOLD, outline=7, edge=RED, slant=.2)
        self.put(NAMES[seat] + (" win!" if seat == 0 else " wins!"), (490, top + 170), 36, "center", big=True, outline=4)
        self.put("Self-drawn" if sc.tsumo else f"from {NAMES[w['source']]}", (490, top + 216), 24, "center", outline=3)
        # the hand
        dora = self.game.dora + [R.next_dora(kind(t)) for t in w["ura"]]
        n = len(w["hand"]) + 1
        tw = min(58, (640 - 10) // n - 1)
        x, y = CX - (n * (tw + 1) + 10) // 2, top + 286
        for t in sorted(w["hand"]):
            self.stand(t, tw, (x, y), glow=kind(t) in dora)
            x += tw + 1
        x += 10
        self.stand(w["tile"], tw, (x, y), glow=kind(w["tile"]) in dora)
        pygame.draw.rect(s, PINK, (x - 3, y - 3, tw + 6, tw * 4 // 3 + 6), 4, border_radius=7)
        y += tw * 4 // 3 + 16
        if w["melds"]:
            count = sum(4 if m.is_kan else 3 for m in w["melds"])
            mw = min(46, int((640 - 10 * len(w["melds"])) / (count + .34 * len(w["melds"]))))
            wide = sum(self.art.tile(t, mw, 90 if side else 0).get_width() + 1 for m in w["melds"] for t, side in self.meld_layout(m, seat))
            x = CX - (wide + 10 * (len(w["melds"]) - 1)) // 2
            for m in w["melds"]:
                for tile, side in self.meld_layout(m, seat):
                    im = self.art.tile(tile, mw, 90 if side else 0)
                    s.blit(im, (x, y + mw * 4 // 3 - im.get_height()))
                    x += im.get_width() + 1
                x += 10
            y += mw * 4 // 3 + 12
        self.put("Dora", (44, y + 22), 20, "midleft", color=GOLD)
        for i, t in enumerate(self.game.indicators):
            s.blit(self.art.tile(t, 34), (100 + i * 37, y))
        if w["ura"]:
            self.put("Ura dora", (396, y + 22), 20, "midleft", color=GOLD)
            for i, t in enumerate(w["ura"]):
                s.blit(self.art.tile(t, 34), (490 + i * 37, y))
        y += 60
        # why it scores, then how much
        end = top + high - 116 - 4 * 42 - 122
        yaku = sc.yaku[:12]
        step = min(48, (end - y) // len(yaku))
        for name, han in yaku:
            pygame.draw.rect(s, "#245447", (40, y, 640, step - 4), border_radius=6)
            size = min(23, step - 14)
            mid = y + step // 2 - 2
            self.put(name, (56, mid), size, "midleft")
            self.put(self.short(english(name), size - 3, 250), (300, mid), size - 3, "midleft", color=PALE)
            self.put("Yakuman" if sc.yakuman else f"{han} han", (666, mid), size - 1, "midright", color=GOLD)
            y += step
        y = end + 8
        self.put("" if sc.yakuman else f"{sc.han} han, {sc.fu} fu", (50, y + 24), 27, "midleft")
        self.put(f"{sc.total:,} points", (672, y + 24), 40, "midright", big=True, color=GOLD, outline=3)
        if sc.limit:
            self.put(sc.limit.upper() + "!", (CX, y + 76), 40, "center", big=True, color=PINK, outline=4, edge=CREAM, slant=.2)
        self.draw_changes(res["change"], 70, y + 112, 580, 42)
        more = self.win_page + 1 < len(res["wins"])
        self.button((160, top + high - 110, 400, 94), "NEXT WIN" if more else "NEXT", self.next_page, RED, 38)

    def draw_final(self):
        s, g, H = self.screen, self.game, main.H
        self.backdrop()
        order = g.ranking()
        for place, x, size in ((3, 215, 400), (2, 610, 380), (1, 100, 360)):
            self.stand_out(self.art.portrait(CAST[order[place]], "neutral", size), x - size * 5 // 12, H - size)
        self.stand_out(self.art.portrait(CAST[order[0]], "happy", 470), 175, H - 450)
        top = self.notch + 20
        self.heading("YOU WIN!" if order[0] == 0 else f"{NAMES[order[0]]} wins!".upper(), top + 70, 84)
        slab(s, (50, top + 146, 620, 330), (16, 44, 40, 235), GOLD, 24)
        for place, seat in enumerate(order):
            y, c = top + 170 + place * 74, GOLD if place == 0 else CREAM
            self.put(("1st", "2nd", "3rd", "4th")[place], (96, y), 38, color=c)
            self.put(NAMES[seat], (210, y), 38, color=c)
            self.put(f"{g.players[seat].score:,}", (626, y), 38, "topright", color=c)
        self.button((60, top + 500, 290, 104), "AGAIN", lambda: self.new_game(g.rounds), RED, 38)
        self.button((370, top + 500, 290, 104), "TITLE", lambda: self.goto("title"), "#5b4030", 38)

    # ----------------------------------------------------------------- help
    def draw_help(self):
        s, H, items = self.screen, main.H, list(YAKU.items())
        self.backdrop()
        high = min(H - self.notch - 16, 1300)
        top = self.panel(high)
        pages = [0, 10] + [1 + i for i in range((len(items) + 9) // 10)]
        at = pages.index(self.page) if self.page in pages else 0
        if self.page in (0, 10):
            self.heading("HOW TO PLAY", top + 50, 48)
            y = top + 108
            for head, body in self.RULES[self.page // 10]:
                self.put(head, (48, y), 29, color=PINK)
                y += 42
                for line in self.wrap(" ".join(body), 26, 620, False):
                    self.put(line, (48, y), 26)
                    y += 37
                y += 22
            if self.page == 0:
                self.put("Finished hand", (48, y), 29, color=CYAN)
                x = 48
                for t in (4, 8, 12, 52, 56, 60, 72, 76, 80, 125, 126, 127, 45, 46):
                    s.blit(self.art.tile(t, 41), (x, y + 48))
                    x += 42 + (11 if t in (12, 60, 80, 127) else 0)
        else:
            self.heading("YAKU", top + 40, 40)
            self.put("han: closed / open    - closed only    Y yakuman", (CX, top + 80), 19, "center", color=PALE)
            step = (high - 100 - 110) // 10
            for i, (name, (eng, c, o, how)) in enumerate(items[(self.page - 1) * 10:self.page * 10]):
                y = top + 102 + i * step
                pygame.draw.rect(s, "#245447", (34, y, 652, step - 6), border_radius=8)
                self.put(name, (48, y + 5), 24, color=GOLD if c != "Y" else PINK)
                x = 48 + self.art.font(24).size(name)[0] + 16
                self.put(self.short(eng, 20, 596 - x), (x, y + 8), 20)
                self.put(f"{c} / {o}", (672, y + 5), 24, "topright", color=CYAN)
                size = 19
                lines = self.wrap(how, size, 624, False)
                if len(lines) > 2 or len(lines) > 1 and step < 88:
                    size = 17
                    lines = self.wrap(how, size, 624, False)
                for j, line in enumerate(lines[:2]):
                    self.put(line, (48, y + 38 + j * (size + 3)), size, color=PALE)
        go = lambda n: (lambda: setattr(self, "page", n))
        y = top + high - 98
        if at > 0:
            self.button((36, y, 200, 84), "PREV", go(pages[at - 1]), "#7d3fa0", 30)
        if at + 1 < len(pages):
            self.button((246, y, 200, 84), "MORE", go(pages[at + 1]), "#7d3fa0", 30)
        self.button((456, y, 228, 84), "BACK", lambda: self.goto(self.back_to), RED, 30)
