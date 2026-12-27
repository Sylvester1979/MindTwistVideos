"""The sun in the air of the carriage, added after the render from the depth of every pixel: march along each ray and gather the light where the sun comes through the panes.
haze, motes, steam, write (rgb, z, cam, t, ...) : rgb float 0-255, z metres, cam = 13 numbers of cam.f32 (scaled to this width). t moves the dust.
motes: grains that light up as they drift through the beam · steam: over a cup · write: letters on a wall, hidden by whatever stands before them"""
import numpy as np, cv2
SUN = np.float32((.42, -.80, -.42)); WY, PANES, ROWS = 2.88, ((.565, 1.335), (2.545, 3.315)), ((.94, 1.31), (1.37, 1.70))
def st(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def sun(x, y, z):                                       # how much of the sun reaches a point: 0..1, the edge softer the farther from the glass
    t = (WY - y) / -SUN[1]; X, Z = x - SUN[0] * t, z - SUN[2] * t; e = .012 + .02 * np.maximum(t, 0); box = lambda q, a, b: st(a - e, a + e, q) * (1 - st(b - e, b + e, q)); return sum(box(Z, *r) for r in ROWS) * sum(box(X, *p) for p in PANES) * (t > 0)
def haze(img, z, cam, t=0., amount=1., n=44, q=3, seed=5):
    H, W = z.shape; h, w = H // q, W // q; zz = cv2.resize(z, (w, h), interpolation=cv2.INTER_NEAREST); o, r, u, f, k = cam[:3], cam[3:6], cam[6:9], cam[9:12], cam[12]; X, Y = np.meshgrid((np.arange(w) + .5) * q - W / 2, H / 2 - (np.arange(h) + .5) * q); d = f + (X / k)[..., None] * r + (Y / k)[..., None] * u; ln = np.linalg.norm(d, axis=2)
    acc = np.zeros((h, w), np.float32); far = np.minimum(zz, 5.); rng = np.random.default_rng(seed); j = rng.random((h, w)).astype(np.float32)
    for i in range(n):
        s = far * (i + j) / n; p = o + d * s[..., None]; a = sun(p[..., 0], p[..., 1], p[..., 2]); c = p * 4.2 + (0, .10 * t, .05 * t); m = .72 + .28 * np.sin(c[..., 0] * 1.9 + 2 * np.sin(c[..., 2] + .3 * t)) * np.sin(c[..., 1] * 1.3 + 1.7 * np.sin(c[..., 0] * .8 - .2 * t)); acc += (a * m * far * ln / n).astype(np.float32)
    acc = cv2.GaussianBlur(acc, (0, 0), 2.2); acc = cv2.resize(acc, (W, H), interpolation=cv2.INTER_CUBIC); lin = (np.clip(img, 0, 255) / 255) ** 2.2; lin = lin + acc[..., None] * np.float32((1., .80, .56)) * .085 * amount; return np.clip(lin / (1 + .12 * lin), 0, 1) ** (1 / 2.2) * 255

def lin(q): return (np.clip(q, 0, 255) / 255) ** 2.2
def back(q): return np.clip(q, 0, 1) ** (1 / 2.2) * 255
_R = np.random.default_rng(11); _M = np.float32(_R.uniform((.35, .9, .80), (4.2, 2.88, 1.75), (2600, 3))); _Q = _R.uniform(0, 6.28, (2600, 6)).astype(np.float32); _B = _R.random(2600).astype(np.float32) ** 3
def motes(img, z, cam, t, amount=1.):
    H, W = z.shape; o, r, u, f, k = cam[:3], cam[3:6], cam[6:9], cam[9:12], cam[12]; w = np.float32((.31, .23, .19)); p = _M + .05 * np.sin(_Q[:, :3] + w * t) + .015 * np.sin(_Q[:, 3:] + 2.3 * w * t) - np.float32((0, 0, .006)) * t; q = p - o; d = q @ f; ok = d > .35; p, q, d, b = p[ok], q[ok], d[ok], _B[ok]; x, y = W / 2 + q @ r / d * k, H / 2 - q @ u / d * k; ok = (x > 6) & (y > 6) & (x < W - 7) & (y < H - 7); p, d, b, x, y = p[ok], d[ok], b[ok], x[ok], y[ok]; X, Y = x.astype(int), y.astype(int); s = sun(p[:, 0], p[:, 1], p[:, 2]) * (d < z[Y, X]) * (.25 + b) * amount; ok = s > .02; acc = np.zeros((H, W), np.float32); u_ = max(1., W / 720); rad = np.clip(.0011 * k / d[ok], .7 * u_, 1.6 * u_); n_ = int(np.ceil(3 * u_))      # as large in the picture at every size
    for j in range(-n_, n_ + 1):
        for i in range(-n_, n_ + 1): g = np.exp(-((X[ok] + i + .5 - x[ok]) ** 2 + (Y[ok] + j + .5 - y[ok]) ** 2) / rad ** 2); np.add.at(acc, (Y[ok] + j, X[ok] + i), s[ok] * g)
    return back(lin(img) + acc[..., None] * np.float32((1., .82, .58)) * .55)
def _tile(n=512):
    g = np.random.default_rng(3); F = np.fft.fft2(g.normal(size=(n, n))); k = np.hypot(np.fft.fftfreq(n)[:, None], np.fft.fftfreq(n)[None]) * n; q = np.real(np.fft.ifft2(F / np.maximum(k, 3) ** 1.7 * (k > 0))); return ((q - q.mean()) / q.std()).astype(np.float32)
_T = _tile()
def tap(a, b): return cv2.remap(_T, (a * 512 % 512).astype(np.float32), (b * 512 % 512).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
def steam(img, z, cam, t, cup, amount=1., top=.822, seed=0, blur=0.):
    H, W = z.shape; o, r, u, f, k = cam[:3], cam[3:6], cam[6:9], cam[9:12], cam[12]; c = np.float32((*cup, top)); n = np.float32((f[0], f[1], 0)); n /= np.linalg.norm(n); s_ = np.float32((-n[1], n[0], 0)) * np.sign(np.dot((-n[1], n[0], 0), r)); q = c - o; d = q @ f
    if d < .1: return img
    cx, cy, m = W / 2 + q @ r / d * k, H / 2 - q @ u / d * k, k / d; x0, x1, y0, y1 = [int(v) for v in (max(0, cx - .11 * m), min(W, cx + .11 * m), max(0, cy - .34 * m), min(H, cy + .02 * m))]
    if x1 - x0 < 4 or y1 - y0 < 4: return img
    X, Y = np.meshgrid(np.arange(x0, x1) + .5 - W / 2, H / 2 - np.arange(y0, y1) - .5); D = f + (X / k)[..., None] * r + (Y / k)[..., None] * u; S = (q @ n) / (D @ n); P = o + D * S[..., None]; U, V = ((P - c) @ s_).astype(np.float32), (P[..., 2] - c[2]).astype(np.float32); v = np.maximum(V, 0); a = np.zeros_like(U); E = 1 - st(.075, .108, np.abs(U))
    U = U + .015 * (v / .15) * tap(v * 1.1 - t * .060 + seed * .37, v * 0 + .13 + t * .013) + .010 * (v / .1) * tap(U * 1.5 + .4, v * 1.6 - t * .12 + seed * .21)          # the air takes it to one side and the other, more the higher it is
    for i, (x, w, g) in enumerate(((-.010, .010, 1.), (.012, .008, .8), (.001, .014, .6))): b = w + .075 * v; a += g * np.exp(-((U - x) / b) ** 2) * w / b * 1.6 * np.clip(.55 + .55 * tap(U * 2.2 + .31 * i + seed * .1, v * 1.4 - t * .13 + .17 * i), 0, 1.6)
    a *= st(-.004, .018, V) * (1 - st(.12, .31, V)) * np.clip((z[y0:y1, x0:x1] - S * 1.0) / .02, 0, 1) * E; a = cv2.GaussianBlur(a, (0, 0), max(.6, blur)); L = .10 + 1.0 * sun(P[..., 0], P[..., 1], P[..., 2]); al = np.clip(a * .42 * amount, 0, .8)[..., None]; img = np.array(img, np.float32); e = lin(img[y0:y1, x0:x1]); img[y0:y1, x0:x1] = back(e * (1 - al * .55) + al * L[..., None] * np.float32((1., .93, .84))); return img
# the walls of the two rooms: a point on it, the way the letters run, the way down. E behind Hitler, W the windows, N behind Ryti and Keitel, D the door, F the carpet, C the pale upper wall over the windows, P the glass of the windows, G behind the machine. Fourth: how far in front of that plane a thing must stand to hide the letters
WALLS = dict(E=((.006, 0, 0), (0, 1, 0), (0, 0, -1), .03), W=((0, 2.873, 0), (1, 0, 0), (0, 0, -1), .03), C=((0, 2.845, 0), (1, 0, 0), (0, 0, -1), .12), P=((0, 2.895, 0), (1, 0, 0), (0, 0, -1), .03), N=((0, .04, 0), (-1, 0, 0), (0, 0, -1)), D=((4.89, 0, 0), (0, -1, 0), (0, 0, -1)), F=((0, 0, .03), (0, 1, 0), (1, 0, 0)), G=((0, 1.73, 0), (1, 0, 0), (0, 0, -1)))
GLASS = [(x0, x1, z0, z1) for x0, x1 in ((.565, 1.335), (2.545, 3.315)) for z0, z1 in ((.935, 1.440), (1.505, 1.695))]      # the four panes of the window side, between the oak bars (build.py: WIN, WZ0, WZ1)
def write(img, z, cam, mask, wall, a, b, width, k_=1., ink=False, glow=1., zf=0., ap=.012, glass=False):      # mask: 0-1 picture of the letters; a: where its left edge is on the wall (metres along the first axis that moves), b: its top (height, or x on the floor); so many metres wide. ink: dark paint, for the pale upper wall
    H, W = z.shape; O, U, V = (np.float32(q) for q in WALLS[wall][:3]); tol = (*WALLS[wall], .07)[3]; i, j = int(np.abs(U).argmax()), int(np.abs(V).argmax()); O = O.copy(); O[i], O[j] = a, b; N = np.cross(U, V); o, r, u, f, k = cam[:3], cam[3:6], cam[6:9], cam[9:12], cam[12]
    X, Y = np.meshgrid(np.arange(W) + .5 - W / 2, H / 2 - np.arange(H) - .5); D = f + (X / k)[..., None] * r + (Y / k)[..., None] * u; q = D @ N; S = ((O - o) @ N) / np.where(np.abs(q) < 1e-6, 1e-6, q); P = o + D * S[..., None] - O; m = mask.shape[1] / width
    m1 = mask if (g := m * np.median(np.abs(S)) / k / 2) < .7 else cv2.GaussianBlur(mask, (0, 0), float(min(g, 12)))      # small on the screen: no broken edges
    a = cv2.remap(m1, ((P @ U) * m).astype(np.float32), ((P @ V) * m).astype(np.float32), cv2.INTER_LINEAR, borderValue=0) * (S > 0)
    if zf > 0 and (a > .3).any(): c = .5 * ap * k * abs(1 / np.median(S[a > .3]) - 1 / zf); a = cv2.GaussianBlur(a, (0, 0), float(min(c, W / 330))) if c > .4 else a      # as soft as the wall it is on, but still to be read
    a = a * (z > S - tol); e = lin(img)
    if glass:                                            # sandblasted: the letters are matt glass, the wood behind them is a soft light without shapes; only on the panes, never on the bars
        x, h = o[0] + (D * S[..., None])[..., 0], o[2] + (D * S[..., None])[..., 2]; w = .0025; a = a * sum(st(x0, x0 + w, x) * (1 - st(x1 - w, x1, x)) * st(z0, z0 + w, h) * (1 - st(z1 - w, z1, h)) for x0, x1, z0, z1 in GLASS)
        out = (z > 8).astype(np.float32); s = W / 26; n = cv2.GaussianBlur(out, (0, 0), s)[..., None] + 1e-3; soft = cv2.GaussianBlur((e * out[..., None]).astype(np.float32), (0, 0), s) / n; g = np.random.default_rng(7).normal(0, 1, mask.shape).astype(np.float32); g = cv2.remap(cv2.GaussianBlur(g, (0, 0), 1.2) * 2.4, ((P @ U) * m).astype(np.float32), ((P @ V) * m).astype(np.float32), cv2.INTER_LINEAR, borderValue=0)
        rim = np.clip(a - cv2.GaussianBlur(a, (0, 0), W / 420), 0, 1); l = soft.mean(2, keepdims=True); f = (soft * .45 + l * .55) * 1.15 + np.float32((.93, 1., 1.03)) * .23 * glow; f = f * (1 + .05 * g[..., None]) + rim[..., None] * .22; a = a[..., None] * k_ * .86; return back(e * (1 - a) + a * f)
    a = a[..., None] * k_
    if ink: return back(e * (1 - a * (1 - np.float32((.10, .055, .035)))))
    l = cv2.GaussianBlur(e.mean(2).astype(np.float32), (0, 0), W / 60)[..., None]; return back(e * (1 - a) + a * np.float32((1., .88, .70)) * np.clip((.22 + 3.0 * l) * glow, 0, .95))
