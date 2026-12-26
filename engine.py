"""Plays a game of riichi mahjong.

Game.run() is a generator.  Whenever somebody has to choose, it yields a
Request; whoever is driving (the window, the AI, a test) sends back an action:

    ("discard", tile)   ("riichi", tile)   ("tsumo",)   ("kyuushu",)
    ("ankan", type)     ("kakan", tile)
    ("ron",)  ("pon", [a, b])  ("chi", [a, b])  ("minkan",)  ("pass",)
"""
import random
from dataclasses import dataclass, field

import rules as R
from rules import Meld, Win, kind


@dataclass
class Request:
    type: str                       # turn, call, hand_over, game_over
    seat: int = -1
    options: dict = field(default_factory=dict)
    result: dict = None


@dataclass
class RiverTile:
    tile: int
    riichi: bool = False
    drawn: bool = False             # discarded straight after drawing it
    called: bool = False


class Player:
    def __init__(self, name, score=25000):
        self.name = name
        self.score = score
        self.new_hand()

    def new_hand(self):
        self.hand = []
        self.drawn = None
        self.melds = []
        self.river = []
        self.discarded = set()      # tile types, for furiten
        self.riichi = False
        self.double_riichi = False
        self.ippatsu = False
        self.temp_furiten = False   # passed on a win: lasts until next discard
        self.riichi_furiten = False  # passed on a win after riichi: permanent
        self.safe = set()           # types that passed since this player's riichi

    @property
    def closed(self):
        return not any(m.is_open for m in self.melds)

    def counts(self):
        return R.to_counts(self.hand)

    def waits(self):
        """Waits, ignoring the 14th tile if it has just been drawn."""
        hand = [t for t in self.hand if t != self.drawn]
        if len(hand) % 3 != 1:
            return []
        return R.waits(R.to_counts(hand), len(self.melds))

    def furiten(self, waits=None):
        waits = self.waits() if waits is None else waits
        return bool(waits) and (self.temp_furiten or self.riichi_furiten
                                or bool(self.discarded & set(waits)))


