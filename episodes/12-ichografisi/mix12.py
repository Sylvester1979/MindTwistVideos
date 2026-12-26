"""Sound of ep12. The tape is bare: music sits under the narrator and only breathes under the tape; its one swell falls on the word
Griechenland; the cut is dead silence. Clicks: a real tape recorder (Epidemic, licensed for this video)."""
import subprocess, sys, wave
import numpy as np
sys.path.insert(0, sys.argv[1] if len(sys.argv) > 1 else '/home/user/mt/engine')
from sound import *
from tl12 import *
TAPE = 'highpass=f=95,lowpass=f=7200,afftdn=nr=8:nf=-38,equalizer=f=260:t=q:w=1:g=-2,equalizer=f=2600:t=q:w=1.1:g=3.5,acompressor=threshold=-24dB:ratio=2.5:attack=8:release=180:makeup=3'
AF = dict(b=TAPE, sport='highpass=f=110,lowpass=f=6500,equalizer=f=2400:t=q:w=1:g=1.5',
          narr='highpass=f=65,equalizer=f=180:t=q:w=1:g=1.5,equalizer=f=3300:t=q:w=1:g=-1.5,equalizer=f=7200:t=q:w=1.2:g=-3,acompressor=threshold=-20dB:ratio=2:attack=12:release=160')
AF['patch'] = AF['narr']
FILE = dict(b='audio/tape_b.mp3', sport='audio/sport.mp3', narr='audio/narr.mp3', patch='audio/patch.mp3')
LEV = dict(b=-17.5, sport=-15.5, narr=-17.5, patch=-17.5)
n = int(TOTAL * SR)
def cut(src, a, d, pre=.4):
    p = min(pre, a); x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(a - p), '-t', str(d + p + .3), '-i', FILE[src], '-af', AF[src], '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout, np.float32)
    return x[int(p * SR):int((p + d) * SR)].copy()                                     # the filters settle before the cut
tape = np.zeros(n, np.float32); nar = tape.copy(); pub = tape.copy()
for name, s, a, b, g in SEG:
    x = cut(s, a, b - a); x *= db(LEV[s]) / active_rms(x); f = int(.015 * SR); x[:f] *= np.linspace(0, 1, f)
    if name != 'cut': f = int((.35 if name == 'hook' else .03) * SR) if name != 'hook' else int(.012 * SR); x[-f:] *= np.linspace(1, 0, f)
    i = int(START[name] * SR); (tape if s == 'b' else pub if s == 'sport' else nar)[i:i + len(x)] += x[:n - i]
