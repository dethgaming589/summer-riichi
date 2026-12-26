"""The coach and the rivals.  They only look at what a real player could see.

The coach always gives its best answer.  The rivals think the same way but slip up now and
then, so that somebody who follows the coach comes first in about 60% of games.
"""
import random

import rules as R
from rules import kind

EVERYTHING = set(range(34))
SIMPLES = EVERYTHING - R.ORPHANS
VALUE = {R.HAKU, R.HATSU, R.CHUN}


def masked(counts, plan):
    return [c if k in plan else 0 for k, c in enumerate(counts)]


def value_kinds(game, seat):
    return VALUE | {game.seat_wind(seat), game.round_wind}


def plans(game, seat, melds):
    """Which tiles an open hand may use and still have a yaku."""
    used = {kind(t) for m in melds for t in m.tiles}
    vals = value_kinds(game, seat)
    out = []
    counts = game.players[seat].counts()
    if any(m.type != "chi" and m.kind in vals for m in melds) or \
            any(counts[k] >= 3 for k in vals):
        out.append(EVERYTHING)
    out.append(SIMPLES)
    out += [set(range(s, s + 9)) | R.HONORS for s in (0, 9, 18)]
    return [p for p in out if used <= p]


def pick_plan(game, seat, counts, melds):
    if not any(m.is_open for m in melds):
        return EVERYTHING
    options = plans(game, seat, melds) or [EVERYTHING]
    return min(options, key=lambda p: R.shanten(masked(counts, p), len(melds)))


def danger(game, k, threat, visible):
    """Roughly how risky a tile is against one player.  0 = cannot deal in."""
    if k in threat.discarded or k in threat.safe:
        return 0
    if k >= 27:
        d = {0: 7, 1: 6, 2: 3, 3: 1}.get(visible[k], 0)
    else:
        n = k % 9
        left = n < 3 or (k - 3) in threat.discarded
        right = n > 5 or (k + 3) in threat.discarded
        if left and right:
            d = 2 if n in (0, 8) else 4
        else:
            d = 6 if n in (0, 8) else 8 if n in (1, 7) else 10 if n in (2, 6) else 13
            if left and n >= 3 or right and n <= 5:
                d -= 3
    return d + (4 if k in game.dora else 0)


def threats(game, seat):
    return [p for i, p in enumerate(game.players) if i != seat
            and (p.riichi or sum(m.is_open for m in p.melds) >= 3)]


def rate_discards(game, seat, tiles):
    """Returns [(tile, shanten, useful tiles left, score)], best first."""
    p = game.players[seat]
    n = len(p.melds)
    counts = p.counts()
    seen = game.visible_to(seat)
    plan = pick_plan(game, seat, counts, p.melds)
    vals = value_kinds(game, seat)
    dora = game.dora
    foes = threats(game, seat)
    best_by_kind = {}
    for t in tiles:                     # keep red fives if there's a choice
        k = kind(t)
        if k not in best_by_kind or best_by_kind[k] in R.RED_FIVES:
            best_by_kind[k] = t
    rows = []
    for k in best_by_kind:
        counts[k] -= 1
        rows.append((R.shanten(masked(counts, plan), n), k))
        counts[k] += 1
    low = min(r[0] for r in rows)
    rated = []
    for sh, k in rows:
        useful = 0
        if sh == low:
            c = masked(counts, plan)
            if k in plan:
                c[k] -= 1
            for d in plan:
                if seen[d] < 4 and c[d] < 4:
                    c[d] += 1
                    if R.shanten(c, n) < sh:
                        useful += 4 - seen[d]
                    c[d] -= 1
        keep = 0.0                      # how much we'd like to hold on to it
        if k in dora:
            keep += 6 * dora.count(k)
        if best_by_kind[k] in R.RED_FIVES:
            keep += 6
        if k in vals and counts[k] >= 2:
            keep += 5
        elif k in vals and seen[k] <= 2:
            keep += 1.2
        if k < 27:
            keep += 1 + min(k % 9, 8 - k % 9) * 0.35
        if k not in plan:
            keep -= 8
        risk = sum(danger(game, k, f, seen) for f in foes)
        rated.append([best_by_kind[k], sh, useful, keep, risk])

    fold = False
    if foes:
        best = max((r for r in rated if r[1] == low), key=lambda r: r[2])
        value = sum(counts[k] for k in dora) + sum(t in R.RED_FIVES for t in p.hand)
        fold = low >= 2 or (low == 1 and value < 2) or (low == 0 and best[2] <= 2 and value < 2)
    out = []
    for t, sh, useful, keep, risk in rated:
        if fold:
            score = -risk * 100 - sh * 30 + useful - keep
        else:
            score = -(sh - low) * 1000 + useful * 2 - keep - risk * 1.5
        out.append((t, sh, useful, score))
    out.sort(key=lambda r: -r[3])
    return out


