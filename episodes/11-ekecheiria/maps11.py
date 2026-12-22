"""Episode 11 maps (06: Frelinghien on the border; 30: the truces along the British front). Real geography.
   MT_ROOT=/home/user/ep11 python3 maps11.py   -> $MT_ROOT/test/map_<shot>_<u>.jpg
Data: OpenStreetMap (Overpass, $MT_ROOT/map/osm.json, bbox 50.47-50.91 N, 2.52-3.22 E): rivers, canals, woods, roads
(no motorways), the state border, places. The front line and the truce points are ours, from hamlets named in the sources
(good to a few hundred metres). TRUCES = units whose war diaries or letters record a truce on 25/12/1914, by place
(The Long, Long Trail, «Legends, myths and realities: the Christmas Truce, 1914»)."""
import sys, os, json, functools, math
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'engine'))
from eng import *
from eng import _ink_noise

LON0, LON1, LAT0, LAT1 = 2.52, 3.22, 50.47, 50.91
COSL = math.cos(math.radians(50.69))
CW = 6000; CH = int(CW * (LAT1 - LAT0) / ((LON1 - LON0) * COSL)); PXKM = CW / ((LON1 - LON0) * 111.32 * COSL)
FREL = (2.9323, 50.7122)
NIGHT = np.array([34, 30, 28], np.float32); CREAM = np.array([198, 214, 226], np.float32); GLOW = np.array([176, 222, 250], np.float32)
FRONT = [(2.965, 50.905), (2.975, 50.875), (2.962, 50.846), (2.930, 50.824), (2.885, 50.813), (2.868, 50.800), (2.862, 50.785),
         (2.868, 50.768), (2.886, 50.757), (2.902, 50.746), (2.914, 50.7375), (2.9185, 50.7295), (2.9215, 50.720), (2.9268, 50.7115),
         (2.9275, 50.700), (2.938, 50.690), (2.940, 50.682), (2.928, 50.668), (2.905, 50.652), (2.881, 50.639), (2.862, 50.627),
         (2.847, 50.6185), (2.826, 50.612), (2.806, 50.605), (2.792, 50.598), (2.776, 50.590), (2.771, 50.582), (2.768, 50.575),
         (2.760, 50.563), (2.757, 50.548), (2.765, 50.532), (2.760, 50.517), (2.756, 50.470)]
TRUCES = [('ποταμός Ντουβ · 1st Royal Warwickshire', 2.888, 50.756), ('δάσος Πλουγκστέρτ · 1st Somerset, 1st Rifle Brigade', 2.9075, 50.7425),
          ('Λε Γκερ · 1st East Lancashire, 1st Hampshire', 2.9185, 50.7295), ('Φρελινγκιέν · 2nd Royal Welch Fusiliers', 2.9268, 50.7115),
          ('Ουπλίν · 2nd Argyll & Sutherland', 2.929, 50.698), ("Λ'Επινέτ · 2nd Leinster", 2.940, 50.684),
          ('Ρουζ Μπαν · 2nd Scots Guards, 6th Gordon', 2.849, 50.6195), ('Ομπέρ · 2nd Northamptonshire, 2nd Devonshire', 2.806, 50.605),
          ('Νεβ Σαπέλ · 1st Royal Irish Rifles', 2.773, 50.586), ('Ρισμπούρ · 39th Garhwal Rifles', 2.761, 50.565)]


def proj(lon, lat):
    return (np.asarray(lon, float) - LON0) / (LON1 - LON0) * CW, (LAT1 - np.asarray(lat, float)) / (LAT1 - LAT0) * CH


def smooth_line(lonlat, n=1400):
    """Catmull-Rom through the points, evenly spaced, map px."""
    P = np.stack(proj(*np.array(lonlat).T), 1); P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); out = []
    for i in range(1, len(P) - 2):
        a, b, c, d = P[i - 1:i + 3]
        for u in np.linspace(0, 1, 40, endpoint=False):
            out.append(.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u ** 2 + (3 * b - a - 3 * c + d) * u ** 3))
    q = np.array(out); s = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]; t = np.linspace(0, s[-1], n)
    return np.stack([np.interp(t, s, q[:, 0]), np.interp(t, s, q[:, 1])], 1)


