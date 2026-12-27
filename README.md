# Summer Riichi

Riichi mahjong drawn like an early-90s TV anime. Play against three computer rivals, or online with friends. Created by **DethDatGamer A.K.A Jarron Person**, written in Python with pygame.

![Summer Riichi](gallery/1-cover.jpg)

## Preview

![Gameplay preview](media/preview.gif)

[Watch the full video](media/preview.mp4) (under a minute and a half, with sound)

| The table | Riichi! |
|---|---|
| ![The table](media/table.jpg) | ![Riichi cut-in](media/riichi.jpg) |

| Launcher with a live preview | Studio splash |
|---|---|
| ![Launcher](media/launcher.jpg) | ![Deth Media splash](media/splash.jpg) |

| Pick from 58 places | On Android |
|---|---|
| ![Places](media/places.jpg) | ![Phone version](media/phone.jpg) |

| 18 characters | Play online with friends |
|---|---|
| ![Pick a character](media/people.jpg) | ![An online table](media/online.jpg) |

| Lofi music, or your own | Outfits |
|---|---|
| ![Music player](media/music.jpg) | ![Characters and outfits](media/outfits.jpg) |

| Play with a controller | Settings, with 1920 x 1080 |
|---|---|
| ![Playing with a controller](media/controller.jpg) | ![Settings](media/settings.jpg) |

### Winning a hand

![The win screen, with the yaku and points](media/win.jpg)

### On iPhone and iPad

![Upright and sideways](media/iphone.jpg)

### Basketball and football tiles

![The HOOPS and GRIDIRON tile designs](media/sports-tiles.jpg)

The players, teams and jerseys are made up for this game.

### All 58 places

![All the places](media/all-places.jpg)

## About the game

- Full riichi rules: riichi, pon, chi, kan, furiten, dora, red fives and every standard yaku
- 18 characters, nine men and nine women, each with their own lines. Pick who you play as and who you play against
- Online games with one to three friends, using a six-digit code. Turn it on or off in Settings
- A coach that suggests a move and says why. Follow it every time and you'll finish first in about 6 games out of 10
- A 3D table: solid tiles in perspective, standing hands, shadows, and discards that fly in (or switch back to the flat view)
- A screen in the middle of the table with the round, tiles left, dora, everyone's points, bets, whose turn it is and the latest call. It turns red when somebody declares riichi
- An auto-play button in every kind of game, online too. It makes the coach's moves for you until you take over again
- Anime cut-ins, yellow subtitles and an episode card before every hand
- Short games (East only) or full games (East and South)
- 58 places to play, each with its own view, table and weather. Gardens and lakes, a bamboo forest, a coral reef, a volcano, a jazz club, a barbershop, a ramen alley, a space station, a candy kingdom and many more. Or a new one every hand
- A launcher screen where the game plays itself as a live preview
- A DETH MEDIA splash where a ninja summons the words at the moonlit pond
- 18 tile designs, including big easy-to-read numbers, and basketball and football sets where the game's own characters are the star players
- A wardrobe: 22 outfits in 12 colours for every character
- 23 original lofi tracks, plus a player for your own songs
- Play music from a link: a song, a radio station, a podcast feed or a page with music on it
- Play, pause and stop buttons on the screen in the middle of the table
- 30 visualizers on that screen, little moving scenes that follow the music
- Fills any screen from edge to edge: widescreen, ultrawide, tablets and phones, with no black bars
- On Android and iPhone, turn the phone any time, even in the middle of a hand: there's a layout for upright and one for sideways
- Plays with a game controller, mouse, keyboard or touch
- Volume, resolution (1920 x 1080 and up to 4K) and full screen settings
- AMD FSR 1 and NVIDIA Image Scaling for sharp big screens. Both run on AMD, Intel and NVIDIA graphics
- Speaker, 3D headphone and 5.1 surround sound, with a choice of output device
- Works on Linux, Windows, Android, iPhone and iPad. Everything except online games and music from links works without the internet

## Install on Linux

One command downloads the game and adds it to your app launcher. Run the same command again to update. Keep the `summer-riichi` folder it makes in your home folder.

**First time only:** install the tools. This example is for Arch and CachyOS.

```bash
sudo pacman -S --needed git python
```

**Summer Riichi**

```bash
test -d ~/summer-riichi/.git && git -C ~/summer-riichi pull || git clone --single-branch https://github.com/dethgaming589/summer-riichi.git ~/summer-riichi && bash ~/summer-riichi/install.sh
```