# how often a rival slips up, by the number of rounds in the game (measured over thousands of games)
SLIPS = {1: .32, 2: .26}


def rival(game, req, slip=None):
    """A rival's move: usually the best one, sometimes a human mistake.  They never miss a win."""
    slip = SLIPS.get(game.rounds, SLIPS[1]) if slip is None else slip
    best = choose(game, req)
    if best[0] in ("tsumo", "ron") or random.random() >= slip:
        return best
    if req.type == "call":              # didn't notice the tile
        return ("pass",)
    tiles = req.options["discard"]
    if best[0] in ("ankan", "kakan", "kyuushu") or len(tiles) == 1:
        return best
    others = rate_discards(game, req.seat, tiles)[1:6]      # a tempting tile, but the wrong one
    return ("discard", random.choice(others)[0]) if others else best


def choose(game, req):
    return choose_turn(game, req) if req.type == "turn" else choose_call(game, req)


def choose_turn(game, req):
    o, seat = req.options, req.seat
    p = game.players[seat]
    if o["tsumo"]:
        return ("tsumo",)
    counts = p.counts()
    n = len(p.melds)
    if o["kyuushu"] and R.shanten(counts) >= 4 and sum(counts[k] > 0 for k in R.ORPHANS) < 11:
        return ("kyuushu",)
    foes = threats(game, seat)
    if not foes or p.riichi:
        now = R.shanten(counts, n)
        for k in o["ankan"]:
            c = counts[:]
            c[k] = 0
            if p.riichi or R.shanten(c, n + 1) <= now:
                return ("ankan", k)
        for t in o["kakan"]:
            c = counts[:]
            c[kind(t)] -= 1
            if R.shanten(c, n) <= now:
                return ("kakan", t)
    if len(o["discard"]) == 1:
        return ("discard", o["discard"][0])
    rated = rate_discards(game, seat, o["discard"])
    tile = rated[0][0]
    if tile in o["riichi"] and rated[0][2] > 0:
        return ("riichi", tile)
    return ("discard", tile)


def choose_call(game, req):
    o, seat = req.options, req.seat
    if o["ron"]:
        return ("ron",)
    p = game.players[seat]
    n = len(p.melds)
    if threats(game, seat) and R.shanten(p.counts(), n) >= 2:
        return ("pass",)
    counts, tile = p.counts(), o["tile"]
    k = kind(tile)
    vals = value_kinds(game, seat)
    now_plan = pick_plan(game, seat, counts, p.melds)
    now = R.shanten(masked(counts, now_plan), n)
    best = None
    for call in ("pon", "chi"):
        for own in o[call]:
            c = counts[:]
            for t in own:
                c[kind(t)] -= 1
            used = {kind(t) for m in p.melds for t in m.tiles} | {k} | {kind(t) for t in own}
            allowed = [q for q in plans(game, seat, p.melds) if used <= q]
            if call == "pon" and k in vals:
                allowed.append(EVERYTHING)
            for plan in allowed:
                after = R.shanten(masked(c, plan), n + 1)
                yakuhai = call == "pon" and k in vals
                good = after < now or (yakuhai and after <= now)
                # leaving a closed hand needs a reason
                if p.closed and not yakuhai:
                    good = good and after <= 1 and (plan is not EVERYTHING or after == 0)
                if good:
                    rank = (after, 0 if yakuhai else 1, -sum(t in R.RED_FIVES for t in own))
                    if best is None or rank < best[0]:
                        best = (rank, (call, own))
    return best[1] if best else ("pass",)
