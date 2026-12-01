"""Episode 6, voice v4.4 (1/12): two phrases re-recorded by the user, then the long pauses capped at 0.50 s (the user chose
this to stay under 3:00). Works on the approved v4.3 edit.
  in : audio/voice_edit_v43.wav (= voice_edit.wav of v4.3, 174.805 s), audio/fix2/fixA.mp3, audio/fix2/fixB.mp3
  out: audio/voice_edit.wav (v4.4), audio/voice_map_v44.json (v4.3 time -> v4.4 time, for align_merge06.py)
  A  S12 «Μπροστά στον λόχο του, ένα ύψωμα με γκρεμό στην κορυφή.» -> «… που καταλήγει σε κάθετο βράχο.» (Higgsfield 9918ebf3)
  B  S24 «Κύριε, σε παρακαλώ, βοήθησέ με να σώσω άλλον έναν.» -> «Θεέ μου, …» (Higgsfield f07697c4)
Speech spans are bounded by measured silences (-42 dB); each new phrase is matched to the loudness of the one it replaces.
usage: MT_ROOT=/home/user/ep06 python3 edit_voice06b.py"""
import os, re, subprocess, numpy as np
ROOT = os.environ.get('MT_ROOT', '/home/user/ep06')
SR = 48000
A_OLD, A_NEW = (49.389, 52.582), (0.124, 4.462)
B_OLD, B_NEW = (109.412, 112.989), (0.154, 4.128)
CAP = 0.50                     # every pause longer than this is shortened to it (was 0.65 for the long ones)
PAD = 0.012                    # keep a hair of the silence on both sides of a cut, crossfaded


def load(p):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()


def active_rms(a):
    fr = SR // 20; n = len(a) // fr
    r = np.sqrt((a[:n * fr] ** 2).reshape(n, fr).mean(1) + 1e-12)
    act = np.sort(r)[int(n * 0.4):]
    return float(np.sqrt((act ** 2).mean()))


def join(a, b, xf=0.010):
    n = int(xf * SR); w = np.linspace(0, 1, n, dtype=np.float32)
    return np.concatenate([a[:-n], a[-n:] * (1 - w) + b[:n] * w, b[n:]])


def seg(x, t0, t1): return x[int(t0 * SR):int(t1 * SR)]


v = load(f'{ROOT}/audio/voice_edit_v43.wav')
fa, fb = load(f'{ROOT}/audio/fix2/fixA.mp3'), load(f'{ROOT}/audio/fix2/fixB.mp3')
parts, src, t = [], [], 0.0            # src: where each part comes from ('v', t0) or ('A'/'B', None)
for (o0, o1), (n0, n1), f, name in ((A_OLD, A_NEW, fa, 'A'), (B_OLD, B_NEW, fb, 'B')):
    new = seg(f, n0 - PAD, n1 + PAD)
    g = active_rms(seg(v, o0, o1)) / active_rms(new)
    print(f'{name}: old {o1 - o0:.3f}s -> new {n1 - n0:.3f}s, gain {20 * np.log10(g):+.1f} dB')
    parts += [seg(v, t, o0 - PAD), new * g]; src += [('v', t), (name, None)]
    t = o1 + PAD
parts.append(v[int(t * SR):]); src.append(('v', t))
XF = int(0.010 * SR)
st1, pos = [], 0                       # stage-1 start (s) of each part: every join overlaps XF samples
for k, p in enumerate(parts):
    st1.append(pos / SR); pos += len(p) - XF
out = parts[0]
for p in parts[1:]: out = join(out, p)

# cap the pauses
tmp = f'{ROOT}/audio/_v44_raw.wav'
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', tmp], input=out.tobytes(), check=True)
log = subprocess.run(['ffmpeg', '-i', tmp, '-af', 'silencedetect=n=-42dB:d=0.1', '-f', 'null', '-'], capture_output=True, text=True).stderr
S = list(zip([float(x) for x in re.findall(r'silence_start: ([0-9.]+)', log)], [float(x) for x in re.findall(r'silence_end: ([0-9.]+)', log)]))
keep, kst, t, n_cap, saved = [], [], 0.0, 0, 0.0
for s0, s1 in S:
    if s0 < 0.05 or s1 > len(out) / SR - 0.05: continue          # leave the head and the tail as they are
    d = s1 - s0
    if d > CAP:
        cut0, cut1 = s0 + CAP / 2, s1 - CAP / 2                   # keep CAP of silence, half on each side
        keep.append(seg(out, t, cut0)); kst.append(t); t = cut1; n_cap += 1; saved += cut1 - cut0
keep.append(out[int(t * SR):]); kst.append(t)
st2, pos = [], 0
for p in keep:
    st2.append(pos / SR); pos += len(p) - XF
import json
json.dump({'parts': [{'src': s_[0], 'src_t0': s_[1], 'st1': a_, 'len': len(p_) / SR} for s_, a_, p_ in zip(src, st1, parts)],
           'keep': [{'t1': a_, 'st2': b_, 'len': len(p_) / SR} for a_, b_, p_ in zip(kst, st2, keep)]},
          open(f'{ROOT}/audio/voice_map_v44.json', 'w'), indent=1)
res = keep[0]
for p in keep[1:]: res = join(res, p)
os.remove(tmp)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-c:a', 'pcm_s16le',
                f'{ROOT}/audio/voice_edit.wav'], input=res.astype(np.float32).tobytes(), check=True)
print(f'pauses capped at {CAP}s: {n_cap} ({saved:.2f}s saved); v4.3 {len(v) / SR:.3f}s -> v4.4 {len(res) / SR:.3f}s')
