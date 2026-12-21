"""Ep10: the bed under the hook (0 -> the end of the rewind, no music there; user 22/12, 00:36): winter wind + a far WW2 battle.
- wind: Epidemic «Wind, General, Gusts, Snow, Rustling, Howling 01» (189cbb4b) or «Steady Wind, Light Movement, Cold» (c2f9df13)
- war:  Epidemic «Ambience, Warfare, Battlefield, WW2, Distant, Low Intensity 02» (0dd8d7a6). Almost all of it sits under 120 Hz, which a
  phone cannot play: EQ takes the sub down and brings the body and the far bursts up (WAR_EQ).
- the stretch of the war file is chosen so that its hits fall in the pauses of the voice, not under the words (best_offset)
Levels: LUFS relative to the voice, like the other effects. bed(files, wind_db, war_db) -> mono float32, [0, r1)."""
import subprocess, json, os
import numpy as np
from mixdraft10 import lufs, fade, SR, ROOT, TL, FX, v, Lv
WAR_EQ = 'highpass=f=70:poles=2,lowshelf=f=160:g=-14:t=q:w=0.7,equalizer=f=420:t=q:w=0.8:g=7,equalizer=f=1500:t=q:w=0.8:g=8,lowpass=f=5000'
WIND_EQ = 'highpass=f=80:poles=2,equalizer=f=2500:t=q:w=0.8:g=-4'          # out of the voice's way
LEVELS = (-19.0, -20.0)                    # wind, war: between take 1 (-20, -22) and take 2 (-16, -16), nearer 1 (user 22/12, 00:57)
R1 = FX['rewind'][1]; R0 = FX['rewind'][0]


def load_eq(p, af):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-af', af, '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()


def env(x, hop=SR // 50):
    n = len(x) // hop; return np.sqrt(np.mean(x[:n * hop].reshape(n, hop) ** 2, 1))


def voice_gate():
    """1 where the voice speaks, 0 in its pauses, 50 per second, from the start of the video to R0."""
    z = np.zeros(int(R0 * SR), np.float32); i0 = int(TL['voff'] * SR); z[i0:] = v[:len(z) - i0]
    g = (env(z) > 10 ** (-40 / 20)).astype(np.float32); return g


def best_offset(w):
    """start (s) in the war file with the most of its hits in the pauses; skips the first 0.5 s."""
    g = voice_gate(); e = env(w); n = len(g); best = None
    gap = (1 - g) / max(1, (1 - g).sum()); say = g / max(1, g.sum())
    for o in range(25, len(e) - n - 60, 5):
        s = e[o:o + n]; m = s.mean() + 1e-9
        score = (s * gap).sum() / ((s * say).sum() + 1e-9) - 0.25 * abs(np.log(m / np.median(e)))      # and an average stretch, not an empty one
        if best is None or score > best[0]: best = (score, o)
    return best[1] / 50, round(best[0], 2)


def bed(wind_file, war_file, wind_db, war_db, wind_from=5.0):
    n = int(R1 * SR); out = np.zeros(n, np.float32)
    w = load_eq(wind_file, WIND_EQ)[int(wind_from * SR):][:n]
    out += w * 10 ** ((Lv + wind_db - lufs(w)) / 20)
    b = load_eq(war_file, WAR_EQ); o, sc = best_offset(b); b = b[int(o * SR):][:n]
    out += b * 10 ** ((Lv + war_db - lufs(b)) / 20)
    return fade(out, 0.5, R1 - R0), dict(war_from=o, score=sc)            # it dies away through the rewind; the music takes over on the cut
