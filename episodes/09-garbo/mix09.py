"""Episode 9 mix (copy of mix08.py, levels and EQ of the approved ep08 mix v2): voice + music, ducked, never silent
-> audio/mix.wav (-14 LUFS, TP -1.5). No SFX.
Music: Suno «The Night Before πολυ καλο», id fa01d49a-d2e8-48f6-8b43-23be48a4ea4a (prompt v4, the user's pick 15/12), 177.60 s,
uploaded by the user (Higgsfield media 9a512c55). The track is 1.8 s shorter than the video (179.4 s): option B (user 15/12)
= the music starts MDEL = 1.8 s into the video and ends on its own ending, with the picture; no extra fade-out on it.
usage: MT_ROOT=/home/user/ep09 python3 mix09.py [MDEL] [GAP]   (approved 15/12: 1.8 0.5, music EQ v2)"""
import json, subprocess, numpy as np, os, sys
ROOT = os.environ.get('MT_ROOT', '/home/user/ep09')
SR = 48000
TL = json.load(open(f'{ROOT}/timeline.json'))
T, VOFF = TL['T'], TL.get('voff', 0.4)
SH = {s['k']: s for s in TL['shots']}
N = int((T + 1) * SR)


def S0(k): return SH[k]['t0']
def S1(k): return SH[k]['t1']
def db(x): return 10 ** (x / 20)


