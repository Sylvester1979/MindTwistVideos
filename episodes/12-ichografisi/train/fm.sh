# fm.sh h m r k : dress the men in parallel -> /home/user/ep12/fig
cd "$(dirname "$0")"; O=/home/user/ep12/fig; mkdir -p $O
for w in "$@"; do ( rm -f $O/$w.jpg; /home/user/bl/blender/blender -b -t 2 -P fig_make.py -- $w > $O/$w.log 2>&1; convert $O/${w}_0.png $O/${w}_1.png $O/${w}_2.png +append -quality 88 $O/$w.jpg ) & done; wait
