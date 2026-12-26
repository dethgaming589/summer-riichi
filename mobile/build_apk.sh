#!/bin/sh
# Builds SummerRiichi.apk. Needs: node/npm, a JDK, and Android's aapt, zipalign,
# apksigner and dx (on Ubuntu: aapt zipalign apksigner dalvik-exchange libandroid-23-java).
#   KEYSTORE=/path/to/your.keystore KEYPASS=its-password ./build_apk.sh
set -e
cd "$(dirname "$0")"
: "${ANDROID_JAR:=/usr/lib/android-sdk/platforms/android-23/android.jar}"
: "${KEYSTORE:?Set KEYSTORE to your signing key file}"
: "${KEYPASS:?Set KEYPASS to the password of your signing key}"
rm -rf out; mkdir -p out/cls out/assets/web/game out/assets/web/pyodide
WEB=out/assets/web; G=$WEB/game
(cd out && npm pack --silent pyodide@0.27.7 && tar xzf pyodide-0.27.7.tgz)
for f in pyodide.js pyodide.asm.js pyodide.asm.wasm python_stdlib.zip pyodide-lock.json; do
    cp out/package/$f $WEB/pyodide/
done
cp index.html $WEB/
for f in main phone engine ai rules yaku wardrobe table3d upscale scenery splash music pads online; do cp ../$f.py $G/; done
cp pygame_shim.py $G/pygame.py
cp -r ../art ../tiles ../fonts ../gallery ../outfits ../shaders ../scenes ../splash ../music $G/
rm -f $G/art/title.png $G/art/table.png $G/art/tv.png $G/art/cover.png $G/scenes/*_table.jpg $G/scenes/*_table3d.jpg $G/scenes/over_table.webp $G/scenes/over_table3d.webp
python3 -c "
import glob, json, os
os.chdir('$G')
json.dump({'images': sorted(glob.glob('art/*.png') + glob.glob('tiles/*.png') + glob.glob('tiles/*/*.png') + glob.glob('outfits/*.png') + glob.glob('scenes/*.jpg') + glob.glob('scenes/*.webp') + glob.glob('splash/*.png') + glob.glob('gallery/*.jpg')),
           'python': sorted(glob.glob('*.py'))}, open('files.json', 'w'))"
aapt package -f -M AndroidManifest.xml -S res -A out/assets -I "$ANDROID_JAR" -0 arsc -F out/base.apk
javac --release 8 -Xlint:-options -cp "$ANDROID_JAR" -d out/cls src/com/dethdatgamer/summerriichi/*.java
dalvik-exchange --dex --min-sdk-version=24 --output=out/classes.dex out/cls
(cd out && aapt add base.apk classes.dex > /dev/null)
zipalign -f 4 out/base.apk out/aligned.apk
apksigner sign --ks "$KEYSTORE" --ks-pass "pass:$KEYPASS" --out ../SummerRiichi.apk out/aligned.apk
rm -rf out
echo "Built SummerRiichi.apk"
