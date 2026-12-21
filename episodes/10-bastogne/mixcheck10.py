"""Ep10: how the stems sit together, scene by scene (LUFS momentary, K-weighted). STEMS=1 python3 mix10.py first."""
import json, os, re, subprocess
import numpy as np
ROOT = os.environ.get('MT_ROOT', '/home/user/ep10'); SR = 48000
Z = np.load(f'{ROOT}/audio/stems.npz'); S = json.load(open(f'{ROOT}/timeline.json'))['shots']


def mom(x, af='anull'):
    t = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-af', af + ',ebur128=metadata=1,ametadata=print:key=lavfi.r128.M:file=-', '-f', 'null', '-'],
                       input=x.astype(np.float32).tobytes(), capture_output=True).stdout.decode()
    return np.array([float(v) for v in re.findall(r'r128\.M=(-?[\d.]+|-?inf|nan)', t.replace('-inf', '-120').replace('nan', '-120'))])


V, M, F = mom(Z['voice']), mom(Z['music']), mom(Z['fx']); PV, PM = mom(Z['voice'], 'highpass=f=250:poles=2'), mom(Z['music'], 'highpass=f=250:poles=2')
print('shot  t0     voice  music   fx   | voice-music   on a phone (>250 Hz)')
for s in S:
    a, b = int(s['t0'] * 10) + 3, int(s['t1'] * 10) + 3; sp = V[a:b] > -30
    if sp.sum() < 3: sp = np.ones(b - a, bool)[:len(V[a:b])]
    f = lambda q: float(10 * np.log10(np.mean(10 ** (q[a:b][sp] / 10)) + 1e-12))
    print(f"{s['k']:4s} {s['t0']:6.1f} {f(V):6.1f} {f(M):6.1f} {f(F):6.1f} | {f(V) - f(M):6.1f} {f(PV) - f(PM):8.1f}")