class Game:
    def __init__(self, names, rounds=1, seed=None, human=None):
        self.rng = random.Random(seed)
        self.players = [Player(n) for n in names]
        self.rounds = rounds            # 1 = East only, 2 = East and South
        self.human = human              # asked last, so nobody waits for nothing
        self.round = 0                  # 0-3 East 1-4, 4-7 South 1-4 ...
        self.honba = 0
        self.sticks = 0
        self.first_dealer = self.rng.randrange(4)
        self.log = []
        self.events = []                # things to show, e.g. (seat, "Pon")
        self.turn = 0
        self.live = []
        self.indicators = []
        self.last_discard = None
        self.over = False

    # ---------------------------------------------------------------- info
    @property
    def dealer(self):
        return (self.first_dealer + self.round) % 4

    @property
    def round_wind(self):
        return R.EAST + min(3, self.round // 4)

    def seat_wind(self, seat):
        return R.EAST + (seat - self.dealer) % 4

    @property
    def round_name(self):
        return f"{R.WIND_NAMES[self.round_wind - 27]} {self.round % 4 + 1}"

    @property
    def dora(self):
        return [R.next_dora(kind(t)) for t in self.indicators]

    def ranking(self):
        """Seats, best first.  Ties go to whoever started nearer East."""
        return sorted(range(4), key=lambda s: (-self.players[s].score,
                                               (s - self.first_dealer) % 4))

    def visible_to(self, seat):
        """How many of each tile type this player can see."""
        c = self.players[seat].counts()
        for t in self.indicators:
            c[kind(t)] += 1
        for p in self.players:
            for r in p.river:
                if not r.called:
                    c[kind(r.tile)] += 1
            for m in p.melds:
                for t in m.tiles:
                    c[kind(t)] += 1
        return c

    def say(self, seat, text):
        self.events.append((seat, text))
        self.log.append(f"{self.players[seat].name}: {text}")

    # ---------------------------------------------------------------- game
    def run(self):
        while True:
            result = yield from self.play_hand()
            yield Request("hand_over", result=result)
            if self.advance(result):
                break
        self.over = True
        self.players[self.ranking()[0]].score += self.sticks * 1000
        self.sticks = 0
        yield Request("game_over")

    def advance(self, result):
        """Move on to the next hand.  Returns True when the game is finished."""
        scores = [p.score for p in self.players]
        if min(scores) < 0:
            return True
        last = self.rounds * 4 - 1
        enough = max(scores) >= 30000
        if result["renchan"]:
            # the leading dealer stops the game in the last round
            if self.round >= last and enough and self.ranking()[0] == self.dealer \
                    and result["type"] != "abort":
                return True
            self.honba += 1
        else:
            if self.round >= last and enough:
                return True
            self.round += 1
            self.honba = self.honba + 1 if result["type"] != "win" else 0
            if self.round >= (self.rounds + 1) * 4:
                return True
        return False

    # ---------------------------------------------------------------- hand
    def deal(self):
        wall = list(range(136))
        self.rng.shuffle(wall)
        dead, self.live = wall[:14], wall[14:]
        self.kan_tiles = dead[:4]
        self.dora_stack, self.ura_stack = dead[4:9], dead[9:14]
        self.indicators = [self.dora_stack[0]]
        self.pending_dora = 0
        self.kans = []                  # who made each kan
        self.no_calls = True
        self.last_discard = None
        for p in self.players:
            p.new_hand()
            p.hand = sorted(self.live.pop() for _ in range(13))
        self.log.append(f"--- {self.round_name}, honba {self.honba} ---")

    def reveal_dora(self):
        while self.pending_dora:
            self.pending_dora -= 1
            self.indicators.append(self.dora_stack[len(self.indicators)])

    def play_hand(self):
        self.deal()
        self.turn = self.dealer
        source = "wall"                 # wall, kan or call
        banned = set()
        while True:
            seat, p = self.turn, self.players[self.turn]
            if source == "wall":
                if not self.live:
                    return self.exhaustive_draw()
                p.drawn = self.live.pop()
                p.hand.append(p.drawn)
            elif source == "kan":
                p.drawn = self.kan_tiles.pop()
                p.hand.append(p.drawn)
                self.live.pop(0)        # keeps the dead wall at 14 tiles
            options = self.turn_options(seat, source, banned)
            action = yield Request("turn", seat, options)

            if action[0] == "tsumo":
                self.say(seat, "Tsumo")
                return self.win([seat], p.drawn, None, source == "kan")
            if action[0] == "kyuushu":
                self.say(seat, "Nine terminals")
                return self.abort("Nine different terminals and honors")

            if action[0] in ("ankan", "kakan"):
                self.say(seat, "Kan")
                p.drawn = None
                if action[0] == "ankan":
                    tiles = [t for t in p.hand if kind(t) == action[1]]
                    p.hand = sorted(t for t in p.hand if kind(t) != action[1])
                    p.melds.append(Meld("ankan", tiles))
                else:
                    tile = action[1]
                    m = next(m for m in p.melds if m.type == "pon" and m.kind == kind(tile))
                    p.hand.remove(tile)
                    p.hand.sort()
                    # others may win on the added tile
                    ronners = []
                    for s in self.others(seat):
                        if self.can_ron(s, tile, robbing=True):
                            a = yield Request("call", s, dict(
                                ron=True, pon=[], chi=[], minkan=False, tile=tile, source=seat))
                            if a[0] == "ron":
                                ronners.append(s)
                    if ronners:
                        for s in ronners:
                            self.say(s, "Ron")
                        return self.win(ronners, tile, seat, False, robbing=True)
                    self.passed_win(seat, tile)
                    m.type = "kakan"
                    m.tiles.append(tile)
                self.after_call()
                self.reveal_dora()
                self.kans.append(seat)
                self.pending_dora = 1
                if action[0] == "ankan":
                    self.reveal_dora()
                source, banned = "kan", set()
                continue

            # ---- a discard, perhaps with riichi
            tile, riichi = action[1], action[0] == "riichi"
            if tile not in options["discard"] or (riichi and tile not in options["riichi"]):
                raise ValueError(f"illegal discard {tile}")
            if riichi:
                self.say(seat, "Riichi")
                p.riichi = True
                p.double_riichi = self.no_calls and not p.river
            p.river.append(RiverTile(tile, riichi, tile == p.drawn))
            p.discarded.add(kind(tile))
            p.hand.remove(tile)
            p.hand.sort()
            p.drawn = None
            p.ippatsu = False
            p.temp_furiten = False
            self.last_discard = seat
            self.reveal_dora()

            # ---- does anybody want it?
            order = [s for s in self.others(seat) if s != self.human]
            if self.human is not None and self.human != seat:
                order.append(self.human)
            answers = {}
            for s in order:
                opts = self.call_options(s, seat, tile)
                taken = {a[0] for a in answers.values()}
                if "ron" in taken:
                    opts["pon"], opts["chi"], opts["minkan"] = [], [], False
                if taken & {"pon", "minkan"}:
                    opts["chi"] = []
                if opts["ron"] or opts["pon"] or opts["chi"] or opts["minkan"]:
                    a = yield Request("call", s, opts)
                    if a[0] != "pass":
                        answers[s] = a
            ronners = [s for s in self.others(seat) if answers.get(s, [0])[0] == "ron"]
            if ronners:
                for s in ronners:
                    self.say(s, "Ron")
                return self.win(ronners, tile, seat, False)
            self.passed_win(seat, tile)
            if riichi:
                p.score -= 1000
                self.sticks += 1
                p.ippatsu = True
            for q in self.players:
                if q.riichi:
                    q.safe.add(kind(tile))
            reason = self.abort_reason()
            if reason:
                return self.abort(reason)

            for a_type in ("minkan", "pon", "chi"):
                caller = next((s for s in answers if answers[s][0] == a_type), None)
                if caller is not None:
                    break
            if caller is None:
                self.turn, source, banned = (seat + 1) % 4, "wall", set()
                continue
            a, q = answers[caller], self.players[caller]
            p.river[-1].called = True
            self.after_call()
            if a[0] == "minkan":
                own = [t for t in q.hand if kind(t) == kind(tile)]
                self.kans.append(caller)
                self.pending_dora = 1
                source, banned = "kan", set()
            else:
                own = list(a[1])
                source, banned = "call", self.swap_ban(a[0], own, tile)
            for t in own:
                q.hand.remove(t)
            q.melds.append(Meld(a[0], sorted(own + [tile]), tile, seat))
            self.say(caller, {"minkan": "Kan", "pon": "Pon", "chi": "Chi"}[a[0]])
            self.turn = caller

    def others(self, seat):
        return [(seat + i) % 4 for i in (1, 2, 3)]

    def after_call(self):
        self.no_calls = False
        for p in self.players:
            p.ippatsu = False

    def passed_win(self, seat, tile):
        """Anyone waiting on a tile that went by is now furiten."""
        for s in self.others(seat):
            q = self.players[s]
            if kind(tile) in q.waits():
                q.temp_furiten = True
                if q.riichi:
                    q.riichi_furiten = True

    # ------------------------------------------------------------- options
    def turn_options(self, seat, source, banned):
        p = self.players[seat]
        o = dict(tsumo=False, riichi=[], ankan=[], kakan=[], kyuushu=False,
                 discard=list(p.hand))
        counts = p.counts()
        if source == "call":
            o["discard"] = [t for t in p.hand if kind(t) not in banned]
            return o
        n = len(p.melds)
        if R.shanten(counts, n) == -1:
            o["tsumo"] = self.score_win(seat, p.drawn, None, source == "kan") is not None
        can_kan = self.live and len(self.kans) < 4
        if can_kan:
            for k in range(34):
                if counts[k] == 4 and (not p.riichi or self.kan_keeps_waits(p, k)):
                    o["ankan"].append(k)
        if p.riichi:
            o["discard"] = [p.drawn]
            return o
        if can_kan:
            pons = {m.kind for m in p.melds if m.type == "pon"}
            o["kakan"] = [t for t in p.hand if kind(t) in pons]
        if p.closed and p.score >= 1000 and len(self.live) >= 4 and R.shanten(counts, n) <= 0:
            for t in p.hand:
                counts[kind(t)] -= 1
                if R.waits(counts, n):
                    o["riichi"].append(t)
                counts[kind(t)] += 1
        if self.no_calls and not p.river:
            o["kyuushu"] = sum(counts[k] > 0 for k in R.ORPHANS) >= 9
        return o

    def kan_keeps_waits(self, p, k):
        """After riichi a kan needs the drawn tile and must not change the wait."""
        if kind(p.drawn) != k:
            return False
        before = p.waits()
        rest = [t for t in p.hand if kind(t) != k]
        return R.waits(R.to_counts(rest), len(p.melds) + 1) == before

    def swap_ban(self, call, own, tile):
        """You may not call a tile and then discard an equivalent one."""
        k = kind(tile)
        banned = {k}
        if call == "chi":
            a, b = sorted(map(kind, own))
            if b == a + 1:
                if k < a and b % 9 < 8:
                    banned.add(b + 1)
                elif k > b and a % 9 > 0:
                    banned.add(a - 1)
        return banned

    def call_options(self, seat, source, tile):
        p, k = self.players[seat], kind(tile)
        o = dict(ron=self.can_ron(seat, tile), pon=[], chi=[], minkan=False,
                 tile=tile, source=source)
        if p.riichi or not self.live:
            return o
        same = [t for t in p.hand if kind(t) == k]
        if len(same) >= 2:
            o["pon"] = self.distinct([[a, b] for i, a in enumerate(same) for b in same[i + 1:]])
        if len(same) == 3 and len(self.kans) < 4:
            o["minkan"] = True
        if k < 27 and seat == (source + 1) % 4:
            pairs = []
            for x, y in ((k - 2, k - 1), (k - 1, k + 1), (k + 1, k + 2)):
                if x // 9 == y // 9 == k // 9 and x >= 0:
                    pairs += [[a, b] for a in p.hand if kind(a) == x
                              for b in p.hand if kind(b) == y]
            o["chi"] = self.distinct(pairs)
        for c in ("pon", "chi"):        # there must be something legal to discard
            o[c] = [own for own in o[c] if any(
                t not in own and kind(t) not in self.swap_ban(c, own, tile) for t in p.hand)]
        return o

    @staticmethod
    def distinct(pairs):
        """Keep one of each choice that differs in type or in red fives."""
        seen = {}
        for own in pairs:
            seen.setdefault(tuple(sorted((kind(t), t in R.RED_FIVES) for t in own)), own)
        return list(seen.values())

    def can_ron(self, seat, tile, robbing=False):
        p = self.players[seat]
        w = p.waits()
        if kind(tile) not in w or p.furiten(w):
            return False
        return self.score_win(seat, tile, 0, False, robbing) is not None

    # -------------------------------------------------------------- ending
    def score_win(self, seat, tile, source, after_kan, robbing=False, ura=()):
        p = self.players[seat]
        tsumo = source is None
        return R.score_hand(
            p.hand if tsumo else p.hand + [tile], p.melds, tile,
            Win(tsumo=tsumo, seat_wind=self.seat_wind(seat), round_wind=self.round_wind,
                riichi=p.riichi, double_riichi=p.double_riichi, ippatsu=p.ippatsu,
                last_tile=not self.live and not robbing, after_kan=after_kan,
                robbing_kan=robbing, first_turn=tsumo and self.no_calls and not p.river,
                dora=self.dora, ura=list(ura)))

    def win(self, winners, tile, source, after_kan, robbing=False):
        change = [0] * 4
        wins = []
        for i, seat in enumerate(winners):
            p = self.players[seat]
            ura_ind = self.ura_stack[:len(self.indicators)] if p.riichi else []
            s = self.score_win(seat, tile, source, after_kan, robbing,
                               [R.next_dora(kind(t)) for t in ura_ind])
            honba = self.honba if i == 0 else 0
            if source is None:
                d, o = s.tsumo_points
                for q in self.others(seat):
                    pay = (d if q == self.dealer else o) + honba * 100
                    change[q] -= pay
                    change[seat] += pay
            else:
                pay = s.ron_points + honba * 300
                change[source] -= pay
                change[seat] += pay
            if i == 0:
                change[seat] += self.sticks * 1000
                self.sticks = 0
            hand = [t for t in p.hand if t != tile]
            wins.append(dict(seat=seat, score=s, hand=hand, tile=tile, melds=p.melds,
                             ura=ura_ind, source=source))
        self.pay(change)
        return dict(type="win", wins=wins, change=change, renchan=self.dealer in winners)

    def pay(self, change):
        for p, c in zip(self.players, change):
            p.score += c

    def abort_reason(self):
        ps = self.players
        if self.no_calls and all(len(p.river) == 1 for p in ps):
            ks = {kind(p.river[0].tile) for p in ps}
            if len(ks) == 1 and R.EAST <= min(ks) <= R.NORTH:
                return "Four identical winds"
        if all(p.riichi for p in ps):
            return "Four riichi"
        if len(self.kans) == 4 and len(set(self.kans)) > 1:
            return "Four kans"
        return None

    def abort(self, reason):
        self.log.append(f"Draw: {reason}")
        return dict(type="abort", reason=reason, change=[0] * 4, renchan=True)

    def exhaustive_draw(self):
        ps = self.players
        tenpai = [bool(p.waits()) for p in ps]
        change = [0] * 4
        nagashi = [s for s, p in enumerate(ps)
                   if all(kind(r.tile) in R.ORPHANS and not r.called for r in p.river)]
        for seat in nagashi:
            for q in self.others(seat):
                pay = 4000 if self.dealer in (seat, q) else 2000
                change[q] -= pay
                change[seat] += pay
        n = sum(tenpai)
        if not nagashi and 0 < n < 4:
            for s in range(4):
                change[s] = 3000 // n if tenpai[s] else -3000 // (4 - n)
        self.pay(change)
        self.log.append("The wall ran out")
        return dict(type="draw", tenpai=tenpai, nagashi=nagashi, change=change,
                    renchan=tenpai[self.dealer])
