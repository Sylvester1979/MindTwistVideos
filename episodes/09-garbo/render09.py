"""Episode 9 renderer: «Γκάρμπο» (Juan Pujol). Copy of render08.py; data-driven: timeline.json + MOVES below.
   python3 render09.py stills t1 t2 ...      -> test/still_<t>.jpg
   python3 render09.py video f0 f1 out.mp4    -> frames [f0,f1)
   python3 render09.py borderchk               -> margin check of every plate move
Plates: $MT_ROOT/plates/<k>.png (prep09.py). Reused plates (storyboard): S16 = S15, S28a = S23, S29b = S18, S30 = S01, S41 = S02.
Drawn here: G08/G09/G19/G28b maps (maps09.py; the one red of the episode = the pin at Calais), S16 the silhouettes
fade card by card (S15 -> S15e, labels S15_lab), S41 the lamp dims. No end card: the video ends on S41."""
import sys, os, json, subprocess, functools, math
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'engine'))
sys.path.insert(0, HERE)
from eng import *
from eng import _ink_noise, FONT
FONT['mono'] = '/usr/share/fonts/truetype/freefont/FreeMono.ttf'
import maps09

TL = json.load(open(f'{ROOT}/timeline.json'))
T, SHOTS, SUBS = TL['T'], TL['shots'], TL['subs']
XF = 0.6                       # crossfade between shots (s)
FADE_OUT = 2.6                 # the last image fades out slowly (as in ep08; option A, user 15/12)
FILM, MOTES = Film(seed=9), Motes(n=50, seed=6)
INKC = np.array([40, 44, 50], np.float32)
WHITE = (236, 242, 246)
PLATE_OF = {'S16': 'S15', 'S28a': 'S23', 'S29b': 'S18', 'S30': 'S01', 'S41': 'S02'}

