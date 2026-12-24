"""soft solids as distance fields (used for shoes and boots)"""
try: import openvdb as vdb
except ImportError:
    try: import pyopenvdb as vdb
    except ImportError: vdb = None                                       # the pip build of Blender has none: marching cubes instead
def _u(q): return q / np.linalg.norm(q)
class Clay:
    def __init__(s, lo, hi, h=.0035):
        s.lo, s.h = np.array(lo, np.float32), h; s.n = np.ceil((np.array(hi) - lo) / h).astype(int); s.D = np.full(s.n, .2, np.float32); s.M = None
    def frame(s, R=None, o=None): s.M = None if R is None else (np.asarray(R, np.float32), np.asarray(o, np.float32)); return s
    def w(s, p): p = np.asarray(p, np.float32); return p if s.M is None else s.M[0] @ (p - s.M[1]) + s.M[1]
    def _box(s, c, r):
        a = np.clip(np.floor((c - r - s.lo) / s.h).astype(int), 0, s.n); b = np.clip(np.ceil((c + r - s.lo) / s.h).astype(int) + 1, 0, s.n)
        if (b <= a).any(): return None, None
        sl = tuple(slice(i, j) for i, j in zip(a, b)); g = np.stack(np.meshgrid(*[np.arange(i, j, dtype=np.float32) * s.h + l for i, j, l in zip(a, b, s.lo)], indexing='ij'), -1); return sl, g
    def _put(s, sl, d, k, op):
        D = s.D[sl]
        if op == '+': q = np.clip(.5 + .5 * (D - d) / k, 0, 1); s.D[sl] = D * (1 - q) + d * q - k * q * (1 - q)
        else: q = np.clip(.5 - .5 * (D + d) / k, 0, 1); s.D[sl] = D * (1 - q) - d * q + k * q * (1 - q)
    def cone(s, a, b, ra, rb, k=.02, flat=(1, 1, 1), op='+', end=None):            # capsule with two radii, optionally squashed
        a, b = s.w(a), s.w(b); f = np.array(flat, np.float32); m = max(ra, rb) * max(1, *f) + 3 * k + .02; c = (a + b) / 2; sl, g = s._box(c, np.abs(b - a) / 2 + m)
        if sl is None: return s
        p = (g - a) / f; ba = (b - a) / f; t = np.clip((p @ ba) / max(1e-9, ba @ ba), 0, 1); d = np.linalg.norm(p - t[..., None] * ba, axis=-1) - (ra + (rb - ra) * t); d = d * f.min(); d = d if end is None else np.maximum(d, (g - np.asarray(end[0], np.float32)) @ np.asarray(end[1], np.float32)); s._put(sl, d, k, op); return s
    def ell(s, c, r, k=.02, op='+', R=None):
        c = s.w(c); r = np.array(r, np.float32); sl, g = s._box(c, np.full(3, r.max() + 3 * k + .02))
        if sl is None: return s
        Q = (np.eye(3, dtype=np.float32) if s.M is None else s.M[0]) @ (np.eye(3, dtype=np.float32) if R is None else R); p = (g - c) @ Q; k0 = np.linalg.norm(p / r, axis=-1); k1 = np.linalg.norm(p / (r * r), axis=-1); s._put(sl, k0 * (k0 - 1) / np.maximum(k1, 1e-6), k, op); return s
    def slab(s, c, r, e=.006, k=.008, op='+', R=None):                   # rounded box
        c = s.w(c); r = np.array(r, np.float32); sl, g = s._box(c, np.full(3, np.linalg.norm(r) + 3 * k + .02))
        if sl is None: return s
        Q = (np.eye(3, dtype=np.float32) if s.M is None else s.M[0]) @ (np.eye(3, dtype=np.float32) if R is None else R); q = np.abs((g - c) @ Q) - (r - e); s._put(sl, np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - e, k, op); return s
    def grid(s): return np.stack(np.meshgrid(*[np.arange(n, dtype=np.float32) * s.h + l for n, l in zip(s.n, s.lo)], indexing='ij'), -1)
    def relief(s, fn, h, xmin=None, deep=.045):                              # raise (or cut) the surface where fn(points) is 1: cloth lies on the body
        near = np.abs(s.D) < (deep if s.M is None else min(deep, .018)); g = s.grid()[near]
        if xmin is not None: k = g[:, 0] > xmin(g) if callable(xmin) else g[:, 0] > xmin
        else: k = np.ones(len(g), bool)
        if s.M is not None: g = (g - s.M[1]) @ s.M[0] + s.M[1]
        d = np.zeros(len(g), np.float32); d[k] = h * fn(g[k]); s.D[near] -= d; return s
    def surf(s, y, z, x0=.6):                                                # front surface at (y, z)
        j, k = int(round((y - s.lo[1]) / s.h)), int(round((z - s.lo[2]) / s.h)); c = s.D[:, j, k]; i = np.where(c < 0)[0]; i = i[i * s.h + s.lo[0] < x0]; return float(i.max() * s.h + s.lo[0]) if len(i) else 0.
    def solid(s, P, T, cut, k):                                              # closed mesh (clay coordinates) joined to the clay where cut(points) is negative
        P = np.asarray(P, np.float64); pad = int(max(7, round(.022 / s.h))) + 1; a = np.clip(np.floor((P.min(0) - s.lo) / s.h).astype(int) - pad, 0, s.n); b = np.clip(np.ceil((P.max(0) - s.lo) / s.h).astype(int) + pad, 0, s.n)
        g = vdb.FloatGrid.createLevelSetFromPolygons(((P - s.lo) / s.h - a).astype(np.float32), triangles=T.astype(np.uint32), transform=vdb.createLinearTransform(1.0), halfWidth=float(max(7, round(.022 / s.h)))); d = np.full(b - a, float(max(7, round(.022 / s.h))), np.float32); g.copyToArray(d); d *= s.h
        sl = tuple(slice(i, j) for i, j in zip(a, b)); q = np.stack(np.meshgrid(*[np.arange(i, j, dtype=np.float32) * s.h + l for i, j, l in zip(a, b, s.lo)], indexing='ij'), -1); s._put(sl, np.maximum(d, cut(q)), k, '+'); return s
    def mesh(s):
        if vdb is None: from skimage.measure import marching_cubes; v, t, *_ = marching_cubes(s.D, 0.); return v * s.h + s.lo, np.c_[t, t[:, 2]].astype(int)
        g = vdb.FloatGrid(); g.background = .2; g.copyFromArray(s.D); v, q = g.convertToQuads(0.0); return v * s.h + s.lo, q
