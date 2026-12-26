"""Clay heads. The model's own head becomes a distance field, the beard is taken off and each man is modelled on it: hair, moustache, proportions.
head(who) -> V, F, tone (1 = the darker clay of hair and moustache) in the coordinates of man.py (x forward, y to his left)"""
import os, numpy as np
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter
E12 = os.environ.get('EP12', '/home/user/ep12') + '/'; SC, SHIFT, LIFT, Y0 = .70, .14, .092, -.0205; h = .0013; LO, HI = np.array((-.125, -.115, 1.075)), np.array((.150, .115, 1.445))
def st(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def band(x, a, b, s): return st(a - s, a + s, x) * (1 - st(b - s, b + s, x))
def field():
    c = E12 + 'base/headsdf.npz'
    if os.path.exists(c): return np.load(c)['d']
    q = np.load(E12 + 'base/raw.npz'); V = q['v'] * SC + (SHIFT, 0, 0); V[:, 2] += LIFT * st(.10, .42, V[:, 2]); F = q['f']; F = F[V[F][:, :, 2].min(1) > 1.04]; V[:, 1] -= Y0 * st(1.08, 1.19, V[:, 2]); a, b, c_ = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]; n = np.cross(b - a, c_ - a); P = np.concatenate([(a + b + c_) / 3, (a + b) / 2, (b + c_) / 2]); n = np.tile(n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12), (3, 1))
    g = [np.arange(l, u, h) for l, u in zip(LO, HI)]; X = np.stack(np.meshgrid(*g, indexing='ij'), -1).astype(np.float32); T = cKDTree(P); d, i = T.query(X.reshape(-1, 3), k=1, distance_upper_bound=.03, workers=4); ok = np.isfinite(d); D = np.full(len(d), np.nan, np.float32); s = ((X.reshape(-1, 3)[ok] - P[i[ok]]) * n[i[ok]]).sum(1); e = d[ok]; t = st(.002, .006, e); D[ok] = s * (1 - t) + np.sign(s) * e * t
    D = D.reshape(X.shape[:3]); core = ((X[..., 0] + .01) / .08) ** 2 + (X[..., 1] / .06) ** 2 + ((X[..., 2] - 1.30) / .10) ** 2 < 1; core |= (np.hypot(X[..., 0] + .03, X[..., 1]) < .03) & (X[..., 2] < 1.3); D = np.where(np.isnan(D), np.where(core, -.03, .03), D); np.savez(c, d=D); return D
