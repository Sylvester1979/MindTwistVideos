"""The four men, moulded in the tape's own dust. Each is a solid built from soft shapes (signed distance), meshed, then covered with loose grains.
Runs inside build.py's namespace. Local frame: facing +x, y to his left, seat top at z = .50, metres."""
try: import openvdb as vdb
except ImportError: import pyopenvdb as vdb
_HB = '/home/user/ep12/hbm/'
def _head(who):                                                         # head frame: x forward, z up, chin near 0, crown near .22
    d = np.load(_HB + 'body.npz'); v = d['v'].astype(np.float32); x, y, z = -v[:, 1] - .045, v[:, 0].copy(), v[:, 2] - 1.465; T = d['t'][(z[d['t']] > -.16).all(1)] if False else d['t']
    jaw, face, wide, brow, nose = {'h': (1.00, 1.00, 1.02, .002, .004), 'm': (.94, 1.05, .97, .003, .006), 'r': (1.05, .97, 1.04, .001, .002), 'k': (1.10, 1.01, 1.04, .003, .003)}[who]
    st = lambda a, b, q: (lambda t: t * t * (3 - 2 * t))(np.clip((q - a) / (b - a), 0, 1)); lo = st(-.03, .0, z) * (1 - st(.03, .085, z)); y *= wide * (1 + (jaw - 1) * 1.3 * lo); x += brow * np.exp(-((z - .128) / .010) ** 2) * (x > .07) * np.exp(-(y / .05) ** 4)
    br, ck, sk = {'h': (.0045, .006, .003), 'm': (.0060, .000, .000), 'r': (.0030, .007, .004), 'k': (.0050, .007, .003)}[who]; x += br * np.exp(-(y / .0085) ** 2) * st(.070, .082, z) * (1 - st(.116, .134, z)) * (x > .06)
    y += np.sign(y) * ck * np.exp(-((z - .036) / .022) ** 2) * st(.0, .03, x) * st(.02, .045, np.abs(y)); x += sk * np.exp(-((z + .012) / .016) ** 2 - (y / .035) ** 2) * (x > .02)
    x += nose * np.exp(-((z - .080) / .016) ** 2 - (y / .013) ** 2) * (x > .09) if False else nose * np.exp(-((z - .078) / .011) ** 2 - (y / .012) ** 2) * (x > .085); y *= 1 + .16 * np.exp(-((z - .073) / .008) ** 2) * (np.abs(y) < .024) * (x > .085)
    x += 0 * np.exp(-((z - .080) / .016) ** 2 - (y / .013) ** 2) * (x > .09); z = np.where(z > -.02, (z + .02) * face - .02, z); return np.stack([x, y, z], 1), T
_HAND = np.load(_HB + 'hand.npz'); _HV, _HT = _HAND['v'].astype(np.float32), _HAND['t']
def _rot(yaw, pitch, roll=0): return np.array(Euler((roll, pitch, yaw), 'XYZ').to_matrix(), np.float32)
def _n3(p, f, s):                                                      # cheap smooth noise from sines
    a, b, c = p[..., 0] * f + s, p[..., 1] * f + 1.7 * s, p[..., 2] * f + 2.3 * s
    return (np.sin(a + 1.3 * np.sin(b * 1.1 + c)) + np.sin(b * 1.3 + 1.1 * np.sin(c * .9 + a)) + np.sin(c * 1.2 + 1.2 * np.sin(a * .8 + b))) / 3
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
        g = vdb.FloatGrid(); g.background = .2; g.copyFromArray(s.D); v, q = g.convertToQuads(0.0); return v * s.h + s.lo, q
