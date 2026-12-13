"""Ep08 thumbnail, 1080x1920: the user's choice (10/12) = NB3 image T6 (job 8aac92cd-5638-40d8-b647-d790bedc8cc8,
photoreal: young Franz under the closed canopy, the B-17 a few metres away, Charlie in its cockpit window),
$MT_ROOT/thumb/T6.png, with the words drawn in code over its empty upper sky:
    ΜΠΡΑΟΥΝ / εναντίον / ΣΤΙΓΚΛΕΡ   names in cream serif capitals, «εναντίον» smaller and red (user 10/12).
usage: MT_ROOT=/home/user/ep08 python3 thumb08.py   -> $MT_ROOT/thumb/thumb08.jpg (+ thumb08_small.jpg, 360 px wide)"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'engine'))
import cv2, numpy as np
from PIL import Image, ImageDraw
from eng import ROOT, W, H, font

CREAM = np.array([206, 228, 238], np.float32)       # BGR
REDT = np.array([44, 52, 222], np.float32)          # BGR, a brighter red that reads on the grey sky (user 10/12)
NAME_W = 900                                         # widest name, px
TOP = 120                                            # first line top, px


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


def fit(txt, width, kind='serif', wght=700, track_k=0.06, start=260):
    size = start
    while size > 40:
        a = alpha_text(txt, kind, size, wght, int(size * track_k))
        if a.shape[1] <= width: return a
        size -= 4
    return a


def put(img, a, x, y, color, op=1.0):
    h, w = a.shape
    m = a[..., None] * op
    img[y:y + h, x:x + w] = img[y:y + h, x:x + w] * (1 - m) + color * m


src = cv2.imread(f'{ROOT}/thumb/T6.png')
img = cv2.resize(src, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32)
# a soft darkening of the upper sky only, so the words read; it fades out above the faces
yy = np.arange(H, dtype=np.float32)[:, None]
img *= (1 - 0.38 * np.clip(1 - yy / 760, 0, 1) ** 1.6)[..., None]

n1, n2 = fit('ΜΠΡΑΟΥΝ', NAME_W), fit('ΣΤΙΓΚΛΕΡ', NAME_W)
s = min(n1.shape[0], n2.shape[0])                     # same cap height for both names
n1 = cv2.resize(n1, (int(n1.shape[1] * s / n1.shape[0]), s), interpolation=cv2.INTER_AREA)
n2 = cv2.resize(n2, (int(n2.shape[1] * s / n2.shape[0]), s), interpolation=cv2.INTER_AREA)
vs = alpha_text('εναντίον', 'serif', int(s * 0.80), 700, 3)        # bigger and bolder (user 10/12)

y1 = TOP; y2 = y1 + s + int(s * 0.30); y3 = y2 + vs.shape[0] + int(s * 0.30)
lines = [(n1, y1, CREAM), (vs, y2, REDT), (n2, y3, CREAM)]
# shadow: all three lines, blurred, under the text
sh = np.zeros((H, W), np.float32)
for a, y, _ in lines:
    x = (W - a.shape[1]) // 2
    sh[y + 6:y + 6 + a.shape[0], x + 4:x + 4 + a.shape[1]] = np.maximum(sh[y + 6:y + 6 + a.shape[0], x + 4:x + 4 + a.shape[1]], a)
sh = cv2.GaussianBlur(sh, (0, 0), 10)
img *= (1 - 0.75 * sh)[..., None]
for a, y, c in lines:
    put(img, a, (W - a.shape[1]) // 2, y, c)

out = np.clip(img, 0, 255).astype(np.uint8)
cv2.imwrite(f'{ROOT}/thumb/thumb08.jpg', out, [cv2.IMWRITE_JPEG_QUALITY, 94])
cv2.imwrite(f'{ROOT}/thumb/thumb08_small.jpg', cv2.resize(out, (360, 640), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 85])
print('thumb ok, text bottom at', y3 + n2.shape[0], 'px')
