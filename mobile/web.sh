#!/bin/sh
# Gathers the files of the game that run inside the Android and iPhone apps:  web.sh FOLDER
set -e
WEB=$(mkdir -p "$1" && cd "$1" && pwd); G=$WEB/game
cd "$(dirname "$0")"
mkdir -p "$G" "$WEB/pyodide" fetched
(cd fetched && npm pack --silent pyodide@0.27.7 && tar xzf pyodide-0.27.7.tgz)
for f in pyodide.js pyodide.asm.js pyodide.asm.wasm python_stdlib.zip pyodide-lock.json; do
    cp fetched/package/$f $WEB/pyodide/
done
cp index.html $WEB/
for f in main phone engine ai rules yaku wardrobe table3d upscale scenery splash music pads online tall links beats levels visuals; do cp ../$f.py $G/; done
cp pygame_shim.py $G/pygame.py
cp -r ../art ../tiles ../fonts ../gallery ../outfits ../scenes ../splash ../film ../music $G/
rm -f $G/art/table.png $G/art/tv.png $G/art/cover.png $G/scenes/*_table.jpg $G/scenes/*_table3d.jpg $G/scenes/over_table.webp $G/scenes/over_table3d.webp
python3 -c "
import glob, json, os
os.chdir('$G')
json.dump({'images': sorted(glob.glob('art/*.png') + glob.glob('tiles/*.png') + glob.glob('tiles/*/*.png') + glob.glob('outfits/*.png') + glob.glob('scenes/*.jpg') + glob.glob('scenes/*.webp') + glob.glob('splash/*.png') + glob.glob('film/*.jpg') + glob.glob('gallery/*.jpg')),
           'python': sorted(glob.glob('*.py'))}, open('files.json', 'w'))"
rm -rf fetched
