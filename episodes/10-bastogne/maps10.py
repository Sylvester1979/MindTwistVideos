"""Episode 10 maps (06: Bastogne, a crossroads of seven roads; 09: the ring closes). v2, 20/12: real geography.
   MT_ROOT=/home/user/ep10 python3 maps10.py   -> $MT_ROOT/test/map_<shot>_<u>.jpg
Data: OpenStreetMap (Overpass, $MT_ROOT/map/osm.json, bbox 49.86-50.14 N, 5.48-5.96 E): forests, streams and rivers,
villages (built-up areas + names), roads, railways (incl. abandoned/razed lines that existed in 1944).
Not drawn because they did not exist in 1944: motorways (not even downloaded) and the N4 bypass (trunk ways near
the town; the old N4 through the town is drawn). Labels: «Μπαστόν» in Greek; the villages of the siege in small
Latin italics, like a period map.
THE SEVEN ROADS (v3, 20/12, the user: «we say seven roads»): the seven inroads as listed by «Battle of the Bulge -
Then and Now» through the Sherman-turret memorials (TracesOfWar theme 4656): N85 Neufchâteau, N4/N84 Marche,
N834 Bertogne, N30 Houffalize, N874 Longvilly, N84 Wiltz, N4 Arlon. In 06 they ink in ONE BY ONE, clockwise from
the north, so the viewer counts seven; every other road stays thin. The German thrusts and the ring are ink."""
import sys, os, json, functools, math
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'engine'))
from eng import *
from eng import _ink_noise

WHITE = (236, 242, 246)
BASTOGNE = (5.7154, 50.0003)
LON0, LON1, LAT0, LAT1 = 5.48, 5.96, 49.86, 50.14
CW = 4200
COSL = math.cos(math.radians(50.0))
CH = int(CW * (LAT1 - LAT0) / ((LON1 - LON0) * COSL))
PXKM = CW / ((LON1 - LON0) * 111.32 * COSL)          # map pixels per km
# the villages of the siege (names as on OSM, Latin); 1 = bigger
VILLAGES = {'Noville': 1, 'Foy': 1, 'Longvilly': 1, 'Mageret': 0, 'Neffe': 0, 'Bizory': 0, 'Wardin': 0, 'Marvie': 1,
            'Assenois': 1, 'Sibret': 1, 'Senonchamps': 0, 'Champs': 0, 'Hemroulle': 0, 'Mande-Saint-Étienne': 0,
            'Flamierge': 0, 'Bourcy': 0, 'Villeroux': 0, 'Isle-la-Hesse': 0, 'Recogne': 0, 'Luzery': 0, 'Arloncourt': 0}


SEVEN_REFS = {'N30', 'N85', 'N84', 'N874', 'N834', 'N30y'}     # + the N4 beyond the bypass + the old N4 («Route de Marche»)
# the seven arms by bearing (degrees from east, anticlockwise), in the order they ink in (clockwise from the north)
ARMS = [65, 13, -23, -87, -137, 167, 105]   # Houffalize, Longvilly, Wiltz, Arlon, Neufchâteau, Marche, Bertogne


def proj(lon, lat):
    return (np.asarray(lon) - LON0) / (LON1 - LON0) * CW, (LAT1 - np.asarray(lat)) / (LAT1 - LAT0) * CH


@functools.lru_cache(None)
def osm():
    d = json.load(open(f'{ROOT}/map/osm.json'))
    out = {'forest': [], 'res': [], 'stream': [], 'river': [], 'rail': [], 'minor': [], 'tert': [], 'main': [], 'seven': [],
           'place': []}
    cx, cy = proj(*BASTOGNE)
    for e in d['elements']:
        t = e.get('tags', {})
        if e['type'] == 'node':
            if t.get('name'): out['place'].append((t['name'], *proj(e['lon'], e['lat'])))
            continue
        g = e.get('geometry')
        if not g: continue
        x, y = proj([p['lon'] for p in g], [p['lat'] for p in g])
        pts = np.stack([x, y], 1)
        hw = t.get('highway'); k = None
        if t.get('landuse') == 'forest' or t.get('natural') == 'wood': k = 'forest'
        elif t.get('landuse') == 'residential': k = 'res'
        elif t.get('waterway') == 'river': k = 'river'
        elif t.get('waterway') == 'stream': k = 'stream'
        elif 'railway' in t: k = 'rail'
        elif hw == 'trunk':
            if np.hypot(pts[:, 0] - cx, pts[:, 1] - cy).max() < 2.6 * PXKM:
                continue        # the post-war bypass and its spurs (all within ~2.6 km)
            k = 'seven' if t.get('ref') == 'N4' else 'main'
        elif hw in ('primary', 'secondary'):
            k = 'seven' if (t.get('ref', '-') in SEVEN_REFS or (hw == 'primary' and 'ref' not in t)) else 'main'
        elif hw == 'tertiary': k = 'tert'
        elif hw == 'unclassified': k = 'minor'
        if k: out[k].append(pts)
    return out


