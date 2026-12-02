"""Episode 6 renderer: «Άλλον έναν» (Desmond Doss). Data-driven: timeline.json (shots + subs) + MOVES below.
   python3 render06.py stills t1 t2 ...      -> test/still_<t>.jpg
   python3 render06.py video f0 f1 out.mp4    -> frames [f0,f1)
   python3 render06.py borderchk               -> margin check of every plate move
Plates: $MT_ROOT/plates/<k>.png (prep06.py, the red cross kept), depth in $MT_ROOT/depth/<k>.npy (optional).
Graphics drawn here: G11 Pacific map (Okinawa lit), G25 the three numbers typed (50 · 100 · 75), G26 the archival
statement ($MT_ROOT/img/G26_doc.png; until it exists: plate S16, the company), G38 end card (Truman, 4 s)."""
import sys, os, json, subprocess, functools, math
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'engine'))
from eng import *
from eng import _ink_noise, FONT
FONT['mono'] = '/usr/share/fonts/truetype/freefont/FreeMono.ttf'      # a typewriter face that has Greek

TL = json.load(open(f'{ROOT}/timeline.json'))
T, SHOTS, SUBS = TL['T'], TL['shots'], TL['subs']
XF = 0.6                       # crossfade between shots (s)
FILM, MOTES = Film(seed=9), Motes(n=50, seed=4)
INKC = np.array([40, 44, 50], np.float32)
WHITE = (236, 242, 246)

# camera: (cx, cy, zoom) in plate fractions, start -> end; par = (px, py, pz) at the end; light = brightness at the end
D = dict(par=(6, 0, 60), motes=0.0, flick=0.0, light=1.0)
MOVES = {
    'S01': dict(c=((0.50, 0.50, 1.05), (0.60, 0.40, 1.30))),
    'S02': dict(c=((0.50, 0.55, 1.05), (0.50, 0.55, 1.30)), par=(0, 0, 40)),
    'S03': dict(c=((0.50, 0.45, 1.05), (0.50, 0.36, 1.25))),
    'S04': dict(c=((0.50, 0.50, 1.05), (0.45, 0.45, 1.25)), motes=0.4),
    'S05': dict(c=((0.50, 0.55, 1.05), (0.45, 0.66, 1.35)), flick=0.4),
    'S06': dict(c=((0.50, 0.50, 1.30), (0.50, 0.50, 1.05)), par=(0, 0, -50)),
    'S07': dict(c=((0.50, 0.40, 1.05), (0.55, 0.36, 1.30))),
    'S08': dict(c=((0.50, 0.60, 1.30), (0.50, 0.52, 1.05)), par=(0, 0, -50), flick=0.3),
    'S09': dict(c=((0.50, 0.50, 1.05), (0.55, 0.45, 1.25))),
    'S10': dict(c=((0.42, 0.60, 1.20), (0.58, 0.60, 1.20)), par=(12, 0, 30)),
    'S12': dict(c=((0.50, 0.70, 1.25), (0.50, 0.35, 1.25)), par=(0, -10, 30)),
    'S13': dict(c=((0.42, 0.60, 1.20), (0.58, 0.55, 1.20)), par=(12, 0, 30)),
    'S14': dict(c=((0.50, 0.50, 1.05), (0.42, 0.45, 1.30))),
    'S15': dict(c=((0.50, 0.45, 1.10), (0.50, 0.45, 1.17)), par=(0, 0, 20)),
    'S16': dict(c=((0.50, 0.60, 1.35), (0.50, 0.50, 1.05)), par=(0, 0, -60)),
    'S17': dict(c=((0.50, 0.70, 1.20), (0.50, 0.30, 1.20)), par=(0, -10, 30)),
    'S18': dict(c=((0.50, 0.50, 1.05), (0.50, 0.55, 1.25)), flick=0.5, motes=0.5),
    'S19': dict(c=((0.50, 0.50, 1.05), (0.60, 0.45, 1.30)), motes=0.4),
    'S20': dict(c=((0.45, 0.50, 1.15), (0.55, 0.50, 1.25)), par=(12, 0, 40), motes=0.4),
    'S21': dict(c=((0.50, 0.60, 1.05), (0.50, 0.60, 1.30))),
    'S22': dict(c=((0.50, 0.30, 1.20), (0.50, 0.65, 1.20)), par=(0, 10, 30)),
    'S23': dict(c=((0.50, 0.50, 1.05), (0.50, 0.50, 1.15)), light=0.72),           # dusk falls
    'S24': dict(c=((0.50, 0.40, 1.10), (0.50, 0.35, 1.25)), motes=0.3),
    'S27': dict(c=((0.50, 0.50, 1.05), (0.50, 0.55, 1.25)), flick=0.5),
    'S28': dict(c=((0.50, 0.50, 1.08), (0.50, 0.50, 1.14)), flick=0.9),           # the flare dies and comes back
    'S29': dict(c=((0.42, 0.50, 1.20), (0.58, 0.50, 1.20)), par=(12, 0, 30), flick=0.4),
    'S30': dict(c=((0.50, 0.55, 1.30), (0.50, 0.50, 1.05)), par=(0, 0, -50)),
    'S31': dict(c=((0.50, 0.50, 1.10), (0.50, 0.50, 1.16)), flick=0.6),
    'S32': dict(c=((0.50, 0.50, 1.05), (0.50, 0.55, 1.28))),
    'S33': dict(c=((0.50, 0.60, 1.30), (0.45, 0.55, 1.15)), par=(0, 0, -40), flick=0.5),
    'S34': dict(c=((0.50, 0.55, 1.05), (0.50, 0.60, 1.25))),
    'S35': dict(c=((0.50, 0.60, 1.30), (0.50, 0.55, 1.05)), par=(0, 0, -50)),
    'S36': dict(c=((0.50, 0.50, 1.05), (0.50, 0.50, 1.20)), motes=0.5),
    'S37': dict(c=((0.50, 0.40, 1.05), (0.50, 0.35, 1.30))),
}
# text cards: shot -> (lines, size, y, t_in, t_out) times relative to shot start (t_out < 0: from shot end)
CARDS = {
    'S03': (['Ντέσμοντ Ντος · Λίντσμπεργκ, Βιρτζίνια'], 56, 0.14, 0.5, -0.3),
    'S06': (['1942'], 80, 0.14, 0.3, -0.3),
    'S10': (['Γκουάμ · Φιλιππίνες, 1944'], 60, 0.14, 0.3, -0.3),
    'G11_map': (['Οκινάουα · 1945'], 64, 0.14, 0.3, -0.3),
    'S12': (['Maeda Escarpment · Hacksaw Ridge'], 56, 0.14, 0.4, -0.3),
    'S13': (['Μάιος 1945'], 64, 0.14, 0.3, -0.3),
    'S27': (['21 Μαΐου 1945'], 64, 0.14, 0.2, -0.3),
}
# ---------------------------------------------------------------- plates
@functools.lru_cache(None)
def plate(k):
    return Plate(k)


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
        img = P.render(t, fi, (cx, cy, z), par=(px * u, py * u, pz * u), focus=0.55, boil=0.0)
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


