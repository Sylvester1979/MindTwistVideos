"""Episode 11 renderer (Christmas truce 1914), on engine/cine.py. Guide: docs/CINE.md; shots: data/SHOTS.md.
   python3 render11.py stills t1 t2 ...   -> test/still_<t>.jpg      python3 render11.py video f0 f1 out.mp4
   python3 render11.py sfx                -> audio/sfx_times.json (shots of 37 and 41, the brazier, the wind)
Hard cuts on the words. The spreading-ink transition only at the four act changes (INKIN). The only colour is the red of the two
banners (38, 39). The field (01, 05, 23, 35, 43b, 45b, 48) is one frame that comes back changed."""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, '..', '..', 'engine'), HERE]
from cine import *
from encode import Writer
import json, maps11
TL = json.load(open(f'{ROOT}/timeline.json')); T, SHOTS, SUBS, WORDS = TL['T'], TL['shots'], TL['subs'], TL['words']
SH = {s['k']: s for s in SHOTS}; FILM = Film(seed=11); WHITE = (236, 242, 246); FADE_OUT = 2.6
INKIN = {'06': 11, '30': 23, '37': 31, '46': 47}; INKT = .70


def word_t(k, prefix, end=False, nth=0):
    return [w for w in WORDS if w['k'] == k and w['w'].lstrip('«“').startswith(prefix)][nth]['t1' if end else 't0']


