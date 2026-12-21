"""Ep10 thumbnails, 1080x1920. User (22/12, 00:19): McAuliffe AND Renée, probably AI, plus the yellow sign of Bastogne.
The sign is real: Belgian enamel town sign of 1944, black letters on yellow with a red border (Bonhams 26461 lot 48, «BASTOGNE»,
recovered after the battle, pock-marked; 24254 lot 1224, «ISLE LA HESSE», same design). The letters are drawn here, not by the AI.
  B  = NB3 drawing T1 (Leonardo 1f1fd8cb-1746-64c0-ac3f-23983ba2fef2; refs: style, portraits McAuliffe v2 / Renée v2), blank sign
  A  = the two real photographs (A03 Truman Library 63-518, A38 Commons) as prints + the same sign
usage: MT_ROOT=/home/user/ep10 python3 thumb10.py  -> thumb/ep10_thumb_A.jpg, _B.jpg, ep10_thumb_compare.jpg"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'engine')); sys.path.insert(0, HERE)
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
from eng import ROOT, W, H
import fx10
D = f'{ROOT}/thumb'
FONT = f'{ROOT}/fonts/SignDIN.ttf'                    # Barlow Semi Condensed Bold (DIN-like road-sign letters, OFL)
SIGN = (85, 1825, 1452, 2350)                         # the sign with its posts' tops, px of T1 (1530x2720)
FACE = (125, 1905, 1410, 2300)                        # inside the red border


def letters(img, box, text='BASTOGNE'):
    """black enamel letters: fill the yellow face, keep its light, chips, rust and bullet holes."""
    x0, y0, x1, y1 = box; bw, bh = x1 - x0, y1 - y0
    size = 600
    while True:
        f = ImageFont.truetype(FONT, size); l, t, r, b = f.getbbox(text)
        if r - l <= bw * 0.90 and b - t <= bh * 0.66: break
        size -= 4
    m = Image.new('L', (img.shape[1], img.shape[0]), 0)
    ImageDraw.Draw(m).text((x0 + (bw - (r - l)) / 2 - l, y0 + (bh - (b - t)) / 2 - t), text, font=f, fill=255)
    a = cv2.GaussianBlur(np.asarray(m).astype(np.float32) / 255, (0, 0), 1.1)
    hsv = cv2.cvtColor(np.clip(img, 0, 255).astype(np.uint8), cv2.COLOR_BGR2HSV).astype(np.float32)
    clean = np.clip((hsv[..., 2] - 150) / 45, 0, 1) * np.clip((hsv[..., 1] - 110) / 40, 0, 1)     # yellow enamel; not holes, rust, snow
    clean = cv2.GaussianBlur(clean, (0, 0), 1.0)
    rng = np.random.default_rng(10)
    n = cv2.GaussianBlur(rng.random(a.shape).astype(np.float32), (0, 0), 2.2); n = (n - n.min()) / np.ptp(n)
    wear = np.clip(1.9 - 1.75 * n, 0.55, 1)                                 # old paint: a little worn, still read at 120 px
    k = (a * clean * wear * 0.96)[..., None]
    return img * (1 - k) + np.array([28, 26, 26], np.float32) * k


def mono_outside(img, box, pad=26):
    """the sign is the only colour: everything else to the warm charcoal of the video, a little deeper so the faces stand out."""
    g = cv2.cvtColor(np.clip(img, 0, 255).astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32) / 255
    g = np.clip((g - 0.03) / 0.95, 0, 1) ** 1.18
    ink, paper = np.array([24, 22, 22], np.float32), np.array([205, 220, 228], np.float32)
    mono = ink + (paper - ink) * g[..., None]
    m = np.zeros(g.shape, np.uint8); x0, y0, x1, y1 = box
    hsv = cv2.cvtColor(np.clip(img, 0, 255).astype(np.uint8), cv2.COLOR_BGR2HSV)
    m[y0 - pad:y1 + pad, x0 - pad:x1 + pad] = 255
    a = (cv2.GaussianBlur(m, (0, 0), 6).astype(np.float32) / 255 * np.clip((hsv[..., 1].astype(np.float32) - 40) / 50, 0, 1))
    a = cv2.GaussianBlur(cv2.morphologyEx(a, cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8)), (0, 0), 1.5)[..., None]
    return mono * (1 - a) + img * a


def vignette(img, k=0.38):
    h, w = img.shape[:2]; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    r = np.hypot((xx - w / 2) / (w * 0.75), (yy - h * 0.47) / (h * 0.62))
    return img * (1 - k * np.clip(r - 0.45, 0, 1) ** 1.3)[..., None]


T = cv2.imread(f'{D}/T1.jpg').astype(np.float32)
T = letters(T, FACE)
B = vignette(mono_outside(T, SIGN))
B = cv2.resize(np.clip(B, 0, 255).astype(np.uint8), (W, H), interpolation=cv2.INTER_AREA)
cv2.imwrite(f'{D}/ep10_thumb_B.jpg', B, [cv2.IMWRITE_JPEG_QUALITY, 95])


# ---- A: the real photographs as prints on a dark table, the same sign in front
def paste_print(bg, key, cx, cy, hpx, rot, crop=None):
    ph = fx10.archive(key)
    if crop: h, w = ph.shape[:2]; ph = ph[int(crop[1] * h):int(crop[3] * h), int(crop[0] * w):int(crop[2] * w)]
    b = int(ph.shape[1] * 0.04)
    pr = cv2.copyMakeBorder(ph, b, b, b, b, cv2.BORDER_CONSTANT, value=(228, 234, 238)); s = hpx / pr.shape[0]
    M = cv2.getRotationMatrix2D((pr.shape[1] / 2, pr.shape[0] / 2), rot, s); M[0, 2] += cx - pr.shape[1] / 2; M[1, 2] += cy - pr.shape[0] / 2
    im = cv2.warpAffine(pr, M, (W, H), flags=cv2.INTER_CUBIC); m = cv2.warpAffine(np.ones(pr.shape[:2], np.float32), M, (W, H))
    sh = cv2.GaussianBlur(cv2.warpAffine(m, np.float32([[1, 0, 14], [0, 1, 22]]), (W, H)), (0, 0), 20)
    bg = bg * (1 - 0.7 * sh[..., None]); m = m[..., None]
    return bg * (1 - m) + im * m


A = fx10.table_bg(0.34, 71).copy()
A = paste_print(A, 'A38', 735, 640, 1010, 4.5)
A = paste_print(A, 'A03', 370, 760, 980, -4.0)
x0, y0, x1, y1 = SIGN
s = 1010 / (x1 - x0)
cut = T[y0 - 10:y1, x0:x1]; hsv = cv2.cvtColor(np.clip(cut, 0, 255).astype(np.uint8), cv2.COLOR_BGR2HSV)
m = np.zeros(cut.shape[:2], np.uint8)                 # the plate itself, without the posts and the snow around it
c = cv2.findContours(cv2.morphologyEx(((hsv[..., 1] > 95) & (hsv[..., 2] > 60)).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((41, 41), np.uint8)), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0]
bx, by, bw, bh = cv2.boundingRect(max(c, key=cv2.contourArea))
cv2.drawContours(m, [max(c, key=cv2.contourArea)], -1, 255, -1)
M = cv2.getRotationMatrix2D((bx + bw / 2, by + bh / 2), 1.2, s); M[0, 2] += W / 2 - bx - bw / 2; M[1, 2] += 1430 - by - bh / 2
im = cv2.warpAffine(cut, M, (W, H), flags=cv2.INTER_AREA); al = cv2.GaussianBlur(cv2.warpAffine(m.astype(np.float32) / 255, M, (W, H)), (0, 0), 0.8)
sh = cv2.GaussianBlur(cv2.warpAffine(al, np.float32([[1, 0, 10], [0, 1, 20]]), (W, H)), (0, 0), 18)
A = A * (1 - 0.75 * sh[..., None]); A = A * (1 - al[..., None]) + im * al[..., None]
A = np.clip(vignette(A, 0.3), 0, 255).astype(np.uint8)
cv2.imwrite(f'{D}/ep10_thumb_A.jpg', A, [cv2.IMWRITE_JPEG_QUALITY, 95])

# ---- side by side, and at feed size (120 px wide)
sheet = np.full((1100, 1500, 3), 24, np.uint8)
for i, im_ in enumerate((A, B)):
    big = cv2.resize(im_, (585, 1040), interpolation=cv2.INTER_AREA); X = 30 + i * 615; sheet[30:1070, X:X + 585] = big
    sm = cv2.resize(im_, (150, 267), interpolation=cv2.INTER_AREA); Y = 200 + i * 380; sheet[Y:Y + 267, 1300:1450] = sm
    for (tx, ty) in ((X + 14, 74), (1300, Y - 14)):
        cv2.putText(sheet, 'AB'[i], (tx, ty), cv2.FONT_HERSHEY_DUPLEX, 1.4, (0, 0, 0), 7, cv2.LINE_AA); cv2.putText(sheet, 'AB'[i], (tx, ty), cv2.FONT_HERSHEY_DUPLEX, 1.4, (255, 255, 255), 2, cv2.LINE_AA)
cv2.imwrite(f'{D}/ep10_thumb_compare.jpg', sheet, [cv2.IMWRITE_JPEG_QUALITY, 88])
print('ok')
