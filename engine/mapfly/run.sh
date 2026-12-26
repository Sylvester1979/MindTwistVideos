#!/bin/bash
# The whole flight. MT_ROOT=/home/user/epNN MAPFLY_CFG=<config.py> run.sh <work folder> [prep|render|join]
#   prep   downloads + 13 drawings (standard sandbox)
#   render 12 parts, four at a time (XL sandbox, in the background, ~9 min for 10 s)
#   join   out/flight.mp4 (BT.709), and counts its frames
# A call that ends in "Bad Gateway" may still be running: look before you start it again. Two ffmpeg on one file = a broken file.
set -e
E="$(cd "$(dirname "$0")" && pwd)"; mkdir -p "$1"; cd "$1"; P=${2:-prep}
if [ "$P" = prep ]; then
  gcc -O3 -march=x86-64-v3 -ffast-math -shared -fPIC -o libhach.so "$E/hach.c" -lm
  gcc -O3 -march=x86-64-v3 -ffast-math -fopenmp -shared -fPIC -o libmapfly.so "$E/fly.c" -lm
  python3 "$E/fetch.py"; python3 "$E/build.py"
elif [ "$P" = render ]; then
  rm -rf out; mkdir -p out
  for i in 0 1 2 3; do (for j in $i $((i+4)) $((i+8)); do OMP_NUM_THREADS=1 python3 "$E/fly.py" chunk $j 12; done) > out/log$i 2>&1 & done; wait; cat out/log*; ls out
elif [ "$P" = join ]; then
  cd out; for i in $(seq 0 11); do echo "file 'c$i.mp4'"; done > l.txt
  ffmpeg -v error -y -f concat -safe 0 -i l.txt -c:v libx264 -preset medium -crf 17 -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv -movflags +faststart flight.mp4
  ffprobe -v error -show_entries stream=width,height,nb_frames,duration,color_space -of csv flight.mp4
fi