# ---------------------------------------------------------------- shots that are numbers: (cam0, cam1), extras
P0 = ((0, 0), (0, 0)); SIDE = ((-26, 26), (0, 0))
SPEC = {
 '01': dict(cam=((.50, .50, 1.06), (.50, .47, 1.34)), dolly=(0, 130), pivot=.35),
 '02': dict(cam=((.55, .43, 1.08), (.56, .39, 1.17)), par=SIDE, pivot=.7, breath=[(895, 1300, .9, 110)]),
 '03': dict(cam=((.46, .42, 1.08), (.46, .37, 1.20)), par=((24, -24), (0, 0)), pivot=.7, breath=[(650, 1010, .8, -110)]),
 '04': dict(cam=((.50, .52, 1.06), (.50, .52, 1.06)), ease=1), '04k': dict(cam=((.50, .52, 1.06), (.50, .52, 1.06)), ease=1),
 '05': dict(cam=((.50, .47, 1.24), (.50, .50, 1.06)), dolly=(90, 0), pivot=.35),
 '07': dict(cam=((.42, .42, 1.22), (.58, .44, 1.22)), par=((-34, 34), (0, 0)), pivot=.45, fog=(.95, (60, -5))),
 '08': dict(cam=((.50, .42, 1.08), (.52, .58, 1.30)), dolly=(0, 120), pivot=.6),
 '09': dict(cam=((.50, .42, 1.08), (.56, .37, 1.28)), par=SIDE, pivot=.75, breath=[(880, 1290, 2.0, -110)]),
 '10': dict(cam=((.50, .54, 1.08), (.50, .51, 1.12)), par=((-14, 14), (0, 0)), pivot=.7, fog=(.75, (38, -3))),
 '12': dict(cam=((.50, .47, 1.05), (.50, .52, 1.20)), dolly=(0, 120), pivot=.6),
 '13': dict(cam=((.52, .62, 1.30), (.51, .38, 1.16)), dolly=(120, 0), pivot=.6),
 '14': dict(cam=((.50, .50, 1.06), (.50, .47, 1.12)), par=((-22, 22), (0, 0)), pivot=.75, focus=(.80, .25), blur=(2.6, 3.0), dead=.28),
 '15': dict(cam=((.40, .40, 1.38), (.47, .48, 1.08)), dolly=(130, 0), pivot=.7),
 '16': dict(cam=((.50, .42, 1.10), (.50, .42, 1.14)), par=((-12, 12), (0, 0)), pivot=.7),
 '17': dict(cam=((.54, .42, 1.08), (.57, .37, 1.40)), dolly=(0, 90), pivot=.6, breath=[(910, 1290, .5, 90), (910, 1290, 2.2, 90)]),
 '18': dict(cam=((.52, .43, 1.06), (.59, .37, 1.40)), dolly=(0, 90), pivot=.5, breath=[(890, 1100, .5, -90), (890, 1100, 2.6, -90)]),
 '20': dict(cam=((.45, .43, 1.08), (.47, .40, 1.15)), par=((22, -22), (0, 0)), pivot=.75, focus=(.75, .35), blur=(3, 2.4), dead=.25),
 '21': dict(cam=((.45, .54, 1.20), (.55, .51, 1.20)), par=((-30, 30), (0, 0)), pivot=.6),
 '22': dict(cam=((.50, .50, 1.06), (.50, .47, 1.12)), par=((-14, 14), (0, 0)), pivot=.6),
 '23': dict(cam=((.50, .52, 1.62), (.50, .50, 1.06)), dolly=(120, 0), pivot=.35),
 '24': dict(cam=((.48, .46, 1.06), (.52, .50, 1.28)), dolly=(0, 130), pivot=.7),
 '25': dict(cam=((.50, .48, 1.06), (.50, .48, 1.22)), dolly=(0, 60), pivot=.8, steam=1),
 '26': dict(cam=((.48, .42, 1.42), (.50, .46, 1.07)), dolly=(120, 0), pivot=.6),
 '27': dict(cam=((.46, .50, 1.12), (.54, .47, 1.12)), par=((-24, 24), (0, 0)), pivot=.7),
 '28': dict(cam=((.50, .42, 1.06), (.50, .40, 1.13)), par=((-14, 14), (0, 0)), pivot=.75, breath=[(620, 1290, 1.4, -110)]),
 '29': dict(cam=((.54, .47, 1.12), (.62, .41, 1.34)), dolly=(0, 80), pivot=.3),
 '31': dict(cam=((.50, .55, 1.06), (.50, .49, 1.26)), dolly=(0, 140), pivot=.5),
 '32': dict(cam=((.44, .42, 1.07), (.44, .39, 1.13)), par=((-14, 14), (0, 0)), pivot=.75, breath=[(690, 1010, 2.2, 110)]),
 '33': dict(cam=((.56, .42, 1.07), (.56, .39, 1.13)), par=((14, -14), (0, 0)), pivot=.75, breath=[(850, 1110, 1.2, -110)]),
 '34': dict(cam=((.50, .54, 1.06), (.50, .52, 1.10)), par=((-14, 14), (0, 0)), pivot=.75, smoke=1),
 '35': dict(cam=((.50, .47, 1.10), (.50, .45, 1.18)), dolly=(0, 60), pivot=.35),
 '36': dict(cam=((.50, .44, 1.07), (.50, .45, 1.16)), dolly=(0, 70), pivot=.6),
 '37': dict(cam=((.50, .50, 1.05), (.47, .46, 1.12)), ease=1.2),
 '38': dict(cam=((.53, .42, 1.06), (.54, .40, 1.12)), ease=1.2), '39': dict(cam=((.50, .42, 1.06), (.50, .39, 1.12)), ease=1.2),
 '40a': dict(key='01', cam=((.50, .48, 1.40), (.50, .47, 1.52)), dolly=(0, 60), pivot=.35),
 '40b': dict(key='04k', cam=((.50, .52, 1.06), (.50, .52, 1.06)), ease=1), '40c': dict(key='16', cam=((.50, .335, 1.50), (.50, .335, 1.52)), ease=1),   # the salute of 16, above the barrel
 '40d': dict(key='05', cam=((.50, .47, 1.52), (.50, .47, 1.46)), pivot=.35),
 '41': dict(cam=((.49, .47, 1.20), (.49, .48, 1.46)), dolly=(0, 60), pivot=.3),
 '43': dict(cam=((.52, .46, 1.06), (.55, .42, 1.17)), par=((22, -22), (0, 0)), pivot=.75, breath=[(905, 975, .8, -120), (905, 975, 3.6, -120)]),
 '43b': dict(key='05', cam=((.50, .49, 1.10), (.50, .49, 1.13)), pivot=.35, fog=(.55, (26, -2))),
 '44': dict(cam=((.50, .58, 1.30), (.50, .50, 1.06)), dolly=(120, 0), pivot=.6),
 '45a': dict(cam=((.50, .54, 1.08), (.55, .57, 1.34)), dolly=(0, 60), pivot=.6),
 '45b': dict(cam=((.50, .50, 1.06), (.50, .47, 1.20)), dolly=(0, 90), pivot=.35),
 '46': dict(cam=((.50, .50, 1.05), (.50, .47, 1.18)), dolly=(0, 130), pivot=.6),
 '47': dict(cam=((.50, .48, 1.22), (.50, .48, 1.10)), pivot=.8, steam=1),
 '48': dict(cam=((.50, .49, 1.36), (.50, .50, 1.05)), dolly=(70, 0), pivot=.35),
}


