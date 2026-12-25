#!/bin/bash
# Rebuild figure sprites: art/build.sh [name filter...]   (JOBS Blender processes side by side, 4 by default)
cd "$(dirname "$0")/.."; T=$(mktemp -d)
J=${JOBS:-4}; for i in $(seq 0 $((J-1))); do blender -b --python-exit-code 1 --python art/render.py -- "$T" $i $J "$@" >"$T/log$i" 2>&1 & done
fail=0; for j in $(jobs -p); do wait $j || fail=1; done
if [ $fail = 1 ]; then grep -hE "Error|line [0-9]+" "$T"/log* | head -20; exit 1; fi
python3 art/pixelize.py "$T" web/assets; rm -rf "$T"
