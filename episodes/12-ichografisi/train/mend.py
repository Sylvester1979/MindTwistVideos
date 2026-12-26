"""Small repairs on a finished man, before he goes to the scene: a tie knot modelled as one lump of clay, and clay pressed in where neck and collar left a black gap.
python mend.py h r   (rewrites fig/<who>.pkl, keeps the first as .old; man.py calls mend() itself)"""
import sys, os, pickle, numpy as np
def st(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def tris(F): return np.array([t for f in F for t in ((f[0], f[i], f[i + 1]) for i in range(1, len(f) - 1))])
def knot(K, B, h=.0009):                                 # K: the old flat patch, B: the blade under it -> a four-in-hand: a wedge, fuller at the top, with one soft fold across
    from skimage.measure import marching_cubes
    c = K.mean(0); d = B[B[:, 2] > B[:, 2].max() - .02].mean(0) - c; d /= np.linalg.norm(d); w, E = np.linalg.eigh(np.cov((K - c).T)); s = np.cross(d, (1., 0, 0)); s /= np.linalg.norm(s); n = np.cross(s, d); n *= np.sign(n[0]); lo, hi = ((K - c) @ d).min(), ((K - c) @ d).max(); L = (hi - lo) / 2 + .003; m = (hi + lo) / 2
    g = np.arange(-.034, .034, h); X, Y, Z = np.meshgrid(g, g, g, indexing='ij')                     # X across, Y down, Z out
    u = (Y - m) / L; wd = .0185 - .0062 * st(-1, 1, u); dp = .0125 - .0030 * st(-.6, 1, u); r = (np.abs(X / wd) ** 2.6 + np.abs(Z / dp) ** 2.2) ** (1 / 2.4); D = np.maximum((r - 1) * .011, (np.abs(u) - 1) * L); k = .007; a, b = (r - 1) * .011, (np.abs(u) - 1) * L; t = np.clip(.5 + .5 * (a - b) / k, 0, 1); D = b + (a - b) * t + k * t * (1 - t)
    q = X * .80 + (Y - m) * .60 + .002; D += st(0, .006, Z) * (.0016 * np.exp(-(q / .0016) ** 2) - .0012 * st(.0, .004, q) * (1 - st(.004, .016, q)))
    V, F, *_ = marching_cubes(D, 0., spacing=(h,) * 3); V = V + g[0]; V = c + V[:, :1] * s + V[:, 1:2] * d + V[:, 2:] * n + n * .001; f = V[F]; vol = (np.cross(f[:, 0] - c, f[:, 1] - c) * (f[:, 2] - c)).sum(); return V, (F if vol > 0 else F[:, ::-1]).tolist()
def lump(L, r=.030, front=.076, up=.082, low=.006):                         # clay pressed between neck and collar, in the front too (man.pack only does the back)
    import re; src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'man.py')).read(); src = src[src.index('def pack('):src.index('def mirror(')].replace('e = np.minimum(e, c[0] + .022 - q[..., 0])', 'e = np.minimum(e, c[0] + %f - q[..., 0]); e = np.minimum(e, .9 * (c[2] + %f - .42 * (q[..., 0] - c[0]) - q[..., 2])); e = np.minimum(e, q[..., 2] - c[2] + %f + np.maximum(0, .062 - (q[..., 0] - c[0])) * 1.2)' % (front, up, low)).replace('gaussian_filter(e, 1.6)', 'gaussian_filter(e, 2.6)'); G = {'np': np}; exec(src, G); fi = next(np.asarray(V) for n, m, V, F in L if n == 'fill'); lo, hi = fi.min(0), fi.max(0); c = np.array((lo[0] + .13, (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2))
    return G['pack']([(np.asarray(V, float), tris(F)) for n, m, V, F in L if n in ('jacket', 'shirt', 'head')], c, r)
def mend(L, who):
    P = {n: (V, F) for n, m, V, F in L if n in ('blade', 'head')}; out = []
    for n, m, V, F in L:
        if n == 'knot' and len(V) < 500: V, F = knot(np.asarray(V, float), np.asarray(P['blade'][0], float))
        out.append((n, m, np.asarray(V, np.float32), F))
    if 'blade' in P: v, f = lump(out) if who == 'h' else lump(out, front=.050, up=.062, low=1); out.append(('fill2', 'cloth', np.asarray(v, np.float32), f.tolist()))
    return out
if __name__ == '__main__':
    for w in sys.argv[1:]:
        p = os.environ.get('EP12', '/home/user/ep12') + '/fig/%s.pkl' % w; q = p + '.old' if os.path.exists(p + '.old') else p; L = pickle.load(open(q, 'rb')); pickle.dump(L, open(p + '.old', 'wb')); L = mend(L, w); pickle.dump(L, open(p, 'wb')); print(w, [(n, len(V)) for n, _, V, _ in L if n in ('knot', 'shirt')])
