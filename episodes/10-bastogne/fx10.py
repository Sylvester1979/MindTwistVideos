"""Episode 10 code-made shots and effects (used by render10.py; `python3 fx10.py` writes test stills).
- clips C04/C35/C41 (Wan 3.0, 720p): mono tone like the plates, upscale = Lanczos + light unsharp (option 2, user 20/12)
- red: the one colour of the episode, the red cross (S11 lid, C35 medic's armband): flood fill inside the drawn outline
- archive: real photos as prints on the table (A03 McAuliffe, A38 Renée), documents (A32 Wheeler copy, A46 NARA)
- G19 card «Nuts!», G23 the reply typed letter by letter (the text as McAuliffe's Christmas message quotes it, NARA)"""
import sys, os, functools, math
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'engine'))
sys.path.insert(0, HERE)
from eng import *
from eng import _ink_noise
from prep10 import tone_mono

WHITE = (236, 242, 246)
RED_X = np.array([44, 40, 170], np.float32)       # BGR: the red of the cross


# ---------------------------------------------------------------- clips
CLIPS = {'C04': 'clip1_s04_wan3_720p.mp4', 'C35': 'clip2_s35_renee.mp4', 'C41': 'clip3_s41_sherman.mp4'}


class Clip:
    def __init__(self, key):
        self.key = key
        self.cap = cv2.VideoCapture(f'{ROOT}/clips/{CLIPS[key]}')
        self.n = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT)); self.fps = self.cap.get(cv2.CAP_PROP_FPS)
        self.pos = -1; self.last = None; self.seed = None

    def raw(self, i):
        i = int(min(max(i, 0), self.n - 1))
        if i != self.pos + 1:
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, i)
        if i == self.pos and self.last is not None:
            return self.last
        ok, fr = self.cap.read()
        if not ok:
            return self.last
        self.pos, self.last = i, fr
        return fr

    def frame(self, t_clip):
        """t_clip in seconds from the clip start (clamped: the last frame holds)."""
        fr = self.raw(round(t_clip * self.fps))
        out = tone_mono(fr)
        out = cv2.resize(out, (W, H), interpolation=cv2.INTER_LANCZOS4).astype(np.float32)
        out = out + 0.6 * (out - cv2.GaussianBlur(out, (0, 0), 1.0))       # option 2: light unsharp
        if self.key == 'C35':
            out = red_cross(out, fr, seed_xy=(675, 575), scale=W / fr.shape[1], track=self)
        return np.clip(out, 0, 255)


@functools.lru_cache(None)
def clip(key):
    return Clip(key)


# ---------------------------------------------------------------- red cross
def cross_mask(gray, seed, win=60, thr=None):
    """the white inside of the drawn cross that contains `seed` (a flood fill bounded by the ink outline)."""
    x, y = seed; h, w = gray.shape
    x0, y0, x1, y1 = max(0, x - win), max(0, y - win), min(w, x + win), min(h, y + win)
    g = gray[y0:y1, x0:x1]
    thr = thr or 0.5 * (float(np.percentile(g, 10)) + float(np.percentile(g, 90)))
    lite = (g > thr).astype(np.uint8)
    n, lab = cv2.connectedComponents(lite, connectivity=4)
    sl = lab[y - y0, x - x0]
    m = np.zeros((h, w), np.float32)
    if sl == 0:
        return m, None
    comp = (lab == sl)
    if comp.mean() > 0.45:            # leaked out of the outline: no cross this frame
        return m, None
    m[y0:y1, x0:x1] = comp
    ys, xs = np.nonzero(comp)
    return m, (int(xs.mean()) + x0, int(ys.mean()) + y0)


def red_cross(out, src, seed_xy, scale, track=None):
    """colour the inside of the cross red, keeping the paper's shading. src = the frame in its own pixels."""
    g = cv2.cvtColor(src, cv2.COLOR_BGR2GRAY)
    seed = track.seed if (track is not None and track.seed) else seed_xy
    m, c = cross_mask(g, seed, win=40 if track is not None else 160)
    if c is None and track is not None:                        # lost: try the original seed
        m, c = cross_mask(g, seed_xy, win=40)
    if c is None:
        return out
    if track is not None:
        track.seed = c
    m = cv2.dilate(m, np.ones((3, 3), np.uint8))
    m = cv2.resize(m, (out.shape[1], out.shape[0]), interpolation=cv2.INTER_LINEAR) if m.shape[:2] != out.shape[:2] else m
    m = cv2.GaussianBlur(m, (0, 0), 1.2 * max(1.0, scale))[..., None]
    lum = out.mean(2, keepdims=True) / max(1.0, float(PAPER.mean()))
    return out * (1 - m * 0.85) + RED_X * np.clip(lum, 0.4, 1.15) * m * 0.85


