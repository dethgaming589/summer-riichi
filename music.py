"""The music player: 23 lofi tracks that come with the game, and the player's own songs.

On a computer your songs live in a folder; on a phone the app keeps copies of the ones you add."""
import os
import random
import re
import shutil
import subprocess
import sys

import pygame

import links

SONGS = ["First Tile of Summer", "Lily Pond Rain", "Thirteen Orphans Cafe", "Moonlit Pond", "Paper Lanterns",
         "Sunset Discard", "Cherry Blossom Wait", "Maple Temple Steps", "Snow on the Veranda", "Rooftop Neon",
         "One Away", "Green Tea, East Round", "Goro's Old Records", "Reika's Umbrella", "Kaede's Cicadas",
         "Julian's Headphones", "Maya's Daydream", "Marcus Walks Home", "Red Dragon Lullaby", "Ninja Tea Break",
         "Last Train, South Round", "Night Market", "Good Hand, Good Night"]
SOURCES = [("lofi", "LOFI"), ("mine", "MY MUSIC"), ("both", "BOTH")]
KINDS = (".mp3", ".ogg", ".oga", ".opus", ".flac", ".wav")
FOLDER = "Summer Riichi"


def file_name(number):
    """05-paper-lanterns.ogg"""
    words = "".join(c for c in SONGS[number].lower().replace(" ", "-") if c.isalnum() or c == "-")
    return f"{number + 1:02d}-{words}.ogg"


def music_home():
    """Where this computer keeps music."""
    home = os.path.expanduser("~")
    if os.name != "nt":
        try:                            # Linux desktops can name the folder in any language
            found = subprocess.run(["xdg-user-dir", "MUSIC"], capture_output=True, text=True, timeout=3,
                                   env=clean_env()).stdout.strip()
            if found and os.path.isdir(found) and os.path.realpath(found) != os.path.realpath(home):
                return found
        except (OSError, subprocess.SubprocessError):
            pass
    return os.path.join(home, "Music")


def clean_env():
    """The packaged game brings its own libraries; other programs must not pick them up."""
    env = dict(os.environ)
    for name in ("LD_LIBRARY_PATH", "LD_PRELOAD"):
        before = env.pop(name + "_ORIG", None)
        if before:
            env[name] = before
        elif getattr(sys, "frozen", False):
            env.pop(name, None)
    return env


