#!/usr/bin/env python3
"""The phone version: the same game on a wide screen with big, tappable tiles.

Run it on a computer with  python phone.py  to preview what the phone shows.
"""
import math
import random
import time

import pygame

import main
import table3d
import rules as R
from main import (App, CAST, COLORS, CREAM, CYAN, GOLD, INK, KANA, NAMES, PINK, RED,
                  rotate, slab)
from rules import kind
from tall import Upright
from yaku import YAKU, english

W, H, CX, CY = 1280, 592, 640, 226      # a wide screen instead of 4:3
TW, TH = 40, 53                         # river tiles
WEB = hasattr(pygame, "set_stage")      # inside the Android app
HAND = 84                               # width of the tiles in your hand


class Film:
    """The launcher's preview in the Android app: the same thing, filmed (see mobile/make_film.py).
    Playing a film is much lighter for a phone than drawing a second game."""
    def __init__(self, app, name):
        self.name, self.app, self.shown = name, app, None
        self.still = pygame.image.load(main.asset("film", name + ".jpg"))
        self.caption = main.Demo.REEL[0][5]

    def picture(self, now, size):
        if self.shown is None or self.shown.get_size() != tuple(size):
            self.shown = pygame.transform.smoothscale(self.still, size)
        at = pygame.film(self.name, self.shown)
        for length, *_, caption in main.Demo.REEL if at >= 0 else ():
            if at < length:
                self.caption = caption
                break
            at -= length
        return self.shown


