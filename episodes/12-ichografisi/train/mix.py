"""Sound of the locked film (v8 script, the user's voice). Every breath and every piece of tape falls where times.py says, so sound, picture and subtitles share one clock.
At the cut the music stops dead and only its echo goes on in the dark (user, 26/12). Under the tape only the pulse of the music is left (its lows): the recording itself stays bare.
Music: «The Carriage», Suno, made and chosen by the user (26/12), 173.2 s, 104 BPM. Nothing in it is heard twice. Three pieces, laid so that its own events fall on the film's:
  M1  36.5-124.6   its own hard stop falls on the word cut in half (shot 19)
  M2   0.0- 36.9   its opening, lean, begins with «δύο ιστορίες» (21); joined to M3 bar on bar
  M3 129.2-169     its low blow on «ταινία είναι ψεύτικη» (28), the bar that opens the climax on the 35.000 tanks (31), its fall on «Σε αυτό το βαγόνι» (33)
python mix.py folder out.wav      folder: voice.wav tape_b.mp3 sport_clip.wav (Sportpalast from 1700 s) music.wav btn.mp3 · also writes folder/env.npy, the loudness of the speech 100 times a second, for the drawn sound lines"""
import sys, os, subprocess, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, HERE + '/../../../engine']; import sound; from sound import *; from shots import SHOTS, T, TOTAL, SAID, TAPE, FPS, DARK; from times import LEAD
def box(x, k, mode):                                     # the running means inside sound.speaking, by sums: the same numbers in a second instead of minutes
    c = np.concatenate([[0.], np.cumsum(np.concatenate([np.zeros(len(k) - 1), np.asarray(x, np.float64), np.zeros(len(k) - 1)]))]); f = (c[len(k):] - c[:-len(k)]) * k[0]; i = (len(k) - 1) // 2; return f[i:i + len(x)]
class NP:                                                # numpy for sound.speaking only, with that convolve
    def __getattr__(self, a): return box if a == 'convolve' else getattr(np, a)
def talking(x, gap): sound.np = NP(); r = sound.speaking(x, gap); sound.np = np; return r
D, OUT = sys.argv[1:3]; n = round(TOTAL / FPS * SR); AT = {s[0]: a / FPS for s, (a, _) in zip(SHOTS, T)}; END = {s[0]: (a + k) / FPS for s, (a, k) in zip(SHOTS, T)}
AF = dict(b='highpass=f=95,lowpass=f=7200,afftdn=nr=8:nf=-38,equalizer=f=260:t=q:w=1:g=-2,equalizer=f=2600:t=q:w=1.1:g=3.5,acompressor=threshold=-24dB:ratio=2.5:attack=8:release=180:makeup=3', sport='highpass=f=90,equalizer=f=320:t=q:w=.7:g=8,equalizer=f=720:t=q:w=2:g=-3,equalizer=f=1380:t=q:w=1.2:g=-4,equalizer=f=2650:t=q:w=.8:g=-9,equalizer=f=4000:t=q:w=1:g=-5,lowpass=f=4200,acrossover=split=1500:order=4th[l][h];'
                '[h]acompressor=threshold=-30dB:ratio=4:attack=2:release=90[k];[l][k]amix=inputs=2:normalize=0,acompressor=threshold=-24dB:ratio=3:attack=4:release=140:knee=6',      # the shout of the first seconds hurt the ears and would send people away (user, 28/12): body instead of edge, the highs held down when he screams, no louder than the narrator
          narr='highpass=f=65,equalizer=f=180:t=q:w=1:g=1.5,equalizer=f=3300:t=q:w=1:g=-1.5,equalizer=f=7200:t=q:w=1.2:g=-3,acompressor=threshold=-20dB:ratio=2:attack=12:release=160')