Then open it from your launcher, or type `summer-riichi`. If the command is not found, use `~/.local/bin/summer-riichi`. In fish, `fish_add_path ~/.local/bin` fixes it for good.

To remove it: `bash ~/summer-riichi/install.sh --uninstall`

## iPhone and iPad

**[Download SummerRiichi.ipa](https://github.com/dethgaming589/summer-riichi/raw/downloads/SummerRiichi.ipa)** (80 MB, for iOS 16.4 or later). To build it yourself, run `ios/build_ipa.sh`.

It isn't in the App Store, so it has to be signed with your own Apple ID when you install it. [Impactor](https://github.com/claration/Impactor) does that on Linux, Windows and Mac: connect the phone, choose the file and sign in. Then turn on Developer Mode in the phone's settings if it asks. With a free Apple ID, Apple makes the app stop after 7 days; install it again over the old one to carry on. This version is new and has been tested in WebKit, the engine iPhones use, but not yet on a real iPhone.

## Play from source

```
pip install pygame-ce moderngl
python main.py
```

`./run.sh` does the same with its own private copy of both. `moderngl` lets the graphics card draw the window and do the upscaling; the game runs without it. Needs Python 3.9 or newer.

## Controls

Click a tile to discard it and click the buttons to call or win.

| Key | Does |
| --- | --- |
| Space / Enter | Skip a cut-in, pass on a call, next hand |
| A | Auto-play on/off |
| H | Coach on/off |
| N | Auto-pass calls (you can still win) |
| Y | Yaku list |
| D | Next tile design |
| V | Next visualizer |
| P | Next place |
| O | Characters and outfits |
| S | Settings: volume, resolution, upscaling, 3D table |
| T | TV scanlines and grain on/off |
| M | Sound and music on/off |
| L | Next song |
| F11 | Full screen |

### Controller

Plug one in or pair it and press any button. Xbox, PlayStation, Switch and most other controllers work on Linux, Windows and Android, and the usual ones on iPhone. A bright frame shows what you're on. Button names below are for an Xbox controller; on others, use the button in the same place.

| Button | Does |
| --- | --- |
| Stick / D-pad | Move the highlight |
| A | Choose: discard, call, press a button |
| B | Back, or pass on a call |
| X | Riichi |
| Y | Yaku list |
| LB / RB | Turn pages. In a game: auto-pass calls / next song |
| Back / Select | Coach on/off |
| Start | Menu |

The arrow keys and Enter work the same way.

### Auto-play

Press **Auto-play** beside the table, or A on a keyboard. The computer makes your moves the way the coach would, and deals the next hand after a few seconds. Press it again to take over. It switches off when a new game starts. In an online game, the host still deals the next hand.

### Phone

![Upright and sideways](media/turning.jpg)

The game turns with your phone. To keep it one way, open Settings and change **SCREEN** from AUTOMATIC to UPRIGHT or SIDEWAYS. There's no resolution to choose: the picture is drawn at your screen's own size, and gets slightly softer by itself if the phone can't keep up.

Tap a tile to lift it, then tap it again to discard. Characters, tiles, places and settings are under Menu.

## Music

![Playing a link](media/link.jpg)

Open **Settings**, then **Music**. Choose LOFI, MY MUSIC or BOTH, set the music volume, pick a song from the list, or turn on shuffle.

**Your own songs on Linux and Windows:** drag songs or a whole folder onto the game window. Or press ADD MY SONGS and put them in the folder that opens (`Summer Riichi` inside your music folder). Single songs you drag in are copied there. A folder you drag in is used where it is.

**Your own songs on Android and iPhone:** press ADD MY SONGS and pick them. The app keeps its own copies, so remove a song with the X beside it to get the space back.

MP3, OGG, OPUS, FLAC and WAV work. On iPhone, choose MP3, M4A or WAV. Songs from streaming apps like Spotify are locked and won't play. Your songs stay on your device.

**Music from a link:** press PLAY A LINK, paste the address and press PLAY. On a computer you can also drag a link from your browser onto the window. These work:

- a song file (MP3, OGG, OPUS, FLAC or WAV; phones play M4A too)
- an internet radio station that sends MP3 (phones can play other kinds too), or its .m3u or .pls playlist
- a podcast feed, which plays the first episode in it
- a web page that has music on it for anyone to play

Links that work are kept with your songs; X takes one out. YouTube, Spotify, Apple Music, SoundCloud and sites like them only play in their own page or app, so the game opens those in your browser and stops its own music. You play and stop them there. Phones only open secure (https) links.

**In a game:** the screen in the middle of the table has a play/pause button and a stop button.

### Visualizers

![The 30 visualizers](media/visualizers.jpg)

Thirty moving scenes play on the screen in the middle of the table: a boombox, a koi pond, a night train, a dance crew and more. A new one comes up every 30 seconds. To pick one, or turn them off, open **Music** and press **VISUALIZER**. In a game, V changes to the next one. Tap or click the top of the screen to hide the round's details and see the whole scene.

They follow the music that's playing: the game's own tracks, your songs and, on computers, radio stations. For links on phones the scenes move to a steady made-up beat, because the phone doesn't let the game listen in.

## Playing online

1. Open **Settings** and switch **ONLINE** on. **PLAY ONLINE** appears on the title screen.
2. One player chooses **HOST A GAME** and tells the others the six-digit code.
3. The others choose **JOIN A GAME** and type it in. Linux, Windows, Android and iPhone can all play together.
4. The host starts the game whenever they like. The computer plays any empty seats.

You have 40 seconds for each move, then the computer makes it for you. If somebody leaves or loses their connection, the computer plays for them; they can type the code again to take their seat back. If the host leaves, the game ends. Everyone needs the same version of the game.

**What gets sent:** the moves, and which character and outfit you picked. No name, no account, no chat. Games pass through a free public relay run by HiveMQ or EMQX, which can see your internet address, as any server can. Everything after the first hello is encrypted between the host and each guest, and guests are only sent tiles they're allowed to see. The host's own game deals the tiles, so play with people you trust. Anyone who guesses the code can join, so share it only with friends.

**With ONLINE off** the game makes no connections, unless you play music from a link. Then it connects to that site, like a browser would.

**Your own relay:** the free relays are public test servers, so they can be busy or down. Any MQTT server works instead. Close the game and add `"online_server": "mqtts://your.server:8883"` to its settings file: `~/.config/summer-riichi.json` on Linux, `%APPDATA%\summer-riichi.json` on Windows. Everybody at the table needs the same line.

## Characters

| | Men | Women |
|---|---|---|
| Black and mixed | Marcus, Goro, Julian, Terrence, Andre, Dante | Reika, Kaede, Maya, Imani, Nia, Simone |
| Filipino | Miguel, Ramon, Paolo | Amihan, Ligaya, Tala |

## Rules used

25,000 points each, 30,000 needed to finish. Red fives, open tanyao, ippatsu, ura and kan dora,
multiple ron, nagashi mangan, abortive draws. The game ends if someone drops below zero.
Several yakuman can add up, but there are no double yakuman for special waits.
Not included: pao (liability payments), and ron on a closed kan for thirteen orphans.

## About the source code

About 9,800 lines of Python. The rules know nothing about the graphics, so the game can be tested or changed without opening a window.

```
rules.py  ->  engine.py  ->  main.py  ->  phone.py, tall.py
 scoring       the game       window       phone layout
                  ^
                ai.py  (rivals and coach)
```

| File | What it does |
|---|---|
| `rules.py` | Tiles, how far a hand is from winning, yaku, fu and points |
| `engine.py` | Deals and runs a game: turns, calls, furiten, draws and payments |
| `ai.py` | The computer players and the coach. They only use what a real player could see. `SLIPS` sets how often rivals make a mistake |
| `main.py` | The window: drawing, sounds, buttons, cut-ins and the menu |
| `online.py` | Online games: the relay connection, encryption, rooms, and what each player is sent |
| `music.py` | The music player: the lofi tracks and your own songs |
| `visuals.py` | The 30 visualizers. Each one is a short function, so it's easy to add your own |
| `beats.py`, `levels.py` | How loud the music is at every moment, for the visualizers |
| `links.py` | Playing music from a link: finding the song on a page, downloading it, and radio stations |
| `pads.py` | Game controllers |
| `phone.py` | The phone version held sideways, and how it adapts to any screen. Run it on a computer to preview it |
| `tall.py` | The same screens for a phone held upright |
| `scenery.py` | The places and what's in the air there: petals, snow, rain, fireflies, bubbles, sparks and fireworks |
| `splash.py` | The DETH MEDIA card: the ninja, the dragon and the monk |
| `table3d.py` | The 3D table: a tilted camera and solid tiles, drawn with plain pygame |
| `upscale.py`, `shaders/` | FSR 1 and NVIDIA Image Scaling on the graphics card |
| `wardrobe.py` | The characters, outfits, colours and who sits where at the start |
| `yaku.py` | English yaku names and descriptions |
| `install.sh` | Installs the game on Linux and adds it to the app launcher |
| `run.sh` | Plays from this folder without installing |
| `linux/` | Builds `SummerRiichi-linux.run`, a single self-installing file |
| `mobile/` | The Android app and its build script, and the page that both phone apps run |
| `ios/` | The iPhone and iPad app, and a script that builds it without a Mac |
| `film/` | The launcher's preview, filmed for phones |
| `art/`, `tiles/`, `fonts/`, `gallery/`, `outfits/`, `scenes/`, `splash/` | Pictures and fonts used in the game |
| `music/` | The 23 lofi tracks |
| `media/` | The preview pictures and video on this page |

**How a game runs:** `Game.run()` in `engine.py` pauses whenever somebody has to choose, and hands out a list of legal moves. The window answers for you and `ai.py` answers for the rivals, so everyone plays by the same rules.

**How online games work:** the host's game runs exactly as it does offline. After every move, `online.py` sends each guest the table as seen from their seat, and a guest's move is checked against the list of legal moves before it's used. The connection is a small MQTT client written with Python's standard library.

**How hard it is:** the coach and the rivals think the same way, but rivals make a poor choice about 3 times in 10. In 1,400 simulated short games, always following the coach came first 61% of the time. Nobody's tiles are fixed. Raise `SLIPS` in `ai.py` for an easier game, or set it to 0 for the hardest.

**How the sounds work:** apart from the music there are no sound files. `main.py` makes every effect from simple waves when the game starts, then places it on the side of the table it came from. The surround and headphone mixes are the game's own; it does not contain any Dolby software.

**How the Android version works:** the same Python code runs inside the app with Pyodide. `mobile/pygame_shim.py` stands in for pygame and draws on the phone's own graphics.

**How the iPhone version works:** the same page as on Android, in a small app written in Objective-C (`ios/main.m`). `ios/build_ipa.sh` builds it with clang and lld, so it works on Linux too. The music is converted to M4A on the way, because older iPhones can't play OGG.

**How the 3D works:** `table3d.py` keeps every tile as a box in table coordinates and works out where its corners land on the screen. Tiles that aren't moving are drawn once and reused, so it stays light. Change `camera` in `main.py` to tilt or zoom the view.

**How the places work:** each new place in `scenes/` is only two paintings, a view and the ground seen from above. `lay_table` in `main.py` tilts the ground to match the table, lays the table on top and tints it with that place's light. That keeps all 58 to about 15 MB. To add one, save `name_title.webp` (1280 x 960), `name_ground.webp` (1280 x 800) and `name_small.webp` (400 x 225), then add a line to `PLACES` in `scenery.py`.

**How the launcher preview works:** on a computer it isn't a video file. `Demo` in `main.py` runs a second, silent copy of the game that the computer plays, so it always matches the real thing. Phones play a short film of it instead, made by `mobile/make_film.py`, because drawing a second game is too much for many of them.

**How it fills the screen:** everything important sits on a 1280 x 960 stage. `fit()` in `main.py` adds as much garden around it as the window needs and moves the side panels out to the edges, so nothing is squashed.

**How upscaling works on Linux and Windows:** the game paints itself 960 lines high and the graphics card enlarges it. The two shaders come from AMD's and NVIDIA's own source code. DLSS and XeSS aren't included: they are closed source and need motion data from a 3D engine.

**Easy things to change:** `PEOPLE` in `wardrobe.py` holds the character names and card colours. `LINES` and `TITLES` near the top of `main.py` hold what they say and the episode titles.

**Windows build:**

```
pyinstaller --onefile --windowed --name SummerRiichi --icon icon.ico --add-data "art;art" --add-data "tiles;tiles" --add-data "fonts;fonts" --add-data "gallery;gallery" --add-data "outfits;outfits" --add-data "shaders;shaders" --add-data "scenes;scenes" --add-data "splash;splash" --add-data "music;music" --hidden-import glcontext --hidden-import pygame._sdl2.controller main.py
```

## Credits

Created by DethDatGamer A.K.A Jarron Person.

Music: 23 tracks composed in code for this game, no samples used.
Tile pictures: FluffyStuff, riichi-mahjong-tiles (public domain, CC0).
AMD FidelityFX Super Resolution 1.0 and NVIDIA Image Scaling 1.0.3 (MIT licences, in `shaders/`).
OpenGL from Python: moderngl (MIT).
The Android and iPhone apps run Python with Pyodide (MPL 2.0).
Fonts: Dela Gothic One and M PLUS Rounded 1c (SIL Open Font License, in `fonts/`).
