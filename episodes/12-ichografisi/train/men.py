"""The four men, moulded in the tape's own dust. Each is a solid built from soft shapes (signed distance), meshed, then covered with loose grains.
Runs inside build.py's namespace. Local frame: facing +x, y to his left, seat top at z = .50, metres."""
try: import openvdb as vdb
except ImportError: import pyopenvdb as vdb
def _rot(yaw, pitch, roll=0): return np.array(Euler((roll, pitch, yaw), 'XYZ').to_matrix(), np.float32)
def _n3(p, f, s):                                                      # cheap smooth noise from sines
    a, b, c = p[..., 0] * f + s, p[..., 1] * f + 1.7 * s, p[..., 2] * f + 2.3 * s
    return (np.sin(a + 1.3 * np.sin(b * 1.1 + c)) + np.sin(b * 1.3 + 1.1 * np.sin(c * .9 + a)) + np.sin(c * 1.2 + 1.2 * np.sin(a * .8 + b))) / 3
class Clay:
    def __init__(s, lo, hi, h=.0052):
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
    def cone(s, a, b, ra, rb, k=.02, flat=(1, 1, 1), op='+'):            # capsule with two radii, optionally squashed
        a, b = s.w(a), s.w(b); f = np.array(flat, np.float32); m = max(ra, rb) * max(1, *f) + 3 * k + .02; c = (a + b) / 2; sl, g = s._box(c, np.abs(b - a) / 2 + m)
        if sl is None: return s
        p = (g - a) / f; ba = (b - a) / f; t = np.clip((p @ ba) / max(1e-9, ba @ ba), 0, 1); d = np.linalg.norm(p - t[..., None] * ba, axis=-1) - (ra + (rb - ra) * t); s._put(sl, d * f.min(), k, op); return s
    def ell(s, c, r, k=.02, op='+', R=None):
        c = s.w(c); r = np.array(r, np.float32); sl, g = s._box(c, np.full(3, r.max() + 3 * k + .02))
        if sl is None: return s
        Q = (np.eye(3, dtype=np.float32) if s.M is None else s.M[0]) @ (np.eye(3, dtype=np.float32) if R is None else R); p = (g - c) @ Q; k0 = np.linalg.norm(p / r, axis=-1); k1 = np.linalg.norm(p / (r * r), axis=-1); s._put(sl, k0 * (k0 - 1) / np.maximum(k1, 1e-6), k, op); return s
    def slab(s, c, r, e=.006, k=.008, op='+', R=None):                   # rounded box
        c = s.w(c); r = np.array(r, np.float32); sl, g = s._box(c, np.full(3, np.linalg.norm(r) + 3 * k + .02))
        if sl is None: return s
        Q = (np.eye(3, dtype=np.float32) if s.M is None else s.M[0]) @ (np.eye(3, dtype=np.float32) if R is None else R); q = np.abs((g - c) @ Q) - (r - e); s._put(sl, np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - e, k, op); return s
    def grid(s): return np.stack(np.meshgrid(*[np.arange(n, dtype=np.float32) * s.h + l for n, l in zip(s.n, s.lo)], indexing='ij'), -1)
    def mesh(s):
        g = vdb.FloatGrid(); g.background = .2; g.copyFromArray(s.D); v, q = g.convertToQuads(0.0); return v * s.h + s.lo, q
