"""Ep06 thumbnail draft, 1080x1920, drawn in code over a real document (no AI imagery).
The page: 1LT Cecil L. Gornto's statement, 18 June 1945 (National Archives NAID 595200, public domain), $MT_ROOT/img/G26_doc.png.
Its last paragraph is in focus; a red pencil underlines «although he never carries a / weapon» - the only colour.
Above it, on the dark desk: «Τον έλεγαν / δειλό.»  ->  $MT_ROOT/thumb_v1.jpg
V2 (the user, 1/12: an AI image is fine): the film's last plate S37 (Doss, the red cross on helmet and armband),
the paper margin cropped, the bottom darkened, «Τον έλεγαν / δειλό.» over it  ->  $MT_ROOT/thumb_v2.jpg
V3/V4 (the user, 1/12: «το 2», the gaze close up): new nano-banana-2.1 images made for the thumbnail,
$MT_ROOT/thumbai/tA.png (rope in raw hands) and tB.png (fire behind)  ->  $MT_ROOT/thumb_v3.jpg, thumb_v4.jpg"""
import sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'engine'))
import cv2, numpy as np
from PIL import Image, ImageDraw
from eng import *

INKC = np.array([38, 40, 46], np.float32)                 # BGR ink
REDP = np.array([42, 44, 178], np.float32)                # BGR red pencil
PAPERB = np.array([196, 214, 226], np.float32)            # warm, aged (as ep. 4)
LIGHT = np.array([228, 234, 238], np.float32)


def alpha_text(txt, kind, size, wght=None, track=0):
    f = font(kind, size, wght)
    w = int(sum(f.getlength(c) + track for c in txt) + size)
    im = Image.new('L', (w, int(size * 1.6)), 0); d = ImageDraw.Draw(im)
    x = size / 2
    for c in txt:
        d.text((x, size * 0.2), c, font=f, fill=255); x += f.getlength(c) + track
    a = np.asarray(im).astype(np.float32) / 255
    ys, xs = np.where(a > 0.02)
    return a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def put(img, a, x, y, color, op=1.0):
    h, w = a.shape
    x0, y0 = max(0, x), max(0, y); x1, y1 = min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0: return img
    m = a[y0 - y:y1 - y, x0 - x:x1 - x, None] * op
    img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - m) + color * m
    return img


# ---------------------------------------------------------------- the desk
img = np.ones((H, W, 3), np.float32) * np.array([20, 22, 25], np.float32)
img *= (0.80 + 0.35 * fbm(H, W, 300, 12, 3))[..., None]
img *= (0.93 + 0.07 * fbm(H, W, 6, 13, 2))[..., None]

# ---------------------------------------------------------------- the page (real scan, toned to the series' paper)
scan = cv2.imread(f'{ROOT}/img/G26_doc.png')
g = cv2.cvtColor(scan, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255
g = np.clip((g - 0.08) / 0.80, 0, 1)
page = INKC + (PAPERB * (0.94 + 0.06 * fbm(*g.shape, 200, 5, 3))[..., None] - INKC) * g[..., None]
ph, pw = g.shape
S, ANG = 0.75, -2.2                                       # scale, degrees
PC = np.array([951.0, 1745.0])                           # page point (centre of the last paragraph) ...
CC = np.array([540.0, 1200.0])                            # ... put here on the canvas
a = math.radians(ANG)
R = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]]) * S
M = np.hstack([R, (CC - R @ PC)[:, None]]).astype(np.float32)
pg = cv2.warpAffine(page, M, (W, H), flags=cv2.INTER_AREA, borderMode=cv2.BORDER_CONSTANT)
mk = cv2.warpAffine(np.ones((ph, pw), np.float32), M, (W, H), flags=cv2.INTER_LINEAR)
sh = cv2.GaussianBlur(cv2.warpAffine(np.ones((ph, pw), np.float32), M + np.float32([[0, 0, 14], [0, 0, 22]]), (W, H)), (0, 0), 18)
img = img * (1 - 0.65 * sh[..., None])                    # the page's soft shadow on the desk
img = img * (1 - mk[..., None]) + pg * mk[..., None]


def P(x, y):                                               # page -> canvas
    return M[:, :2] @ np.array([x, y], np.float32) + M[:, 2]


# ---------------------------------------------------------------- shallow focus: only the last paragraph is sharp
yy = np.arange(H, dtype=np.float32)[:, None] + np.zeros((1, W), np.float32)
y_top, y_bot = P(296, 1650)[1], P(1700, 1830)[1]
sig = np.clip(np.maximum(y_top - 40 - yy, yy - y_bot - 40) / 70, 0, 6)
levels = [0, 1, 2, 3.5, 5.5]
blurs = [img] + [cv2.GaussianBlur(img, (0, 0), l) for l in levels[1:]]
out = np.zeros_like(img)
for i, l in enumerate(levels):
    lo = levels[i - 1] if i else -1; hi = levels[i + 1] if i + 1 < len(levels) else 99
    wgt = np.clip(1 - np.abs(sig - l) / np.where(sig < l, l - lo, hi - l), 0, 1)[..., None]
    out += blurs[i] * wgt
img = out
# a pool of lamp light on the paragraph; the rest of the desk and the page fall into the dark (room for the words)
xx = np.arange(W, dtype=np.float32)[None, :]
c = P(951, 1745)
L = np.exp(-((xx - c[0]) / 980) ** 2 - ((yy - c[1]) / 560) ** 2)
img = img * (0.22 + 0.78 * L)[..., None]


