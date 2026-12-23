"""Who owns which frequencies: voice against music (and effects), in third octaves, only where he speaks. For the choice of EQ (docs/CINE.md, «Ήχος»).
usage: MT_ROOT=... python3 tools/specheck.py     needs audio/stems.npz (mixNN.py with STEMS=1). Writes audio/spec.json"""
import os, sys, json
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'engine'))
from sound import SR, speaking
R = os.environ['MT_ROOT']; Z = np.load(f'{R}/audio/stems.npz'); mono = lambda x: x.mean(1) if x.ndim == 2 else x; V, M, F = mono(Z['voice']), mono(Z['music']), mono(Z['fx'])
n = 8192; h = 4096; w = np.hanning(n).astype(np.float32); act = speaking(V) > .5; f = np.fft.rfftfreq(n, 1 / SR); C = 1000 * 2 ** (np.arange(-15, 13) / 3); fr = np.arange(0, len(V) - n, h); on = np.array([act[i:i + n].mean() > .8 for i in fr])


def bands(x):
    o = np.zeros((len(fr), len(C)), np.float32)
    for j, i in enumerate(fr):
        p = np.abs(np.fft.rfft(x[i:i + n] * w)) ** 2
        for k, c in enumerate(C): o[j, k] = p[(f >= c * 2 ** (-1 / 6)) & (f < c * 2 ** (1 / 6))].sum()
    return o + 1e-9


v, m, e = bands(V), bands(M), bands(F); d = lambda x: 10 * np.log10(x); av, am, ae = d(v[on].mean(0)), d(m[on].mean(0)), d(e[on].mean(0)); z = av.max()
loud = v[on] > v[on].mean(0) * .1; diff = d(v[on]) - d(m[on]); worst = np.array([np.percentile(diff[loud[:, k], k], 10) for k in range(len(C))])
print('  Hz | voice music  fx | voice-music avg | worst 10 % where the voice has energy')
for k, c in enumerate(C): print(f'{c:5.0f} | {av[k] - z:5.0f} {am[k] - z:5.0f} {ae[k] - z:5.0f} | {av[k] - am[k]:5.1f} | {worst[k]:5.1f} ' + ('  <<<' if worst[k] < 6 and c >= 200 else ''))
s = lambda a, b, x: 10 * np.log10(x[on][:, (C >= a) & (C < b)].sum(1).mean()); tot = 10 * np.log10(v[on].sum(1).mean())
print('voice balance, dB of the whole voice: body 100-250 %.1f | mud 250-500 %.1f | middle 500-2k %.1f | presence 2-5k %.1f | sibilance 5-9k %.1f | air 9k+ %.1f' % tuple(s(a, b, v) - tot for a, b in ((100, 250), (250, 500), (500, 2000), (2000, 5000), (5000, 9000), (9000, 20000))))
sib = d(v[:, (C >= 5000) & (C < 9000)].sum(1)) - d(v.sum(1)); print('sibilance peaks: 95 % %.1f, 99 %% %.1f dB of the moment' % (np.percentile(sib[on], 95), np.percentile(sib[on], 99)) if False else f'sibilance, share of the moment: 95 % {np.percentile(sib[on], 95):.1f} dB, 99 % {np.percentile(sib[on], 99):.1f} dB')
json.dump(dict(hz=C.tolist(), voice=av.tolist(), music=am.tolist(), fx=ae.tolist(), worst=worst.tolist()), open(f'{R}/audio/spec.json', 'w'))
