"""Episode 8 renderer: Brown & Stigler (20/12/1943). Copy of render06.py; data-driven: timeline.json + MOVES below.
   python3 render08.py stills t1 t2 ...      -> test/still_<t>.jpg
   python3 render08.py video f0 f1 out.mp4    -> frames [f0,f1)
   python3 render08.py borderchk               -> margin check of every plate move
Plates: $MT_ROOT/plates/<k>.png (prep08.py: S16 cropped, red airmail stripes on S27/S35). S19 reuses S02, tighter.
Drawn here: G18 map (Sweden arrow, then the arrow home), G21 map (Bremen -> North Sea -> Seething), G28 the letter
(English original, AH91 wording, handwriting face, label «απόσπασμα»), the dedication written on the blank page of S35
(English original, Inq13 wording). No end card (user 9/12): the video ends on S37."""
import sys, os, json, subprocess, functools, math
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'engine'))
from eng import *
from eng import _ink_noise, FONT
FONT['mono'] = '/usr/share/fonts/truetype/freefont/FreeMono.ttf'

TL = json.load(open(f'{ROOT}/timeline.json'))
T, SHOTS, SUBS = TL['T'], TL['shots'], TL['subs']
XF = 0.6                       # crossfade between shots (s)
FADE_OUT = 2.6                 # the last image fades out slowly, a farewell (user 9/12)
FILM, MOTES = Film(seed=8), Motes(n=50, seed=5)
INKC = np.array([40, 44, 50], np.float32)
WHITE = (236, 242, 246)
PLATE_OF = {'S19': 'S02'}      # the salute again, tighter (storyboard)

