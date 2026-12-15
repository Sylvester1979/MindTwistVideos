"""Ep09 thumbnail, 1080x1920 (copy of thumb08.py). The user (15/12): the young Pujol, with the face of the approved
portrait (8810fd5d), as a believable photograph like ep08; text «ΔΙΠΛΟΣ ΚΑΤΑΣΚΟΠΟΣ».
Image: NB3 T1 (job ed59d2de-0910-4bab-bc97-3e1bf071f556) = $MT_ROOT/thumb/T1.png: Pujol at a desk, the Iron Cross
(centre plain, as the user chose for the video) and the British MBE in open cases. (T2, 4d5441ef, rejected: swastika
in the centre of the cross.) The made-up digits on the lower arm of the cross are taken out here.
v2 (user 15/12, 23:03-23:04): two generals behind him, German left, British right, a hand on each shoulder, navy tie;
the first try (47f07b04, eb1a1b97) had the generals too small for men touching his shoulders; T5 (20b6fb0f) has it right
(T6, 3552c179, rejected: eagle on the German cap). The generals' caps fill the upper frame, so the title is one line.
v3 (user 23:09: accurate uniforms, clearly blue tie, a new image with true proportions, no old image as reference):
face 8810fd5d + a to-scale layout sketch drawn in code (layout2, media d3a224c2) -> T10 (b6a55fe5); option B (user 23:11).
usage: MT_ROOT=/home/user/ep09 python3 thumb09.py   -> $MT_ROOT/thumb/thumb09.jpg (+ thumb09_small.jpg, 360 px wide)"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'engine'))
import cv2, numpy as np
from PIL import Image, ImageDraw
from eng import ROOT, W, H, font, FONT
FONT['mono'] = '/usr/share/fonts/truetype/freefont/FreeMonoBold.ttf'   # typewriter capitals with Greek (user 15/12, 23:39)
REDG = np.array([40, 40, 200], np.float32)          # BGR, the red ghost of «ΔΙΠΛΟΣ»

CREAM = np.array([206, 228, 238], np.float32)       # BGR
LINE_W = 960                                         # widest line, px
TOP = 110                                            # first line top, px
SRC = 'T10'
STYLE = 'sheet'      # 'sheet' (v7, user 16/12 01:06) · 'paper' (v6, 00:52) · 'air' (v5: typed letters over the wall)
SHEET = 'P2'         # NB3 blank 1940s sheet, crumpled and flattened, on black: P2 = job 5d04e0c0 (chosen), P1 = 609dcbea
INK = np.array([38, 34, 32], np.float32)            # BGR, typewriter black on the paper
REDP = np.array([45, 45, 175], np.float32)          # BGR, the red first strike of «ΔΙΠΛΟΣ» on the paper
DIGITS = {'T1': (470, 2432, 540, 2462), 'T5': (455, 2428, 535, 2462), 'T10': None}[SRC]   # the pseudo «1939» on the cross (1530x2720)
TOP = 46 if SRC == 'T5' else 110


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


def typed(txt, size, track, seed):
    """typewriter strike (user 23:44): each letter struck on its own, a little off the line and off the vertical,
    uneven pressure, ink that bleeds a little and wears through in patches."""
    f = font('mono', size)
    rng = np.random.default_rng(seed)
    w = int(sum(f.getlength(c) + track for c in txt) + size * 2); h = int(size * 1.9)
    acc = np.zeros((h, w), np.float32); x = size * 0.5
    for c in txt:
        cw = int(f.getlength(c) + size)
        im = Image.new('L', (cw, h), 0); ImageDraw.Draw(im).text((size * 0.25, size * 0.3), c, font=f, fill=255)
        g = np.asarray(im).astype(np.float32) / 255
        M = cv2.getRotationMatrix2D((cw / 2, h / 2), rng.normal(0, 1.2), 1.0)
        M[1, 2] += rng.normal(0, size * 0.025); M[0, 2] += rng.normal(0, size * 0.012)
        g = cv2.warpAffine(g, M, (cw, h)) * rng.uniform(0.78, 1.0)          # off the line, uneven pressure
        x0 = int(x); acc[:, x0:x0 + cw] = np.maximum(acc[:, x0:x0 + cw], g[:, :max(0, min(cw, w - x0))])
        x += f.getlength(c) + track
    acc = cv2.GaussianBlur(acc, (0, 0), size * 0.006 + 0.4)                    # a little ink bleed
    n1 = cv2.GaussianBlur(rng.random(acc.shape).astype(np.float32), (0, 0), size * 0.035)
    n2 = cv2.GaussianBlur(rng.random(acc.shape).astype(np.float32), (0, 0), 1.2)
    n1 = (n1 - n1.min()) / (np.ptp(n1) + 1e-6); n2 = (n2 - n2.min()) / (np.ptp(n2) + 1e-6)
    wear = np.clip(0.55 + 0.9 * n1, 0, 1) * np.clip(0.35 + 1.2 * n2, 0, 1)    # worn patches + fibre grain
    a = np.clip(acc * wear * 1.15, 0, 1)
    ys, xs = np.where(a > 0.02)
    return a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def fit_typed(txt, width, track_k, start, seed):
    size = start
    while size > 40:
        a = typed(txt, size, int(size * track_k), seed)
        if a.shape[1] <= width: return a
        size -= 4
    return a


def put(img, a, x, y, color, op=1.0):
    h, w = a.shape
    m = a[..., None] * op
    img[y:y + h, x:x + w] = img[y:y + h, x:x + w] * (1 - m) + color * m


src = cv2.imread(f'{ROOT}/thumb/{SRC}.png')
if DIGITS:
    x0, y0, x1, y1 = DIGITS
    g = cv2.cvtColor(src, cv2.COLOR_BGR2GRAY)
    m = np.zeros(g.shape, np.uint8)
    m[y0:y1, x0:x1] = (g[y0:y1, x0:x1] > np.median(g[y0:y1, x0:x1]) + 18).astype(np.uint8) * 255
    m = cv2.dilate(m, np.ones((3, 3), np.uint8))
    src = cv2.inpaint(src, m, 3, cv2.INPAINT_TELEA)
cv2.imwrite(f'{ROOT}/thumb/{SRC}_clean.png', src)

img = cv2.resize(src, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32)
if STYLE == 'sheet':        # v7: the words typed on a real aged, crumpled sheet; the ink follows the paper
    SW, BOTTOM, ROT = 980, 405, -1.4          # sheet width; where its torn bottom edge sits (the top runs off the frame); tilt
    INK7 = np.array([44, 40, 42], np.float32); RED7 = np.array([50, 52, 168], np.float32)
    # 1 · cut the sheet out of the black background
    P = cv2.imread(f'{ROOT}/thumb/{SHEET}.png'); g = cv2.cvtColor(P, cv2.COLOR_BGR2GRAY)
    m = cv2.morphologyEx((g > 28).astype(np.uint8) * 255, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); c = max(cs, key=cv2.contourArea)
    m = np.zeros_like(m); cv2.drawContours(m, [c], -1, 255, -1)
    x, y, w, h = cv2.boundingRect(c); P = P[y:y + h, x:x + w]; m = m[y:y + h, x:x + w]
    SH = int(round(h * SW / w))
    P = cv2.resize(P, (SW, SH), interpolation=cv2.INTER_AREA).astype(np.float32)
    al = cv2.GaussianBlur(cv2.resize(m, (SW, SH), interpolation=cv2.INTER_AREA).astype(np.float32) / 255, (0, 0), 0.7)
    # 2 · older: edges browned, a little darker overall so it sits in the dim room
    burn = np.clip(1 - cv2.distanceTransform((al > 0.5).astype(np.uint8), cv2.DIST_L2, 5) / 55, 0, 1) ** 1.8
    P = P * (1 - 0.35 * burn)[..., None] + np.array([30, 60, 95], np.float32) * (0.35 * burn)[..., None] * 0.6
    P *= 0.92
    # 3 · the paper's relief: shade of the creases, sharp ridges, and the slope that bends the ink
    L = cv2.cvtColor(np.clip(P, 0, 255).astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32)
    shade = np.clip(L / (cv2.GaussianBlur(L, (0, 0), 22) + 1), 0.55, 1.35)
    hp = cv2.GaussianBlur(L, (0, 0), 1.2) - cv2.GaussianBlur(L, (0, 0), 5)
    ridge = np.clip((np.abs(hp) - 3) / 12, 0, 1)
    rel = cv2.GaussianBlur(L, (0, 0), 3) - cv2.GaussianBlur(L, (0, 0), 25)
    gx = cv2.Sobel(rel, cv2.CV_32F, 1, 0, ksize=5); gy = cv2.Sobel(rel, cv2.CV_32F, 0, 1, ksize=5)
    q = np.percentile(np.hypot(gx, gy), 99) + 1e-6; gx /= q; gy /= q          # ~1 at the steepest creases
    # 4 · type the words where the sheet is visible; «ΔΙΠΛΟΣ» struck twice, red then black, a little off
    top = BOTTOM - SH
    t1 = fit_typed('ΔΙΠΛΟΣ', 790, 0.06, 240, 7); t2 = fit_typed('ΚΑΤΑΣΚΟΠΟΣ', 790, 0.10, 120, 11)
    y1 = (BOTTOM - top) - 52 - (t1.shape[0] + 30 + t2.shape[0])
    x1 = (SW - t1.shape[1]) // 2; x2 = (SW - t2.shape[1]) // 2; y2 = y1 + t1.shape[0] + 30
    black = np.zeros((SH, SW), np.float32); red = np.zeros((SH, SW), np.float32)
    black[y1:y1 + t1.shape[0], x1:x1 + t1.shape[1]] = t1
    black[y2:y2 + t2.shape[0], x2:x2 + t2.shape[1]] = np.maximum(black[y2:y2 + t2.shape[0], x2:x2 + t2.shape[1]], t2)
    red[y1 + 9:y1 + 9 + t1.shape[0], x1 + 12:x1 + 12 + t1.shape[1]] = t1
    K = 1.6                                    # px of bend at the steepest creases (2.2 x raw Sobel/32 tore the letters apart)
    mx, my = np.meshgrid(np.arange(SW, dtype=np.float32), np.arange(SH, dtype=np.float32))
    black = cv2.remap(black, mx + K * gx, my + K * gy, cv2.INTER_LINEAR); red = cv2.remap(red, mx + K * gx, my + K * gy, cv2.INTER_LINEAR)
    wear = 1 - 0.30 * ridge                    # rubbed off on the sharp ridges
    fibre = cv2.GaussianBlur(np.random.default_rng(5).random((SH, SW)).astype(np.float32), (0, 0), 0.9)
    fibre = 0.8 + 0.4 * (fibre - fibre.min()) / np.ptp(fibre)
    for a_, col, op in ((red, RED7, 0.80), (black, INK7, 0.93)):
        a_ = np.clip(a_ * wear * fibre * op, 0, 1)[..., None]
        P = P * (1 - a_) + (col * shade[..., None]) * a_                    # the ink takes the paper's light and shade
    P = np.clip(P, 0, 255)
    # 5 · on the scene: a little crooked, top edge off the frame, soft shadow on the wall
    pad = 80; can = np.zeros((SH + 2 * pad, SW + 2 * pad, 3), np.float32); A = np.zeros(can.shape[:2], np.float32)
    can[pad:pad + SH, pad:pad + SW] = P; A[pad:pad + SH, pad:pad + SW] = al
    M = cv2.getRotationMatrix2D((can.shape[1] / 2, can.shape[0] / 2), ROT, 1.0)
    can = cv2.warpAffine(can, M, (can.shape[1], can.shape[0]), flags=cv2.INTER_LINEAR)
    A = cv2.warpAffine(A, M, (A.shape[1], A.shape[0]), flags=cv2.INTER_LINEAR)
    X0 = (W - can.shape[1]) // 2; Y0 = top - pad
    shadow = np.zeros((H, W), np.float32); sx, sy = 8, 16
    ys0, xs0 = max(0, Y0 + sy), max(0, X0 + sx); ys1, xs1 = min(H, Y0 + sy + A.shape[0]), min(W, X0 + sx + A.shape[1])
    shadow[ys0:ys1, xs0:xs1] = A[ys0 - Y0 - sy:ys1 - Y0 - sy, xs0 - X0 - sx:xs1 - X0 - sx]
    img *= (1 - 0.72 * cv2.GaussianBlur(shadow, (0, 0), 18))[..., None]
    ya0, xa0 = max(0, Y0), max(0, X0); ya1, xa1 = min(H, Y0 + can.shape[0]), min(W, X0 + can.shape[1])
    aa = A[ya0 - Y0:ya1 - Y0, xa0 - X0:xa1 - X0][..., None]
    img[ya0:ya1, xa0:xa1] = img[ya0:ya1, xa0:xa1] * (1 - aa) + can[ya0 - Y0:ya1 - Y0, xa0 - X0:xa1 - X0] * aa
    yb, a2 = BOTTOM, np.zeros((0, 1))
elif STYLE == 'paper':      # v6: typed on a strip of aged paper, a secret note; «ΔΙΠΛΟΣ» struck twice, red then black, a little off
    rng = np.random.default_rng(3)
    t1 = fit_typed('ΔΙΠΛΟΣ', 800, 0.06, 240, 7); t2 = fit_typed('ΚΑΤΑΣΚΟΠΟΣ', 800, 0.10, 120, 11)
    pw = 920; ph = 36 + t1.shape[0] + 28 + t2.shape[0] + 44
    paper = np.zeros((ph, pw, 3), np.float32) + np.array([192, 220, 233], np.float32)
    n = cv2.GaussianBlur(rng.random((ph, pw)).astype(np.float32), (0, 0), 25); n = (n - n.min()) / np.ptp(n)          # stains
    f = cv2.GaussianBlur(rng.random((ph, pw)).astype(np.float32), (0, 0), 0.8); f = (f - f.min()) / np.ptp(f)        # fibre
    ey = np.minimum(np.arange(ph), ph - 1 - np.arange(ph))[:, None]; ex = np.minimum(np.arange(pw), pw - 1 - np.arange(pw))[None, :]
    paper *= ((0.87 + 0.13 * n) * (0.95 + 0.07 * f) * (0.78 + 0.22 * np.clip(np.minimum(ey, ex) / 34, 0, 1)))[..., None]   # darker edges
    x1 = (pw - t1.shape[1]) // 2
    put(paper, t1, x1 + 12, 36 + 9, REDP, 0.85)                                  # first strike, red
    put(paper, t1, x1, 36, INK, 0.95)                                            # second strike, black
    put(paper, t2, (pw - t2.shape[1]) // 2, 36 + t1.shape[0] + 28, INK, 0.95)
    pad = 60; can = np.zeros((ph + 2 * pad, pw + 2 * pad, 3), np.float32); al = np.zeros(can.shape[:2], np.float32)
    can[pad:pad + ph, pad:pad + pw] = paper; al[pad:pad + ph, pad:pad + pw] = 1
    M = cv2.getRotationMatrix2D((can.shape[1] / 2, can.shape[0] / 2), 1.3, 1.0)                                   # laid a little crooked
    can = cv2.warpAffine(can, M, (can.shape[1], can.shape[0])); al = cv2.warpAffine(al, M, (al.shape[1], al.shape[0]))
    x0, y0 = (W - can.shape[1]) // 2, 0
    sh = np.zeros((H, W), np.float32); sh[y0 + 12:y0 + 12 + al.shape[0], x0 + 6:x0 + 6 + al.shape[1]] = al
    img *= (1 - 0.7 * cv2.GaussianBlur(sh, (0, 0), 16))[..., None]
    reg = img[y0:y0 + can.shape[0], x0:x0 + can.shape[1]]; reg[:] = reg * (1 - al[..., None]) + can * al[..., None]
    yb, a2 = y0 + pad, np.zeros((ph, 1))
else:
    yy = np.arange(H, dtype=np.float32)[:, None]
    img *= (1 - 0.40 * np.clip(1 - yy / (420 if SRC == 'T5' else 520), 0, 1) ** 1.6)[..., None]     # darken the top only, so the words read

    if SRC == 'T5':
        a1 = fit('ΔΙΠΛΟΣ ΚΑΤΑΣΚΟΠΟΣ', 1010, track_k=0.03)    # one line over the empty wall, above the caps
        ya = yb = TOP; a2 = a1
        lines = [(a1, ya, CREAM)]
    else:                                                   # T10 (user 23:39): variant 1 «double print» in typewriter capitals
        a1 = fit_typed('ΔΙΠΛΟΣ', 900, 0.04, 320, 7)
        a2 = fit_typed('ΚΑΤΑΣΚΟΠΟΣ', 900, 0.10, 140, 11)
        ya = 70; yb = ya + a1.shape[0] + 34
        lines = [(a1, ya, CREAM), (a2, yb, CREAM)]
    sh = np.zeros((H, W), np.float32)
    for a, y, _ in lines:
        x = (W - a.shape[1]) // 2
        sh[y + 6:y + 6 + a.shape[0], x + 4:x + 4 + a.shape[1]] = np.maximum(sh[y + 6:y + 6 + a.shape[0], x + 4:x + 4 + a.shape[1]], a)
    sh = cv2.GaussianBlur(sh, (0, 0), 10)
    img *= (1 - 0.75 * sh)[..., None]
    if SRC != 'T5' and SRC != 'T1':                          # the red ghost: «ΔΙΠΛΟΣ» printed a second time, offset, under the cream
        put(img, lines[0][0], (W - lines[0][0].shape[1]) // 2 + 14, lines[0][1] + 10, REDG, 0.9)
    for a, y, c in lines:
        put(img, a, (W - a.shape[1]) // 2, y, c)

out = np.clip(img, 0, 255).astype(np.uint8)
cv2.imwrite(f'{ROOT}/thumb/thumb09.jpg', out, [cv2.IMWRITE_JPEG_QUALITY, 94])
cv2.imwrite(f'{ROOT}/thumb/thumb09_small.jpg', cv2.resize(out, (360, 640), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 85])
print('thumb ok, text bottom at', yb + a2.shape[0], 'px')
