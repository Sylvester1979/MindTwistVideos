"""Episode 8 plates (copy of prep06.py). Source images: $MT_ROOT/src/<Sxx>.png (data/sources.tsv, NB3 2k).
- warm charcoal tone (engine prep.tone)
- S16: crop x 0.14-0.80 (a US star top-left, a cross mid-right; user approved 9/12)
- S27, S35: the one colour of the episode, the airmail stripes of the 1990 envelope, tinted red in code
  (the AI draws them black; user 9/12). Only dark pixels in a thin band inside the envelope edge are tinted.
usage: MT_ROOT=/home/user/ep08 python3 prep08.py [keys]   -> $MT_ROOT/plates/<k>.png, <k>_paper.png, test/red_<k>.jpg"""
import sys, os, glob, cv2, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'engine'))
from prep import tone, paper_mask
from eng import RED

ROOT = os.environ.get('MT_ROOT', '/home/user/ep08')
CROPX = {'S16': (0.14, 0.80)}
# envelope corners (fractions of the image, measured on a grid 9/12) and the edges that carry stripes
ENVELOPE = {
    'S27': ([(0.070, 0.508), (0.715, 0.398), (0.952, 0.578), (0.245, 0.733)], [(0, 1), (1, 2), (2, 3), (3, 0)]),
    'S35': ([(0.125, -0.02), (0.800, -0.02), (0.210, 0.141)], [(2, 0), (1, 2)]),
}
BAND = 0.045            # stripe zone: this far either side of a striped edge (fraction of width)
DARK = 0.60             # stripe ink is darker than this (grey 0-1); closed into whole stripes


def red_stripes(img, toned, poly):
    """per striped edge: dark ink near the edge, minus the long lines that run along it (the envelope outline),
    closed into whole stripes, small specks dropped."""
    h, w = img.shape[:2]
    corners, edges = poly
    pts = np.array([(x * w, y * h) for x, y in corners], np.float32)
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255
    inside = np.zeros((h, w), np.uint8); cv2.fillPoly(inside, [np.round(pts).astype(np.int32)], 1)
    inside = cv2.dilate(inside, np.ones((int(0.008 * w) | 1,) * 2, np.uint8))
    dark = (g < DARK).astype(np.uint8)
    blob = np.zeros((h, w), np.uint8)
    for i, j in edges:
        zone = np.zeros((h, w), np.uint8)
        p0, p1 = pts[i], pts[j]
        cv2.line(zone, tuple(np.round(p0).astype(int)), tuple(np.round(p1).astype(int)), 1, int(2 * BAND * w))
        zone &= inside
        d = dark & zone
        L = 45; ang = np.arctan2(p1[1] - p0[1], p1[0] - p0[0])       # a line kernel along the edge finds the outline
        k = np.zeros((L, L), np.uint8)
        c = L // 2; dx, dy = np.cos(ang) * c, np.sin(ang) * c
        cv2.line(k, (int(round(c - dx)), int(round(c - dy))), (int(round(c + dx)), int(round(c + dy))), 1, 1)
        outline = cv2.dilate(cv2.morphologyEx(d, cv2.MORPH_OPEN, k), np.ones((5, 5), np.uint8))
        st_ = d & (1 - outline)
        st_ = cv2.morphologyEx(st_, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)) & zone & (1 - outline)
        blob |= st_
    n, lab, st, _ = cv2.connectedComponentsWithStats(blob, connectivity=8)
    keep = np.zeros(n, bool)
    for i in range(1, n):
        keep[i] = st[i, 4] > 4e-5 * w * w and max(st[i, 2], st[i, 3]) < 0.06 * w
    blob = keep[lab].astype(np.uint8)
    m = cv2.GaussianBlur(blob.astype(np.float32), (0, 0), 1.0)[..., None]
    red = RED[None, None, :] * (0.8 + 0.9 * g[..., None])          # dark ink -> deep red, light -> lighter red
    out = toned.astype(np.float32) * (1 - m) + red * m
    return np.clip(out, 0, 255).astype(np.uint8), m[..., 0]


keys = sys.argv[1:] or sorted(os.path.basename(p)[:3] for p in glob.glob(f'{ROOT}/src/S??.png'))
os.makedirs(f'{ROOT}/plates', exist_ok=True); os.makedirs(f'{ROOT}/test', exist_ok=True)
for k in keys:
    img = cv2.imread(f'{ROOT}/src/{k}.png')
    if k in CROPX:
        a, b = CROPX[k]; w = img.shape[1]
        img = img[:, int(a * w):int(b * w)].copy()
    toned, _ = tone(img)
    if k in ENVELOPE:
        toned, m = red_stripes(img, toned, ENVELOPE[k])
        ys, xs = np.nonzero(m > 0.3)
        if len(xs):
            x0, x1, y0, y1 = max(xs.min() - 40, 0), xs.max() + 40, max(ys.min() - 40, 0), ys.max() + 40
            cv2.imwrite(f'{ROOT}/test/red_{k}.jpg', toned[y0:y1, x0:x1], [cv2.IMWRITE_JPEG_QUALITY, 85])
    cv2.imwrite(f'{ROOT}/plates/{k}.png', toned)
    cv2.imwrite(f'{ROOT}/plates/{k}_paper.png', (paper_mask(img) * 255).astype(np.uint8))
    print('plate', k, img.shape[1], 'x', img.shape[0], flush=True)