# camera: (cx, cy, zoom) in plate fractions, start -> end; par = (px, py, pz) at the end; light = brightness at the end
# rot = (deg at start, deg at end); shake = hand-held shake
D = dict(par=(6, 0, 60), motes=0.0, flick=0.0, light=1.0, rot=(0.0, 0.0), shake=0.0)
MOVES = {
    'S01': dict(c=((0.50, 0.45, 1.05), (0.50, 0.42, 1.22))),                         # slow push: the Iron Cross
    'S02': dict(c=((0.50, 0.50, 1.25), (0.50, 0.50, 1.05)), par=(0, 0, -40)),        # pull-back: the two medals
    'S03': dict(c=((0.50, 0.45, 1.05), (0.50, 0.40, 1.25))),                         # push: Pujol ~30
    'S04': dict(c=((0.42, 0.50, 1.20), (0.58, 0.50, 1.20)), par=(12, 0, 30)),        # pan: Madrid, the gate
    'S05': dict(c=((0.50, 0.45, 1.05), (0.50, 0.38, 1.25))),                         # push
    'S06': dict(c=((0.50, 0.50, 1.06), (0.50, 0.50, 1.12))),                         # static
    'S07': dict(c=((0.50, 0.45, 1.05), (0.55, 0.40, 1.25))),                         # push
    'S10': dict(c=((0.50, 0.55, 1.05), (0.55, 0.58, 1.25)), motes=0.3),              # push: guidebook, pen
    'S11': dict(c=((0.50, 0.50, 1.05), (0.50, 0.45, 1.18)), motes=0.5, flick=0.5),   # slow push: cinema
    'S12': dict(c=((0.50, 0.45, 1.06), (0.50, 0.45, 1.12)), flick=0.3),              # static: the letter
    'S13': dict(c=((0.42, 0.50, 1.20), (0.58, 0.50, 1.20)), par=(12, 0, 30)),        # pan: London
    'S14': dict(c=((0.50, 0.45, 1.05), (0.45, 0.40, 1.25))),                         # push: the mirror
    'S15': dict(c=((0.45, 0.45, 1.15), (0.55, 0.45, 1.15)), par=(0, 0, 0)),          # slow pan: the 27 agents
    'S16': dict(c=((0.55, 0.45, 1.15), (0.55, 0.45, 1.17)), par=(0, 0, 0)),          # static: they vanish
    'S17': dict(c=((0.50, 0.50, 1.05), (0.50, 0.50, 1.25))),                         # push: the money
    'S18': dict(c=((0.42, 0.50, 1.20), (0.58, 0.50, 1.20)), par=(12, 0, 30)),        # slow pan: the bunker
    'S20': dict(c=((0.50, 0.50, 1.30), (0.50, 0.50, 1.05)), par=(0, 0, -50)),        # pull-back: the army
    'S21': dict(c=((0.50, 0.45, 1.06), (0.50, 0.45, 1.12))),                         # static: the inflatable tank
    'S22': dict(c=((0.42, 0.50, 1.20), (0.58, 0.50, 1.20)), par=(12, 0, 30)),        # slow pan: the fleet
    'S23': dict(c=((0.50, 0.50, 1.05), (0.55, 0.50, 1.25))),                         # push: the radio (motif)
    'S24': dict(c=((0.50, 0.50, 1.06), (0.50, 0.50, 1.12))),                         # static: the Morse key
    'S25': dict(c=((0.50, 0.50, 1.05), (0.50, 0.48, 1.20)), flick=0.3),              # slow push: the empty chair
    'S26': dict(c=((0.50, 0.50, 1.30), (0.50, 0.50, 1.05)), par=(0, 0, -50)),        # pull-back: Normandy, dawn
    'S27': dict(c=((0.50, 0.45, 1.06), (0.50, 0.45, 1.12))),                         # static
    'S28a': dict(c=((0.70, 0.70, 1.60), (0.72, 0.72, 1.75))),                        # the radio again, tighter
    'S29a': dict(c=((0.42, 0.50, 1.20), (0.58, 0.50, 1.20)), par=(12, 0, 30)),       # slow pan: the cliffs
    'S29b': dict(c=((0.45, 0.48, 1.50), (0.45, 0.48, 1.30)), par=(0, 0, -30)),       # slow pull-back: the empty sea
    'S30': dict(c=((0.50, 0.45, 1.30), (0.50, 0.45, 1.55))),                         # the Cross again, tighter
    'S31': dict(c=((0.50, 0.50, 1.05), (0.50, 0.45, 1.20)), motes=0.3),              # slow push: the dinner
    'S32': dict(c=((0.50, 0.50, 1.06), (0.50, 0.50, 1.12))),                         # static: the night street
    'S33': dict(c=((0.50, 0.50, 1.05), (0.50, 0.48, 1.22))),                         # slow push: the empty chair
    'S34': dict(c=((0.50, 0.50, 1.06), (0.50, 0.50, 1.12))),                         # static: the family
    'S35': dict(c=((0.42, 0.50, 1.20), (0.58, 0.50, 1.20)), par=(12, 0, 30)),        # pan: the bookshop
    'S36': dict(c=((0.50, 0.45, 1.05), (0.50, 0.40, 1.25))),                         # push: the phone
    'S37': dict(c=((0.50, 0.50, 1.25), (0.50, 0.50, 1.05)), par=(0, 0, -40)),        # slow pull-back: the beach
    'S38': dict(c=((0.50, 0.55, 1.05), (0.50, 0.58, 1.18))),                         # very slow push: the graves
    'S39': dict(c=((0.50, 0.50, 1.06), (0.50, 0.50, 1.12))),                         # static: the reunion
    'S40': dict(c=((0.50, 0.50, 1.25), (0.50, 0.50, 1.05)), par=(0, 0, -40)),        # slow pull-back: the shop closed
    'S41': dict(c=((0.50, 0.48, 1.22), (0.50, 0.48, 1.06)), par=(0, 0, -30), light=0.6),   # the two medals, the lamp dims
}
# text cards: shot -> (lines, size, y, t_in, t_out) times relative to shot start (t_out < 0: from shot end)
# the maps draw their own cards (G09 «Λισαβόνα», G19 «Πα ντε Καλέ»)
CARDS = {
    'S04': (['Μαδρίτη, 1941'], 64, 0.14, 0.4, -0.3),
    'S05': (['Χουάν Πουχόλ'], 68, 0.14, 0.6, -0.3),
    'S13': (['Λονδίνο, 1942'], 64, 0.14, 0.4, -0.3),
    'S14': (['Κωδικό όνομα: ΓΚΑΡΜΠΟ'], 60, 0.14, 1.2, -0.2),
    'S18': (['1944'], 76, 0.14, 0.3, -0.3),
    'S22': (['5 Ιουνίου 1944'], 64, 0.14, 0.3, -0.3),
    'S24': (['03:00'], 76, 0.14, 0.5, -0.3),
    'S26': (['08:00'], 76, 0.14, 0.4, -0.3),
    'S28a': (['9 Ιουνίου 1944'], 64, 0.14, 0.2, -0.2),
    'S30': (['29 Ιουλίου 1944'], 64, 0.14, 0.4, -0.3),
    'S31': (['Δεκέμβριος 1944'], 64, 0.14, 0.4, -0.3),
    'S33': (['1949'], 76, 0.14, 0.4, -0.3),
    'S35': (['Βενεζουέλα'], 68, 0.14, 0.4, -0.3),
    'S36': (['Καράκας, 1984'], 64, 0.14, 0.4, -0.3),
    'S37': (['Νορμανδία, Ιούνιος 1984'], 60, 0.14, 0.4, -0.3),
    'S40': (['Καράκας, 1988'], 64, 0.14, 0.4, -0.3),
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
        if k == 'S16':
            P.img = s16_plate(s, t)
        img = P.render(t, fi, (cx, cy, z, rot), par=(px * u, py * u, pz * u), focus=0.55, boil=0.0)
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


# ---------------------------------------------------------------- maps (maps09.py)
def _map(fn):
    return lambda s, t, fi: fn(shot_u(s, t))


SPECIAL = {'G08': _map(maps09.g08), 'G09': _map(maps09.g09), 'G19': _map(maps09.g19), 'G28b': _map(maps09.g28b)}


# ---------------------------------------------------------------- S16: «Κανείς τους δεν υπάρχει»
S16_START, S16_SPAN, S16_FADE = 0.15, 1.25, 0.35     # s after the shot start; the cards go one after another


@functools.lru_cache(None)
def s16_data():
    a, b = Plate('S15').img, Plate('S15e').img
    lab = cv2.imread(f'{ROOT}/plates/S15_lab.png', 0)
    n = int(lab.max())
    order = np.random.default_rng(16).permutation(n)       # not in reading order: here and there, like lights going out
    return a, b, lab, n, order


def s16_plate(s, t):
    a, b, lab, n, order = s16_data()
    lut = np.zeros(256, np.float32)
    for j, c in enumerate(order):
        lut[c + 1] = ease(clamp01((t - s['t0'] - S16_START - j * S16_SPAN / max(n - 1, 1)) / S16_FADE))
    if lut.max() <= 0: return a
    al = cv2.GaussianBlur(lut[lab], (0, 0), 3.0)[..., None]
    return a * (1 - al) + b * al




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