def _st(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def _poly(P, e=.0035):                                                       # inside of a polygon in (y, z), soft edge; mirrored if y sign is given
    P = np.array(P, np.float32)
    def f(y, z):
        ins = np.zeros(len(y), bool); d = np.full(len(y), 9., np.float32); n = len(P)
        for i in range(n):
            a, b = P[i], P[(i + 1) % n]; c = ((a[1] > z) != (b[1] > z)); ins ^= c & (y < (b[0] - a[0]) * (z - a[1]) / (b[1] - a[1] + 1e-9) + a[0]); q = b - a; t = np.clip(((y - a[0]) * q[0] + (z - a[1]) * q[1]) / (q @ q), 0, 1); d = np.minimum(d, np.hypot(y - a[0] - t * q[0], z - a[1] - t * q[1]))
        return _st(-e, e, np.where(ins, d, -d))
    return f
def _line(pts, w, e=.003):
    P = np.array(pts, np.float32)
    def f(y, z):
        d = np.full(len(y), 9., np.float32)
        for a, b in zip(P, P[1:]): q = b - a; t = np.clip(((y - a[0]) * q[0] + (z - a[1]) * q[1]) / (q @ q), 0, 1); d = np.minimum(d, np.hypot(y - a[0] - t * q[0], z - a[1] - t * q[1]))
        return 1 - _st(w - e, w + e, d)
    return f
def man(who, lean=0, yaw=0, hyaw=0, hpitch=0, hands=None, size=1.0, seed=1):
    """who: 'h' 'm' 'r' 'k'. hands: ((elbow, wrist, finger direction), ...) for right (-y) and left (+y)."""
    C = Clay((-.42, -.52, -.02), (.98, .52, 1.62), .009 if os.environ.get('QUICK') else .0035); B = lambda x, y, z: (x + lean * max(0, z - .60), y, z)            # lean the trunk forward
    uni = who in 'hmk'; w = {'h': 1.0, 'm': .97, 'r': 1.04, 'k': 1.10}[who]; up = {'h': 0, 'm': .055, 'r': 0, 'k': .035}[who]
    # legs, boots
    for s in (-1, 1):
        C.cone((.06, s * .10, .585), (.47, s * .135, .575), .098, .070, .05, (1, 1.05, .9)); C.cone((.47, s * .135, .575), (.455, s * .14, .13), .068, .050, .04)
        if uni: C.cone((.462, s * .137, .43), (.455, s * .14, .10), .066, .054, .012); C.cone((.46, s * .138, .455), (.46, s * .138, .44), .071, .071, .006)
        else: C.cone((.462, s * .137, .50), (.455, s * .14, .085), .078, .066, .02)
        C.cone((.45, s * .14, .055), (.61, s * .155, .040), .050, .040, .025, (1, .95, .9)); C.slab((.53, s * .147, .012), (.135, .046, .014), .008, .006)
    # trunk
    C.ell((.035, 0, .60), (.175, .20, .125), .05); C.cone(B(.045, 0, .68), B(.03, 0, .97 + up), .150 * w, .150 * w, .06, (1, 1.27, 1)); C.cone(B(.015, -.150, 1.055 + up), B(.015, .150, 1.055 + up), .078, .078, .06, (1, 1, .92)); C.ell(B(.075, 0, .93 + up), (.115 * w, .165, .15), .06)
    C.cone((.02, 0, .60), B(.035, 0, .74), .198, .162, .04, (.92, 1.10, 1))                                                  # skirt of the jacket
    C.cone(B(.012, 0, 1.08 + up), B(.030, 0, 1.19 + up), .062, .057, .030)
    zc = 1.105 + up; F = lambda f: (lambda g: f(g[:, 1], g[:, 2])); S2 = lambda f: (lambda g: f(np.abs(g[:, 1]), g[:, 2])); fx = lambda g: .02 + lean * np.maximum(0, g[:, 2] - .60)
    wv = lambda k, a: (lambda y, z: a * np.sin(z * k + y * 9))
    # large folds first: drag lines from the armpits, creases over the belly
    C.relief(lambda g: np.maximum(0, np.sin((np.abs(g[:, 1]) * .8 + (g[:, 2] - .60) * 1.0) * 62 + 1.6 * np.sin(g[:, 1] * 13 + seed))) ** 2 * _st(.62, .70, g[:, 2]) * (1 - _st(.84, .95, g[:, 2])), .0075)
    C.relief(lambda g: np.maximum(0, np.sin((np.abs(g[:, 1]) * 1.25 - (g[:, 2] - .9) * .9) * 70 + seed)) ** 2 * _st(.10, .17, np.abs(g[:, 1])) * _st(.90, .97, g[:, 2]) * (1 - _st(1.04, 1.09, g[:, 2])), .0060)
    if who in 'mk':
        for a in np.linspace(-pi, pi, 21)[:-1]: b = a + 2 * pi / 20; q = lambda t, z, rr: B(.022 + rr * cos(t), rr * .96 * sin(t), z + .012 * cos(t + pi)); C.cone(q(a, zc + .030, .066), q(b, zc + .030, .066), .0135, .0135, .008, (1, 1, 2.0)); C.cone(q(a, zc + .012, .074), q(b, zc + .012, .074), .010, .010, .006, (1, 1, 2.2))
        C.relief(F(_line([(0, zc + .06), (0, zc - .02)], .0018, .002)), -.012, fx); C.relief(F(_poly([(-.022, 1.09 + up), (.0, 1.09 + up), (.0, .62), (-.022, .62)], .002)), .0045, fx)
    else:
        V = _poly([(0, .905), (.040, 1.02 + up), (.050, 1.13 + up), (0, 1.16 + up)], .003); C.relief(S2(V), -.012, fx)                                                                  # the opening of the jacket
        C.relief(S2(_poly([(0, 1.155 + up), (.012, 1.15 + up), (.036, 1.085 + up), (.030, 1.075 + up), (.004, 1.112 + up), (0, 1.112 + up)], .002)), .013, fx)                         # shirt collar
        C.relief(F(_poly([(-.012, 1.118 + up), (.012, 1.118 + up), (.010, 1.088 + up), (.019, .93), (.019, .88), (-.019, .88), (-.019, .93), (-.010, 1.088 + up)], .002)), .011, fx)   # tie
        C.relief(S2(_poly([(.004, .895), (.044, 1.02 + up), (.050, 1.075 + up), (.078, 1.062 + up), (.106, 1.055 + up), (.098, 1.00 + up), (.060, .945), (.012, .888)], .0025)), .0105, fx)  # lapel
        C.relief(S2(_poly([(.048, 1.085 + up), (.050, 1.15 + up), (.085, 1.13 + up), (.112, 1.085 + up), (.080, 1.070 + up)], .0025)), .0125, fx)                                      # upper collar
        C.relief(lambda g: _st(zc - .01, zc + .005, g[:, 2]) * (1 - _st(zc + .040, zc + .052, g[:, 2])) * (np.abs(g[:, 1]) < .085), .012, lambda g: 0 * g[:, 0] - .3); C.relief(F(_line([(.004, .89), (.006, .62)], .0016, .002)), -.006, fx)
    if uni:
        for z, a, b in ((.955 + up, .044, .040), (.715, .052, .050)):
            y0 = .100; C.relief(S2(_poly([(y0 - a, z - b), (y0 + a, z - b), (y0 + a, z + b), (y0 - a, z + b)], .0025)), .0075, fx); C.relief(S2(_line([(y0, z - b), (y0, z + b * .4)], .008, .003)), .0035, fx)
            C.relief(S2(_poly([(y0 - a - .003, z + b * .42), (y0 - a - .003, z + b + .004), (y0 + a + .003, z + b + .004), (y0 + a + .003, z + b * .42), (y0, z + b * .16)], .0022)), .0060, fx)
        C.relief(lambda g: 1 - _st(.021, .025, np.abs(g[:, 2] - .815)), .0095); C.relief(F(_poly([(-.030, .787), (.030, .787), (.030, .843), (-.030, .843)], .002)), .006, fx); C.relief(F(_poly([(-.019, .798), (.019, .798), (.019, .832), (-.019, .832)], .002)), -.005, fx)
    else: C.relief(F(_poly([(.062, .985 + up), (.118, .992 + up), (.118, 1.004 + up), (.062, .997 + up)], .002)), .006, fx); C.relief(S2(_poly([(.060, .735), (.150, .745), (.150, .775), (.060, .765)], .002)), .006, fx)
    if who == 'h':                                                       # shoulder strap as in the photographs of that day, badge on the left breast
        C.relief(F(_line([(-.125, 1.16), (-.085, 1.02), (.035, .915), (.150, .815)], .0115, .0025)), .0085, fx); C.relief(F(lambda y, z: 1 - _st(.019, .022, np.hypot(y - .098, z - .905))), .009, fx); C.relief(F(lambda y, z: 1 - _st(.011, .013, np.hypot(y - .098, z - .905))), .004, fx)
    for z in (np.linspace(1.045 + up, .665, 6) if who in 'mk' else (.862, .765, .68)): y = -.011 if who in 'mk' else -.016; C.ell((C.surf(y, z) + .001, y, z), (.006, .0095, .0095), .002)
    if who in 'mk':
        for q in (-1, 1): C.slab(B(.012, q * .150, 1.128 + up), (.030, .064, .010), .008, .006, R=_rot(0, 0, q * -.24))
        x = C.surf(0, zc + .004); [C.slab((x + .006, 0, zc + .004), v, .002, .002) for v in ((.005, .018, .006), (.005, .006, .018))]                                             # cross at the collar
        C.relief(F(_poly([(.062, 1.016 + up), (.142, 1.016 + up), (.142, 1.030 + up), (.062, 1.030 + up)], .0015)), .006, fx)                                                        # ribbons
        for i in range(3): C.relief(F(lambda y, z, i=i: 1 - _st(.0010, .0022, np.abs(y - .082 - i * .020) + 9 * ((z < 1.014 + up) | (z > 1.032 + up)))), -.004, fx)
    # arms and hands
    for s, h in zip((-1, 1), hands or (((.20, -.27, .795), (.42, -.12, .815), (1, .25, -.05)), ((.20, .27, .795), (.42, .12, .815), (1, -.25, -.05)))):
        el, wr, fd = [np.array(q, float) for q in h[:3]]; sh = np.array(B(.015, s * .205, 1.045 + up)); C.cone(sh, el, .067, .056, .04); C.cone(el, wr, .057, .050, .03, end=(wr, _u(wr - el))); u = (wr - el) / np.linalg.norm(wr - el); ua = (el - sh) / np.linalg.norm(el - sh)
        def sleeve(g, a=sh, b=el, c=wr, u=u, v=ua):                      # rings of folds, tight at the elbow
            t1, t2 = (g - a) @ v, (g - b) @ u; L1, L2 = np.linalg.norm(b - a), np.linalg.norm(c - b); d1 = np.linalg.norm(g - a - np.clip(t1, 0, L1)[:, None] * v, axis=1); d2 = np.linalg.norm(g - b - np.clip(t2, 0, L2)[:, None] * u, axis=1); m = (np.minimum(d1, d2) < .085) * 1.
            e = np.linalg.norm(g - b, axis=1); w1 = np.maximum(0, np.sin(e * 95 + 2.2 * np.sin(g[:, 1] * 40 + g[:, 2] * 33 + seed))) ** 1.6; return m * w1 * (1 - _st(.05, .20, e)) + .45 * m * np.maximum(0, np.sin((t1 * 30 + g[:, 0] * 24 + g[:, 2] * 18))) ** 2 * (d1 < d2)
        C.relief(sleeve, .0085)
        C.cone(wr - u * .080, wr, .0555, .0565, .002, end=(wr + u * .004, u)); C.cone(wr - u * .03, wr, .040, .040, .002, end=(wr + u * .016, u))   # cuff, shirt
        f = fd / np.linalg.norm(fd); pn = np.array(h[3] if len(h) > 3 else (0, 0, -1), float); pn -= f * (pn @ f); pn /= np.linalg.norm(pn); X = np.cross(f, pn); hv = _HV.copy(); ht = _HT
        if s > 0: hv[:, 0] *= -1; ht = ht[:, ::-1]                          # the mesh is a right hand
        C.solid(wr + (hv * 1.02) @ np.stack([X, pn, -f]), ht, lambda q, w=wr, f=f: -((q - w) @ f) + .004, .003)
    # head
    o = np.array(B(.040, 0, 1.172 + up)); BODY = C; C = Clay(o - (.165, .165, .085), o + (.175, .165, .275), .0016); C.frame(_rot(hyaw, hpitch), o); H = lambda x, y, z: (o[0] + x, y, o[2] + z)
    hv, ht = _head(who); C.solid(o + hv @ C.M[0].T, ht, lambda q: -((q - o) @ C.M[0])[..., 2] - .062, .004)
    for q in (-1, 1): C.ell(H(.0742, q * .0345, .1050), (.0122, .0122, .0122), .0015)                                                                     # eyeballs
    tip = {'h': .112, 'm': .1125, 'r': .111, 'k': .112}[who]
    if who == 'h': C.slab(H(tip - .004, 0, .0570), (.0085, .0165, .0082), .003, .002)
    if who == 'm': [C.cone(H(tip - .001, q * .003, .0590), H(tip - .016, q * .034, .0515), .0070, .0036, .003) for q in (-1, 1)]
    if who == 'k': [C.cone(H(tip - .001, q * .003, .0585), H(tip - .009, q * .025, .0530), .0078, .0050, .003) for q in (-1, 1)]
    age = {'h': .0021, 'm': .0032, 'r': .0014, 'k': .0024}[who]; A2 = lambda f, xm: (lambda g: f(np.abs((g - o)[:, 1]), (g - o)[:, 2]) * ((g - o)[:, 0] > xm))
    C.relief(A2(_line([(.021, .076), (.031, .058), (.034, .034)], .0016, .0024), .05), -age, deep=.03); C.relief(A2(_line([(.022, .092), (.034, .087), (.045, .091)], .0014, .0022), .05), -age * .8, deep=.03)
    C.relief(A2(_line([(.018, .1175), (.034, .1200), (.050, .1130)], .0026, .0024), .05), .0020, deep=.03); C.relief(A2(_line([(.020, .0955), (.034, .0925), (.047, .0965)], .0022, .0026), .05), age * .55, deep=.03)   # heavy lids, bags
    C.relief(lambda g: np.maximum(0, np.sin((g - o)[:, 2] * 560)) ** 4 * ((g - o)[:, 0] > .06) * _st(.145, .150, (g - o)[:, 2]) * (1 - _st(.172, .180, (g - o)[:, 2])) * (np.abs((g - o)[:, 1]) < .045), -age * .5, deep=.03)
    for q in (-1, 1): C.cone(H(.0985, q * .013, .1300), H(.0815, q * .049, .1315), .0040, .0026, .003)
    # hair: a layer on the skull, combed
    top = {'h': .184, 'm': .190, 'r': .205, 'k': .182}[who]; side = {'h': .058, 'm': .050, 'r': .046, 'k': .056}[who]; side = -.012 if who == 'r' else .012 if who == 'k' else .020
    def hair(g, soft=.003):
        x, y, z = (g - o).T; line = np.where(x > side, (np.interp(y, (-.08, -.05, -.036, -.01, .03, .058, .08), (.170, .184, .196, .190, .170, .150, .140)) if who == 'h' else top + (np.abs(y) - .03) * -.35 * (np.abs(y) > .03)), .085 + .035 * _st(-.02, side, x)); return _st(line - .004, line + soft, z + .0030 * _n3(g - o, 260, seed)) * (z > .02) * (1 - (np.abs(y) > .0775) * (z < .127) * (x > -.035))
    C.relief(lambda g: hair(g, .026) * (.30 + 1.1 * _st(.15, .215, (g - o)[:, 2])), {'h': .0105, 'm': .0085, 'r': .0050, 'k': .0085}[who], deep=.05)
    comb = {'h': lambda x, y, z: np.sin(x * 520 + y * 170 + 2.0 * np.sin(y * 60)), 'm': lambda x, y, z: np.sin(y * 620 + 2 * np.sin(x * 50)), 'r': lambda x, y, z: np.sin(y * 620 + 2 * np.sin(x * 60)), 'k': lambda x, y, z: np.sin(y * 600 + x * 160)}[who]
    C.relief(lambda g: hair(g) * comb(*((g - o).T)), .0014, deep=.05)
    if who == 'h':                                                       # parted on his right, the lock falls over the forehead to his left
        C.relief(lambda g: _line([(-.044, .196), (-.042, .235)], .0016, .002)(*(((g - o).T)[1:])) * (((g - o)[:, 0]) > -.03), -.006, deep=.05)
        fl = _poly([(-.040, .212), (.030, .216), (.062, .196), (.069, .160), (.060, .146), (.050, .160), (.030, .178), (.000, .186), (-.036, .192)], .003); sw = lambda y, z: .75 + .25 * np.sin((y * .85 + z * .6) * 620 + 3 * np.sin(z * 60))
        C.relief(lambda g: (lambda q: fl(q[:, 1], q[:, 2]) * sw(q[:, 1], q[:, 2]) * (q[:, 0] > .02))(g - o), .0085, deep=.05); C.relief(lambda g: (lambda q: _st(-.050, -.020, q[:, 1]) * (1 - _st(.03, .075, q[:, 1])) * _st(.17, .20, q[:, 2]))(g - o), .0060, deep=.05)
    def dark(v):
        g = (v - o) @ C_M; h = np.where(np.linalg.norm(g - (0, 0, .11), axis=1) < .16, hair(v2(g)), 0); x, y, z = g.T
        ms = {'h': (.0165, .0082, 0), 'm': (.034, .0052, .24), 'k': (.024, .0058, .14), 'r': (0, 0, 0)}[who]; mu = (1 - _st(ms[0] - .002, ms[0] + .001, np.abs(y))) * (1 - _st(ms[1] - .002, ms[1] + .0015, np.abs(z - .0585 + ms[2] * np.abs(y)))) * (x > .085) * (x < .125) * (.8 if who == 'h' else .55)
        br = (1 - _st(.0015, .0055, np.abs(z - .1300 - .10 * np.minimum(np.abs(y), .034) + .0022))) * _st(.010, .015, np.abs(y)) * (1 - _st(.040, .050, np.abs(y))) * (x > .065) * {'h': .75, 'm': .45, 'r': .6, 'k': .55}[who]; lock = fl(y, z) * (x > .02) if who == 'h' else 0 * x
        bt = (v[:, 2] < (.445 if uni else .075)) & (v[:, 0] > .33); bl = uni & (np.abs(v[:, 2] - .815) < .022) & (np.abs(v[:, 1]) < .235) & (v[:, 0] < .27)
        return np.maximum.reduce([h, mu, br, lock * 1., bt * .75, bl * .75]).astype(np.float32)
    C_M = C.M[0].copy(); v2 = lambda g: g + o
    C.frame(); g = C.grid(); near = np.abs(C.D) < .008; p = g[near]; C.D[near] += (_n3(p, 420, seed + 5) * .00025 + _n3(p, 1100, seed + 2) * .00018).astype(np.float32); vh, qh = C.mesh(); C = BODY
    # cloth folds and the roughness of sand
    g = C.grid(); hd = np.linalg.norm(g - np.array(H(.02, 0, .11)), axis=-1); cl = np.clip((hd - .135) / .05, 0, 1); near = np.abs(C.D) < .03
    p = g[near]; f = np.maximum(0, _n3(p * np.array([1.0, 1.0, .55]), 34, seed)) ** 1.5 * .0085 * .45 + _n3(p, 90, seed + 3) * .0010; r = _n3(p, 420, seed + 5) * .0005; C.D[near] += (f * cl[near] + r).astype(np.float32)
    v, q = C.mesh(); q = np.concatenate([q, qh + len(v)]); v = np.concatenate([v, vh]); return v * size, q, dark(v)
def sandmat(name='sand'):
    def f(N, K, b, m):
        c = N.new('ShaderNodeTexCoord'); a = N.new('ShaderNodeTexNoise'); a.inputs['Scale'].default_value = 1300; a.inputs['Detail'].default_value = 3; e = N.new('ShaderNodeTexNoise'); e.inputs['Scale'].default_value = 7; e.inputs['Detail'].default_value = 6
        r = N.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position = .30; r.color_ramp.elements[1].position = .72; r.color_ramp.elements[0].color = (.19, .080, .038, 1); r.color_ramp.elements[1].color = (.43, .205, .102, 1)
        x = N.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.inputs[0].default_value = .55; s = N.new('ShaderNodeValToRGB'); s.color_ramp.elements[0].position = .3; s.color_ramp.elements[1].position = .7; s.color_ramp.elements[0].color = (.42, .40, .40, 1); s.color_ramp.elements[1].color = (1, 1, 1, 1)
        u = N.new('ShaderNodeBump'); u.inputs['Strength'].default_value = .7; u.inputs['Distance'].default_value = .0009
        for t in (a, e): K.new(c.outputs['Object'], t.inputs['Vector'])
        K.new(a.outputs[0], r.inputs[0]); K.new(e.outputs[0], s.inputs[0]); K.new(r.outputs[0], x.inputs[6]); K.new(s.outputs[0], x.inputs[7]); at = N.new('ShaderNodeAttribute'); at.attribute_name = 'dark'; z = N.new('ShaderNodeMix'); z.data_type = 'RGBA'; z.blend_type = 'MULTIPLY'; z.inputs[7].default_value = (.20, .17, .17, 1); K.new(at.outputs['Fac'], z.inputs[0]); K.new(x.outputs[2], z.inputs[6]); K.new(z.outputs[2], b.inputs['Base Color']); K.new(a.outputs[0], u.inputs['Height']); K.new(u.outputs[0], b.inputs['Normal'])
    return mat(name, (.3, .13, .06), .82, tex=f, spec=.35)
def tomesh(v, q, m, name, smooth=True):
    me = bpy.data.meshes.new(name); me.vertices.add(len(v)); me.vertices.foreach_set('co', v.astype(np.float32).ravel()); me.loops.add(q.size); me.loops.foreach_set('vertex_index', q.astype(np.int32).ravel()); k = q.shape[1]
    me.polygons.add(len(q)); me.polygons.foreach_set('loop_start', np.arange(0, q.size, k, dtype=np.int32)); me.update(calc_edges=True); me.validate(); o = obj(name, me, m, smooth); return o
def grains(pts, r, m, rng, name='grains'):                                 # little eight-sided grains, one mesh
    n = len(pts); O = np.array([(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)], np.float32); F = np.array([(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)])
    A = rng.normal(size=(n, 3, 3)).astype(np.float32); A, _ = np.linalg.qr(A); s = (r * rng.uniform(.55, 1.25, (n, 1, 3))).astype(np.float32); V = np.einsum('kj,nji->nki', O, A * s.transpose(0, 2, 1)) + pts[:, None].astype(np.float32); return tomesh(V.reshape(-1, 3), (F[None] + 6 * np.arange(n)[:, None, None]).reshape(-1, 3), m, name, False)
def pile(cx, cy, z, rad, hgt, seed, n=70):                                 # a small heap, slope of dry sand, ragged edge
    a = np.linspace(-1.25, 1.25, n); X, Y = np.meshgrid(a, a, indexing='ij'); t = np.arctan2(Y, X); R = np.hypot(X, Y) / (1 + .16 * np.sin(3 * t + seed) + .10 * np.sin(7 * t + 2 * seed)); Z = hgt * np.clip(1 - R, 0, 1) ** 1.15 + .004 * np.sin(X * 19 + seed) * np.sin(Y * 23) * np.clip(1 - R, 0, 1) - .003
    v = np.stack([cx + X * rad, cy + Y * rad, z + Z], -1).reshape(-1, 3); i = np.arange((n - 1) * n).reshape(n - 1, n)[:, :-1].ravel(); return v, np.stack([i, i + n, i + n + 1, i + 1], 1)
M['sand'] = sandmat(); M['sandd'] = mat('sand_dark', (.060, .026, .015), .8); CUR = 'men'
def seatman(who, x, y, r, **k):
    v, q, dk = man(who, **k); c, s = cos(r), sin(r); rng = np.random.default_rng(k.get('seed', 1)); a = v[q]; ar = np.linalg.norm(np.cross(a[:, 2] - a[:, 0], a[:, 3] - a[:, 1]), axis=1); i = rng.choice(len(q), GRAINS, p=ar / ar.sum()); u = rng.random((GRAINS, 2)); A = a[i]
    pt = (A[:, 0] * ((1 - u[:, :1]) * (1 - u[:, 1:])) + A[:, 1] * (u[:, :1] * (1 - u[:, 1:])) + A[:, 2] * u + 0 * A[:, 3]) if False else A[:, 0] * (1 - u[:, :1]) * (1 - u[:, 1:]) + A[:, 1] * u[:, :1] * (1 - u[:, 1:]) + A[:, 2] * u[:, :1] * u[:, 1:] + A[:, 3] * (1 - u[:, :1]) * u[:, 1:]
    T = lambda p: np.stack([x + p[:, 0] * c - p[:, 1] * s, y + p[:, 0] * s + p[:, 1] * c, p[:, 2] + .011], 1); ob = tomesh(T(v), q[:, ::FLIP], 'sand', 'man_' + who); at = ob.data.attributes.new('dark', 'FLOAT', 'POINT'); at.data.foreach_set('value', dk); d = dk[q[i, 0]] > .5; hdz = pt[:, 2] > {'h': 1.172, 'm': 1.227, 'r': 1.172, 'k': 1.207}[who]; gr = lambda k, rr, m: grains(T(pt[k]), rr, m, rng) if k.any() else None
    gr(~d & ~hdz, .00135, 'sand'); gr(d & ~hdz, .00125, 'sandd'); gr(~d & hdz, .00062, 'sand'); gr(d & hdz, .00075, 'sandd')
    w = _n3(pt, 17, k.get('seed', 1) + 9) * .6 + _n3(pt, 60, 4) * .4; e = np.where((w > .20) & (pt[:, 0] < .10) & (pt[:, 2] > .70) & (pt[:, 2] < 1.19))[0]; e = e[rng.random(len(e)) < .55]; L = rng.exponential(.030, len(e))[:, None]; dr = np.array([-.75, 0, .45]) + .22 * rng.normal(size=(len(e), 3)) + .5 * np.stack([0 * L[:, 0], _n3(pt[e], 9, 2), _n3(pt[e], 11, 7)], 1)
    grains(T(pt[e] + dr * L), .0011, 'sand', rng)
    for h in (k.get('hands') or ()):
        el = np.array(h[0], float); m = 3800; t = rng.random(m) ** .8; grains(T(np.stack([el[0] + rng.normal(0, .004 + .010 * t), el[1] + rng.normal(0, .004 + .010 * t), (el[2] - .05) * (1 - t)], 1)), .0010, 'sand', rng)
    # sand run off him: heaps at the feet, a scatter around
    for j, (px, py, rr, hh) in enumerate(((.52, -.15, .17, .055), (.50, .17, .15, .045), (.20, 0, .30, .040), (-.08, -.22, .14, .035))): a, b = x + px * c - py * s, y + px * s + py * c; pv, pq = pile(a, b, .013, rr, hh, j + 3 * k.get('seed', 1)); tomesh(pv, pq, 'sand', 'pile')
    n = 26000; d = rng.gamma(1.6, .13, n); t = rng.random(n) * 2 * pi; grains(np.stack([x + (.30 + d * np.cos(t)) * c - d * np.sin(t) * s, y + (.30 + d * np.cos(t)) * s + d * np.sin(t) * c, np.full(n, .0135)], 1), .0011, 'sand', rng)