# the steam of 25 and 47 (the same drawing in both). User 23/12, 23:15: the holly was steaming too, the old mask was a rough polygon over it.
# STEAM = the outline of the steam, SOLID = holly and pudding, both traced in plate px. The steam moves only outside SOLID, comes to life with
# the distance from it, and is taken from a picture where holly and pudding do not exist (fill_solid), so no ink of theirs can travel
STEAM = [(480, 1110), (560, 1005), (535, 960), (555, 912), (620, 890), (690, 876), (714, 848), (708, 808), (634, 762), (612, 710), (634, 648), (660, 622), (674, 578), (738, 538), (792, 540), (802, 564), (848, 554), (878, 508), (864, 480), (800, 476), (764, 452), (768, 424), (728, 392), (724, 348), (754, 298), (788, 268), (784, 218), (836, 158), (890, 144), (932, 174),
         (985, 170), (1024, 160), (1038, 126), (1004, 102), (994, 60), (1014, 26), (1050, -10), (1540, -10), (1540, 366), (1480, 430), (1420, 470), (1382, 482), (1350, 456), (1292, 424), (1248, 442), (1240, 482), (1262, 528), (1294, 560), (1276, 610), (1282, 660), (1256, 724), (1192, 776), (1138, 786), (1108, 756), (1064, 766), (1030, 812), (1036, 848), (1066, 878), (1080, 930), (1056, 962), (1030, 1000), (1056, 1060), (1056, 1110)]
SOLID = [(560 + x / 1.9, 900 + y / 1.9) for x, y in ((-90, 480), (0, 372), (30, 333), (60, 305), (130, 283), (192, 266), (138, 248), (170, 238), (167, 205), (155, 170), (130, 142), (160, 152), (200, 172), (240, 170), (250, 150), (256, 135), (270, 170), (292, 197), (318, 217), (340, 196), (340, 235), (360, 258), (378, 245), (443, 247), (455, 230),
         (443, 197), (480, 208), (505, 172), (508, 127), (545, 153), (582, 133), (596, 102), (612, 128), (660, 130), (707, 112), (672, 150), (652, 180), (662, 212), (679, 229), (632, 232), (598, 248), (588, 268), (650, 275), (715, 297), (765, 322), (836, 372), (930, 480), (930, 800), (-90, 800))]


@functools.lru_cache(None)
def steam(k):
    h, w = scene(k).img.shape[:2]; f = lambda P: cv2.fillPoly(np.zeros((h, w), np.uint8), [np.int32(np.round(P))], 1, cv2.LINE_8)
    so = cv2.dilate(f(SOLID), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13))); away = cv2.distanceTransform(1 - so, cv2.DIST_L2, 5)
    return (cv2.GaussianBlur(f(STEAM).astype(np.float32), (0, 0), 12) * ss(away, 2, 95)).astype(np.float32), fill_solid(scene(k).img, so)
@functools.lru_cache(None)
def smoke34(): return region(scene('34'), [(400, 262), (415, 190), (470, 140), (560, 90), (560, 150), (500, 200), (470, 262)], 12) + region(scene('34'), [(160, 262), (175, 215), (245, 170), (245, 205), (200, 262)], 10)


def nm2(dx, dy, f, seed): return rm(cv2.GaussianBlur(nmap(seed), (0, 0), 14), ((XS + dx) / f) % 1024, ((YS + dy) / f * 1.9) % 1024)


def fogged(o, dm, t, amt, sp):
    """drifting mist: thick far away, thin near. Two layers of soft noise that move at different speeds, lit like the paper."""
    a = nm2(t * sp[0], t * sp[1], 1.5, 3); b = nm2(-t * sp[0] * .45, t * sp[1] * .6, .8, 9); far = np.clip(1.15 - dm * 1.5, .06, 1)
    m = np.clip(amt * far * (.62 + .55 * a + .35 * b), 0, .92)[..., None]; return o * (1 - m) + PAPER * .97 * m


def plain(k, t, s=None):
    s = s or SH[k]; sp = SPEC[k]; key = sp.get('key', k); t0, t1 = s['t0'], s['t1']; brs = sp.get('breath', ())
    d = dict(key=key, span=(t0, t1 + .05), cam=sp['cam'], ease=sp.get('ease', 'soft'), par=sp.get('par', P0), dolly=sp.get('dolly', (0, 0)), pivot=sp.get('pivot', .5))
    if 'focus' in sp: d.update(focus=sp['focus'], blur=sp['blur'], dead=sp['dead'], focus_at=(t0 + .35 * (t1 - t0), t0 + .8 * (t1 - t0)))
    if brs: d['breath'] = [dict(x=x, y=y, t0=t0 + b, dur=1.6, dx=dx, dy=-26, size=74, amt=.36, seed=5 + i) for i, (x, y, b, dx) in enumerate(brs)]
    if sp.get('steam'): w_, d['src'] = steam(key); d['flows'] = [(w_, 6, -46, 1.9, 9, 71)]
    if sp.get('smoke'): d['flows'] = [(smoke34(), 10, -34, 2.0, 8, 43)]
    o = play(d, t)
    if 'fog' in sp:
        sc = scene(key); lin = clamp01((t - t0) / (t1 - t0)); c = mix(*sp['cam'], soft(lin)); mx, my = sc.maps(c); o = fogged(o, rm(sc.dsharp, mx, my), t, *sp['fog'])
    return o


