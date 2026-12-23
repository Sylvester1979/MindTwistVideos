"""Measures a mix against professional practice (docs/CINE.md, «Ήχος»): loudness, true peak, LRA, and how far voice stands from music and effects.
usage: MT_ROOT=... python3 tools/mixcheck.py      needs audio/stems.npz (voice, music, fx, before mastering; mixNN.py with STEMS=1) and audio/mix.wav
Voice against background: BS.1770 K-weighting, 3 s windows every 0.25 s, only where he speaks (>= 50 % of the window), as in Torcoli et al. 2019/2024."""
import os, sys, subprocess, re
import numpy as np
from scipy.signal import lfilter
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'engine'))
from sound import SR, speaking
R = os.environ['MT_ROOT']; Z = np.load(f'{R}/audio/stems.npz'); st = lambda x: x if x.ndim == 2 else np.repeat(x[:, None], 2, 1); V, M, F = st(Z['voice']), st(Z['music']), st(Z['fx'])


def kw(x):                                                                       # K-weighting at 48 kHz (BS.1770)
    x = lfilter([1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, .73248077421585], x, axis=0); return lfilter([1, -2, 1], [1, -1.99004745483398, .99007225036621], x, axis=0)


def phone(x):                                                                    # a small loudspeaker: nothing useful under ~350 Hz
    f = np.fft.rfftfreq(len(x), 1 / SR); return np.fft.irfft(np.fft.rfft(x, axis=0) * (1 / np.sqrt(1 + (350 / np.maximum(f, 1)) ** 8))[:, None], len(x), axis=0)


def win(x, w=3., h=.25):
    e = np.r_[0, np.cumsum((kw(x) ** 2).sum(1))]; n = int(w * SR); s = np.arange(0, len(x) - n, int(h * SR)); return s / SR + w / 2, -.691 + 10 * np.log10((e[s + n] - e[s]) / n + 1e-12)


def integrated(x, mask):                                                         # energy only while he speaks
    p = (kw(x) ** 2).sum(1); return -.691 + 10 * np.log10(p[mask].mean() + 1e-12)


act = speaking(V[:, 0]) > .5; ca = np.r_[0, np.cumsum(act)]
for name, g in (('full range', lambda x: x), ('phone speaker (> 350 Hz)', phone)):
    v, m, f = g(V), g(M), g(F); iv, im = integrated(v, act), integrated(m, act); t, sv = win(v); _, sm = win(m); _, sf = win(f); _, sb = win(m + f)
    n = int(3 * SR); s = (np.maximum(t - 1.5, 0) * SR).astype(int); sp = (ca[np.minimum(s + n, len(act))] - ca[s]) / n > .5; d = (sv - sm)[sp]; b = (sv - sb)[sp]; T = t[sp]
    print(f'[{name}] voice - music while speaking: whole {iv - im:.1f} LU | 3 s windows: median {np.median(d):.1f}, closest {d.min():.1f} at {T[d.argmin()]:.0f} s, 5 % {np.percentile(d, 5):.1f}, 95 % {np.percentile(d, 95):.1f}')
    print(f'   voice - (music + effects): median {np.median(b):.1f}, closest {b.min():.1f} at {T[b.argmin()]:.0f} s | share of speech with < 10 LU: {100 * (b < 10).mean():.0f} %, < 15 LU: {100 * (b < 15).mean():.0f} %')
    print('   every 10 s:', ' '.join(f'{int(x)}:{d[np.abs(T - x).argmin()]:.0f}' for x in range(5, int(T[-1]), 10)))
_, sv = win(V); vs = sv[sp]; iv = integrated(V, act); print(f'voice steadiness: quietest 3 s {vs.min() - iv:.1f} LU from its own average (critical: -10)')
pause = ~act; print(f'music in the pauses {integrated(M, pause) - integrated(M, act):+.1f} LU against under speech; effects peak 0.4 s windows against voice: {win(F, .4, .1)[1].max() - iv:+.1f} LU at {win(F, .4, .1)[0][win(F, .4, .1)[1].argmax()]:.1f} s')
o = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', f'{R}/audio/mix.wav', '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr; o = o[o.rindex('Summary'):]
print('master:', ' | '.join(re.sub(r'\s+', ' ', l.strip()) for l in o.splitlines() if re.match(r'\s+(I:|LRA:|Peak:)', l)))