# camera: (cx, cy, zoom) in plate fractions, start -> end; par = (px, py, pz) at the end; light = brightness at the end
# rot = (deg at start, deg at end); shake = hand-held shake (S08 fighters)
D = dict(par=(6, 0, 60), motes=0.0, flick=0.0, light=1.0, rot=(0.0, 0.0), shake=0.0)
MOVES = {
    'S01': dict(c=((0.50, 0.45, 1.05), (0.50, 0.42, 1.25))),                         # push
    'S02': dict(c=((0.50, 0.45, 1.05), (0.50, 0.42, 1.18)), par=(0, 0, 40)),         # slow push
    'S03': dict(c=((0.40, 0.50, 1.20), (0.60, 0.50, 1.20)), par=(12, 0, 30)),        # pan
    'S04': dict(c=((0.50, 0.42, 1.05), (0.50, 0.40, 1.25))),                         # push
    'S05': dict(c=((0.50, 0.55, 1.30), (0.50, 0.50, 1.05)), par=(0, 0, -50)),        # pull-back
    'S06': dict(c=((0.50, 0.50, 1.05), (0.50, 0.45, 1.25))),                         # push
    'S07': dict(c=((0.50, 0.50, 1.25), (0.50, 0.50, 1.05)), par=(0, 0, -40)),        # slow pull-back
    'S08': dict(c=((0.50, 0.50, 1.12), (0.50, 0.50, 1.22)), shake=1.0),              # light shake
    'S09': dict(c=((0.50, 0.50, 1.05), (0.50, 0.50, 1.20))),                         # slow push
    'S10': dict(c=((0.42, 0.50, 1.20), (0.58, 0.50, 1.20)), par=(12, 0, 30), flick=0.3),   # slow pan
    'S11': dict(c=((0.50, 0.50, 1.05), (0.50, 0.50, 1.28))),                         # push
    'S12': dict(c=((0.50, 0.45, 1.05), (0.50, 0.45, 1.12)), par=(0, 0, 0), rot=(-8.0, 2.0)),   # roll
    'S13': dict(c=((0.50, 0.35, 1.20), (0.50, 0.62, 1.20)), par=(0, 10, 30)),        # tilt
    'S14': dict(c=((0.50, 0.50, 1.05), (0.50, 0.45, 1.25))),                         # push
    'S15': dict(c=((0.42, 0.50, 1.20), (0.58, 0.50, 1.20)), par=(12, 0, 30)),        # slow pan
    'S16': dict(c=((0.50, 0.45, 1.06), (0.50, 0.45, 1.11)), par=(0, 0, 20)),         # static
    'S17': dict(c=((0.50, 0.45, 1.05), (0.50, 0.42, 1.22))),                         # push
    'S19': dict(c=((0.50, 0.40, 1.35), (0.50, 0.38, 1.55)), par=(0, 0, 30)),         # the salute, tighter
    'S20': dict(c=((0.50, 0.50, 1.30), (0.50, 0.50, 1.05)), par=(0, 0, -50)),        # pull-back
    'S22': dict(c=((0.50, 0.50, 1.05), (0.50, 0.48, 1.25))),                         # push
    'S23': dict(c=((0.50, 0.50, 1.05), (0.50, 0.45, 1.22)), motes=0.3),              # push
    'S24': dict(c=((0.50, 0.45, 1.06), (0.50, 0.45, 1.11)), light=0.85),             # static, night
    'S25': dict(c=((0.50, 0.50, 1.05), (0.50, 0.45, 1.25)), motes=0.3),              # push
    'S26': dict(c=((0.50, 0.50, 1.05), (0.50, 0.55, 1.25))),                         # push
    'S27': dict(c=((0.50, 0.55, 1.05), (0.52, 0.58, 1.25)), motes=0.3),              # push (red stripes)
    'S29': dict(c=((0.50, 0.45, 1.05), (0.50, 0.42, 1.22))),                         # push
    'S30': dict(c=((0.42, 0.50, 1.20), (0.58, 0.50, 1.20)), par=(12, 0, 30), motes=0.4),   # slow pan
    'S31': dict(c=((0.50, 0.45, 1.05), (0.50, 0.42, 1.18))),                         # slow push
    'S32': dict(c=((0.50, 0.48, 1.06), (0.50, 0.48, 1.12))),                         # static
    'S33': dict(c=((0.50, 0.50, 1.25), (0.50, 0.50, 1.05)), par=(0, 0, -40)),        # slow pull-back
    'S34': dict(c=((0.50, 0.45, 1.05), (0.50, 0.45, 1.25))),                         # push
    'S35': dict(c=((0.55, 0.40, 1.15), (0.58, 0.34, 1.40)), par=(0, 0, 0)),          # slow push onto the dedication
    'S36': dict(c=((0.50, 0.50, 1.06), (0.50, 0.50, 1.12)), motes=0.3),              # static
    'S37': dict(c=((0.50, 0.50, 1.25), (0.50, 0.50, 1.04)), par=(0, 0, -30)),        # very slow pull-back
}
# text cards: shot -> (lines, size, y, t_in, t_out) times relative to shot start (t_out < 0: from shot end)
CARDS = {
    'S03': (['20 Δεκεμβρίου 1943 · Κίμπολτον, Αγγλία'], 52, 0.14, 0.5, -0.3),
    'S04': (['Τσάρλι Μπράουν, 21'], 60, 0.14, 0.3, -0.3),
    'S06': (['Βρέμη'], 72, 0.14, 0.3, -0.3),
    'G21_map': (['Σίθινγκ, Αγγλία'], 60, 0.14, 1.6, -0.2),
    'S25': (['1986'], 80, 0.14, 0.3, -0.3),
    'S27': (['18 Ιανουαρίου 1990'], 64, 0.14, 0.3, -0.3),
    'S32': (['Σιάτλ, 1990'], 64, 0.14, 0.3, -0.3),
}


def sub_time(key, needle, default):
    """start of the first subtitle of shot `key` that contains `needle` (else default)."""
    for sb in SUBS:
        if sb['k'] == key and needle in sb['text']:
            return sb['t0']
    return default


# ---------------------------------------------------------------- plates
@functools.lru_cache(None)
def plate(k):
    return Plate(PLATE_OF.get(k, k))


@functools.lru_cache(None)
def content_box(key):
    """the drawing inside its blank paper margin: rows/cols from each edge that are >90% blank paper, +14 px."""
    pm = cv2.imread(f'{ROOT}/plates/{key}_paper.png', 0) > 127
    Hh, Ww = pm.shape

    def run(v):
        n = 0
        for x in v:
            if x <= 0.9: break
            n += 1
        return n + 14 if n > 4 else n
    cf, rf = pm.mean(0), pm.mean(1)
    return run(cf), run(rf), Ww - run(cf[::-1]), Hh - run(rf[::-1])