def cam_of(k, t):
    s = SH[k]; sp = SPEC[k]; v = clamp01((t - s['t0']) / (s['t1'] + .05 - s['t0'])); e = sp.get('ease', 'soft'); return mix(*sp['cam'], soft(v) if e == 'soft' else v ** e)


# ---------------------------------------------------------------- 11: the photograph (landscape): from the group to the man who waves
@functools.lru_cache(None)
def photo(): return cv2.imread(f'{ROOT}/plates/11.png').astype(np.float32)


def s11(t):
    # starts at 1.15, from the bottom: the FRELINGHIEN written by hand on the print stays whole and out of frame, not cut to «EN»
    s = SH['11']; u = soft((t - s['t0'] - .15) / (s['t1'] - s['t0'] - .5)); p = photo(); h, w = p.shape[:2]
    z = lerp(1.15, 1.45, u); k = (h - 6) / H / z; cx, cy = lerp(1010, 420, u), lerp(h, 930, u); hw, hh = W / 2 * k, H / 2 * k
    cx, cy = min(max(cx, hw + 3), w - hw - 3), min(max(cy, hh + 3), h - hh - 3)
    return rm(p, (XS - W / 2) * k + cx, (YS - H / 2) * k + cy) * (1 - .55 * ss(YS, 1240, 1480))[..., None]