class Music:
    """Plays one song after another.  `folder` is where the game's own tracks are."""

    def __init__(self, folder, settings):
        self.folder = folder
        self.phone = getattr(pygame, "songs", None)     # the Android app plays music itself
        pick = lambda name, test, other: settings[name] if test(settings.get(name)) else other
        self.on = settings.get("music") is not False
        self.volume = pick("music_volume", lambda v: isinstance(v, (int, float)) and 0 <= v <= 1, .5)
        self.source = pick("music_from", lambda v: v in dict(SOURCES), "lofi")
        self.shuffle = settings.get("shuffle") is True
        self.home = pick("music_folder", lambda v: isinstance(v, str) and os.path.isdir(v), None)
        self.master = 1.0               # the main volume, which music follows too
        self.mine = []                  # [(title, path)]
        self.current = None             # (title, where it is)
        self.started = False
        self.since = 0.0                # how long this song has been playing
        self.bad = set()                # files that wouldn't play
        self.paused = False
        saved = settings.get("links")   # songs added with a link: [title, address]
        self.links = [(links.clean(s[0]) or "Link", s[1]) for s in (saved if isinstance(saved, list) else ())
                      if isinstance(s, (list, tuple)) and len(s) == 2 and isinstance(s[1], str) and links.tidy(s[1]) == s[1]][:50]
        self.loader = self.radio = None
        self.asked = None               # the link somebody just asked for, while it's being fetched
        self.found = {}                 # links that turned out to be pages: where their music is
        self.message = ""
        self.changed = -99.0            # when the song last changed, for the note on screen
        self.look_for_songs()

    # ------------------------------------------------------------ the list
    def my_folder(self):
        if self.home is None:
            self.home = os.path.join(music_home(), FOLDER)
        return self.home

    def look_for_songs(self):
        """Reads the list of your own songs again."""
        if self.phone:
            self.mine = [(title, f"mine:{key}") for key, title in self.phone.mine()]
            return
        found = []
        if self.home or self.source != "lofi" or self.started:
            for where, folders, files in os.walk(self.my_folder()):
                folders.sort()
                for f in sorted(files, key=str.lower):
                    if f.lower().endswith(KINDS) and not f.startswith("."):
                        found.append((os.path.splitext(f)[0], os.path.join(where, f)))
                if len(found) > 2000:
                    break
        self.mine = found[:2000]

    def songs(self):
        lofi = [(title, os.path.join(self.folder, file_name(i))) for i, title in enumerate(SONGS)]
        mine = self.links + self.mine
        return {"lofi": lofi, "mine": mine, "both": lofi + mine}[self.source]

    def own(self, song):
        return song in self.links or song in self.mine

    # ------------------------------------------------------------- playing
    def play(self, song, now=0.0, at=0.0):
        """Starts a song.  Returns False if the file can't be played."""
        ready = self.loader if self.loader and self.loader.url == song[1] and self.loader.state == "ready" else None
        self.hush(keep=ready)
        self.paused = False
        self.asked = self.asked if self.asked == song[1] else None
        if self.is_link(song) and not self.phone and not ready:
            if not pygame.mixer.get_init():
                return False
            pygame.mixer.music.stop()
            self.loader = links.Loader(song[1])     # tick carries on when it has arrived
            if song != self.current:
                self.changed = now
            self.message = f"Opening {song[0]}..."
            self.current, self.started, self.since = song, True, 0.0
            return True
        try:
            if self.phone:
                self.phone.play(self.found.get(song[1], song[1]) if self.is_link(song) or song[1].startswith("mine:")
                                else os.path.basename(song[1]))
            else:
                if not pygame.mixer.get_init():
                    return False
                pygame.mixer.music.load(ready.path if ready else song[1])
                try:
                    pygame.mixer.music.play(start=at)
                except pygame.error:    # some kinds of file can't start in the middle
                    at = 0.0
                    pygame.mixer.music.play()
        except (pygame.error, OSError):     # not really music, or the file is gone
            self.bad.add(song[1])
            self.message = f"Can't play {song[0]}"
            return False
        if song != self.current:
            self.changed = now
        self.message = ""
        self.current, self.started, self.since = song, True, at
        self.set_loudness()
        return True

    def step(self, way, now=0.0):
        """The next song (way = 1) or the one before (way = -1)."""
        songs = [s for s in self.songs() if s[1] not in self.bad]
        if not songs:
            self.stop()
            return
        at = songs.index(self.current) if self.current in songs else (-1 if way > 0 else 0)
        if self.shuffle and len(songs) > 1:
            at = random.choice([i for i in range(len(songs)) if i != at]) - way
        for i in range(len(songs)):     # skips files that turn out not to play
            if self.play(songs[(at + way * (i + 1)) % len(songs)], now):
                return
        self.stop()

    def hush(self, keep=None):
        """Lets go of a link that is loading or a station that is playing."""
        if self.radio:
            self.radio.stop()
            self.radio = None
        if self.loader and self.loader is not keep:
            self.loader.give_up()
            self.loader = None

    def stop(self):
        self.hush()
        self.started, self.current, self.paused = False, None, False
        if self.phone:
            self.phone.stop()
        elif pygame.mixer.get_init():
            pygame.mixer.music.stop()

    def resume(self):
        """After the sound system has been restarted, carries on where the song was."""
        if self.on and self.current and not self.phone:
            paused = self.paused
            self.play(self.current, self.changed, self.since)
            if paused:
                self.pause()

    # ---------------------------------------------------- play, pause, stop
    def playing(self):
        return self.on and self.started and not self.paused

    def pause(self):
        if not self.playing() or self.loader and self.loader.state == "loading":
            return
        self.paused = True
        if self.phone:
            self.phone.pause()
        elif self.radio:
            self.radio.pause(True)
        elif pygame.mixer.get_init():
            pygame.mixer.music.pause()

    def play_pause(self, now=0.0):
        """The button on the table: pauses, carries on, or starts the music."""
        if self.playing():
            self.pause()
        elif self.on and self.started and self.paused:
            self.paused = False
            if self.phone:
                self.phone.carry_on()
            elif self.radio:
                self.radio.pause(False)
            elif pygame.mixer.get_init():
                pygame.mixer.music.unpause()
        else:
            self.switch(True, now)

    def set_loudness(self):
        loud = self.volume * self.master
        if self.phone:
            self.phone.loudness(loud)
        elif self.radio:
            self.radio.loudness(loud)
        elif pygame.mixer.get_init():
            pygame.mixer.music.set_volume(loud)

    def ended(self):
        if self.phone:
            return self.phone.state() == "ended"
        return bool(pygame.mixer.get_init()) and not pygame.mixer.music.get_busy()

    def tick(self, now, step):
        """Call this all the time: it starts the next song when one ends.
        Returns True if there is something new to remember."""
        news = self.phone.fresh() if self.phone else 0
        if news:                        # 1: the list was read or changed, 2 and up: songs were added
            self.look_for_songs()
            if news > 1 and len(self.mine) >= news - 1:
                self.on = True
                self.source = "both" if self.source == "lofi" else self.source
                self.play(self.mine[1 - news], now)
                self.message = f"{len(self.mine)} of your songs are ready"
                return True
        if self.phone:
            typed = self.phone.typed()
            if typed:
                self.add_link(typed, now)
                return True
        if not self.on:
            return
        if self.phone and self.asked:
            return self.phone_link(now)
        if self.loader and not self.radio and not self.loader.used:
            return self.follow(now)
        if self.radio:
            if not self.radio.tick():
                name = self.current[0]
                self.bad.add(self.current[1])
                self.step(1, now)
                self.message = f"{name} has gone quiet"
            return
        if self.paused:
            return
        if self.phone and self.started and self.phone.state() == "bad":
            name = self.current[0]
            self.bad.add(self.current[1])
            self.step(1, now)
            self.message = f"Can't play {name}"
            return
        self.since += step
        if not self.started:
            if self.since > .5:         # with nothing to play, look again twice a second
                self.since = 0.0
                self.step(1, now)
        elif self.since > 1 and self.ended():
            self.step(1, now)

    def switch(self, on, now=0.0):
        self.on = on
        if on:
            self.step(1, now) if self.current is None else self.play(self.current, now)
        else:
            keep = self.current
            self.stop()
            self.current = keep

    # --------------------------------------------------------------- links
    @staticmethod
    def is_link(song):
        return song[1].startswith(("http://", "https://"))

    def add_link(self, text, now=0.0):
        """Plays the link somebody typed.  Returns False if it isn't one."""
        url = links.tidy(text)
        if url is None:
            self.message = "That isn't a link. It should look like https://site.com/song.mp3"
            return False
        if self.phone and url.lower().startswith("http://"):
            url = "https://" + url[7:]  # phones only open secure addresses
        if links.own_player(url):
            self.open_there(url)
            return True
        song = next((s for s in self.links if s[1] == url), (links.name_of(url), url))
        self.on, self.asked = True, url
        self.bad.discard(url)
        self.found.pop(url, None)
        self.play(song, now)
        self.message = f"Opening {song[0]}..."
        return True

    def keep_link(self, title):
        """The link works: it joins your songs."""
        song = title or self.current[0], self.current[1]
        self.links = [song] + [s for s in self.links if s[1] != song[1]][:49]
        self.current, self.asked = song, None
        if self.source == "lofi":
            self.source = "both"
        self.message = f"Playing {song[0]}"

    def forget_link(self, song):
        self.links = [s for s in self.links if s[1] != song[1]]

    def open_there(self, url):
        """A site that plays its music itself: opens it in the browser, and the game goes quiet."""
        self.asked = None
        self.switch(False)
        if self.current and self.current[1] == url:
            self.current = None
        try:
            if self.phone:
                self.phone.open(url)
            elif os.name == "nt":
                os.startfile(url)
            else:
                subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", url], env=clean_env(),
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
            self.message = "Opened in your browser. Play and stop it there."
        except OSError:
            self.message = "Open that link in your browser to play it"

    def follow(self, now):
        """A link is being fetched: starts it when it's here.  Returns True if there is something to remember."""
        it, song = self.loader, self.current
        asked = self.asked == song[1]
        if it.state == "loading":
            if it.part:
                self.message = f"Loading {round(it.part * 100)}%"
            return
        it.used = True
        if it.state == "ready" and self.play(song, now):
            pass
        elif it.state == "radio":
            self.radio = links.Radio(it.reply, it.head)
            self.set_loudness()
        elif it.state == "page" and asked:
            self.open_there(song[1])
            return True
        else:                           # not there, or no longer music
            self.bad.add(song[1])
            self.asked = None
            self.step(1, now)
            self.message = f"Couldn't open {song[0]}"
            return
        if asked:
            self.keep_link(it.title)
        self.message = f"Playing {self.current[0]}"
        return asked

    def phone_link(self, now):
        """The same on a phone, where the app does the fetching."""
        state, url = self.phone.state(), self.asked
        if state == "playing":
            self.keep_link(None if url not in self.found else self.current[0])
            return True
        if state != "bad":
            return
        if url in self.found:           # even the music on that page wouldn't play
            self.open_there(url)
            return True
        answer = self.phone.page(url)   # not music itself, so look at what the page offers
        if answer is None:
            return
        found = links.phone_page(answer)
        if found:                       # phones only open secure addresses
            found = found[0], re.sub("^http:", "https:", found[1])
        if found is None:
            self.open_there(url)
            return True
        self.found[url] = found[1]
        self.current = found[0], url
        self.phone.play(found[1])

    def choose_source(self, source, now=0.0):
        self.source = source
        self.look_for_songs()
        self.message = ""
        if self.on and self.current not in self.songs():
            self.step(1, now)

    # ----------------------------------------------------- your own songs
    def add(self):
        """Opens the folder for your songs, or the phone's file picker."""
        if self.phone:
            self.phone.pick()
            return
        folder = self.my_folder()
        try:
            os.makedirs(folder, exist_ok=True)
            if os.name == "nt":
                os.startfile(folder)
            else:
                subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", folder], env=clean_env(),
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
            self.message = "Put your songs in the folder that opened"
        except OSError:
            self.message = "Put your songs in the folder shown here"

    def dropped(self, path, now=0.0):
        """Something was dragged onto the window: a song is copied in, a folder is used as it is."""
        try:
            if os.path.isdir(path):
                self.home = path
            elif path.lower().endswith(KINDS):
                os.makedirs(self.my_folder(), exist_ok=True)
                target = os.path.join(self.my_folder(), os.path.basename(path))
                if os.path.realpath(path) != os.path.realpath(target):
                    shutil.copyfile(path, target)
            else:
                self.message = "That kind of file isn't music"
                return False
        except OSError:
            self.message = "That couldn't be copied"
            return False
        if self.source == "lofi":
            self.source = "both"
        self.on = True
        self.look_for_songs()
        name = os.path.basename(path)
        hit = [s for s in self.mine if os.path.basename(s[1]) == name] or self.mine[:1]
        if hit:
            self.bad.discard(hit[0][1])
            self.play(hit[0], now)
        self.message = self.message or (f"{len(self.mine)} of your songs are ready" if self.mine else "No songs in that folder")
        return True

    def saved(self):
        """What to remember for next time."""
        return dict(music=self.on, music_volume=self.volume, music_from=self.source, shuffle=self.shuffle,
                    music_folder=self.home, links=[list(s) for s in self.links])
