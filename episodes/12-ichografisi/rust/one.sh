f=$(printf ch/%04d.mp4 $1); [ -f $f ] && exit 0
./rust 8 $1 $(($1+${2:-36})) | ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s 1080x1920 -r 30 -i - -vf scale=out_color_matrix=bt709:out_range=tv,format=yuv420p -c:v libx264 -preset veryfast -crf 11 -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv ${f%.mp4}_t.mp4 && mv ${f%.mp4}_t.mp4 $f
