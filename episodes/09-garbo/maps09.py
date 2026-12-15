"""Episode 9 maps: preview stills now; the same functions go into render09.py.
   MT_ROOT=/home/user/ep09 python3 maps09.py   -> $MT_ROOT/test/map_<shot>.jpg
Natural Earth land, no modern borders. The episode's one red = the pin at Pas-de-Calais (Garbo's lie).
G08/G09: Madrid -> an arrow towards London (the German orders), then the one he took: Lisbon.
G19: the Channel, the red pin at Calais.  G28b: the Normandy arrows fade, the pin at Calais glows again."""
import sys, os, json, functools, math
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'engine'))
from eng import *
from eng import _ink_noise

WHITE = (236, 242, 246)
RED = np.array([40, 36, 172], np.float32)          # BGR


class Map:
    def __init__(self, lon0, lon1, lat0, lat1, mw, labels, seed=41):
        self.b = (lon0, lon1, lat0, lat1); self.mw = mw
        self.cosl = math.cos(math.radians((lat0 + lat1) / 2))
        self.mh = int(mw * (lat1 - lat0) / ((lon1 - lon0) * self.cosl))
        self.labels, self.seed = labels, seed

    def proj(self, lon, lat):
        lon0, lon1, lat0, lat1 = self.b
        return (np.asarray(lon) - lon0) / (lon1 - lon0) * self.mw, (lat1 - np.asarray(lat)) / (lat1 - lat0) * self.mh

    def polys(self):
        lon0, lon1, lat0, lat1 = self.b
        gj = json.load(open(f'{ROOT}/map/ne_10m_land.geojson')); out = []
        for ft in gj['features']:
            g = ft['geometry']
            if g is None: continue
            for poly in {'Polygon': [g['coordinates']], 'MultiPolygon': g['coordinates']}.get(g['type'], []):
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
        land = np.zeros((MH, MW), np.uint8); coast = []
        for arr in self.polys():
            x, y = self.proj(arr[:, 0], arr[:, 1]); pts = np.stack([x, y], 1)
            cv2.fillPoly(land, [np.round(pts * 4).astype(np.int32)], 255, cv2.LINE_AA, shift=2); coast.append(pts)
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
        # the view shrinks the map ~0.5x: soften once, or the 11-px sea hatching turns into moire blocks
        return cv2.GaussianBlur(img, (0, 0), 0.9)

    def view(self, img, lon, lat, zoom):
        cx, cy = self.proj(lon, lat)
        s = W * zoom / self.mw
        M = np.float32([[s, 0, W / 2 - cx * s], [0, s, H / 2 - cy * s]])
        return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE), M

    def scr(self, M, lonlat):
        x, y = self.proj(np.asarray(lonlat)[..., 0], np.asarray(lonlat)[..., 1])
        return np.stack([x, y], -1) @ M[:, :2].T + M[:, 2]


MADRID, LISBON, LONDON = (-3.70, 40.42), (-9.14, 38.72), (-0.13, 51.51)
CALAIS = (1.86, 50.95)
MAP_IB = Map(-13.0, 5.0, 32.5, 56.5, 3000, [
    ('ΙΣΠΑΝΙΑ', -2.9, 38.7, 96, 22, 0), ('ΠΟΡΤΟΓΑΛΙΑ', -8.0, 40.6, 54, 8, 0), ('ΓΑΛΛΙΑ', 0.6, 46.6, 96, 22, 0),
    ('ΑΓΓΛΙΑ', -1.7, 52.7, 86, 18, 0), ('ΑΤΛΑΝΤΙΚΟΣ', -7.6, 46.4, 62, 14, 0),
    ('Μαδρίτη', *MADRID, 70, 2, 64), ('Λισαβόνα', -7.25, 38.72, 70, 2, 0), ('Λονδίνο', *LONDON, 70, 2, -64)], seed=51)
