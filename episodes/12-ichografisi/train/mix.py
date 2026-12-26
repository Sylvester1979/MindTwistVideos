"""Sound of the locked film (v8 script, the user's voice). Every breath and every piece of tape falls where times.py says, so sound, picture and subtitles share one clock.
The tape is bare, music only under the narrator, dead silence at the cut. The curves g1, g2 and the swell (second 70) belong to the old ElevenLabs piece, which the user threw out on 26/12 («μονότονο ενοχλητικό πράγμα»): they are to be written again for the new one.
python mix.py folder out.wav      folder: voice.wav tape_b.mp3 sport_clip.wav (Sportpalast from 1700 s) music.mp3 btn.mp3 · also writes folder/env.npy, the loudness of the speech 100 times a second, for the drawn sound lines"""
import sys, os, subprocess, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, HERE + '/../../../engine']; import sound; from sound import *; from shots import SHOTS, T, TOTAL, SAID, TAPE, FPS
def box(x, k, mode):                                     # the running means inside sound.speaking, by sums: the same numbers in a second instead of minutes
    c = np.concatenate([[0.], np.cumsum(np.concatenate([np.zeros(len(k) - 1), np.asarray(x, np.float64), np.zeros(len(k) - 1)]))]); f = (c[len(k):] - c[:-len(k)]) * k[0]; i = (len(k) - 1) // 2; return f[i:i + len(x)]
class NP:                                                # numpy for sound.speaking only, with that convolve
    def __getattr__(self, a): return box if a == 'convolve' else getattr(np, a)
def talking(x, gap): sound.np = NP(); r = sound.speaking(x, gap); sound.np = np; return r
D, OUT = sys.argv[1:3]; n = round(TOTAL / FPS * SR); AT = {s[0]: a / FPS for s, (a, _) in zip(SHOTS, T)}; END = {s[0]: (a + k) / FPS for s, (a, k) in zip(SHOTS, T)}
AF = dict(b='highpass=f=95,lowpass=f=7200,afftdn=nr=8:nf=-38,equalizer=f=260:t=q:w=1:g=-2,equalizer=f=2600:t=q:w=1.1:g=3.5,acompressor=threshold=-24dB:ratio=2.5:attack=8:release=180:makeup=3', sport='highpass=f=110,lowpass=f=6500,equalizer=f=2400:t=q:w=1:g=1.5',
          narr='highpass=f=65,equalizer=f=180:t=q:w=1:g=1.5,equalizer=f=3300:t=q:w=1:g=-1.5,equalizer=f=7200:t=q:w=1.2:g=-3,acompressor=threshold=-20dB:ratio=2:attack=12:release=160')
V, B, P = load(D + '/voice.wav', AF['narr']), load(D + '/tape_b.mp3', AF['b']), load(D + '/sport_clip.wav', AF['sport']); LEV = dict(b=-17.5, sport=-15.5, narr=-17.5)
def lay(dst, src, a, b, at, lev, fi=.015, fo=.03, gain=None):
    x = src[int(a * SR):int(b * SR)].copy(); x *= gain or db(lev) / active_rms(x); k = int(fi * SR); x[:k] *= np.linspace(0, 1, k); k = int(fo * SR); x[len(x) - k:] *= np.linspace(1, 0, k); i = round(at * SR); m = min(len(x), n - i); dst[i:i + m] += x[:m]
nar, tape, pub = (np.zeros(n, np.float32) for _ in range(3)); gv = db(LEV['narr']) / active_rms(np.concatenate([V[int(r[2] * SR):int((r[2] + r[1] - r[0]) * SR)] for q in SAID.values() for r in q]))      # one gain for the whole voice: its own dynamics stay
R = [(s, j, r) for s, q in SAID.items() for j, r in enumerate(q)]
for i, (s, j, (a, b, src, _)) in enumerate(R):              # a breath keeps its own tail and what comes before it, up to half of the pause left between them
    p = min(.10, (src - (R[i - 1][2][2] + R[i - 1][2][1] - R[i - 1][2][0])) / 2 if i else .1); q = min(.10, (R[i + 1][2][2] - src - (b - a)) / 2 if i + 1 < len(R) else .1); lay(nar, V, src - p, src + b - a + q, AT[s] + a - p, 0, .02, .03, gv)
for s, (src, a, b, _, _) in TAPE.items():
    if s == '06': continue                                  # 05 and 06 are one uncut piece of the tape
    if s == '05': b = TAPE['06'][2]
    lay(*((tape, B, a, b) if src == 'b' else (pub, P, a - 1700, b - 1700)), AT[s], LEV[src], .012 if s == '01' else .02, .002 if s == '19' else .03)
