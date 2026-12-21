"""Ep10, listening test for the user (22/12): does the music start only when the rewind ends (19.34 s)?
Two takes of 0-32 s, one after the other: 1 = the hook in silence (voice only) · 2 = the hook with very low winter wind.
In both, music enters exactly on the cut after the rewind. THE MUSIC HERE IS EPISODE 9's, a placeholder; it never goes into ep10.
usage: MT_ROOT=/home/user/ep10 python3 hooktest10.py  -> hook/ep10_hook_test.mp4 (needs hook/wind.mp3, hook/music09.wav, video_raw.mp4)"""
import subprocess, json, os
import numpy as np
from mixdraft10 import load, lufs, fade, SR, ROOT, TL, FX, v, Lv, seg as rew
from PIL import Image, ImageDraw, ImageFont
T1 = 32.0; N = int(T1 * SR); r0, r1 = FX['rewind']
WIND_DB, MUS_DB = -20.0, -13.0
base = np.zeros(N, np.float32); i0 = int(TL['voff'] * SR); base[i0:] += v[:N - i0]
a = int(r0 * SR); base[a:a + len(rew)] += rew
m = load(f'{ROOT}/hook/music09.wav'); m = m[int(4.0 * SR):int(4.0 * SR) + N - int(r1 * SR)]
m = fade(m, 0.02, 1.5) * 10 ** ((Lv + MUS_DB - lufs(m)) / 20)
base[int(r1 * SR):int(r1 * SR) + len(m)] += m
w = load(f'{ROOT}/hook/wind.mp3')[5 * SR:5 * SR + int(r1 * SR)]
w = fade(w, 0.8, r1 - r0) * 10 ** ((Lv + WIND_DB - lufs(w)) / 20)
two = base.copy(); two[:len(w)] += w
g = 10 ** ((-17.0 - Lv) / 20)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-af', 'alimiter=limit=0.84:attack=1:release=60:level=disabled',
                '-ac', '2', f'{ROOT}/hook/a.wav'], input=(np.concatenate([base, two]) * g).tobytes(), check=True)
for i, t in enumerate(('1 · ΣΙΩΠΗ', '2 · ΧΑΜΗΛΟΣ ΑΕΡΑΣ')):
    im = Image.new('RGBA', (540, 960), (0, 0, 0, 0)); d = ImageDraw.Draw(im); f = ImageFont.truetype(f'{ROOT}/fonts/EBGaramond.ttf', 34)
    w_ = d.textlength(t, font=f); d.rectangle((270 - w_ / 2 - 16, 24, 270 + w_ / 2 + 16, 76), fill=(0, 0, 0, 170)); d.text((270 - w_ / 2, 28), t, font=f, fill=(245, 240, 230, 255))
    im.save(f'{ROOT}/hook/l{i}.png')
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-t', str(T1), '-i', f'{ROOT}/video_raw.mp4', '-t', str(T1), '-i', f'{ROOT}/video_raw.mp4', '-i', f'{ROOT}/hook/l0.png', '-i', f'{ROOT}/hook/l1.png',
                '-i', f'{ROOT}/hook/a.wav', '-filter_complex', '[0:v]scale=540:960[a];[1:v]scale=540:960[b];[a][2:v]overlay[x];[b][3:v]overlay[y];[x][y]concat=n=2:v=1[v]',
                '-map', '[v]', '-map', '4:a', '-c:v', 'libx264', '-preset', 'veryfast', '-b:v', '2500k', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k',
                '-movflags', '+faststart', f'{ROOT}/hook/ep10_hook_test.mp4'], check=True)
print('ok', round(r1, 2))
