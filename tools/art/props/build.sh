#!/usr/bin/env bash
# 编一件或几件：build.sh stone_a stone_b  →  /tmp/taper-props/stone_a.so …
set -e
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; out="${TAPER_PROPS:-/tmp/taper-props}"; mkdir -p "$out"
jobs=()
for n in "$@"; do g++ -O3 -march=native -fno-math-errno -fno-trapping-math -fassociative-math -fno-signed-zeros -freciprocal-math -ffinite-math-only -fopenmp -shared -fPIC -std=c++17 -Wall -Wno-unused-function -o "$out/$n.so" "$here/$n.cpp" & jobs+=($!); done
for j in "${jobs[@]}"; do wait "$j"; done
