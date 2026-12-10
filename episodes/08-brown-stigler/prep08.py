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
OUTLINE = 0.0085        # half-width of the ink outline (fraction of width): the stripes start past it
BAND = 0.033            # stripes end this far inside the outline (fraction of width)
DARK = 0.60             # stripe ink is darker than this (grey 0-1); closed into whole stripes


def find_outline(g, p0, p1, search):
    """the envelope's ink outline near the rough edge p0-p1: the darkest straight line within ±search px, ±2.5°."""
    best = (9.0, p0, p1)
    mid, d = (p0 + p1) / 2, p1 - p0
    L = np.linalg.norm(d); u = d / L; nrm = np.array([-u[1], u[0]])
    ts = np.linspace(-0.4, 0.4, 600)[:, None]                         # central 80% of the edge (corners are messy)
    for a in np.radians(np.arange(-2.5, 2.51, 0.25)):
        ua = np.array([u[0] * np.cos(a) - u[1] * np.sin(a), u[0] * np.sin(a) + u[1] * np.cos(a)])
        na = np.array([-ua[1], ua[0]])
        for off in np.arange(-search, search + 1, 1.0):
            q = mid + na * off + ts * ua * L
            v = cv2.remap(g, q[:, 0].astype(np.float32)[None], q[:, 1].astype(np.float32)[None], cv2.INTER_LINEAR)
            m = float(v.mean())
            if m < best[0]:
                best = (m, mid + na * off - ua * L / 2, mid + na * off + ua * L / 2)
    return best[1], best[2]


def red_stripes(img, toned, poly):
    """stripes = dark ink in a strip just inside the envelope outline (found per edge), hatching closed into blocks."""
    h, w = img.shape[:2]
    corners, edges = poly
    pts = np.array([(x * w, y * h) for x, y in corners], np.float32)
    cen = pts.mean(0)
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255
    gs = cv2.GaussianBlur(g, (0, 0), 1.5)
    dark = (g < DARK).astype(np.uint8)
    inside = np.zeros((h, w), np.uint8); cv2.fillPoly(inside, [np.round(pts).astype(np.int32)], 1)
    inside = cv2.dilate(inside, np.ones((int(0.03 * w) | 1,) * 2, np.uint8))     # the rough outline, with room for error
    blob = np.zeros((h, w), np.uint8)
    for i, j in edges:
        q0, q1 = find_outline(gs, pts[i], pts[j], int(0.03 * w))
        u = (q1 - q0) / np.linalg.norm(q1 - q0); nrm = np.array([-u[1], u[0]])
        if np.dot(cen - (q0 + q1) / 2, nrm) < 0: nrm = -nrm                 # pointing into the envelope
        a0, a1 = OUTLINE * w, BAND * w
        e0, e1 = q0, q1                                                       # the edge itself, corner to corner
        quad = np.array([e0 + nrm * a0, e1 + nrm * a0, e1 + nrm * a1, e0 + nrm * a1])
        zone = np.zeros((h, w), np.uint8); cv2.fillPoly(zone, [np.round(quad).astype(np.int32)], 1)
        zone &= inside
        L = 61; c = L // 2; ang = np.arctan2(u[1], u[0])              # long lines along the edge are not stripes
        k = np.zeros((L, L), np.uint8)
        cv2.line(k, (int(round(c - np.cos(ang) * c)), int(round(c - np.sin(ang) * c))),
                 (int(round(c + np.cos(ang) * c)), int(round(c + np.sin(ang) * c))), 1, 1)
        along = cv2.dilate(cv2.morphologyEx(dark & zone, cv2.MORPH_OPEN, k), np.ones((3, 3), np.uint8))
        st_ = cv2.morphologyEx(dark & zone & (1 - along), cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)) & zone & (1 - along)
        st_ = cv2.morphologyEx(st_, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))   # thin dashes between the stripes stay black
        blob |= st_
    n, lab, st, _ = cv2.connectedComponentsWithStats(blob, connectivity=8)
    keep = np.zeros(n, bool)
    for i in range(1, n):
        keep[i] = st[i, 4] > 4e-5 * w * w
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
