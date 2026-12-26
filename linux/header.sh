#!/bin/sh
# Summer Riichi - self-installing Linux version.
#   sh SummerRiichi-linux.run              install (or update) and play
#   sh SummerRiichi-linux.run --no-start   install only
#   sh SummerRiichi-linux.run --uninstall  remove it again
# Installs for you only, inside ~/.local. No root or internet needed.
set -e
DATA="${XDG_DATA_HOME:-$HOME/.local/share}"
APP="$DATA/summer-riichi"
MENU="$DATA/applications/summer-riichi.desktop"
ICONS="$DATA/icons/hicolor"
BIN="$HOME/.local/bin/summer-riichi"

say() {
    echo "$1"
    # started by double-click: there is no terminal to read
    if [ ! -t 1 ] && command -v notify-send >/dev/null 2>&1; then
        notify-send "Summer Riichi" "$1" 2>/dev/null || true
    fi
}

refresh_menu() {
    command -v update-desktop-database >/dev/null 2>&1 && update-desktop-database "$DATA/applications" 2>/dev/null || true
    for k in kbuildsycoca6 kbuildsycoca5; do
        if command -v $k >/dev/null 2>&1; then $k >/dev/null 2>&1 || true; break; fi
    done
}

if [ "$1" = "--uninstall" ]; then
    rm -rf "$APP"
    rm -f "$MENU" "$BIN" "$ICONS/256x256/apps/summer-riichi.png" "$ICONS/512x512/apps/summer-riichi.png"
    refresh_menu
    say "Summer Riichi has been removed."
    exit 0
fi

if [ "$(uname -m)" != "x86_64" ]; then
    say "This version needs a 64-bit Intel or AMD computer."
    exit 1
fi

echo "Unpacking Summer Riichi..."
mkdir -p "$DATA/applications" "$ICONS/256x256/apps" "$ICONS/512x512/apps" "$HOME/.local/bin"
NEW="$APP.new"
trap 'rm -rf "$NEW"' EXIT
rm -rf "$NEW"
mkdir "$NEW"
if ! tail -n +@LINES@ "$0" | tar xzf - -C "$NEW" || [ ! -x "$NEW/game/SummerRiichi" ]; then
    say "The file looks damaged. Please download it again."
    exit 1
fi
rm -rf "$APP"
mv "$NEW" "$APP"

cp "$APP/icon-256.png" "$ICONS/256x256/apps/summer-riichi.png"
cp "$APP/icon-512.png" "$ICONS/512x512/apps/summer-riichi.png"
ln -sf "$APP/summer-riichi" "$BIN"
cat > "$MENU" <<EOF
[Desktop Entry]
Type=Application
Name=Summer Riichi
GenericName=Mahjong Game
Comment=Riichi mahjong, 90s anime style
Exec="$APP/summer-riichi"
Icon=summer-riichi
Terminal=false
Categories=Game;BoardGame;
Keywords=mahjong;riichi;anime;tiles;
StartupWMClass=summer-riichi
Actions=uninstall;

[Desktop Action uninstall]
Name=Uninstall Summer Riichi
Exec="$APP/uninstall.sh"
EOF
refresh_menu
say "Installed. Summer Riichi is in your app launcher, under Games."

if [ "$1" != "--no-start" ]; then
    if command -v setsid >/dev/null 2>&1; then
        setsid "$APP/summer-riichi" >/dev/null 2>&1 </dev/null &
    else
        "$APP/summer-riichi" >/dev/null 2>&1 </dev/null &
    fi
fi
exit 0
