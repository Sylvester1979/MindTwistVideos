"""Picture of ep12. Archive only, no AI image: SA-kuva and Yle photographs, US Army film (Why We Fight), our own graphics.
Every photograph moves in depth (depth/<k>.npy, Depth-Anything-V2). People are never animated: only the camera, the light,
the reels of the recorder and the flag.
  render12.py stills 0 4.2 ...      render12.py k N   (chunk k of N -> chunks/cXX.mp4)"""
import sys, os, subprocess, functools, wave, math
sys.path.insert(0, '/home/user/mt/engine')
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from tl12 import *
W, H_, FPS = 1080, 1920, 30
cv2.setNumThreads(1)
XS, YS = np.meshgrid(np.arange(0, W, 2, np.float32) + .5, np.arange(0, H_, 2, np.float32) + .5)
def cl(x): return min(1.0, max(0.0, x))
def soft(x): x = cl(x); return .5 - .5 * math.cos(math.pi * x)
def lerp(a, b, u): return a + (b - a) * u

# ------------------------------------------------------------------ photographs in depth
@functools.lru_cache(None)
def pyr(k):
    g = cv2.imread(f'orig/{k}.jpg', 0); L = [g]
    while min(L[-1].shape) > 900: L.append(cv2.resize(L[-1], None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA))
    return L
