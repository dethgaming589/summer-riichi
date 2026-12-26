"""Playing with friends over the internet.

One player hosts: their game deals the tiles and keeps the score, just as it
does offline.  The others join with a six-digit code.  Each guest is only ever
sent what they could see at a real table, so nobody's tiles leave the host's
computer until they're shown.

Messages travel through a free public relay (an MQTT broker), so nobody has to
open ports or make an account.  Relays pass on whatever they're given to anyone
who asks, so everything after the first hello is encrypted between the host and
each guest.  Nothing here runs, and nothing is sent, while ONLINE is off.
"""
import hashlib
import hmac
import json
import os
import queue
import random
import threading
import time
import zlib

import pygame

import engine
import rules as R
from wardrobe import BODY, PEOPLE, checked

VERSION = 1                     # both ends must match
LIMIT = 40                      # seconds to choose before the computer plays for you
QUIET = 12                      # seconds of silence before the computer takes over a seat
GONE = 60                       # ... and before a guest gives up on the host
# name, address, port for computers, address for the phone, first digits of its room codes
RELAYS = (("HiveMQ", "broker.hivemq.com", 8883, "wss://broker.hivemq.com:8884/mqtt", "13579"),
          ("EMQX", "broker.emqx.io", 8883, "wss://broker.emqx.io:8084/mqtt", "2468"))
MOST = 60000                    # the longest message worth reading


# ------------------------------------------------------------ the wire (MQTT) ---
def packet(kind, body):
    n, size = len(body), b""
    while True:
        n, low = n >> 7, n & 127
        size += bytes([low | (128 if n else 0)])
        if not n:
            return bytes([kind]) + size + body


def words(text):
    text = text.encode()
    return len(text).to_bytes(2, "big") + text


class Mqtt:
    """Reads and writes MQTT 3.1.1, the little of it that's needed here."""

    def __init__(self, topic):
        self.topic, self.data = topic, b""
        self.ready = False
        self.out = [packet(0x10, words("MQTT") + bytes([4, 2, 0, 60]) + words("sr" + os.urandom(9).hex()))]

    def feed(self, data):
        """Takes bytes from the relay and gives back the messages in them."""
        self.data += data
        got = []
        while len(self.data) > 1:
            size = shift = 0
            at = 1
            while True:
                if at >= len(self.data):
                    return got
                b = self.data[at]
                size |= (b & 127) << shift
                at, shift = at + 1, shift + 7
                if not b & 128:
                    break
                if shift > 21:
                    raise OSError("not a relay")
            if size > MOST * 2:
                raise OSError("message too long")
            if len(self.data) < at + size:
                return got
            kind, body, self.data = self.data[0], self.data[at:at + size], self.data[at + size:]
            if kind == 0x20:                    # welcome
                if len(body) < 2 or body[1]:
                    raise OSError("the relay said no")
                self.out.append(packet(0x82, b"\0\1" + words(self.topic) + b"\0"))
            elif kind == 0x90:                  # we're listening now
                if body[-1:] == b"\x80":
                    raise OSError("the relay said no")
                self.ready = True
            elif kind >> 4 == 3 and len(body) > 2:
                n = 2 + int.from_bytes(body[:2], "big") + (2 if kind & 6 else 0)
                got.append(body[n:])
        return got

    def send(self, topic, data):
        self.out.append(packet(0x30, words(topic) + data))

    def ping(self):
        self.out.append(b"\xc0\0")


