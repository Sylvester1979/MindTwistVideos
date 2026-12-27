#!/bin/bash
# sand.sh folder : renders the sand shots at full size into folder/01.mkv and folder/31.mkv (31 and 32 are one move, cut in two by the film). Pieces of 24 frames, four at a time; what is there already is kept.
# needs in the folder: sand (g++ -O3 -march=native -ffast-math -o sand sand.cpp) and voice.f32 (voice32.py)
cd "$1" || exit 1; export SP="2.9 6.6 99" OMP_NUM_THREADS=1; NS=${NS:-6}; P=${P:-4}; mkdir -p part
one() { o=part/$1_$(printf %04d $2).mkv; [ -s $o ] || { ./sand $1 $NS $2 $3 | ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s 1080x1920 -r 30 -i - -c:v libx264rgb -qp 8 -preset veryfast part/t_$1_$2.mkv && mv part/t_$1_$2.mkv $o; }; }; export -f one; export NS
{ for a in $(seq 0 24 $((N31 - 1))); do b=$((a + 24)); echo 31 $a $((b < N31 ? b : N31)); done; for a in $(seq 0 24 $((N01 - 1))); do b=$((a + 24)); echo 01 $a $((b < N01 ? b : N01)); done; } | xargs -P$P -L1 bash -c 'one $0 $1 $2'
for s in 01 31; do ls part/${s}_*.mkv | sed "s/.*/file '&'/" > $s.txt; ffmpeg -v error -y -f concat -i $s.txt -c copy $s.mkv; done; echo sand done
