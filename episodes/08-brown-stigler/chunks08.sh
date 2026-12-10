#!/bin/bash
# ep08 (copy of chunks06.sh): render chunks [indices] of K=8, 30 fps, in parallel (one XL run = 4 chunks, ~9 min)
EP=/home/user/mt/episodes/08-brown-stigler; ROOT=/home/user/ep08; K=8
export MT_ROOT=$ROOT OMP_NUM_THREADS=1
mkdir -p $ROOT/chunks
N=$(python3 -c "import json;print(int(round(json.load(open('$ROOT/timeline.json'))['T']*30)))")
B=($(python3 -c "print(' '.join(str(round($N*i/$K)) for i in range($K+1)))"))
for k in "$@"; do
  rm -f $ROOT/chunks/c$k.mp4
  python3 $EP/render08.py video ${B[$k]} ${B[$((k+1))]} $ROOT/chunks/c$k.mp4 > $ROOT/chunks/log$k.txt 2>&1 &
done
wait
ls -la $ROOT/chunks/*.mp4; echo CHUNKS_DONE "$@"
