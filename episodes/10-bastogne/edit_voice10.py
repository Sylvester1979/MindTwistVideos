"""Ep10 (Bastogne) voice edit, from edit_voice09.py.
Input: audio/voice_v12.wav = the user's ElevenLabs take 99f29579… (script v12, 389 words, 190.43 s), resampled to 48 kHz.
No sentence cuts. Pause setting, option B (user 20/12):
- every silence < −40 dB and ≥ 0.25 s is set to 0.30 s (its middle removed);
- the four [long pause] act boundaries are set to 0.80 s, the first one (after «…ναι ή όχι.», the rewind) to 1.20 s.
  A boundary shorter than its target is lengthened by repeating the middle of its own silence.
Outputs: audio/voice_edit.wav, audio/voice_map.json, audio/edit_report.json, audio/whisper_edit.json
(raw whisper words mapped through the edit; the 164.5–171.5 s words come from the separate slice pass, because the
full pass dropped «στρατηγού Πάτον»)."""

import subprocess, json
import numpy as np
SR = 48000
A = '/home/user/ep10/audio'
FADE = int(0.010 * SR)
CAP = 0.30
# a time inside each boundary silence (raw take) -> target length
LONG = {19.90: 1.20, 117.10: 0.80, 155.60: 0.80, 180.00: 0.80}
SLICE = (164.5, 171.5)


def load(p):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()


def save(p, x):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', p],
                   input=x.astype(np.float32).tobytes(), check=True)


def seg(x, t0, t1):
    s = x[int(round(t0 * SR)):int(round(t1 * SR))].copy()
    n = min(FADE, len(s) // 2)
    if n:
        s[:n] *= np.linspace(0, 1, n); s[-n:] *= np.linspace(1, 0, n)
    return s


x = load(f'{A}/voice_v12.wav')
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

targets = {}
for t, T in LONG.items():
    hit = [s for s in sil if s[0] <= t <= s[1]]
    assert len(hit) == 1, (t, hit)
    targets[hit[0]] = T

# events in raw time: ('cut', a, b) removes [a,b); ('ins', a, d) repeats d s of silence at a
ev, rep_rows = [], []
for a, b in sil:
    L = b - a; T = targets.get((a, b), CAP)
    if (a, b) in targets: rep_rows.append(dict(at=a, was=round(L, 2), now=T))
    if L > T:
        ev.append(('cut', a + T / 2, b - T / 2))
    elif L < T:
        m = (a + b) / 2; d = T - L
        ev.append(('ins', m, d))
ev.sort(key=lambda e: e[1])

parts, t_prev, shift, removed = [], 0.0, [], 0.0
for kind, a, v in ev:
    if kind == 'cut':
        parts.append(seg(x, t_prev, a)); t_prev = v
        removed += v - a; shift.append((round(a, 3), round(v, 3), round(removed, 3)))
    else:
        parts.append(seg(x, t_prev, a)); t_prev = a
        parts.append(seg(x, a - v / 2, a + v / 2))          # the silence's own middle, repeated
        removed -= v; shift.append((round(a, 3), round(a, 3), round(removed, 3)))
parts.append(seg(x, t_prev, len(x) / SR))
y = np.concatenate(parts)
save(f'{A}/voice_edit.wav', y)
json.dump(shift, open(f'{A}/voice_map.json', 'w'))


def mp(t):
    """raw time -> edited time (a time inside a removed span goes to its start)"""
    r = 0.0
    for c0, c1, cum in shift:
        if t < c0: break
        if t < c1: return round(c0 - (cum - (c1 - c0)), 3)
        r = cum
    return round(t - r, 3)


raw = json.load(open(f'{A}/whisper_raw.json'))
sl = json.load(open(f'{A}/whisper_slice167.json'))
out, added = [], False
for s in raw:
    ws = [w for w in s['words'] if not (SLICE[0] <= w['s'] < SLICE[1])]
    if not added and any(SLICE[0] <= w['s'] < SLICE[1] for w in s['words']):      # once, in the first segment that reaches it
        added = True
        ws += [w for w in sl if SLICE[0] <= w['s'] < SLICE[1]]
        ws.sort(key=lambda w: w['s'])
    if not ws: continue
    ws = [dict(w, s=mp(w['s']), e=mp(w['e'])) for w in ws]
    out.append(dict(start=ws[0]['s'], end=ws[-1]['e'], text=' '.join(w['w'].strip() for w in ws), words=ws))
json.dump(out, open(f'{A}/whisper_edit.json', 'w'), ensure_ascii=False)

rep = dict(raw=round(len(x) / SR, 3), edited=round(len(y) / SR, 3), silences=len(sil), boundaries=rep_rows,
           words=sum(len(s['words']) for s in out), video_est=round(0.3 + len(y) / SR + 3.0, 2))
json.dump(rep, open(f'{A}/edit_report.json', 'w'), indent=1)
print(json.dumps(rep, indent=1))
