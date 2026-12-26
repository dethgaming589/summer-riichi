#!/bin/sh
# Builds SummerRiichi-linux.run. Needs Python with pygame-ce and pyinstaller.
set -e
cd "$(dirname "$0")/.."
unset LD_PRELOAD LD_LIBRARY_PATH
OUT=$(mktemp -d)
python3 -m PyInstaller --noconfirm --clean --onedir --windowed --name SummerRiichi \
    --add-data "$PWD/art:art" --add-data "$PWD/tiles:tiles" --add-data "$PWD/fonts:fonts" --add-data "$PWD/gallery:gallery" --add-data "$PWD/outfits:outfits" --add-data "$PWD/shaders:shaders" --add-data "$PWD/scenes:scenes" --add-data "$PWD/splash:splash" --add-data "$PWD/music:music" --hidden-import glcontext --hidden-import pygame._sdl2.controller \
    --exclude-module numpy --exclude-module tkinter --exclude-module PIL --exclude-module cv2 \
    --distpath "$OUT/dist" --workpath "$OUT/work" --specpath "$OUT" main.py
P="$OUT/payload"
mkdir "$P"
mv "$OUT/dist/SummerRiichi" "$P/game"
rm -f "$P"/game/_internal/art/*_phone.png "$P"/game/_internal/scenes/*_phone.jpg "$P"/game/_internal/scenes/*_phone.webp
# these must come from the player's own system, or graphics drivers can fail
rm -f "$P"/game/_internal/libstdc++.so* "$P"/game/_internal/libgcc_s.so* "$P"/game/_internal/libz.so*
# libraries this computer forces into every program don't belong in the game
for f in $(cat /etc/ld.so.preload 2>/dev/null); do rm -f "$P/game/_internal/$(basename "$f")"; done
cat > "$P/summer-riichi" <<'EOF'
#!/bin/sh
# the names let the desktop match the window to its launcher icon
export SDL_VIDEO_WAYLAND_WMCLASS=summer-riichi SDL_VIDEO_X11_WMCLASS=summer-riichi
exec "$(dirname "$(readlink -f "$0")")/game/SummerRiichi" "$@"
EOF
sed '/^if \[ "\$(uname/,$d' linux/header.sh | sed 's/^if \[ "\$1" = "--uninstall" \]; then/if true; then/' > "$P/uninstall.sh"
chmod +x "$P/summer-riichi" "$P/uninstall.sh"
python3 -c "
import os; os.environ['SDL_VIDEODRIVER'] = 'dummy'
import pygame
im = pygame.image.load('art/icon.png')
pygame.image.save(im, '$P/icon-256.png')
pygame.image.save(pygame.image.load('linux/icon-512.png'), '$P/icon-512.png')"
N=$(($(wc -l < linux/header.sh) + 1))
sed "s/@LINES@/$N/" linux/header.sh > SummerRiichi-linux.run
tar czf - -C "$P" . >> SummerRiichi-linux.run
chmod +x SummerRiichi-linux.run
rm -rf "$OUT"
echo "Built SummerRiichi-linux.run"
