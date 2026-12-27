"""A turned-down collar for the jacket of the 'h' figure: in the bought model it is torn at the nape and leaves a sharp tip standing out (user, 27/12, shot 15).
From a point inside the neck the outermost clay is measured in every direction, smoothed, and a skin with its own thickness and rounded edges is laid over it, tip and slit included.
python collar.py h.pkl   (rewrites the figure, keeps the one before as .torn)"""
import sys, os, pickle, numpy as np; from scipy.ndimage import gaussian_filter
O = np.array((.022, .012, 1.095)); AZ, EL = np.radians(np.linspace(62, 302, 361)), np.radians(np.linspace(2, 86, 253))
def measure(L):
    import bpy; from mathutils.bvhtree import BVHTree; from mathutils import Vector
    TR = [BVHTree.FromPolygons([Vector(v) for v in np.asarray(V, float).tolist()], F) for n, m, V, F in L if n in ('head', 'jacket', 'shirt', 'fill', 'fill2')]; R = np.zeros((len(EL), len(AZ)))
    for i, q in enumerate(EL):
        for j, p in enumerate(AZ):
            d = Vector((np.cos(p) * np.cos(q), np.sin(p) * np.cos(q), np.sin(q))); f = Vector(O) + d * .2
            for T in TR:
                h = T.ray_cast(f, -d, .2)
                if h[0]: R[i, j] = max(R[i, j], .2 - h[3])
    return R
def collar(R, A0=72, A1=293, thick=.0032):              # A0, A1: where it ends in front, on his left and on his right
    ad, ed = np.degrees(AZ), np.degrees(EL); soft = lambda x: gaussian_filter(np.interp(ad, *x), 14, mode='nearest'); rnd = lambda x, k: np.sqrt(np.clip(1 - (1 - np.clip(x / k, 0, 1)) ** 2, 0, 1))
    et, eb = soft(((62, 80, 105, 140, 180, 240, 275, 302), (50, 53, 57, 62, 65, 65, 61, 55))), soft(((62, 85, 115, 150, 210, 250, 280, 302), (43, 39, 34, 30, 30, 34, 39, 43))); M = R.copy()
    for j in range(len(AZ)): k = np.searchsorted(ed, et[j] + 1.5); M[k:, j] = np.minimum(M[k:, j], M[k - 1, j] + .0009 * (ed[k:] - ed[k - 1])); M[M[:, j] <= 0, j] = M[k - 1, j]      # above it the neck goes on: no ears, no jaw
    E = M.copy()
    for s in (4, 3, 2):
        for _ in range(14): E = np.maximum(gaussian_filter(E, (s, s * 2), mode='nearest'), M - .0004)
    E = gaussian_filter(E, (2.5, 5), mode='nearest'); V = []; nu, nv = len(AZ), 90; f = rnd(np.minimum(ad - A0, A1 - ad), 5)
    for v in np.linspace(0, 1, nv):
        q = eb + (et - eb) * v; r = np.array([np.interp(q[j], ed, E[:, j]) for j in range(nu)]); w = (et - eb) * np.pi / 180 * r; t = -.0035 + (thick + .0035) * np.minimum(rnd(w * v, .0040), rnd(w * (1 - v), .0055)); r = r - .030 + (t + .030) * f; q = np.radians(q)
        V.append(O + np.stack([r * np.cos(AZ) * np.cos(q), r * np.sin(AZ) * np.cos(q), r * np.sin(q)], 1))
    return np.vstack(V).astype(np.float32), [(i * nu + j, i * nu + j + 1, (i + 1) * nu + j + 1, (i + 1) * nu + j) for i in range(nv - 1) for j in range(nu - 1)]
if __name__ == '__main__':
    p = sys.argv[1]; L = [q for q in pickle.load(open(p, 'rb')) if q[0] != 'collar2']; pickle.dump(L, open(p + '.torn', 'wb')); L.append(('collar2', 'cloth', *collar(measure(L)))); pickle.dump(L, open(p, 'wb')); print('collar', len(L[-1][2]))
