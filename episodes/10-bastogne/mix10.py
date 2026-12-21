"""Episode 10 mix (from mix09.py). Voice + effects + the user's music. -> audio/mix.wav (-14 LUFS, TP -1.5)
- 0 -> 19.34 s (the hook and the rewind): NO music (user 22/12, 00:19). Under the voice: winter wind + a far WW2 battle
  (bed10.py, levels a third of the way from take 1 to take 2 of the listening test: user 00:57), the vinyl rewind (-10 dB)
- the music starts exactly on the cut after the rewind (R1) and ends with the picture; MSKIP = seconds skipped at its head
- typewriter keys under 23 (-24 dB)
- voice EQ and ducking as approved for ep08/09 (user 22/12, 01:28: yes); music level and EQ: see below. VEQ=0: the voice of the drafts.
usage: MT_ROOT=/home/user/ep10 python3 mix10.py [MSKIP] [GAP]     (needs music/music.wav; without it: everything but the music)"""
import json, subprocess, numpy as np, os, sys
ROOT = os.environ.get('MT_ROOT', '/home/user/ep10')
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
voice = load(f'{ROOT}/audio/voice_edit.wav', 1, VOICE_EQ if os.environ.get('VEQ', '1') == '1' else None)[:, 0]
vo = np.zeros(N, np.float32)
i0 = int(VOFF * SR); n = min(N - i0, len(voice)); vo[i0:i0 + n] = voice[:n]
out += vo[:, None]

# ---------------- effects: levels in LUFS relative to the voice of the drafts (mixdraft10/bed10)
import mixdraft10 as md, bed10
R0, R1 = md.FX['rewind']
fx = np.zeros(N, np.float32)
b, info = bed10.bed(f'{ROOT}/sfx/wind_189cbb4b.mp3', f'{ROOT}/sfx/war_0dd8d7a6.mp3', *bed10.LEVELS)
fx[:len(b)] += b
a = int(R0 * SR); fx[a:a + len(md.seg)] += md.seg
keys = md.keys_track(N); fx += keys
out += fx[:, None]
LOG.append(f'bed wind/war {bed10.LEVELS} dB, war from {info["war_from"]} s; rewind {md.REW_DB} dB; keys {md.TYPE_DB} dB')

# ---------------- music: from the cut after the rewind to the end of the picture
# «Winter Siege», Suno f85a463f-fa8f-4ed1-913a-db549f6f6acd, 159.80 s, the user's pick (22/12, 01:27; made and downloaded by him),
# md5 412ba4cf…. 158.94 s are needed. It opens with a hit at 0.10 s (MSKIP 0.08: the hit lands on the cut) and its last hit
# (154.3 s) lands on A46, «που δεν παραδόθηκε ποτέ»; its own decay runs to the last picture.
# Level: the balance the user approved in ep09 = the EQ'd music 14 LU under the voice before ducking. Matched in LUFS and not in
# RMS as in ep08/09: this track is much heavier under 60 Hz and an RMS match would leave it 2 dB too quiet on a phone.
# EQ for THIS track (user 22/12, 01:28: use your judgement): no +6 dB sub boost (it has its own), room for the voice at 180/320 Hz,
# none of the ep09 cuts on top (they were for that track's violins; this one is already dark up there).
MSKIP = float(sys.argv[1]) if len(sys.argv) > 1 else 0.08
MUS_LU = -14.0
MEQ = 'highpass=f=30:poles=2,equalizer=f=180:t=q:w=0.9:g=-3,equalizer=f=320:t=q:w=1.0:g=-1.5'
MF = f'{ROOT}/music/music.wav'
# the scenes: (video s, dB). The track does not hush by itself for Renée, so the mix does it: down 8 dB and darker, never silent
SCENE = [(R1, 1.5), (30, 1.5), (36, 0), (108, 0), (109, -1.5), (122.5, -1.5),        # cold start · the two hours pass, Christmas Eve
         (124.2, 1.0), (127.8, 1.0),                                                   # the bomb
         (130.6, -8.0), (142.4, -8.0), (145.0, 0),                                     # Renée -> the tanks at dawn
         (156.0, 0), (158.0, -1.5), (170.0, -1.5), (172.5, 0), (T, 0)]                 # the track's peak lies under McAuliffe's answer
DARK = [(129.0, 0), (131.0, 1), (142.0, 1), (144.5, 0)]                               # share of the low-passed (1.1 kHz) music


def lufs2(x):
    t = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-af', 'ebur128', '-f', 'null', '-'],
                       input=x.astype(np.float32).tobytes(), capture_output=True).stderr.decode()
    return float([l for l in t.splitlines() if l.strip().startswith('I:')][-1].split()[1])


m = np.zeros((N, 2), np.float32); g = 1.0; mlen = 0.0
if os.path.exists(MF):
    k0 = int(MSKIP * SR); mus = load(MF, 2, MEQ); mlen = len(mus) / SR - MSKIP
    g = db(lufs2(np.repeat(voice[:, None], 2, 1)) + MUS_LU - lufs2(mus))
    low = load(MF, 2, MEQ + ',lowpass=f=1100:poles=2')
    i0 = int(R1 * SR); n = min(N - i0, len(mus) - k0)
    dk = env([(0, 0)] + DARK + [(N / SR, 0)])[i0:i0 + n, None]
    m[i0:i0 + n] = mus[k0:k0 + n] * (1 - dk) + low[k0:k0 + n] * dk
    m *= db(env([(0, SCENE[0][1])] + SCENE + [(N / SR, 0)]))[:, None]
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
auto = env([(0, 0.0), (R1 - 0.001, 0.0), (R1 + 0.01, 1.0), (T - 0.9, 1.0), (T, 0.0), (N / SR, 0.0)])   # in on the cut; out: the track's own decay, a short fade only at the very end
m *= (duck * auto)[:, None] * g
out += m
if os.environ.get('STEMS'):
    np.savez(f'{ROOT}/audio/stems.npz', voice=vo, music=m.mean(1), fx=fx)
print(f'music: {"from " + str(round(R1, 2)) + " s, skip " + str(MSKIP) if mlen else "NONE"}, gain {20 * np.log10(g):.1f} dB (voice active RMS {20 * np.log10(v_rms):.1f} dBFS);'
      f' it lasts to {R1 + mlen:.2f} s of the video, video T {T}; music rises in {n_up} pauses >= {GAP}s')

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
