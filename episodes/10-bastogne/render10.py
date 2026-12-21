"""Episode 10 renderer: «NUTS!» (Bastogne, 22/12/1944). From render09.py; data-driven: timeline.json + MOVES below.
   python3 render10.py stills t1 t2 ...      -> test/still_<t>.jpg
   python3 render10.py video f0 f1 out.mp4    -> frames [f0,f1)
   python3 render10.py sfx                    -> audio/sfx_times.json (rewind span, typewriter key strikes)
   python3 render10.py borderchk               -> margin check of every plate move
Plates: $MT_ROOT/plates/<k>.png (prep10.py); S11 -> S11r (the red cross, fx10.plate_red).
Code shots: A03/A32/A38/A46 archive (fx10), C04/C26/C35/C41 Wan clips at their own speed (no slow motion), C44 the last
frame of clip 1 frozen, G06/G09 maps (maps10), G19 «Nuts!» card, G23 the reply typed in time with the voice.
REW: the fast rewind 04 -> 01 in the pause after «…ναι ή όχι.» (hard cuts, motion blur, film slip)."""
import sys, os, json, subprocess, functools, math
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'engine'))
sys.path.insert(0, HERE)
from eng import *
import maps10, fx10

TL = json.load(open(f'{ROOT}/timeline.json'))
T, SHOTS, SUBS, WORDS = TL['T'], TL['shots'], TL['subs'], TL['words']
XF = 0.6                       # crossfade between shots (s)
FADE_OUT = 2.6                 # the last image fades out slowly (as in ep08/09)
FILM = Film(seed=10)
WHITE = (236, 242, 246)
PLATE_OF = {'S11': 'S11r'}
PAPER_OF = {'S11r': 'S11'}

# camera: (cx, cy, zoom) in plate fractions, start -> end; par = (px, py, pz) at the end (no depth maps: margins only)
D = dict(par=(6, 0, 60), flick=0.0, light=1.0)
PUSH, PULL = ((0.50, 0.50, 1.05), (0.50, 0.46, 1.22)), ((0.50, 0.50, 1.25), (0.50, 0.50, 1.05))
STATIC, PAN = ((0.50, 0.50, 1.06), (0.50, 0.50, 1.12)), ((0.42, 0.50, 1.20), (0.58, 0.50, 1.20))
MOVES = {                                                       # storyboard v1, column «Κάμερα»
    'S01': dict(c=PULL, par=(0, 0, -40)),                       # slow pull-back: the field, Germans at the wood
    'S02': dict(c=STATIC),                                      # the white flag far away
    'S05': dict(c=PUSH),                                        # slow push: the Ardennes forest
    'S07': dict(c=PAN, par=(12, 0, 30)),                        # slow pan: the trucks
    'S08': dict(c=STATIC),                                      # boots in the snow
    'S10': dict(c=((0.50, 0.50, 1.30), (0.50, 0.50, 1.05)), par=(0, 0, -50)),    # pull-back: the many Germans
    'S11': dict(c=PUSH),                                        # push: the medicine box, red cross
    'S12': dict(c=PUSH, flick=0.3),                             # slow push: McAuliffe at the map, lamp
    'S13': dict(c=PAN, par=(12, 0, 30)),                        # slow pan: Normandy night
    'S14': dict(c=PUSH),                                        # slow push: the four Germans
    'S15': dict(c=STATIC),                                      # the ultimatum in the gloved hand
    'S16': dict(c=((0.50, 0.50, 1.05), (0.50, 0.47, 1.20))),    # push: the foxhole
    'S17': dict(c=PULL, par=(0, 0, -40)),                       # slow pull-back: the guns
    'S18': dict(c=((0.50, 0.45, 1.05), (0.50, 0.40, 1.32))),    # quick push: «Aw, nuts!»
    'S20': dict(c=PAN, par=(12, 0, 30), flick=0.3),             # slow pan: the staff, lamp
    'S21': dict(c=PUSH),                                        # push: the officer leans in
    'S22': dict(c=PUSH),                                        # slow push: the typewriter
    'S24': dict(c=PUSH),                                        # push: the paper handed over
    'S25': dict(c=STATIC),                                      # Harper
    'S27': dict(c=((0.50, 0.45, 1.05), (0.50, 0.40, 1.30))),    # quick push: Harper speaks
    'S28': dict(c=STATIC),                                      # the grey sky
    'S29': dict(c=PULL, par=(0, 0, -40)),                       # slow pull-back: the silent guns
    'S30': dict(c=PUSH, flick=0.3),                             # slow push: McAuliffe writes, lamp
    'S31': dict(c=STATIC),                                      # the soldier reads by torchlight
    'S33': dict(c=PAN, par=(12, 0, 30)),                        # slow pan: night sky, flares
    'S34': dict(c=STATIC),                                      # the burning building
    'S36': dict(c=((0.50, 0.45, 1.05), (0.50, 0.42, 1.14))),    # very slow push: Renée
    'S37': dict(c=STATIC),                                      # the house, lit window
    'S39': dict(c=PAN, par=(12, 0, 30)),                        # slow pan: white tanks at dawn
    'S40': dict(c=((0.50, 0.50, 1.30), (0.50, 0.50, 1.05)), par=(0, 0, -50)),    # pull-back: burning tanks
    'S42': dict(c=PUSH),                                        # slow push: McAuliffe among his men
    'S43': dict(c=STATIC),                                      # the men by their foxholes
    'S45': dict(c=PULL, par=(0, 0, -40)),                       # slow pull-back: the town at dawn
}
# text cards: shot -> (lines, size, y, t_in, t_out); t_in/t_out in s from the shot start (t_out < 0: from its end);
# a string t_in = the first word of that shot that starts with it
CARDS = {
    'S01': (['Μπαστόν, Βέλγιο'], 64, 0.14, 0.6, -0.3),
    'A03': (['Άντονι Μακόλιφ', 'Μπαστόν, Ιανουάριος 1945'], 50, 0.085, 0.5, -0.3),
    'S05': (['19 Δεκεμβρίου 1944'], 64, 0.14, 0.4, -0.3),
    'S13': (['Νορμανδία, Ιούνιος 1944'], 60, 0.14, 0.6, -0.3),
    'S14': (['22 Δεκεμβρίου 1944'], 64, 0.14, 0.4, -0.3),
    'S16': (['2 ώρες'], 76, 0.14, 'δύο', -0.3),
    'S25': (['Συνταγματάρχης Τζόζεφ Χάρπερ'], 54, 0.14, 0.3, -0.2),
    'S27': (['“Go to hell”'], 72, 0.14, 'διάολο', -0.2),
    'S30': (['24 Δεκεμβρίου 1944'], 64, 0.14, 0.4, -0.3),
    'C35': (['Ρενέ Λεμέρ'], 66, 0.14, 'Ρενέ', -0.2),
    'A38': (['Ρενέ Λεμέρ, 1914–1944'], 54, 0.085, 0.5, -0.3),
    'S39': (['25 Δεκεμβρίου 1944'], 64, 0.14, 0.4, -0.3),
    'C41': (['26 Δεκεμβρίου 1944'], 64, 0.14, 0.4, -0.3),
    'A46': (['Εθνικά Αρχεία των ΗΠΑ'], 48, 0.085, 1.0, -0.1),
}


