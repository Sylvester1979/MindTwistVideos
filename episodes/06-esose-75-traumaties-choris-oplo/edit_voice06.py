"""Ep06 (Desmond Doss) voice edit: splice «Κανείς δεν ξέρει ακριβώς πόσους έσωσε.» over the old
«Πόσους κατέβασε; Ακριβής μέτρηση δεν υπάρχει.», cut «Οκτώβριος του σαράντα πέντε. Λευκός Οίκος.» (+ the pause
after it; the date is on the end card), tighten pauses to 0.40/0.65 s (user approval 29/11), loudness-match
the insert. Spans from silencedetect -42 dB on the full take (whisper only to identify the words).
-> audio/voice_edit.wav, audio/splice_*.mp3 previews, prints the report."""

import subprocess, json, os
import numpy as np
SR = 48000
A = '/home/user/ep06/audio'
FADE = int(0.010 * SR)

def load(p):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()

def save(p, x):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', p],
                   input=x.astype(np.float32).tobytes(), check=True)

def lufs(x):
    save('/tmp/_l.wav', x)
    out = subprocess.run(['ffmpeg', '-hide_banner', '-i', '/tmp/_l.wav', '-af', 'ebur128', '-f', 'null', '-'],
                         capture_output=True, text=True).stderr
    return float([l for l in out.splitlines() if l.strip().startswith('I:')][-1].split()[1])

def seg(x, t0, t1):
    s = x[int(t0 * SR):int(t1 * SR)].copy()
    n = min(FADE, len(s) // 2)
    s[:n] *= np.linspace(0, 1, n); s[-n:] *= np.linspace(1, 0, n)
    return s

full, fx = load(f'{A}/voice_full.mp3'), load(f'{A}/voice_fix.mp3')

OLD = (120.622, 123.957)   # «Πόσους κατέβασε; Ακριβής μέτρηση δεν υπάρχει.»
NEW = (0.173, 2.511)       # «Κανείς δεν ξέρει ακριβώς πόσους έσωσε.»
CUT = (163.832, 167.834)   # «Οκτώβριος του σαράντα πέντε. Λευκός Οίκος.» + pause after (long pause before stays)

g = lufs(seg(full, *OLD)) - lufs(seg(fx, *NEW))
ins = seg(fx, *NEW) * 10 ** (g / 20)

parts = [seg(full, 0, OLD[0]), ins, seg(full, OLD[1], CUT[0]), seg(full, CUT[1], len(full) / SR)]
marks = []
t = 0.0
for i, p in enumerate(parts):
    if i in (1, 3): marks.append(t)
    t += len(p) / SR
x = np.concatenate(parts)

# pause tightening: every silence > cap shrinks to cap, removed from its middle
CAP_S, CAP_L = 0.40, 0.65     # ordinary pause / long pause (> 0.85 s in the take), approved 29/11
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
keep, t_prev, removed = [], 0.0, 0.0
shift = []                                  # (time in x, cumulative removed) for remapping the splice marks
for a, b in sil:
    L = b - a; cap = CAP_L if L > 0.85 else CAP_S
    if L <= cap: continue
    cut0, cut1 = a + cap / 2, b - cap / 2
    keep.append(seg(x, t_prev, cut0)); t_prev = cut1
    removed += cut1 - cut0; shift.append((cut1, removed))
keep.append(seg(x, t_prev, len(x) / SR))
y = np.concatenate(keep)
remap = lambda tm: tm - max([r for c, r in shift if c <= tm], default=0.0)
save(f'{A}/voice_edit.wav', y)

marks = [remap(m) for m in marks]
for k, (name, m) in enumerate(zip(['Κανείς δεν ξέρει', 'κόψιμο «Λευκός Οίκος»'], marks)):
    clip = y[int(max(0, m - 4.5) * SR):int((m + 6.5) * SR)]
    save(f'{A}/splice_{k + 1}.mp3', clip)
rep = dict(full=len(full) / SR, edited=len(y) / SR, gain_insert_dB=round(g, 2),
           pauses_removed=round(removed, 2), splice_at=[round(m, 2) for m in marks])
json.dump(rep, open(f'{A}/edit_report.json', 'w'), indent=1)
print(json.dumps(rep, indent=1))