def poly_layer(lst, closed_fill=False, width=1, h=CH, w=CW):
    lay = np.zeros((h, w), np.float32)
    for pts in lst:
        p = np.round(pts * 4).astype(np.int32)
        if closed_fill: cv2.fillPoly(lay, [p], 1.0, cv2.LINE_AA, shift=2)
        else: cv2.polylines(lay, [p], False, 1.0, width, cv2.LINE_AA, shift=2)
    return np.clip(lay, 0, 1)


@functools.lru_cache(None)
def static():
    """paper, forests (hatched), streams, villages, minor roads, railways, village names. Cached on disk."""
    path = f'{ROOT}/map/static_v7.png'
    if os.path.exists(path): return cv2.imread(path).astype(np.float32)
    o = osm()
    img = np.ones((CH, CW, 3), np.float32) * PAPER * 1.03 * (0.92 + 0.10 * fbm(CH, CW, 300, 61, 4))[..., None]
    noise = cv2.resize(_ink_noise(33), (CW, CH))

    def ink(lay, a):
        nonlocal img
        lay = lay * a * (0.85 + 0.15 * noise)
        img = img * (1 - lay[..., None]) + INK * lay[..., None]
    forest = poly_layer(o['forest'], True)
    hatch = np.zeros((CH, CW), np.float32)
    for xx in range(-CH, CW, 9): cv2.line(hatch, (xx, CH), (xx + CH, 0), 1.0, 1, cv2.LINE_AA)
    tree = np.zeros((CH, CW), np.float32); rng = np.random.default_rng(5)
    for _ in range(26000):          # small tree marks, only where it is forest
        x, y = int(rng.integers(0, CW)), int(rng.integers(0, CH))
        if forest[y, x] > 0.5: cv2.circle(tree, (x, y), int(rng.integers(3, 6)), 1.0, 1, cv2.LINE_AA)
    ink(forest, 0.07); ink(forest * hatch, 0.22); ink(tree, 0.30)
    edge = cv2.morphologyEx((forest > 0.5).astype(np.uint8), cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)).astype(np.float32)
    ink(edge, 0.35)
    ink(poly_layer(o['stream'], width=2), 0.45); ink(poly_layer(o['river'], width=5), 0.65)
    ink(poly_layer(o['res'], True), 0.42)
    ink(poly_layer(o['minor'], width=2), 0.35); ink(poly_layer(o['tert'], width=3), 0.55)
    ink(poly_layer(o['main'], width=5), 0.62)
    rail = poly_layer(o['rail'], width=3)
    ties = np.zeros((CH, CW), np.float32)
    for pts in o['rail']:
        if len(pts) < 2: continue
        seg = np.linalg.norm(np.diff(pts, axis=0), axis=1); cum = np.concatenate([[0], np.cumsum(seg)])
        for s_ in np.arange(0, cum[-1], 26):
            i = min(max(int(np.searchsorted(cum, s_)), 1), len(pts) - 1)
            d = pts[i] - pts[i - 1]; d = d / max(np.linalg.norm(d), 1e-6); n_ = np.array([-d[1], d[0]])
            a_ = (s_ - cum[i - 1]) / max(seg[i - 1], 1e-6); p = pts[i - 1] + (pts[i] - pts[i - 1]) * a_
            cv2.line(ties, tuple(np.round((p - n_ * 8) * 4).astype(int)), tuple(np.round((p + n_ * 8) * 4).astype(int)), 1.0, 2, cv2.LINE_AA, shift=2)
    ink(rail, 0.70); ink(ties, 0.60)
    from PIL import Image, ImageDraw, ImageFont
    pil = Image.new('L', (CW, CH), 0); d = ImageDraw.Draw(pil)
    fbig = ImageFont.truetype(FONT['serif'], 58); fsm = ImageFont.truetype(FONT['serif'], 46)
    for f_ in (fbig, fsm):
        try: f_.set_variation_by_axes([520])
        except Exception: pass
    seen = set(); dots = np.zeros((CH, CW), np.float32)
    for name, x, y in o['place']:
        if name in VILLAGES and name not in seen:
            seen.add(name); f_ = fbig if VILLAGES[name] else fsm
            tw = f_.getlength(name)
            d.text((x - tw / 2, y + 26), name, font=f_, fill=255)
            cv2.circle(dots, (int(x), int(y)), 9, 1.0, -1, cv2.LINE_AA)
    ink(dots, 0.9)
    la = np.asarray(pil).astype(np.float32) / 255
    img = img * (1 - la[..., None] * 0.80) + INK * la[..., None] * 0.80
    img = cv2.GaussianBlur(img, (0, 0), 0.7)
    cv2.imwrite(path, np.clip(img, 0, 255).astype(np.uint8))
    return img