@functools.lru_cache(None)
def plate_red(key, seed_xy):
    """a plate with its cross already red (static shots)."""
    img = cv2.imread(f'{ROOT}/plates/{key}.png')
    out = red_cross(img.astype(np.float32), img, seed_xy, 1.0)
    cv2.imwrite(f'{ROOT}/plates/{key}r.png', np.clip(out, 0, 255).astype(np.uint8))
    return f'{key}r'


# ---------------------------------------------------------------- paper, prints, documents
@functools.lru_cache(None)
def table_bg(dark=0.55, seed=61):
    return PAPER * 1.02 * paper_tex() * (0.92 + 0.08 * fbm(H, W, 220, seed, 3))[..., None] * dark


@functools.lru_cache(None)
def archive(key):
    return cv2.imread(f'{ROOT}/plates/{key}.png').astype(np.float32)


def print_photo(key, u, rot0, rot1, h_frac=0.62, z0=1.0, z1=1.08, cy=0.47):
    """a real photograph as a print on the table: white border, shadow, a slow push."""
    ph = archive(key)
    b = int(ph.shape[1] * 0.045)
    pr = cv2.copyMakeBorder(ph, b, b, b, b, cv2.BORDER_CONSTANT, value=(228, 234, 238))
    z = lerp(z0, z1, ease(u)); rot = lerp(rot0, rot1, u)
    s = H * h_frac * z / pr.shape[0]
    M = cv2.getRotationMatrix2D((pr.shape[1] / 2, pr.shape[0] / 2), rot, s)
    M[0, 2] += W / 2 - pr.shape[1] / 2; M[1, 2] += H * cy - pr.shape[0] / 2
    img = cv2.warpAffine(pr, M, (W, H), flags=cv2.INTER_LANCZOS4)
    m = cv2.warpAffine(np.ones(pr.shape[:2], np.float32), M, (W, H), flags=cv2.INTER_LINEAR)
    sh = cv2.GaussianBlur(cv2.warpAffine(m, np.float32([[1, 0, 14], [0, 1, 20]]), (W, H)), (0, 0), 16)
    bg = table_bg() * (1 - 0.55 * sh[..., None])
    m = m[..., None]
    return bg * (1 - m) + img * m


