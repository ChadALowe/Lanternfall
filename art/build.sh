#!/bin/bash
# Rebuild figure sprites: art/build.sh [name filter...]   (4 Blender processes side by side)
cd "$(dirname "$0")/.."; T=$(mktemp -d)
for i in 0 1 2 3; do blender -b --python-exit-code 1 --python art/render.py -- "$T" $i 4 "$@" >"$T/log$i" 2>&1 & done
fail=0; for j in $(jobs -p); do wait $j || fail=1; done
if [ $fail = 1 ]; then grep -hE "Error|line [0-9]+" "$T"/log* | head -20; exit 1; fi
python3 art/pixelize.py "$T" web/assets; rm -rf "$T"
