#!/bin/bash
# final.sh video audio out [T]: 2-pass x264 8M + AAC 320k, 1080x1920, 30 fps, BT.709 tagged (from final10.sh; the tags are new, see engine/encode.py)
# video = the joined chunks of engine/encode.Writer (already BT.709). Chunks of ep02-ep10 are BT.601: SRC601=1 converts them.
# One final encode at a time; run it in the background (~9 min on XL for 3 min of video).
set -e
IN=$1; AUD=$2; OUT=$3; T=${4:-$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$IN")}
VF=(-vf "setpts=N/30/TB${SRC601:+,scale=in_color_matrix=bt601:in_range=tv:out_color_matrix=bt709:out_range=tv}")      # setpts: a splice inside a chunk leaves tiny timing gaps (ep11)
X=(-c:v libx264 -preset medium -tune grain -b:v 8M -maxrate 12M -bufsize 16M -pix_fmt yuv420p -r 30 -g 60 -profile:v high
   -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv)
LOG=$(mktemp -d)/x264pass
ffmpeg -v error -y -i "$IN" -t $T "${VF[@]}" "${X[@]}" -pass 1 -passlogfile $LOG -an -f mp4 /dev/null
ffmpeg -v error -y -i "$IN" -i "$AUD" -map 0:v -map 1:a -t $T "${VF[@]}" "${X[@]}" -pass 2 -passlogfile $LOG -c:a aac -b:a 320k -ar 48000 -movflags +faststart "$OUT"
# the checks run by themselves: a file that fails them is not delivered (exit 1). NOTL=1: an excerpt, do not compare with timeline.json
if python3 "$(cd "$(dirname "$0")" && pwd)/qc.py" video "$OUT" ${NOTL:+--no-timeline}; then echo FINAL_DONE; else echo FINAL_FAILED_QC; exit 1; fi