class Wire(threading.Thread):
    """A connection from a computer.  It runs by itself so the game never waits."""

    def __init__(self, address):
        super().__init__(daemon=True)
        self.address = address
        self.inbox, self.outbox = queue.Queue(), queue.Queue()
        self.state = "opening"
        self.start()

    def run(self):
        import socket
        sock = None
        try:
            host, port, safe = self.address
            sock = socket.create_connection((host, port), 8)
            if safe:
                sock = self.safe().wrap_socket(sock, server_hostname=host)
            sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            self.state = "open"
            while self.state == "open" or not self.outbox.empty():
                while not self.outbox.empty():
                    sock.settimeout(8)
                    sock.sendall(self.outbox.get())
                sock.settimeout(.02)
                try:
                    data = sock.recv(65536)
                except (TimeoutError, socket.timeout):
                    continue
                if not data:
                    break
                self.inbox.put(data)
        except (OSError, ValueError):
            pass
        self.state = "closed"
        if sock:
            sock.close()

    @staticmethod
    def safe():
        """The list of trusted certificates isn't in the same place on every Linux."""
        import ssl
        c = ssl.create_default_context()
        if not c.cert_store_stats()["x509_ca"]:
            for f in ("/etc/ssl/certs/ca-certificates.crt", "/etc/ssl/cert.pem", "/etc/pki/tls/certs/ca-bundle.crt",
                      "/etc/ca-certificates/extracted/tls-ca-bundle.pem", "/etc/ssl/ca-bundle.pem"):
                if os.path.exists(f):
                    c.load_verify_locations(f)
                    break
        return c

    def send(self, data):
        self.outbox.put(data)

    def read(self):
        out = b""
        while not self.inbox.empty():
            out += self.inbox.get()
        return out

    def close(self):
        if self.state != "closed":
            self.state = "closing"


class PageWire:
    """The same on Android, where the page around the game holds the connection."""

    def __init__(self, address):
        pygame.net.open(address)

    state = property(lambda self: pygame.net.state())

    def send(self, data):
        pygame.net.send(data)

    def read(self):
        return pygame.net.read()

    def close(self):
        pygame.net.close()


def address_of(relay, own):
    """Where to connect.  `own` is your own server, if the settings file names one."""
    page = hasattr(pygame, "net")
    if relay < 0:
        kind, _, rest = own.partition("://")
        if page:
            return own
        host, _, port = rest.partition("/")[0].partition(":")
        safe = kind in ("mqtts", "wss")
        return host, int(port or (8883 if safe else 1883)), safe
    _, host, port, web, _ = RELAYS[relay]
    return web if page else (host, port, True)


class Link:
    """Stays connected to one relay, and connects again if it drops."""

    def __init__(self, address, topic):
        self.address, self.topic = address, topic
        self.tries, self.wire = 0, None
        self.again = 0
        self.open()

    def open(self):
        self.tries += 1
        self.mqtt = Mqtt(self.topic)
        self.wire = (PageWire if isinstance(self.address, str) else Wire)(self.address)
        self.opened = self.pinged = time.monotonic()

    ready = property(lambda self: self.mqtt.ready)

    def poll(self):
        now, got = time.monotonic(), []
        if self.wire is None:
            if now > self.again:
                self.open()
            return got
        try:
            state = self.wire.state             # asked first, so the last words aren't lost
            data = self.wire.read()
            if data:
                got = self.mqtt.feed(data)
            if state == "closed" or not self.ready and now - self.opened > 9:
                raise OSError("no connection")
            if now - self.pinged > 20:
                self.pinged = now
                self.mqtt.ping()
            if state == "open":
                for data in self.mqtt.out:
                    self.wire.send(data)
                self.mqtt.out.clear()
        except OSError:
            self.wire.close()
            self.wire, self.mqtt = None, Mqtt(self.topic)
            self.again = now + 1.5
        return got

    def send(self, topic, data):
        if self.ready:
            self.mqtt.send(topic, data)

    def close(self):
        if self.wire:
            self.poll()
            if self.wire:
                self.wire.close()


