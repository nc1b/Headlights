#!/bin/sh
# Makes assets/engine.wasm (with the vector unit) and assets/engine-old.wasm (without) from the files in this folder. Needs clang and wasm-ld 15 or newer.
# The two files are in the repository, so this is only necessary after a change here.
cd "$(dirname "$0")" || exit 1
CURVE="-DSH1=0.636276f -DSH2=1.457803f -DSH3=12.643214f -DSH4=1.103147f -DSH5=1.734922f -DSH6=12.433354f" # how light becomes a brightness on the screen: fitted to shine() in src/gl/light.glsl.js, at most 0.33 of 255 off
FLAGS="-O3 -std=gnu11 -Wall -Wextra -Wno-unused-function -Wno-missing-field-initializers -Wno-missing-braces -fno-math-errno -ffinite-math-only -fno-signed-zeros -fno-trapping-math -fno-strict-aliasing $CURVE"
LINK="-nostdlib -Wl,--no-entry -Wl,--export=need -Wl,--export=run -Wl,--export=wipe -Wl,--export=strip -Wl,--export=depths -Wl,--strip-all -Wl,-z,stack-size=262144"
T=$(mktemp -d) && # only a build that worked replaces the old one
clang --target=wasm32 $FLAGS -msimd128 $LINK -o "$T/engine.wasm" engine.c &&
clang --target=wasm32 $FLAGS $LINK -o "$T/engine-old.wasm" engine.c && chmod 644 "$T"/*.wasm && mv "$T"/*.wasm ../assets/ && rmdir "$T" && ls -l ../assets/engine*.wasm