def man(who, lean=0, yaw=0, hyaw=0, hpitch=0, hands=None, size=1.0, seed=1):
    """who: 'h' 'm' 'r' 'k'. hands: ((elbow, wrist, finger direction), ...) for right (-y) and left (+y)."""
    C = Clay((-.42, -.52, -.02), (.98, .52, 1.62)); B = lambda x, y, z: (x + lean * max(0, z - .60), y, z)            # lean the trunk forward
    uni = who in 'hmk'; w = {'h': 1.0, 'm': .97, 'r': 1.04, 'k': 1.10}[who]; up = {'h': 0, 'm': .055, 'r': 0, 'k': .035}[who]
    # legs, boots
    for s in (-1, 1):
        C.cone((.06, s * .10, .585), (.47, s * .135, .575), .098, .070, .05, (1, 1.05, .9)); C.cone((.47, s * .135, .575), (.455, s * .14, .13), .068, .050, .04)
        if uni: C.cone((.462, s * .137, .43), (.455, s * .14, .10), .066, .054, .012); C.cone((.46, s * .138, .455), (.46, s * .138, .44), .071, .071, .006)
        else: C.cone((.462, s * .137, .50), (.455, s * .14, .085), .078, .066, .02)
        C.cone((.45, s * .14, .055), (.61, s * .155, .040), .050, .040, .025, (1, .95, .9)); C.slab((.53, s * .147, .012), (.135, .046, .014), .008, .006)
    # trunk
    C.ell((.035, 0, .60), (.175, .20, .125), .05); C.cone(B(.045, 0, .68), B(.03, 0, .97 + up), .150 * w, .150 * w, .06, (1, 1.27, 1)); C.cone(B(.015, -.150, 1.055 + up), B(.015, .150, 1.055 + up), .078, .078, .06, (1, 1, .92)); C.ell(B(.075, 0, .93 + up), (.115 * w, .165, .15), .06)
    C.cone((.02, 0, .60), B(.035, 0, .74), .205, .165, .04, (.92, 1.12, 1))                                                  # skirt of the jacket
    C.cone(B(.012, 0, 1.09 + up), B(.034, 0, 1.215 + up), .062, .056, .035)
    front = lambda y, z: B(.03 + .152 * w * (1 - (y / .24) ** 2) ** .5 + .030 * math.exp(-((z - .93 - up) / .13) ** 2), y, z)
    # collar, lapels, row of buttons, pockets
    zc = 1.115 + up
    if who == 'm' or who == 'k': 
        for a in np.linspace(-pi, pi, 15)[:-1]: b = a + 2 * pi / 14; C.cone(B(.024 + .072 * cos(a), .070 * sin(a), zc + .030 + .016 * cos(a + pi)), B(.024 + .072 * cos(b), .070 * sin(b), zc + .030 + .016 * cos(b + pi)), .017, .017, .010, (1, 1, 1.5))
    else:
        for s in (-1, 1):
            C.cone(B(-.045, s * .035, zc + .045), B(.060, s * .070, zc + .010), .015, .016, .010); C.cone(B(.060, s * .070, zc + .012), front(s * .045, 1.03 + up), .017, .015, .010); p = front(s * .068, 1.015 + up); C.cone(p, front(s * .012, .885), .021, .009, .010, (.75, 1, 1))
        C.cone(front(0, 1.075 + up), front(0, .90), .013, .017, .008)                                                    # tie
        for s in (-1, 1): C.cone(B(.085, s * .012, zc + .035), B(.088, s * .042, zc + .012), .010, .008, .006)              # shirt collar
    for i, z in enumerate(np.linspace(1.03 + up if who in 'mk' else .865, .70, 6 if who in 'mk' else 3)): p = front(.0 if who in 'mk' else -.012, z); C.ell((p[0] + .002, p[1], p[2]), (.009, .011, .011), .004)
    if uni:
        for s in (-1, 1):
            for z, hh in ((.965 + up, .038), (.735, .048)): p = front(s * .100, z); C.slab((p[0] - .004, p[1], z), (.013, .048, hh), .006, .006, R=_rot(s * .45, 0)); C.slab((p[0] + .003, p[1], z + hh - .008), (.013, .051, .012), .005, .004, R=_rot(s * .45, 0)); C.ell((p[0] + .013, p[1], z + hh - .014), (.007, .008, .008), .003)
        # belt
        for a in np.linspace(-pi, pi, 25)[:-1]: b = a + 2 * pi / 24; q = lambda t: B(.040 + .176 * w * cos(t), .208 * w * sin(t), .805); C.cone(q(a), q(b), .010, .010, .004, (1, 1, 2.6))
        C.slab(front(0, .805)[:1] + (0, .805), (.012, .028, .030), .005, .004)
    if who == 'h':                                                       # shoulder strap, as in the photographs of that day
        P = [(B(-.06, -.14, 1.115)), B(.045, -.125, 1.125)] + [front(y, z) for y, z in ((-.095, 1.03), (-.045, .955), (.02, .885), (.085, .82))]
        for a, b in zip(P, P[1:]): C.cone(a, b, .011, .011, .004, (1, 1.2, 1.2))
        p = front(.105, .965); C.ell((p[0] + .010, p[1], .915), (.008, .021, .021), .004)
    if who in 'mk':
        for s in (-1, 1): C.slab(B(.015, s * .165, 1.135 + up), (.030, .062, .010), .008, .006, R=_rot(0, 0, s * -.22))
        p = B(.108, 0, zc - .004); C.slab((p[0] + .012, 0, p[2]), (.007, .020, .008), .003, .003); C.slab((p[0] + .012, 0, p[2]), (.007, .008, .020), .003, .003)      # cross at the collar
        for i in range(3 if who == 'k' else 4): y = .070 + i * .021; p = front(y, 1.018 + up); C.slab((p[0] + .003, y, 1.018 + up), (.008, .009, .010), .003, .002)
    # arms and hands
    for s, h in zip((-1, 1), hands or (((.20, -.27, .795), (.42, -.12, .815), (1, .25, -.05)), ((.20, .27, .795), (.42, .12, .815), (1, -.25, -.05)))):
        el, wr, fd = [np.array(q, float) for q in h]; sh = np.array(B(.015, s * .205, 1.045 + up)); C.cone(sh, el, .066, .055, .04); C.cone(el, wr, .056, .043, .025); u = (wr - el) / np.linalg.norm(wr - el)
        C.cone(wr - u * .045, wr - u * .005, .046, .047, .006)               # cuff
        f = fd / np.linalg.norm(fd); side = np.cross(f, (0, 0, 1)); side /= np.linalg.norm(side); nn = np.cross(side, f); pal = wr + f * .060
        C.cone(wr, wr + f * .02, .026, .028, .015); C.cone(pal - f * .028 - side * .016, pal + f * .018 - side * .016, .021, .019, .016); C.cone(pal - f * .028 + side * .018, pal + f * .018 + side * .018, .021, .019, .016)
        for j, (o, ln) in enumerate(((-.031, .058), (-.010, .068), (.011, .064), (.030, .050))): r0 = pal + f * .022 + side * o; m = r0 + f * ln * .55 + nn * .004; C.cone(r0, m, .0105, .0095, .006); C.cone(m, r0 + f * ln * .96 - nn * (.012 if h[1][2] < .9 else .002), .0095, .0080, .004)
        t0 = pal - f * .030 - side * s * -.030; C.cone(t0, t0 + f * .045 - side * s * -.022, .0125, .0100, .010)
    # head
    o = np.array(B(.034, 0, 1.225 + up)); C.frame(_rot(hyaw, hpitch), o); H = lambda x, y, z: (o[0] + x, y, o[2] + z)
    C.ell(H(.004, 0, .128), (.099, .078, .098), .02); C.ell(H(.030, 0, .070), (.070, .063, .080), .03); C.cone(H(-.02, 0, .03), H(-.012, 0, -.03), .056, .054, .03); C.ell(H(.076, 0, .014), (.025, .028, .021), .022); C.cone(H(.02, -.052, .035), H(.062, -.030, .012), .020, .018, .02); C.cone(H(.02, .052, .035), H(.062, .030, .012), .020, .018, .02)
    for s in (-1, 1):
        C.cone(H(.088, s * .012, .128), H(.070, s * .050, .125), .0125, .0110, .012); C.ell(H(.094, s * .031, .106), (.017, .017, .012), .010, '-'); C.ell(H(.076, s * .031, .105), (.0145, .0145, .0125), .003); C.cone(H(.0885, s * .021, .112), H(.0855, s * .043, .110), .0045, .0040, .003); C.ell(H(.068, s * .044, .076), (.022, .018, .017), .02)
        C.ell(H(-.004, s * .078, .098), (.017, .010, .030), .006); C.ell(H(.001, s * .087, .098), (.009, .006, .018), .004, '-')
    nl = {'h': .114, 'm': .117, 'r': .111, 'k': .113}[who]; C.cone(H(.094, 0, .116), H(nl, 0, .083), .0085, .0120, .009); C.ell(H(nl - .008, -.012, .078), (.010, .008, .008), .005); C.ell(H(nl - .008, .012, .078), (.010, .008, .008), .005)
    C.cone(H(.094, -.016, .048), H(.094, .016, .048), .0068, .0068, .005); C.cone(H(.091, -.014, .036), H(.091, .014, .036), .0075, .0075, .005); C.cone(H(.106, -.022, .0425), H(.106, .022, .0425), .0042, .0042, .003, op='-')
    if who == 'h': C.slab(H(.1005, 0, .0605), (.0085, .0145, .0085), .003, .003)
    if who == 'm': [C.cone(H(.1015, s * .003, .061), H(.090, s * .033, .054), .0085, .0050, .004) for s in (-1, 1)]
    if who == 'k': [C.cone(H(.1015, s * .003, .061), H(.094, s * .024, .057), .0080, .0055, .004) for s in (-1, 1)]
    # hair
    if who == 'r': C.ell(H(-.022, 0, .118), (.084, .081, .082), .008); 
    else: C.ell(H(-.012, 0, .140), (.100, .081, .094), .008)
    if who == 'h':                                                       # parted on his right, the lock falling to his left
        C.cone(H(.060, -.040, .206), H(.078, .020, .188), .022, .020, .016); C.cone(H(.078, .020, .188), H(.074, .056, .150), .019, .009, .012); C.cone(H(.02, .02, .226), H(.066, .036, .196), .020, .016, .016); C.cone(H(.084, -.046, .196), H(-.02, -.050, .226), .0045, .0045, .004, op='-')
    if who == 'm': C.cone(H(.052, -.030, .212), H(.058, .034, .206), .018, .018, .016)
    if who == 'k': C.cone(H(.048, -.040, .208), H(.050, .040, .208), .017, .017, .016)
    for s in (-1, 1): C.cone(H(.020, s * .076, .135), H(.016, s * .073, .085), .008, .005, .006)
    C.frame()
    # cloth folds and the roughness of sand
    g = C.grid(); hd = np.linalg.norm(g - np.array(H(.02, 0, .11)), axis=-1); cl = np.clip((hd - .135) / .05, 0, 1); near = np.abs(C.D) < .03
    p = g[near]; f = np.maximum(0, _n3(p * np.array([1.0, 1.0, .55]), 34, seed)) ** 1.5 * .0085 + _n3(p, 90, seed + 3) * .0014; r = _n3(p, 420, seed + 5) * .0007; C.D[near] += (f * cl[near] + r).astype(np.float32)
    v, q = C.mesh(); return v * size, q