class PhoneApp(App):
    PHONE = True
    VISUAL_RATE = 1 / 14
    camera = table3d.Camera(640, 222, 32, 1300, 1255)
    board = 348, 142
    throw = 200, 310
    video = pygame.Rect(350, 124, 580, 268)
    logo = (640, 30, 40), (640, 82, 52)
    crowd = tuple((-4 + i * 212, 370, 268) for i in range(6))

    def __init__(self, *args, **kw):
        main.H, main.CY = H, CY
        super().__init__(*args, **kw)
        self.art.img["tv"] = self.art.img["tv_phone"]
        self.art.phone, self.art.views = True, {}
        self.forget_pictures()
        self.picked = None              # tap once to lift a tile, again to discard

    def request(self, req):
        self.picked = None
        super().request(req)

    # -------------------------------------------------------------- scenes
    def draw_title(self):
        s = self.screen
        self.backdrop(.7, 220)
        bob = lambda i: int(3 * math.sin(int(self.now * 8) / 8 * 1.6 + i))
        for seat, x, size, mood in ((2, -30, 400, "fierce"), (0, 150, 380, "fierce"),
                                    (1, 775, 400, "neutral"), (3, 985, 380, "happy")):
            self.stand_out(self.art.portrait(CAST[seat], mood, size), x, H - size + 14 + bob(x), {0: -.8, 1: .8, 2: -1, 3: 1}[seat])
        self.put("SUMMER", (640, 58), 76, "center", big=True, color=GOLD, outline=6, slant=.22, edge=INK, shadow=PINK)
        self.put("RIICHI", (640, 147), 94, "center", big=True, color=CREAM, outline=7, slant=.22,
                 edge="#a01848", shadow=INK)
        self.put(main.CREDIT, (640, 219), 21, "center", color=GOLD, outline=4)
        choices = [("SHORT GAME", lambda: self.new_game(1), RED), ("FULL GAME", lambda: self.new_game(2), "#7d3fa0"),
                   ("HOW TO PLAY", lambda: self.goto("help"), "#17666b")]
        if self.is_online():
            choices.insert(0, ("PLAY ONLINE", self.open_online, "#2c7fb0"))
        step = 112 if len(choices) < 4 else 87
        for i, (label, act, color) in enumerate(choices):
            self.button((470, 240 + i * step, 340, step - 13), label, act, color, 32)
        self.draw_gallery_button()

    def draw_side(self, seat):
        p = self.game.players[seat]
        side = seat % 2
        shown = [r for r in p.river if not r.called]
        gone = next((i for i, r in enumerate(p.river) if r.riichi and r.called), None)
        turned = next((r for r in shown if r.riichi), None)
        if gone is not None:
            turned = next((r for r in p.river[gone:] if not r.called), None)
        start = (196 if side else 89) if self.solid else (189 if side else 80)  # rivers: two rows of nine
        x, r = 0, None
        for i, rt in enumerate(shown):
            if i in (0, 9):
                x, row = -TW * 4.5, i // 9
            sideways = rt is turned
            tw = TH if sideways else TW
            r = self.table_tile(rt.tile, x + tw / 2, start + TH / 2 + row * (TH + 1), seat, TW, sideways,
                                tag=(seat, i, rt.tile))
            x += tw
        if r and self.game.last_discard == seat and p.river and not p.river[-1].called \
                and self.req.type in ("turn", "call"):
            self.marks.append(r)
        if seat == 0:
            return
        res = self.req.result if self.req.type == "hand_over" and not self.shows else None
        show = res and (any(v["seat"] == seat for v in res.get("wins", []))
                        or res.get("tenpai", [0] * 4)[seat])
        w, depth = 24, (322 if side else 203) if self.solid else (315 if side else 206)
        x = -215 if side else -260
        for t in p.hand:
            self.table_tile(t if show else None, x + (5 if t == p.drawn else 0) + w / 2, depth, seat, w, stand=not show)
            x += w + 1
        x = 215 if side else 260
        mw = 28
        for m in p.melds:
            for tile, sideways in reversed(self.meld_layout(m, seat)):
                tw = 37 if sideways else mw
                self.table_tile(tile, x - tw / 2, depth - 2 + (4 if sideways else 0), seat, mw, sideways)
                x -= tw + 1
            x -= 5

    def draw_column(self, side):
        if side < 0:
            self.draw_dora()
        for seat, x, y in ((3, 6, 106), (0, 6, 214)) if side < 0 else ((2, 1018, 6), (1, 1018, 114)):
            self.draw_player(seat, x, y)
        if side > 0:
            self.draw_side_buttons()

    def draw_dora(self):
        g, s = self.game, self.screen
        slab(s, (6, 6, 256, 92), (16, 44, 40, 225), GOLD)
        self.put("DORA", (30, 10), 16, color=GOLD)
        for i in range(5):
            t = g.indicators[i] if i < len(g.indicators) else None
            self.stand(t, 30, (24 + i * 32, 38 if self.solid else 34))
        for i, k in enumerate(dict.fromkeys(g.dora)):
            if i < 2:                   # the actual bonus tiles
                s.blit(self.art.tile(k * 4 + 1, 36, 0, True), (206 - i * 18, 26))

    def draw_player(self, seat, x, y):
        g, s = self.game, self.screen
        p = g.players[seat]
        up = g.turn == seat
        card = pygame.Surface((256, 100), pygame.SRCALPHA)
        card.fill(COLORS[seat])
        if up:
            for i in range(9):
                a = i * math.tau / 9 + int(self.now * 6) / 40
                pygame.draw.polygon(card, GOLD, [
                    (62, 50), (62 + 200 * math.cos(a), 50 + 200 * math.sin(a)),
                    (62 + 200 * math.cos(a + .16), 50 + 200 * math.sin(a + .16))])
        mood = self.moods.get(seat, "fierce" if p.riichi else "neutral")
        card.blit(self.art.portrait(CAST[seat], mood, 134), (8, -4))
        pygame.draw.polygon(card, INK, [(126, 0), (256, 0), (256, 100), (112, 100)])
        for corner in ([(0, 0), (12, 0), (0, 100)], [(256, 0), (256, 100), (244, 100)]):
            pygame.draw.polygon(card, (0, 0, 0, 0), corner)
        s.blit(card, (x, y))
        pygame.draw.polygon(s, GOLD if up else CREAM,
                            [(x + 12, y), (x + 256, y), (x + 244, y + 100), (x, y + 100)], 3)
        self.put(NAMES[seat], (x + 134, y + 8), 21, big=True)
        self.real_person(seat, x + 26, y + 16)
        wind = "Dealer" if seat == g.dealer else R.WIND_NAMES[g.seat_wind(seat) - 27]
        self.put(wind, (x + 134, y + 38), 17, color=GOLD if seat == g.dealer else "#cfe6bf")
        self.put(f"{p.score:,}", (x + 130, y + 62), 25, color=GOLD)
        if p.riichi:
            self.put("RIICHI!", (x + 62, y + 84), 20, "center", big=True, outline=3, edge=RED, slant=.2)

    def draw_side_buttons(self):
        s = self.screen
        for i, (label, on, act) in enumerate((
                ("Coach", self.coach, self.toggle_coach), ("No calls", self.no_calls, self.toggle_calls),
                ("Yaku", None, self.show_yaku), ("Menu", None, lambda: self.goto("pause")),
                ("Auto-play", self.auto, self.toggle_auto))):
            r = pygame.Rect(1018 + i % 2 * 130, 224 + i // 2 * 62, 254 if i == 4 else 124, 56)
            slab(s, r, "#1d4a40", CYAN if on else "#9cc48a", 10)
            self.put(label, (r.centerx, r.centery - (9 if on is not None else 0)), 21, "center", color=CYAN if on else CREAM)
            if on is not None:
                self.put("on" if on else "off", (r.centerx, r.centery + 14), 15, "center", color=CYAN if on else "#8fb09a")
            self.buttons.append((r, act))

    def show_yaku(self):
        self.goto("help")
        self.page = 1

    def draw(self):
        if self.scene != "pause":
            super().draw()
            return
        self.buttons, self.named = [], {}
        self.backdrop()
        self.put("PAUSED", (640, 90), 70, "center", big=True, color=GOLD, outline=6, slant=.2)
        for i, (label, act) in enumerate((
                ("RESUME", lambda: self.goto("game")), ("CHARACTERS", lambda: self.goto("wardrobe")),
                ("TILES", lambda: self.goto("tiles")), ("PLACES", lambda: self.goto("places")),
                ("SETTINGS", lambda: self.goto("settings")), ("QUIT TO TITLE", lambda: self.goto("title")))):
            x, y = 240 + i % 2 * 410, 180 + i // 2 * 124
            self.button((x, y, 390, 100), label, act, (RED, "#7d3fa0", "#17666b", "#2f7f56", "#c2453a", "#5b4030")[i], 32)
        self.draw_focus()

    # ---- the screen.  There's nothing to choose: the picture takes the shape of the phone and
    # is drawn at the phone's own pixels.  A phone that can't keep up gets a slightly softer one.
    LEVELS = (1, .8, .64, .5)
    TURNS = {"auto": ("AUTOMATIC", "Turn your phone: the game turns with it."),
             "portrait": ("UPRIGHT", "Stays upright, however you hold the phone."),
             "landscape": ("SIDEWAYS", "Stays sideways, however you hold the phone.")}

    def apply_size(self):
        if hasattr(pygame, "set_turn"):     # only in the Android app
            level = self.settings.get("detail")
            # one step sharper than last time, in case that was only a slow moment
            self.level = max(0, min(level, len(self.LEVELS) - 1) - 1) if type(level) is int else 0
            pygame.set_turn(self.turn_choice())
            self.fit()
        else:
            super().apply_size()

    def window_shape(self):
        """Width, height, what to keep clear at the ends, and at the top when it's upright."""
        if hasattr(pygame, "window_shape"):
            return pygame.window_shape()
        return *super().window_shape(), 0

    def fit(self):
        """Fills any screen, and changes to the upright layout when the phone is turned."""
        shape = self.window_shape()
        if shape == self.fitted or min(shape[:2]) < 1:
            self.settling = None
            return False
        if WEB and self.fitted:         # while Android moves its bars or turns, wait for the final shape
            if self.settling is None or self.settling[0] != shape:
                self.settling = shape, time.monotonic()
            if time.monotonic() - self.settling[1] < .15:
                return False
        self.settling = None
        self.fitted, before = shape, (main.W, main.H, main.CY, self.notch)
        ww, wh, safe, top = (*shape, 0)[:4]
        tall = wh >= ww
        self.__class__ = UprightPhone if tall else PhoneApp
        if tall:
            k = self.stand_up(ww, wh, top)
        else:
            main.W, main.H, main.CX, main.CY, self.notch = W, H, CX, CY, 0
            k = min((ww - 2 * safe) / W, wh / H)
            self.ox = max(0, min(W, round((ww / k - W) / 2)))
            self.oy = max(0, min(H, round((wh / k - H) / 2)))
            self.slack = max(0, self.ox - math.ceil(safe / k))
            self.lie_down()
        if hasattr(pygame, "set_sharpness"):
            # the phone's real pixels for each step of the stage; more than 2.4 can't be seen
            pygame.set_sharpness(max(.5, min(2.4, k * pygame.density()) * self.LEVELS[self.level]))
            self.forget_pictures()
        elif before != (main.W, main.H, main.CY, self.notch):
            self.forget_pictures()
        self.new_picture()
        return True

    def preview(self):
        return Film(self, "tall" if isinstance(self, Upright) else "wide") if WEB else super().preview()

    # ---- the splash must never hold up the game, however slow the phone is
    slices = 12 if WEB else 6

    def draw_splash(self):
        if not WEB:
            return super().draw_splash()
        if self.splash_end is None:
            self.splash_end = time.monotonic() + 9
        if self.leaving == 2:           # the note is on the screen: now the menu can take its time
            self.end_splash()
            return self.draw_cover()
        if self.splash and self.now - self.splash_at >= main.SPLASH_LENGTH or time.monotonic() > self.splash_end:
            self.leaving = 1
        try:
            if not self.leaving:
                return super().draw_splash()
        except Exception as problem:
            print("splash skipped:", repr(problem))
        self.shade((6, 8, 26, 200))
        self.put("LOADING...", (main.W // 2, main.H // 2), 40, "center", big=True, color=GOLD)
        self.leaving = 2

    leaving = 0

    def end_splash(self):
        """How smoothly the splash ran shows how sharp a picture this phone can manage."""
        if WEB and self.leaving < 2:
            self.leaving = 1            # a tap: says so first, and goes on with the next picture
            return
        super().end_splash()
        late = sorted(self.slow)[len(self.slow) // 2] if WEB and len(self.slow) > 7 else 0
        if late > 1.75:
            self.level = max(self.level, next((i for i, k in enumerate(self.LEVELS) if k * k * late < 1.5),
                                              len(self.LEVELS) - 1))
            self.fitted = None
            self.fit()

    def shade(self, color):
        if WEB:                         # a canvas can be darkened as it is, without a second picture
            pygame.draw.rect(self.full, color, self.full.get_rect())
        else:
            super().shade(color)

    def lie_down(self):
        """Forgets the places that were worked out for an upright screen."""
        for name in ("camera", "video", "logo", "crowd"):
            self.__dict__.pop(name, None)

    level, slow, settling, splash_end = 0, (), None, None

    def card_draws_tv(self):
        return hasattr(pygame, "set_tv") or super().card_draws_tv()

    def forget_pictures(self):
        """Everything drawn before has the wrong size or sharpness now."""
        self.slow = []
        if self.art:
            self.art.cache.clear()
            self.art.wides.clear()
            self.art.tall, self.art.camera = isinstance(self, Upright), self.camera
            self.pictures3d, self.demo, self.flying, self.focus_at = {}, None, None, None
            self.dragging = False

    def pace(self, dt, busy):
        """dt is how long the last picture took to appear.  Three slow seconds in a row make
        the picture softer; the game remembers that for next time."""
        pygame.set_tv(self.tv)          # the page lays it over the game, which costs next to nothing
        self.slow = [*self.slow, dt / (.034 if busy else .067)][-60:]
        if self.scene == "splash":      # it's short: end_splash settles this
            return
        late = sorted(self.slow)[len(self.slow) // 2]
        if len(self.slow) >= (24 if late > 3 else 60) and late > 1.75 and self.level + 1 < len(self.LEVELS):
            if self.visual_now() and self.VISUAL_RATE < .2 and self.scene in ("game", "visuals"):
                self.VISUAL_RATE *= 1.7         # the moving picture gives way first
                self.slow = []
                return
            self.level = min(self.level + (2 if late > 3 else 1), len(self.LEVELS) - 1)
            self.remember(detail=self.level)
            self.fitted = None
        elif len(self.slow) == 60 and self.settings.get("detail", 0) != self.level:
            self.remember(detail=self.level)

    def new_picture(self):
        if hasattr(pygame, "window_shape"):
            size = main.W + 2 * self.ox, main.H + 2 * self.oy
            self.full = self.window = pygame.display.set_mode(size)     # drawn straight on the screen
            pygame.set_stage(*size, self.ox, self.oy)
        else:
            self.full = pygame.Surface((main.W + 2 * self.ox, main.H + 2 * self.oy), 0, 32)
        self.screen = self.full.subsurface((self.ox, self.oy, main.W, main.H))
        self.layer = self.layer_key = None
        if self.upscaler:
            self.upscaler.resize(self.full.get_size())

    def turn_choice(self):
        way = self.settings.get("turn")
        return way if way in self.TURNS else "auto"

    def change_turn(self, step):
        ways = list(self.TURNS)
        self.remember(turn=ways[(ways.index(self.turn_choice()) + step) % len(ways)])
        if hasattr(pygame, "set_turn"):
            pygame.set_turn(self.turn_choice())

    def screen_rows(self):
        return [("SCREEN", *self.TURNS[self.turn_choice()], self.change_turn)]

    def note_at(self):
        return -5

    # ------------------------------------------------------------ your hand
    def hand_layout(self):
        p = self.game.players[0]
        full = [t for t in p.hand if t != p.drawn] + ([p.drawn] if p.drawn is not None else [])
        x = 10 if p.melds else 38
        out = []
        for t in full:
            gap = 14 if t == p.drawn else 0
            out.append((t, pygame.Rect(x + gap, 473, HAND, 112)))
            x += HAND + 1
        return out

    def draw_hand(self):
        s, g, p = self.screen, self.game, self.game.players[0]
        turn = self.my_go() and self.req.type == "turn"
        legal = self.req.options.get("discard", []) if turn else []
        if turn and self.riichi_mode:
            legal = self.req.options["riichi"]
        tip = self.advice[0] if self.coach and self.advice and turn else None
        for t, r in sorted(self.hand_layout(), key=lambda q: -abs(q[1].centerx - 640)):
            pos = r.move(0, -22 if t == self.picked and t in legal else 0)
            self.stand(t, HAND, pos, glow=kind(t) in g.dora)
            if turn and t not in legal:
                dim = pygame.Surface(r.size, pygame.SRCALPHA)
                pygame.draw.rect(dim, (16, 44, 40, 150), dim.get_rect(), border_radius=10)
                s.blit(dim, pos)
            if tip and tip[0] in ("discard", "riichi") and tip[1] == t:
                y = pos.y - (20 if self.solid else 6) + int(4 * math.sin(int(self.now * 12) / 2))
                pygame.draw.polygon(s, INK, [(r.centerx - 19, y - 20), (r.centerx + 19, y - 20), (r.centerx, y + 7)])
                pygame.draw.polygon(s, CYAN, [(r.centerx - 13, y - 17), (r.centerx + 13, y - 17), (r.centerx, y + 2)])
        x = 1274
        mw = 52 if len(p.melds) < 4 else 48
        for m in p.melds:
            for tile, side in reversed(self.meld_layout(m, 0)):
                im = self.art.tile(tile, mw, 90 if side else 0, tile is not None and kind(tile) in g.dora)
                x -= im.get_width()
                self.stand(tile, mw, (x, 584 - im.get_height()), 90 if side else 0, tile is not None and kind(tile) in g.dora)
                x -= 1
            x -= 7
        if self.req.type in ("turn", "call") and not self.shows:
            w = p.waits()
            if w and not (turn and p.drawn is None):
                seen = g.visible_to(0)
                bad = p.furiten(w)
                self.put("FURITEN" if bad else "WAITING", (12, 320), 17, color=PINK if bad else GOLD, outline=2)
                x = 10
                for k in w[:7]:
                    s.blit(self.art.tile(k * 4 + 1, 36), (x, 342))
                    self.put(f"x{4 - seen[k]}", (x + 18, 400), 16, "center", outline=2)
                    x += 39
            if self.coach and self.advice and self.my_go():
                self.put(self.advice[1], (12, 417), 20, "midleft", color=CYAN, outline=3)

    def draw_choices(self):
        o = self.req.options
        items = []
        send = lambda a: (lambda: self.answer(a))
        if self.req.type == "turn":
            if o["tsumo"]:
                items.append(("TSUMO", "ツモ", send(("tsumo",)), RED, ()))
            if o["riichi"]:
                items.append(("CANCEL" if self.riichi_mode else "RIICHI", "リーチ", self.toggle_riichi, "#e0642c", ()))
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
        x = 1270
        for label, kana, act, col, tiles in reversed(items):
            w = 128 + 40 * len(tiles) + (30 if len(label) > 4 else 0)
            self.button((x - w, 382, w, 70), label, act, col, 26, tiles, kana)
            x -= w + 10

    # ---------------------------------------------------------- the anime bits
    def draw_game(self):
        subtitle, self.subtitle = self.subtitle, None
        super().draw_game()             # everything but the subtitle
        self.subtitle = subtitle
        if subtitle and subtitle[1] > self.now and (self.req.type in ("turn", "call") or self.shows) and not (
                self.shows and self.shows[0]["type"] == "card"):
            y = 556 if self.shows else 340
            self.put(subtitle[0], (640, y), 32, "center", color="#ffee55", outline=4, edge="#101010", slant=.15)

    def draw_bubble(self, seat, text):
        x, y = rotate(0, 240 if seat % 2 else 120, seat)
        x, y = CX + x, CY + y
        r = random.Random(int(self.now * 12) // 2 + seat)
        pts = []
        for i in range(28):
            a = i * math.tau / 28
            d = (92 if i % 2 else 62) + r.randrange(10)
            pts.append((x + d * 1.25 * math.cos(a), y + d * .8 * math.sin(a)))
        pygame.draw.polygon(self.screen, CREAM, pts)
        pygame.draw.polygon(self.screen, INK, pts, 5)
        self.put(KANA[text], (x, y - 12), 44, "center", big=True, color=RED, outline=2, edge=INK, slant=.15)
        self.put(text.upper() + "!", (x, y + 32), 22, "center", big=True, color=INK)

    def cut_places(self):
        return 90, (640, 420), (940, 480)

    def draw_episode(self, show, t):
        s, g = self.screen, self.game
        slide = max(0, 1 - t / .25) ** 2
        self.episode_card(780, 640, 12, 1100)
        self.full.blit(self.art.portrait(CAST[g.dealer], "fierce", 620),
                       (self.ox + 715 + int(500 * slide) + self.ox // 2, 20 + 2 * self.oy))
        self.episode_words(780, 640)
        self.put(f"第{self.episode}話", (60, 50), 76, big=True, color=CREAM, outline=4, edge=RED)
        self.put(f"EPISODE {self.episode}", (66, 164), 30, big=True, color=GOLD)
        y = 230
        for line in self.wrap(f"“{show['title']}”", 42, 560):
            self.put(line, (66, y), 42, big=True, slant=.12)
            y += 62
        self.put(g.round_name + (f"  Honba {g.honba}" if g.honba else ""), (66, 450), 32, color=PINK)
        self.put(f"{'You deal' if g.dealer == 0 else NAMES[g.dealer] + ' deals'} this hand", (66, 496), 26)

    # -------------------------------------------------------------- results
    def draw_result(self):
        s, res = self.screen, self.req.result
        self.shade((10, 30, 30, 175))
        if res["type"] != "win":
            slab(s, (230, 60, 820, 470), "#1d4a40", GOLD, 40)
            head = "Hand aborted" if res["type"] == "abort" else "The wall runs out"
            self.put(head, (640, 114), 46, "center", big=True, color=GOLD, outline=4, slant=.15)
            if res["type"] == "abort":
                sub = res["reason"]
            elif res["nagashi"]:
                sub = "Nagashi mangan: " + ", ".join(NAMES[i] for i in res["nagashi"])
            else:
                ready = [NAMES[i] for i in range(4) if res["tenpai"][i]]
                sub = "Ready hands: " + (", ".join(ready) or "nobody")
            self.put(sub, (640, 172), 26, "center")
            self.draw_changes(res["change"], 330, 208, 620, 46)
            self.button((470, 416, 340, 88), "NEXT", self.next_page, RED, 34)
            return
        w = res["wins"][self.win_page]
        seat, sc = w["seat"], w["score"]
        slab(s, (16, 10, 1248, 572), "#173d36", GOLD, 30)
        face = pygame.Surface((330, 566), pygame.SRCALPHA)
        face.fill(COLORS[seat])
        for i in range(12):
            a = i * math.tau / 12 + int(self.now * 6) / 40
            pygame.draw.polygon(face, pygame.Color(COLORS[seat]).lerp("white", .25), [
                (165, 330), (165 + 500 * math.cos(a), 330 + 500 * math.sin(a)),
                (165 + 500 * math.cos(a + .2), 330 + 500 * math.sin(a + .2))])
        face.blit(self.art.portrait(CAST[seat], "happy", 400), (0, 170))
        pygame.draw.polygon(face, (0, 0, 0, 0), [(0, 0), (30, 0), (0, 566)])
        pygame.draw.polygon(face, (0, 0, 0, 0), [(330, 0), (330, 566), (300, 566)])
        s.blit(face, (18, 13))
        self.put(KANA["Tsumo" if sc.tsumo else "Ron"] + "!", (190, 68), 70, "center", big=True,
                 color=GOLD, outline=6, edge=RED, slant=.2)
        self.put(NAMES[seat] + (" win!" if seat == 0 else " wins!"), (190, 136), 32, "center", big=True, outline=4)
        self.put("Self-drawn" if sc.tsumo else f"from {NAMES[w['source']]}", (190, 172), 22, "center", outline=3)
        dora = self.game.dora + [R.next_dora(kind(t)) for t in w["ura"]]
        tw = 50 if not w["melds"] else 44
        x = 366
        for t in sorted(w["hand"]):
            self.stand(t, tw, (x, 26), glow=kind(t) in dora)
            x += tw + 1
        x += 10
        self.stand(w["tile"], tw, (x, 26), glow=kind(w["tile"]) in dora)
        pygame.draw.rect(s, PINK, (x - 3, 23, tw + 6, tw * 4 // 3 + 6), 4, border_radius=7)
        x += tw + 16
        n = sum(4 if m.is_kan else 3 for m in w["melds"])
        mw = min(44, int((1236 - x) / max(1, n * 1.12 + len(w["melds"]) * .2)))
        for m in w["melds"]:
            for tile, side in self.meld_layout(m, seat):
                im = self.art.tile(tile, mw, 90 if side else 0)
                s.blit(im, (x, 80 - im.get_height()))
                x += im.get_width() + 1
            x += 6
        self.put("Dora", (366, 102), 18, "topleft", color=GOLD)
        for i, t in enumerate(self.game.indicators):
            s.blit(self.art.tile(t, 28), (424 + i * 30, 96))
        if w["ura"]:
            self.put("Ura dora", (640, 102), 18, color=GOLD)
            for i, t in enumerate(w["ura"]):
                s.blit(self.art.tile(t, 28), (740 + i * 30, 96))
        cols = 2 if len(sc.yaku) > 5 else 1     # long lists go side by side
        width = 860 // cols
        for i, (name, han) in enumerate(sc.yaku[:10]):
            x, y = 360 + (i // 5) * (width + 6), 142 + (i % 5) * 40
            pygame.draw.rect(s, "#245447", (x, y, width - 6, 37), border_radius=6)
            self.put(name, (x + 10, y + 18), 22, "midleft")
            if cols == 1:
                self.put(english(name), (x + 330, y + 18), 20, "midleft", color="#cfe6bf")
            self.put("Yakuman" if sc.yakuman else f"{han} han", (x + width - 16, y + 18), 21, "midright", color=GOLD)
        self.put("" if sc.yakuman else f"{sc.han} han, {sc.fu} fu", (362, 372), 26, "midleft")
        if sc.limit:
            self.put(sc.limit.upper() + "!", (716, 372), 36 if len(sc.limit) < 11 else 23, "center", big=True, color=PINK, outline=4, edge=CREAM, slant=.2)
        self.put(f"{sc.total:,} points", (1210, 372), 38, "midright", big=True, color=GOLD, outline=3)
        self.draw_changes(res["change"], 362, 404, 540, 42)
        more = self.win_page + 1 < len(res["wins"])
        self.button((950, 450, 260, 100), "NEXT WIN" if more else "NEXT", self.next_page, RED, 34)

    def draw_final(self):
        s, g = self.screen, self.game
        self.backdrop()
        order = g.ranking()
        for place in (3, 2, 1, 0):
            size = (430, 330, 330, 290)[place]
            x = (-20, 235, 830, 1025)[place]
            self.stand_out(self.art.portrait(CAST[order[place]], "happy" if place == 0 else "neutral", size), x, H - size)
        self.put("YOU WIN!" if order[0] == 0 else f"{NAMES[order[0]]} wins!".upper(), (640, 62), 76, "center",
                 big=True, color=GOLD, outline=7, slant=.2, shadow=PINK)
        slab(s, (360, 124, 560, 240), (16, 44, 40, 235), GOLD, 24)
        for place, seat in enumerate(order):
            y, c = 138 + place * 54, GOLD if place == 0 else CREAM
            self.put(("1st", "2nd", "3rd", "4th")[place], (404, y), 31, color=c)
            self.put(NAMES[seat], (500, y), 31, color=c)
            self.put(f"{g.players[seat].score:,}", (872, y), 31, "topright", color=c)
        self.button((480, 484, 210, 92), "AGAIN", lambda: self.new_game(g.rounds), RED, 32)
        self.button((705, 484, 210, 92), "TITLE", lambda: self.goto("title"), "#5b4030", 32)

    # ----------------------------------------------------------------- help
    RULES = [
        [("Goal", ["Finish 14 tiles: four groups of three and one pair.",
                   "A group is a run (3-4-5 in one suit) or three the same."]),
         ("You need a yaku", ["A finished hand must also have a scoring pattern, a yaku.",
                              "Easiest: Riichi, Tanyao (only 2 to 8), Yakuhai (three dragons)."]),
         ("Your turn", ["Tap a tile to lift it. Tap it again to discard it.",
                        "TSUMO wins on your own draw, RON on someone's discard."])],
        [("Riichi", ["One tile from winning, with no calls? Tap RIICHI, then a tile.",
                     "It costs 1,000 points, locks your hand and is worth extra."]),
         ("Calls", ["PON makes a triplet from a discard. CHI makes a run, only from",
                    "the player on your left. KAN is four of a kind.",
                    "Calling means no riichi, and some yaku disappear."]),
         ("Dora", ["Gold tiles and red fives add 1 han each, but are not a yaku."]),
         ("Furiten", ["If you already discarded a tile you're waiting for: no RON,",
                      "only TSUMO."])],
    ]

    def draw_help(self):
        s = self.screen
        self.backdrop()
        slab(s, (10, 8, 1260, 576), (16, 44, 40, 242), PINK, 24)
        items = list(YAKU.items())
        pages = [0, 10] + [1 + i for i in range((len(items) + 9) // 10)]
        at = pages.index(self.page) if self.page in pages else 0
        if self.page in (0, 10):
            self.put("HOW TO PLAY", (60, 24), 38, big=True, color=GOLD, slant=.15)
            y = 92
            for head, body in self.RULES[self.page // 10]:
                self.put(head, (56, y), 25, color=PINK)
                for line in body:
                    self.put(line, (300, y), 25)
                    y += 38
                y += 18
            if self.page == 0:
                self.put("Finished hand", (56, 400), 25, color=CYAN)
                x = 300
                for t in (4, 8, 12, 52, 56, 60, 72, 76, 80, 125, 126, 127, 45, 46):
                    s.blit(self.art.tile(t, 56), (x, 384))
                    x += 57 + (14 if t in (12, 60, 80, 127) else 0)
        else:
            self.put("YAKU", (60, 20), 34, big=True, color=GOLD, slant=.15)
            self.put("han: closed / open    - closed only    Y yakuman", (1220, 34), 20, "topright", color="#cfe6bf")
            for i, (name, (eng, c, o, how)) in enumerate(items[(self.page - 1) * 10:self.page * 10]):
                y = 78 + i * 40
                self.put(name, (44, y), 23, color=GOLD if c != "Y" else PINK)
                self.put(f"{c} / {o}", (330, y), 23, "topright", color=CYAN)
                self.put(eng, (360, y + 1), 22)
                self.put(how, (680, y + 2), 20, color="#cfe6bf")
        go = lambda n: (lambda: setattr(self, "page", n))
        if at > 0:
            self.button((560, 496, 200, 76), "PREV", go(pages[at - 1]), "#7d3fa0", 28)
        if at + 1 < len(pages):
            self.button((780, 496, 200, 76), "MORE", go(pages[at + 1]), "#7d3fa0", 28)
        self.button((1000, 496, 220, 76), "BACK", lambda: self.goto(self.back_to), RED, 28)

    # ---------------------------------------------------------- controllers
    lift = 0

    def show_pointer(self, on):
        pass

    def open_menu(self):
        self.goto("pause")

    def press_focus(self):
        spot = self.focus()
        for t, r in self.hand_layout() if self.scene == "game" and self.my_go() else ():
            if spot == r:
                self.picked = t         # one press is enough with a controller
        super().press_focus()

    def turn_help(self, way):
        pages = [0, 10] + [1 + i for i in range((len(YAKU) + 9) // 10)]
        self.page = pages[max(0, min(len(pages) - 1, pages.index(self.page) + way))]

    def pad_back(self):
        if self.scene == "pause":
            self.goto("game")
        else:
            super().pad_back()

    # ---------------------------------------------------------------- input
    def mouse_down(self, pos):
        if self.scene == "game" and not self.shows and self.my_go() and self.req.type == "turn":
            hit = next((t for t, r in self.hand_layout() if r.inflate(1, 40).collidepoint(pos)), None)
            legal = self.req.options["riichi" if self.riichi_mode else "discard"]
            if hit is not None and not any(r.collidepoint(pos) for r, _ in self.buttons):
                if hit in legal and hit != self.picked:
                    self.picked = hit
                    self.sounds.play("blip")
                elif hit in legal:
                    self.answer(("riichi" if self.riichi_mode else "discard", hit))
                return
        super().mouse_down(pos)

    def back(self):
        """The phone's back button.  Returns False when the app should close."""
        if self.scene in ("splash", "cover", "title"):
            return False
        self.goto({"game": "pause", "pause": "game", "gallery": "title", "sound": "settings", "music": "settings", "people": "wardrobe", "online": "title",
                   "lobby": "title", "join": "online"}.get(self.scene, self.back_to))
        return True


class UprightPhone(Upright, PhoneApp):
    """The same phone, held the other way up."""


if __name__ == "__main__":
    PhoneApp().run()