OKI = (127.85, 26.45)                    # Okinawa (island centre)
MAP_PAC = Map(116.0, 142.0, 4.0, 41.0, 3000, [          # tall enough that the 9:16 view never runs off the map
    ('ΙΑΠΩΝΙΑ', 130.2, 30.2, 70, 18, 0), ('ΚΙΝΑ', 119.8, 29.5, 74, 20, 0), ('ΦΙΛΙΠΠΙΝΕΣ', 125.8, 16.5, 66, 16, 0),
    ('ΕΙΡΗΝΙΚΟΣ ΩΚΕΑΝΟΣ', 127.85, 22.6, 60, 14, 0), ('ΟΚΙΝΑΟΥΑ', 127.85, 26.45, 60, 10, 90)], focus=OKI, seed=44)


def map_oki_frame(s, t, fi):
    r = t - s['t0']; u = shot_u(s, t)
    m = MAP_PAC; base = m.static()
    x0, y0 = m.proj(128.0, 22.0); x1, y1 = m.proj(*OKI)
    lit = ease(clamp01((r - 0.6) / 1.4))
    if lit > 0:                                                        # the island comes up bright, outlined in ink
        fm = cv2.dilate(m.focus_mask, np.ones((5, 5), np.uint8))
        ring = cv2.dilate(fm, np.ones((11, 11), np.uint8)) - fm
        base = base * (1 - (fm * 0.35 * lit)[..., None]) + PAPER * 1.08 * (fm * 0.35 * lit)[..., None]
        base = base * (1 - (ring * lit)[..., None]) + INK * (ring * lit)[..., None]
    out, _ = m.view(base, lerp(x0, x1, u), lerp(y0, y1, u), lerp(1.3, 2.4, ease2(u)))
    return out * vignette()


# ---------------------------------------------------------------- G25: the three numbers
NUMS = [('50', 'πενήντα'), ('100', 'εκατό'), ('75', 'εβδομήντα')]


