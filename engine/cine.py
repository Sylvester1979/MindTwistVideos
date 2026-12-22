"""cine: the camera, the light and the air of a drawn plate. The look stays ours (ink on warm paper); only what a
documentary camera would do is added: depth, focus, lamps that flicker, snow, smoke, fire. Guide: docs/CINE.md

  scene(key)   the drawing + its depth map (depth_hd/<key>.npy, from `python3 engine/depth.py --hd <key> ...`)
  play(spec,t) one shot described by numbers: camera, depth, focus, lamps, breath, snow, drift. Enough for most shots
  parts        rack, lamp, flame_warp, flow_sample, fill_solid, Snow, Embers, puff, ink_reveal: for the few shots built by hand
  plates       deflake, cloudfill, region: preparing a drawing (drawn flakes out, something removed from a sky, soft masks)

Coordinates: cameras in plate fractions (0-1), points (lamps, mouths, fires) in plate pixels. Depth: 0 = far, 1 = near.
depth_hd is a folder of its own on purpose: the older renderers read depth/ and must not change."""
import os, functools, math
import numpy as np, cv2
from eng import *

YS, XS = np.mgrid[0:H, 0:W].astype(np.float32)
QC = [] if os.environ.get('CINE_QC') else None        # tools/qc.py camera: what every camera move really reads from its plate


# ---------------------------------------------------------------- small tools
def ss(x, a, b):
    """smoothstep on arrays: 0 at a, 1 at b"""
    u = np.clip((x - a) / (b - a), 0, 1); return u * u * (3 - 2 * u)


def soft(x):
    """ease in and out, as a plain float (a numpy float would turn whole frames into float64)"""
    x = min(1.0, max(0.0, x)); return float(0.5 - 0.5 * math.cos(math.pi * x))


def mix(a, b, u): return tuple(lerp(p, q, u) for p, q in zip(a, b))


def rm(img, mx, my):
    return cv2.remap(img, np.asarray(mx, np.float32), np.asarray(my, np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


@functools.lru_cache(256)
def _tab(seed): return np.random.default_rng(seed).uniform(-1, 1, 512)


def vnoise(t, seed, f=1.0):
    """smooth noise in time, -1..1, about f changes per second. The same t always gives the same value (chunks agree)."""
    tab = _tab(seed); x = t * f; i = int(math.floor(x)); u = x - i; u = u * u * (3 - 2 * u)
    return float(tab[i % 512] * (1 - u) + tab[(i + 1) % 512] * u)


@functools.lru_cache(16)
def nmap(seed):
    """tileable noise picture, 1024 px, -1..1"""
    r = np.random.default_rng(seed); n = np.zeros((1024, 1024), np.float32)
    for g, a in ((10, 1.), (22, .5), (45, .25)):
        c = np.pad(r.uniform(-1, 1, (g, g)).astype(np.float32), 3, mode='wrap'); k = 1024 / g
        n += a * cv2.warpAffine(c, np.float32([[1 / k, 0, 3], [0, 1 / k, 3]]), (1024, 1024), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP)
    return n / 1.3


# ---------------------------------------------------------------- the drawing in depth
class Scene:
    def __init__(s, key, img=None, depth=None):
        clean = f'{ROOT}/plates/{key}_c.png'                      # a prepared plate (deflake etc.) wins over the plain one
        s.img = img if img is not None else cv2.imread(clean if os.path.exists(clean) else f'{ROOT}/plates/{key}.png').astype(np.float32)
        s.key = key; s.h, s.w = s.img.shape[:2]
        d = np.load(f'{ROOT}/depth_hd/{key}.npy').astype(np.float32) if depth is None else depth
        s.set_depth(cv2.resize(d, (s.w, s.h), interpolation=cv2.INTER_LINEAR))

    def set_depth(s, d):
        """dsharp: true edges (what hides a snowflake, what is in focus). d: for the camera: the near side grown by 7 px and the
        step softened, so the ink outline travels with the nearer thing and the paper behind it stretches instead of tearing."""
        s.dsharp = d
        s.d = cv2.GaussianBlur(cv2.dilate(d, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))), (0, 0), 5)

    def centre(s, cam):
        """(cx, cy, k): the camera centre in plate px, kept inside the drawing, and plate px per screen px"""
        k = s.w / W / float(cam[2]); hw, hh = W / 2 * k, H / 2 * k
        return min(max(float(cam[0] * s.w), hw + 6), s.w - hw - 6), min(max(float(cam[1] * s.h), hh + 6), s.h - hh - 6), k

    def maps(s, cam, par=(0, 0, 0), pivot=0.5):
        """screen px -> plate px. par = (px, py, dolly): sideways shift and push in plate px between far and near; `pivot` is the
        depth that stays put (put it on the subject)."""
        cx, cy, k = s.centre(cam); px, py, pz = (float(v) for v in par)
        mx0 = (XS - W / 2) * k + cx; my0 = (YS - H / 2) * k + cy; mx, my = mx0, my0
        if px or py or pz:
            for _ in range(4):
                e = rm(s.d, mx, my) - pivot
                mx = mx0 - e * (px + pz * (mx0 - cx) / s.w); my = my0 - e * (py + pz * (my0 - cy) / s.w)
        if QC is not None:
            out = np.maximum(np.maximum(-mx, mx - (s.w - 1)), np.maximum(-my, my - (s.h - 1)))
            QC.append(dict(key=s.key, scale=1 / k, out=float(out.max()), share=float((out > 0).mean())))
        return mx.astype(np.float32), my.astype(np.float32)

    def screen(s, cam, x, y):
        """plate px -> (screen x, screen y, scale), exact at the pivot depth"""
        cx, cy, k = s.centre(cam); return (x - cx) / k + W / 2, (y - cy) / k + H / 2, 1 / k