MAP_CH = Map(-7.0, 7.0, 43.0, 57.5, 3000, [
    ('ΑΓΓΛΙΑ', -1.6, 52.3, 100, 24, 0), ('ΓΑΛΛΙΑ', 1.6, 47.7, 100, 24, 0),
    ('Λονδίνο', *LONDON, 64, 2, -60), ('Νορμανδία', -0.4, 48.85, 66, 4, 0), ('Πα ντε Καλέ', 2.75, 50.35, 64, 2, 0)], seed=53)
D_DAY = [((-1.10, 50.75), (-1.2, 50.1), (-1.05, 49.42)),          # Portsmouth -> Gold/Juno/Sword (ink, not red)
         ((-0.75, 50.78), (-0.5, 50.1), (-0.35, 49.40)),
         ((-1.55, 50.68), (-1.9, 50.0), (-1.20, 49.45))]


def bez(p0, c, p1, n=80):
    s_ = np.linspace(0, 1, n)[:, None]
    p0, c, p1 = np.array(p0), np.array(c), np.array(p1)
    return (1 - s_) ** 2 * p0 + 2 * (1 - s_) * s_ * c + s_ ** 2 * p1


def ink_path(img, m, M, lonlat, frac, width=8, alpha=1.0, head=True, color=INK):
    """an ink line along lon/lat points, drawn up to `frac` of its length, with an arrow head at its tip."""
    if frac <= 0.001 or alpha <= 0.001: return img
    scr = m.scr(M, lonlat)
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
        tip = pts[-1] + d * 12
        tri = np.array([tip, tip - d * 40 + n_ * 18, tip - d * 40 - n_ * 18])
        cv2.fillPoly(lay, [np.round(tri * 4).astype(np.int32)], 1.0, cv2.LINE_AA, shift=2)
    lay = cv2.GaussianBlur(lay, (0, 0), 0.8) * alpha * (0.85 + 0.15 * _ink_noise(31))
    return img * (1 - lay[..., None] * 0.92) + color * lay[..., None] * 0.92


def ink_dot(img, m, M, lonlat, r=12, alpha=1.0):
    if alpha <= 0.001: return img
    p = m.scr(M, lonlat)
    lay = np.zeros((H, W), np.float32)
    cv2.circle(lay, (int(round(p[0] * 4)), int(round(p[1] * 4))), r * 4, 1.0, -1, cv2.LINE_AA, shift=2)
    lay *= alpha
    return img * (1 - lay[..., None] * 0.92) + INK * lay[..., None] * 0.92