MOUTH, NOSE, CHIN = 1.2400, 1.2625, 1.186
def head(who):
    from skimage.measure import marching_cubes
    D = field().copy(); x, y, z = np.meshgrid(*[np.arange(l, u, h, dtype=np.float32)[:n] for l, u, n in zip(LO, HI, D.shape)], indexing='ij'); front = st(.02, .05, x)
    # the beard comes off: melt the lower face, a little inwards, then a mouth
    G = gaussian_filter(D, .0042 / h); m = front * band(z, CHIN - .012, NOSE - .003, .005) * (1 - st(.046, .062, np.abs(y))); D = D * (1 - m) + (G + .0012) * m; zc = MOUTH - .10 * np.abs(y) - 1.2 * y * y; ay = np.abs(y); w = 1 - st(.018, .027, ay)
    D -= front * w * (.0024 * np.exp(-((z - zc - .0052) / .0036) ** 2) + .0034 * np.exp(-((z - zc + .0060) / .0044) ** 2)); D += front * (1 - st(.022, .029, ay)) * .0042 * np.exp(-((z - zc) / .0014) ** 2); D += front * .0022 * np.exp(-((z - MOUTH + .0165) / .005) ** 2) * (1 - st(.010, .024, ay)); D -= front * .0030 * np.exp(-((z - 1.203) / .011) ** 2 - (y / .017) ** 2)
    lines = lambda u, f, a: a * np.sin(u * f + 2.2 * np.sin(u * f * .31 + z * 90)); tone = np.zeros_like(D)
    def flat(c, r, k=.004):                                              # cut the quiff down to this skull
        nonlocal D; q = [(a - b) for a, b in zip((x, y, z), c)]; e = sum(np.abs(a / b) ** 2.7 for a, b in zip(q, r)) ** (1 / 2.7); E = (e - 1) * min(r); m = st(1.330, 1.372, z); t = np.clip(.5 + .5 * (E - D) / k, 0, 1); D = D * (1 - m) + (D + (E - D) * t + k * t * (1 - t)) * m
    def brush(w_, z0, z1, thick):                                        # a moustache of its own clay, laid on the lip under the nose
        nonlocal D; j = int(round(-LO[1] / h)); xs = []
        for zz in np.arange(z0, z1, h): c = D[:, j, int(round((zz - LO[2]) / h))]; k = np.nonzero(c < 0)[0].max(); xs.append(x[k, 0, 0])
        xs = np.percentile(xs[:-3], 40); q = np.stack([np.abs(x - (xs - .004 - 9 * y * y)) - (thick + .004 - .0022 + lines(y, 1300, .0005)), ay - (w_(z) - .0022), np.abs(z - (z0 + z1) / 2) - ((z1 - z0) / 2 - .0022)], 0); B = np.linalg.norm(np.maximum(q, 0), axis=0) + np.minimum(q.max(0), 0) - .0022; D = np.minimum(D, B); tone[B < .0022] = 1
    if who == 'h':
        flat((-.008, 0, 1.315), (.106, .078, .100)); fr = st(.03, .06, x); lo = 1.392 - .60 * (y + .034) - 3.5 * np.maximum(y - .03, 0) ** 1.0 * .12; lo = np.where(y < -.034, 1.396, lo); edge = st(-.0025, .0030, z - lo) * (1 - st(.066, .078, y)); fringe = edge * fr; cap = np.maximum(edge * fr, 1 - st(.02, .06, x)) * st(1.318, 1.345, z + .25 * (x < .0) * 0)
        u = z * .80 + y * .62; D -= cap * (.0052 + lines(u, 620, .0011)) * st(-.05, .03, x + .06); D += .0026 * np.exp(-((y + .036) / .0028) ** 2) * st(1.372, 1.385, z) * st(-.045, -.02, x)          # the parting, on his right
        brush(lambda z_: .0150 + .16 * (NOSE - z_), MOUTH + .0052, NOSE - .0012, .0058)
        D -= front * .0016 * np.exp(-((z - 1.272) / .010) ** 2 - ((ay - .034) / .010) ** 2)
    if who == 'm':
        flat((-.012, 0, 1.312), (.104, .074, .104)); back = 1 - st(.030, .056, x - .55 * np.maximum(1.372 - z, 0)); D -= back * st(1.32, 1.375, z) * (.0025 + lines(y, 720, .0009)); t = np.clip(ay / .031, 0, 1); zm = NOSE - .0095 - .0062 * t ** 1.4 + .0045 * st(.75, 1, t); th = .0072 * (1 - t ** 3) + .0012; D -= front * (1 - st(.029, .033, ay)) * .0088 * (1 - .45 * t) * np.exp(-(np.abs(z - zm) / th) ** 4) * (1 + .10 * np.sin(y * 1500 + z * 700)); D += front * .0012 * np.exp(-(y / .0018) ** 2) * band(z, zm - .006, zm + .006, .002)
        D += .0030 * st(.02, .05, x) * np.exp(-((z - 1.248) / .016) ** 2 - ((ay - .050) / .012) ** 2); D += front * .0016 * np.exp(-(((ay - .021 - .55 * (1.262 - z)) / .0026) ** 2)) * band(z, 1.236, 1.268, .005)
        for zf in (1.345, 1.357, 1.369): D += st(.05, .08, x) * .0010 * np.exp(-((z - zf - 1.5 * y * y) / .0016) ** 2) * (1 - st(.03, .05, ay))
    if who == 'r':
        flat((-.010, 0, 1.312), (.105, .076, .102)); back = 1 - st(.036, .050, x - .75 * np.maximum(1.380 - z, 0) + .22 * ay); D -= back * st(1.31, 1.37, z) * (.0034 + lines(z * .4 + y, 700, .0008)); D += .0020 * st(.02, .05, x) * np.exp(-((z - 1.246) / .018) ** 2 - ((ay - .052) / .012) ** 2)
    if who == 'k':
        flat((-.010, 0, 1.312), (.105, .079, .101)); back = 1 - st(.040, .054, x - .5 * np.maximum(1.372 - z, 0) + .5 * np.maximum(ay - .02, 0)); D -= back * st(1.32, 1.375, z) * (.0040 + lines(y + .3 * z, 700, .0009)); t = np.clip(ay / .026, 0, 1); zm = NOSE - .0100 - .0030 * t ** 2; D -= front * (1 - st(.0245, .0275, ay)) * .0082 * np.exp(-(np.abs(z - zm) / (.0066 - .0016 * t)) ** 4) * (1 + .10 * np.sin(y * 1500)); D -= front * .0022 * np.exp(-((z - 1.222) / .016) ** 2 - ((ay - .048) / .014) ** 2)
    # below the collar line only a plain neck, so that shirt and tunic close round it
    def cap(a, b, ra, rb): a, b = np.array(a), np.array(b); u = b - a; t = np.clip(((x - a[0]) * u[0] + (y - a[1]) * u[1] + (z - a[2]) * u[2]) / (u @ u), 0, 1); return np.sqrt((x - a[0] - t * u[0]) ** 2 + (y - a[1] - t * u[1]) ** 2 + (z - a[2] - t * u[2]) ** 2) - (ra + (rb - ra) * t)
    N = np.minimum(cap((-.046, 0, 1.12), (-.030, 0, 1.235), .060, .055), cap(*(((-.062, 0, 1.06), (-.055, 0, 1.15), .092, .068) if who in 'hr' else ((-.056, 0, 1.05), (-.050, 0, 1.13), .078, .058))))
    if who in 'hr': N = np.minimum(N, cap((-.046, 0, 1.10), (-.040, 0, 1.168), .074, .067)); N = np.minimum(N, cap((-.072, 0, 1.10), (-.064, 0, 1.178), .080, .064)); e = np.sqrt(((x + .055) / .072) ** 2 + (y / .105) ** 2 + ((z - 1.092) / .062) ** 2); N = np.minimum(N, (e - 1) * .062)      # shoulders of clay inside the open collar
    t = np.clip(.5 + .5 * (N - D) / .014, 0, 1); D = N + (D - N) * t - .014 * t * (1 - t); P = (1.258 - .72 * (x + .09) - z) * .81; Q = np.minimum(N, P); t = np.clip(.5 - .5 * (Q - D) / .016, 0, 1); D = Q * (1 - t) + D * t + .016 * t * (1 - t); low = 1 - st(.012, .030, np.abs(P)); D = D * (1 - low) + gaussian_filter(D, 2.5) * low
    def line(x_, a, b):                                                  # hair: a hairline with temples and a sideburn before the ear, lower at the nape, its edge a little uneven
        X = np.interp(z, (1.285, 1.305, 1.330, 1.352, 1.375, 1.400), (.012, .017, .034, .029, .040, .054)) + x_ - .046 + .0016 * np.sin(z * 900 + y * 500) * np.sin(z * 370); Z = np.interp(x, (-.10, -.055, -.022, -.004, .010, .030), (1.252, 1.262, 1.296, 1.322, 1.300, 1.296)) + .0014 * np.sin(x * 800 + y * 300); return st(-.0045, .0045, X - x) * st(-.005, .007, z - Z)
    if who == 'h': tone = np.maximum(tone, np.maximum(fringe, line(.046 - .9 * np.maximum(ay - .058, 0) * 0, 1.300, 1.330)))
    if who == 'm': tone = np.maximum(tone, np.maximum(.8 * line(.040, 1.305, 1.335), front * (1 - st(.029, .033, ay)) * np.exp(-(np.abs(z - zm) / (th * 1.1)) ** 6)))
    if who == 'r': tone = np.maximum(tone, line(.045, 1.300, 1.330))
    if who == 'k': tone = np.maximum(tone, np.maximum(line(.044, 1.300, 1.330), front * (1 - st(.0245, .0275, ay)) * np.exp(-(np.abs(z - zm) / .0068) ** 6)))
    tone = np.maximum(tone, .75 * st(.03, .05, x) * band(ay, .013, .046, .004) * np.exp(-((z - 1.3185 - .10 * (ay - .03) + 6 * (ay - .03) ** 2) / .0042) ** 2)); tone = gaussian_filter(tone, .8)
    V, F, *_ = marching_cubes(gaussian_filter(D, .75), 0., spacing=(h,) * 3); V = V + LO; F = F[:, ::-1]; c = V[F].mean(1); n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); top = c[:, 2] > 1.3
    if (n[top] * (c[top] - (0, 0, 1.3))).sum() < 0: F = F[:, ::-1]
    F = F[V[F][:, :, 2].min(1) > 1.082]; from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components as cc; e = np.concatenate([F[:, :2], F[:, 1:]]); l = cc(coo_matrix((np.ones(len(e)), e.T), (len(V),) * 2))[1]; F = F[l[F[:, 0]] == np.bincount(l[F[:, 0]]).argmax()]; i = np.unique(F); r = np.full(len(V), -1); r[i] = np.arange(len(i)); V, F = V[i], r[F]; from scipy.ndimage import map_coordinates; tn = map_coordinates(tone, ((V - LO) / h).T, order=1, mode='nearest')
    s = dict(h=(1., 1., 1.), m=(1., .93, 1.045), r=(.97, .90, 1.03), k=(1.01, 1.05, 1.0))[who]; q = st(1.14, 1.22, V[:, 2]); O = np.array((-.03, 0, 1.18)); V = V * (1 - q[:, None]) + ((V - O) * s + O) * q[:, None]; return V, F, tn