# ----------------------------------------------------------------- the secrets ---
PRIME = int("FFFFFFFFFFFFFFFFC90FDAA22168C234C4C6628B80DC1CD129024E088A67CC74020BBEA63B139B22514A08798E3404DD"
            "EF9519B3CD3A431B302B0A6DF25F14374FE1356D6D51C245E485B576625E7EC6F44C42E9A637ED6B0BFF5CB6F406B7ED"
            "EE386BFB5A899FA5AE9F24117C4B1FE649286651ECE45B3DC2007CB8A163BF0598DA48361C55D39A69163FA8FD24CF5F"
            "83655D23DCA3AD961C62F356208552BB9ED529077096966D670C354E4ABC9804F1746C08CA18217C32905E462E36CE3B"
            "E39E772C180E86039B2783A2EC07A28FB5C55DF06F4C52C9DE2BCBF6955817183995497CEA956AE515D2261898FA0510"
            "15728E5A8AACAA68FFFFFFFFFFFFFFFF", 16)         # RFC 3526, group 14


class Keys:
    """Two players agree on a key that nobody listening in can work out."""

    def __init__(self):
        self.mine = int.from_bytes(os.urandom(32), "big")
        self.public = f"{pow(2, self.mine, PRIME):x}"

    def shared(self, public, code):
        theirs = int(public, 16)
        if not 1 < theirs < PRIME - 1:
            raise ValueError("bad key")
        both = pow(theirs, self.mine, PRIME).to_bytes(256, "big")
        return hashlib.sha256(both + code.encode()).digest()


