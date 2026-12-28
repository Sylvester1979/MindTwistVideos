"""A new opening (Berlin, shot 01, and its echo under the narrator's first words) in an approved mix, everything after it untouched to the last sample.
A second pass through sound.master would not do: its loudnorm rides the level, so a quieter opening lifted the narrator too (1 dB, 28/12).
python opening.py approved.wav old.npy new.npy out.wav      old, new: the first 25 s of mix.py before master(), with the old and the new `sport`"""
import sys, numpy as np, subprocess
SR = 48000; A, O, N, OUT = sys.argv[1:5]; CUT = 5.50; LAG = 95.5                  # the two limiters and loudnorm give the sound back 95.5 samples late
rd = lambda p: np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True, check=True).stdout, np.float32).reshape(-1, 2).astype(np.float64)
m = rd(A); o, w = [np.load(p).astype(np.float64) for p in (O, N)]; L = len(o); f = np.fft.rfftfreq(2 * L, 1)
late = lambda x: np.fft.irfft(np.fft.rfft(x, 2 * L, axis=0) * np.exp(-2j * np.pi * f * LAG)[:, None], 2 * L, axis=0)[:L]
o, w = late(o), late(w); k = SR // 2; c = np.arange(CUT, 14, .5); g = []
for t in c: a = int(t * SR); g.append((m[a:a + k] * o[a:a + k]).sum() / (o[a:a + k] ** 2).sum())
G = np.interp(np.arange(L) / SR, c + .25, g)[:, None]                              # the level the approved master had here; before the cut it stays where it was at the cut
print('gain dB', np.round(20 * np.log10(g), 1)); e = 11 * SR; q = m.copy(); fresh = w * G; q[:e] += ((w - o) * G)[:e]
x = np.clip((np.arange(L) / SR - (CUT - .03)) / .06, 0, 1)[:, None]; q[:e] = (fresh * (1 - x) + q[:L] * x)[:e]
print('peak of the first 12 s', abs(q[:12 * SR]).max(), '| same as approved after 12 s:', np.array_equal(q[12 * SR:], m[12 * SR:]))
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-c:a', 'pcm_s16le', OUT], input=q.astype(np.float32).tobytes(), check=True)