def word_t(key, prefix, end=False, nth=0):
    """video time of the nth word of shot `key` that starts with `prefix`."""
    ws = [w for w in WORDS if w['k'] == key and w['w'].lstrip('«“').startswith(prefix)]
    return ws[nth]['t1' if end else 't0']


SH = {s['k']: s for s in SHOTS}

# ---------------------------------------------------------------- plates
@functools.lru_cache(None)
def plate(k):
    return Plate(PLATE_OF.get(k, k))


@functools.lru_cache(None)
def content_box(key):
    """the drawing inside its blank paper margin: rows/cols from each edge that are >90% blank paper, +14 px."""
    pm = cv2.imread(f'{ROOT}/plates/{PAPER_OF.get(key, key)}_paper.png', 0) > 127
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


def plate_frame(s, t, fi):
    k = s['k']
    mv = {**D, **MOVES.get(k, {})}
    (a0, b0, z0), (a1, b1, z1) = mv.get('c', PUSH)
    u = shot_u(s, t)
    P = plate(k)
    px, py, pz = mv['par']
    a0, b0, z0 = keep_inside(P, a0 * P.pw, b0 * P.ph, z0, 0, 0, 0)
    a1, b1, z1 = keep_inside(P, a1 * P.pw, b1 * P.ph, z1, px, py, pz)
    cx, cy, z = lerp(a0, a1, u), lerp(b0, b1, u), lerp(z0, z1, u)
    cx, cy, z = keep_inside(P, cx, cy, z, px * u, py * u, pz * u)       # safety net only
    img = P.render(t, fi, (cx, cy, z, 0.0), par=(px * u, py * u, pz * u), focus=0.55, boil=0.0)
    if mv['light'] != 1.0:
        img = img * lerp(1.0, mv['light'], u)
    if mv['flick']:
        img = img * (1 + 0.035 * mv['flick'] * (np.sin(t * 9.1) + 0.6 * np.sin(t * 15.7 + 1)))
    return img


