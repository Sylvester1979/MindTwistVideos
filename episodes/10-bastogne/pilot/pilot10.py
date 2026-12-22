"""The approved pilot (user 22/12, 16:35): 108.50-133.95 s of ep10 again, same voice, music and drawings, with engine/cine.py.
Four shots are numbers (S28-S31 -> cine.play), three are built by hand and show how: A32 (light on a line of a document),
S33 (bomber layer, the bomb on the word «πέφτει»), S34 (fire). First: engine/depth.py --hd S28 S29 S30 S31 S33 S34, plates_pilot.py
usage: MT_ROOT=/home/user/ep10 python3 pilot10.py stills 113.5 126.4 ... | video f0 f1 out.mp4   (0-764)"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, '..', '..', '..', 'engine'), os.path.join(HERE, '..')]
from cine import *
from encode import Writer
import render10 as R
A, B, HIT = 108.50, 133.95, 126.30
IM = functools.lru_cache(None)(lambda k: cv2.imread(f'{ROOT}/plates/{k}.png').astype(np.float32))

SPEC = {
 'S28': dict(key='S28', span=(108.2, 110.1), cam=((.50, .53, 1.10), (.56, .63, 1.30)), ease=1.15, par=((34, -34), (0, 0)), dolly=(0, 190), pivot=.62,
             focus=(.72, .72), blur=(0, 3.6), dead=.18, breath=[dict(x=915, y=1905, t0=108.75, dx=-150, dy=-20, size=95, amt=.42)],
             snow=(Snow(900, 3, -70, 230), (0, 0), (-90, -60), 1.0)),
 'S29': dict(key='S29', span=(109.9, 112.3), cam=((.47, .50, 1.27), (.51, .47, 1.12)), par=((-46, 46), (0, 0)), dolly=(150, 0), pivot=.40,
             focus=(.55, .55), blur=(2.6, 2.6), dead=.30, snow=(Snow(760, 8, -28, 120), (-60, 0), (60, 0), 1.0)),
 'S30': dict(key='S30', span=(111.5, 115.7), move=(112.7, 115.0), cam=((.47, .45, 1.10), (.55, .6875, 1.58)), creep=.03, par=((-26, 22), (0, 0)),
             dolly=(0, 150), dolly_on='move', pivot=.45, focus=(.36, .62), blur=(3.4, 3.4), dead=.16, lamps=[dict(x=1165, y=1770, cy=1775)]),
 'S31': dict(key='S31', span=(115.5, 121.1), move=(116.75, 118.5), cam=((.386, .602, 1.60), (.50, .455, 1.20)), creep=.07, par=((24, -26), (0, 0)),
             dolly=(40, 130), pivot=.55, focus=(.70, .56), focus_at=(117.0, 118.1), blur=(4.2, 4.2), flame=dict(x=265, y0=2090, y1=2352),
             lamps=[dict(x=265, y=2200, cy=2250, r=760, base=.74, gain=.36, flick=1.5, core=70, glow=(.05, .8), f=((.13, 4.4), (.07, 11)), seed=14)],
             breath=[dict(x=815, y=1262, t0=119.25, dur=1.7, dx=-120, dy=-34, size=78, amt=.30, seed=6)])}


@functools.lru_cache(None)
def doc():
    d = cv2.imread(f'{ROOT}/plates/A32.png').astype(np.float32); d = d + .9 * (d - cv2.GaussianBlur(d, (0, 0), 2.2)); m = d.mean(2, keepdims=True)
    return np.clip(d - np.clip(178 - m, 0, 90) * .55 + 12, 0, 255)


def a32(t):
    """down the page, then the light on «We continue to hold» and, with «τη Μπαστόν», on «Bastogne.»"""
    acc = 0; d = doc(); h, w = d.shape[:2]
    for q in (-.4, -.2, 0., .2, .4):                                             # motion blur
        tt = t + q / 30; u = soft((tt - 120.85) / 1.5); p = soft((tt - 123.08) / .34)
        cx, cy, z = lerp(604, 566, u), lerp(960, 1470, u), lerp(1.17, 1.21, u) * (1 + .012 * (tt - 121))
        k = w / W / z; mx = ((XS - W / 2) * k + cx).astype(np.float32); my = ((YS - H * .55) * k + cy).astype(np.float32)
        o = cv2.remap(d, mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        ins = (ss(mx, -3, 1) * ss(w - 14 - mx, -1, 3) * ss(my, -3, 1) * ss(h - my, -1, 3))[..., None]
        o = o * ins + R.fx10.table_bg(.42) * (1 - ins)
        hx, hy, sx = lerp(920, 178, p), lerp(1484, 1504, p), lerp(118, 52, p)
        hl = np.exp(-np.maximum(np.abs(mx - hx) - sx, 0) ** 2 / (2 * 24 ** 2) - np.maximum(np.abs(my - hy) - 7, 0) ** 2 / (2 * 13 ** 2))[..., None]
        pool = np.exp(-(((mx - cx) / 640) ** 2 + ((my - cy) / 620) ** 2))[..., None]
        acc = acc + o * lerp(.50 + .62 * pool, .34 + .20 * pool + .47 * hl, ease((tt - 121.95) / .45))
    return acc / 5 * (1 + .03 * vnoise(t, 21, 5))


@functools.lru_cache(None)
def m33():
    s = Scene('S33', IM('S33_after')); yy, xx = np.mgrid[0:s.h, 0:s.w]; r0 = s.dsharp.copy()
    r0[(cv2.dilate(s.dsharp, np.ones((9, 9))) > .15) & (yy < s.h * .27) & (xx < s.w * .72)] = 0; s.set_depth(r0)          # the plane is a layer: no depth of its own
    roof = cv2.GaussianBlur((cv2.dilate(r0, np.ones((5, 5))) > .055).astype(np.float32), (0, 0), 1.2)
    sm = region(s, [(255,470),(262,420),(235,380),(248,310),(330,280),(350,240),(450,240),(600,100),(600,330),(560,330),(430,330),(415,420),(415,470),(380,520),(300,520)], 26) * (1 - roof)
    ch = region(s, [(30,600),(45,470),(55,330),(125,340),(125,430),(85,520),(65,600)], 10) * (1 - roof)
    ex = region(s, [(110,592),(105,380),(195,330),(235,270),(330,225),(455,145),(600,115),(600,600)], 26)
    pm = cv2.GaussianBlur(cv2.erode(IM('S33_matte')[..., 0], np.ones((7, 7))), (0, 0), 1.0) / 255
    return s, roof, sm, ch, ex, pm, np.maximum(IM('S33_before'), INK * 1.6), fill_solid(s.img, roof)


SN33, SN34 = Snow(420, 5, -95, 260), Snow(160, 6, -50, 200)


def s33(t):
    s, roof, sm, ch, exp, pm, before, src = m33(); p = t - HIT; u = soft((t - 124.75) / 1.6); v = clamp01((t - 123.9) / 4.7)
    cam = mix((.42, .33, 1.46), (.47, .52, 1.13), u)
    if p > 0:                                                                    # the blast shakes the camera
        q = 13 * math.exp(-p / .30); cam = (cam[0] + q * vnoise(t, 31, 17) / s.w, cam[1] + q * vnoise(t, 32, 19) / s.h, cam[2] * (1 + .02 * p))
    mx, my = s.maps(cam, (lerp(-40, 44, v), lerp(26, -12, v), 60 * v), .30); chim = (ch, 6, -52, 1.9, 8, 41)
    o = b = flow_sample(before, mx, my, t, [chim]) * .80
    if p > 0:
        ex, ey = 663., 1530.; sx = 1 - .80 * math.exp(-p / .10) + .035 * p; sy = 1 - .80 * math.exp(-p / .17) + .035 * p      # it bursts from 20 % of its size
        ax = (ex + (mx - ex) / sx).astype(np.float32); ay = np.where(my < ey, ey + (my - ey) / sy, my).astype(np.float32)
        sky = flow_sample(s.img, ax, ay, t, [(sm, 8, -56, 1.9, 9, 43), chim], src)
        e1 = cv2.GaussianBlur(rm(exp, ax, ay) * (1 - rm(roof, ax, ay)) * ((ax > 4) & (ax < s.w - 4) & (ay > 4)), (0, 0), 3)[..., None]
        e1 = np.maximum(e1, rm(exp, ax, ay)[..., None] * float(ss(p, .25, .6)))
        sk = b * lerp(1.0, 1.25, clamp01(p / .5)) * (1 - e1) + sky * e1; rf = rm(roof, mx, my)[..., None]; L = light(mx, my, ex, ey, 620)
        o = (sk * (1 - rf) + rm(s.img, mx, my) * lerp(.86, 1.0, clamp01(p / .1)) * rf) * (1 + (1.1 * math.exp(-p / .16) + .16 * vnoise(t, 33, 9) * math.exp(-p / 1.2) + .10) * L)
        o = o + PAPER * L * .8 * math.exp(-p / .07) + PAPER * .16 * math.exp(-p / .06)
    d = t - 125.2; z = 1 + .022 * d; qx = ((mx - 44 * d - 560) / z + 560).astype(np.float32); qy = ((my + 8 * d - 440) / z + 440).astype(np.float32)
    a = cv2.remap(pm, qx, qy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)[..., None]
    o = o * (1 - a) + rm(IM('S33_plane'), qx, qy) * a * (.80 if p < 0 else lerp(.80, 1., clamp01(p / .5)) + .5 * math.exp(-p / .2))
    return SN33.apply(o, rm(s.dsharp, mx, my), t, (lerp(-40, 60, v), -200 * u))


@functools.lru_cache(None)
def m34():
    s = scene('S34'); yy, xx = np.mgrid[0:s.h, 0:s.w]
    dark = cv2.GaussianBlur(cv2.morphologyEx(s.img.mean(2), cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13))), (0, 0), 2) < 112      # beams, not the thin ink lines of the flames
    sol = (dark & (yy > 385 * 2.55)) | (s.dsharp > .215) | ((s.dsharp > .12) & (xx > 250 * 2.55)) | (region(s, [(203,468),(250,458),(292,474),(292,505),(255,508),(232,548),(203,545)], 1) > .5)
    sol = cv2.morphologyEx(sol.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)); keep = cv2.GaussianBlur(cv2.dilate(sol, np.ones((7, 7), np.uint8)).astype(np.float32), (0, 0), 2)
    fl = region(s, [(108,470),(104,350),(170,280),(240,235),(305,285),(300,380),(262,410),(262,480),(330,500),(330,560),(270,585),(230,640),(150,600),(135,520)], 12) * (1 - keep)
    sm = region(s, [(110,330),(175,170),(215,0),(600,0),(600,125),(500,215),(420,240),(350,315),(305,285),(240,235),(170,280)], 24) * (1 - keep)
    return s, [(sm, 14, -70, 1.6, 18, 61), (fl, 4, -190, .50, 17, 63)], fill_solid(s.img, sol, 12)


def s34(t):
    s, flows, src = m34(); v = clamp01((t - 128.4) / 2.9); c = mix((.47, .46, 1.12), (.44, .50, 1.27), v)
    cam = (c[0] + 5 * math.exp(-(t - 128.45) / .4) * vnoise(t, 51, 15) / s.w, c[1], c[2])
    mx, my = s.maps(cam, (lerp(-40, 40, v), 0, lerp(20, 170, v)), .34); dm = rm(s.dsharp, mx, my)
    o = rack(flow_sample(s.img, mx, my, t, flows, src), dm, .28, 5.0, .22)
    f = .15 * vnoise(t, 52, 6) + .08 * vnoise(t, 53, 14); o = o * (.88 + (.16 + 1.2 * f) * light(mx, my, 600, 1300, 620))
    (x, y, z), (x2, y2, _) = s.screen(cam, 560, 1250), s.screen(cam, 640, 1560)
    o = Embers([(x / z, y / z, 330), (x2 / z, y2 / z, 260), (x / z, y / z - 250, 260)], 120).apply(o, t, z)
    return SN34.apply(o, dm, t, (40 * v, 0), .55) + PAPER * .5 * math.exp(-(t - 128.45) / .06) * (t >= 128.45)


C35 = R.SH['C35']
def c35(t): return R.SPECIAL['C35'](C35, t, int(t * 30))
sh = lambda k, t: play(SPEC[k], t)


def comp(t):
    if t < 109.95: return sh('S28', t)                                           # hard cuts on the words
    if t < 111.62: return sh('S29', t)
    if t < 112.32: return ink_reveal(sh('S29', t), sh('S30', t), (t - 111.62) / .70)      # Christmas Eve: a new act
    if t < 115.62: return sh('S30', t)
    if t < 120.98: return sh('S31', t)                                           # match cut: his sheet -> the soldier's sheet
    if t < 124.02: return a32(t)                                                 # what he reads
    if t < 128.45: return s33(t)
    if t < 130.30: return s34(t)
    if t < 131.15: return crossfade(s34(t), c35(t), soft((t - 130.30) / .85))    # the one dissolve: the fire becomes Renée
    return c35(t)


def frame(t, fi):
    o = comp(t)
    if 111.7 < t < 114.5: o = R.card(o, {'k': 'S30', 't0': 111.75, 't1': 114.45}, t, *R.CARDS['S30'][:3], .35, -.05)
    if t > 132: o = R.card(o, C35, t, *R.CARDS['C35'])
    o = R.FILM.apply(o * ease((B - t) / .5), fi, t, strength=.9)
    return np.clip(R.subtitles(o, t) if t < B - .2 else o, 0, 255).astype(np.uint8)


if __name__ == '__main__':
    if sys.argv[1] == 'stills':
        os.makedirs(f'{ROOT}/test', exist_ok=True)
        for a in sys.argv[2:]: cv2.imwrite(f'{ROOT}/test/pilot_{a}.png', frame(float(a), int(round(float(a) * 30)))); print(a, flush=True)
    else:
        with Writer(sys.argv[4]) as w:
            for i in range(int(sys.argv[2]), int(sys.argv[3])): w.write(frame(A + i / 30, int(round(A * 30)) + i))
