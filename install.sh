#!/usr/bin/env bash
# Installs Summer Riichi from this folder and adds it to your app launcher.
#   bash install.sh               install or update
#   bash install.sh --uninstall   remove it
set -e
here="$(cd "$(dirname "$0")" && pwd)"
data="${XDG_DATA_HOME:-$HOME/.local/share}"
folder="$data/summer-riichi"
menu="$data/applications/summer-riichi.desktop"
icons="$data/icons/hicolor"
short="$HOME/.local/bin/summer-riichi"

refresh() {
    if command -v update-desktop-database >/dev/null; then update-desktop-database "$data/applications" || true; fi
    if command -v kbuildsycoca6 >/dev/null; then kbuildsycoca6 >/dev/null 2>&1 || true; fi
}

if [ "$1" = "--uninstall" ]; then
    rm -rf "$folder"
    rm -f "$menu" "$short" "$icons/256x256/apps/summer-riichi.png" "$icons/512x512/apps/summer-riichi.png"
    refresh
    echo "Summer Riichi has been removed."
    exit 0
fi

command -v python3 >/dev/null || { echo "Python is missing. On CachyOS: sudo pacman -S python"; exit 1; }

echo "Installing Summer Riichi..."
new="$folder.new"
trap 'rm -rf "$new"' EXIT
rm -rf "$new"
mkdir -p "$new/game" "$data/applications" "$icons/256x256/apps" "$icons/512x512/apps" "$HOME/.local/bin"
cp "$here"/*.py "$here/requirements.txt" "$new/game/"
cp -r "$here/art" "$here/tiles" "$here/fonts" "$here/gallery" "$here/outfits" "$here/shaders" "$here/scenes" "$here/splash" "$here/music" "$new/game/"
cp "$here/install.sh" "$new/install.sh"
python3 -m venv "$new/env"
"$new/env/bin/python" -m pip install --quiet --disable-pip-version-check --only-binary=:all: -r "$here/requirements.txt"
# only for the sharper upscaling; the game runs without it
"$new/env/bin/python" -m pip install --quiet --disable-pip-version-check --only-binary=:all: moderngl || echo "Upscaling (FSR, NIS) is not available on this computer."
cat > "$new/summer-riichi" <<'EOF'
#!/bin/sh
# the names let the desktop match the window to its launcher icon
export SDL_VIDEO_WAYLAND_WMCLASS=summer-riichi SDL_VIDEO_X11_WMCLASS=summer-riichi
app="$(dirname "$(readlink -f "$0")")"
exec "$app/env/bin/python" "$app/game/main.py" "$@"
EOF
chmod +x "$new/summer-riichi"
rm -rf "$folder"
mv "$new" "$folder"

install -m644 "$here/art/icon.png" "$icons/256x256/apps/summer-riichi.png"
install -m644 "$here/linux/icon-512.png" "$icons/512x512/apps/summer-riichi.png"
ln -sf "$folder/summer-riichi" "$short"
cat > "$menu" <<ENTRY
[Desktop Entry]
Type=Application
Name=Summer Riichi
GenericName=Mahjong Game
Comment=Riichi mahjong, 90s anime style
Exec="$folder/summer-riichi"
Icon=summer-riichi
Terminal=false
Categories=Game;BoardGame;
Keywords=mahjong;riichi;anime;tiles;
StartupWMClass=summer-riichi
Actions=uninstall;

[Desktop Action uninstall]
Name=Uninstall Summer Riichi
Exec=bash "$folder/install.sh" --uninstall
ENTRY
refresh
echo "Installed. Look for \"Summer Riichi\" in your app launcher."
case ":$PATH:" in
    *":$HOME/.local/bin:"*) echo "Or type this in a terminal: summer-riichi" ;;
    *) echo "Or run this in a terminal: ~/.local/bin/summer-riichi" ;;
esac