def document(key, u, f0, f1, dark=0.5):
    """a document seen from above: f = (fx, fy, zoom) in page fractions, from f0 to f1."""
    pg = archive(key); h, w = pg.shape[:2]
    fx, fy, z = (lerp(a, b, ease(u)) for a, b in zip(f0, f1))
    s = W * z / w
    M = np.float32([[s, 0, W / 2 - fx * w * s], [0, s, H / 2 - fy * h * s]])
    out = cv2.warpAffine(pg, M, (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_CONSTANT)
    m = cv2.warpAffine(np.ones((h, w), np.float32), M, (W, H), flags=cv2.INTER_LINEAR)
    sh = cv2.GaussianBlur(cv2.warpAffine(m, np.float32([[1, 0, 10], [0, 1, 16]]), (W, H)), (0, 0), 14)
    bg = table_bg(dark) * (1 - 0.5 * sh[..., None])
    return bg * (1 - m[..., None]) + out * m[..., None]


def a03(u): return print_photo('A03', u, -2.0, -1.2)
def a38(u): return print_photo('A38', u, 1.6, 0.8, h_frac=0.60)
# the Wheeler copy: from the whole lower page to «We continue to hold / Bastogne.»
def a32(u): return document('A32', u, (0.50, 0.72, 1.02), (0.42, 0.858, 1.75))
# the NARA original: from «N U T S !» out to the whole page (the last image of the video)
def a46(u): return document('A46', u, (0.40, 0.76, 1.85), (0.50, 0.50, 1.00), dark=0.45)


# ---------------------------------------------------------------- G19: «Nuts!» = ανοησίες
def g19(u):
    img = table_bg(0.95, 62).copy()
    a1 = clamp01(u / 0.12)
    al = text_layer(['Nuts!'], 'type', 210, None, 1.1)
    img = paste_alpha(img, al, W / 2, H * 0.40, INK, a1, shadow=0.0, rough=True)
    a2 = clamp01((u - 0.35) / 0.15)
    if a2 > 0:
        ln = np.zeros((H, W), np.float32)
        cv2.line(ln, (int(W * 0.30), int(H * 0.485)), (int(W * 0.70), int(H * 0.485)), 1.0, 3, cv2.LINE_AA)
        img = img * (1 - ln[..., None] * 0.7 * a2) + INK * ln[..., None] * 0.7 * a2
        al2 = text_layer(['«ανοησίες!»'], 'serif', 120, 560, 1.2)
        img = paste_alpha(img, al2, W / 2, H * 0.56, INK, a2, shadow=0.0, rough=True)
    return img * vignette()


# ---------------------------------------------------------------- G23: the reply, typed
REPLY = [('22 December 1944', 'right'), ('', None), ('To the German Commander:', 'left'), ('', None),
         ('N U T S !', 'center'), ('', None), ('The American Commander', 'right')]
TYPE_SIZE, TYPE_LH, NUTS_SIZE = 62, 104, 118
PAGE_W, PAGE_H = 1250, 2100
TOP = 700


def reply_chars():
    return sum(len(t) for t, _ in REPLY)


@functools.lru_cache(None)
def page_bg():
    return np.ones((PAGE_H, PAGE_W, 3), np.float32) * PAPER * 1.05 * (0.9 + 0.1 * fbm(PAGE_H, PAGE_W, 70, 63, 4))[..., None]


def typed_page(n_chars):
    from PIL import Image, ImageDraw
    lay = Image.new('L', (PAGE_W, PAGE_H), 0); d = ImageDraw.Draw(lay)
    rng = np.random.default_rng(23); left, right = 110, PAGE_W - 110
    y = TOP; k = 0; caret = None
    for text, align in REPLY:
        f = font('type', NUTS_SIZE if text.startswith('N U') else TYPE_SIZE)
        if text:
            tw = sum(f.getlength(ch) for ch in text)
            x = {'left': left, 'right': right - tw, 'center': (PAGE_W - tw) / 2}[align]
            for ch in text:
                a = int(200 + 55 * rng.random()); jx, jy = rng.normal(0, 0.8), rng.normal(0, 1.0)
                if k < n_chars:
                    d.text((x + jx, y + jy), ch, font=f, fill=a); caret = (x + f.getlength(ch), y)
                k += 1; x += f.getlength(ch)
        y += TYPE_LH
    a = np.asarray(lay).astype(np.float32) / 255
    a = a * (0.8 + 0.2 * cv2.resize(_ink_noise(91), (PAGE_W, PAGE_H)))
    pg = page_bg() * (1 - a[..., None] * 0.9) + INK * a[..., None] * 0.9
    return pg, caret


def g23(u, t_type=0.85, n=None):
    """the characters appear over the first t_type of the shot (or n given: render10 times them to the voice);
    the camera follows the line being typed."""
    if n is None:
        n = int(round(reply_chars() * clamp01(u / t_type)))
    pg, caret = typed_page(n)
    cy = TOP + TYPE_LH * 3 if caret is None else caret[1] + TYPE_LH * 0.5
    fy = lerp((TOP + TYPE_LH * 3) / PAGE_H, cy / PAGE_H, 0.4)
    z = lerp(1.02, 1.10, ease(u))
    s = W * z / PAGE_W
    M = np.float32([[s, 0, W / 2 - 0.5 * PAGE_W * s], [0, s, H / 2 - fy * PAGE_H * s]])
    out = cv2.warpAffine(pg, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    return out * vignette()


def type_times(t0, dur, t_type=0.85):
    """the moment each (non-space) character is struck, for the typewriter sound in the mix."""
    n = reply_chars(); out = []; k = 0
    for text, _ in REPLY:
        for ch in text:
            if ch != ' ':
                out.append(round(t0 + dur * t_type * (k + 1) / n, 3))
            k += 1
    return out


if __name__ == '__main__':
    os.makedirs(f'{ROOT}/test', exist_ok=True)
    tests = [('g19', g19, 1.0), ('g23', g23, 0.6), ('g23e', g23, 1.0), ('a03', a03, 0.5), ('a38', a38, 0.5),
             ('a32s', a32, 0.0), ('a32e', a32, 1.0), ('a46s', a46, 0.0), ('a46e', a46, 1.0)]
    for name, fn, u in tests:
        cv2.imwrite(f'{ROOT}/test/fx_{name}.jpg', np.clip(fn(u), 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 88])
    k = plate_red('S11', (540, 1035))
    cv2.imwrite(f'{ROOT}/test/fx_s11red.jpg', cv2.imread(f'{ROOT}/plates/{k}.png')[880:1200, 380:700])
    c = clip('C35')
    for tc in (0.2, 2.5, 4.8):
        fr = c.frame(tc)
        cv2.imwrite(f'{ROOT}/test/fx_c35_{tc}.jpg', fr.astype(np.uint8)[700:1100, 850:1080])
    fr = clip('C04').frame(3.5); cv2.imwrite(f'{ROOT}/test/fx_c04.jpg', fr.astype(np.uint8))
    print('ok', len(type_times(0, 5)))
