# fast head sheet -> /home/user/ep12/tr/heads.jpg
cd "$(dirname "$0")"; O=/home/user/ep12/tr; rm -f $O/heads*; QUICK=1 /home/user/bl/blender/blender -b -P heads.py -- $O/heads.png $1 2>&1 | grep -E "Error|File|Sav" > $O/hlog; convert $O/heads_0.png $O/heads_1.png -append -quality 88 $O/heads.jpg
