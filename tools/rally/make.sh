#!/bin/sh
# Makes everything that Headlights takes over from RallyBench (CC BY 4.0 / MIT, @matthewabides), from its published game data:
#   RALLY=<checkout of rallybench> tools/rally/make.sh <empty work folder> [cockpit] [flora] [road] [varg] [helmet]
# Needs node, clang or gcc with OpenMP, python3 with numpy and pillow (with avif), and about 2.5 GB in the work folder. xatlas and meshoptimizer are fetched into the work folder.
# The results lie in <work folder>/assets afterwards; compare them, then copy them into assets/.
set -e
: "${RALLY:?RALLY=<checkout of rallybench>}"; W=$(mkdir -p "$1" && cd "$1" && pwd); shift; HERE=$(cd "$(dirname "$0")" && pwd); RALLY=$(cd "$RALLY" && pwd); HEADLIGHTS=$(cd "$HERE/../.." && pwd); export RALLY HEADLIGHTS
A="$RALLY/public/assets"; CC="${CC:-gcc} -O3 -march=native -fopenmp -w"; STEPS="${*:-cockpit flora road varg helmet}"
for d in cockpit flora road varg helmet; do mkdir -p "$W/$d/raw"; cp "$HERE/$d"/* "$W/$d/"; done; mkdir -p "$W/out" "$W/assets" "$W/cockpit/raw/game"; for d in cockpit flora road varg helmet; do cp "$HERE/../convert/hpk.mjs" "$HERE/../convert/ownplants.mjs" "$HERE/cockpit/vpk.mjs" "$W/$d/"; done
cd "$W"; [ -d node_modules/meshoptimizer ] || npm install --silent --no-fund --no-audit meshoptimizer; [ -d venv ] || { python3 -m venv --system-site-packages venv; venv/bin/pip install -q xatlas; }

unpack() { # the plain numbers that several steps need
  cd "$W/cockpit"; [ -f raw/unpacked ] && return 0; node dump.mjs "$A" raw & python3 -I tex.py "$A" raw & node dump2.mjs "$A" raw & wait; $CC -o cockpit cockpit.c -lm; touch raw/unpacked; }

for s in $STEPS; do echo "== $s"; case $s in
  cockpit) unpack; python3 lutfit.py > raw/lut.txt; python3 still.py side 4; python3 still.py seat 4; node moving.mjs; $CC -o vis vis.c -lm; ../venv/bin/python unwrap.py 2048 2048 1.18; $CC -o rebake rebake.c -lm; python3 bake.py 2; python3 export.py; python3 export1.py; node export.mjs "$W/assets/cockpit.bin"; cp raw/game/*.webp "$W/assets/"; cp raw/game/film24.u8 "$W/assets/film.bin";;
  flora) unpack; cd "$W/flora"; node dump.mjs "$A" raw; python3 -I bark.py "$A" raw; $CC -o shoot shoot.c -lm; python3 flora.py; python3 pack.py 78 60; cp raw/flora.webp raw/flora-light.webp "$W/assets/"; python3 -c "import json; json.dump(json.load(open('raw/flora-meta.json')), open('$W/assets/flora.bin', 'w'), separators=(',', ':'))";;
  road) unpack; cd "$W/road"; node dump.mjs; python3 -I masks.py; python3 bake.py 398 64 64 16 raw/road64.npy; python3 pack.py 74 76; cp raw/road.webp "$W/assets/";;
  varg) unpack; cd "$W/varg"; $CC -o see see.c -lm; $CC -o fit fit.c -lm; $CC -o bake bake.c -lm; node soup.mjs; ./see raw/soup.f32 raw/see.i32; node reduce.mjs; ../venv/bin/python unwrap.py 2048 231 raw/laid.json; python3 bake.py 3; python3 pack.py 80; node export.mjs "$W/assets/varg.bin"; cp raw/varg.webp raw/varg-light.webp "$W/assets/";;
  helmet) unpack; cd "$W/helmet"; node helmet.mjs at; $CC -o bake bake.c -lm; ./bake 512 raw/disc.f32 raw/seen.u8; node helmet.mjs; python3 pack.py 90; cp raw/helmet.bin raw/helmet.webp "$W/assets/";;
esac; done; ls -la "$W/assets"