def route(a, b):
    """shortest path along the downloaded roads (no post-war bypass), in map px."""
    import heapq
    d = json.load(open(f'{ROOT}/map/osm.json'))
    cx, cy = proj(*BASTOGNE)
    adj, coord = {}, {}
    key = lambda q: (round(float(q[0]), 1), round(float(q[1]), 1))
    for e in d['elements']:
        t = e.get('tags', {}); g = e.get('geometry'); hw = t.get('highway')
        if not g or hw not in ('primary', 'secondary', 'tertiary', 'unclassified', 'trunk'): continue
        x, y = proj(np.array([p['lon'] for p in g]), np.array([p['lat'] for p in g]))
        if hw == 'trunk' and np.hypot(x - cx, y - cy).max() < 2.6 * PXKM: continue
        ks = [key(q) for q in zip(x, y)]
        for kk, q in zip(ks, zip(x, y)): coord[kk] = np.array(q)
        for u, v in zip(ks[:-1], ks[1:]):
            w = float(np.hypot(*(coord[u] - coord[v])))
            adj.setdefault(u, []).append((v, w)); adj.setdefault(v, []).append((u, w))
    K = list(coord); C = np.array([coord[kk] for kk in K])
    near = lambda p: K[int(np.argmin(np.hypot(C[:, 0] - p[0], C[:, 1] - p[1])))]
    s_, g_ = near(a), near(b); dist = {s_: 0.0}; prev = {}; hq = [(0.0, s_)]
    while hq:
        dd, u = heapq.heappop(hq)
        if u == g_: break
        if dd > dist.get(u, 1e18): continue
        for v, w in adj.get(u, ()):
            if dd + w < dist.get(v, 1e18): dist[v] = dd + w; prev[v] = u; heapq.heappush(hq, (dd + w, v))
    out = [g_]
    while out[-1] != s_: out.append(prev[out[-1]])
    return np.array([coord[kk] for kk in out[::-1]])


@functools.lru_cache(None)
def seven_roads():
    """the seven roads as an alpha layer, each pixel's distance from Bastogne (map widths) and its arm (0..6)."""
    sev = osm()['seven']
    cx, cy = proj(*BASTOGNE)
    # Where today's N4/N85 run on the post-war bypass, the old roads into the town are missing from the bold set.
    # Arlon (S) and Marche (W): short breaks (~0.6-0.7 km), bridged straight. Neufchâteau (SW, ~2.4 km): routed
    # along the real roads that are left (the straight old road through Isle-la-Hesse). Offsets: map px from the centre.
    links = [np.array([[cx + 45, cy + 240], [cx + 30, cy + 307]]), np.array([[cx - 292, cy - 48], [cx - 210, cy - 30]]),
             route((cx - 120, cy + 112), (cx - 345, cy + 307))]
    lay = poly_layer(sev + links, width=15)
    yy, xx = np.mgrid[0:CH, 0:CW].astype(np.float32)
    dist = np.hypot(xx - cx, yy - cy) / CW
    ang = np.degrees(np.arctan2(-(yy - cy), xx - cx))
    dif = np.stack([np.abs((ang - a + 180) % 360 - 180) for a in ARMS])
    return lay, dist, np.argmin(dif, 0).astype(np.float32)