# ---------------------------------------------------------------- 19, 42: Stockwell's printed account; only the light moves
@functools.lru_cache(None)
def page(n):
    a = cv2.imread(f'{ROOT}/src/rec/leaf{n}.jpg', 0).astype(np.float32); a = cv2.GaussianBlur(a, (0, 0), .7); h, w = a.shape
    g = np.clip(a / 255, 0, 1); pt = cv2.resize(fbm(h // 4, w // 4, 90, 7, 4), (w, h)); f = np.random.default_rng(2).normal(0, 1, (h, w)).astype(np.float32)
    pap = PAPER * (.90 + .10 * pt[..., None]) + (cv2.GaussianBlur(f, (0, 0), 1.0) * 5)[..., None]
    return INK * 1.4 * (1 - g[..., None]) + pap * g[..., None]


def doc(t, n, pts, sy=850, zoom=2.7, x0=None):
    """pts = [(time, x, y, half width)] in px of the 760-px preview of the page: the light goes from one to the next"""
    p = page(n); q = p.shape[1] / 760; c = pts[-1]; cx = ((pts[0][1] + c[1]) / 2 if x0 is None else x0) * q; cy = pts[0][2] * q; k = q / zoom
    mx, my = (XS - W / 2) * k + cx, (YS - sy) * k + cy; o = rm(p, mx, my)
    ins = (ss(mx, -2, 2) * ss(p.shape[1] - mx, -2, 2) * ss(my, -2, 2))[..., None]; sh = np.exp(-np.maximum(-my, 0) / 60)[..., None]; o = o * ins + INK * (2.6 - 1.5 * sh) * (1 - ins)
    ts = [a[0] for a in pts]; f = lambda i: float(np.interp(t, ts, [a[i] for a in pts])); hx, hy, sx = f(1) * q, f(2) * q, f(3) * q
    on = soft((t - pts[0][0] + .25) / .5); hl = np.exp(-np.maximum(np.abs(mx - hx) - sx, 0) ** 2 / (2 * 30 ** 2) - np.maximum(np.abs(my - hy) - 16, 0) ** 2 / (2 * 20 ** 2))[..., None]
    pool = np.exp(-(((XS - W / 2) / 760) ** 2 + ((YS - sy) / 720) ** 2))[..., None]
    return o * lerp(.46 + .42 * pool, .33 + .22 * pool + .55 * hl, on) * (1 + .03 * vnoise(t, 21, 5))


def s19(t):
    a, b = word_t('19', 'Εμείς'), word_t('19', 'Εσείς'); return doc(t, 137, [(a, 470, 527, 92), (b - .35, 470, 527, 92), (b, 512, 527, 134)])
def s42(t):
    a, b = word_t('42', 'Και'), word_t('42', 'πόλεμος', True); return doc(t, 138, [(a, 560, 111, 40), (b, 640, 111, 38), (b + .30, 148, 131, 26)], sy=760, zoom=1.8, x0=400)


# ---------------------------------------------------------------- 35: small lights in both trenches
LIGHTS = [(.300, .398), (.262, .420), (.212, .447), (.150, .487), (.088, .530), (.030, .578), (.700, .398), (.742, .420), (.795, .447), (.858, .487), (.920, .530), (.975, .575)]


def s35(t):
    s = SH['35']; o = plain('35', t) * .92; cam = cam_of('35', t); sc = scene('35')
    for i, (x, y) in enumerate(LIGHTS):
        on = soft((t - s['t0'] - .10 - .14 * ((i * 5) % 12)) / .35)
        if on <= 0: continue
        X, Y, z = sc.screen(cam, x * sc.w, y * sc.h); n = 1 + .22 * vnoise(t, 80 + i, 6) + .10 * vnoise(t, 110 + i, 15); r = (.55 + 1.3 * max(0, y - .38) * 2.6) * z
        d2 = (XS - X) ** 2 + ((YS - Y) * 1.15) ** 2; g = (np.exp(-d2 / (2 * (62 * r) ** 2)) * .42 + np.exp(-d2 / (2 * (15 * r) ** 2)) * .75 + np.exp(-d2 / (2 * (5 * r) ** 2)) * .6) * on * n
        o = o + PAPER * 1.05 * np.clip(g, 0, 1.2)[..., None] * (1 - np.clip(o / 330, 0, .75))
    return np.minimum(o, 250)


# ---------------------------------------------------------------- 36: the brazier lights the faces
# only the flames, traced in plate px: the first mask also caught the fingers on the mug and the trousers behind (found while fixing the holly, 23/12)
FLAMES = [(638, 2012), (650, 1968), (645, 1918), (668, 1878), (682, 1906), (702, 1918), (738, 1892), (746, 1850), (767, 1790), (777, 1850), (792, 1902), (812, 1926), (828, 1902), (838, 1846), (849, 1884), (862, 1914), (874, 1890), (880, 1940), (892, 1966), (898, 2012)]


@functools.lru_cache(None)
def fl36():
    h, w = scene('36').img.shape[:2]; m = cv2.fillPoly(np.zeros((h, w), np.uint8), [np.int32(FLAMES)], 1); d = cv2.distanceTransform(m, cv2.DIST_L2, 5)
    return (cv2.GaussianBlur(m.astype(np.float32), (0, 0), 3) * ss(d, 1, 24)).astype(np.float32), fill_solid(scene('36').img, 1 - m)
EMB = Embers([(540, 1400, 170)], 60, 9, 300)


def s36(t):
    s = SH['36']; sc = scene('36'); v = clamp01((t - s['t0']) / (s['t1'] - s['t0'] + .1)); cam = mix(*SPEC['36']['cam'], soft(v)); mx, my = sc.maps(cam, (0, 0, 70 * v), .6)
    fw, fs = fl36(); o = flow_sample(sc.img, mx, my, t, [(fw, 3, -170, .5, 12, 63)], fs)
    o = lamp(o, mx, my, t, 765, 1960, r=820, base=.62, gain=.46, flick=1.7, core=120, glow=(.10, .7), f=((.10, 5.5), (.05, 13)), seed=3)
    X, Y, z = sc.screen(cam, 765, 1985); e = EMB; e.at = [(X / z, Y / z, 150)]; return e.apply(o, t, z)


# ---------------------------------------------------------------- 37, 41: the shots in the air. Three with «τρεις πυροβολισμοί στον αέρα», two with «δύο πυροβολισμούς»
@functools.lru_cache(None)
def shots_at():
    a, b = word_t('37', 'τρεις'), word_t('37', 'αέρα', True); c, d = word_t('41', 'δύο'), word_t('41', 'αέρα', True)
    return dict(s37=[a + .02, a + .02 + (b - a) * .40, a + .02 + (b - a) * .80], s41=[c + .02, c + .02 + (d - c) * .52])


def gunfire(o, t, times, X, Y, z, size, up=(.10, -1)):
    """muzzle flash (2 frames bright, 3 dying) and the smoke that stays"""
    for i, a in enumerate(times):
        p = t - a
        if p < 0: continue
        for j in range(3): o = puff(o, X + up[0] * size * .5 + 6 * j, Y - size * (.35 + .28 * j), p - .03 * j, 2.4, (46 + 22 * j) * z, -(70 + 34 * j) * z, size * (.95 + .25 * j), .55, 40 + 3 * i + j)
        if p < .20:
            f = math.exp(-p / .045); ang = np.arctan2(YS - Y, XS - X); r = np.hypot(XS - X, YS - Y); r0 = np.random.default_rng(90 + i)
            star = sum(np.exp(-((np.angle(np.exp(1j * (ang - (-1.5 + d))))) / w) ** 2) * l for d, w, l in zip(r0.uniform(-1.1, 1.1, 7), r0.uniform(.05, .13, 7), r0.uniform(.5, 1.1, 7)))
            g = np.exp(-(r / (size * .34)) ** 2) * 1.5 + star * np.exp(-r / (size * .75)) * 1.2 + np.exp(-(r / (size * 3.6)) ** 2) * .34
            o = o + (PAPER * 1.12 - o * .4) * np.clip(g * f, 0, 1.3)[..., None].astype(np.float32); o = o * (1 + .10 * f)
    return o


def s37(t):
    sc = scene('37'); cam = cam_of('37', t); o = plain('37', t); my = sc.maps(cam)[1] / sc.h
    o = o * (.60 + .36 * ss(my, .10, .78))[..., None]                                  # dawn: the light is still at the horizon
    X, Y, z = sc.screen(cam, .312 * sc.w, .126 * sc.h); return gunfire(o, t, shots_at()['s37'], X, Y, z, 150)


def s41(t):
    s = SH['41']; sp = SPEC['41']; sc = scene('41'); v = clamp01((t - s['t0']) / (s['t1'] + .05 - s['t0'])); cam = mix(*sp['cam'], soft(v)); o = plain('41', t) * .82
    X, Y, z = sc.screen(cam, .4775 * sc.w, .4685 * sc.h); return gunfire(o, t, shots_at()['s41'], X, Y, z, 58)


# ---------------------------------------------------------------- 38, 39: the cloths. Red paint on the folds, a light wind
CLOTH = {'38': (['Merry', 'Christmas'], [(.262, .188), (.872, .232), (.868, .462), (.246, .462)], [(.19, .13), (.93, .19), (.95, .54), (.17, .52)], .20, 9),
         '39': (['Thank you'], [(.165, .222), (.835, .218), (.832, .392), (.168, .396)], [(.10, .165), (.90, .165), (.90, .45), (.10, .45)], None, 6)}


@functools.lru_cache(None)
def cloth(k):
    lines, q, m, pole, amp = CLOTH[k]; a = scene(k).img; h, w = a.shape[:2]; f = lambda P: np.float32([(x * w, y * h) for x, y in P])
    S = 2; bw, bh = 1100, 620 if len(lines) > 1 else 420; im = Image.new('L', (bw * S, bh * S), 0); d = ImageDraw.Draw(im); y = 0
    size = (330 if len(lines) > 1 else 330) * S; ft = font('hand', size, 700)
    while max(ft.getlength(l) for l in lines) > bw * S * .97: size -= 6; ft = font('hand', size, 700)
    lh = bh * S / len(lines)
    for i, l in enumerate(lines): d.text((bw * S / 2, lh * (i + .5)), l, font=ft, fill=255, anchor='mm', stroke_width=5 * S, stroke_fill=255)
    al = np.asarray(im).astype(np.float32) / 255; n = cv2.resize(nmap(5), (bw * S, bh * S)); al = np.clip((cv2.GaussianBlur(al, (0, 0), 2.4) + n * .10 - .42) * 5, 0, 1)    # brush edge
    al = al * np.clip(.86 + .20 * cv2.resize(nmap(9), (bw * S, bh * S), interpolation=cv2.INTER_CUBIC), 0, 1)
    M = cv2.getPerspectiveTransform(np.float32([(0, 0), (bw * S, 0), (bw * S, bh * S), (0, bh * S)]), f(q)); al = cv2.warpPerspective(al, M, (w, h), flags=cv2.INTER_AREA)
    lum = cv2.GaussianBlur(a, (0, 0), 1.2).mean(2, keepdims=True) / 228; col = np.array([36, 34, 158], np.float32) * np.clip(lum, 0, 1.08)
    out = a * (1 - al[..., None] * .93) + col * al[..., None] * .93; z = np.zeros((h, w), np.float32); cv2.fillPoly(z, [f(m).astype(np.int32)], 1.0)
    return out, cv2.GaussianBlur(z, (0, 0), 16), pole, amp


def banner(k):
    def f(t):
        img, m, pole, amp = cloth(k); sc = scene(k); cam = cam_of(k, t); mx, my = sc.maps(cam); w = rm(m, mx, my); x = mx / sc.w
        fr = np.clip((x - pole) / .70, 0, 1) ** 1.2 if pole is not None else np.clip(np.sin(np.clip((x - .1) / .8, 0, 1) * np.pi), 0, 1) ** .8
        g = 1 + .5 * vnoise(t, 61, .9); ph = x * 9.0 - t * 5.2 + my / sc.h * 3
        dx, dy = amp * .55 * np.sin(ph * 1.3 + 1) * fr * w * g, amp * np.sin(ph) * fr * w * g
        return rm(img, mx + dx, my + dy) * (1 + .055 * np.cos(ph) * fr * w * g)[..., None]
    return f


# ---------------------------------------------------------------- 45c: the two portraits side by side
def s45c(t):
    s = SH['45c']; v = clamp01((t - s['t0']) / (s['t1'] - s['t0'])); out = np.zeros((H, W, 3), np.float32)
    for k, cx, cy, x0 in (('02', .585, .42, 0), ('03', .44, .37, W // 2)):
        sc = scene(k); o = rm(sc.img, *sc.maps((cx, cy, lerp(1.0, 1.04, v)))); X = sc.screen((cx, cy, lerp(1.0, 1.04, v)), cx * sc.w, 0)[0]; a = int(min(max(X - W / 4, 0), W / 2)); out[:, x0:x0 + W // 2] = o[:, a:a + W // 2]
    out[:, W // 2 - 4:W // 2 + 4] = INK * 1.2; return out


# ---------------------------------------------------------------- maps
def g06(t):
    s = SH['06']; d = s['t1'] - s['t0']; return maps11.g06(clamp01((t - s['t0']) / d), lab=(word_t('06', 'Φρελινγκιέν') - s['t0']) / d)
def g30(t):
    s = SH['30']; d = s['t1'] - s['t0']; u = lambda x: (x - s['t0']) / d; a, b = word_t('30', 'γίνονται'), word_t('30', 'μετώπου'); n = len(maps11.TRUCES)
    return maps11.g30(clamp01(u(t)), t, [u(lerp(a, b, i / (n - 1))) for i in range(n)])


# ---------------------------------------------------------------- 04 + 04k (and 40b): the bow (user 23/12: the hard swap was too abrupt)
# BOW=A one real movement (bow11.py) · BOW=B nobody moves: a soft dissolve to a closer view of the bowed men. Both: slow push, dissolve to 05
import bow11
BOW = os.environ.get('BOW', 'A'); DISS = {'05': (.08, .55)}


def view(img, cam): mx, my = scene('04').maps(cam); return rm(img, mx, my)


def moving(t, at, dur, n=4):
    """the plate at t, with the soft trace a camera shutter leaves (half a frame, 4 samples)"""
    f = lambda x: bow11.bow(round((x - at) / dur, 4) if x < at + dur else 1., round(clamp01((x - at - dur) / .9), 3)).astype(np.float32)
    return sum(f(t + (i - (n - 1) / 2) / n / 60) for i in range(n)) / n if at < t < at + dur else f(t)


def s04(t):
    a, b = SH['04']['t0'], SH['04k']['t1'] + .65; v = clamp01((t - a) / (b - a)); cam = mix((.50, .52, 1.06), (.50, .47, 1.17), v)
    if BOW == 'A': return view(moving(t, 12.42, .90), cam)
    m = soft((t - 12.50) / .45); o = view(scene('04').img, cam) if m < 1 else 0
    return o * (1 - m) + (view(scene('04k').img, mix((.50, .41, 1.44), (.50, .41, 1.50), clamp01((t - 12.5) / 1.5))) * m if m > 0 else 0)


def s40b(t):
    v = clamp01((t - SH['40b']['t0']) / 1.1)
    if BOW == 'A': return view(moving(t, 133.46, .82), mix((.50, .50, 1.08), (.50, .49, 1.12), v))
    return view(scene('04k').img, mix((.50, .41, 1.40), (.50, .41, 1.46), v))


SPECIAL = {'04': s04, '04k': s04, '40b': s40b, '06': g06, '11': s11, '19': s19, '30': g30, '35': s35, '36': s36, '37': s37, '38': banner('38'), '39': banner('39'), '41': s41, '42': s42, '45c': s45c}
shot = lambda k, t: SPECIAL[k](t) if k in SPECIAL else plain(k, t)

# ---------------------------------------------------------------- text on screen: (lines, size, y, in, out from the end)
CARDS = {
 '01': (['26 Δεκεμβρίου 1914'], 64, .13, .35, -.15),
 '07': (['25 Δεκεμβρίου 1914'], 64, .13, .35, -.2), '11': (['Φρελινγκιέν, Χριστούγεννα 1914', '*Αυθεντική φωτογραφία, αποκατάσταση με AI'], 54, .735, .4, -.1),
 '12': (['Οι Γερμανοί κρατούσαν το ζυθοποιείο του χωριού'], 43, .105, .2, -.05), '19': (['Από τη μαρτυρία του Στόκγουελ'], 50, .13, .3, -.1),
 '30': (['Βρετανικό μέτωπο', '25 Δεκεμβρίου 1914'], 56, .085, .8, -.15),
 '31': (['6ο Τάγμα Gordon Highlanders'], 52, .13, .4, -.15), '37': (['26 Δεκεμβρίου 1914'], 64, .735, .55, 2.75), '42': (['Από τη μαρτυρία του Στόκγουελ'], 50, .13, .3, -.1),
 '45b': (['1918'], 84, .13, .3, -.1), '46': (['Φρελινγκιέν, Δεκέμβριος 2014'], 60, .10, .8, -.15),
}


def card(img, k, t):
    lines, size, y, ti, to = CARDS[k]; s = SH[k]; a0 = word_t(k, ti) if isinstance(ti, str) else s['t0'] + ti; b = s['t0'] + to if to > 0 else s['t1'] + to
    a = clamp01((t - a0) / .35) * (clamp01((b - t) / .25) if to else 1.0)
    if a <= 0: return img
    al = [text_layer([l.lstrip('*')], 'serif', int(size * .74) if l[0] == '*' else size, 560) for l in lines]; hh = [int(x.shape[0] * .78) for x in al]; cy = H * y; Y = cy
    if k != '11': img = band(img, int(cy - hh[0] / 2 - 6), int(cy + sum(hh) - hh[0] / 2 + 6), .46 * a, 90)
    for x, h_ in zip(al, hh): img = paste_alpha(img, x, W / 2, Y, WHITE, a, shadow=1.0); Y += h_
    return img


# ---------------------------------------------------------------- subtitles (as in ep10)
SUBY = 1610


@functools.lru_cache(None)
def sub_alpha(text):
    size = 58
    while True:
        al = text_layer([text], 'serif', size, 560)
        if al.shape[1] < W - 80 or size <= 40: return al
        size -= 2


@functools.lru_cache(None)
def sub_windows():
    txt, bands = [], []
    for i, s in enumerate(SUBS):
        a, b = s['t0'] - .05, s['t1'] + .1
        if i + 1 < len(SUBS): b = min(b, SUBS[i + 1]['t0'] - .05)
        txt.append((a, b, s['text']))
        if bands and a - bands[-1][1] < .25: bands[-1][1] = b
        else: bands.append([a, b])
    return txt, bands


def subtitles(img, t):
    txt, bands = sub_windows(); env = lambda a, b: clamp01((t - a) / .1) * clamp01((b - t) / .1)
    for a, b in bands:
        if a <= t <= b: img = band(img, SUBY - 48, SUBY + 48, .62 * env(a, b), 70)
    for a, b, text in txt:
        if a <= t <= b: img = paste_alpha(img, sub_alpha(text), W / 2, SUBY, WHITE, env(a, b), shadow=1.0, rough=False)
    return img


# ---------------------------------------------------------------- compose
def comp(t):
    i = max(j for j, s in enumerate(SHOTS) if s['t0'] <= t + 1e-6); k = SHOTS[i]['k']; o = shot(k, t)
    if k in INKIN and t < SHOTS[i]['t0'] + INKT: o = ink_reveal(shot(SHOTS[i - 1]['k'], t), o, (t - SHOTS[i]['t0']) / INKT, INKIN[k])
    if k in DISS and t < SHOTS[i]['t0'] + sum(DISS[k]): q = soft((t - SHOTS[i]['t0'] - DISS[k][0]) / DISS[k][1]); o = shot(SHOTS[i - 1]['k'], t) * (1 - q) + o * q
    return card(o, k, t) if k in CARDS else o


def frame(t, fi):
    o = comp(t) * (clamp01(t / .25) * ease(clamp01((T - t) / FADE_OUT))); o = FILM.apply(o, fi, t, strength=.9)
    if not os.environ.get('NOSUBS'): o = subtitles(o, t)
    return np.clip(o, 0, 255).astype(np.uint8)


if __name__ == '__main__':
    if sys.argv[1] == 'stills':
        os.makedirs(f'{ROOT}/test', exist_ok=True)
        for a in sys.argv[2:]: cv2.imwrite(f'{ROOT}/test/still_{a}.jpg', frame(float(a), int(round(float(a) * 30))), [1, 90]); print(a, flush=True)
    elif sys.argv[1] == 'sfx':
        o = dict(shots_at(), brazier=[SH['36']['t0'], SH['36']['t1']], wind=[[0, SH['06']['t0'] + .3], [SH['43b']['t0'], SH['43b']['t1']]]); json.dump(o, open(f'{ROOT}/audio/sfx_times.json', 'w'), indent=1); print(o)
    else:
        with Writer(sys.argv[4]) as w:
            for i in range(int(sys.argv[2]), int(sys.argv[3])):
                w.write(frame(i / 30, i))
                if i % 60 == 0: print(i, flush=True)