V, B, P = load(D + '/voice.wav', AF['narr']), load(D + '/tape_b.mp3', AF['b']), load(D + '/sport_clip.wav', AF['sport']); LEV = dict(b=-17.5, sport=-16.0, narr=-17.5)
def lay(dst, src, a, b, at, lev, fi=.015, fo=.03, gain=None):
    x = src[int(a * SR):int(b * SR)].copy(); x *= gain or db(lev) / active_rms(x); k = int(fi * SR); x[:k] *= np.linspace(0, 1, k); k = int(fo * SR); x[len(x) - k:] *= np.linspace(1, 0, k); i = round(at * SR); m = min(len(x), n - i); dst[i:i + m] += x[:m]
nar, tape, pub = (np.zeros(n, np.float32) for _ in range(3)); gv = db(LEV['narr']) / active_rms(np.concatenate([V[int(r[2] * SR):int((r[2] + r[1] - r[0]) * SR)] for q in SAID.values() for r in q]))      # one gain for the whole voice: its own dynamics stay
R = [(s, j, r) for s, q in SAID.items() for j, r in enumerate(q)]
for i, (s, j, (a, b, src, _)) in enumerate(R):              # a breath keeps its own tail and what comes before it, up to half of the pause left between them
    p = (src - (R[i - 1][2][2] + R[i - 1][2][1] - R[i - 1][2][0])) / 2 if i else .1; q = (R[i + 1][2][2] - src - (b - a)) / 2 if i + 1 < len(R) else .1; p, q = [min(.10, x) if x > 0 else .10 for x in (p, q)];      # below 0: the neighbour is another take
    lay(nar, V, src - p, src + b - a + q, AT[s] + a - p, 0, .02, .03, gv)
for s, (src, a, b, _, _) in TAPE.items():
    if s == '06': continue                                  # 05 and 06 are one uncut piece of the tape
    if s == '05': b = TAPE['06'][2]
    lay(*((tape, B, a, b) if src == 'b' else (pub, P, a - 1700, b - 1700)), AT[s], LEV[src], .012 if s == '01' else .02, .002 if s == '19' else .03)