CORE = 0.035          # map widths around the centre (the town's own streets): inked with the first arm


def view(lon, lat, zoom, arm_r=None, roads_a=1.0):
    """zoom 1 = the map width fills the frame width. arm_r: per arm, how far it is inked (map widths); None = all."""
    cx, cy = proj(lon, lat)
    s = W * zoom / CW
    M = np.float32([[s, 0, W / 2 - cx * s], [0, s, H / 2 - cy * s]])
    out = cv2.warpAffine(static(), M, (W, H), flags=cv2.INTER_AREA if s < 1 else cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    lay, dist, arm = seven_roads()
    a = cv2.warpAffine(lay, M, (W, H), flags=cv2.INTER_AREA if s < 1 else cv2.INTER_LINEAR)
    if arm_r is not None:
        dd = cv2.warpAffine(dist, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        am = cv2.warpAffine(arm, M, (W, H), flags=cv2.INTER_NEAREST, borderMode=cv2.BORDER_REPLICATE).astype(np.int32)
        r = np.asarray(arm_r, np.float32)[np.clip(am, 0, 6)]
        r = np.maximum(r, np.where(dd < CORE, max(arm_r) and CORE * 1.2, 0))
        a = a * np.clip((r - dd) / 0.006, 0, 1)
    a = a * roads_a * 0.95 * (0.85 + 0.15 * _ink_noise(35))
    out = out * (1 - a[..., None]) + INK * a[..., None]
    return out, M


def scr(M, lonlat):
    x, y = proj(np.asarray(lonlat)[..., 0], np.asarray(lonlat)[..., 1])
    return np.stack([x, y], -1) @ M[:, :2].T + M[:, 2]


def ink_path(img, M, lonlat, frac, width=8, alpha=1.0, head=True, color=INK, dash=0):
    if frac <= 0.001 or alpha <= 0.001: return img
    pts_all = scr(M, lonlat)
    seg = np.linalg.norm(np.diff(pts_all, axis=0), axis=1); cum = np.concatenate([[0], np.cumsum(seg)])
    L = cum[-1] * frac
    i = int(np.searchsorted(cum, L))
    pts = pts_all[:max(i, 1)]
    if i < len(pts_all):
        a = (L - cum[i - 1]) / max(seg[i - 1], 1e-6)
        pts = np.vstack([pts, pts_all[i - 1] + a * (pts_all[i] - pts_all[i - 1])])
    lay = np.zeros((H, W), np.float32)
    if dash:
        c2 = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
        for j in range(len(pts) - 1):
            if int(c2[j] // dash) % 2 == 0:
                cv2.line(lay, tuple(np.round(pts[j] * 4).astype(int)), tuple(np.round(pts[j + 1] * 4).astype(int)), 1.0, width, cv2.LINE_AA, shift=2)
    else:
        cv2.polylines(lay, [np.round(pts * 4).astype(np.int32)], False, 1.0, width, cv2.LINE_AA, shift=2)
    if head and len(pts) > 2:
        d = pts[-1] - pts[-3]; d = d / max(np.linalg.norm(d), 1e-6); n_ = np.array([-d[1], d[0]])
        tip = pts[-1] + d * 16
        tri = np.array([tip, tip - d * 58 + n_ * 30, tip - d * 58 - n_ * 30])
        cv2.fillPoly(lay, [np.round(tri * 4).astype(np.int32)], 1.0, cv2.LINE_AA, shift=2)
    lay = cv2.GaussianBlur(lay, (0, 0), 0.8) * alpha * (0.85 + 0.15 * _ink_noise(31))
    return img * (1 - lay[..., None] * 0.92) + color * lay[..., None] * 0.92


def town(img, M, a=1.0, r=24):
    if a <= 0.001: return img
    x, y = scr(M, BASTOGNE)
    lay = np.zeros((H, W), np.float32)
    cv2.circle(lay, (int(round(x * 4)), int(round(y * 4))), r * 4, 1.0, -1, cv2.LINE_AA, shift=2)
    ring = np.zeros((H, W), np.float32)
    cv2.circle(ring, (int(round(x * 4)), int(round(y * 4))), (r + 10) * 4, 1.0, 6, cv2.LINE_AA, shift=2)
    img = img * (1 - ring[..., None] * 0.9 * a) + INK * ring[..., None] * 0.9 * a
    return img * (1 - lay[..., None] * 0.95 * a) + INK * lay[..., None] * 0.95 * a


def label(img, M, text, a, size=86, dy=-110):
    if a <= 0: return img
    x, y = scr(M, BASTOGNE)
    al = text_layer([text], 'serif', size, 680)
    glow = cv2.GaussianBlur(cv2.dilate(al, np.ones((9, 9), np.uint8)), (0, 0), 6)
    img = paste_alpha(img, glow, x, y + dy, PAPER * 1.05, a * 0.9, shadow=0.0, rough=False)
    return paste_alpha(img, al, x, y + dy, INK, a, shadow=0.0, rough=True)


# German thrusts (ink): from the east, passing north and south of the town (to Noville/Foy, to Marvie/Assenois)
THRUSTS = [((5.98, 50.10), (5.84, 50.11), (5.74, 50.075)),
           ((5.99, 50.02), (5.88, 50.04), (5.785, 50.015)),
           ((5.98, 49.90), (5.85, 49.92), (5.74, 49.945))]


def bez(p0, c, p1, n=90):
    s_ = np.linspace(0, 1, n)[:, None]
    p0, c, p1 = np.array(p0), np.array(c), np.array(p1)
    return (1 - s_) ** 2 * p0 + 2 * (1 - s_) * s_ * c + s_ ** 2 * p1


def g06(u, t0=0.12, step=0.085, dur=0.16, thr0=0.80, lab0=0.06):
    """«Στον δρόμο τους βρίσκεται η Μπαστόν, μια μικρή βελγική πόλη, κόμβος επτά δρόμων.»
    the seven roads ink in one after another (t0 + k*step, each over dur of the shot); the German thrusts from thr0,
    the label from lab0 (render10 sets all of them from the word times)."""
    arm_r = [0.42 * ease(clamp01((u - t0 - k * step) / dur)) for k in range(7)]
    out, M = view(lerp(5.74, 5.725, u), 50.00, lerp(2.3, 2.9, ease(u)), arm_r=arm_r)
    out = town(out, M, a=ease(clamp01(u / 0.12)))
    out = label(out, M, 'Μπαστόν', clamp01((u - lab0) / 0.15))
    for j, (p0, c, p1) in enumerate(THRUSTS):
        out = ink_path(out, M, bez(p0, c, p1), 0.95 * ease(clamp01((u - thr0 - j * 0.04) / 0.20)), width=14, alpha=0.9)
    return out * vignette()


def ring_pts(r_km=7.0, n=260, start=-30):
    a = np.radians(np.linspace(start, start + 360, n))
    wob = 1 + 0.08 * np.sin(a * 3 + 0.7) + 0.05 * np.sin(a * 5 + 2.1)
    return np.stack([BASTOGNE[0] + r_km * wob / (111.32 * COSL) * np.cos(a), BASTOGNE[1] + r_km * wob / 111.32 * np.sin(a)], 1)


def g09(u):
    """«Σε δύο μέρες, ο κλοιός κλείνει γύρω τους.» The ring is drawn all the way round."""
    close = ease(clamp01((u - 0.05) / 0.75))
    out, M = view(5.725, 50.00, lerp(2.9, 3.4, ease(u)))
    for p0, c, p1 in THRUSTS:
        out = ink_path(out, M, bez(p0, c, p1), 0.95, width=14, alpha=lerp(0.9, 0.30, close))
    out = ink_path(out, M, ring_pts(), close, width=16, alpha=0.95, head=False, dash=30)
    out = ink_path(out, M, ring_pts(7.8), close, width=5, alpha=0.6, head=False)
    out = town(out, M)
    out = label(out, M, 'Μπαστόν', 1.0)
    return out * vignette()


if __name__ == '__main__':
    os.makedirs(f'{ROOT}/test', exist_ok=True)
    static()
    for name, fn, us in (('06', g06, (0.25, 0.45, 0.65, 1.0)), ('09', g09, (0.6, 1.0))):
        for u in us:
            img = np.clip(fn(u), 0, 255).astype(np.uint8)
            cv2.imwrite(f'{ROOT}/test/map_{name}_{int(u * 100):03d}.jpg', img, [cv2.IMWRITE_JPEG_QUALITY, 88])
    print('ok', CW, CH)
