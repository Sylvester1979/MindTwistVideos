"""One passage of an approved mix replaced, everything outside it untouched to the last sample (see opening.py for why not master() again).
python splice.py approved.wav old.npy new.npy out.wav from cut_in cut_out      old, new: mix.py before master() from second `from` on; the two cuts lie where both are alike"""
import sys, numpy as np, subprocess
SR = 48000; A, O, N, OUT = sys.argv[1:5]; F, C1, C2 = map(float, sys.argv[5:8]); LAG = 95.5
rd = lambda p: np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True, check=True).stdout, np.float32).reshape(-1, 2).astype(np.float64)
m = rd(A); o, w = [np.load(p).astype(np.float64) for p in (O, N)]; L = len(o); f = np.fft.rfftfreq(2 * L, 1); s0 = round(F * SR)
late = lambda x: np.fft.irfft(np.fft.rfft(x, 2 * L, axis=0) * np.exp(-2j * np.pi * f * LAG)[:, None], 2 * L, axis=0)[:L]
o, w = late(o), late(w); k = SR // 2; M = m[s0:s0 + L]; c = np.arange(.5, L / SR - 1, .5); g = np.array([(M[int(t * SR):][:k] * o[int(t * SR):][:k]).sum() / (o[int(t * SR):][:k] ** 2).sum() for t in c]); G = np.interp(np.arange(L) / SR, c + .25, g)[:, None]
db = lambda x: 20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-12); a, b = round((C1 - F) * SR), round((C2 - F) * SR); print('gain dB', np.round(20 * np.log10(g), 1)); print('old remade against approved', round(db((o * G - M)[a:b]) - db(M[a:b]), 1), 'dB')
for n_, i in (('in', a), ('out', b)): q = slice(i - SR // 20, i + SR // 20); print(n_, 'new against approved there', round(db((w * G - M)[q]) - db(M[q]), 1), 'dB, level', round(db(M[q]), 1))
e = SR // 20; r = np.zeros(L); r[a:b] = 1; r[a - e:a] = np.sin(np.linspace(0, np.pi / 2, e)) ** 2; r[b:b + e] = np.cos(np.linspace(0, np.pi / 2, e)) ** 2; q = m.copy(); q[s0:s0 + L] = M + (w * G - M) * r[:, None]
from scipy.ndimage import minimum_filter1d; from scipy.signal import resample_poly
z = q[s0 + a:s0 + b]; y = np.abs(resample_poly(z, 4, 1, axis=0)).reshape(len(z), -1).max(1); h = np.hanning(961); lim = np.convolve(np.pad(minimum_filter1d(np.minimum(1, 10 ** (-1.95 / 20) / np.maximum(y, 1e-9)), 961), 480, mode='edge'), h / h.sum(), 'valid'); q[s0 + a:s0 + b] = z * lim[:, None]; print('held down', round(20 * np.log10(lim.min()), 2), 'dB at the most,', round((lim < .999).mean() * (C2 - C1), 2), 's')      # the peaks the limiter of master() would have caught
print('peak in the passage', round(20 * np.log10(np.abs(q[s0 + a:s0 + b]).max()), 2), 'before', round(20 * np.log10(np.abs(M[a:b]).max()), 2), '| outside untouched', np.array_equal(q[:s0 + a - e], m[:s0 + a - e]) and np.array_equal(q[s0 + b + e:], m[s0 + b + e:]))
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-c:a', 'pcm_s16le', OUT], input=q.astype(np.float32).tobytes(), check=True)