def zoom_img(img, z, fx=0.5, fy=0.5):
    if z <= 1.0001: return img
    M = np.float32([[z, 0, W * fx * (1 - z)], [0, z, H * fy * (1 - z)]])
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


# ---------------------------------------------------------------- clips: their own speed, never slowed
def clip_len(key):
    c = fx10.clip(key); return (c.n - 1) / c.fps


def c_play(key, offset=0.0):
    """clip from `offset` s at the moment the shot starts to show (t0 - XF/2); the last frame holds if the shot is longer."""
    return lambda s, t, fi: fx10.clip(key).frame(offset + t - (s['t0'] - XF / 2))


def c26(s, t, fi):        # clip 1 again: ends on its last frame as the shot ends
    span = s['t1'] - s['t0'] + XF
    return fx10.clip('C04').frame(max(0.0, clip_len('C04') - span) + t - (s['t0'] - XF / 2))


def c44(s, t, fi):        # the last frame of clip 1, frozen, very slow push
    return zoom_img(fx10.clip('C04').frame(clip_len('C04')), lerp(1.0, 1.07, shot_u(s, t)), 0.5, 0.45)


# ---------------------------------------------------------------- G06: arrows on «Στον δρόμο τους», label on «Μπαστόν», the seven roads after it, the last one on «δρόμων»
@functools.lru_cache(None)
def g06_params():
    s = SH['G06']; uu = lambda t: shot_u(s, t)
    thr0 = uu(word_t('G06', 'Στον'))
    lab0 = uu(word_t('G06', 'Μπαστόν') - 0.15)
    a0 = uu(word_t('G06', 'μια')); a1 = uu(word_t('G06', 'δρόμων', end=True))
    dur = 0.10
    return dict(t0=a0, step=(a1 - dur - a0) / 6, dur=dur, thr0=thr0, lab0=lab0)


def g06(s, t, fi): return maps10.g06(shot_u(s, t), **g06_params())
def g09(s, t, fi): return maps10.g09(shot_u(s, t))
def g19(s, t, fi): return fx10.g19(shot_u(s, t))


# ---------------------------------------------------------------- G23: the reply typed with the voice
# the date is already on the sheet; «To the German Commander:» with «Προς τον Γερμανό διοικητή.»,
# «N U T S !» with «Nuts!», the signature with «Ο Αμερικανός διοικητής.»
@functools.lru_cache(None)
def g23_keys():
    L = [len(t) for t, _ in fx10.REPLY]               # 16, 0, 24, 0, 9, 0, 22
    c1 = L[0]; c2 = c1 + L[2]; c3 = c2 + L[4]; c4 = c3 + L[6]
    return [(word_t('G23', 'Προς'), c1), (word_t('G23', 'διοικητή', end=True), c2),
            (word_t('G23', 'Nuts'), c2), (word_t('G23', 'Nuts', end=True) + 0.10, c3),
            (word_t('G23', 'Ο'), c3), (word_t('G23', 'διοικητής', end=True), c4)]


def g23_n(t):
    ks = g23_keys()
    return int(np.interp(t, [a for a, _ in ks], [b for _, b in ks]))


def g23(s, t, fi): return fx10.g23(shot_u(s, t), n=g23_n(t))


def type_times():
    """the moment each non-space character of the reply is struck (for the typewriter sound)."""
    text = ''.join(t for t, _ in fx10.REPLY)
    ks = g23_keys(); out = []
    for k, ch in enumerate(text):
        if k < ks[0][1] or ch == ' ': continue
        out.append(round(float(np.interp(k + 1, [b for _, b in ks], [a for a, _ in ks])), 3))
    return sorted(set(out))


SPECIAL = {
    'A03': lambda s, t, fi: fx10.a03(shot_u(s, t)), 'A32': lambda s, t, fi: fx10.a32(shot_u(s, t)),
    'A38': lambda s, t, fi: fx10.a38(shot_u(s, t)), 'A46': lambda s, t, fi: fx10.a46(shot_u(s, t)),
    'C04': c_play('C04'), 'C26': c26, 'C35': c_play('C35'), 'C41': c_play('C41'), 'C44': c44,
    'G06': g06, 'G09': g09, 'G19': g19, 'G23': g23,
}


def shot_frame(s, t, fi):
    k = s['k']
    img = SPECIAL[k](s, t, fi) if k in SPECIAL else plate_frame(s, t, fi)
    if k in CARDS:
        img = card(img, s, t, *CARDS[k])
    return img


