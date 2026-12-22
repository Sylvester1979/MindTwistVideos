"""Sound test of the pilot (22/12, waiting for the user's verdict; nothing here is in engine/ yet).
A = effects only, music as in the approved mix · B = the same effects + the music makes room only in the voice's own band
(115-4200 Hz: -8.6 dB while he speaks, below and above only -2.5/-3.5), holds its breath before the bomb and swells after it.
-> $MT_ROOT/pilot_snd/A.wav, B.wav (108.50-133.95), at the level of the published mix. Runs on mix10.py up to its ducking line.
Files in pilot_snd/ (Epidemic PREVIEWS, for listening tests only; a published video needs download_sound_effect):
  boom3.mp3 4e3da17e «Explosions, Real, Boom, Distant Explosion 03» · fire.mp3 5f2b5f4e «Fire, Burning, Flames, Large, Movement 02»
  b17.mp3 df10216e «WW2, Boeing B-17 Flying Fortress X2, Approach, Pass Overhead 01» (no Ju 88 in the catalogue) · wind: sfx/wind_189cbb4b.mp3"""
import os, sys, subprocess
import numpy as np
ROOT = os.environ.setdefault('MT_ROOT', '/home/user/ep10'); E = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, E); sys.argv = ['mix10.py']; S = f'{ROOT}/pilot_snd/'
src = open(f'{E}/mix10.py').read().split("m *= (duck * auto)[:, None] * g")[0]
ns = {'__file__': f'{E}/mix10.py', '__name__': 'x'}
exec(compile(src, 'mix10', 'exec'), ns)                       # voice, music before ducking, ducking curve: exactly the approved ones
SR, N, vo, m, duck, auto, g, act = (ns[k] for k in ('SR', 'N', 'vo', 'm', 'duck', 'auto', 'g', 'act'))
A0, A1, HIT = 108.50, 133.95, 126.30; s0, s1 = int(A0 * SR), int(A1 * SR)
db = lambda x: 10 ** (np.asarray(x, float) / 20)
rms = lambda x: float(np.sqrt(np.mean(x ** 2) + 1e-12))


def curve(pts): a, b = zip(*pts); return np.interp(np.arange(N) / SR, a, b).astype(np.float32)


def ld(f, af, ch=1):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', f] + (['-af', af] if af else []) + ['-f', 'f32le', '-ac', str(ch), '-ar', str(SR), '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()


Vr = ns['active_rms'](vo[s0:s1, None])


def lay(x, at, points, rel, ref=None):
    """x placed at video time `at`, shaped by points [(t, dB)], its loud part `rel` dB from the voice"""
    o = np.zeros(N, np.float32); i = int(at * SR); n = min(len(x), N - i); o[i:i + n] = x[:n]
    return o * db(rel) * Vr / (ref or ns['active_rms'](x[:n, None])) * db(curve([(0, -120)] + points + [(N / SR, -120)]))


