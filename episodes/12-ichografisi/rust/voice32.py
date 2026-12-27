"""The shout as sand: python voice32.py sport_clip.wav start seconds voice.f32 -> 48 bands, 100 a second, 0-1.25; the mountains of shot 01 stand on it"""
import sys, subprocess, numpy as np, cv2
SR, NB = 16000, 48; s, d = float(sys.argv[2]), float(sys.argv[3]); n = int(d * 100); fq = np.fft.rfftfreq(1024, 1 / SR); ed = np.geomspace(110, 5200, NB + 1)
x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(s), '-t', str(d), '-i', sys.argv[1], '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32); x = np.pad(x, (512, 2048)); w = np.hanning(1024)
P = np.abs(np.fft.rfft(np.stack([x[i * 160:i * 160 + 1024] * w for i in range(n)]))); M = np.stack([P[:, (fq >= ed[j] - 8) & (fq < ed[j + 1] + 8)].mean(1) * (1 + j / 16) for j in range(NB)], 1)
M = np.clip(np.clip(M / np.percentile(M, 99.3), 0, 1.25) ** .8 - .10, 0, None); S = np.zeros((n + 350, NB), np.float32); S[:n] = cv2.GaussianBlur(M, (0, 0), sigmaX=.7, sigmaY=1.6); S.tofile(sys.argv[4]); print(S.shape, S.max())
