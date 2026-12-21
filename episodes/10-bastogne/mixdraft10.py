"""Ep10 draft mix (no music yet): voice + the two effects, low. -> audio/mix_draft.wav (48 kHz stereo)
- voice: audio/voice_edit.wav at VOFF (timeline.json)
- rewind: Epidemic «Vinyl Rewind» (eba6dbf8), the stretch REW_SRC of the file over the REW span, fades 30/150 ms
- typewriter: Epidemic «old typewriter» (a3694023): single key strikes cut at the file's own onsets (KEYS), one per
  character typed on screen (render10.py sfx -> audio/sfx_times.json), chosen at random, ±2 dB
Levels are relative to the voice's integrated loudness (LUFS): REW_DB / TYPE_DB (the effects are kept low: LESSONS).
Whole mix: fixed gain to -14 LUFS on the voice + alimiter at -1.5 dBFS (no one-pass loudnorm)."""
import subprocess, json, os, sys
import numpy as np
ROOT = os.environ.get('MT_ROOT', '/home/user/ep10')
SR = 48000
REW_DB = float(os.environ.get('REW_DB', -10.0))         # was -20; raised for the hook without music (user 22/12, 00:36)
TYPE_DB = float(os.environ.get('TYPE_DB', -24.0))
REW_SRC = 0.15                                     # s into the rewind file
KEYS = [0.10, 0.35, 0.94, 1.23, 1.94, 2.25, 2.83, 3.56, 4.96, 5.14]     # onsets in the typewriter file (4.11 = the bell: left out)
GRAIN = 0.11


def load(p):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()


def lufs(x):
    log = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-af', 'ebur128', '-f', 'null', '-'],
                         input=x.astype(np.float32).tobytes(), capture_output=True).stderr.decode()
    return float([l for l in log.splitlines() if l.strip().startswith('I:')][-1].split()[1])


def fade(s, a, b):
    s = s.copy(); na, nb = int(a * SR), int(b * SR)
    if na: s[:na] *= np.linspace(0, 1, na)
    if nb: s[-nb:] *= np.linspace(1, 0, nb)
    return s


TL = json.load(open(f'{ROOT}/timeline.json')); FX = json.load(open(f'{ROOT}/audio/sfx_times.json'))
v = load(f'{ROOT}/audio/voice_edit.wav')
N = int((TL['T'] + 0.5) * SR)
out = np.zeros(N, np.float32)
i0 = int(TL['voff'] * SR); out[i0:i0 + len(v)] += v[:N - i0]
Lv = lufs(v)

r = load(f'{ROOT}/sfx/vinyl_rewind_eba6dbf8.mp3')
r0, r1 = FX['rewind']
seg = fade(r[int(REW_SRC * SR):int((REW_SRC + r1 - r0) * SR)], 0.03, 0.15)
seg *= 10 ** ((Lv + REW_DB - lufs(r)) / 20)
out[int(r0 * SR):int(r0 * SR) + len(seg)] += seg

tw = load(f'{ROOT}/sfx/typewriter_a3694023.mp3')
grains = [fade(tw[int((k - 0.01) * SR):int((k - 0.01 + GRAIN) * SR)], 0.003, 0.04) for k in KEYS]
gk = 10 ** ((Lv + TYPE_DB - lufs(np.concatenate(grains))) / 20)


def keys_track(n):
    k = np.zeros(n, np.float32); rng = np.random.default_rng(23)
    for t in FX['type']:
        g = grains[rng.integers(len(grains))] * gk * 10 ** (rng.uniform(-2, 2) / 20)
        a = int(t * SR); k[a:a + len(g)] += g[:n - a]
    return k


MAIN = __name__ == '__main__'
if MAIN: out += keys_track(N)
if MAIN:
    gain = 10 ** ((-17.0 - Lv) / 20)          # mono -17 LUFS -> the same signal on both channels reads -14 LUFS
    st = np.repeat((out * gain)[:, None], 2, 1)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-af',
                    'alimiter=limit=0.84:attack=1:release=60:level=disabled', '-c:a', 'pcm_s16le', f'{ROOT}/audio/mix_draft.wav'],
                   input=st.astype(np.float32).tobytes(), check=True)
    print(json.dumps(dict(voice_lufs=Lv, rew_db=REW_DB, type_db=TYPE_DB, keys=len(FX['type']), rewind=FX['rewind'])))
