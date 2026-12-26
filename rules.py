"""Riichi mahjong rules: tiles, hand analysis and scoring.  No graphics in here.

Tiles are numbered 0-135 (four copies of each of the 34 types).
    tile type = tile // 4
    0-8 = 1-9 man, 9-17 = 1-9 pin, 18-26 = 1-9 sou
    27-30 = East South West North, 31-33 = white, green, red dragon
"""
from dataclasses import dataclass, field
from functools import lru_cache

EAST, SOUTH, WEST, NORTH, HAKU, HATSU, CHUN = range(27, 34)
RED_FIVES = {16, 52, 88}
TERMINALS = {0, 8, 9, 17, 18, 26}
HONORS = set(range(27, 34))
ORPHANS = TERMINALS | HONORS
GREENS = {19, 20, 21, 23, 25, HATSU}
WIND_NAMES = ["East", "South", "West", "North"]


def kind(tile):
    return tile // 4


def tile_name(t):
    if t >= 27:
        return ["East", "South", "West", "North", "White", "Green", "Red"][t - 27]
    return f"{t % 9 + 1} {['man', 'pin', 'sou'][t // 9]}"


def to_counts(tiles):
    counts = [0] * 34
    for t in tiles:
        counts[t // 4] += 1
    return counts


def next_dora(indicator_kind):
    """The dora is the tile after the indicator, wrapping round."""
    k = indicator_kind
    if k < 27:
        return k // 9 * 9 + (k % 9 + 1) % 9
    if k < 31:
        return 27 + (k - 27 + 1) % 4
    return 31 + (k - 31 + 1) % 3


@dataclass
class Meld:
    type: str                 # chi, pon, minkan, kakan, ankan
    tiles: list
    called: int = -1          # the tile taken from another player
    source: int = -1          # who it came from

    @property
    def kind(self):
        return min(self.tiles) // 4

    @property
    def is_kan(self):
        return self.type in ("minkan", "kakan", "ankan")

    @property
    def is_open(self):
        return self.type != "ankan"


# ---------------------------------------------------------------- shanten ---
# Shanten = how many tiles away from being ready.  0 = tenpai, -1 = complete.

def _prune(blocks):
    """Drop results that another result beats in every way."""
    return frozenset(a for a in blocks if not any(
        b != a and b[0] >= a[0] and b[1] >= a[1] and b[2] >= a[2] for b in blocks))


@lru_cache(maxsize=None)
def _suit_blocks(c, honors=False):
    """All the best (sets, partial sets, pair) splits of one suit."""
    i = next((n for n, v in enumerate(c) if v), None)
    if i is None:
        return frozenset({(0, 0, 0)})
    out = set()

    def take(idxs, m, t, p):
        d = list(c)
        for x in idxs:
            d[x] -= 1
        for (mm, tt, pp) in _suit_blocks(tuple(d), honors):
            if pp + p <= 1:
                out.add((mm + m, tt + t, pp + p))

    take((i,), 0, 0, 0)
    if c[i] >= 3:
        take((i, i, i), 1, 0, 0)
    if c[i] >= 2:
        take((i, i), 0, 0, 1)
        take((i, i), 0, 1, 0)
    if not honors:
        a = i + 1 < 9 and c[i + 1]
        b = i + 2 < 9 and c[i + 2]
        if a and b:
            take((i, i + 1, i + 2), 1, 0, 0)
        if a:
            take((i, i + 1), 0, 1, 0)
        if b:
            take((i, i + 2), 0, 1, 0)
    return _prune(out)


@lru_cache(maxsize=200000)
def _merge(a, b):
    return _prune({(x[0] + y[0], x[1] + y[1], x[2] + y[2])
                   for x in a for y in b if x[2] + y[2] <= 1})


def shanten(counts, melds=0):
    c = counts
    blocks = _merge(_merge(_suit_blocks(tuple(c[0:9])), _suit_blocks(tuple(c[9:18]))),
                    _merge(_suit_blocks(tuple(c[18:27])), _suit_blocks(tuple(c[27:34]), True)))
    best = 8
    for m, t, p in blocks:
        m = min(4, m + melds)
        best = min(best, 8 - 2 * m - min(t, 4 - m) - p)
    if melds == 0:
        pairs = sum(v >= 2 for v in c)
        kinds = sum(v >= 1 for v in c)
        best = min(best, 6 - pairs + max(0, 7 - kinds))
        have = sum(c[k] > 0 for k in ORPHANS)
        pair = any(c[k] > 1 for k in ORPHANS)
        best = min(best, 13 - have - pair)
    return best


def waits(counts, melds=0):
    """Tile types that complete this 13-tile hand."""
    if shanten(counts, melds) != 0:
        return []
    out = []
    for k in range(34):
        if counts[k] < 4:
            counts[k] += 1
            if shanten(counts, melds) == -1:
                out.append(k)
            counts[k] -= 1
    return out


# ------------------------------------------------------------ hand splits ---

def _split_sets(c, i=0):
    """Every way to split the counts completely into triplets and runs."""
    while i < 34 and c[i] == 0:
        i += 1
    if i == 34:
        yield []
        return
    if c[i] >= 3:
        c[i] -= 3
        for rest in _split_sets(c, i):
            yield [("tri", i)] + rest
        c[i] += 3
    if i < 27 and i % 9 <= 6 and c[i + 1] and c[i + 2]:
        for x in range(3):
            c[i + x] -= 1
        for rest in _split_sets(c, i):
            yield [("run", i)] + rest
        for x in range(3):
            c[i + x] += 1


def split_hand(counts):
    for p in range(34):
        if counts[p] >= 2:
            counts[p] -= 2
            for sets in _split_sets(counts):
                yield p, sets
            counts[p] += 2


# ---------------------------------------------------------------- scoring ---

@dataclass
class Win:
    """Everything about how a hand was won that affects its score."""
    tsumo: bool = False
    seat_wind: int = EAST
    round_wind: int = EAST
    riichi: bool = False
    double_riichi: bool = False
    ippatsu: bool = False
    last_tile: bool = False
    after_kan: bool = False
    robbing_kan: bool = False
    first_turn: bool = False      # tenhou / chiihou
    dora: list = field(default_factory=list)    # dora tile types (not indicators)
    ura: list = field(default_factory=list)


@dataclass
class Score:
    yaku: list                    # [(name, han)]
    han: int
    fu: int
    yakuman: int
    base: int
    dealer: bool
    tsumo: bool

    @property
    def limit(self):
        if self.yakuman:
            return "Yakuman" if self.yakuman == 1 else f"{self.yakuman}x Yakuman"
        return {2000: "Mangan", 3000: "Haneman", 4000: "Baiman",
                6000: "Sanbaiman", 8000: "Counted yakuman"}.get(self.base, "")

    @property
    def ron_points(self):
        return round_up(self.base * (6 if self.dealer else 4))

    @property
    def tsumo_points(self):
        """(paid by the dealer, paid by each other player)"""
        if self.dealer:
            return 0, round_up(self.base * 2)
        return round_up(self.base * 2), round_up(self.base)

    @property
    def total(self):
        if not self.tsumo:
            return self.ron_points
        d, o = self.tsumo_points
        return o * 3 if self.dealer else d + o * 2


def round_up(n):
    return -(-n // 100) * 100


def base_points(han, fu):
    if han >= 13:
        return 8000
    if han >= 11:
        return 6000
    if han >= 8:
        return 4000
    if han >= 6:
        return 3000
    return 2000 if han >= 5 else min(2000, fu * 2 ** (2 + han))


def score_hand(concealed, melds, win_tile, win):
    """Score a complete hand.

    concealed: tiles in hand *including* the winning tile.
    Returns the best-scoring Score, or None when there is no yaku.
    """
    counts = to_counts(concealed)
    all_tiles = list(concealed) + [t for m in melds for t in m.tiles]
    all_counts = to_counts(all_tiles)
    closed = not any(m.is_open for m in melds)
    dealer = win.seat_wind == EAST
    wk = kind(win_tile)
    results = []

    def finish(yaku, fu, yakuman):
        if yakuman:
            results.append(Score(yakuman, 0, 0, len(yakuman), 8000 * len(yakuman), dealer, win.tsumo))
            return
        if not yaku:
            return
        yaku = list(yaku)
        for name, n in (("Dora", sum(all_counts[d] for d in win.dora)),
                        ("Red five", sum(t in RED_FIVES for t in all_tiles)),
                        ("Ura dora", sum(all_counts[d] for d in win.ura)
                         if win.riichi or win.double_riichi else 0)):
            if n:
                yaku.append((name, n))
        han = sum(h for _, h in yaku)
        results.append(Score(yaku, han, fu, 0, base_points(han, fu), dealer, win.tsumo))

    # yaku that don't depend on how the hand is split
    situation, special = [], []
    if win.double_riichi:
        situation.append(("Double riichi", 2))
    elif win.riichi:
        situation.append(("Riichi", 1))
    if win.ippatsu and (win.riichi or win.double_riichi):
        situation.append(("Ippatsu", 1))
    if win.tsumo and closed:
        situation.append(("Menzen tsumo", 1))
    if win.after_kan:
        situation.append(("Rinshan kaihou", 1))
    if win.robbing_kan:
        situation.append(("Chankan", 1))
    if win.last_tile and not win.after_kan:
        situation.append(("Haitei", 1) if win.tsumo else ("Houtei", 1))
    if win.first_turn and win.tsumo:
        special.append(("Tenhou" if dealer else "Chiihou", 1))

    used = {k for k in range(34) if all_counts[k]}
    suits = {k // 9 for k in used if k < 27}
    has_honors = any(k >= 27 for k in used)
    if not used & ORPHANS:
        situation.append(("Tanyao", 1))
    if used <= HONORS:
        special.append(("Tsuuiisou", 1))
    if used <= TERMINALS:
        special.append(("Chinroutou", 1))
    if used <= GREENS:
        special.append(("Ryuuiisou", 1))
    flush = []
    if len(suits) == 1:
        flush.append(("Honitsu", 3 if closed else 2) if has_honors
                     else ("Chinitsu", 6 if closed else 5))
    honrou = used <= ORPHANS

    if not melds:
        if used == ORPHANS:
            finish([], 0, special + [("Kokushi musou", 1)])
        if sum(v == 2 for v in counts) == 7:
            y = situation + [("Chiitoitsu", 2)] + flush
            if honrou:
                y.append(("Honroutou", 2))
            finish(y, 25, special)

    called = []
    for m in melds:
        if m.type == "chi":
            called.append(("run", m.kind, False, False))
        else:
            called.append(("tri", m.kind, not m.is_open, m.is_kan))

    for pair, sets in split_hand(counts):
        # The winning tile could have finished any set that contains it.
        places = {("pair", pair)} if pair == wk else set()
        for s in sets:
            if (s[0] == "tri" and s[1] == wk) or \
               (s[0] == "run" and s[1] <= wk <= s[1] + 2):
                places.add(s)
        for place in places:
            groups, spot_used = [], False
            for s in sets:
                hidden = True
                if s == place and not spot_used:
                    spot_used = True
                    hidden = win.tsumo      # a triplet finished by ron counts as open
                groups.append((s[0], s[1], hidden, False))
            groups += called
            _score_split(pair, groups, place, wk, win, closed, all_counts, melds,
                         situation, special, flush, honrou, used, finish)

    if not results:
        return None
    return max(results, key=lambda r: (r.base, r.han, r.fu))


def _score_split(pair, groups, place, wk, win, closed, all_counts, melds,
                 situation, special, flush, honrou, used, finish):
    tris = [g for g in groups if g[0] == "tri"]
    runs = [g[1] for g in groups if g[0] == "run"]
    tri_kinds = {g[1] for g in tris}
    hidden_tris = sum(g[2] for g in tris)
    kans = sum(g[3] for g in tris)

    # --- yakuman
    yakuman = list(special)
    if hidden_tris == 4:
        yakuman.append(("Suuankou", 1))
    dragons = len(tri_kinds & {HAKU, HATSU, CHUN})
    if dragons == 3:
        yakuman.append(("Daisangen", 1))
    winds = len(tri_kinds & {EAST, SOUTH, WEST, NORTH})
    if winds == 4:
        yakuman.append(("Daisuushii", 1))
    elif winds == 3 and EAST <= pair <= NORTH:
        yakuman.append(("Shousuushii", 1))
    if kans == 4:
        yakuman.append(("Suukantsu", 1))
    if not melds and flush and flush[0][0] == "Chinitsu":
        s = min(used) // 9 * 9
        if all(all_counts[s + i] >= (3 if i in (0, 8) else 1) for i in range(9)):
            yakuman.append(("Chuuren poutou", 1))
    if yakuman:
        finish([], 0, yakuman)
        return

    # --- the wait, pinfu and fu
    value_pair = (pair >= HAKU) + (pair == win.seat_wind) + (pair == win.round_wind)
    if place[0] == "run":
        pos = wk - place[1]
        two_sided = not (pos == 1 or (pos == 2 and place[1] % 9 == 0)
                         or (pos == 0 and place[1] % 9 == 6))
        wait_fu = 0 if two_sided else 2
    else:
        two_sided = False
        wait_fu = 2 if place[0] == "pair" else 0
    pinfu = closed and len(runs) == 4 and two_sided and not value_pair
    fu = 20
    if pinfu:
        fu = 20 if win.tsumo else 30
    else:
        for _, k, hidden, is_kan in tris:
            f = 2 * (2 if k in ORPHANS else 1) * (2 if hidden else 1) * (4 if is_kan else 1)
            fu += f
        fu += 2 * value_pair + wait_fu
        if win.tsumo:
            fu += 2
        elif closed:
            fu += 10
        if fu == 20:
            fu = 30                     # an open hand with no fu is raised to 30
        fu = -(-fu // 10) * 10

    # --- ordinary yaku
    y = list(situation)
    if pinfu:
        y.append(("Pinfu", 1))
    if closed:
        twins = sum(runs.count(r) // 2 for r in set(runs))
        if twins == 2:
            y.append(("Ryanpeikou", 3))
        elif twins == 1:
            y.append(("Iipeikou", 1))
    for k, name in ((HAKU, "White dragon"), (HATSU, "Green dragon"), (CHUN, "Red dragon")):
        if k in tri_kinds:
            y.append((f"Yakuhai: {name}", 1))
    if win.seat_wind in tri_kinds:
        y.append(("Yakuhai: seat wind", 1))
    if win.round_wind in tri_kinds:
        y.append(("Yakuhai: round wind", 1))
    if any({i, i + 9, i + 18} <= set(runs) for i in range(7)):
        y.append(("Sanshoku doujun", 2 if closed else 1))
    if any({i, i + 3, i + 6} <= set(runs) for i in (0, 9, 18)):
        y.append(("Ittsuu", 2 if closed else 1))
    if any({i, i + 9, i + 18} <= tri_kinds for i in range(9)):
        y.append(("Sanshoku doukou", 2))
    if len(tris) == 4:
        y.append(("Toitoi", 2))
    if hidden_tris == 3:
        y.append(("San ankou", 2))
    if kans == 3:
        y.append(("San kantsu", 2))
    if dragons == 2 and pair >= HAKU:
        y.append(("Shousangen", 2))
    if honrou:
        y.append(("Honroutou", 2))
    elif pair in ORPHANS and tri_kinds <= ORPHANS and all(r % 9 in (0, 6) for r in runs):
        if used & HONORS:
            y.append(("Chanta", 2 if closed else 1))
        else:
            y.append(("Junchan", 3 if closed else 2))
    y += flush
    finish(y, fu, [])
