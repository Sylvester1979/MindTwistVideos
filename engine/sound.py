"""sound: effects that sit on their event, and music that makes room for the voice. Approved by the user on 22/12/2026
(pilot of ep10, version B: «τη Β και τα εφέ είναι μια χαρά, άψογα»). Guide: docs/CINE.md, «Ήχος». All arrays 48 kHz float32.

  act = speaking(voice)                          1 while he speaks, 0 in pauses of at least `gap` s
  fx  = place(x, at, shape, rel, vref, n)        an effect at a video time, `rel` dB from the voice
  mus = make_room(music, act) * hush(126.3, n)   ducking by bands · the breath before a blow
  master(voice + mus + fx, 'mix.wav')            -14 LUFS, peak -1.5 dB, the balance untouched"""
import json, os, subprocess, tempfile
import numpy as np
SR = 48000
# the approved levels, dB from the voice (place: rel). An effect is a background, not an event
LEVEL = dict(wind=-20, wind_inside=-27, plane=-17, far_blast=-8, fire=-19, wind_no_music=-19, battle_no_music=-20, typewriter=-24)


def db(x): return 10 ** (np.asarray(x, np.float64) / 20)
def rms(x): return float(np.sqrt(np.mean(np.square(x, dtype=np.float64)) + 1e-12))


