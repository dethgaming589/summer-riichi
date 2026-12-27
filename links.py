"""Playing music from a link: a song file, a radio station, a playlist, a podcast feed or a web page.

`digest` works out what a link gave us.  On a computer, `Loader` fetches it in the background and `Radio`
plays stations that never end.  On a phone the app does the fetching (see mobile/) and only `digest` is used."""
import atexit
import html
import io
import json
import os
import queue
import re
import shutil
import tempfile
import threading
import time
from html.parser import HTMLParser
from urllib.parse import unquote, urljoin, urlsplit

import pygame

AUDIO = (".mp3", ".ogg", ".oga", ".opus", ".flac", ".wav", ".m4a", ".aac")
# these only play in their own app or web page, so that's where they are opened
OWN_PLAYER = ("youtube.com", "youtu.be", "youtube-nocookie.com", "spotify.com", "spotify.link", "music.apple.com",
              "soundcloud.com", "tidal.com", "deezer.com", "pandora.com", "music.amazon.com", "bandcamp.com",
              "audiomack.com", "mixcloud.com", "twitch.tv", "tiktok.com", "facebook.com", "instagram.com")
BIGGEST = 300_000_000                   # bytes; longer than any album


def tidy(text):
    """Turns what somebody typed or pasted into a web address, or None."""
    found = re.search(r"https?://\S+", text or "", re.I)
    url = found.group(0) if found else (text or "").strip()
    if not found and re.fullmatch(r"[\w-]+(\.[\w-]+)+([/:?]\S*)?", url):
        url = "https://" + url
    try:
        parts = urlsplit(url)
        good = parts.scheme.lower() in ("http", "https") and parts.hostname and not re.search(r"\s", url)
    except ValueError:
        return None
    return url if good and len(url) < 2000 else None


def own_player(url):
    host = (urlsplit(url).hostname or "").lower()
    return any(host == h or host.endswith("." + h) for h in OWN_PLAYER)


def is_audio(url):
    return urlsplit(url).path.lower().endswith(AUDIO)


def name_of(url):
    """A title made from the address itself."""
    parts = urlsplit(url)
    last = unquote(parts.path.rstrip("/").rsplit("/", 1)[-1])
    stem = re.sub(r"[_+]+", " ", os.path.splitext(last)[0] if is_audio(url) else last).strip()
    return clean(stem) or parts.hostname or "Link"


def clean(title):
    return " ".join("".join(c if c.isprintable() else " " for c in html.unescape(str(title or ""))).split())[:80]


class Page(HTMLParser):
    """Finds music that a web page or a podcast feed offers for playing."""
    def __init__(self):
        super().__init__()
        self.found, self.titles, self.inside, self.text = [], {}, None, ""

    def handle_starttag(self, tag, attrs):
        a = {k: v or "" for k, v in attrs}
        kind = a.get("type", "").lower()
        if tag == "meta":
            what = (a.get("property") or a.get("name") or "").lower()
            if what in ("og:audio", "og:audio:url", "og:audio:secure_url"):
                self.found.append((1, a.get("content", "")))
            elif what == "og:title":
                self.titles["og"] = a.get("content", "")
        elif tag == "audio" and a.get("src"):
            self.found.append((0, a["src"]))
        elif tag == "source" and a.get("src") and (kind.startswith("audio/") or is_audio(a["src"])):
            self.found.append((0, a["src"]))
        elif tag == "enclosure" and a.get("url") and (kind.startswith("audio/") or is_audio(a["url"])):
            self.found.append((0, a["url"]))
        elif tag == "a" and is_audio(a.get("href", "")):
            self.found.append((2, a["href"]))
        elif tag == "title" and "title" not in self.titles:
            self.inside, self.text = tag, ""

    def handle_data(self, data):
        if self.inside:
            self.text += data

    def handle_endtag(self, tag):
        if tag == self.inside:
            self.titles["title"], self.inside = self.text, None


def digest(url, text):
    """What is at `url`, going by its text.  Returns (title, address of the music) or None."""
    start = text.lstrip("\ufeff \r\n\t")[:200].lower()
    if start.startswith("#extm3u") or start.startswith("[playlist]") or urlsplit(url).path.lower().endswith((".m3u", ".pls")):
        if "#ext-x-" in text.lower():
            return None                 # a stream cut into pieces: browsers can play it, the game can't
        for line in text.splitlines():
            line = re.sub(r"^file\d+=", "", line.strip(), flags=re.I)
            if line and not line.startswith(("#", "[")) and "=" not in line.split("://")[0]:
                name = re.search(r"^(?:title1=|#extinf:[^,]*,)(.+)$", text, re.I | re.M)
                return clean(name.group(1)) if name else name_of(url), urljoin(url, line)
        return None
    page = Page()
    try:
        page.feed(text)
    except Exception:                   # a very broken page: use what was found so far
        pass
    songs = []
    for order, there in sorted(page.found, key=lambda f: f[0]):
        there = urljoin(url, there.strip())
        if tidy(there) == there and there not in songs:
            songs.append(there)
    if not songs:
        return None
    return clean(page.titles.get("og") or page.titles.get("title")) or name_of(songs[0]), songs[0]