@functools.lru_cache(None)
def depth(k):
    d = np.load(f'depth/{k.rstrip("d") if k == "x21d" else k}.npy').astype(np.float32)
    r = max(7, d.shape[1] // 110) | 1; grown = cv2.GaussianBlur(cv2.dilate(d, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (r, r))), (0, 0), r / 3)
    return d, grown
def cam(k, A, B, u, par=(0, 0), dolly=(0, 0), piv=.45, lin=False, focus=None, blur=0, warp=None, t=0):
    """A, B = (centre x, centre y, height) in photo px · par, dolly: from, to, photo px between far and near · piv: the depth that stays"""
    v = cl(u); e = v if lin else soft(v); cx, cy, h = (lerp(p, q, e) for p, q in zip(A, B)); P = pyr(k); hp, wp = P[0].shape; q = h / H_
    mx0, my0 = (XS - W / 2) * q + cx, (YS - H_ / 2) * q + cy; mx, my = mx0, my0; px, pz = lerp(*par, v), lerp(*dolly, v)
    if px or pz or focus is not None:
        d, dg = depth(k); s = d.shape[1] / wp
        for _ in range(3):
            z = cv2.remap(dg, mx * s, my * s, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) - piv
            mx = mx0 - z * (px + pz * (mx0 - cx) / h); my = my0 - z * (pz * (my0 - cy) / h)
    if warp: mx, my = warp(mx, my, t)
    l = 0
    while 1 / q * 2 ** (l + 1) <= 1.05 and l + 1 < len(P): l += 1
    f = 1 / 2 ** l; X = cv2.resize(mx.astype(np.float32), (W, H_), interpolation=cv2.INTER_LINEAR) * f; Y = cv2.resize(my.astype(np.float32), (W, H_), interpolation=cv2.INTER_LINEAR) * f
    g = cv2.remap(P[l], X, Y, cv2.INTER_CUBIC if 1 / q / f > .8 else cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    if focus is not None and blur > .3:
        dm = cv2.remap(depth(k)[0], mx.astype(np.float32) * s, my.astype(np.float32) * s, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        c = cv2.resize(cv2.GaussianBlur(np.clip((np.abs(dm - focus) - .14) / .4, 0, 1), (0, 0), 4), (W, H_)); b = cv2.resize(cv2.GaussianBlur(cv2.resize(g, (W // 2, H_ // 2), interpolation=cv2.INTER_AREA), (0, 0), blur / 2), (W, H_))
        g = (g * (1 - c) + b * c).astype(np.uint8)
    return g
def tone(g, lo, hi, gam=.86): return cv2.LUT(g, (np.clip((np.arange(256) - lo) / (hi - lo), 0, 1) ** gam * 255).astype(np.uint8))
def T21(*a, **k): return tone(cam('x21d', *a, **k), 18, 215)

# ------------------------------------------------------------------ the reels turn
HUBS = [(1382, 622, 236, 98, 4), (2591, 985, 232, 106, 8)]             # x, y, half axes, tilt: the hub, its clip and a ring of plain tape
@functools.lru_cache(None)
def aeg():
    g = cv2.imread('orig/aeg40.jpg', 0); parts = []
    for x, y, a, b, r in HUBS:
        R = a + 40; Y, X = np.mgrid[-R:R, -R:R].astype(np.float32); th = math.radians(r); c, s = math.cos(th), math.sin(th)
        u, v = (X * c + Y * s) / a, (-X * s + Y * c) / b; rr = np.hypot(u, v); parts.append((x, y, R, X, Y, c, s, u, v, np.clip((1 - rr) / .16, 0, 1), rr))
    return g, parts
def reels(rev, spin=True):
    """the whole photograph with both hubs turned by `rev` turns; motion blur from 5 positions over half a frame"""
    g, parts = aeg(); o = g.copy()
    for i, (x, y, R, X, Y, c, s, u, v, m, rr) in enumerate(parts):
        a, b = HUBS[i][2:4]; src = g[y - R:y + R, x - R:x + R]; acc = np.zeros(src.shape, np.float32); n = 5 if spin else 1; k = 1.35 if i == 0 else 1.0
        for j in range(n):
            th = -2 * math.pi * k * (rev + (j / n) * .5 * .85 / FPS); ct, st = math.cos(th), math.sin(th); u2, v2 = u * ct - v * st, u * st + v * ct
            acc += cv2.remap(src, u2 * a * c - v2 * b * s + R, u2 * a * s + v2 * b * c + R, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
        ang = np.arctan2(v, u) + 2 * math.pi * k * rev; glint = 1 + .035 * np.cos(2 * ang) * np.clip(rr * 3 - .6, 0, 1)
        o[y - R:y + R, x - R:x + R] = np.clip(acc / n * glint * m + src * (1 - m), 0, 255).astype(np.uint8)
    return o
def recorder(A, B, u, rev, spin=True, **k):
    P = pyr('aeg40'); g = reels(rev, spin); L = [g]
    while len(L) < len(P): L.append(cv2.resize(L[-1], None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA))
    P[:] = L; return tone(cam('aeg40', A, B, u, **k), 10, 225, 1.0)

# ------------------------------------------------------------------ film: a square window of the 4:3 frame
@functools.lru_cache(16)
def clip(f, ss, t, x, y, s):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(ss), '-t', str(t + .3), '-i', f'film/{f}.mp4', '-vf', f'crop={s}:{s}:{x}:{y},hqdn3d=1.5:1.5:4:4,scale=1080:1080:flags=lanczos,unsharp=5:5:.5,fps=30,format=gray', '-f', 'rawvideo', '-'], capture_output=True).stdout
    return np.frombuffer(r, np.uint8).reshape(-1, 1080, 1080)
WY = 215; _e = np.zeros((1080, 1080), np.float32); _e[14:-14] = 1; EDGE = np.clip(cv2.GaussianBlur(_e, (0, 0), 6, borderType=cv2.BORDER_REPLICATE), .001, 1)
def window(f, zoom=1.0):
    if zoom != 1: f = cv2.warpAffine(f, np.float32([[zoom, 0, 540 * (1 - zoom)], [0, zoom, 540 * (1 - zoom)]]), (1080, 1080), flags=cv2.INTER_LINEAR)
    bg = cv2.resize(cv2.GaussianBlur(cv2.resize(f, (68, 68), interpolation=cv2.INTER_AREA), (0, 0), 5), (1920, 1920), interpolation=cv2.INTER_CUBIC)[:, 420:1500]
    o = (bg * .33).astype(np.uint8); o[WY:WY + 1080] = (f * EDGE + o[WY:WY + 1080] * (1 - EDGE)).astype(np.uint8); return o
def film(C, t, z=.03):
    a = clip(*C); return window(a[min(int(t * FPS + 1e-3), len(a) - 1)], 1 + z * t / C[2])

# ------------------------------------------------------------------ the two voices, measured: real spectrograms
def stft(f, ss, t):
    a = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(ss), '-t', str(t), '-i', f, '-ac', '1', '-ar', '11025', '-f', 'f32le', '-'], capture_output=True).stdout, np.float32)
    n = 1024; hop = max(1, (len(a) - n) // 960); w = np.hanning(n); S = np.array([np.abs(np.fft.rfft(a[i:i + n] * w)) for i in range(0, len(a) - n, hop)]).T
    y = np.geomspace(75, 3600, 430); S = np.array([S[int(q / 11025 * n)] * (1 - (q / 11025 * n) % 1) + S[int(q / 11025 * n) + 1] * ((q / 11025 * n) % 1) for q in y])[::-1]
    d = 20 * np.log10(S + 1e-6); d = np.clip((d - np.percentile(d, 45)) / (np.percentile(d, 99.7) - np.percentile(d, 45)), 0, 1) ** 1.35
    return (cv2.resize(d.astype(np.float32), (900, 430), interpolation=cv2.INTER_CUBIC).clip(0, 1) * 255).astype(np.uint8)
@functools.lru_cache(None)
def prints(): return stft('audio/sport.mp3', 1705.95, 4.2), stft('audio/tape_b.mp3', 402.35, 4.2)
def voiceprint(u, t):
    o = np.zeros((H_, W), np.uint8)
    for i, p in enumerate(prints()):
        y0 = 275 + i * 520; x = int(900 * cl(u * 1.0)); on = p.astype(np.float32) * np.where(np.arange(900) < x, 1, .20); d = np.arange(900) - x; on += p * .9 * np.exp(-(d / 16.) ** 2)
        on = np.clip(on, 0, 255); o[y0:y0 + 430, 90:990] = on.astype(np.uint8)
        if 0 < x < 899: o[y0 - 8:y0 + 438, 89 + x:91 + x] = 235
        o[y0 + 436:y0 + 437, 90:990] = 90
    return o

# ------------------------------------------------------------------ type
F = functools.lru_cache(None)(lambda s: ImageFont.truetype('fonts/EBGaramond.ttf', s))
@functools.lru_cache(300)
def words(txt, size, fill=(246, 240, 228), left=False):
    f = F(size); ls = txt.split('\n'); d = ImageDraw.Draw(Image.new('L', (8, 8))); lh = int(size * 1.2); w = max(d.textlength(l, font=f) for l in ls); pad = 60
    im = Image.new('L', (int(w) + 2 * pad, lh * len(ls) + 2 * pad), 0); dr = ImageDraw.Draw(im); sw = 1 if size >= 56 else 0
    for i, l in enumerate(ls): dr.text((pad if left else (im.width - d.textlength(l, font=f)) / 2, pad + i * lh), l, font=f, fill=255, stroke_width=sw, stroke_fill=255)
    sh = np.asarray(im.filter(ImageFilter.GaussianBlur(10)), np.float32) / 255
    return np.asarray(im, np.float32) / 255, np.clip(sh * 2, 0, .88), np.float32(fill[::-1])
def put(fr, T, cx, cy, a=1.0):
    if a <= 0: return
    m, s, c = T; h, w = m.shape; x, y = int(cx - w / 2), int(cy - h / 2); x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, W), min(y + h, H_)
    m, s = m[y0 - y:y1 - y, x0 - x:x1 - x, None] * a, s[y0 - y:y1 - y, x0 - x:x1 - x, None] * a; r = fr[y0:y1, x0:x1].astype(np.float32)
    fr[y0:y1, x0:x1] = np.clip(r * (1 - s) * (1 - m) + c * m, 0, 255).astype(np.uint8)
def fade(t, a, b, i=.12, o=.12): return cl((t - a) / i) * cl((b - t) / o)
def tag(fr, txt, red, t, a=1.0):
    T = words(txt, 42); w = T[0].shape[1] - 120; x = 70; put(fr, T, x + (34 if red else 0) + w / 2, 150, a)
    if red and a > .5: v = .55 + .45 * math.cos(t * math.pi * 1.4) ** 2; cv2.circle(fr, (x + 10, 154), 11, (int(38 * v), int(34 * v), int(214 * v)), -1, cv2.LINE_AA)
@functools.lru_cache(None)
def env():
    w = wave.open('tmp/env.wav'); a = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(np.float32) / 32768; return np.sqrt((a[:len(a) // 480 * 480].reshape(-1, 480) ** 2).mean(1))
def meter(fr, t):
    E = env(); n = 61; st = 11
    for i in range(n):
        k = int((t + (i - n // 2) * .035) * 100); v = E[k:k + 4].mean() if 0 <= k < len(E) - 4 else 0; h = int(2 + min(1, v / .24) ** .75 * 44)
        c = np.float32((228, 240, 246)) * (.95 if i <= n // 2 else .45) * (1 - abs(i - n // 2) / (n / 2 + 2)) ** .6; x = 540 + (i - n // 2) * st; r = fr[1232 - h:1232 + h, x - 2:x + 2]; r[:] = np.maximum(r, c.astype(np.uint8))

# ------------------------------------------------------------------ dust in the light of the carriage window
_r = np.random.default_rng(8); DU = _r.random((70, 6)); 
def dust(g, t, amt=1.0):
    L = np.zeros((H_ // 4, W // 4), np.float32)
    for x, y, z, p, q, a in DU:
        X = (x * 1.2 + .010 * t * (.4 + z) + .012 * math.sin(t * .35 + p * 6.3)) % 1.2 - .1; Y = (y * 1.1 - .009 * t * (.3 + q) + .010 * math.sin(t * .28 + q * 6.3)) % 1.1 - .05
        cv2.circle(L, (int(X * W / 4 * 16), int(Y * H_ / 4 * 16)), int((.45 + 1.7 * z ** 3) * 16), float((.25 + .75 * a) * (.55 + .45 * math.sin(t * .8 + p * 9)) * (1 - .55 * z)), -1, cv2.LINE_AA, 4)
    L = cv2.resize(cv2.GaussianBlur(L, (0, 0), .9), (W, H_)); lit = cv2.resize(cv2.GaussianBlur(cv2.resize(g, (54, 96), interpolation=cv2.INTER_AREA), (0, 0), 5), (W, H_)).astype(np.float32) / 255
    return np.clip(g + L * (18 + 70 * lit) * amt, 0, 255).astype(np.uint8)

def flagwave(mx, my, t):
    pole = 272.; m = np.clip((pole - mx) / 190, 0, 1) * np.clip((my - 125) / 30, 0, 1) * np.clip((345 - my) / 30, 0, 1); ph = (pole - mx) / 26 - t * 5.2
    return mx + m * 2.2 * np.sin(ph * .8 + 1), my + m * (5.5 * np.sin(ph) + 2.0 * np.sin(ph * 1.9 + .6))

# ------------------------------------------------------------------ the shots: s = source time, returns picture and kind
def shot(n, s, d, t):
    a = SRC[n][1]; ts = s - a; u = ts / d; lit = 1.0
    if n == 'hook':
        if ts < 1.45: return film(('ru_speech', 19.14, 1.6, 75, 20, 440), ts), 'film'
        if ts < 3.95: return film(('ru_speech', 14.40, 2.7, 95, 30, 380), ts - 1.45), 'film'
        return film(('ru_speech', 20.55, 1.62, 95, 20, 440), ts - 3.95), 'film'
    if n == 'n1': g = T21((1500, 1360, 2250), (1500, 1300, 2000), (t - START['hook'] - 5.5) / 3.2, par=(-26, 18)); return (dust(g, t) * (.10 + .34 * soft((t - START['n1'] + .55) / 2.8))).astype(np.uint8), 'dark'
    if n == 'tease': return dust(T21((1500, 1290, 1880), (1510, 1270, 1780), u, par=(-14, 14), lin=True), t), 'full'
    if n == 'n2':
        if s < 4.5: return dust(T21((1510, 1270, 1780), (1510, 1255, 1700), (s - 2.98) / 1.5, par=(14, 26), lin=True), t), 'full'
        if s < 8.25: return recorder((2480, 1270, 1650), (2250, 1140, 2050), (s - 4.5) / 3.75, t * .85, par=(-40, 40), piv=.5), 'full'
        if s < 10.5: return tone(cam('mic43', (3170, 3350, 3150), (3200, 2900, 2250), (s - 8.25) / 2.25, par=(-50, 40), piv=.6, focus=.75, blur=5), 18, 225, .95), 'full'
        return film(('ru_red', 25.0, 2.9, 140, 20, 440), s - 10.5), 'film'
    if n == 'tanks':
        if s < 407.35: return dust(T21((1420, 1600, 3150), (1470, 1400, 2350), (s - a) / 8.3, par=(-70, 45), dolly=(0, 60)), t), 'tape'
        if s < 408.7: return dust(T21((3790, 1420, 2400), (3830, 1400, 2300), (s - 407.35) / 1.35, par=(-20, 20), piv=.75, lin=True), t), 'tape'
        return dust(T21((1500, 1250, 1750), (1500, 1235, 1640), (s - 408.7) / 1.95, par=(-12, 12), lin=True), t), 'tape'
    if n == 'ghosts':
        if s < 425.5: return dust(T21((1500, 1235, 1640), (1505, 1230, 1590), (s - a) / 1.8, par=(12, 24), lin=True), t), 'tape'
        return dust(T21((1500, 1290, 1950), (1540, 1200, 1300), (s - 425.5) / 6.1, par=(-28, 28), dolly=(0, 50)), t), 'tape'
    if n == 'n3':
        if s < 19.55: return tone(cam('x20', (2350, 2600, 4550), (2350, 2150, 3000), (s - a) / 6.2, par=(-90, 70), dolly=(0, 160), piv=.7, focus=.72, blur=4), 20, 235), 'date' if s < 15.85 else 'full'
        if s < 24.05: return tone(cam('four', (1720, 1230, 2150), (1880, 1050, 1500), (s - 19.55) / 4.5, par=(-60, 50), dolly=(0, 60), piv=.6, focus=.6, blur=4), 20, 225), 'full'
        if s < 28.85: return tone(cam('mic43', (1150, 3250, 2900), (1500, 3350, 3500), (s - 24.05) / 4.8, par=(60, -60), piv=.6), 18, 225, .95), 'full'
        if s < 30.55: return tone(cam('inside', (590, 900, 1500), (480, 690, 1050), (s - 28.85) / 1.7, par=(-30, 20), piv=.5), 8, 225, 1.0), 'full'
        return dust(T21((2700, 1740, 3250), (2050, 1720, 3250), (s - 30.55) / 2, par=(-90, 60), piv=.5), t), 'full'
    if n == 'fair': return dust(T21((1330, 2690, 1520), (1410, 2745, 1200), u, par=(-34, 34), piv=.5), t, .6), 'tape'
    if n == 'hist': return dust(T21((1520, 1230, 1500), (1545, 1130, 900), u, par=(-18, 18), dolly=(0, 30)), t), 'tape'
    if n == 'n4': return (dust(T21((1545, 1130, 1050), (1545, 1130, 1010), (t - START['n4'] + .4) / 2.8, par=(-10, 10), lin=True), t) * lerp(.62, .10, soft((t - START['n4'] + .3) / 2.2))).astype(np.uint8), 'dark'
    if n == 'greece':
        if s < 665.3: return dust(T21((1420, 1480, 2650), (1470, 1380, 2250), (s - a) / 4.5, par=(-45, 35)), t), 'tape'
        if s < 666.85: return film(('ru_greece', 28.0, 1.6, 60, 20, 440), s - 665.3), 'film'
        if s < 668.25: return film(('ru_greece', 30.0, 1.42, 100, 20, 440), s - 666.85), 'film'
        if s < 670.0: return film(('ru_greece', 31.6, 1.77, 140, 20, 440), s - 668.25), 'film'
        if s < 670.95: return film(('ru_greece', 33.85, 1.0, 100, 20, 440), s - 670.0), 'film'
        if s < 673.62: return film(('ru_greece', 17.6, 2.9, 150, 20, 440), s - 670.95), 'film'
        if s < 676.45: return film(('ru_greece', 43.6, 3.2, 150, 20, 440), s - 673.62), 'film'
        if s < 678.2: return film(('ru_greece', 35.62, 1.8, 120, 20, 440), s - 676.45), 'greece'
        return film(('ru_greece', 37.48, 3.42, 100, 20, 440), s - 678.2), 'film'
    if n == 'east': return dust(T21((1500, 1290, 1900), (1500, 1260, 1750), u, par=(-14, 14), lin=True), t), 'tape'
    if n == 'n5':
        if s < 40.1: return tone(cam('flag', (262, 372, 730), (236, 330, 560), (t - START['n5'] + .4) / 5, warp=flagwave, t=t), 12, 235, 1.0), 'full'
        return film(('ru_greece', 135.6, 4.4, 100, 20, 440), s - 40.1), 'film'
    if n == 'n6': return recorder((1500, 900, 1500), (2350, 1030, 1150), (t - START['n6'] + .3) / 3.5, t * .85, par=(-30, 30), piv=.5), 'full'
    if n == 'cut': return dust(T21((2050, 1750, 3300), (2350, 1720, 3150), u, par=(-50, 30), lin=True), t), 'tape'
    tc = START['cut'] + 3.7
    if n == 'n7':
        if s < 47.93 - .55: return np.zeros((H_, W), np.uint8), 'black'
        if s < 52.3: return tone(cam('car', (1900, 800, 1480), (1950, 640, 1050), (s - 47.4) / 4.9, lin=True), 15, 230), 'full'
        if s < 56.65: return tone(cam('x20', (2560, 1950, 2350), (2500, 1720, 1700), (s - 52.3) / 4.35, par=(-50, 40), piv=.6, focus=.62, blur=5), 20, 235), 'full'
        g = recorder((1950, 1330, 2560), (1980, 1180, 2050), (s - 56.65) / 3.6, tc * .85, False, par=(-30, 30), piv=.5).astype(np.float32); e = soft((s - 57.3) / 2.6) * 2400 - 240
        return (g * (1 - .97 * np.clip((e - np.arange(H_)[:, None]) / 240, 0, 1))).astype(np.uint8), 'full'
    if n == 'n7b':
        if ts < 3.55: return recorder((2650, 1330, 1900), (2500, 1080, 1250), (t - START['n7b'] + .4) / 3.95, t * .85, par=(30, -40), piv=.5), 'full'
        if ts < 9.55: return voiceprint(.03 + (ts - 3.55) / 5.7, t), 'print'
        return dust(T21((1500, 1290, 1950), (1520, 1230, 1600), (ts - 9.55) / 2.4, par=(-18, 18), lin=True), t), 'full'
    if n == 'n8':
        if s < 74.62: k = max(0, s - 70.65); return film(('ru_speech', 19.10, 1.5, 75, 20, 440), k) if k < 1.45 else film(('ru_speech', 14.40, 1.2, 95, 30, 380), k - 1.45) if k < 2.5 else film(('ru_speech', 20.68, 1.5, 95, 20, 440), k - 2.5), 'film'
        return dust(T21((1420, 1600, 3150), (1450, 1480, 2700), (s - 74.62) / 3, par=(-50, 20)), t), 'full'
    if n == 'last':
        if ts > 1.05: return np.zeros((H_, W), np.uint8), 'black'
        return dust(T21((1540, 1150, 1050), (1545, 1130, 960), u, par=(-8, 8), lin=True), t), 'tape'

yy, xx = np.mgrid[0:H_, 0:W].astype(np.float32); vig = 1 - .42 * np.clip((((xx - 540) / 760) ** 2 + ((yy - 900) / 1250) ** 2), 0, 1) ** 1.5
low = 1 - .80 * np.clip((yy - 1010) / 330, 0, 1) ** 1.2 * np.clip((2180 - yy) / 700, .55, 1); top = 1 - .45 * np.clip((290 - yy) / 260, 0, 1); to8 = lambda m: (np.clip(m, 0, 1) * 255).astype(np.uint8)
MASK = dict(full=to8(vig * low * top), film=to8(np.where((yy > WY) & (yy < WY + 1080), 1 - .35 * np.clip((yy - 1090) / 200, 0, 1), .8)), dark=to8(vig), print=to8(vig ** .5), black=to8(vig * 0))
MASK.update(tape=MASK['full'], greece=MASK['film'], date=MASK['full'])
rng = np.random.default_rng(1); GR = [cv2.GaussianBlur(rng.normal(0, 1, (H_ + 64, W + 64)).astype(np.float32), (0, 0), .8) for _ in range(4)]; GR = [(g / g.std() * 4).astype(np.int16) for g in GR]
def colour(g): return cv2.merge([cv2.convertScaleAbs(g, alpha=.90, beta=3), cv2.convertScaleAbs(g, alpha=.965, beta=2), cv2.convertScaleAbs(g, alpha=1.0, beta=2)])
NAMES = [x[0] for x in SEG]; GAP = {x[0]: x[4] for x in SEG}
def where(t):
    """the shot of a segment already runs in the silence before it, except where the tape is dead"""
    for n in reversed(NAMES):
        if t >= START[n] - GAP[n] - 1e-6: return n
def frame(i):
    t = i / FPS; n = where(t); src, a, b = SRC[n]; d = b - a; s = a + t - START[n]
    if s > b and n != 'last': s = b
    g, kind = shot(n, max(s, a - GAP[n]) if n in ('n7', 'n8') else max(s, a), d, t)
    if kind == 'black': fr = np.zeros((H_, W, 3), np.uint8)
    else:
        g = cv2.multiply(g, MASK[kind], scale=1 / 255); r = np.random.default_rng(i); ox, oy = r.integers(0, 64, 2)
        g = cv2.add(g.astype(np.int16), GR[i % 4][oy:oy + H_, ox:ox + W]).clip(0, 255).astype(np.uint8)
        g = cv2.convertScaleAbs(g, alpha=1 + .012 * math.sin(t * 7.1) + .010 * math.sin(t * 17.3)); fr = colour(g)          # the projector breathes
    if n == 'hook': tag(fr, 'ΒΕΡΟΛΙΝΟ 1941, ΓΙΑ ΤΟΥΣ ΣΟΒΙΕΤΙΚΟΥΣ', False, t)
    if src == 'b' and a <= s <= b: c = s - T0; tag(fr, f'ΑΥΘΕΝΤΙΚΗ ΗΧΟΓΡΑΦΗΣΗ  {int(c // 60):02d}:{int(c % 60):02d}', True, t); meter(fr, t)
    if kind == 'print':
        put(fr, words('ΒΕΡΟΛΙΝΟ, 1941', 40), 230, 245); put(fr, words('ΣΤΟ ΒΑΓΟΝΙ, 1942', 40), 252, 765); put(fr, words('φασματογράφημα των δύο ηχογραφήσεων', 36, (200, 193, 178)), 540, 1246)
    if kind == 'date': k = fade(s, 13.6, 15.9, .5, .3); put(fr, words('ΙΟΥΝΙΟΣ 1942', 104), 540, 520, k); put(fr, words('Φινλανδία', 64), 540, 620, k)
    if kind == 'greece': k = soft((s - 676.50) / .14); put(fr, words('και στην', 66), 540, 560, k); put(fr, words('ΕΛΛΑΔΑ', 236), 540, 740, k)
    for sg, x, y, who, txt in SUB:
        if sg == n and x <= s < y + .02 and s <= b + .3:
            sz = 78 if max(map(len, txt.split('\n'))) < 23 else 68; put(fr, words(txt, sz), 540, 1408 + txt.count('\n') * 6, fade(s, x, y + .02, .1, .07))
            if who: put(fr, words(who, 38, (214, 204, 186)), 540, 1290)
    for sg, x, y, txt in NAR:
        if sg == n and x <= s < y + .02: put(fr, words(txt, 70 if max(map(len, txt.split('\n'))) < 25 else 64, (232, 226, 212)), 540, 1408 + txt.count('\n') * 4, fade(s, x, y + .02, .1, .08))
    return fr
if __name__ == '__main__':
    if sys.argv[1] == 'stills':
        for t in sys.argv[2:]: cv2.imwrite(f'tmp/s_{float(t):06.2f}.jpg', frame(int(round(float(t) * FPS))), [1, 90])
    else:
        from encode import Writer
        k, N = int(sys.argv[1]), int(sys.argv[2]); T = int(round(TOTAL * FPS)); A, B = T * k // N, T * (k + 1) // N
        if not os.path.exists(f'chunks/c{k:02d}.mp4'):
            with Writer(f'chunks/c{k:02d}.mp4') as w:
                for i in range(A, B): w.write(frame(i))
        print('done', k, A, B, flush=True)