pub *= db(curve([(0, 0), (4.5, 0), (5.1, -2.5), (n / SR, -2.5)], n)).astype(np.float32)      # his last word and the crowd are the loudest: they stop at the narrator's level
b = B[int(345 * SR):int(1000 * SR)]; w = int(.9 * SR); r = np.array([rms(b[i:i + w]) for i in range(0, len(b) - w, SR // 5)]); idx = []      # the tape's own hiss, from its quietest moments
for i in np.argsort(r):
    if all(abs(i - j) > 5 for j in idx): idx.append(i)
    if len(idx) == 6: break
k = int(.25 * SR); e = np.ones(w); e[:k] = np.sin(np.linspace(0, np.pi / 2, k)); e[-k:] = e[:k][::-1]; hiss = np.zeros(n + 2 * w, np.float32); p = q = 0
while p < n: hiss[p:p + w] += b[idx[(q * 5) % 6] * SR // 5:][:w] * e; p += w - k; q += 1
tcut = AT['19'] + TAPE['19'][2] - TAPE['19'][1]; t2 = AT['21']; off = END['35'] - DARK; te = AT['34']; hiss = hiss[:n] / rms(hiss[:n]) * db(-46)
hiss *= db(curve([(0, -120), (AT['05'] - 2, -120), (AT['05'] - .25, 0), (tcut - .001, 0), (tcut, -120), (te - .3, -120), (te, 0), (off, 0), (off + .02, -120), (n / SR, -120)], n)).astype(np.float32)
BARE = not os.path.exists(D + '/music.wav')            # no music chosen yet: voices, hiss and the button alone
mu = np.zeros((300 * SR, 2), np.float32) if BARE else load(D + '/music.wav', ch=2); mu = mu if BARE else mu / active_rms(mu.mean(1)) * db(-17.5); N, Q = -7, -9; UNDER = -3
A = AT; BOOM = A['31'] + 2.9; o3 = BOOM - 152.3175; o2 = o3 + 129.2407 - 36.943; o1 = tcut - 124.60      # film second = second of the piece + o; 2.9 is SP in rust/sand.sh, where the 25.000 rise
def part(m0, m1, o, fi=.01, fo=.01):
    y = np.zeros((n, 2), np.float32); x = mu[int(m0 * SR):int(m1 * SR)].copy(); k = int(fi * SR); x[:k] *= np.linspace(0, 1, k)[:, None]; k = int(fo * SR); x[-k:] *= np.linspace(1, 0, k)[:, None]; i = round((m0 + o) * SR); y[i:i + len(x)] = x[:n - i]; return y
J = 129.205; m1 = part(A['02'] - o1, 124.60, o1, .35, .004); m2 = part(0, J - (o2 - o3) + .02, o2, .005, .02); m3 = part(J, te - o3, o3, .02, .6)
m1, m2, m3 = m1 * db(N), m2 * db(N + 3), m3 * db(curve([(0, N), (A['30'], N), (A['31'], N + 1), (BOOM - .05, N + 1), (BOOM, N + 3), (A["32"], N + 2), (A["33"], N + 2.5), (n / SR, N + 2.5)], n)).astype(np.float32)[:, None]
music = m1 + m2 + m3; low = np.fft.rfft(music, axis=0); f = np.fft.rfftfreq(n, 1 / SR); low = np.fft.irfft(low / (1 + (f / 190) ** 4)[:, None], n, axis=0).astype(np.float32)
k = curve([(0, 0)] + [p for a, b in (('05', '07'), ('14', '15'), ('16', '17')) for p in ((A[a] - .5, 0), (A[a] + .1, 1), (A[b] - .1, 1), (A[b] + .3, 0))] + [(n / SR, 0)], n).astype(np.float32)[:, None]; music = music * (1 - k) + low * k * db(Q - N)
speech = nar + tape; act = talking(speech, .45); music = make_room(music, act, low=-2, mid=-7, high=-3, gain=0)
bt = load(D + '/btn.mp3'); vref = active_rms(speech[np.abs(speech) > 1e-4])
def press(src, t, rel): x = bt[int((src - .06) * SR):int((src + .85) * SR)].copy(); f = int(.12 * SR); x[-f:] *= np.linspace(1, 0, f); o = onset(x); return place(x, t - o, [(t - o, 0), (t - o + len(x) / SR - .01, 0)], rel, vref, n)
def hall(rt=6.5, sec=4.5, pre=.018):                     # the echo of a large dark room: noise that dies away, the highs first; left and right differ
    g = np.random.default_rng(12); m = int(sec * SR); t = np.arange(m) / SR; F = np.fft.rfftfreq(m, 1 / SR); o = np.zeros((m, 2))
    for c in range(2):
        for lo, hi, r in ((110, 500, 1.), (500, 2000, .85), (2000, 5000, .55), (5000, 11000, .30)): x = np.fft.rfft(g.normal(0, 1, m)); x *= (1 / (1 + (lo / np.maximum(F, 1)) ** 8) / (1 + (F / hi) ** 8)); o[:, c] += np.fft.irfft(x, m) * 10 ** (-3 * t / (rt * r)) * {110: 1., 500: .8, 2000: .5, 5000: .25}[lo]
    o *= (1 - np.exp(-t / .012))[:, None]; o = np.vstack([np.zeros((int(pre * SR), 2)), o]); return o / np.sqrt((o ** 2).sum(0))
IR = hall()
def echo(x, t, up):                                      # what x (stereo) leaves in the room when it is cut at second t; it begins `up` dB from the loudness of x just before, so that the ear hears the stop and then the room
    c = round(t * SR); dry = x[c - int(1.6 * SR):c]; dry = dry * np.linspace(.25, 1, len(dry))[:, None]; k = len(dry) + len(IR); wet = np.fft.irfft(np.fft.rfft(dry, k, axis=0) * np.fft.rfft(IR, k, axis=0), k, axis=0)[len(dry):]
    wet = wet * np.clip(1 - np.arange(len(wet)) / len(wet), 0, 1)[:, None] ** .25; wet = wet * db(up) * rms(x[c - int(.4 * SR):c]) / rms(wet[:int(.25 * SR)]); y = np.zeros((n, 2), np.float32); y[c:c + len(wet)] = wet; return y
music += echo(music, tcut, 2.)
def swell(x, t, up, early, wide_at):                     # an echo nobody notices beginning: from `early` seconds before the cut the sound is sent into the room more and more, so at the cut the room is already ringing and simply stays; in one point at first, opening to left and right until `wide_at` seconds after the cut (user, 27/12)
    c = round(t * SR); a = c - int(early * SR); send = x[a:c] * (np.sin(np.linspace(0, np.pi / 2, c - a)) ** 2)[:, None]; k = len(send) + len(IR); wet = np.fft.irfft(np.fft.rfft(send, k, axis=0) * np.fft.rfft(IR, k, axis=0), k, axis=0)
    h = c - a; wet[h:] *= np.clip(1 - np.arange(k - h) / (k - h), 0, 1)[:, None] ** .25; wet *= db(up) * rms(x[c - int(.4 * SR):c]) / rms(wet[h:h + int(.25 * SR)])
    q = np.clip((np.arange(k) / SR - early) / wide_at, 0, 1); q = q * q * (3 - 2 * q); m, sd = wet.mean(1), (wet[:, 0] - wet[:, 1]) / 2; g = np.sqrt(2 / (1 + q * q)); y = np.zeros((n, 2), np.float32); y[a:a + k] = np.stack([m + q * sd, m - q * sd], 1) * g[:, None]; return y
t1 = A['01'] + TAPE['01'][2] - TAPE['01'][1]; crowd = swell(wide(pub), t1 - .02, -3., 1.2, 1.5)      # Berlin is cut and its hall goes on ringing under the narrator's first words: there the voice comes first, so the echo steps back while it speaks
crowd *= db(curve([(0, 0), (A['02'] + LEAD - .05, 0), (A['02'] + LEAD + .35, UNDER), (n / SR, UNDER)], n)).astype(np.float32)[:, None]
fx = press(8.19, tcut + .30, -13) + press(8.19, A['26'] + 1.75, -20) + press(8.19, off + .02, -13)      # the machine is switched off: after the cut, when Lehmus stops it, and at the very end
out = wide(speech + pub + hiss) + music + crowd + wide(fx); master(out, OUT)
x = speech + pub; k = SR // 100; np.save(D + '/env.npy', np.sqrt((x[:len(x) // k * k].reshape(-1, k) ** 2).mean(1)))
lv = lambda x, a, b: round(20 * np.log10(rms(x[int(a * SR):int(b * SR)])), 1)
for s in A:
    if END[s] - A[s] > 1.5: print(s, '%6.2f' % A[s], 'speech', lv(speech + pub, A[s], END[s]), 'music', lv(music.mean(1), A[s], END[s]))
print('Berlin before', lv(pub, t1 - .4, t1 - .03), '| echo, narrator, music', [(lv(crowd.mean(1), t1 + a, t1 + a + .2), lv(nar, t1 + a, t1 + a + .2), lv(music.mean(1), t1 + a, t1 + a + .2)) for a in (-1, -.6, -.4, -.2, 0, .2, .4, .6, .8, 1.2, 1.6, 2., 2.5)], '| left-right alike', [round(float(np.corrcoef(crowd[int((t1 + a) * SR):int((t1 + a + .2) * SR)].T)[0, 1]), 2) for a in (-.4, 0, .4, .8, 1.2, 1.6)])
print('before the cut', lv(music.mean(1), tcut - .3, tcut), 'echo', [lv(music.mean(1), tcut + a, tcut + a + .2) for a in (0, .2, .4, .8, 1.2, 1.6, 2.)]); print(subprocess.run(f'ffmpeg -hide_banner -nostats -i {OUT} -af ebur128=peak=true -f null - 2>&1 | tail -12; ffprobe -v error -show_entries format=duration -of csv=p=0 {OUT}', shell=True, capture_output=True, text=True).stdout)
