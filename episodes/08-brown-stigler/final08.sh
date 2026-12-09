#!/bin/bash
# ep08 final (copy of final06.sh; MIX=audio file, default audio/mix.wav): join chunks (lossless) + mix.wav -> 2-pass x264 8M, AAC 320k, 1080x1920 30 fps, length T (~9 min on XL)
set -e
ROOT=/home/user/ep08; cd $ROOT
T=$(python3 -c "import json;print(json.load(open('timeline.json'))['T'])")
: > chunks/list.txt; for k in 0 1 2 3 4 5 6 7; do echo "file 'c$k.mp4'" >> chunks/list.txt; done
ffmpeg -v error -y -f concat -safe 0 -i chunks/list.txt -c copy video_raw.mp4
ffprobe -v error -count_frames -select_streams v -show_entries stream=nb_read_frames -of csv=p=0 video_raw.mp4
X="-c:v libx264 -preset medium -tune grain -b:v 8M -maxrate 12M -bufsize 16M -pix_fmt yuv420p -r 30 -g 60 -profile:v high"
ffmpeg -v error -y -i video_raw.mp4 -t $T $X -pass 1 -passlogfile $ROOT/x264pass -an -f mp4 /dev/null
ffmpeg -v error -y -i video_raw.mp4 -i ${MIX:-audio/mix.wav} -map 0:v -map 1:a -t $T $X -pass 2 -passlogfile $ROOT/x264pass \
  -c:a aac -b:a 320k -ar 48000 -movflags +faststart ${OUT:-final.mp4}
ls -la ${OUT:-final.mp4}; ffprobe -v error -show_entries format=duration,bit_rate:stream=codec_name,width,height,r_frame_rate -of compact ${OUT:-final.mp4}
ffmpeg -hide_banner -nostats -i ${OUT:-final.mp4} -vn -af ebur128=peak=true -f null - 2>&1 | grep -E "^\s+(I|Peak):"
echo FINAL_DONE