def keep_inside(P, cx, cy, z, px, py, pz, focus=0.55):
    """never let the camera (incl. parallax/dolly) see past the drawing: zoom in just enough, then clamp the centre."""
    x0, y0, x1, y1 = content_box(P.key)
    dmax = max(focus, 1 - focus)
    mxp = dmax * (abs(px) + abs(pz) * 0.5 / z) + 4
    myp = dmax * (abs(py) + abs(pz) * (H / W) * 0.5 / z) + 4
    hw = lambda zz: P.pw / (2 * zz)
    hh = lambda zz: H / 2 * P.pw / W / zz
    z = max(z, P.pw / max(1.0, (x1 - x0) - 2 * mxp), (H * P.pw / W) / max(1.0, (y1 - y0) - 2 * myp))
    cx = min(max(cx, x0 + hw(z) + mxp), x1 - hw(z) - mxp)
    cy = min(max(cy, y0 + hh(z) + myp), y1 - hh(z) - myp)
    return cx, cy, z


def shot_u(s, t):
    return ease(clamp01((t - s['t0'] + XF / 2) / (s['t1'] - s['t0'] + XF)))


def shot_frame(s, t, fi):
    k = s['k']
    if k in SPECIAL:
        img = SPECIAL[k](s, t, fi)
    else:
        mv = {**D, **MOVES.get(k, {})}
        (a0, b0, z0), (a1, b1, z1) = mv.get('c', ((0.5, 0.5, 1.05), (0.5, 0.5, 1.25)))
        u = shot_u(s, t)
        P = plate(k)
        px, py, pz = mv['par']
        a0, b0, z0 = keep_inside(P, a0 * P.pw, b0 * P.ph, z0, 0, 0, 0)
        a1, b1, z1 = keep_inside(P, a1 * P.pw, b1 * P.ph, z1, px, py, pz)
        cx, cy, z = lerp(a0, a1, u), lerp(b0, b1, u), lerp(z0, z1, u)
        cx, cy, z = keep_inside(P, cx, cy, z, px * u, py * u, pz * u)       # safety net only
        rot = math.radians(lerp(mv['rot'][0], mv['rot'][1], u))
        if rot:                                   # a rotated frame needs more zoom so its corners stay on the drawing
            z = z * (math.cos(abs(rot)) + H / W * math.sin(abs(rot)))
        if mv['shake']:
            amp = mv['shake'] * 7 * P.pw / W / z
            cx += amp * (math.sin(t * 23.0) + 0.6 * math.sin(t * 37.0 + 1.3))
            cy += amp * (math.sin(t * 19.0 + 0.7) + 0.6 * math.sin(t * 31.0 + 2.1))
        img = P.render(t, fi, (cx, cy, z, rot), par=(px * u, py * u, pz * u), focus=0.55, boil=0.0)
        if k == 'S35':
            img = dedication(img, P, s, t, (cx, cy, z, rot))
        if mv['light'] != 1.0:
            img = img * lerp(1.0, mv['light'], u)
        if mv['flick']:
            img = img * (1 + 0.035 * mv['flick'] * (np.sin(t * 9.1) + 0.6 * np.sin(t * 15.7 + 1)))
        if mv['motes']:
            img = MOTES.apply(img, t, mv['motes'])
    if k in CARDS:
        img = card(img, s, t, *CARDS[k])
    return img


