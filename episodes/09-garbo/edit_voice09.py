"""Ep09 (Garbo) voice edit, from edit_voice08.py.
Input: audio/voice_v2.wav = take 5ad201ee… with the user's corrected phrase «Ξαναβρίσκει και τα παιδιά του, στην Ισπανία.»
(fbbafa56…) spliced at 195.90–198.32 (+0.8 dB, fades 15 ms, see README).
1) Cuts (user 15/12): three sentences removed from the take, each with the pause before it; the pause after stays:
   «Όλα αυτά είναι μέρος μιας τεράστιας εξαπάτησης.», «Το μήνυμα φτάνει ως τον Χίτλερ.», «Κανείς εκεί δεν ξέρει ποιος ήταν.»
   -> text = data/script_final.txt
2) Pause tightening (user 15/12, option A): every silence < −40 dB and ≥ 0.25 s shrinks to its cap, removed from its middle:
   ordinary 0.30 s, long (> 0.85 s in the take) 0.45 s. (Ep08: 0.35 / 0.50.)
-> audio/voice_edit.wav, audio/voice_map.json (time in v2 -> time in edit), audio/edit_report.json"""

import subprocess, json
import numpy as np
SR = 48000
A = '/home/user/ep09/audio'
FADE = int(0.010 * SR)
CAP_S, CAP_L = 0.30, 0.45
# sentence cuts in voice_v2 time: from just inside the silence before, to just inside the silence after
CUTS = [(81.79, 85.57), (123.03, 125.42), (171.46, 174.11)]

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
for a, b in CUTS:  # both cut points must sit in silence
    assert db[int(a * 100)] < -40 and db[int(b * 100)] < -40, (a, b)
q = db < -40
sil, i = [], 0
while i < n:
    if q[i]:
        j = i
        while j < n and q[j]: j += 1
        if (j - i) >= 25 and i > 0 and j < n: sil.append((i / 100, j / 100))
        i = j
    else: i += 1

# removals: sentence cuts + the middle of every over-long pause outside the cuts
rem = [(a, b, 'cut') for a, b in CUTS]
n_s = n_l = 0
for a, b in sil:
    if any(c0 <= a < c1 or c0 < b <= c1 for c0, c1 in CUTS):
        # the silence touching a cut: what is left of it after the cut is capped too
        lo = max([a] + [c1 for c0, c1 in CUTS if c0 <= a < c1]); hi = min([b] + [c0 for c0, c1 in CUTS if c0 < b <= c1])
        a, b = lo, hi
        if b - a <= 0: continue
    L = b - a; cap = CAP_L if L > 0.85 else CAP_S
    if L <= cap: continue
    n_l += cap == CAP_L; n_s += cap == CAP_S
    rem.append((a + cap / 2, b - cap / 2, 'pause'))
rem.sort()
keep, t_prev, removed, shift = [], 0.0, 0.0, []
for c0, c1, kind in rem:
    keep.append(seg(x, t_prev, c0)); t_prev = c1
    removed += c1 - c0; shift.append((round(c0, 3), round(c1, 3), round(removed, 3)))
keep.append(seg(x, t_prev, len(x) / SR))
y = np.concatenate(keep)
save(f'{A}/voice_edit.wav', y)
json.dump(shift, open(f'{A}/voice_map.json', 'w'))
cut_s = sum(b - a for a, b in CUTS)
rep = dict(v2=round(len(x) / SR, 3), edited=round(len(y) / SR, 3), removed=round(removed, 2), sentence_cuts=round(cut_s, 2),
           pauses_short=n_s, pauses_long=n_l, video_est_hold3=round(len(y) / SR + 3.05, 2))
json.dump(rep, open(f'{A}/edit_report.json', 'w'), indent=1)
print(json.dumps(rep, indent=1))
