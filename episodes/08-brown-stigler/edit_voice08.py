"""Ep08 (Brown & Stigler) voice edit, copy of edit_voice06.py.
Input: audio/voice_v2.wav = the take with the corrected phrase «Γέρνει το αεροπλάνο του και χάνεται» already spliced
(83.90–86.45 of voice_raw replaced, −1.5 dB, see README).
Pause tightening (user approval 9/12): every silence < −40 dB and ≥ 0.25 s shrinks to its cap, removed from its middle:
ordinary pause 0.35 s, long pause (> 0.85 s in the take) 0.50 s.
-> audio/voice_edit.wav, audio/voice_map.json (time in v2 -> time in edit), audio/edit_report.json"""

import subprocess, json
import numpy as np
SR = 48000
A = '/home/user/ep08/audio'
FADE = int(0.010 * SR)
CAP_S, CAP_L = 0.35, 0.50

def load(p):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()

def save(p, x):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', p],
                   input=x.astype(np.float32).tobytes(), check=True)

def seg(x, t0, t1):
    s = x[int(t0 * SR):int(t1 * SR)].copy()
    n = min(FADE, len(s) // 2)
    s[:n] *= np.linspace(0, 1, n); s[-n:] *= np.linspace(1, 0, n)
    return s

x = load(f'{A}/voice_v2.wav')
hop = SR // 100
n = len(x) // hop
db = 20 * np.log10(np.sqrt(np.mean(x[:n * hop].reshape(n, hop) ** 2, 1) + 1e-12))
q = db < -40
sil, i = [], 0
while i < n:
    if q[i]:
        j = i
        while j < n and q[j]: j += 1
        if (j - i) >= 25 and i > 0 and j < n: sil.append((i / 100, j / 100))
        i = j
    else: i += 1

keep, t_prev, removed, shift, n_s, n_l = [], 0.0, 0.0, [], 0, 0
for a, b in sil:
    L = b - a; cap = CAP_L if L > 0.85 else CAP_S
    if L <= cap: continue
    n_l += cap == CAP_L; n_s += cap == CAP_S
    cut0, cut1 = a + cap / 2, b - cap / 2
    keep.append(seg(x, t_prev, cut0)); t_prev = cut1
    removed += cut1 - cut0; shift.append((round(cut0, 3), round(cut1, 3), round(removed, 3)))
keep.append(seg(x, t_prev, len(x) / SR))
y = np.concatenate(keep)
save(f'{A}/voice_edit.wav', y)
json.dump(shift, open(f'{A}/voice_map.json', 'w'))
rep = dict(v2=round(len(x) / SR, 3), edited=round(len(y) / SR, 3), removed=round(removed, 2),
           pauses_short=n_s, pauses_long=n_l, with_end_card_4s=round(len(y) / SR + 4, 2))
json.dump(rep, open(f'{A}/edit_report.json', 'w'), indent=1)
print(json.dumps(rep, indent=1))