def kind_of(head, content_type):
    """The file ending for music that starts with `head`, or None."""
    if head[:3] == b"ID3" or len(head) > 1 and head[0] == 0xFF and head[1] & 0xE6 in (0xE2, 0xE4):
        return ".mp3"
    if head[:4] == b"OggS":
        return ".ogg"
    if head[:4] == b"fLaC":
        return ".flac"
    if head[:4] == b"RIFF" and head[8:12] == b"WAVE":
        return ".wav"
    if content_type in ("audio/mpeg", "audio/mp3"):
        return ".mp3"
    return None


_folder = None


def folder():
    """Songs from links are kept only while the game runs."""
    global _folder
    if _folder is None:
        _folder = tempfile.mkdtemp(prefix="summer-riichi-")
        atexit.register(shutil.rmtree, _folder, True)
    return _folder


class Loader(threading.Thread):
    """Fetches a link in the background.  `state` goes from loading to ready, radio, page or bad."""
    count = 0

    def __init__(self, url):
        super().__init__(daemon=True)
        self.url, self.state, self.title, self.path, self.part = url, "loading", None, None, 0
        self.stopped = self.used = False
        self.reply = None
        Loader.count += 1
        self.number = Loader.count
        self.start()

    def run(self):
        try:
            self.state = self.fetch(self.url, 3)
        except Exception as problem:    # no connection, no such page, certificate trouble...
            self.why = problem
            self.state = "bad"

    def fetch(self, url, hops):
        import urllib.request
        import online
        if own_player(url):
            return "page"
        ask = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; SummerRiichi)", "Accept": "*/*"})
        reply = urllib.request.urlopen(ask, timeout=12, context=online.Wire.safe())
        url = reply.geturl()
        if tidy(url) is None:
            raise ValueError("not a web address")
        kind = (reply.headers.get_content_type() or "").lower()
        head = reply.read(4096)
        ending = kind_of(head, kind)
        if ending is None:
            if kind.startswith(("audio/", "video/")) and "mpegurl" not in kind and "scpls" not in kind or b"\0" in head[:512]:
                return "page"           # a kind of music the game can't play itself, but a browser can
            text = (head + reply.read(3_000_000)).decode(reply.headers.get_content_charset() or "utf-8", "replace")
            reply.close()
            found = digest(url, text)
            if found is None or hops < 1:
                return "page"
            self.title = self.title or found[0]
            return self.fetch(found[1], hops - 1)
        size = reply.headers.get("Content-Length")
        station = reply.headers.get("icy-name")
        self.title = self.title or clean(station) or name_of(self.url if is_audio(self.url) else url)
        if not size and ending == ".mp3" and any(k.lower().startswith("icy-") for k in reply.headers):
            self.reply, self.head = reply, head
            return "radio"
        path = os.path.join(folder(), f"{self.number}{ending}")
        got, begun = len(head), time.monotonic()
        with open(path, "wb") as f:
            f.write(head)
            while True:
                if self.stopped:
                    return "bad"
                bit = reply.read(65536)
                if not bit:
                    break
                f.write(bit)
                got += len(bit)
                if size and size.isdigit():
                    self.part = min(.99, got / max(1, int(size)))
                if got > BIGGEST or time.monotonic() - begun > 600:
                    raise ValueError("too big")
        reply.close()
        self.path = path
        return "ready"

    def give_up(self):
        self.stopped = True


RATES = {3: (44100, 48000, 32000), 2: (22050, 24000, 16000), 0: (11025, 12000, 8000)}
BITS = {True: (0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320),
        False: (0, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160)}


def frame(data, at):
    """(bytes, seconds) of the MP3 frame that starts at `at`, or None."""
    if len(data) < at + 4 or data[at] != 0xFF or data[at + 1] & 0xE6 != 0xE2:
        return None
    version, b = data[at + 1] >> 3 & 3, data[at + 2]
    if version == 1 or b >> 4 in (0, 15) or b >> 2 & 3 == 3:
        return None
    rate = RATES[version][b >> 2 & 3]
    size = (144 if version == 3 else 72) * BITS[version == 3][b >> 4] * 1000 // rate + (b >> 1 & 1)
    return size, (1152 if version == 3 else 576) / rate


class Radio(threading.Thread):
    """A station: takes the sound as it comes, in pieces of a few seconds, and lines them up one after another."""
    BEFORE = 6                          # frames repeated from the last piece, so that the joins can't be heard

    def __init__(self, reply, head):
        super().__init__(daemon=True)
        self.reply, self.data = reply, head
        self.pieces = queue.Queue(12)
        self.dead = self.stopped = self.paused = False
        self.loud = 1.0
        self.channel = None
        self.measured, self.recent, self.on_air = {}, [], (None, 0.0)
        self.begun = time.monotonic()
        self.start()

    def run(self):
        try:
            self.listen()
        except Exception as problem:
            self.why = problem
        self.dead = True
        try:
            self.reply.close()
        except Exception:
            pass

    def listen(self):
        frames, before, length = [], [], 0.0
        want = 2.5                      # seconds in a piece
        while not self.stopped:
            more = self.reply.read(4096)
            if not more:
                break
            self.data += more
            at = 0
            while True:
                f = frame(self.data, at)
                if f and at + f[0] + 2 > len(self.data):
                    break               # the rest of this one is still on its way
                if f and (at + f[0] + 4 > len(self.data) or frame(self.data, at + f[0])):
                    frames.append(self.data[at:at + f[0]])
                    length += f[1]
                    at += f[0]
                else:
                    at = self.data.find(b"\xff", at + 1)
                    if at < 0:
                        at = len(self.data)
                    if len(self.data) - at < 4:
                        break
            self.data = self.data[at:]
            if length >= want:
                self.piece(before + frames, length)
                before, frames, length = frames[-self.BEFORE:], [], 0.0

    def piece(self, frames, length):
        if self.stopped or not pygame.mixer.get_init():
            return
        rate, bits, channels = pygame.mixer.get_init()
        raw = pygame.mixer.Sound(io.BytesIO(b"".join(frames))).get_raw()
        keep = round(length * rate) * channels * abs(bits) // 8
        sound = pygame.mixer.Sound(buffer=raw[-keep:])
        if abs(bits) == 16:             # for the visualizers: how loud it is, compared with the last few pieces
            import beats
            self.recent = [*self.recent[-5:], beats.measure(raw[-keep:], rate, channels)]
            rows = [sum((p[i] for p in self.recent), []) for i in range(3)]
            table, last = beats.spread(rows), len(self.recent[-1][0])
            self.measured = dict([*self.measured.items()][-16:])
            self.measured[id(sound)] = [row[-last:] for row in table.rows]
        while not self.stopped:
            try:
                self.pieces.put(sound, timeout=.5)
                return
            except queue.Full:
                if self.paused:         # a station doesn't wait: carry on with what's on air now
                    try:
                        self.pieces.get_nowait()
                    except queue.Empty:
                        pass

    def tick(self):
        """Call often: keeps the next piece ready.  Returns False when the station has gone."""
        if self.paused:
            return True
        if self.channel is None:
            pygame.mixer.set_reserved(1)
            self.channel = pygame.mixer.Channel(0)
        c = self.channel
        if not c.get_busy() or c.get_queue() is None:
            if not c.get_busy() and self.pieces.qsize() < 2 and not self.dead:
                return time.monotonic() - self.begun < 25   # wait for a little in hand before starting
            try:
                sound = self.pieces.get_nowait()
            except queue.Empty:
                return c.get_busy() or not self.dead and time.monotonic() - self.begun < 25
            self.begun = time.monotonic()
            if c.get_busy():
                c.queue(sound)
            else:
                c.play(sound)
                c.set_volume(self.loud)
        return True

    def levels(self):
        """What the visualizers see: the levels of what is on air now."""
        import beats
        sound = self.channel and self.channel.get_sound()
        if sound is None or id(sound) not in self.measured:
            return None
        if self.on_air[0] != id(sound):
            self.on_air = id(sound), time.monotonic()
        return beats.Table(self.measured[id(sound)]).at(time.monotonic() - self.on_air[1])

    def loudness(self, v):
        self.loud = v
        if self.channel and pygame.mixer.get_init():
            self.channel.set_volume(v)

    def pause(self, on):
        self.paused = on
        self.begun = time.monotonic()
        if self.channel and pygame.mixer.get_init():
            (self.channel.pause if on else self.channel.unpause)()

    def stop(self):
        self.stopped = True
        if self.channel and pygame.mixer.get_init():
            self.channel.stop()
            pygame.mixer.set_reserved(0)


def phone_page(answer):
    """The same as Loader.fetch, for a page that the phone app fetched.  Returns (title, address) or None."""
    try:
        got = json.loads(answer)
        return digest(got["url"], got["text"])
    except (ValueError, KeyError, TypeError):
        return None
