#!/bin/sh
# Makes assets/engine.wasm (with the vector unit) and assets/engine-old.wasm (without) from the files in this folder, and the painter of the cockpit from cabin.c: assets/cabin.wasm, assets/cabin-old.wasm. Needs clang and wasm-ld 15 or newer.
# The four files are in the repository, so this is only necessary after a change here.
cd "$(dirname "$0")" || exit 1

FLAGS="-O3 -std=gnu11 -Wall -Wextra -Wno-unused-function -Wno-missing-field-initializers -Wno-missing-braces -fno-math-errno -ffinite-math-only -fno-signed-zeros -fno-trapping-math -fno-strict-aliasing"
LINK="-nostdlib -Wl,--no-entry -Wl,--export=need -Wl,--export=run -Wl,--export=wipe -Wl,--export=fine -Wl,--export=strip -Wl,--export=edge -Wl,--export=beside -Wl,--export=arrived -Wl,--export=depths -Wl,--export=inUse -Wl,--strip-all -Wl,-z,stack-size=262144"
CABIN="-nostdlib -Wl,--no-entry -Wl,--strip-all -Wl,-z,stack-size=262144"; for f in room drop start table size still skin mesh display paint picture changed cover; do CABIN="$CABIN -Wl,--export=$f"; done
T=$(mktemp -d) && # only a build that worked replaces the old one
clang --target=wasm32 $FLAGS -msimd128 $LINK -o "$T/engine.wasm" engine.c &&
clang --target=wasm32 $FLAGS $LINK -o "$T/engine-old.wasm" engine.c &&
clang --target=wasm32 $FLAGS -msimd128 $CABIN -o "$T/cabin.wasm" cabin.c &&
clang --target=wasm32 $FLAGS $CABIN -o "$T/cabin-old.wasm" cabin.c && chmod 644 "$T"/*.wasm && mv "$T"/*.wasm ../assets/ && rmdir "$T" && ls -l ../assets/*.wasm