def scramble(key, nonce, data):
    out = b"".join(hashlib.sha256(key + nonce + i.to_bytes(4, "big")).digest() for i in range(len(data) // 32 + 1))
    return (int.from_bytes(data, "big") ^ int.from_bytes(out[:len(data)], "big")).to_bytes(len(data), "big")


def seal(key, way, message):
    """Locks a message.  `way` says who it's from, so nobody can send one back."""
    nonce = os.urandom(12)
    body = scramble(key, way + nonce, zlib.compress(json.dumps(message, separators=(",", ":")).encode()))
    return b"S" + nonce + hmac.new(key, way + nonce + body, hashlib.sha256).digest()[:16] + body


def unseal(key, way, data):
    """Opens a locked message, or gives None if it isn't genuine."""
    nonce, tag, body = data[1:13], data[13:29], data[29:]
    if not hmac.compare_digest(tag, hmac.new(key, way + nonce + body, hashlib.sha256).digest()[:16]):
        return None
    try:
        out = json.loads(zlib.decompressobj().decompress(scramble(key, way + nonce, body), MOST * 4))
        return out if isinstance(out, dict) else None
    except (ValueError, zlib.error, RecursionError):
        return None


def plain(message):
    return b"P" + json.dumps(message).encode()


def unplain(data):
    try:
        out = json.loads(data[1:])
        return out if isinstance(out, dict) else {}
    except (ValueError, RecursionError):
        return {}


# ------------------------------------------------------- a game, as one seat sees it ---
def num(v, low, high):
    if type(v) is not int or not low <= v <= high:
        raise ValueError(f"bad number {v!r}")
    return v


def nums(v, low, high, most):
    if type(v) is not list or len(v) > most:
        raise ValueError("bad list")
    return [num(n, low, high) for n in v]


def few(v, most):
    if type(v) is not list or len(v) > most:
        raise ValueError("bad list")
    return v


def short(v, most=60):
    if type(v) is not str:
        raise ValueError("bad text")
    return v[:most]


def pack(g, req, events, me):
    """Everything the player in seat `me` can see, turned so that they're seat 0."""
    turn = lambda seat: None if seat is None else (seat - me) % 4
    round_ = lambda each: [each[(i + me) % 4] for i in range(4)]
    res = req.result if req.type == "hand_over" else None
    shown = set()
    if res:
        shown = {w["seat"] for w in res.get("wins", [])} | {s for s, t in enumerate(res.get("tenpai", [])) if t}
    melds = lambda ms: [[m.type, list(m.tiles), m.called, turn(m.source)] for m in ms]
    players = []
    for i in range(4):
        p, seen = g.players[(i + me) % 4], i == 0 or (i + me) % 4 in shown
        players.append(dict(
            score=p.score, hand=list(p.hand) if seen else len(p.hand), drawn=p.drawn if seen else p.drawn is not None,
            melds=melds(p.melds), riichi=p.riichi, safe=sorted(p.safe),
            river=[[r.tile, r.riichi + 2 * r.drawn + 4 * r.called] for r in p.river],
            stuck=(p.temp_furiten or p.riichi_furiten) if i == 0 else False))
    out = dict(players=players, rounds=g.rounds, round=g.round, honba=g.honba, sticks=g.sticks,
               first=turn(g.first_dealer), turn=turn(g.turn), live=len(g.live), dora=list(g.indicators),
               last=turn(g.last_discard), kans=[turn(k) for k in g.kans], quiet=g.no_calls, events=[
                   [n, turn(seat), text] for n, seat, text in events], type=req.type, seat=turn(req.seat) if req.seat >= 0 else -1)
    if req.type in ("turn", "call") and req.seat == me:
        out["options"] = dict(req.options, **({"source": turn(req.options["source"])} if req.type == "call" else {}))
    if res:
        r = dict(type=res["type"], change=round_(res["change"]))
        if "wins" in res:
            r["wins"] = [dict(seat=turn(w["seat"]), hand=list(w["hand"]), tile=w["tile"], ura=list(w["ura"]),
                              source=turn(w["source"]), melds=melds(w["melds"]), score=vars(w["score"])) for w in res["wins"]]
        if "tenpai" in res:
            r.update(tenpai=[bool(t) for t in round_(res["tenpai"])], nagashi=[turn(s) for s in res["nagashi"]])
        if "reason" in res:
            r["reason"] = res["reason"]
        out["result"] = r
    return out


def unpack(d, names):
    """Builds a game from what the host sent.  Anything odd raises ValueError."""
    tile = lambda v: num(v, 0, 135)
    seat = lambda v: None if v is None else num(v, 0, 3)

    def melds(ms):
        out = []
        for kind, tiles, called, source in few(ms, 4):
            if kind not in ("pon", "chi", "minkan", "ankan", "kakan"):
                raise ValueError("bad meld")
            tiles = nums(tiles, 0, 135, 4)
            if len(tiles) < 3 or kind != "ankan" and (called not in tiles or source not in (1, 2, 3, 0)):
                raise ValueError("bad meld")
            out.append(R.Meld(kind, tiles, called, source) if kind != "ankan" else R.Meld(kind, tiles))
        return out

    g = engine.Game(names, num(d["rounds"], 1, 2), human=0)
    g.round, g.honba, g.sticks = num(d["round"], 0, 40), num(d["honba"], 0, 999), num(d["sticks"], 0, 999)
    g.first_dealer, g.turn, g.last_discard = seat(d["first"]) or 0, seat(d["turn"]) or 0, seat(d["last"])
    g.live = [0] * num(d["live"], 0, 136)
    g.indicators, g.kans, g.no_calls = nums(d["dora"], 0, 135, 5), nums(d["kans"], 0, 3, 5), bool(d["quiet"])
    if len(d["players"]) != 4 or not g.indicators:
        raise ValueError("bad table")
    for i, (p, q) in enumerate(zip(g.players, d["players"])):
        p.score = num(q["score"], -10 ** 7, 10 ** 7)
        if type(q["hand"]) is int:              # face down
            p.hand = [-1] * num(q["hand"], 0, 14)
            if q["drawn"] and p.hand:
                p.hand[-1] = p.drawn = -2
        else:
            p.hand = nums(q["hand"], 0, 135, 14)
            p.drawn = None if q["drawn"] is None else tile(q["drawn"])
            if len(set(p.hand)) != len(p.hand) or p.drawn is not None and p.drawn not in p.hand:
                raise ValueError("bad hand")
        p.melds, p.riichi = melds(q["melds"]), bool(q["riichi"])
        p.safe = set(nums(q["safe"], 0, 33, 34))
        for t, how in few(q["river"], 40):
            num(how, 0, 7)
            p.river.append(engine.RiverTile(tile(t), bool(how & 1), bool(how & 2), bool(how & 4)))
            p.discarded.add(R.kind(t))
        p.temp_furiten = bool(q["stuck"])
    if type(d["players"][0]["hand"]) is int:
        raise ValueError("no hand")
    kind, who = d["type"], num(d["seat"], -1, 3)
    if kind not in ("turn", "call", "hand_over", "game_over") or kind in ("turn", "call") and who < 0:
        raise ValueError("bad request")
    options, result = {}, None
    if kind in ("turn", "call") and who == 0:
        o, own = d["options"], set(g.players[0].hand)
        mine = lambda v, most=14: [t for t in nums(v, 0, 135, most) if t in own]
        if kind == "turn":
            options = dict(tsumo=bool(o["tsumo"]), kyuushu=bool(o["kyuushu"]), riichi=mine(o["riichi"]), discard=mine(o["discard"]),
                           ankan=nums(o["ankan"], 0, 33, 4), kakan=mine(o["kakan"]))
            if not options["discard"]:
                raise ValueError("nothing to discard")
        else:
            pairs = lambda v: [p for p in (mine(p, 2) for p in few(v, 8)) if len(p) == 2]
            options = dict(ron=bool(o["ron"]), minkan=bool(o["minkan"]), pon=pairs(o["pon"]), chi=pairs(o["chi"]),
                           tile=tile(o["tile"]), source=num(o["source"], 1, 3))
    if kind == "hand_over":
        r = d["result"]
        if r["type"] not in ("win", "draw", "abort"):
            raise ValueError("bad result")
        result = dict(type=r["type"], change=nums(r["change"], -10 ** 7, 10 ** 7, 4), reason=short(r.get("reason", "")),
                      tenpai=[bool(t) for t in r.get("tenpai", [0] * 4)][:4], nagashi=nums(r.get("nagashi", []), 0, 3, 4))
        if len(result["change"]) != 4 or len(result["tenpai"]) != 4:
            raise ValueError("bad result")
        if r["type"] == "win":
            result["wins"] = []
            for w in few(r["wins"], 3):
                s = w["score"]
                score = R.Score([(short(n), num(h, 0, 99)) for n, h in few(s["yaku"], 30)], num(s["han"], 0, 200), num(s["fu"], 0, 200),
                                num(s["yakuman"], 0, 9), num(s["base"], 0, 10 ** 6), bool(s["dealer"]), bool(s["tsumo"]))
                result["wins"].append(dict(seat=num(w["seat"], 0, 3), hand=nums(w["hand"], 0, 135, 13), tile=tile(w["tile"]),
                                           ura=nums(w["ura"], 0, 135, 5), source=seat(w["source"]), melds=melds(w["melds"]), score=score))
                if not score.tsumo and result["wins"][-1]["source"] is None:
                    raise ValueError("bad win")
            if not result["wins"]:
                raise ValueError("no winner")
    return g, engine.Request(kind, who, options, result)


def allowed(req, a):
    """Is this one of the things the game asked for?  Gives it back clean, or None."""
    if type(a) is not list or not 1 <= len(a) <= 2 or type(a[0]) is not str:
        return None
    o, what, arg = req.options, a[0], a[1] if len(a) > 1 else None
    if req.type == "turn":
        lists = {"discard": "discard", "riichi": "riichi", "ankan": "ankan", "kakan": "kakan"}
        if what in lists and type(arg) is int and arg in o[lists[what]]:
            return what, arg
        if what in ("tsumo", "kyuushu") and o[what]:
            return what,
    elif req.type == "call":
        if what == "pass" or what in ("ron", "minkan") and o[what]:
            return what,
        if what in ("pon", "chi") and type(arg) is list and arg in o[what]:
            return what, arg
    return None


# --------------------------------------------------------------------- the rooms ---
def look(d):
    """The character and clothes a player chose, or safe ones."""
    who = d.get("who")
    who = who if isinstance(who, str) and who in PEOPLE else "you"
    return who, checked({who: d.get("wear")})[who]


def topic_of(code):
    return "summer-riichi/" + hashlib.sha256(b"room " + code.encode()).hexdigest()[:24]


class Host:
    """Runs the table.  Seat 0 is the host; guests get 1, 2 and 3 as they come."""
    hosting = True

    def __init__(self, who, wear, rivals, own=""):
        self.me = who, tuple(wear)
        self.rivals = list(rivals)              # [(who, wear)] for seats nobody takes
        self.own = own
        self.order = [-1] if own else random.sample(range(len(RELAYS)), len(RELAYS))
        self.keys, self.guests = Keys(), {}
        self.state, self.why = "opening", ""
        self.n, self.hand, self.events, self.count = 0, 0, [], 0
        self.asked, self.req, self.last = 0, None, {}
        self.beat = 0
        self.open()

    def open(self):
        relay = self.order.pop(0)
        self.code = random.choice("0" if relay < 0 else RELAYS[relay][4]) + f"{random.randrange(10 ** 5):05d}"
        self.topic = topic_of(self.code)
        self.link = Link(address_of(relay, self.own), self.topic + "/h")

    # ---- who's here
    def alive(self, guest):
        return time.monotonic() - guest["heard"] < QUIET

    def at(self, seat):
        return next((g for g in self.guests.values() if g["seat"] == seat), None)

    def humans(self):
        return [True] + [bool(self.at(s) and self.alive(self.at(s))) for s in (1, 2, 3)]

    def table(self):
        """Who sits where: [(who, wear)].  Two people never look the same."""
        out = [self.me]
        for seat in (1, 2, 3):
            g = self.at(seat)
            who, wear = g["look"] if g else self.rivals[seat - 1]
            if who in [w for w, _ in out]:
                taken = {w for w, _ in out} | {o["look"][0] for o in self.guests.values()}
                free = [n for n in PEOPLE if n not in taken]
                who = next((n for n in free if BODY[n] == BODY[who]), free[0])
                wear = checked(None)[who]
            out.append((who, wear))
        return out

    # ---- messages
    def tell(self, gid, message):
        self.link.send(f"{self.topic}/{gid}", seal(self.guests[gid]["key"], b"h", message))

    def hello(self, d):
        gid, public = d.get("id"), d.get("pub")
        if not (isinstance(gid, str) and len(gid) == 16 and gid.isalnum() and isinstance(public, str) and len(public) <= 512):
            return
        no = lambda why: self.link.send(f"{self.topic}/{gid}", plain(dict(t="no", why=why)))
        if d.get("v") != VERSION:
            return no("old")
        g = self.guests.get(gid)
        if g and g["pub"] != public:
            return
        if not g:
            seat = next((s for s in (1, 2, 3) if not self.at(s)), None)
            if self.state == "playing" or seat is None:     # only a chair that somebody left
                seat = next((s for s in (1, 2, 3) if self.at(s) and not self.alive(self.at(s))), None)
                seat = seat or (next((s for s in (1, 2, 3) if not self.at(s)), None) if self.state == "playing" else None)
            if seat is None:
                return no("full")
            try:
                key = self.keys.shared(public, self.code)
            except ValueError:
                return
            old = self.at(seat)
            self.guests = {k: v for k, v in self.guests.items() if v is not old}
            keep = self.seats[seat] if self.state == "playing" else look(d)
            g = self.guests[gid] = dict(key=key, pub=public, seat=seat, look=keep, act=None)
        g["heard"] = time.monotonic()
        self.link.send(f"{self.topic}/{gid}", plain(dict(t="hi", pub=self.keys.public)))
        self.beat = 0

    def poll(self):
        for data in self.link.poll():
            if len(data) > MOST:
                continue
            if data[:1] == b"P":
                d = unplain(data)
                if d.get("t") == "hi":
                    self.hello(d)
            elif data[:1] == b"S":
                for gid, g in list(self.guests.items()):
                    d = unseal(g["key"], b"g", data)
                    if d is None:
                        continue
                    if d.get("k") == "bye":
                        g["heard"] = -1e9
                        if self.state != "playing":
                            del self.guests[gid]
                        self.beat = 0
                    else:
                        g["heard"] = time.monotonic()
                        if self.state != "playing":
                            g["look"] = look(d)
                        if d.get("act") is not None and d.get("n") == self.asked:
                            g["act"] = d["act"], d["n"]
                    break
        if self.state == "opening":
            if self.link.ready:
                self.state = "lobby"
            elif self.link.tries > 1:           # this relay isn't answering
                self.link.close()
                if self.order:
                    self.open()
                else:
                    self.state, self.why = "failed", "Couldn't get online. Check your internet connection."
        elif self.state == "lobby":
            for gid, g in list(self.guests.items()):
                if not self.alive(g):
                    del self.guests[gid]
        if time.monotonic() > self.beat and self.state in ("lobby", "playing"):
            self.beat = time.monotonic() + 2.5
            for gid, g in self.guests.items():
                if self.state == "playing" and self.last.get(g["seat"]):
                    self.tell(gid, self.last[g["seat"]])
                else:
                    self.tell(gid, dict(k="lobby", seat=g["seat"], seats=self.table(), humans=self.humans()))

    # ---- the game
    def begin(self):
        """Everybody's in.  Gives the four who'll sit down."""
        self.state, self.seats = "playing", self.table()
        self.events, self.last = [], {}
        return self.seats

    def show(self, game, req, new_hand):
        """Sends everyone the table as it is now."""
        self.hand += new_hand
        for seat, text in game.events:
            self.count += 1
            self.events = self.events[-7:] + [(self.count, seat, text)]
        self.n += 1
        self.req, self.asked, self.since = req, self.n, time.monotonic()
        for g in self.guests.values():
            g["act"] = None
        for seat in (1, 2, 3):
            self.last[seat] = dict(pack(game, req, self.events, seat), k="game", n=self.n, h=self.hand,
                                   seats=[self.seats[(i + seat) % 4] for i in range(4)],
                                   humans=[self.humans()[(i + seat) % 4] for i in range(4)])
        for gid, g in self.guests.items():
            self.tell(gid, self.last[g["seat"]])
        self.beat = time.monotonic() + 2.5

    def left(self):
        return LIMIT - (time.monotonic() - self.since)

    def waiting(self, seat):
        """Is a real person in this seat still choosing?"""
        g = self.at(seat)
        return bool(g and self.alive(g) and self.left() > 0)

    def action(self, seat):
        """What the player in this seat chose, if they have and it's allowed."""
        g = self.at(seat)
        if not g or not g["act"] or g["act"][1] != self.asked:
            return None
        act, g["act"] = g["act"][0], None
        return allowed(self.req, act)

    def close(self):
        for gid in self.guests:
            self.tell(gid, dict(k="bye"))
        self.link.close()


class Guest:
    """Sits down at somebody else's table."""
    hosting = False
    WHY = {"old": "The host has a different version of the game. Update both.", "full": "That table is full."}

    def __init__(self, code, who, wear, own=""):
        self.code, self.look = code, (who, tuple(wear))
        self.gid, self.keys, self.key = os.urandom(8).hex(), Keys(), None
        self.topic = topic_of(code)
        self.state, self.why = "opening", ""
        self.relay = -1 if code[0] == "0" else next((i for i, r in enumerate(RELAYS) if code[0] in r[4]), 0)
        self.seats, self.human = [], []
        self.waiting_states, self.seen, self.answered, self.event = [], 0, (0, None), 0
        self.start = self.heard = time.monotonic()
        self.beat = self.met = 0
        if self.relay < 0 and not own:
            self.link, self.state, self.why = None, "failed", "There's no game with that code."
        else:
            self.link = Link(address_of(self.relay, own), f"{self.topic}/{self.gid}")

    def fail(self, why):
        self.state, self.why = "failed", why

    def humans(self):
        return self.human

    def table(self):
        return self.seats

    def poll(self):
        if self.link is None or self.state == "failed":
            return
        now = time.monotonic()
        for data in self.link.poll():
            if len(data) > MOST:
                continue
            if data[:1] == b"P" and not self.key:
                d = unplain(data)
                if d.get("t") == "no":
                    return self.fail(self.WHY.get(d.get("why"), "The host said no."))
                if d.get("t") == "hi" and isinstance(d.get("pub"), str) and len(d["pub"]) <= 512:
                    try:
                        self.key = self.keys.shared(d["pub"], self.code)
                    except ValueError:
                        continue
                    self.heard, self.beat = now, 0
            elif data[:1] == b"S" and self.key:
                d = unseal(self.key, b"h", data)
                if d is None:
                    continue
                self.heard = now
                try:
                    self.take(d)
                except (ValueError, KeyError, TypeError, IndexError, AttributeError):
                    pass                        # a message that makes no sense
        if self.state == "opening":
            if self.link.ready and not self.met:
                self.met = now
            if self.met and now - self.met > 14:
                return self.fail("There's no game with that code.")
            if not self.met and now - self.start > 22:
                return self.fail("Couldn't get online. Check your internet connection.")
        elif now - self.heard > GONE:
            return self.fail("Lost the connection to the host.")
        if now > self.beat and self.link.ready:
            self.beat = now + 2.5
            if self.key:
                self.report()
            else:
                self.link.send(self.topic + "/h", plain(dict(t="hi", id=self.gid, pub=self.keys.public, v=VERSION,
                                                             who=self.look[0], wear=self.look[1])))

    def take(self, d):
        if d["k"] == "bye":
            return self.fail("The host has closed the table.")
        seats = [look(dict(who=who, wear=wear)) for who, wear in few(d["seats"], 4)]
        if len(seats) != 4 or len({w for w, _ in seats}) != 4 or len(few(d["humans"], 4)) != 4:
            raise ValueError("bad seats")
        if d["k"] == "lobby":
            self.seat, self.state = num(d["seat"], 1, 3), "lobby"
            self.seats, self.human = seats, [bool(h) for h in d["humans"]]
        elif d["k"] == "game" and num(d["n"], 1, 10 ** 9) > self.seen:
            game, req = unpack(d, ["You"] + [PEOPLE[w][0] for w, _ in seats[1:]])
            events = [(num(n, 1, 10 ** 9), num(s, 0, 3), short(t, 20)) for n, s, t in few(d["events"], 8)]
            game.events = [(s, t) for n, s, t in events if n > self.event] if self.seen else []
            self.event = max([self.event] + [n for n, _, _ in events])
            self.seen, self.state = d["n"], "playing"
            self.seats, self.human = seats, [bool(h) for h in d["humans"]]
            self.waiting_states = (self.waiting_states + [(d["n"], num(d["h"], 0, 10 ** 6), game, req)])[-40:]

    def next(self):
        """The next thing that happened at the table, or None."""
        return self.waiting_states.pop(0) if self.waiting_states else None

    def report(self):
        n, act = self.answered
        self.link.send(self.topic + "/h", seal(self.key, b"g", dict(k="here", who=self.look[0], wear=self.look[1], n=n, act=act)))

    def answer(self, n, action):
        self.answered = n, [list(a) if isinstance(a, (tuple, list)) else a for a in action]
        self.report()
        self.beat = time.monotonic() + 1

    def quiet(self):
        """Seconds since the host was last heard from."""
        return time.monotonic() - self.heard

    def close(self):
        if self.link:
            if self.key and self.state != "failed":
                self.link.send(self.topic + "/h", seal(self.key, b"g", dict(k="bye")))
            self.link.close()
