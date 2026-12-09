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
BAND = 0.040            # stripe zone: this far either side of a striped edge, inside the envelope (fraction of width)
DARK = 0.60             # stripe ink is darker than this (grey 0-1); closed into whole stripes


def red_stripes(img, toned, poly):
    h, w = img.shape[:2]
    corners, edges = poly
    pts = np.array([(x * w, y * h) for x, y in corners], np.float32)
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255
    inside = np.zeros((h, w), np.uint8); cv2.fillPoly(inside, [np.round(pts).astype(np.int32)], 1)
    inside = cv2.dilate(inside, np.ones((int(0.01 * w) | 1,) * 2, np.uint8))
    zone = np.zeros((h, w), np.uint8)
    for i, j in edges:
        cv2.line(zone, tuple(np.round(pts[i]).astype(int)), tuple(np.round(pts[j]).astype(int)), 1, int(2 * BAND * w))
    band = (zone * inside).astype(np.float32)
    dark = ((g < DARK) * band).astype(np.uint8)
    closed = cv2.morphologyEx(dark, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)) * band.astype(np.uint8)  # hatching -> solid
    blob = cv2.morphologyEx(closed, cv2.MORPH_OPEN, np.ones((7, 7), np.uint8))   # drops the thin outline the stripes touch
    n, lab, st, _ = cv2.connectedComponentsWithStats(blob, connectivity=8)
    keep = np.zeros(n, bool)                       # stripes only: small compact blobs; the outline and shadows are long
    for i in range(1, n):
        bw, bh, area = st[i, 2], st[i, 3], st[i, 4]
        keep[i] = max(bw, bh) < 0.05 * w and area > 4e-5 * w * w
    blob = cv2.dilate(keep[lab].astype(np.uint8), np.ones((5, 5), np.uint8)) * closed   # back to the stripe edges, not past them
    m = cv2.GaussianBlur(blob.astype(np.float32), (0, 0), 1.0)[..., None]
    red = RED[None, None, :] * (0.8 + 0.9 * g[..., None])                                   # dark ink -> deep red, light -> lighter red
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
