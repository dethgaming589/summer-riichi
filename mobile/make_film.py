#!/usr/bin/env python3
"""Films the launcher's preview for the Android app, upright and sideways.

A phone plays a small film far more easily than it draws a second game.
Needs ffmpeg.  Run again when the look of the game changes:  python mobile/make_film.py
"""
import os
import subprocess
import sys

os.environ.update(SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy")
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import pygame
import main
import phone

FPS = 20
for name, shape, size in (("wide", (1280, 592, 0, 0), (960, 444)), ("tall", (720, 1560, 0, 0), (480, 1040))):
    phone.PhoneApp.window_shape = lambda self: shape
    app = phone.PhoneApp(seed=1, headless=True)
    app.now = 1.0
    demo = main.Demo(app)
    out = os.path.join(HERE, "film", name)
    film = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % size,
                             "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-profile:v", "main", "-crf", "29",
                             "-preset", "slow", "-g", "40", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out + ".mp4"],
                            stdin=subprocess.PIPE)
    now = app.now
    for part, (length, *_) in enumerate(demo.REEL):
        demo.start = -99                # every part starts on its own frame, so captions can follow the clock
        for i in range(round(length * FPS)):
            app.music.on, app.music.started, app.music.current = True, True, app.music.songs()[0]
            app.music.since = now       # so that the visualizers move to a song
            if i:
                demo.start = begun
            demo.last = now - 1 / FPS
            shown = demo.picture(now, size)
            begun = demo.start
            film.stdin.write(pygame.image.tobytes(shown, "RGB"))
            if part == 0 and i == 20:
                pygame.image.save(shown, out + ".jpg")
            now += 1 / FPS
    film.stdin.close()
    if film.wait():
        sys.exit("ffmpeg failed")
    if os.path.getsize(out + ".mp4") > 2_000_000:     # WebKit was seen to stumble over films above 2 MB
        sys.exit(name + ".mp4 is over 2 MB: raise -crf a little")
    print(name, "done")
