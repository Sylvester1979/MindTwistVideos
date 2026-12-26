#!/bin/bash
# The final picture of ep. 12, shot by shot, on a machine that may stop at any moment: every key is a file, so running it again goes on from where it stopped.
# final.sh keys SPP STEP            all the keys (Cycles, 1080x1920), the shots one after the other; run it again until it prints ALL KEYS
# final.sh pieces SPP STEP [P]      the finished shots -> K/pieces/NN.mp4 (warp, sand, words, no draft bar), P at a time
# needs K (folder), ENV (env.npy of mix.py), SAND (folder of rust/sand.sh), END (end.mp4 of end.py), WARP (binary), FONT, PY
# then: join the pieces, tools/final.sh joined.mp4 mix.wav out.mp4, which runs tools/qc.py by itself
set -u; cd "$(dirname "$0")"; SPP=$2; STEP=$3; mkdir -p $K/pieces
case $1 in
keys) for g in "gear" "empty" "men"; do $PY previz.py $K 1080 1920 $SPP $STEP $g 2>&1 | grep -E "SHOT|Error"; done
  $PY - <<P
import os; from shots import SHOTS, T
L = [s[0] for s, (_, n) in zip(SHOTS, T) if s[1] in ('men', 'empty', 'gone', 'gear') and s[0] not in ('34', '35') and (not all(os.path.exists('$K/%s/k%04d.png' % (s[0], f)) for f in {*range(0, n, $STEP), n - 1}) or s[1] == 'gear' and not all(os.path.exists('$K/%s/h%04d.bin' % (s[0], f)) for f in range(n)))]
print('ALL KEYS' if not L else 'still to do: ' + ' '.join(L))
P
;;
pieces) export FINAL=1 OMP_NUM_THREADS=1; for n in $($PY -c "from shots import SHOTS; print(*[s[0] for s in SHOTS if s[0] != '35'])"); do [ -s $K/pieces/$n.ok ] || echo $n; done | xargs -P${4:-4} -I{} sh -c "b={}; [ \$b = 34 ] && b=35; $PY previz_cut.py $K 1080 1920 $STEP $K/pieces/{}.mp4 $WARP $FONT {} \$b 2>&1 | grep -q '^done' && echo ok > $K/pieces/{}.ok && echo piece {} || echo not yet {}";;
esac