def card(img, s, t, lines, size, y, ti, to):
    t_out = s['t1'] + to if to < 0 else s['t0'] + to
    a = clamp01((t - s['t0'] - ti) / 0.6) * clamp01((t_out - t) / 0.6)
    if a <= 0: return img
    al = text_layer(lines, 'serif', size, 560, 1.25)
    cy = int(H * y) + (al.shape[0] // 2 - 40 if len(lines) > 1 else 0)
    img = band(img, cy - al.shape[0] // 2 - 6, cy + al.shape[0] // 2 + 6, 0.45 * a, 90)
    return paste_alpha(img, al, W / 2, cy, WHITE, a, shadow=1.0, rough=True)


def zoom_img(img, z, fx=0.5, fy=0.5):
    if z <= 1.0001: return img
    M = np.float32([[z, 0, W * fx * (1 - z)], [0, z, H * fy * (1 - z)]])
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


# ---------------------------------------------------------------- maps (Natural Earth land, no modern borders)
class Map:
    def __init__(self, lon0, lon1, lat0, lat1, mw, labels, focus=None, seed=41):
        self.b = (lon0, lon1, lat0, lat1); self.mw = mw
        self.cosl = math.cos(math.radians((lat0 + lat1) / 2))
        self.mh = int(mw * (lat1 - lat0) / ((lon1 - lon0) * self.cosl))
        self.labels, self.focus, self.seed = labels, focus, seed

    def proj(self, lon, lat):
        lon0, lon1, lat0, lat1 = self.b
        return (np.asarray(lon) - lon0) / (lon1 - lon0) * self.mw, (lat1 - np.asarray(lat)) / (lat1 - lat0) * self.mh

    def polys(self):
        lon0, lon1, lat0, lat1 = self.b
        gj = json.load(open(f'{ROOT}/map/ne_10m_land.geojson')); out = []
        for ft in gj['features']:
            g = ft['geometry']
            if g is None: continue
            polys = {'Polygon': [g['coordinates']], 'MultiPolygon': g['coordinates']}.get(g['type'], [])
            for poly in polys:
                arr = np.array(poly[0], np.float64)
                if arr.ndim != 2 or len(arr) < 3: continue
                if arr[:, 0].max() < lon0 - 1 or arr[:, 0].min() > lon1 + 1 or arr[:, 1].max() < lat0 - 1 or arr[:, 1].min() > lat1 + 1:
                    continue
                out.append(arr)
        return out

    @functools.lru_cache(None)
    def static(self):
        MW, MH = self.mw, self.mh
        img = np.ones((MH, MW, 3), np.float32) * PAPER * 1.02 * (0.90 + 0.12 * fbm(MH, MW, 260, self.seed, 4))[..., None]
        land = np.zeros((MH, MW), np.uint8); focus = np.zeros((MH, MW), np.uint8); coast = []
        for arr in self.polys():
            x, y = self.proj(arr[:, 0], arr[:, 1]); pts = np.stack([x, y], 1)
            cv2.fillPoly(land, [np.round(pts * 4).astype(np.int32)], 255, cv2.LINE_AA, shift=2); coast.append(pts)
            if self.focus is not None:
                inside = cv2.pointPolygonTest(arr.astype(np.float32), self.focus, False) >= 0
                if inside: cv2.fillPoly(focus, [np.round(pts * 4).astype(np.int32)], 255, cv2.LINE_AA, shift=2)
        sea = 1 - land.astype(np.float32) / 255
        hatch = np.zeros((MH, MW), np.float32)
        for yy in range(0, MH + 60, 11): cv2.line(hatch, (0, yy), (MW, yy - 40), 1.0, 1, cv2.LINE_AA)
        dist = cv2.distanceTransform((sea > 0.5).astype(np.uint8), cv2.DIST_L2, 5)
        rip = sum(np.clip(1 - np.abs(dist - k) / 1.6, 0, 1) for k in (10, 22, 38)) * sea
        tone_ = np.clip(sea * 0.10 + hatch * sea * 0.35 + rip * 0.45, 0, 1)
        img = img * (1 - tone_[..., None] * 0.7) + INK * tone_[..., None] * 0.7
        lay = np.zeros((MH, MW), np.float32); rng = np.random.default_rng(3)
        for pts in coast:
            cv2.polylines(lay, [np.round((pts + rng.normal(0, 0.6, pts.shape)) * 4).astype(np.int32)], True, 1.0, 4, cv2.LINE_AA, shift=2)
        lay = np.clip(lay, 0, 1) * (0.8 + 0.2 * fbm(MH, MW, 6, 44, 2))
        img = img * (1 - lay[..., None]) + INK * lay[..., None]
        self.focus_mask = focus.astype(np.float32) / 255
        self.land_mask = land.astype(np.float32) / 255
        from PIL import Image, ImageDraw
        pil = Image.new('L', (MW, MH), 0); d = ImageDraw.Draw(pil)
        for txt, lon, lat, size, track, dy in self.labels:
            x, y = self.proj(lon, lat); f = font('serif', size, 600)
            tw = sum(f.getlength(ch) + track for ch in txt) - track
            xx = x - tw / 2
            for ch in txt:
                d.text((xx, y - size / 2 + dy), ch, font=f, fill=255); xx += f.getlength(ch) + track
        la = np.asarray(pil).astype(np.float32) / 255
        img = img * (1 - la[..., None] * 0.9) + INK * la[..., None] * 0.9
        return img

    def view(self, img, cx, cy, zoom):
        s = W * zoom / self.mw
        M = np.float32([[s, 0, W / 2 - cx * s], [0, s, H / 2 - cy * s]])
        return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE), M



MEET = (8.0, 53.45)                      # roughly where it happened, northern Germany (a dot, no label: not a sourced point)
SWEDEN_TO = (13.2, 57.2)
HOME_TO = (3.2, 53.25)
SEETHING = (1.42, 52.53)
BREMEN = (8.80, 53.08)
MAP_NS = Map(-2.5, 20.0, 47.0, 62.5, 3000, [          # tall enough that the 9:16 view never runs off the map (zoom >= 1.5)
    ('ΓΕΡΜΑΝΙΑ', 10.6, 51.4, 66, 16, 0), ('ΣΟΥΗΔΙΑ', 14.6, 57.4, 66, 16, 0), ('ΔΑΝΙΑ', 9.3, 56.2, 46, 10, 0),
    ('ΒΟΡΕΙΑ ΘΑΛΑΣΣΑ', 5.4, 55.9, 52, 12, 0), ('ΑΓΓΛΙΑ', -0.7, 52.9, 56, 12, 0), ('Βρέμη', 8.80, 53.08, 40, 4, 46)],
    focus=None, seed=48)


def bez(p0, c, p1, n=80):
    s_ = np.linspace(0, 1, n)[:, None]
    p0, c, p1 = np.array(p0), np.array(c), np.array(p1)
    return (1 - s_) ** 2 * p0 + 2 * (1 - s_) * s_ * c + s_ ** 2 * p1


def ink_path(img, M, lonlat, frac, width=7, alpha=1.0, head=True):
    """an ink line along lon/lat points, drawn up to `frac` of its length, with an arrow head at its tip."""
    if frac <= 0.001 or alpha <= 0.001: return img
    x, y = MAP_NS.proj(lonlat[:, 0], lonlat[:, 1])
    scr = np.stack([x, y], 1) @ M[:, :2].T + M[:, 2]
    seg = np.linalg.norm(np.diff(scr, axis=0), axis=1); cum = np.concatenate([[0], np.cumsum(seg)])
    L = cum[-1] * frac
    i = int(np.searchsorted(cum, L))
    pts = scr[:max(i, 1)]
    if i < len(scr):
        a = (L - cum[i - 1]) / max(seg[i - 1], 1e-6)
        pts = np.vstack([pts, scr[i - 1] + a * (scr[i] - scr[i - 1])])
    lay = np.zeros((H, W), np.float32)
    cv2.polylines(lay, [np.round(pts * 4).astype(np.int32)], False, 1.0, width, cv2.LINE_AA, shift=2)
    if head and len(pts) > 2:
        d = pts[-1] - pts[-3]; d = d / max(np.linalg.norm(d), 1e-6); n_ = np.array([-d[1], d[0]])
        tip = pts[-1] + d * 10
        tri = np.array([tip, tip - d * 34 + n_ * 15, tip - d * 34 - n_ * 15])
        cv2.fillPoly(lay, [np.round(tri * 4).astype(np.int32)], 1.0, cv2.LINE_AA, shift=2)
    lay = cv2.GaussianBlur(lay, (0, 0), 0.8) * alpha
    return img * (1 - lay[..., None] * 0.92) + INK * lay[..., None] * 0.92


def ink_dot(img, M, lonlat, r=12, alpha=1.0):
    if alpha <= 0.001: return img
    x, y = MAP_NS.proj(*lonlat)
    p = np.array([x, y]) @ M[:, :2].T + M[:, 2]
    lay = np.zeros((H, W), np.float32)
    cv2.circle(lay, (int(round(p[0] * 4)), int(round(p[1] * 4))), r * 4, 1.0, -1, cv2.LINE_AA, shift=2)
    lay *= alpha
    return img * (1 - lay[..., None] * 0.92) + INK * lay[..., None] * 0.92


def map_sweden_frame(s, t, fi):
    """G18: the B-17 over northern Germany; an arrow to neutral Sweden (the German's signs), then the one it took, home."""
    u = shot_u(s, t); m = MAP_NS
    x0, y0 = m.proj(10.6, 55.4); x1, y1 = m.proj(9.6, 55.1)
    out, M = m.view(m.static(), lerp(x0, x1, u), lerp(y0, y1, u), lerp(1.60, 1.70, u))
    t_sw = sub_time('G18_map', 'Σουηδία', s['t0'] + 0.3)
    t_home = sub_time('G18_map', 'συνεχίζει', s['t0'] + 3.0)
    out = ink_dot(out, M, BREMEN, r=7)
    out = ink_dot(out, M, MEET)
    sw = ease(clamp01((t - t_sw) / 1.4))
    out = ink_path(out, M, bez(MEET, (11.8, 54.6), SWEDEN_TO), sw, alpha=lerp(1.0, 0.35, ease(clamp01((t - t_home) / 0.6))))
    out = ink_path(out, M, bez(MEET, (5.6, 53.8), HOME_TO), ease(clamp01((t - t_home) / 1.1)))
    return out * vignette()


def map_route_frame(s, t, fi):
    """G21: 400 km of sea, from northern Germany to Seething (Norfolk); the camera follows the line west."""
    r = t - s['t0']; u = shot_u(s, t); m = MAP_NS
    dur = s['t1'] - s['t0']
    x0, y0 = m.proj(6.0, 53.6); x1, y1 = m.proj(3.0, 53.1)
    out, M = m.view(m.static(), lerp(x0, x1, u), lerp(y0, y1, u), lerp(1.90, 2.05, u))
    f = ease(clamp01((r - 0.3) / max(dur - 1.3, 0.5)))
    out = ink_dot(out, M, BREMEN, r=7)
    out = ink_dot(out, M, MEET)
    out = ink_path(out, M, bez(MEET, (5.0, 54.1), SEETHING), f)
    out = ink_dot(out, M, SEETHING, r=12, alpha=ease(clamp01((f - 0.97) / 0.03)))
    return out * vignette()


# ---------------------------------------------------------------- G28: the letter (English original, American Heritage 1991)
LETTER = ['Dear Charles,', 'All this years I wondered', 'what happened to the B-17,', 'did she make it or not.']
SIGN = 'Franz Stigler'
LW, LH = 1500, 2300


@functools.lru_cache(None)
def hand_size(lines, maxw, start=130):
    size = start
    while size > 60:
        f = font('hand', size, 500)
        if max(f.getlength(x) for x in lines) <= maxw: return size
        size -= 4
    return size


@functools.lru_cache(maxsize=8)
def letter_layer(n, sn):
    from PIL import Image, ImageDraw
    size = hand_size(tuple(LETTER), 980)
    f = font('hand', size, 500); fs = font('hand', int(size * 1.1), 600); fl = font('serif', 54, 500)
    im = Image.new('L', (LW, LH), 0); d = ImageDraw.Draw(im)
    lab = 'απόσπασμα'
    d.text((LW / 2 - fl.getlength(lab) / 2, 300), lab, font=fl, fill=165)
    x0 = (LW - max(f.getlength(x) for x in LETTER)) / 2; y = 560; left = n
    for i, line in enumerate(LETTER):
        k = max(0, min(len(line), left)); left -= len(line)
        if k: d.text((x0 + (40 if i else 0), y), line[:k], font=f, fill=235)
        y += int(size * 1.55)
    if sn: d.text((LW - x0 - fs.getlength(SIGN), y + int(size * 0.5)), SIGN[:sn], font=fs, fill=235)
    return np.asarray(im).astype(np.float32) / 255


def letter_frame(s, t, fi):
    u = shot_u(s, t)
    t0 = sub_time('G28_letter', 'Αγαπητέ', s['t0'] + 0.3)
    t_sig = sub_time('G28_letter', 'Υπογραφή', s['t1'] - 2.5)
    N = sum(len(x) for x in LETTER)
    n = int(round(N * clamp01((t - t0) / max(t_sig - 0.3 - t0, 0.5))))
    sn = int(round(len(SIGN) * clamp01((t - t_sig - 0.4) / 1.0)))
    lay = letter_layer(n, sn)
    lay = cv2.GaussianBlur(lay, (0, 0), 0.9) * (0.82 + 0.18 * letter_noise())
    pg = page_blank(LW, LH, 9) * (1 - lay[..., None]) + INKC * lay[..., None]
    return view_page(pg, 0.50, 0.50, lerp(1.20, 1.26, u)) * vignette()          # the page always fills the frame


@functools.lru_cache(None)
def letter_noise():
    return fbm(LH, LW, 5, 77, 2)


# ---------------------------------------------------------------- S35: the dedication written on the blank page
DEDIC = ['The pilot, Charlie Brown,', 'is for me, as precious', 'as my brother was.']     # Inquirer 25/12/2013 (photo of the book)
PAGE = [(0.345, 0.215), (0.850, 0.100), (0.640, 0.820)]   # right page of S35: spine-top, outer-top, spine-bottom (fractions)
TXT_UV = (0.10, 0.92, 0.06, 0.33)                          # text box: u along the top edge, v along the spine
CW, CH = 1600, 760


@functools.lru_cache(maxsize=4)
def ded_canvas(n):
    from PIL import Image, ImageDraw
    size = hand_size(tuple(DEDIC), CW - 80, 170)
    f = font('hand', size, 500)
    im = Image.new('L', (CW, CH), 0); d = ImageDraw.Draw(im); left = n; y = 20
    for line in DEDIC:
        k = max(0, min(len(line), left)); left -= len(line)
        if k: d.text((40, y), line[:k], font=f, fill=235)
        y += int(size * 1.35)
    return np.asarray(im).astype(np.float32) / 255


def dedication(img, P, s, t, cam):
    t0 = sub_time('S35', 'πιλότος', s['t0'] + 3.0)
    t1 = s['t1'] - 0.6
    N = sum(len(x) for x in DEDIC)
    n = int(round(N * clamp01((t - t0) / max(t1 - t0, 0.5))))
    if n <= 0: return img
    pw, ph = P.pw, P.ph
    tl, tr, bl = [np.array(p) * [pw, ph] for p in PAGE]
    Pp = lambda uu, vv: tl + uu * (tr - tl) + vv * (bl - tl)
    u0, u1, v0, v1 = TXT_UV
    Mp = cv2.getPerspectiveTransform(np.float32([[0, 0], [CW, 0], [CW, CH], [0, CH]]),
                                     np.float32([Pp(u0, v0), Pp(u1, v0), Pp(u1, v1), Pp(u0, v1)]))
    cx, cy, z, rot = cam                                  # plate -> screen, the inverse of Plate.base_maps
    sc = pw / W / z; c, si = math.cos(rot), math.sin(rot)
    R = np.array([[c, si], [-si, c]]) / sc
    A = np.eye(3); A[:2, :2] = R; A[:2, 2] = np.array([W / 2, H / 2]) - R @ np.array([cx, cy])
    lay = cv2.warpPerspective(ded_canvas(n), A @ Mp, (W, H), flags=cv2.INTER_LINEAR)
    lay = cv2.GaussianBlur(lay, (0, 0), 0.7) * 0.9
    return img * (1 - lay[..., None]) + INKC * lay[..., None]


SPECIAL = {'G18_map': map_sweden_frame, 'G21_map': map_route_frame, 'G28_letter': letter_frame}


# ---------------------------------------------------------------- typewriter pages
@functools.lru_cache(None)
def page_blank(w=1500, h=2300, seed=1):
    return np.ones((h, w, 3), np.float32) * PAPER * 1.04 * (0.9 + 0.1 * fbm(h, w, 70, 60 + seed, 4))[..., None]


@functools.lru_cache(None)
def paper_bg():
    return PAPER * 1.02 * paper_tex() * (0.92 + 0.08 * fbm(H, W, 220, 61, 3))[..., None]


def typed_text(lay, x, y, text, size, n_chars, seed):
    """typewriter text: first n_chars glyphs, each slightly offset, uneven ink. Returns the x after the last glyph."""
    from PIL import Image, ImageDraw
    f = font('mono', size); rng = np.random.default_rng(seed)
    im = Image.fromarray((lay * 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    for i, ch in enumerate(text):
        a = int(205 + 50 * rng.random()); jx, jy = rng.normal(0, 0.7), rng.normal(0, 0.9)
        if i < n_chars: d.text((x + jx, y + jy), ch, font=f, fill=a)
        x += f.getlength(ch)
    lay[:] = np.asarray(im).astype(np.float32) / 255
    return x


def view_page(pg, fx, fy, zoom, bg_dark=0.55):
    h, w = pg.shape[:2]
    s = W * zoom / w
    bg = paper_bg().copy() * bg_dark
    M = np.float32([[s, 0, W / 2 - fx * w * s], [0, s, H / 2 - fy * h * s]])
    out = cv2.warpAffine(pg, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0))
    m = cv2.warpAffine(np.ones((h, w), np.float32), M, (W, H), flags=cv2.INTER_LINEAR)[..., None]
    return bg * (1 - m) + out * m


# ---------------------------------------------------------------- subtitles
SUBY = 1610


@functools.lru_cache(None)
def sub_alpha(text):
    size = 58
    while True:
        al = text_layer([text], 'serif', size, 560)
        if al.shape[1] < W - 80 or size <= 40: return al
        size -= 2


def subtitles(img, t):
    for s in SUBS:
        if s['k'] == 'G38_end': continue
        if s['t0'] - 0.05 <= t <= s['t1'] + 0.1:
            a = clamp01((t - s['t0'] + 0.05) / 0.1) * clamp01((s['t1'] + 0.1 - t) / 0.1)
            img = band(img, SUBY - 48, SUBY + 48, 0.62 * a, 70)
            img = paste_alpha(img, sub_alpha(s['text']), W / 2, SUBY, WHITE, a, shadow=1.0, rough=False)
    return img


# ---------------------------------------------------------------- frame
def frame(t, fi):
    cur = [s for s in SHOTS if s['t0'] - XF / 2 <= t < s['t1'] + XF / 2]
    if not cur:
        cur = [SHOTS[-1]]
    if len(cur) == 1:
        img = shot_frame(cur[0], t, fi)
    else:
        a, b = cur[0], cur[1]
        u = ease(clamp01((t - (b['t0'] - XF / 2)) / XF))
        img = crossfade(shot_frame(a, t, fi), shot_frame(b, t, fi), u)
    img = img * clamp01(t / 0.5) * ease(clamp01((T - t) / FADE_OUT))
    img = FILM.apply(img, fi, t, strength=0.9)
    if os.environ.get('NOSUBS') is None:
        img = subtitles(img, t)
    return np.clip(img, 0, 255).astype(np.uint8)


if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'stills':
        os.makedirs(f'{ROOT}/test', exist_ok=True)
        for a in sys.argv[2:]:
            t = float(a)
            cv2.imwrite(f'{ROOT}/test/still_{a}.jpg', frame(t, int(t * FPS)), [cv2.IMWRITE_JPEG_QUALITY, 88])
            print('still', a, flush=True)
    elif mode == 'borderchk':
        os.environ['BORDERCHK'] = '1'
        _imread = cv2.imread
        for s_ in SHOTS:
            if s_['k'] not in SPECIAL: content_box(s_['k'])

        def _box_mask(path):
            m = np.full_like(_imread(path, 0), 255)
            x0, y0, x1, y1 = content_box(os.path.basename(str(path))[:-len('_paper.png')])
            m[y0:y1, x0:x1] = 0
            return m
        cv2.imread = lambda path, *a: (_box_mask(path) if str(path).endswith('_paper.png') else _imread(path, *a))
        for s in SHOTS:
            if s['k'] in SPECIAL: continue
            for q in (0.0, 0.25, 0.5, 0.75, 1.0):
                t = lerp(s['t0'] - XF / 2, s['t1'] + XF / 2 - 0.01, q)
                shot_frame(s, t, int(t * FPS))
    elif mode == 'video':
        f0, f1, out = int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
        tmp = out.replace('.mp4', '.part.mp4')
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-tune', 'grain', '-pix_fmt', 'yuv420p', tmp], stdin=subprocess.PIPE)
        for fi in range(f0, f1):
            p.stdin.write(frame(fi / FPS, fi).tobytes())
            if fi % 60 == 0: print(out, fi, flush=True)
        p.stdin.close(); p.wait()
        if p.returncode == 0: os.rename(tmp, out)