def pin(img, m, M, lonlat, a=1.0, drop=1.0, glow=0.0, r=19):
    """the red pin seen from above: shadow, red head, a small highlight. drop 0->1: it comes down onto the map."""
    if a <= 0.001: return img
    x, y = m.scr(M, lonlat)
    lift = (1 - drop) * 70
    if glow > 0:
        g = np.zeros((H, W), np.float32); cv2.circle(g, (int(x), int(y)), 70, 1.0, -1, cv2.LINE_AA)
        g = cv2.GaussianBlur(g, (0, 0), 28) * glow * a * 0.55
        img = img * (1 - g[..., None]) + RED * g[..., None]
    sh = np.zeros((H, W), np.float32)
    cv2.circle(sh, (int(x + 8 + lift * 0.4), int(y + 11 + lift * 0.6)), int(r * (1 + (1 - drop) * 0.4)), 1.0, -1, cv2.LINE_AA)
    sh = cv2.GaussianBlur(sh, (0, 0), 5 + lift * 0.1) * 0.45 * a * (0.4 + 0.6 * drop)
    img = img * (1 - sh[..., None])
    hx, hy = x, y - lift
    hd = np.zeros((H, W), np.float32)
    cv2.circle(hd, (int(round(hx * 4)), int(round(hy * 4))), r * 4, 1.0, -1, cv2.LINE_AA, shift=2)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    shade = np.clip(1.15 - 0.55 * np.hypot(xx - hx + r * 0.35, yy - hy + r * 0.35) / r, 0.45, 1.15)
    hd *= a
    img = img * (1 - hd[..., None]) + (RED * shade[..., None]) * hd[..., None]
    hl = np.zeros((H, W), np.float32)
    cv2.circle(hl, (int(hx - r * 0.35), int(hy - r * 0.38)), max(2, r // 4), 1.0, -1, cv2.LINE_AA)
    hl = cv2.GaussianBlur(hl, (0, 0), 1.5) * 0.8 * a
    return img * (1 - hl[..., None]) + np.array(WHITE, np.float32) * hl[..., None]


def card_at(img, lines, a, size=64, y=0.14):
    if a <= 0: return img
    al = text_layer(lines, 'serif', size, 560, 1.25)
    cy = int(H * y)
    img = band(img, cy - al.shape[0] // 2 - 6, cy + al.shape[0] // 2 + 6, 0.45 * a, 90)
    return paste_alpha(img, al, W / 2, cy, WHITE, a, shadow=1.0, rough=True)


# ---------------------------------------------------------------- frames (u: 0..1 through the shot)
def g08(u):
    m = MAP_IB
    out, M = m.view(m.static(), lerp(-3.8, -4.2, u), lerp(43.5, 45.6, u), lerp(1.55, 1.35, u))
    out = ink_dot(out, m, M, MADRID); out = ink_dot(out, m, M, LONDON, r=9)
    out = ink_path(out, m, M, bez(MADRID, (-6.5, 46.5), LONDON), 0.95 * ease(clamp01(u / 0.9)))
    return out * vignette()


def g09(u):
    m = MAP_IB
    out, M = m.view(m.static(), lerp(-4.2, -6.2, u), lerp(45.6, 42.2, u), lerp(1.35, 1.50, u))
    out = ink_dot(out, m, M, MADRID); out = ink_dot(out, m, M, LONDON, r=9)
    out = ink_path(out, m, M, bez(MADRID, (-6.5, 46.5), LONDON), 0.95, alpha=lerp(1.0, 0.28, ease(clamp01(u / 0.3))))
    f = ease(clamp01((u - 0.2) / 0.45))
    out = ink_path(out, m, M, bez(MADRID, (-6.6, 40.9), LISBON), 0.90 * f)
    out = ink_dot(out, m, M, LISBON, r=12, alpha=ease(clamp01((f - 0.9) / 0.1)))
    out = out * vignette()
    return card_at(out, ['Λισαβόνα'], clamp01((u - 0.55) / 0.15), 72)


def g19(u):
    m = MAP_CH
    out, M = m.view(m.static(), lerp(-0.6, 0.6, u), lerp(50.2, 50.6, u), lerp(1.45, 1.75, u))
    out = ink_dot(out, m, M, LONDON, r=9)
    out = out * vignette()
    out = pin(out, m, M, CALAIS, a=clamp01((u - 0.25) / 0.08), drop=ease(clamp01((u - 0.25) / 0.18)))
    return card_at(out, ['Πα ντε Καλέ'], clamp01((u - 0.4) / 0.15), 68)


def g28b(u):
    m = MAP_CH
    out, M = m.view(m.static(), lerp(-0.4, 0.9, u), lerp(49.9, 50.6, u), lerp(1.60, 1.85, u))
    out = ink_dot(out, m, M, LONDON, r=9)
    fade = lerp(1.0, 0.22, ease(clamp01((u - 0.15) / 0.35)))
    for p0, c, p1 in D_DAY:
        out = ink_path(out, m, M, bez(p0, c, p1), 1.0, width=7, alpha=fade)
    out = out * vignette()
    return pin(out, m, M, CALAIS, a=1.0, glow=ease(clamp01((u - 0.45) / 0.3)))


if __name__ == '__main__':
    os.makedirs(f'{ROOT}/test', exist_ok=True)
    for name, fn, us in (('08', g08, (0.0, 1.0)), ('09', g09, (1.0,)), ('19', g19, (1.0,)), ('28b', g28b, (0.0, 1.0))):
        for u in us:
            img = np.clip(fn(u), 0, 255).astype(np.uint8)
            cv2.imwrite(f'{ROOT}/test/map_{name}_{int(u * 100):03d}.jpg', img, [cv2.IMWRITE_JPEG_QUALITY, 88])
    print('ok')
