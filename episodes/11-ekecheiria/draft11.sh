#!/bin/bash
# ep11 draft: join the 8 chunks (lossless concat) + audio/mix.wav -> 1080x1920, 6M (WORKFLOW: draft), AAC 256k, length T
# usage: draft10.sh out.mp4
set -e
ROOT=/home/user/ep11; cd $ROOT; OUT=${1:-ep11_draft.mp4}
T=$(python3 -c "import json;print(json.load(open('timeline.json'))['T'])")
: > chunks/list.txt; for k in 0 1 2 3 4 5 6 7; do echo "file 'c$k.mp4'" >> chunks/list.txt; done
ffmpeg -v error -y -f concat -safe 0 -i chunks/list.txt -c copy video_raw.mp4
ffmpeg -v error -y -i video_raw.mp4 -i audio/mix.wav -map 0:v -map 1:a -t $T -c:v libx264 -preset medium -b:v 6M -maxrate 9M -bufsize 12M \
  -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv -r 30 -g 60 -c:a aac -b:a 256k -ar 48000 -movflags +faststart $OUT
md5sum $OUT; ffprobe -v error -show_entries format=duration,size -of compact $OUT
