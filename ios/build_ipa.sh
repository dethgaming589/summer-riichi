#!/bin/sh
# Builds SummerRiichi.ipa for iPhone and iPad, on Linux: no Mac needed.
# Needs: clang and lld (version 16 or later), node/npm, python3 with Pillow, ffmpeg, zip.
# The app isn't signed: the tool that installs it (Impactor, Sideloadly, AltStore...) signs it with your Apple ID.
set -e
cd "$(dirname "$0")"
VERSION=$(sed -n 's/^VERSION = "\([^"]*\)".*/\1/p' ../main.py)
rm -rf out; mkdir -p out/lib out/Payload/SummerRiichi.app
APP=out/Payload/SummerRiichi.app
../mobile/web.sh "$PWD/$APP/web"
# iPhones before iOS 18.4 can't play .ogg
for f in "$APP"/web/game/music/*.ogg; do
    ffmpeg -v error -nostdin -i "$f" -vn -map_metadata -1 -c:a aac -b:a 96k -movflags +faststart "${f%.ogg}.m4a"; rm "$f"
done
sed "s/>VERSION</>$VERSION</" Info.plist > $APP/Info.plist
printf 'APPL????' > $APP/PkgInfo
python3 - "$APP" <<'P'
import sys
from PIL import Image
back, front = (Image.open(f"../mobile/res/drawable-xxxhdpi/icon_{n}.png").convert("RGBA") for n in ("back", "front"))
back.alpha_composite(front)
edge = back.width // 6                      # Android keeps this much around the picture for its own shapes
icon = back.crop((edge, edge, back.width - edge, back.height - edge)).convert("RGB")
for name, size in (("60x60@2x", 120), ("60x60@3x", 180), ("76x76@2x~ipad", 152), ("83.5x83.5@2x~ipad", 167)):
    icon.resize((size, size), Image.LANCZOS).save(f"{sys.argv[1]}/Icon{name}.png")
P
# the names of the phone's own libraries, for the linker; the phone finds what the app uses in them when it starts
LIBS=
for lib in /usr/lib/libSystem.B.dylib /usr/lib/libobjc.A.dylib CoreFoundation Foundation UIKit WebKit; do
    case $lib in /*) path=$lib;; *) path=/System/Library/Frameworks/$lib.framework/$lib;; esac
    stub=out/lib/$(basename $lib .dylib).tbd
    printf -- "--- !tapi-tbd\ntbd-version: 4\ntargets: [ arm64-ios ]\ninstall-name: '%s'\n...\n" "$path" > $stub
    LIBS="$LIBS $stub"
done
clang -target arm64-apple-ios16.4 -Os -fobjc-arc -fblocks -fno-stack-protector -Wall -Wno-objc-root-class -c main.m -o out/main.o
LD=$(command -v ld64.lld || ls /usr/lib/llvm-*/bin/ld64.lld | tail -1)
"$LD" -arch arm64 -platform_version ios 16.4 17.0 -undefined dynamic_lookup -fixup_chains -adhoc_codesign -dead_strip \
    -o $APP/SummerRiichi out/main.o $LIBS
chmod 755 $APP/SummerRiichi
(cd out && zip -qr -X ../../SummerRiichi.ipa Payload)
rm -rf out
echo "Built SummerRiichi.ipa"