def load(path, af=None, ch=1):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path] + (['-af', af] if af else []) + ['-ac', str(ch), '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.float32).copy(); return x if ch == 1 else x.reshape(-1, ch)


def active_rms(x):
    """level of the loud part (the quietest 40 % of the 50 ms frames left out)"""
    x = x[:, None] if x.ndim == 1 else x; fr = SR // 20; n = len(x) // fr
    r = np.sort(np.sqrt((x[:n * fr] ** 2).reshape(n, fr, -1).mean((1, 2)) + 1e-12))[int(n * .4):]
    return float(np.sqrt((r ** 2).mean()))


def curve(points, n):
    """[(video s, value), ...] -> one value per sample"""
    t, v = zip(*points); return np.interp(np.arange(n) / SR, t, v).astype(np.float32)


def onset(x):
    """seconds into the file where the sound is really heard: THIS goes on the event, not the start of the file"""
    a = np.abs(x); return float(np.flatnonzero(a > .12 * a.max())[0] / SR)


def place(x, at, shape, rel, vref, n, ref=None):
    """x starts at video time `at` (a blow: event - onset(x)); shape = [(video s, dB)], silent outside it; rel = dB of its loud part
    from the voice (vref = active_rms(voice)); ref = the level to match instead, e.g. rms of the first 0.35 s of a blast"""
    o = np.zeros(n, np.float32); i = int(at * SR); k = min(len(x), n - i); o[i:i + k] = x[:k]
    pts = [(0, -120), (shape[0][0] - .001, -120)] + list(shape) + [(shape[-1][0] + .001, -120), (n / SR, -120)]
    return (o * db(rel) * vref / (ref or active_rms(x[:k])) * db(curve(pts, n))).astype(np.float32)


def pan(x, p):
    """mono -> stereo, p = 0 left .. 1 right (a number or a curve)"""
    a = np.asarray(p) * np.pi / 2; return np.stack([x * np.cos(a), x * np.sin(a)], 1) * 1.414


def wide(x): return np.repeat(x[:, None], 2, 1)


def speaking(voice, gap=.5):
    """0..1 with soft edges. Breaths shorter than `gap` count as speech (user 1/12: otherwise the music fights the voice)"""
    va = np.convolve(np.abs(voice), np.ones(SR // 20) / (SR // 20), 'same'); fr = SR // 100; nf = len(va) // fr
    on = va[:nf * fr].reshape(nf, fr).max(1) > .01; idx = np.flatnonzero(on)
    for a, b in zip(idx[:-1], idx[1:]):
        if 1 < b - a <= gap * 100: on[a:b] = True
    act = np.zeros(len(va), np.float32); act[:nf * fr] = np.repeat(on, fr); act[nf * fr:] = va[nf * fr:] > .01
    k = int(.35 * SR); return np.convolve(act, np.ones(k) / k, 'same')


def make_room(music, act, low=-2.5, mid=-8.6, high=-3.5, split=(115, 4200), gain=1.6):
    """while he speaks the music goes down mostly in the voice's own band; lows and air stay, so it keeps its weight.
    Replaces the flat -6 dB duck of ep05-ep10. gain: what the bands let the music come up as a whole."""
    X = np.fft.rfft(music, axis=0); f = np.fft.rfftfreq(len(music), 1 / SR)
    lo = 1 / (1 + (f / split[0]) ** 6); hi = 1 - 1 / (1 + (f / split[1]) ** 6); a = np.clip(act * 1.6, 0, 1); out = 0
    for h, d in ((lo, low), (1 - lo - hi, mid), (hi, high)): out = out + np.fft.irfft(X * h[:, None], len(music), axis=0) * db(d * a)[:, None]
    return (out * db(gain)).astype(np.float32)


def hush(at, n, depth=-9, swell=3):
    """the music holds its breath for a second before a blow at `at` and swells after it. Never to silence. Once or twice in a video."""
    return db(curve([(0, 0), (at - .95, 0), (at - .18, depth), (at, depth), (at + .10, swell), (at + 1.3, swell * 2 / 3), (at + 2.3, 0), (n / SR, 0)], n))[:, None]


def outdoors(x, far=.5, seed=11):
    """mono speech -> stereo, as if called across an open field (ep11, idea of the user 23/12: «Μην πυροβολείτε!»). far 0..1.
    Distance takes the body away first, then the air takes the top; the throat pushes (a little saturation); a row of houses answers
    in separate echoes, and only a thin tail follows: outdoors there is no room. Level: set it afterwards against the narrator."""
    n = len(x) + int(1.6 * SR); f = np.fft.rfftfreq(n, 1 / SR); X = np.fft.rfft(np.r_[x, np.zeros(n - len(x), np.float32)]); g = np.maximum(f, 1)
    H = 1 / np.sqrt(1 + ((260 + 200 * far) / g) ** 5) / np.sqrt(1 + (g / (5200 - 2000 * far)) ** 4) * (1 + .5 * np.exp(-(np.log2(g / 1700) / .7) ** 2)); d = np.fft.irfft(X * H, n)
    d = d / (np.abs(d).max() + 1e-9); d = np.tanh(d * (1.5 + far)) / np.tanh(1.5 + far); D = np.fft.rfft(d); rng = np.random.default_rng(seed); out = []
    for c in (0, 1):
        ir = np.zeros(n)
        for t, a in ((.043, .16), (.109, .26), (.176, .20), (.263, .15), (.392, .09)): ir[int((t + .004 * c * (1 if a > .17 else -1)) * SR)] += a * (.55 + .9 * far)
        t = np.arange(n) / SR; ir += rng.normal(0, 1, n) * np.exp(-6.9 * t / (.8 + .5 * far)) * (t > .06) * (.0026 + .0042 * far)
        E = np.fft.rfft(ir) / np.sqrt(1 + (g / 2400) ** 4) / np.sqrt(1 + (380 / g) ** 4); out.append(d + np.fft.irfft(D * E, n))
    return np.stack(out, 1).astype(np.float32)


def master(x, out, I=-14, TP=-1.5):
    """two-pass linear loudnorm + limiter (as in mix08-mix10)"""
    raw = tempfile.mktemp(suffix='.f32'); np.clip(x, -1, 1).astype(np.float32).tofile(raw)
    src = ['-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', raw]; lim = 'alimiter=limit=0.79:attack=1:release=60:level=disabled'; ln = f'loudnorm=I={I}:TP={TP}:LRA=11'
    t = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', *src, '-af', f'{lim},{ln}:print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr
    m = json.loads(t[t.rindex('{'):t.rindex('}') + 1])
    ln += f":linear=true:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}"
    subprocess.run(['ffmpeg', '-v', 'error', '-y', *src, '-af', f'{lim},{ln},{lim}', '-ar', str(SR), out], check=True); os.remove(raw)