def load(path, ch=2, af=None):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path] + (['-af', af] if af else []) + ['-ac', str(ch), '-ar', str(SR), '-f', 'f32le', '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, ch).copy()


def active_rms(a):
    fr = SR // 20; n = len(a) // fr
    r = np.sqrt((a[:n * fr] ** 2).reshape(n, fr, -1).mean((1, 2)) + 1e-12)
    act = np.sort(r)[int(n * 0.4):]
    return float(np.sqrt((act ** 2).mean()))


def env(points, n=N):
    t = np.arange(n) / SR
    ts, gs = zip(*points)
    return np.interp(t, ts, gs).astype(np.float32)


out = np.zeros((N, 2), np.float32)
LOG = []
# EQ (proposal 1/12, the user asked: a little more sub-bass in the music, a little more mid-bass in the voice, room made for it
# in the music). Measured: voice f0 ~100 Hz (76-132), body 90-250 Hz; the music is strongest 60-180 Hz, right on it.
# Levels are matched on the un-EQ'd signals, so the approved balance (music -13 dB under the voice) stays the same.
# ep08 (user 10/12, after listening to v1, changes relative to it): voice sub-bass cut, mid-bass +2 more (+4 in all);
# music +1 dB, sub-bass +3 more (+6 in all), -2 dB around 2 kHz (room for the voice).
VOICE_EQ = 'highpass=f=60:poles=2,equalizer=f=150:t=q:w=1.0:g=4'
MUSIC_EQ = 'highpass=f=25:poles=2,equalizer=f=50:t=q:w=0.9:g=6,equalizer=f=160:t=q:w=1.0:g=-3,equalizer=f=2000:t=q:w=1.0:g=-2'
# ep09 (user 15/12, 22:07: the violins' highs and upper mids are tiring, maybe some mud in the mix): extra music EQ to try,
# measured: the track sits darker than pink overall, its relative edge is 1.6-3.2 kHz; the mix is heavy at 80-320 Hz.
MUSIC_EQ += os.environ.get('MEQ_EXTRA', ',equalizer=f=300:t=q:w=1.0:g=-2.5,equalizer=f=2800:t=q:w=0.8:g=-3,highshelf=f=7000:g=-2.5')   # approved 15/12 (mix v2)


# ---------------- voice
voice = load(f'{ROOT}/audio/voice_edit.wav', 1)[:, 0]
v_rms = active_rms(voice[:, None])
voice = load(f'{ROOT}/audio/voice_edit.wav', 1, VOICE_EQ)[:, 0]
vo = np.zeros(N, np.float32)
i0 = int(VOFF * SR); n = min(N - i0, len(voice)); vo[i0:i0 + n] = voice[:n]
out += vo[:, None]

# ---------------- music: «The Night Before» (177.60 s) on a 179.4 s video, delayed MDEL s (option B, user 15/12): its rise
# (56 s of the track) lands on «1944», its hush (90-100) on «στις 8 / η Απόβαση έχει ήδη αρχίσει», its last climax from the
# 9 June message, its own ending on the end of the picture.
MDEL = float(sys.argv[1]) if len(sys.argv) > 1 else 1.8
mus = load(f'{ROOT}/music/music.wav')
MUS_REL = -12.0              # music (unducked, active RMS) this many dB under the voice (ep. 5: -13; ep08 user 10/12: +1 dB)
g = db(MUS_REL) * v_rms / active_rms(mus)
mus = load(f'{ROOT}/music/music.wav', 2, MUSIC_EQ)
m = np.zeros((N, 2), np.float32); i0 = int(MDEL * SR); n = min(N - i0, len(mus)); m[i0:i0 + n] = mus[:n]
va = np.convolve(np.abs(vo), np.ones(SR // 20) / (SR // 20), 'same')
act = (va > 0.01).astype(np.float32)
# the music comes back up only in pauses of at least GAP s: shorter breaths between phrases stay ducked
# (the user, 1/12: with every short pause filled the music "fought" the voice)
GAP = float(sys.argv[2]) if len(sys.argv) > 2 else 0.5
fr = SR // 100; nf = len(act) // fr
af = act[:nf * fr].reshape(nf, fr).max(1) > 0
on = np.flatnonzero(af)
if len(on):
    for a0, a1 in zip(on[:-1], on[1:]):
        if 1 < a1 - a0 <= GAP * 100: af[a0:a1] = True
act[:nf * fr] = np.repeat(af, fr).astype(np.float32)
n_up = int(np.sum(np.diff(af.astype(np.int8)) == -1))
k = int(0.35 * SR); act = np.convolve(act, np.ones(k) / k, 'same')
duck = 1 - 0.5 * np.clip(act * 1.6, 0, 1)
auto = env([(0, 0.0), (MDEL + 0.25, 1.0), (T - 0.05, 1.0), (T, 0.0), (N / SR, 0.0)])   # the track ends on its own (option B): only a click guard at T
m *= (duck * auto)[:, None] * g
out += m
print(f'music: delayed {MDEL}s, gain {20 * np.log10(g):.1f} dB (voice active RMS {20 * np.log10(v_rms):.1f} dBFS);'
      f' track end {MDEL + len(mus) / SR:.2f}s of the video, video T {T}; music rises in {n_up} pauses >= {GAP}s')

for l in LOG: print(l)
np.clip(out, -1, 1).astype(np.float32).tofile(f'{ROOT}/audio/mix_raw.f32')
# two-pass loudnorm (linear, so the mix balance is kept), then a true-peak safe limiter
RAW = ['-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', f'{ROOT}/audio/mix_raw.f32']
LIM = 'alimiter=limit=0.79:attack=1:release=60:level=disabled'
txt = subprocess.run(['ffmpeg', '-hide_banner', '-nostats'] + RAW + ['-af', f'{LIM},loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json',
                     '-f', 'null', '-'], capture_output=True, text=True).stderr
ms = json.loads(txt[txt.rindex('{'):txt.rindex('}') + 1])
ln = (f"loudnorm=I=-14:TP=-1.5:LRA=11:linear=true:measured_I={ms['input_i']}:measured_TP={ms['input_tp']}"
      f":measured_LRA={ms['input_lra']}:measured_thresh={ms['input_thresh']}:offset={ms['target_offset']}")
subprocess.run(['ffmpeg', '-v', 'error', '-y'] + RAW + ['-af', f'{LIM},{ln},{LIM}', '-ar', str(SR), f'{ROOT}/audio/mix.wav'], check=True)
print('mix ok', T)
