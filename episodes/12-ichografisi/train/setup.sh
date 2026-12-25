#!/bin/bash
# setup.sh model.glb [folder] : everything the pictures need, from nothing, on a new machine. ~5 minutes on 4 cores.
# model.glb: "Executive Portrait in a Navy Suit" by restore50 (Sketchfab, CC BY 4.0), given by the user, not in the repo. folder: /home/user/ep12, or another one with EP12 set to it
set -e
MODEL=$(realpath "$1"); export EP12=${2:-/home/user/ep12}; cd "$(dirname "$0")"; PY=${PY:-python3}
$PY -c "import bpy, scipy, skimage, cv2, PIL" 2>/dev/null || $PY -m pip install -q -r requirements.txt
mkdir -p "$EP12/fonts"
for f in "EBGaramond%5Bwght%5D.ttf EBGaramond.ttf" "EBGaramond-Italic%5Bwght%5D.ttf EBGaramond-Italic.ttf"; do set -- $f; [ -s "$EP12/fonts/$2" ] || curl -fsSL "https://raw.githubusercontent.com/google/fonts/main/ofl/ebgaramond/$1" -o "$EP12/fonts/$2"; done
[ -s "$EP12/tex/dims.json" ] || $PY tex.py
$PY man.py prep "$MODEL"
export OMP_NUM_THREADS=${OMP_NUM_THREADS:-2}
$PY man.py h; $PY man.py r & a=$!; $PY man.py m k & b=$!; wait $a; wait $b      # h alone first: it writes the shared files in base/
g++ -O3 -march=native -ffast-math -o "$EP12/warp" warp.cpp; g++ -O3 -march=native -ffast-math -pthread -o "$EP12/vanish" vanish.cpp
ls "$EP12"/fig/[hmrk].pkl "$EP12"/tex/dims.json "$EP12"/warp "$EP12"/vanish