W = f'{ROOT}/sfx/wind_189cbb4b.mp3'
wind = ld(W, 'highpass=f=80:poles=2,equalizer=f=2500:t=q:w=0.8:g=-4')[40 * SR:70 * SR]
wlow = ld(W, 'highpass=f=90:poles=2,lowpass=f=650:poles=2')[70 * SR:90 * SR]                            # the same wind, from inside the dugout
plane = ld(S + 'b17.mp3', 'highpass=f=70:poles=2,equalizer=f=350:t=q:w=0.9:g=4,lowpass=f=3200:poles=2')
pk = np.argmax(np.convolve(plane ** 2, np.ones(SR // 2), 'same')) / SR
boom = ld(S + 'boom3.mp3', 'atrim=0:5.1,lowshelf=f=70:g=-4,equalizer=f=320:t=q:w=0.8:g=6,equalizer=f=900:t=q:w=0.8:g=5')      # body a phone can play
on = np.flatnonzero(np.abs(boom) > .12 * np.abs(boom).max())[0] / SR                                    # the audible onset, not the start of the file
fire = ld(S + 'fire.mp3', 'highpass=f=70:poles=2,equalizer=f=700:t=q:w=0.8:g=6,equalizer=f=1800:t=q:w=0.8:g=5,lowpass=f=4500:poles=2')[SR:]
fx = {'wind': lay(wind, 108.3, [(108.3, -90), (108.6, 0), (111.6, 0), (112.5, -90)], -20),
      'wlow': lay(wlow, 115.5, [(115.5, -90), (116.2, 0), (120.6, 0), (121.1, -90)], -27),
      'plane': lay(plane[int(max(0, pk - 2.6) * SR):], 123.85, [(123.85, -90), (124.3, -3), (125.6, 0), (126.25, -1), (126.5, -8), (128.4, -14), (128.6, -90)], -17),
      'boom': lay(boom, HIT - on, [(HIT - .02, -90), (HIT - .005, 0), (128.2, 0), (129.0, -10), (131, -90)], -8, ref=rms(boom[int(on * SR):int((on + .35) * SR)])),
      'fire': lay(fire, 128.40, [(128.4, -90), (128.5, 0), (130.3, 0), (131.3, -12), (132.4, -90)], -19)}
pan = curve([(0, .38), (123.9, .38), (128.4, .62), (N / SR, .62)]) * np.pi / 2                           # the bomber crosses with the picture
F = sum(np.stack([v * np.cos(pan), v * np.sin(pan)], 1) * 1.414 if k == 'plane' else np.repeat(v[:, None], 2, 1) for k, v in fx.items())


def bands(x):
    i, j = s0 - 2 * SR, s1 + SR; X = np.fft.rfft(x[i:j], axis=0); f = np.fft.rfftfreq(j - i, 1 / SR); out = []
    lo = 1 / (1 + (f / 115) ** 6); hi = 1 - 1 / (1 + (f / 4200) ** 6)
    for h in (lo, 1 - lo - hi, hi): z = np.zeros_like(x); z[i:j] = np.fft.irfft(X * h[:, None], j - i, axis=0); out.append(z)
    return out


mA = m * (duck * auto)[:, None] * g
lo, mid, hi = bands(m); a = np.clip(act * 1.6, 0, 1)
breath = db(curve([(0, 0), (125.35, 0), (126.12, -9), (HIT, -9), (HIT + .10, 3), (127.6, 2), (128.6, 0), (N / SR, 0)]))
mB = (lo * db(-2.5 * a)[:, None] + mid * db(-8.6 * a)[:, None] + hi * db(-3.5 * a)[:, None]) * (auto * breath)[:, None] * g * db(1.6)
V = np.repeat(vo[:, None], 2, 1)
pub = ld(f'{ROOT}/audio/mix.wav', None, 2).reshape(-1, 2)[94:]                                          # 94 samples = the limiter's look-ahead
base = (V + mA)[s0:s1]; G = float((pub[s0:s1] * base).sum() / (base * base).sum())                      # the gain of the published file
for nm, mu in (('A', mA), ('B', mB)):
    y = ((V + mu + F) * G)[s0:s1].astype(np.float32); r = np.ones(len(y), np.float32); k = int(.12 * SR); r[:k] = np.linspace(0, 1, k); k = int(.55 * SR); r[-k:] = np.linspace(1, 0, k)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-af', 'alimiter=limit=0.79:attack=1:release=60:level=disabled', '-c:a', 'pcm_s16le', f'{S}{nm}.wav'],
                   input=(y * r[:, None]).tobytes(), check=True)
print('gain', round(20 * np.log10(G), 2), 'dB · at the bomb, rel. to the voice:', {k: round(20 * np.log10(rms(v[int(126.3 * SR):int(127.3 * SR)]) / Vr), 1) for k, v in fx.items()})