def count_frame(s, t, fi):
    """a blank sheet: 50, 100 and 75 are typed as they are said; when 75 arrives, 50 and 100 fade back."""
    r = t - s['t0']; u = shot_u(s, t)
    w, h = 1500, 2300; pg = page_blank(w, h, 7).copy()
    subs = [sb for sb in SUBS if sb['k'] == 'G25_count']
    def t_of(digits, fallback):
        for sb in subs:
            if digits in sb['text']: return sb['t0'] + 0.25
        return s['t0'] + fallback
    times = [t_of(d, 2.0 + 1.6 * i) for i, (d, _) in enumerate(NUMS)]
    out_lay = np.zeros((h, w), np.float32)
    ys = [700, 1050, 1500]
    for i, ((d, _), ti) in enumerate(zip(NUMS, times)):
        n = int(len(d) * clamp01((t - ti) / 0.35))
        if n <= 0: continue
        lay = np.zeros((h, w), np.float32)
        size = 230 if i < 2 else 330
        f = font('mono', size); x = w / 2 - f.getlength(d) / 2
        typed_text(lay, x, ys[i] - size / 2, d, size, n, 60 + i)
        fade = 1.0
        if i < 2: fade = lerp(1.0, 0.30, ease(clamp01((t - times[2]) / 0.8)))
        out_lay = np.maximum(out_lay, lay * fade)
    a75 = ease(clamp01((t - times[2] - 0.5) / 0.6))
    if a75 > 0:                                                       # an ink underline under 75
        cv2.line(out_lay, (520, ys[2] + 190), (int(520 + 460 * a75), ys[2] + 190), 0.85, 9, cv2.LINE_AA)
    out_lay = cv2.GaussianBlur(out_lay, (0, 0), 1.0) * (0.8 + 0.2 * fbm(h, w, 5, 73, 2))
    pg = pg * (1 - out_lay[..., None]) + INKC * out_lay[..., None]
    return view_page(pg, 0.50, lerp(0.47, 0.50, u), lerp(1.10, 1.18, u)) * vignette()


# ---------------------------------------------------------------- G26: the archival statement (National Archives)
def doc_frame(s, t, fi):
    p = f'{ROOT}/img/G26_doc.png'
    u = shot_u(s, t)
    if not os.path.exists(p):                                         # placeholder until the scan is in: the company
        return shot_frame({**s, 'k': 'S16'}, t, fi)
    pg = doc_img(p)
    img = view_page(pg, lerp(0.45, 0.55, u), lerp(0.49, 0.50, u), lerp(1.45, 1.60, u), bg_dark=0.45)   # the page fills the frame
    return cv2.GaussianBlur(img, (0, 0), 1.6) * vignette()            # out of focus: a document, not a text to read


@functools.lru_cache(None)
def doc_img(p):
    im = cv2.imread(p).astype(np.float32)
    g = cv2.cvtColor(im.astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32) / 255
    g = np.clip((g - 0.05) / 0.85, 0, 1)
    return INKC + (PAPER * 1.02 - INKC) * g[..., None]


# ---------------------------------------------------------------- G38: end card (4 s)
END_LINES = ['«Είμαι περήφανος για σένα.', 'Το αξίζεις πραγματικά.', 'Το θεωρώ μεγαλύτερη τιμή', 'από το να είμαι Πρόεδρος.»']


@functools.lru_cache(None)
def end_bg():
    return np.ones((H, W, 3), np.float32) * INK * 1.6 * (0.85 + 0.3 * _ink_noise(12))[..., None]


def end_frame(s, t, fi):
    r = t - s['t0']
    out = end_bg().copy()
    a = clamp01((r - 0.15) / 0.5)
    al = text_layer(END_LINES, 'serif', 66, 560, 1.35)
    out = paste_alpha(out, al, W / 2, H * 0.44, WHITE, a, shadow=0.8, rough=True)
    sig = text_layer(['— Χάρι Τρούμαν, 12 Οκτωβρίου 1945'], 'serif', 44, 500)
    out = paste_alpha(out, sig, W / 2, H * 0.44 + al.shape[0] / 2 + 90, WHITE, a * 0.85, shadow=0.8, rough=True)
    return out * vignette()


SPECIAL = {'G11_map': map_oki_frame, 'G25_count': count_frame, 'G26_doc': doc_frame, 'G38_end': end_frame}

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
    img = img * clamp01(t / 0.5) * clamp01((T - t) / 0.6)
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