# ---------------------------------------------------------------- the red pencil
def pencil_line(img, p0, p1, seed, width=6):
    r = np.random.default_rng(seed)
    lay = np.zeros((H, W), np.float32)
    t = np.linspace(0, 1, 120)[:, None]
    base = p0 + (p1 - p0) * t
    n = np.array([-(p1 - p0)[1], (p1 - p0)[0]]); n = n / np.linalg.norm(n)
    bow = (np.sin(t * math.pi) * r.uniform(-2, 2) + np.sin(t * 9 + r.random() * 6) * 1.0)
    for k in range(3):                                      # a few passes = pencil body
        pts = base + n * (bow + r.normal(0, 0.6, bow.shape) + r.normal(0, 0.8)) + r.normal(0, 0.5, base.shape)
        cv2.polylines(lay, [np.int32(pts * 4)], False, 0.8, width, cv2.LINE_AA, shift=2)
    grain = (fbm(H, W, 2, seed + 9, 1) > 0.25).astype(np.float32) * 0.35 + 0.65
    lay = np.clip(cv2.GaussianBlur(lay, (0, 0), 0.8) * grain, 0, 0.92)[..., None]
    return img * (1 - lay) + REDP * lay


# word boxes measured on the scan (ink columns): line 1 y 1674-1700, «although» starts at x 1075, «a» ends at 1609;
# line 2 y 1715-1741, «weapon,» 295-430 (the comma left out)
img = pencil_line(img, P(1068, 1712), P(1616, 1710), 61)       # «although he never carries a»
img = pencil_line(img, P(288, 1754), P(420, 1755), 62)         # «weapon»

# ---------------------------------------------------------------- the words
l1 = alpha_text('Τον έλεγαν', 'serif', 150, 560, track=2)
l2 = alpha_text('δειλό.', 'serif', 190, 600, track=3)
put(img, l1, (W - l1.shape[1]) // 2, 250, LIGHT, 1.0)
put(img, l2, (W - l2.shape[1]) // 2, 250 + l1.shape[0] + 60, LIGHT, 1.0)

img = img * vignette()
img = Film(seed=4).apply(img, 2, 0.1, strength=0.40, weave=False)
cv2.imwrite(f'{ROOT}/thumb_v1.jpg', np.clip(img, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 93])
print('thumb ->', f'{ROOT}/thumb_v1.jpg')

# ---------------------------------------------------------------- V2: the face (plate S37, as in the film)
pl = cv2.imread(f'{ROOT}/plates/S37.png').astype(np.float32)        # 1536x2752, the red cross kept by prep06
x0, y0, cw = 48, 40, 1440                                            # inside the paper margin, 9:16
img = cv2.resize(pl[y0:y0 + int(cw * 16 / 9), x0:x0 + cw], (W, H), interpolation=cv2.INTER_AREA)
yy = np.arange(H, dtype=np.float32)[:, None]
dark = np.clip((yy - 1180) / 520, 0, 1) ** 1.3 * 0.82                # the bottom falls into shadow for the words
img = img * (1 - dark[..., None]) + np.array([14, 15, 17], np.float32) * dark[..., None]
l1 = alpha_text('Τον έλεγαν', 'serif', 150, 560, track=2)
l2 = alpha_text('δειλό.', 'serif', 200, 620, track=3)
yb = 1440
for al, yy0 in ((l1, yb), (l2, yb + l1.shape[0] + 50)):
    sh_ = cv2.GaussianBlur(al, (0, 0), 10)
    put(img, sh_, (W - al.shape[1]) // 2 + 4, yy0 + 8, np.array([0, 0, 0], np.float32), 0.8)
    put(img, al, (W - al.shape[1]) // 2, yy0, LIGHT, 1.0)
img = img * vignette()
img = Film(seed=4).apply(img, 2, 0.1, strength=0.30, weave=False)
cv2.imwrite(f'{ROOT}/thumb_v2.jpg', np.clip(img, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 93])
print('thumb ->', f'{ROOT}/thumb_v2.jpg')


# ---------------------------------------------------------------- V3/V4: the gaze (new images for the thumbnail)
def words_over(src, out, dark_from, yb):
    pl = cv2.imread(src).astype(np.float32)
    x0, y0, cw = 40, 40, 1456                                         # inside the paper margin, 9:16
    img = cv2.resize(pl[y0:y0 + int(cw * 16 / 9), x0:x0 + cw], (W, H), interpolation=cv2.INTER_AREA)
    yy = np.arange(H, dtype=np.float32)[:, None]
    dark = np.clip((yy - dark_from) / (H - dark_from) * 1.6, 0, 1) ** 1.2 * 0.85
    img = img * (1 - dark[..., None]) + np.array([14, 15, 17], np.float32) * dark[..., None]
    l1 = alpha_text('Τον έλεγαν', 'serif', 150, 560, track=2)
    l2 = alpha_text('δειλό.', 'serif', 200, 620, track=3)
    for al, yy0 in ((l1, yb), (l2, yb + l1.shape[0] + 50)):
        sh_ = cv2.GaussianBlur(al, (0, 0), 10)
        put(img, sh_, (W - al.shape[1]) // 2 + 4, yy0 + 8, np.array([0, 0, 0], np.float32), 0.85)
        put(img, al, (W - al.shape[1]) // 2, yy0, LIGHT, 1.0)
    img = img * vignette()
    img = Film(seed=4).apply(img, 2, 0.1, strength=0.30, weave=False)
    cv2.imwrite(f'{ROOT}/{out}', np.clip(img, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 93])
    print('thumb ->', f'{ROOT}/{out}')


words_over(f'{ROOT}/thumbai/tA.png', 'thumb_v3.jpg', 1380, 1500)
words_over(f'{ROOT}/thumbai/tB.png', 'thumb_v4.jpg', 1250, 1460)