def sandmat(name='sand'):
    def f(N, K, b, m):
        c = N.new('ShaderNodeTexCoord'); a = N.new('ShaderNodeTexNoise'); a.inputs['Scale'].default_value = 900; a.inputs['Detail'].default_value = 3; e = N.new('ShaderNodeTexNoise'); e.inputs['Scale'].default_value = 7; e.inputs['Detail'].default_value = 6
        r = N.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position = .30; r.color_ramp.elements[1].position = .72; r.color_ramp.elements[0].color = (.105, .040, .018, 1); r.color_ramp.elements[1].color = (.47, .235, .120, 1)
        x = N.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.inputs[0].default_value = .55; s = N.new('ShaderNodeValToRGB'); s.color_ramp.elements[0].position = .3; s.color_ramp.elements[1].position = .7; s.color_ramp.elements[0].color = (.42, .40, .40, 1); s.color_ramp.elements[1].color = (1, 1, 1, 1)
        u = N.new('ShaderNodeBump'); u.inputs['Strength'].default_value = .9; u.inputs['Distance'].default_value = .0014
        for t in (a, e): K.new(c.outputs['Object'], t.inputs['Vector'])
        K.new(a.outputs[0], r.inputs[0]); K.new(e.outputs[0], s.inputs[0]); K.new(r.outputs[0], x.inputs[6]); K.new(s.outputs[0], x.inputs[7]); K.new(x.outputs[2], b.inputs['Base Color']); K.new(a.outputs[0], u.inputs['Height']); K.new(u.outputs[0], b.inputs['Normal'])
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
M['sand'] = sandmat(); CUR = 'men'
def seatman(who, x, y, r, **k):
    v, q = man(who, **k); c, s = cos(r), sin(r); rng = np.random.default_rng(k.get('seed', 1)); a = v[q]; ar = np.linalg.norm(np.cross(a[:, 2] - a[:, 0], a[:, 3] - a[:, 1]), axis=1); i = rng.choice(len(q), GRAINS, p=ar / ar.sum()); u = rng.random((GRAINS, 2)); A = a[i]
    pt = (A[:, 0] * ((1 - u[:, :1]) * (1 - u[:, 1:])) + A[:, 1] * (u[:, :1] * (1 - u[:, 1:])) + A[:, 2] * u + 0 * A[:, 3]) if False else A[:, 0] * (1 - u[:, :1]) * (1 - u[:, 1:]) + A[:, 1] * u[:, :1] * (1 - u[:, 1:]) + A[:, 2] * u[:, :1] * u[:, 1:] + A[:, 3] * (1 - u[:, :1]) * u[:, 1:]
    T = lambda p: np.stack([x + p[:, 0] * c - p[:, 1] * s, y + p[:, 0] * s + p[:, 1] * c, p[:, 2] + .011], 1); tomesh(T(v), q[:, ::FLIP], 'sand', 'man_' + who); grains(T(pt), .00115, 'sand', rng)
    # sand run off him: heaps at the feet, a scatter around
    for j, (px, py, rr, hh) in enumerate(((.52, -.15, .17, .055), (.50, .17, .15, .045), (.20, 0, .30, .040), (-.08, -.22, .14, .035))): a, b = x + px * c - py * s, y + px * s + py * c; pv, pq = pile(a, b, .013, rr, hh, j + 3 * k.get('seed', 1)); tomesh(pv, pq, 'sand', 'pile')
    n = 26000; d = rng.gamma(1.6, .13, n); t = rng.random(n) * 2 * pi; grains(np.stack([x + (.30 + d * np.cos(t)) * c - d * np.sin(t) * s, y + (.30 + d * np.cos(t)) * s + d * np.sin(t) * c, np.full(n, .0135)], 1), .0011, 'sand', rng)
