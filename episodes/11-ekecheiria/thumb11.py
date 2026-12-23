"""Ep11 thumbnail, 1080x1920. NB3 image T1 (Leonardo 1f1feaaf-98ae-61c0-ba90-5afd4658180e, photoreal as in 08/09, refs: the two approved
portraits), $MT_ROOT/thumb/T1.png; grade and words in code. Layout of 08: cream serif capitals, the middle line smaller, in red.
Uniform: von Sinner was a Prussian Jäger officer: the lower cockade is black-white-black, NB3 painted both of them red inside.
usage: MT_ROOT=/home/user/ep11 python3 thumb11.py -> thumb/ep11_thumb_A.jpg, _B.jpg, compare.jpg (with the size of the feed)"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'engine'))
import cv2, numpy as np
from PIL import Image, ImageDraw
from eng import ROOT, W, H, font
D = f'{ROOT}/thumb'; CREAM = np.array([212, 234, 244], np.float32); RED = np.array([48, 56, 240], np.float32)
VAR = {'A': ('ΧΡΙΣΤΟΥΓΕΝΝΑ', 'ανάμεσα σε', 'ΕΧΘΡΟΥΣ', 950, 830), 'B': ('ΣΤΗΝ ΥΓΕΙΑ', '', 'ΤΟΥ ΕΧΘΡΟΥ', 940, 940)}


def word(txt, size, wght=800, track=0):
    f = font('serif', size, wght); im = Image.new('L', (int(sum(f.getlength(c) + track for c in txt) + size), int(size * 1.6)), 0); d = ImageDraw.Draw(im); x = size / 2
    for c in txt: d.text((x, size * .2), c, font=f, fill=255); x += f.getlength(c) + track
    a = np.asarray(im).astype(np.float32) / 255; ys, xs = np.where(a > .02); return a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def wide(txt, width):
    a = word(txt, 340, 800, 9); s = width / a.shape[1]; return cv2.resize(a, (width, int(a.shape[0] * s)), interpolation=cv2.INTER_AREA)


def base():
    I = cv2.imread(f'{D}/T1.png').astype(np.float32); h, w = I.shape[:2]; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    hsv = cv2.cvtColor(np.uint8(I), cv2.COLOR_BGR2HSV); red = ((hsv[..., 0] < 12) | (hsv[..., 0] > 165)) & (hsv[..., 1] > 90) & (np.hypot(xx - 998, yy - 914) < 26)
    k = cv2.GaussianBlur(cv2.dilate(red.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(np.float32), (0, 0), 1.2)[..., None]; I = I * (1 - k) + I.mean(2, keepdims=True) * .42 * k      # lower cockade: black inside
    print('cockade px', int(red.sum()))
    el = lambda cx, cy, rx, ry: np.exp(-(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2) * 1.6)
    f = np.maximum(el(400, 1260, 260, 300), el(1180, 1250, 260, 300))[..., None]; x = I / 255; x = x * (1 - f) + (x ** .80) * f                                                          # light on the faces, so the eyes read when small
    g = el(770, 1700, 420, 420)[..., None]; x = x * (1 + g * np.array([.01, .07, .10], np.float32))                                                                                # the glow around the glasses
    m = x.mean(2, keepdims=True); x = m + (x - m) * (1.08 + .08 * g); x = np.clip(x, 0, 1); x = x + .10 * (x - .5) * 4 * x * (1 - x)                                                  # colour, then a mild S curve
    x *= (1 - .50 * np.clip(1 - yy / 1010, 0, 1) ** 1.2)[..., None]; x *= (1 - .34 * np.clip((yy - 2150) / 570, 0, 1) ** 1.2)[..., None]                                                # sky for the words, quieter bottom
    o = cv2.resize(np.clip(x, 0, 1) * 255, (W, H), interpolation=cv2.INTER_AREA); return o + .45 * (o - cv2.GaussianBlur(o, (0, 0), 1.6))


def thumb(k, bg):
    a, b, c, wa, wc = VAR[k]; n1, n3 = wide(a, wa), wide(c, wc); n2 = word(b, 146, 800, 3) if b else None; img = bg.copy(); y1 = 84; y2 = y1 + n1.shape[0] + 22; y3 = y2 + (n2.shape[0] + 20 if b else 14)
    L = [(n1, y1, CREAM), (n2, y2, RED), (n3, y3, CREAM)] if b else [(n1, y1 + 20, CREAM), (n3, y3 + 20, RED)]; sh = np.zeros((H, W), np.float32)
    for t, y, _ in L: x = (W - t.shape[1]) // 2; sh[y + 7:y + 7 + t.shape[0], x + 5:x + 5 + t.shape[1]] = np.maximum(sh[y + 7:y + 7 + t.shape[0], x + 5:x + 5 + t.shape[1]], t)
    img *= (1 - np.clip(.55 * cv2.GaussianBlur(sh, (0, 0), 22) + .60 * cv2.GaussianBlur(sh, (0, 0), 6), 0, .85))[..., None]
    for t, y, col in L: x = (W - t.shape[1]) // 2; m = t[..., None]; img[y:y + t.shape[0], x:x + t.shape[1]] = img[y:y + t.shape[0], x:x + t.shape[1]] * (1 - m) + col * m
    print(k, 'text bottom', y3 + n3.shape[0]); o = np.uint8(np.clip(img, 0, 255)); cv2.imwrite(f'{D}/ep11_thumb_{k}.jpg', o, [1, 95]); return o


if __name__ == '__main__':
    bg = base(); T = [thumb(k, bg) for k in VAR]; s = [cv2.resize(t, (720, 1280), interpolation=cv2.INTER_AREA) for t in T]; p = np.full((1280, 210, 3), 24, np.uint8)
    for i, t in enumerate(T): p[60 + i * 420:60 + i * 420 + 320, 15:195] = cv2.resize(t, (180, 320), interpolation=cv2.INTER_AREA)
    cv2.imwrite(f'{D}/compare.jpg', np.hstack([s[0], np.full((1280, 12, 3), 24, np.uint8), s[1], p]), [1, 90])