def card(img, s, t, lines, size, y, ti, to):
    if isinstance(ti, str): ti = word_t(s['k'], ti) - s['t0']
    t_out = s['t1'] + to if to < 0 else s['t0'] + to
    a = clamp01((t - s['t0'] - ti) / 0.6) * clamp01((t_out - t) / 0.6)
    if a <= 0: return img
    al = text_layer(lines, 'serif', size, 560, 1.25)
    cy = int(H * y) + (al.shape[0] // 2 - 40 if len(lines) > 1 else 0)
    img = band(img, cy - al.shape[0] // 2 - 6, cy + al.shape[0] // 2 + 6, 0.45 * a, 90)
    return paste_alpha(img, al, W / 2, cy, WHITE, a, shadow=1.0, rough=True)


# ---------------------------------------------------------------- subtitles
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
    """per line: text (in, out) and the dark band's runs. A line fades in over [t0-0.05, t0+0.05] and out over 0.1 s; when the
    next one follows at once it is gone before the next starts to show (user 21/12: never two lines on top of each other).
    The band behind them stays steady through such a change instead of blinking."""
    txt, bands = [], []
    for i, s in enumerate(SUBS):
        a, b = s['t0'] - 0.05, s['t1'] + 0.1
        if i + 1 < len(SUBS): b = min(b, SUBS[i + 1]['t0'] - 0.05)
        txt.append((a, b, s['text']))
        if bands and a - bands[-1][1] < 0.25: bands[-1][1] = b
        else: bands.append([a, b])
    return txt, bands


def subtitles(img, t):
    txt, bands = sub_windows()
    env = lambda a, b: clamp01((t - a) / 0.1) * clamp01((b - t) / 0.1)
    for a, b in bands:
        if a <= t <= b: img = band(img, SUBY - 48, SUBY + 48, 0.62 * env(a, b), 70)
    for a, b, text in txt:
        if a <= t <= b: img = paste_alpha(img, sub_alpha(text), W / 2, SUBY, WHITE, env(a, b), shadow=1.0, rough=False)
    return img


# ---------------------------------------------------------------- compose
def span(s):
    lo = s['t0'] - (0 if s.get('hard') or s.get('hard_in') else XF / 2)
    hi = s['t1'] + (0 if s.get('hard') or s.get('hard_out') else XF / 2)
    return lo, hi


def compose(t, fi):
    cur = [s for s in SHOTS if span(s)[0] <= t < span(s)[1]]
    if not cur:
        cur = [SHOTS[-1]]
    if cur[0]['k'] == 'REW':
        return rewind(cur[0], t, fi)
    if len(cur) == 1:
        return shot_frame(cur[0], t, fi)
    a, b = cur[0], cur[1]
    u = ease(clamp01((t - (b['t0'] - XF / 2)) / XF))
    return crossfade(shot_frame(a, t, fi), shot_frame(b, t, fi), u)


def rewind(s, t, fi):
    """the opening runs backwards, fast (eased: speeds up, then settles on the first frame), with motion blur."""
    r0, r1 = s['t0'], s['t1']
    tau = lambda tt: r0 * (1 - ease(clamp01((tt - r0) / (r1 - r0))))
    taus = [tau(t + d / FPS) for d in (-0.33, 0.0, 0.33)]
    img = sum(compose(min(max(x, 0.0), r0 - 0.01), fi) for x in taus) / 3.0
    p = clamp01((t - r0) / (r1 - r0)); sp = math.sin(math.pi * p)          # 0 at both ends, 1 in the middle
    rng = np.random.default_rng(fi)
    dy = int(round(sp * rng.normal(0, 10)))                                # the film slips in the gate
    if dy: img = np.roll(img, dy, axis=0)
    return img * (1 + sp * 0.08 * rng.normal())


def frame(t, fi):
    img = compose(t, fi)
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
    elif mode == 'sfx':
        rw = SH['REW']
        out = {'rewind': [rw['t0'], rw['t1']], 'type': type_times(), 'g23': [SH['G23']['t0'], SH['G23']['t1']]}
        json.dump(out, open(f'{ROOT}/audio/sfx_times.json', 'w'), indent=1)
        print(json.dumps({**out, 'type': [len(out['type']), out['type'][:3], out['type'][-3:]]}))
    elif mode == 'borderchk':
        os.environ['BORDERCHK'] = '1'
        for s in SHOTS:
            if s['k'] in SPECIAL or s['k'] == 'REW': continue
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