scene = functools.lru_cache(None)(Scene)


def region(sc, pts, blur=22, ref=600):
    """a soft mask from a polygon read off a preview `ref` px wide"""
    m = np.zeros((sc.h, sc.w), np.float32); cv2.fillPoly(m, [np.int32(np.array(pts) * (sc.w / ref))], 1.0)
    return cv2.GaussianBlur(m, (0, 0), blur)


# ---------------------------------------------------------------- focus and light
def rack(img, dm, focus, amt, dead=0.10):
    """depth of field: sharp within `dead` of the depth `focus`, blurred up to sigma `amt` far from it. 2.5-5 is enough."""
    if amt < 0.3: return img
    c = cv2.GaussianBlur(np.clip((np.abs(dm - focus) - dead) / 0.45, 0, 1), (0, 0), 4)[..., None]
    b1 = cv2.GaussianBlur(img, (0, 0), amt * 0.45)
    b2 = cv2.resize(cv2.GaussianBlur(cv2.resize(img, (W // 2, H // 2), interpolation=cv2.INTER_AREA), (0, 0), amt * 0.5), (W, H))
    return img * np.clip(1 - 2 * c, 0, 1) + b1 * (1 - np.abs(2 * c - 1)) + b2 * np.clip(2 * c - 1, 0, 1)


def light(mx, my, x, y, r):
    """a round pool of light around a plate point, 1 at its centre"""
    return np.exp(-((mx - x) ** 2 + (my - y) ** 2) / (2 * r * r))[..., None]


def lamp(img, mx, my, t, x, y, r=420, base=0.80, gain=0.30, flick=1.6, core=85, glow=(0.10, 0.9), f=((0.10, 5.5), (0.05, 13)), seed=1, cy=None):
    """a lamp or a candle that is really lit: the room dims to `base`, the pool around it brightens and flickers.
    f = ((amount, changes per second), ...). core/glow: the small halo at the flame itself, at height cy."""
    n = sum(a * vnoise(t, seed + i, q) for i, (a, q) in enumerate(f))
    img = img * (base + (gain + flick * n) * light(mx, my, x, y, r))
    return img + PAPER * light(mx, my, x, y if cy is None else cy, core) * (glow[0] + glow[1] * n)


def flame_warp(mx, my, t, x, y0, y1, width=52, seed=11):
    """a drawn candle flame that leans and stretches. y1 = its foot, y0 = a little above its tip (plate px)."""
    w = np.exp(-((mx - x) / width) ** 2) * ss(y1 - my, 0, 170) * ss(my, y0, y0 + 60)
    sway = 15 * vnoise(t, seed, 2.6) + 7 * vnoise(t, seed + 1, 7)
    return mx - w * (sway + 5 * np.sin(my / 26 + t * 11)), my + w * 20 * vnoise(t, seed + 2, 4.2)


# ---------------------------------------------------------------- smoke and fire
def flow_sample(img, mx, my, t, flows, src=None):
    """the plate with parts of it drifting for ever. flows: [(weight map, vx, vy px/s, period s, wobble px, seed)].
    Two overlapping phases, so nothing jumps. src = fill_solid(...): the picture WITHOUT the solid things, otherwise the smoke
    drags beams and roofs along with it. Smoke: vy -50..-70, period 1.6-1.9. Flames: vy -190, period 0.5."""
    out = rm(img, mx, my); src = img if src is None else src
    for wmap, vx, vy, per, wob, sd in flows:
        w = rm(wmap, mx, my)
        if w.max() < 0.01: continue
        ty = (my - vy * t) % 1024; nx, ny = rm(nmap(sd), mx % 1024, ty), rm(nmap(sd + 1), mx % 1024, ty); acc = 0
        for ph in (0.0, 0.5):
            p = (t / per + ph) % 1.0; q = (p - 0.5) * per
            acc = acc + (1 - abs(2 * p - 1)) * rm(src, mx - w * (vx * q) - w * nx * wob, my - w * (vy * q) - w * ny * wob)
        a = np.clip(w * 3, 0, 1)[..., None]; out = out * (1 - a) + acc * a
    return out


def fill_solid(img, solid, sig=16):
    """the same picture with the solid things (mask) replaced by what surrounds them"""
    k = (1 - np.clip(cv2.dilate(solid.astype(np.float32), np.ones((9, 9))), 0, 1))[..., None]; out = img * k
    acc = np.zeros_like(img); wt = np.zeros(img.shape[:2] + (1,), np.float32); n = (img.shape[1], img.shape[0])
    for s, a in ((sig, 1.), (sig * 4, .02), (sig * 14, .0004)):
        q = 4 if s > 20 else 1; small = lambda v: cv2.resize(v, None, fx=1 / q, fy=1 / q, interpolation=cv2.INTER_AREA)
        acc += a * cv2.resize(cv2.GaussianBlur(small(out), (0, 0), s / q), n)
        wt += a * cv2.resize(cv2.GaussianBlur(small(k[..., 0]), (0, 0), s / q), n)[..., None]
    g = np.random.default_rng(2).normal(0, 1, img.shape[:2]).astype(np.float32)
    return (out + (acc / np.maximum(wt, 1e-7) + cv2.GaussianBlur(g, (0, 0), 1.2)[..., None] * 22) * (1 - k)).astype(np.float32)


class Embers:
    """sparks that rise from fires. at = [(x, y, spread), ...] in screen px at scale 1; apply(..., sc) scales them."""
    def __init__(s, at, n=130, seed=9, rise=330):
        s.at = at; s.r = np.random.default_rng(seed).random((n, 6)); s.rise = rise

    def apply(s, img, t, sc=1.0):
        L = np.zeros((H, W), np.float32)
        for i, q in enumerate(s.r):
            x0, y0, sp = s.at[i % len(s.at)]; life = 1.0 + 1.6 * q[0]; a = ((t + q[1] * 9) % life) / life
            pos = lambda a: (x0 + (q[2] - .5) * sp + (60 * q[3] + 20) * a * life + 26 * math.sin(a * 7 + q[4] * 6.3) * a,
                             y0 - s.rise * (.6 + .8 * q[5]) * a * life * (1 - .25 * a))
            (X, Y), (U, V) = pos(a), pos(max(0, a - .018))
            cv2.line(L, (int(U * sc * 8), int(V * sc * 8)), (int(X * sc * 8), int(Y * sc * 8)), (1 - a) ** .7 * min(1, a * 8), 1 if q[0] < .65 else 2, cv2.LINE_AA, 3)
        l = np.clip(L + cv2.GaussianBlur(L, (0, 0), 6) * 1.5, 0, 1)[..., None]
        return img * (1 - l) + PAPER * 1.06 * l


# ---------------------------------------------------------------- the air: snow, breath
class Snow:
    """flakes at different depths, hidden by whatever stands nearer than they do; near ones bigger, softer, faster.
    fall 120 = a silent scene, 230 = weather. A drawing with flakes already in its sky goes through deflake() first."""
    def __init__(s, n=420, seed=3, wind=-60, fall=210):
        r = np.random.default_rng(seed); s.x = r.random(n); s.y = r.random(n); s.z = r.random(n) ** 1.6; s.p = r.random(n) * 6.28
        s.f = .6 + r.random(n); s.a = .55 + .45 * r.random(n); s.wind, s.fall = wind, fall

    def apply(s, img, dm, t, shift=(0, 0), amt=1.0):
        far = np.zeros((H, W), np.float32); mid = far.copy(); near = far.copy()
        for x, y, z, p, f, a in zip(s.x, s.y, s.z, s.p, s.f, s.a):
            v = .35 + z * 1.25
            X = (x * (W + 300) + s.wind * v * t + 16 * (.4 + z) * math.sin(f * t * 1.7 + p) + shift[0] * z) % (W + 300) - 150
            Y = (y * (H + 200) + s.fall * v * t + shift[1] * z) % (H + 200) - 100
            L, r, zz = (far, 1.5 + 2.2 * z, .16) if z < .33 else (mid, 2.4 + 3.4 * z, .5) if z < .72 else (near, 5 + 7 * z, 9)
            ix, iy = int(X), int(Y)
            if zz < 1 and (not (0 <= ix < W and 0 <= iy < H) or dm[iy, ix] > max(zz, z)): continue
            dx, dy = s.wind * v / 60, s.fall * v / 60                                   # the streak of half a frame
            cv2.line(L, (int((X - dx) * 8), int((Y - dy) * 8)), (int((X + dx) * 8), int((Y + dy) * 8)), float(a), max(1, int(r)), cv2.LINE_AA, 3)
        l = np.maximum(cv2.GaussianBlur(far, (0, 0), .8), cv2.GaussianBlur(mid, (0, 0), 1.3))
        ns = cv2.resize(cv2.GaussianBlur(cv2.resize(near, (W // 2, H // 2)), (0, 0), 3.2), (W, H)) * .75
        l = (np.maximum(l, ns) * .9 * amt)[..., None]
        return img * (1 - l) + PAPER * 1.03 * l


def puff(img, x, y, t, dur=1.3, dx=-90, dy=-26, size=75, amt=.34, seed=5):
    """one breath in the cold, screen px; t = seconds since it left the mouth"""
    u = t / dur
    if not 0 < u < 1: return img
    cx, cy = x + dx * (1 - (1 - u) ** 2), y + dy * u; r = size * (.25 + .9 * u ** .7)
    f = rm(nmap(seed), ((XS - cx) * 2.6 + 300) % 1024, ((YS - cy) * 2.6 + 90 * t) % 1024)
    g = np.exp(-(((XS - cx) / (1.5 * r)) ** 2 + ((YS - cy) / r) ** 2)) * np.clip(.65 + .75 * f, 0, 1.2)
    a = (g * amt * min(1, u * 6) * (1 - u) ** 1.2)[..., None]
    return img * (1 - a) + PAPER * a


# ---------------------------------------------------------------- the ink transition: act changes only, 3-4 in a video
def ink_reveal(a, b, u, seed=11, center=(.5, .55)):
    """b comes through a as spreading ink with a dark wet edge. 0.7 s is what the user approved (22/12)."""
    m = ink_mask(ease(u), seed, center, .07)
    return (a * (1 - m) + b * m) * (1 - 2.6 * m * (1 - m))


# ---------------------------------------------------------------- one shot from numbers
def play(sp, t):
    """sp (times in video seconds, points in plate px; everything but key, span, cam is optional):
      key    plate                         span   (t0, t1) the whole shot: depth, snow and slow drift run over it, linearly
      cam    ((cx, cy, zoom), (cx, cy, zoom))     move   (t0, t1) when the camera goes from the first to the second (default: span)
      ease   'soft' | a power (1 = steady)        creep  extra zoom over the span (0.03 = 3 %): the shot never freezes
      par    ((x0, x1), (y0, y1)) sideways depth shift, plate px          dolly  (d0, d1) push through depth; dolly_on 'span' | 'move'
      pivot  the depth that stays still    focus  (f0, f1) depths, pulled during focus_at (default: move); blur (b0, b1); dead
      flame  dict -> flame_warp            flows, src -> flow_sample      lamps  [dict -> lamp]
      breath [dict(x, y, t0, dur, dx, dy, size, amt, seed)] px at scale 1  snow  (Snow, shift start, shift end, amount)"""
    sc = sp.get('scene') or scene(sp['key']); lin = lambda ab: clamp01((t - ab[0]) / (ab[1] - ab[0]))
    v = lin(sp['span']); m = lin(sp.get('move', sp['span'])); e = sp.get('ease', 'soft'); u = soft(m) if e == 'soft' else m ** e
    c = mix(*sp['cam'], u); cam = (c[0], c[1], c[2] * (1 + sp.get('creep', 0) * v))
    (x0, x1), (y0, y1) = sp.get('par', ((0, 0), (0, 0))); d = sp.get('dolly', (0, 0))
    mx, my = sc.maps(cam, (lerp(x0, x1, v), lerp(y0, y1, v), lerp(*d, u if sp.get('dolly_on') == 'move' else v)), sp.get('pivot', .5))
    fx, fy = flame_warp(mx, my, t, **sp['flame']) if 'flame' in sp else (mx, my)
    o = flow_sample(sc.img, fx, fy, t, sp['flows'], sp.get('src')) if 'flows' in sp else rm(sc.img, fx, fy)
    dm = rm(sc.dsharp, mx, my)
    if 'focus' in sp:
        q = soft(lin(sp['focus_at'])) if 'focus_at' in sp else u
        o = rack(o, dm, lerp(*sp['focus'], q), lerp(*sp.get('blur', (3, 3)), v), sp.get('dead', .10))
    for l in sp.get('lamps', ()): o = lamp(o, mx, my, t, **l)
    for b in sp.get('breath', ()):
        X, Y, z = sc.screen(cam, b['x'], b['y'])
        o = puff(o, X, Y, t - b['t0'], b.get('dur', 1.5), b.get('dx', -120) * z, b.get('dy', -26) * z, b.get('size', 80) * z, b.get('amt', .34), b.get('seed', 5))
    if 'snow' in sp:
        s, a, b, amt = sp['snow']; o = s.apply(o, dm, t, mix(a, b, v), amt)
    return o


# ---------------------------------------------------------------- preparing plates
def charcoal(h, w, seed):
    """the grain of our drawings, as an offset around 0"""
    n = np.random.default_rng(seed).normal(0, 1, (h, w)).astype(np.float32)
    return (cv2.GaussianBlur(n, (0, 0), 1.2) * 26 + cv2.GaussianBlur(n, (0, 0), 3) * 22)[..., None]


def deflake(img, sky, r=23, th=30):
    """uint8 plate, bool mask of open sky -> the drawn snowflakes painted out (they would hang still among the falling ones).
    Only small bright spots go. Keep trees out of the mask: `sky` = far depth, dilated by ~25 px, and only the top of the plate."""
    g = cv2.GaussianBlur(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), (0, 0), 1.6)
    op = cv2.morphologyEx(g, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (r, r)))
    big = cv2.resize(cv2.medianBlur(cv2.resize(g, None, fx=.25, fy=.25), 41), (g.shape[1], g.shape[0]))
    m = ((g.astype(int) - np.maximum(op, big.astype(int) - 12) > th) & sky).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    ok = np.zeros(n, np.uint8); ok[1:] = (st[1:, 4] < 420) & (st[1:, 4] > 6)
    m = cv2.dilate(ok[lab] * 255, np.ones((9, 9), np.uint8)); out = cv2.inpaint(img, m, 5, cv2.INPAINT_TELEA).astype(np.float32)
    ms = cv2.GaussianBlur(m, (0, 0), 1.5)[..., None] / 255.
    return np.clip(out + charcoal(*g.shape, 4) * .6 * ms, 0, 255).astype(np.uint8)


def cloudfill(img, hole, seed=71):
    """uint8 plate, uint8 mask (1 = remove) -> the hole filled with charcoal night sky (a plane, an explosion taken out)"""
    h, w = img.shape[:2]; s = 8; hm = (cv2.resize(hole * 255, (w // s, h // s)) > 10).astype(np.uint8)
    lo = cv2.inpaint(cv2.resize(img, (w // s, h // s), interpolation=cv2.INTER_AREA), hm, 9, cv2.INPAINT_TELEA)
    lo = cv2.resize(cv2.GaussianBlur(lo, (0, 0), 2.5), (w, h), interpolation=cv2.INTER_CUBIC).astype(np.float32)
    r = lo + ((fbm(h, w, 230, seed, 5) - .5) * 105)[..., None] + charcoal(h, w, seed) + ((fbm(h, w, 38, seed + 3, 3) - .5) * 26)[..., None]
    mm = cv2.GaussianBlur(hole.astype(np.float32), (0, 0), 9)[..., None]
    return np.clip(img.astype(np.float32) * (1 - mm) + r * mm, 0, 255)