def lines(lst, w, fill=False):
    lay = np.zeros((CH, CW), np.uint8)
    for p in lst:
        q = np.round(p * 8).astype(np.int32)
        if fill: cv2.fillPoly(lay, [q], 255, cv2.LINE_AA, shift=3)
        else: cv2.polylines(lay, [q], False, 255, w, cv2.LINE_AA, shift=3)
    return lay.astype(np.float32) / 255


def dashed(lst, w, on=26, off=14, dot=True):
    out = []
    for p in lst:
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
        if s[-1] < 4: continue
        t = 0
        while t < s[-1]:
            tt = np.linspace(t, min(t + on, s[-1]), 6); out.append(np.stack([np.interp(tt, s, p[:, 0]), np.interp(tt, s, p[:, 1])], 1))
            if dot:
                m = min(t + on + off, s[-1]); out.append(np.array([[np.interp(m, s, p[:, 0]), np.interp(m, s, p[:, 1])]] * 2) + [[0, 0], [2, 0]])
            t += on + 2 * off
    return lines(out, w)


@functools.lru_cache(None)
def ink_map():
    """everything that does not move, as ink density 0..1. Cached on disk."""
    path = f'{ROOT}/map/ink_v2.png'
    if os.path.exists(path): return cv2.imread(path, 0).astype(np.float32) / 255
    k = {x: [] for x in ('river', 'lys', 'canal', 'wood', 'road', 'main', 'border')}
    for e in json.load(open(f'{ROOT}/map/osm.json'))['elements']:
        g = e.get('geometry'); t = e.get('tags', {})
        if e['type'] != 'way' or not g: continue
        p = np.stack(proj([q['lon'] for q in g], [q['lat'] for q in g]), 1)
        if t.get('waterway') == 'river': k['lys' if ('Lys' in t.get('name', '') and 'Vieille' not in t.get('name', '')) or 'Leie' in t.get('name', '') else 'river'].append(p)
        elif t.get('waterway') == 'canal': k['canal'].append(p)
        elif t.get('landuse') == 'forest' or t.get('natural') == 'wood': k['wood'].append(p)
        elif t.get('boundary'): k['border'].append(p)
        elif t.get('highway') in ('primary', 'secondary'): k['main'].append(p)
        elif 'highway' in t: k['road'].append(p)
    noise = cv2.resize(_ink_noise(33), (CW, CH)); A = np.zeros((CH, CW), np.float32)

    def add(l, a): A[:] = 1 - (1 - A) * (1 - np.clip(l, 0, 1) * a * (.82 + .18 * noise))
    wood = lines(k['wood'], 1, True); h = np.zeros((CH, CW), np.uint8)
    for x in range(-CH, CW, 11): cv2.line(h, (x, CH), (x + CH, 0), 255, 1, cv2.LINE_AA)
    tree = np.zeros((CH, CW), np.uint8); r = np.random.default_rng(5)
    for x, y in zip(r.integers(0, CW, 90000), r.integers(0, CH, 90000)):
        if wood[y, x] > .5: cv2.circle(tree, (int(x), int(y)), int(r.integers(4, 8)), 255, 1, cv2.LINE_AA)
    add(wood, .12); add(wood * h / 255., .3); add(tree / 255., .45)
    add(lines(k['road'], 2), .20); add(lines(k['main'], 3), .30)
    add(lines(k['canal'], 3), .45); add(lines(k['river'], 3), .55)
    lys = lines(k['lys'], 17); core = lines(k['lys'], 8); A[:] = A * (1 - lys)          # the Lys: two banks with pale water between
    add(np.clip(lys - core, 0, 1), .9)
    add(dashed(k['border'], 6), .62)
    A = np.clip(A, 0, 1); cv2.imwrite(path, (A * 255).astype(np.uint8)); return A