b = B[int(345 * SR):int(1000 * SR)]; w = int(.9 * SR); r = np.array([rms(b[i:i + w]) for i in range(0, len(b) - w, SR // 5)]); idx = []      # the tape's own hiss, from its quietest moments
for i in np.argsort(r):
    if all(abs(i - j) > 5 for j in idx): idx.append(i)
    if len(idx) == 6: break
k = int(.25 * SR); e = np.ones(w); e[:k] = np.sin(np.linspace(0, np.pi / 2, k)); e[-k:] = e[:k][::-1]; hiss = np.zeros(n + 2 * w, np.float32); p = q = 0
while p < n: hiss[p:p + w] += b[idx[(q * 5) % 6] * SR // 5:][:w] * e; p += w - k; q += 1
tcut = AT['19'] + TAPE['19'][2] - TAPE['19'][1]; t2 = AT['21']; off = END['35'] - .45; te = AT['34']; hiss = hiss[:n] / rms(hiss[:n]) * db(-46)
hiss *= db(curve([(0, -120), (AT['04'], -120), (AT['05'] - .25, 0), (tcut - .001, 0), (tcut, -120), (te - .3, -120), (te, 0), (off, 0), (off + .02, -120), (n / SR, -120)], n)).astype(np.float32)
BARE = not os.path.exists(D + '/music.mp3')            # no music chosen yet: voices, hiss and the button alone
mu = np.zeros((300 * SR, 2), np.float32) if BARE else load(D + '/music.mp3', ch=2); mu = mu if BARE else mu / active_rms(mu.mean(1)) * db(-17.5); tg = AT['16'] + 676.70 - TAPE['16'][1]; N, Q = -11, -17
def part(t0, at70, t1):                                    # the piece from t0 to t1, its swell (second 70) on at70
    o = np.zeros((n, 2), np.float32); i0, i1, s0 = int(t0 * SR), min(int(t1 * SR), n), int((70 - at70 + t0) * SR); assert s0 >= 0; x = mu[s0:s0 + i1 - i0]; o[i0:i0 + len(x)] = x; return o
A = AT; m1 = part(max(A['02'], tg - 70), tg, tcut); m2 = part(t2 + .3, A['32'], te)
g1 = [(0, -120), (A['02'], -60), (A['02'] + 2.5, N - 2), (A['05'] - .5, N), (A['05'] + .3, Q - 6), (A['06'], Q - 3), (A['07'] - .4, Q), (A['07'] + .6, N), (A['14'] - .5, N), (A['14'] + .4, Q - 2), (A['15'] - .3, Q), (A['15'] + .5, N), (A['16'], Q), (tg - .15, -10), (tg + .5, -4), (tg + 2, -7), (A['17'], -8), (A['18'], -5), (A['19'], 2), (tcut - .001, 1), (tcut, -120), (n / SR, -120)]
g2 = [(0, -120), (t2 + .3, -60), (t2 + 3, N - 1), (A['31'], N), (A['32'], N + 1), (A['33'], N), (te - 1.2, N + 1), (te - .35, -30), (te - .1, -120), (n / SR, -120)]
speech = nar + tape; act = talking(speech, .45); music = make_room((m1 * db(curve(g1, n))[:, None] + m2 * db(curve(g2, n))[:, None]).astype(np.float32), act, low=-1.5, mid=-7, high=-3, gain=0) * hush(tg, n, depth=-7, swell=2)
bt = load(D + '/btn.mp3'); vref = active_rms(speech[np.abs(speech) > 1e-4])
def press(src, t, rel): x = bt[int((src - .06) * SR):int((src + .85) * SR)].copy(); f = int(.12 * SR); x[-f:] *= np.linspace(1, 0, f); o = onset(x); return place(x, t - o, [(t - o, 0), (t - o + len(x) / SR - .01, 0)], rel, vref, n)
fx = press(8.19, tcut + .30, -13) + press(8.19, A['26'] + 1.75, -20) + press(8.19, off + .02, -13)      # the machine is switched off: after the cut, when Lehmus stops it, and at the very end
out = wide(speech + pub + hiss) + music + wide(fx); master(out, OUT)
x = speech + pub; k = SR // 100; np.save(D + '/env.npy', np.sqrt((x[:len(x) // k * k].reshape(-1, k) ** 2).mean(1)))
lv = lambda x, a, b: round(20 * np.log10(rms(x[int(a * SR):int(b * SR)])), 1)
for s in A:
    if END[s] - A[s] > 1.5: print(s, '%6.2f' % A[s], 'speech', lv(speech + pub, A[s], END[s]), 'music', lv(music.mean(1), A[s], END[s]))
print('after the cut', lv(out.mean(1), tcut + .02, tcut + .25)); print(subprocess.run(f'ffmpeg -hide_banner -nostats -i {OUT} -af ebur128=peak=true -f null - 2>&1 | tail -12; ffprobe -v error -show_entries format=duration -of csv=p=0 {OUT}', shell=True, capture_output=True, text=True).stdout)