# the tape's own hiss under the pauses around the takes, so it never starts from digital nothing
b = load('audio/tape_b.mp3', TAPE)[int(345 * SR):int(1000 * SR)]; w = int(.9 * SR)
r = np.array([rms(b[i:i + w]) for i in range(0, len(b) - w, SR // 5)]); idx = []
for i in np.argsort(r):
    if all(abs(i - j) > 5 for j in idx): idx.append(i)
    if len(idx) == 6: break
k = int(.25 * SR); e = np.ones(w); e[:k] = np.sin(np.linspace(0, np.pi / 2, k)); e[-k:] = e[:k][::-1]; hiss = np.zeros(n + 2 * w, np.float32); p = 0; q = 0
while p < n: hiss[p:p + w] += b[idx[(q * 5) % 6] * SR // 5:][:w] * e; p += w - k; q += 1
hiss = hiss[:n] / rms(hiss[:n]) * db(-46)
tcut = START['cut'] + SRC['cut'][2] - SRC['cut'][1]; tn7 = START['n7']; end = START['last'] + 1.05
hiss *= db(curve([(0, -120), (START['n1'] - .55, -120), (START['n1'] - .4, 0), (tcut - .001, 0), (tcut, -120), (tn7 - .3, -120), (tn7 + 1, -8), (START['last'] - .4, 0), (end, 0), (end + .02, -120), (TOTAL, -120)], n)).astype(np.float32)
# music: source second 70 (its swell) on the word Griechenland
tg = at('greece', 676.7); mu = load('audio/music.mp3', ch=2); mu = mu / active_rms(mu.mean(1)) * db(-17.5)
M1 = np.zeros((n, 2), np.float32); o = int((tg - 70) * SR); s0 = max(0, -o); L = min(len(mu) - s0, n - max(0, o)); M1[max(0, o):max(0, o) + L] = mu[s0:s0 + L]
o0 = int((START['n2'] - .6) * SR); k0 = o - o0 + int(6 * SR); f0 = np.linspace(0, np.pi / 2, int(6 * SR))[:, None]      # an earlier stretch of the same drone leads into it
if k0 > 0: A0 = mu[int(8 * SR):int(8 * SR) + k0].copy(); A0[-len(f0):] *= np.cos(f0); M1[o:o + len(f0)] *= np.sin(f0); M1[o0:o0 + k0] += A0
S = START; dur = lambda x: SRC[x][2] - SRC[x][1]
NARR, BARE = -11, -17                                                                   # before make_room
g1 = [(0, -120), (S['n2'] - .5, -120), (S['n2'] + 1.5, NARR - 2), (S['tanks'] - .6, NARR), (S['tanks'] + .6, BARE - 3), (S['n3'] - .8, BARE), (S['n3'] + .6, NARR), (S['fair'] - .6, NARR), (S['fair'] + .6, BARE - 2), (S['n4'] - .4, BARE),
      (S['n4'] + .5, NARR), (S['greece'] + 1, BARE), (at('greece', 673.6), BARE + 1), (tg - .15, -10), (tg + .5, -4), (tg + 2, -7), (S['n5'] - .3, -5), (S['n5'] + 2, 0), (S['n6'], 6), (S['cut'] - 1, 8), (tcut - .001, 4), (tcut, -120), (TOTAL, -120)]
M2 = np.zeros((n, 2), np.float32); o = int((tn7 + .6) * SR); L = min(int(62 * SR), n - o); M2[o:o + L] = mu[int(6 * SR):int(6 * SR) + L]
g2 = [(0, -120), (tn7 + .6, -120), (tn7 + 4, NARR - 1), (S['n7b'] + 5.5, NARR), (S['n7b'] + 9.4, NARR + 1), (S['n8'] - .2, NARR), (S['n8'] + 5, NARR + 3), (S['last'] - .5, NARR + 1), (S['last'] - .12, -40), (S['last'], -120), (TOTAL, -120)]
music = M1 * db(curve(g1, n))[:, None] + M2 * db(curve(g2, n))[:, None]
speech = nar + tape
music = make_room(music.astype(np.float32), speaking(speech), low=-1.5, mid=-7, high=-3, gain=0)
music = music * hush(tg, n, depth=-7, swell=2)
# the machine: start before the tape is first heard, stop after it breaks and at the very end
bt = load('audio/btn.mp3'); vref = active_rms(speech[np.abs(speech) > 1e-4])
def press(src, t, rel):
    x = bt[int((src - .06) * SR):int((src + .85) * SR)].copy(); f = int(.12 * SR); x[-f:] *= np.linspace(1, 0, f); o = onset(x); return place(x, t - o, [(t - o, 0), (t - o + len(x) / SR - .01, 0)], rel, vref, n)
fx = press(4.92, S['tease'] - .16, -13) + press(4.92, S['tanks'] - .22, -16) + press(8.19, tcut + .62, -11) + press(8.19, end + .28, -11)
out = wide(speech + pub + hiss) + music + wide(fx)
env = speech + pub; w = wave.open('tmp/env.wav', 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(env, -1, 1) * 32767).astype('<i2').tobytes()); w.close()
master(out, 'audio/mix12.wav')
nm = lambda x, t0, t1: round(20 * np.log10(rms(x[int(t0 * SR):int(t1 * SR)])), 1)
for a in ('n2', 'tanks', 'n3', 'fair', 'greece', 'n5', 'n7', 'n8'): print(a, 'voice', nm(speech, S[a], S[a] + dur(a)), 'music', nm(music.mean(1), S[a], S[a] + dur(a)))
print('swell', nm(music.mean(1), tg, tg + 1.5), '· dead silence', nm(out.mean(1), tcut + .05, tcut + .5))
print(subprocess.run('ffmpeg -hide_banner -nostats -i audio/mix12.wav -af ebur128=peak=true -f null - 2>&1 | tail -12', shell=True, capture_output=True, text=True).stdout)
