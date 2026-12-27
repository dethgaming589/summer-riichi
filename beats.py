"""What the music is doing right now, for the visualizers in visuals.py.

The lofi tracks were measured in advance (levels.py).  Your own songs and radio stations are measured
while they play.  When neither is possible, a made-up beat keeps the pictures moving."""
import base64
import io
import math
import operator
import threading
import zlib

import pygame

RATE = 15                               # measurements a second
BANDS = 8


class Table:
    """Eight levels, 0 to 1, for every moment of a song."""
    def __init__(self, rows):
        self.rows = rows                # eight sequences

    def at(self, t):
        x = max(0.0, t * RATE)
        i = int(x)
        f = x - i
        out = []
        for row in self.rows:
            if i + 1 >= len(row):
                out.append(0.0)
            else:
                out.append(row[i] + (row[i + 1] - row[i]) * f)
        return out


_lofi = {}


def lofi(number):
    if not _lofi:
        import levels
        data, at = zlib.decompress(base64.b85decode(levels.DATA)), 0
        for n, count in enumerate(levels.COUNTS):
            rows = []
            for _ in range(BANDS // 2):
                pair = data[at:at + count]
                at += count
                rows += [[(b >> 4) / 15 for b in pair], [(b & 15) / 15 for b in pair]]
            _lofi[n] = Table(rows)
    return _lofi.get(number)


def measure(raw, rate, channels):
    """Low, middle and high levels of 16-bit sound, using only quick built-in functions."""
    x = memoryview(raw).cast("h")[::channels]
    step = rate // RATE
    x = x.tolist()
    lows, mids, highs = [], [], []
    for at in range(0, len(x) - step + 1, step):
        w = x[at:at + step]
        sums = [sum(w[i:i + 90]) / 90 for i in range(0, step - 89, 90)]     # what is left is below about 250 Hz
        half = [sum(w[i:i + 10]) / 10 for i in range(0, step - 9, 10)]      # and here below about 2 kHz
        thin = w[::3]
        lows.append(sum(map(abs, sums)) / len(sums))
        mids.append(sum(map(abs, map(operator.sub, half[1:], half))) / len(half))
        highs.append(sum(map(abs, map(operator.sub, w[1::3], thin))) / len(thin))
    return lows, mids, highs


def spread(three):
    """Turns three rows of loudness into eight rows of levels."""
    done = []
    for row in three:
        order = sorted(row)
        low, high = order[len(order) // 12], order[min(len(order) - 1, len(order) * 49 // 50)]
        done.append([min(1.0, max(0.0, (v - low * .8) / (high - low * .8 + 1e-6))) for v in row])
    a, b, c = done
    mix = lambda p, q, k: [x + (y - x) * k for x, y in zip(p, q)]
    return Table([a, a, mix(a, b, .35), mix(a, b, .75), b, mix(b, c, .4), mix(b, c, .8), c])


class Listener(threading.Thread):
    """Measures one of your own songs in the background."""
    def __init__(self, path):
        super().__init__(daemon=True)
        self.path, self.table = path, None
        self.start()

    def run(self):
        try:
            rate, bits, channels = pygame.mixer.get_init()
            raw = pygame.mixer.Sound(self.path).get_raw()
            if abs(bits) != 16 or len(raw) > 250_000_000:
                return
            rows = [], [], []
            piece = rate // RATE * RATE * channels * 2 * 4      # four seconds at a time, so the game never waits
            for at in range(0, len(raw), piece):
                for row, more in zip(rows, measure(raw[at:at + piece], rate, channels)):
                    row += more
            if rows[0]:
                self.table = spread(rows)
        except Exception as problem:    # no picture of the sound, then: the made-up beat is used
            self.why = problem


class Beats:
    """Ask `now(music, t)` for (eight levels, strength of the last beat)."""
    def __init__(self):
        self.level = [0.0] * BANDS
        self.pulse, self.last, self.calm = 0.0, 0.0, 0.0
        self.listener = None
        self.slow = .3

    def source(self, music, t):
        """The raw levels at this moment, or None when nothing can be measured."""
        import music as player
        title, where = music.current
        name = where.replace("\\", "/").rsplit("/", 1)[-1]
        if not music.is_link(music.current) and not where.startswith("mine:") and name[:2].isdigit() \
                and int(name[:2]) <= len(player.SONGS) and name == player.file_name(int(name[:2]) - 1):
            return lofi(int(name[:2]) - 1).at(music.phone.at() if music.phone else music.since)
        if music.phone:
            got = music.phone.levels()
            return list(got) if got else None
        if music.radio:
            return music.radio.levels()
        path = music.loader.path if music.loader and music.loader.url == where else None if music.is_link(music.current) else where
        if path is None:
            return None
        if self.listener is None or self.listener.path != path:
            self.listener = Listener(path)
        return self.listener.table.at(music.since) if self.listener.table else None

    def now(self, music, t):
        dt = min(.2, max(0.0, t - self.last))
        self.last = t
        goal = None
        if music is not None and music.playing() and music.current:
            try:
                goal = self.source(music, t)
            except Exception:
                goal = None
            if goal is None:            # about 84 beats a minute
                b = t * 1.4 % 1
                kick, clap = math.exp(-b * 5), math.exp(-((t * .7 + .5) % 1) * 7)
                goal = [kick, kick * .8, .3 + .25 * math.sin(t * 1.1), .35 + .3 * math.sin(t * .7 + 1),
                        .3 + .3 * math.sin(t * 1.9 + 2), clap * .8, clap, .25 + .5 * math.exp(-(t * 2.8 % 1) * 6)]
        else:                           # paused: the picture breathes slowly
            goal = [.1 + .06 * math.sin(t * .8 + i * .9) for i in range(BANDS)]
        for i, v in enumerate(goal):    # up fast, down slowly
            k = 1 - math.exp(-dt * (26 if v > self.level[i] else 7))
            self.level[i] += (v - self.level[i]) * k
        low = goal[0] * .6 + goal[1] * .4
        if low > self.slow + .22 and low > .3:
            self.pulse = 1.0
        else:
            self.pulse *= math.exp(-dt * 5)
        self.slow += (low - self.slow) * (1 - math.exp(-dt * 4))
        return self.level, self.pulse