@functools.lru_cache(None)
def front_px():
    """the two facing trench lines: British (west) and German (east), 260 m apart on the map."""
    q = smooth_line(FRONT); d = np.gradient(q, axis=0); d /= np.hypot(*d.T)[:, None]; n = np.stack([-d[:, 1], d[:, 0]], 1)
    g = .13 * PXKM; zig = np.sign(np.sin(np.arange(len(q)) * .9))[:, None] * 2.2
    west = 1 if (n[:, 0] < 0).mean() > .5 else -1
    return q, q + n * (west * g) + n * zig, q - n * (west * g) + n * zig


def cam(lon, lat, km):
    """km = the width of the frame in kilometres."""
    x, y = proj(lon, lat); s = W / (km * PXKM)
    return np.float32([[s, 0, W / 2 - x * s], [0, s, H / 2 - y * s]])


def base(M, dark=False):
    s = M[0, 0]; A = ink_map()
    a = cv2.warpAffine(A, M, (W, H), flags=cv2.INTER_AREA if s < 1 else cv2.INTER_LINEAR)
    if s < .75: a = np.clip(a * 1.25, 0, 1)
    pt = cv2.resize(fbm(H // 2, W // 2, 150, 61, 4), (W, H))[..., None]
    if dark: bg = NIGHT * (.80 + .45 * pt); fg = CREAM; a = a * .62
    else: bg = PAPER * 1.03 * (.92 + .10 * pt); fg = INK
    return bg * (1 - a[..., None]) + fg * a[..., None]


def to(M, p): return np.asarray(p) @ M[:, :2].T + M[:, 2]


def stroke(img, pts, w, col, a):
    if a <= 0 or len(pts) < 2: return img
    l = np.zeros((H, W), np.uint8); cv2.polylines(l, [np.round(pts * 8).astype(np.int32)], False, 255, w, cv2.LINE_AA, shift=3)
    l = (l.astype(np.float32) / 255 * a * (.85 + .15 * _ink_noise(31)))[..., None]
    return img * (1 - l) + col * l


def trenches(img, M, a=1.0, col=INK, w=9):
    _, b, g = front_px()
    return stroke(stroke(img, to(M, b), w, col, a), to(M, g), w, col, a)


def text(img, M, lonlat, s, size, a=1.0, col=INK, dx=0, dy=0, wght=600, track=0, halo=PAPER, ital=False):
    if a <= 0: return img
    x, y = to(M, np.stack(proj(*lonlat))); al = text_layer([s], 'serif', size, wght, track=track)
    gl = cv2.GaussianBlur(cv2.dilate(al, np.ones((9, 9), np.uint8)), (0, 0), 7)
    img = paste_alpha(img, gl, x + dx, y + dy, halo, a * .92, rough=False)
    return paste_alpha(img, al, x + dx, y + dy, col, a)


def dot(img, M, lonlat, r, a=1.0, ring=True):
    x, y = to(M, np.stack(proj(*lonlat))); l = np.zeros((H, W), np.uint8); c = (int(round(x * 8)), int(round(y * 8)))
    cv2.circle(l, c, int(r * 8), 255, -1, cv2.LINE_AA, 3)
    if ring: cv2.circle(l, c, int((r + 11) * 8), 255, 5, cv2.LINE_AA, 3)
    l = (l.astype(np.float32) / 255 * a)[..., None]; return img * (1 - l) + INK * l


def g06(u, lab=.62):
    """«Μία μέρα νωρίτερα, στο γαλλικό χωριό Φρελινγκιέν,» lab: when «Φρελινγκιέν» is said (0..1 of the shot)."""
    z = ease(clamp01(u / .86)); km = 26 * (8.6 / 26) ** z
    M = cam(lerp(2.915, FREL[0] - .002, z), lerp(50.722, FREL[1] - .004, z), km); o = trenches(base(M), M, ease(clamp01((u - .05) / .3)), w=int(lerp(7, 11, z)))
    far = 1 - ease(clamp01((z - .35) / .4))
    o = text(o, M, (2.8846, 50.8522), 'Υπρ', 52, far, dy=-44); o = text(o, M, (3.0635, 50.6366), 'Λιλ', 60, far, dy=-50)
    o = text(o, M, (2.8822, 50.6867), 'Αρμαντιέρ', 46, max(far, .0), dy=44)
    for p in ((2.8846, 50.8522), (3.0635, 50.6366), (2.8822, 50.6867)): o = dot(o, M, p, 9, far, False)
    o = text(o, M, (2.985, 50.688), 'ΓΑΛΛΙΑ', int(lerp(66, 74, z)), .9, wght=600, track=16); o = text(o, M, (2.985, 50.7415), 'ΒΕΛΓΙΟ', int(lerp(66, 74, z)), .9, wght=600, track=16) if z < .5 else o
    near = ease(clamp01((z - .55) / .35))
    o = text(o, M, (2.9005, 50.7015), 'Βρετανοί', 58, near, wght=520); o = text(o, M, (2.957, 50.7015), 'Γερμανοί', 58, near, wght=520)
    a = ease(clamp01((u - lab + .04) / .14)); o = dot(o, M, FREL, lerp(6, 17, z), clamp01(u / .2)); o = text(o, M, FREL, 'Φρελινγκιέν', 92, a, dy=-98, dx=60, wght=680)
    return o * vignette()


def g30(u, t=0.0, at=None):
    """«…εκεχειρίες γίνονται σε πολλά σημεία του βρετανικού μετώπου.» The lights come on one by one, north to south. at: u of each light."""
    at = at or [.16 + .066 * i for i in range(len(TRUCES))]
    M = cam(lerp(2.893, 2.862, ease(u)), lerp(50.690, 50.662, ease(u)), lerp(17.5, 16.0, ease(u))); o = trenches(base(M, True), M, .95, CREAM, 6)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    for i, (_, lon, lat) in enumerate(TRUCES):
        a = ease(clamp01((u - at[i]) / .05))
        if a <= 0: continue
        x, y = to(M, np.stack(proj(lon, lat))); r2 = (xx - x) ** 2 + (yy - y) ** 2; fl = 1 + .07 * math.sin(t * 9 + i * 2.1) + .04 * math.sin(t * 23 + i); burst = 1 + .9 * math.exp(-((u - at[i]) / .035) ** 2)
        g = (np.exp(-r2 / (2 * 74 ** 2)) * .42 * burst + np.exp(-r2 / (2 * 26 ** 2)) * .65) * a * fl; c = np.clip(1.6 - np.sqrt(r2) / 9, 0, 1) * a
        o = o + (GLOW - o * .35) * np.clip(g, 0, 1)[..., None]; o = o * (1 - c[..., None]) + np.array([232, 246, 254], np.float32) * c[..., None]
    o = text(o, M, FREL, 'Φρελινγκιέν', 56, 1, CREAM * 1.1, dx=205, dy=2, halo=NIGHT); o = text(o, M, (2.955, 50.6366), 'Λιλ →', 50, .55, CREAM, halo=NIGHT)
    return np.clip(o, 0, 255) * vignette()


if __name__ == '__main__':
    os.makedirs(f'{ROOT}/test', exist_ok=True)
    for n, f, us in (('06', g06, (.05, .45, .8, 1.)), ('30', g30, (.1, .45, 1.))):
        for u in us: cv2.imwrite(f'{ROOT}/test/map_{n}_{int(u * 100):03d}.jpg', np.clip(f(u), 0, 255).astype(np.uint8), [1, 88])
    print('ok', CW, CH, round(PXKM, 1), 'px/km')
