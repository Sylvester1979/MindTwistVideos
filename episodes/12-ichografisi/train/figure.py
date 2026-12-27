"""Grey stand-ins, as documentaries use them: an anatomical body (Blender Studio Human Base Meshes, CC0), boned, posed, dressed, one matt grey.
Local frame: facing +x, his left +y, seat centre at the origin, floor z = 0, metres. Runs inside build.py's namespace."""
_B = np.load('/home/user/ep12/hbm/body1.npz'); _V = np.stack([-_B['v'][:, 1], _B['v'][:, 0], _B['v'][:, 2]], 1).astype(np.float64); _F = _B['f']
J = dict(pelvis=(-.02, 0, .93), waist=(-.012, 0, 1.06), chest=(-.012, 0, 1.22), neck=(-.010, 0, 1.412), head=(.016, 0, 1.512), top=(.020, 0, 1.69),
         col=(-.02, .03, 1.37), sho=(-.012, .180, 1.322), elb=(-.012, .287, 1.088), mid=(.030, .329, .982), wri=(.070, .371, .878), hnd=(.120, .425, .74), hip=(-.012, .088, .905), kne=(.004, .138, .445), ank=(-.058, .166, .095), toe=(.095, .215, .02))
BONES = [('pelvis', 'pelvis', 'waist', None), ('spine', 'waist', 'chest', 'pelvis'), ('chest', 'chest', 'neck', 'spine'), ('neck', 'neck', 'head', 'chest'), ('head', 'head', 'top', 'neck')]
for s in 'LR': BONES += [(n + s, a + s, b + s, p + s if p in ('col', 'arm', 'fore', 'fore2', 'thigh', 'shin') else p) for n, a, b, p in (('col', 'col', 'sho', 'chest'), ('arm', 'sho', 'elb', 'col'), ('fore', 'elb', 'mid', 'arm'), ('fore2', 'mid', 'wri', 'fore'), ('hand', 'wri', 'hnd', 'fore2'), ('thigh', 'hip', 'kne', 'pelvis'), ('shin', 'kne', 'ank', 'thigh'), ('foot', 'ank', 'toe', 'shin'))]
JJ = {k: np.array(v, float) for k, v in J.items() if v[1] == 0 }; JJ.update({k + s: np.array(v, float) * (1, 1 if s == 'L' else -1, 1) for k, v in J.items() if v[1] for s in 'LR'})
def _nz(a): a = np.asarray(a, float); return a / np.linalg.norm(a)
def _mr(a, b):                                                          # smallest rotation taking a to b
    a, b = _nz(a), _nz(b); return np.array(Vector(a).rotation_difference(Vector(b)).to_matrix())
def _axis(ax, deg): return np.array(Matrix.Rotation(radians(deg), 3, ax))
def _palm(s):                                                            # palm normal of the hand at rest
    w, d = JJ['wri' + s], _nz(JJ['hnd' + s] - JJ['wri' + s]); q = _V[(np.abs(_V[:, 1] - JJ['hnd' + s][1]) < .12) & ((_V - w) @ d > .02) & ((_V - w) @ d < .10) & (np.linalg.norm(_V - w, axis=1) < .16)]; n = np.linalg.svd(q - q.mean(0), full_matrices=False)[2][2]; n = _nz(n - d * (n @ d)); return n * (-1 if n[1] * (1 if s == 'L' else -1) > 0 else 1)
def pose(p, size):
    """rotation of every bone (delta from rest) and the joints, scaled. p: dict of torso angles, wrist targets, hand frames."""
    D, H = {}, {}; k = size; hipz = p.get('hipz', .575); off = np.array([p.get('hipx', -.06), 0, hipz]) - (JJ['hipL'] + JJ['hipR']) / 2 * k; H['pelvis'] = JJ['pelvis'] * k + off
    R = _axis('Y', p.get('pel', -8)); D['pelvis'] = R; hc = np.array([off[0] + JJ['hipL'][0] * k, 0, hipz]); H['pelvis'] = hc + R @ (JJ['pelvis'] * k + off - hc); at = lambda par, h, j: h[par] + D[par] @ ((JJ[j] - JJ[[b[1] for b in BONES if b[0] == par][0]]) * k)
    for n, a, b, par in BONES[1:5]: H[n] = at(par, H, a); y, z = {'spine': p.get('sp', (10, 0)), 'chest': p.get('ch', (10, 0)), 'neck': p.get('nk', (0, 0)), 'head': p.get('hd', (0, 0))}[n]; D[n] = _axis('Z', z) @ D[par] @ _axis('Y', y)
    for s, sg in (('L', 1), ('R', -1)):
        a = p['arm' + s]; H['col' + s] = at('chest', H, 'col' + s); D['col' + s] = _axis('X', sg * a.get('shrug', 0)) @ D['chest'] @ _axis('Z', sg * -a.get('reach', 6)); S0 = at('col' + s, H, 'sho' + s); H['arm' + s] = S0
        W0 = np.array(a['w'], float); L1 = np.linalg.norm(JJ['elb' + s] - JJ['sho' + s]) * k; L2 = np.linalg.norm(JJ['wri' + s] - JJ['elb' + s]) * k; d = W0 - S0; r = np.linalg.norm(d); m = (L1 + L2) * .985
        if r > m: print('REACH', s, round(r - m, 3)); W0 = S0 + d / r * m; d = W0 - S0; r = m
        u = d / r; x = (r * r + L1 * L1 - L2 * L2) / (2 * r); h = np.sqrt(max(0, L1 * L1 - x * x)); e = np.array(a.get('e', (-.25, sg * .6, -1.)), float); e = _nz(e - u * (e @ u)); E = S0 + u * x + e * h
        Dc = D['col' + s]; D['arm' + s] = _mr(Dc @ (JJ['elb' + s] - JJ['sho' + s]), E - S0) @ Dc; H['fore' + s] = E; Df = _mr(D['arm' + s] @ (JJ['wri' + s] - JJ['elb' + s]), W0 - E) @ D['arm' + s]
        f, n = _nz(a['f']), np.array(a.get('n', (0, 0, -1)), float); n = _nz(n - f * (n @ f)); rf = _nz(JJ['hnd' + s] - JJ['wri' + s]); rn = _palm(s); Dh = np.stack([f, n, np.cross(f, n)], 1) @ np.stack([rf, rn, np.cross(rf, rn)], 1).T
        ax = _nz(W0 - E); q = Df @ rn; q = q - ax * (q @ ax); t = Dh @ rn; t = t - ax * (t @ ax); ang = np.arctan2(np.cross(q, t) @ ax, q @ t); tw = lambda c: np.array(Matrix.Rotation(ang * c, 3, Vector(ax)))
        D['fore' + s] = tw(.25) @ Df; H['fore2' + s] = E + (W0 - E) * np.linalg.norm(JJ['mid' + s] - JJ['elb' + s]) * k / L2; D['fore2' + s] = tw(.75) @ Df; D['hand' + s] = Dh; H['hand' + s] = W0
        H['thigh' + s] = at('pelvis', H, 'hip' + s); kz = JJ['kne' + s][2] * k + .012; T = np.linalg.norm(JJ['kne' + s] - JJ['hip' + s]) * k; l = p.get('leg' + s, (.13, .02)); dz = (kz - H['thigh' + s][2]) / T; dy = sg * l[0]; td = np.array([np.sqrt(max(.01, 1 - dz * dz - dy * dy)), dy, dz]); D['thigh' + s] = _mr(_axis('Y', -90) @ (JJ['kne' + s] - JJ['hip' + s]), td) @ _axis('Y', -90)
        H['shin' + s] = H['thigh' + s] + td * T; sd = _nz((l[1], sg * .03, -1)); D['shin' + s] = _mr(D['thigh' + s] @ (JJ['ank' + s] - JJ['kne' + s]), sd) @ D['thigh' + s]; H['foot' + s] = H['shin' + s] + sd * np.linalg.norm(JJ['ank' + s] - JJ['kne' + s]) * k; D['foot' + s] = _axis('Z', sg * 8)
    return D, H
_WG = None
def _weights():                                                          # heat weights from Blender, once, kept on disk
    global _WG; c = '/home/user/ep12/hbm/weights2.npz'
    if _WG is None and os.path.exists(c): _WG = np.load(c)['w']
    if _WG is None:
        me = bpy.data.meshes.new('b'); me.from_pydata(_V.tolist(), [], _F.tolist()); o = bpy.data.objects.new('b', me); S.collection.objects.link(o); am = bpy.data.armatures.new('a'); ao = bpy.data.objects.new('a', am); S.collection.objects.link(ao); vl = bpy.context.view_layer; vl.objects.active = ao; bpy.ops.object.mode_set(mode='EDIT')
        for n, a, b, p in BONES: e = am.edit_bones.new(n); e.head, e.tail = JJ[a], JJ[b]; e.parent = am.edit_bones[p] if p else None
        bpy.ops.object.mode_set(mode='OBJECT'); [x.select_set(False) for x in S.objects]; o.select_set(True); ao.select_set(True); vl.objects.active = ao; bpy.ops.object.parent_set(type='ARMATURE_AUTO'); w = np.zeros((len(_V), len(BONES)), np.float32); ix = {g.index: [b[0] for b in BONES].index(g.name) for g in o.vertex_groups}
        for v in me.vertices:
            for g in v.groups: w[v.index, ix[g.group]] = g.weight
        print('UNWEIGHTED', (w.sum(1) < .01).sum()); w /= np.maximum(w.sum(1, keepdims=True), 1e-6); np.savez(c, w=w); _WG = w; bpy.data.objects.remove(o); bpy.data.objects.remove(ao)
    return _WG
def skin(V, W, D, H, k):                                                 # dual quaternion blend: joints keep their volume
    from mathutils import Quaternion
    Q = np.zeros((len(BONES), 4)); T = np.zeros((len(BONES), 4))
    for i, (n, a, b, p) in enumerate(BONES):
        q = np.array(Matrix(D[n]).to_quaternion()); 
        if i and q @ Q[[c[0] for c in BONES].index(p)] < 0: q = -q
        t = H[n] - D[n] @ (JJ[a] * k); Q[i] = q; w, x, y, z = q; tx, ty, tz = t; T[i] = .5 * np.array([-tx * x - ty * y - tz * z, tx * w + ty * z - tz * y, -tx * z + ty * w + tz * x, tx * y - ty * x + tz * w])
    r, d = W @ Q, W @ T; n = np.linalg.norm(r, axis=1, keepdims=True); r, d = r / n, d / n; P = V * k; w, u = r[:, :1], r[:, 1:]; R = P + 2 * np.cross(u, np.cross(u, P) + w * P); return R + 2 * (w * d[:, 1:] - d[:, :1] * u + np.cross(u, d[:, 1:]))
# ---------------------------------------------------------------- clothes: cut from the body at rest, then simulated while he sits down
from mathutils.bvhtree import BVHTree
exec(open(os.path.join(D0 if "D0" in globals() else os.path.dirname(os.path.abspath(__file__)), "clay.py")).read())
_IX = {b[0]: i for i, b in enumerate(BONES)}
def _norm(V, F):
    a = np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]]); n = np.zeros_like(V); [np.add.at(n, F[:, i], a) for i in range(4)]; return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
def _edges(F): e = np.sort(np.concatenate([F[:, [i, (i + 1) % 4]] for i in range(4)]), 1); return np.unique(e, axis=0)
def _smooth(V, E, it, w=1., fix=None):
    V = V.copy(); dg = np.bincount(E.ravel(), minlength=len(V))[:, None]; w = np.broadcast_to(np.asarray(w, float).reshape(-1, 1) if np.ndim(w) else np.array([[w]]), (len(V), 1)) * (1 if fix is None else (~fix)[:, None])
    for _ in range(it): m = np.zeros_like(V); np.add.at(m, E[:, 0], V[E[:, 1]]); np.add.at(m, E[:, 1], V[E[:, 0]]); V += w * .6 * (m / np.maximum(dg, 1) - V)
    return V
def _cut(mask):                                                          # submesh of the faces whose corners are all in the mask
    f = _F[mask[_F].all(1)]; i = np.unique(f); r = np.full(len(_V), -1); r[i] = np.arange(len(i)); return i, r[f]
def _st(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def _skirt(P, f, i, Wg, rows=11, step=.0095):                            # lengthen the jacket below the hips: a skirt of cloth, split at the front and the back
    d = np.concatenate([f[:, [a, (a + 1) % 4]] for a in range(4)]); key = {tuple(q) for q in d.tolist()}; hem = [q for q in d.tolist() if (q[1], q[0]) not in key and P[q[0], 2] < .86 and abs(P[q[0], 1]) < .24]; vs = sorted({a for q in hem for a in q}); ix = {a: n for n, a in enumerate(vs)}
    P = P.copy(); hz = .800; P[vs, 2] = hz; c = P[vs].mean(0); u = P[vs] - c; u[:, 2] = 0; u /= np.linalg.norm(u, axis=1, keepdims=True); n0 = len(P); V, F, I, Wn = [P], [f], [i], [Wg]; pel = np.zeros(Wg.shape[1]); pel[_IX['pelvis']] = 1; prev = np.array(vs)
    skip = {n for n, (a, b) in enumerate(hem) if P[a, 1] * P[b, 1] <= 0 or min(abs(P[a, 1]), abs(P[b, 1])) < 1e-4 and P[a, 1] + P[b, 1] > 0}
    for q in range(1, rows + 1):
        cur = n0 + (q - 1) * len(vs) + np.arange(len(vs)); V.append(P[vs] + u * (.0022 * q) + np.array([0, 0, -step * q])); I.append(i[vs]); t = min(1, q / 4); Wn.append(Wg[vs] * (1 - t) + pel * t); F.append(np.array([[b_, a_, cur[ix[a]], cur[ix[b]]] for n, (a, b) in enumerate(hem) if n not in skip for a_, b_ in [(prev[ix[a]], prev[ix[b]])]])); prev = cur
    return np.concatenate(V), np.concatenate(F), np.concatenate(I), np.concatenate(Wn)
def _along(s, a='elb', b='wri'): d = JJ[b + s] - JJ[a + s]; return ((_V - JJ[a + s]) @ d) / (d @ d)
def _mesh(name, V, F, col=None):
    me = bpy.data.meshes.new(name); me.from_pydata(np.asarray(V).tolist(), [], [list(map(int, q)) for q in F]); me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); o = bpy.data.objects.new(name, me); (col or S.collection).objects.link(o); return o
def garments(W, kind='suit'):
    N = _norm(_V, _F); E = _edges(_F); armw = sum(W[:, _IX[n + s]] for n in ('arm', 'fore', 'fore2') for s in 'LR'); hand = W[:, _IX['handL']] + W[:, _IX['handR']]; low = _st(.92, .86, _V[:, 2]) if False else 0
    hd = W[:, _IX['head']] + W[:, _IX['neck']]; isarm = (np.abs(_V[:, 1]) > .19) & (_V[:, 2] < 1.33) & (armw + hand > .5); t = np.where(_V[:, 1] > 0, _along('L'), _along('R')); G = {}
    trunk = _smooth(_V, E, 90, (1 - np.clip(armw + hand, 0, 1)) * (hd < .3)); trunk = _smooth(trunk, E, 12, np.clip(armw, 0, 1) * (hand < .1))
    def off(P, d): g = np.sum((P - _V) * N, 1); return P + N * np.maximum(0, d - g)[:, None]
    waist = (.022 * np.exp(-((_V[:, 2] - 1.06) / .09) ** 2) + .010 * _st(1.38, 1.30, _V[:, 2]) * (1 - .4 * (_V[:, 0] < -.05)) + .006 * _st(1.0, .85, _V[:, 2]) + .010 * _st(.10, .17, np.abs(_V[:, 1])) * _st(1.25, 1.33, _V[:, 2])) * ~isarm; sl = np.where(isarm, .017 + .010 * _st(.2, 1, t), .010 + waist)
    jm = ((isarm & (t < .955)) | (~isarm & (_V[:, 2] > .80) & (hand < .05) & (_V[:, 2] < 1.415 + .030 * _st(.03, -.06, _V[:, 0])) & (hd < .97))); G['jacket'] = (jm, off(trunk, sl))
    # trousers hang as tubes: the shin is a straight cylinder around the bone, the thigh gets ease; breeches flare at the thigh and go into the boots
    z, side = _V[:, 2], np.where(_V[:, 1] > 0, 1., -1.); P = off(_smooth(_V, E, 25), .012); kn, an, hp = [np.array(J[q]) for q in ('kne', 'ank', 'hip')]; boots = kind == 'uniform'
    ax = np.where(z > kn[2], (z - kn[2]) / (hp[2] - kn[2]), 0); ax2 = np.clip((kn[2] - z) / (kn[2] - an[2]), 0, 1.2); c = np.where((z > kn[2])[:, None], kn + (hp - kn) * ax[:, None], kn + (an - kn) * ax2[:, None]) * np.stack([np.ones_like(side), side, np.ones_like(side)], 1); c[:, 0] += .010 * (ax2 > 0)
    d = P - c; d[:, 2] = 0; R = np.maximum(np.linalg.norm(d, axis=1), 1e-6); u = d / R[:, None]; crease = .008 * np.abs(u[:, 0]) ** 6
    if boots: T = np.where(z > kn[2], .070 + .030 * _st(.03, .30, ax) * (1 - _st(.75, 1.0, ax)) * (1 + .7 * _st(.2, 1, u[:, 1] * side)) + .022 * _st(.3, .8, ax), .066 - .012 * _st(.02, .16, ax2))
    else: T = np.where(z > kn[2], .088 + .030 * _st(.0, .55, ax), .083 - .007 * ax2) + crease
    blend = (1 - _st(.80, .88, z)); inner = 1 - .75 * _st(.55, .74, z) * _st(-.1, -.7, u[:, 1] * side); Rn = np.maximum(R, T * inner + R * (1 - inner)); P = P + u * ((Rn - R) * blend)[:, None]
    tm = ~isarm & (hand < .05) & (z < 1.02) & (z > (.23 if boots else .078)) & (W[:, _IX['footL']] + W[:, _IX['footR']] < .9); G['trousers'] = (tm, P)
    return G
def dress(W, D, H, k, kind='suit', frames=48, settle=34, table=None, only=None, log=print):
    """returns {'jacket': (V, F), ...} simulated on the seated body, plus the body itself"""
    import time; t0 = time.time(); qs = {n: Matrix(D[n]).to_quaternion() for n in D}; I = Matrix.Identity(3).to_quaternion(); H0 = {n: JJ[a] * k for n, a, b, p in BONES}; st = 16
    def at(t):
        if t >= 1: return D, H
        Dt = {n: np.array(I.slerp(qs[n], t).to_matrix()) for n in D}; Ht = {'pelvis': H0['pelvis'] * (1 - t) + H['pelvis'] * t}
        for n, a, b, p in BONES[1:]: Ht[n] = Ht[p] + Dt[p] @ (H0[n] - H0[p])
        return Dt, Ht
    keys = [at(_st(0, 1, i / (st - 1))) for i in range(st)]; fr = lambda i: 1 + i * (frames - 1) / (st - 1); out = {}
    def animated(name, V, Wv, F):
        o = _mesh(name, skin(V, Wv, *keys[0], k), F)
        for i in range(st): b = o.shape_key_add(name='k%02d' % i, from_mix=False); b.interpolation = 'KEY_LINEAR'; b.data.foreach_set('co', skin(V, Wv, *keys[i], k).astype(np.float32).ravel())
        q = o.data.shape_keys; q.use_relative = False; q.eval_time = q.key_blocks[0].frame; q.keyframe_insert('eval_time', frame=1); q.eval_time = q.key_blocks[-1].frame; q.keyframe_insert('eval_time', frame=frames)
        for c in q.animation_data.action.fcurves:
            for p in c.keyframe_points: p.interpolation = 'LINEAR'
        return o
    G = garments(W, kind); NB = _norm(_V, _F); fat = _V + NB * (.020 * (1 - _st(.97, 1.03, _V[:, 2])) * (np.abs(_V[:, 1]) < .30) * (_V[:, 2] > .5) * (W[:, _IX['handL']] + W[:, _IX['handR']] < .05) * (_V[:, 2] < 1.03) * np.where(np.abs(_V[:, 1]) > .21, 0, 1))[:, None]
    def solidbody(V): b = animated('body', V, W, _F); b.modifiers.new('c', 'COLLISION'); b.collision.thickness_outer = .003; b.collision.thickness_inner = .01; b.collision.cloth_friction = 12; return b
    body = None; S.gravity = (0, 0, -9.81)
    for name, (mask, P) in G.items():
        if only and name not in only: continue
        if body: bpy.data.objects.remove(body)
        body = solidbody(fat if name == 'jacket' else _V); i, f = _cut(mask); Wg = W[i].copy(); Wg = _smooth(Wg, _edges(f), 6); PP = P[i]
        if name == 'jacket': PP, f, i, Wg = _skirt(PP, f, i, Wg)
        o = animated(name, PP, Wg, f); z = PP[:, 2]; ed = _edges(f); cnt = np.unique(np.sort(np.concatenate([f[:, [a, (a + 1) % 4]] for a in range(4)]), 1), axis=0, return_counts=True); rim = np.zeros(len(i), bool); rim[cnt[0][cnt[1] == 1].ravel()] = True
        pin = np.full(len(i), .02); pin[z < .795] = 0 if name == 'jacket' else pin[z < .795]; sh = _st(1.33, 1.39, z) * (name == 'jacket'); pin = np.maximum(pin, .9 * sh); pin = np.maximum(pin, (name == 'jacket') * .14 * _st(1.08, 1.22, z) * _st(.13, .06, np.abs(_V[i, 1]))); pin = np.where(rim & (np.abs(_V[i, 1]) > .3), .55, pin); pin = np.maximum(pin, (name == 'trousers') * np.where(z > .98, .9, np.where((z < .36) & (kind == 'uniform'), 1., .008))); g = o.vertex_groups.new(name='pin')
        for v in np.unique(pin.round(2)): g.add(np.where(pin.round(2) == v)[0].tolist(), float(v), 'REPLACE')
        m = o.modifiers.new('cloth', 'CLOTH'); c = m.settings; c.quality = 7; c.mass = .5; c.air_damping = 2; c.tension_stiffness = c.compression_stiffness = 22; c.shear_stiffness = 9; c.bending_stiffness = 7 if name == 'jacket' else 2.5; c.tension_damping = c.compression_damping = 12; c.shear_damping = 8; c.bending_damping = 3; c.vertex_group_mass = 'pin'; c.pin_stiffness = 1.0
        q = m.collision_settings; q.use_collision = True; q.distance_min = .004; q.collision_quality = 3; q.use_self_collision = name == 'jacket'; q.self_distance_min = .004; m.point_cache.frame_start = 1; m.point_cache.frame_end = frames + settle
        for h in S.objects:
            if h is not o and h is not body: h.hide_viewport = True
        for fnr in range(1, frames + settle + 1): S.frame_set(fnr)
        e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); X = np.empty(len(i) * 3, np.float32); e.data.vertices.foreach_get('co', X); X = X.reshape(-1, 3).astype(np.float64); out[name] = (X, f, i, PP); log(name, len(i), 'verts', round(time.time() - t0, 1), 's', X.min(0).round(2), X.max(0).round(2)); bpy.data.objects.remove(o)
    out['body'] = (skin(_V, W, D, H, k), _F); bpy.data.objects.remove(body); S.frame_set(1); return out

def _rimsmooth(X, f, it=30):                                             # even out the cut edges
    e = np.sort(np.concatenate([f[:, [a, (a + 1) % 4]] for a in range(4)]), 1); u, c = np.unique(e, axis=0, return_counts=True); b = u[c == 1]; r = np.zeros(len(X), bool); r[b.ravel()] = True; X = X.copy(); dg = np.bincount(b.ravel(), minlength=len(X))[:, None]
    for _ in range(it): m = np.zeros_like(X); np.add.at(m, b[:, 0], X[b[:, 1]]); np.add.at(m, b[:, 1], X[b[:, 0]]); X[r] += .5 * (m[r] / dg[r] - X[r])
    return X
class Bind:                                                              # things sewn on the garment: placed at rest, carried by the simulated surface
    def __init__(s, P, f, X): s.T = np.concatenate([f[:, [0, 1, 2]], f[:, [0, 2, 3]]]); s.P, s.X = P, X; s.b = BVHTree.FromPolygons(P.tolist(), s.T.tolist())
    def _fr(s, A, i): a, b, c = A[s.T[i]]; n = _nz(np.cross(b - a, c - a)); return a, b, c, n
    def put(s, q, h):                                                    # rest point on (or near) the surface, height above it
        l, n, i, d = s.b.find_nearest(Vector(q)); a, b, c, n = s._fr(s.P, i); w = np.linalg.solve(np.stack([a - c, b - c, n], 1), np.array(l) - c); a, b, c, n = s._fr(s.X, i); return w[0] * a + w[1] * b + (1 - w[0] - w[1]) * c + n * h
    def cast(s, u, v, ax='x'):
        o, d = ((1., u, v), (-1, 0, 0)) if ax == 'x' else ((u, v, 2.), (0, 0, -1)); l, n, i, t = s.b.ray_cast(Vector(o), Vector(d)); return None if l is None or (ax == 'x' and l.x < 0) else np.array(l)
    def patch(s, poly, h, ax='x', step=.0065, base=0., edge=.0028):       # a cloth piece with a soft edge, outline in (y, z) seen from the front, or (x, y) from above
        from mathutils.geometry import delaunay_2d_cdt; P = np.array(poly, float); n = len(P); out = []
        for i in range(n): a, b = P[i], P[(i + 1) % n]; m = max(1, int(np.ceil(np.linalg.norm(b - a) / step))); out += [a + (b - a) * k / m for k in range(m)]
        out = np.array(out); A = np.sum(out[:, 0] * np.roll(out[:, 1], -1) - np.roll(out[:, 0], -1) * out[:, 1]); out = out if A > 0 else out[::-1]; t = np.roll(out, -1, 0) - np.roll(out, 1, 0); t /= np.linalg.norm(t, axis=1, keepdims=True); inn = out + np.stack([-t[:, 1], t[:, 0]], 1) * edge
        g = np.stack(np.meshgrid(np.arange(out[:, 0].min(), out[:, 0].max(), step), np.arange(out[:, 1].min(), out[:, 1].max(), step), indexing='ij'), -1).reshape(-1, 2); j = np.roll(inn, -1, 0); ins = np.zeros(len(g), bool); dd = np.full(len(g), 9.)
        for a, b in zip(inn, j): c = (a[1] > g[:, 1]) != (b[1] > g[:, 1]); ins ^= c & (g[:, 0] < (b[0] - a[0]) * (g[:, 1] - a[1]) / (b[1] - a[1] + 1e-12) + a[0]); q = b - a; u = np.clip((g - a) @ q / max(q @ q, 1e-12), 0, 1); dd = np.minimum(dd, np.linalg.norm(g - a - u[:, None] * q, axis=1))
        g = g[ins & (dd > step * .45)]; N = len(inn); pts = np.concatenate([inn, g]); v, e, F, *_ = delaunay_2d_cdt([Vector(q) for q in pts], [], [list(range(N))], 1, 1e-7); V2 = np.array([tuple(q) for q in v]); V = []; ok = True
        for q, hh in [(q, h) for q in V2] + [(q, h * .45) for q in out] + [(q, -.002) for q in out]: l = s.cast(*q, ax); V.append(s.put(l, base + hh) if l is not None else None)
        good = [q is not None for q in V]; V = [q if q is not None else np.zeros(3) for q in V]; M0 = len(V2); near = np.argmin(np.linalg.norm(V2[None] - inn[:, None], axis=2), 1); FF = [list(q) for q in F] + [[int(near[i]), M0 + i, M0 + (i + 1) % N, int(near[(i + 1) % N])] for i in range(N)] + [[M0 + i, M0 + N + i, M0 + N + (i + 1) % N, M0 + (i + 1) % N] for i in range(N)]
        return np.array(V), [q for q in FF if all(good[k] for k in q) and len(set(q)) == len(q)]
    def button(s, y, z, r=.0085, h=.004):
        l = s.cast(y, z); c = s.put(l, h); a = s.put(l, h + .01) - c; a = _nz(a); u = _nz(np.cross(a, (0, 0, 1.))); w = np.cross(a, u); V, F = [], []; pr = [(1, -.6), (1, .15), (.82, .42), (.5, .5), (.0, .52)]; n = 18
        for q, x in pr: V += [c + (u * cos(2 * pi * k / n) + w * sin(2 * pi * k / n)) * r * q + a * x * r * .8 for k in range(n)]
        for i in range(len(pr) - 1): F += [[i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k] for k in range(n)]
        return np.array(V), F
def collar(D, H, k, prof, gap, front, back, lift=0., n=96, grow=0.):      # a band round the neck, carried by the chest. prof: (outwards, up); front, back: base height
    b = BVHTree.FromPolygons(_V.tolist(), _F.tolist()); V, F = [], []; th = np.linspace(gap, 2 * pi - gap, n)
    for t in th:
        c = .5 - .5 * cos(t); z0 = front + (back - front) * _st(0, 1, c) + lift; fall = 1 + .35 * _st(.35, 0, min(t - gap, 2 * pi - gap - t) / 1.2)
        for d, z in prof: zz = z0 + (z if z > 0 else z * fall); zr = min(max(zz, z0 + .004), z0 + .05); o = Vector((.004 + (zr - 1.415) * .5, 0, zr)); l, nn, i, r = b.ray_cast(o, Vector((cos(t), sin(t), 0))); R = min(r if l else .06, .074); V.append((o.x + cos(t) * (R + d), sin(t) * (R + d), zz))
    m = len(prof); F = [[i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j] for i in range(n - 1) for j in range(m - 1)]; V = np.array(V) * k; return H['chest'] + (V - JJ['chest'] * k) @ D['chest'].T, F
def mirror(P): return [(-y, z) for y, z in P][::-1]
def outfit(kind, B, D, H, k):
    """the sewn-on pieces: [(name, material, V, F)]"""
    L = []; add = lambda n, m, q: L.append((n, m, *q)); both = lambda n, m, P, h, **a: (add(n + 'L', m, B.patch(P, h, **a)), add(n + 'R', m, B.patch(mirror(P), h, **a)))
    if kind == 'uniform':
        add('front', 'cloth', B.patch([(-.020, .715), (.012, .715), (.012, 1.372), (-.020, 1.372)], .0035))
        for z in np.linspace(1.345, .965, 5): add('b', 'metal', B.button(-.004, z, h=.006))
        for y0, z0, a, b in ((.098, 1.215, .052, .058), (.102, .935, .062, .066)):
            both('pocket', 'cloth', [(y0 - a, z0 - b), (y0 + a, z0 - b), (y0 + a, z0 + b), (y0 - a, z0 + b)], .004); both('pleat', 'cloth', [(y0 - .012, z0 - b + .004), (y0 + .012, z0 - b + .004), (y0 + .012, z0 + b * .4), (y0 - .012, z0 + b * .4)], .0025, base=.004)
            both('flap', 'cloth', [(y0 - a - .003, z0 + b * .46), (y0, z0 + b * .18), (y0 + a + .003, z0 + b * .46), (y0 + a + .003, z0 + b + .005), (y0 - a - .003, z0 + b + .005)], .004, base=.0045); add('b', 'metal', B.button(y0, z0 + b * .42, .007, .010)); add('b', 'metal', B.button(-y0, z0 + b * .42, .007, .010))
        both('board', 'cloth', [(-.040, .088), (.002, .088), (.004, .178), (-.019, .190), (-.042, .178)], .006, ax='z')
        add('ribbon', 'dark', B.patch([(.055, 1.292), (.140, 1.292), (.140, 1.306), (.055, 1.306)], .003))
        add('collar', 'cloth', collar(D, H, k, [(.007, -.022), (.007, .024), (.009, .031), (.013, .033), (.017, .029), (.021, .010), (.027, -.012), (.0275, -.015), (.024, -.015)], .10, 1.392, 1.448))
    else:
        add('shirt', 'shirt', B.patch([(0, 1.125), (.050, 1.23), (.062, 1.33), (.056, 1.392), (-.056, 1.392), (-.062, 1.33), (-.050, 1.23)], .0015)); add('blade', 'dark', B.patch([(-.011, 1.350), (.011, 1.350), (.025, 1.16), (0, 1.115), (-.025, 1.16)], .004, base=.0015)); add('knot', 'dark', B.patch([(-.017, 1.385), (.017, 1.385), (.011, 1.347), (-.011, 1.347)], .008, base=.002))
        add('scollar', 'shirt', collar(D, H, k, [(.004, -.022), (.004, .022), (.006, .028), (.009, .029), (.012, .025), (.016, .002), (.021, -.026)], .15, 1.392, 1.452))
        lap = [(.000, 1.098), (.046, 1.165), (.096, 1.258), (.110, 1.306), (.084, 1.320), (.090, 1.362), (.062, 1.382), (.048, 1.360), (.042, 1.262), (.014, 1.160)]; both('lapel', 'cloth', lap, .006, base=.002)
        add('collar', 'cloth', collar(D, H, k, [(.010, -.018), (.010, .012), (.013, .018), (.018, .018), (.022, .012), (.030, -.014), (.036, -.030), (.037, -.033), (.032, -.033)], .62, 1.398, 1.450))
        if kind == 'double':
            add('front', 'cloth', B.patch([(-.066, .715), (-.040, .715), (-.040, 1.095), (-.050, 1.150), (-.070, 1.115)], .0035)); [add('b', 'metal', B.button(y, z, .009)) for y in (-.052, .052) for z in (1.082, .985)]
            both('flap', 'cloth', [(.085, .925), (.165, .930), (.165, .965), (.085, .960)], .0045); add('badge', 'metal', B.button(.100, 1.205, .015, .003))
        else: add('front', 'cloth', B.patch([(-.016, .715), (.014, .715), (.010, 1.098), (-.012, 1.098)], .0035)); [add('b', 'dark', B.button(-.002, z, .008, .006)) for z in (1.075, .985)]; both('flap', 'cloth', [(.080, .925), (.158, .930), (.158, .965), (.080, .960)], .0045); add('hanky', 'shirt', B.patch([(.072, 1.232), (.118, 1.238), (.116, 1.250), (.074, 1.246)], .003))
    return L
def blankhead(W, h=.0025):
    c = '/home/user/ep12/hbm/blank4.npz'
    if os.path.exists(c): d = np.load(c); return d['v'].astype(float), d['f'], d['w']
    try: import openvdb as vdb
    except ImportError: import pyopenvdb as vdb
    lo = np.array([-.14, -.105, 1.350]); n = np.ceil((np.array([.205, .105, 1.73]) - lo) / h).astype(int); hw = 16.; g = vdb.FloatGrid.createLevelSetFromPolygons(((_V - lo) / h).astype(np.float32), quads=_F.astype(np.uint32), transform=vdb.createLinearTransform(1.0), halfWidth=hw); A = np.full(n, hw, np.float32); g.copyToArray(A)
    X3, Y3, Z3 = np.meshgrid(*[np.arange(m) * h + l for m, l in zip(n, lo)], indexing='ij')
    for c0, r0 in (((.098, 0, 1.503), (.040, .034, .026)), ((.105, .034, 1.572), (.020, .017, .012)), ((.105, -.034, 1.572), (.020, .017, .012))):  # fill the mouth and the sockets
        q = np.sqrt(((X3 - c0[0]) / r0[0]) ** 2 + ((Y3 - c0[1]) / r0[1]) ** 2 + ((Z3 - c0[2]) / r0[2]) ** 2); A = np.minimum(A, (q - 1) * min(r0) / h).astype(np.float32)
    def blur(A, s):
        r = int(3 * s) + 1; k = np.exp(-.5 * (np.arange(-r, r + 1) / s) ** 2); k /= k.sum()
        for ax in range(3): B = np.pad(A, [(r, r) if i == ax else (0, 0) for i in range(3)], mode='edge'); A = sum(k[j] * np.take(B, np.arange(j, j + A.shape[ax]), axis=ax) for j in range(2 * r + 1))
        return A
    a, b = blur(A, 1.5), blur(A, 5.4); x, y, z = [np.arange(m) * h + l for m, l in zip(n, lo)]; Z = z[None, None]; X = x[:, None, None]; w = np.maximum(np.exp(-((Z - 1.503) / .026) ** 2), np.exp(-((Z - 1.572) / .019) ** 2) * _st(.006, .022, np.abs(y))[None, :, None]) * _st(.02, .05, X); w = .16 + .84 * w
    m = vdb.FloatGrid(); m.background = hw; m.copyFromArray((a * (1 - w) + b * w).astype(np.float32)); v, q = m.convertToQuads(0.); v = v * h + lo; q = q[:, ::-1]; v = _smooth(v, _edges(q), 14); t = BVHTree.FromPolygons(_V.tolist(), _F.tolist()); wt = np.array([W[_F[t.find_nearest(Vector(p))[2]]].mean(0) for p in v]); wt = _smooth(wt, _edges(q), 40); np.savez(c, v=v, f=q, w=wt); return v, q, wt
def footwear(boot, D, H, sd, k):
    """a leather shoe, or a riding boot up to the knee: upper, sole, heel. Local: ankle above the origin, x to the toes"""
    m = 1 if sd == 'L' else -1; Rz = D['foot' + sd]; A = H['foot' + sd]; kn = Rz.T @ (H['shin' + sd] - A); a0 = np.array([0, 0, A[2]]) / k; kn = kn / k; ud = _nz(kn); C = Clay((-.13, -.11, -.01), (.25, .11, .50 if boot else .16), .0026); C.D[:] = .2; at = lambda t: a0 + ud * t
    C.cone((-.034, 0, .054), (.090, 0, .050), .035, .045, .02, (1, 1, .95)); C.cone((.090, 0, .050), (.150, -m * .005, .040), .045, .041, .02, (1, 1, .78)); C.ell((.158, -m * .007, .036), (.062, .037, .026), .02); C.cone(at(.022), (.100, 0, .066), .043, .031, .03)
    if boot:
        C.cone((-.020, 0, .055), at(.03), .038, .047, .02); bk = np.array([-.012, 0, 0]); C.cone(at(.02), at(.19) + bk, .048, .069, .03); C.cone(at(.19) + bk, at(.36) + bk * .6, .070, .073, .03)
        C.relief(lambda g: np.maximum(0, np.sin((g[:, 2] + .35 * g[:, 0]) * 230 + 1.3 * np.sin(g[:, 1] * 60))) ** 1.5 * _st(.075, .11, g[:, 2]) * (1 - _st(.16, .24, g[:, 2])), .0032, deep=.012)
    else:
        C.cone((-.020, 0, .055), at(.0), .037, .041, .02)
        C.relief(lambda g: (1 - _st(.0010, .0022, np.abs(g[:, 0] - .150))) * (g[:, 2] > .03), -.0014, deep=.01); C.relief(lambda g: (np.abs(g[:, 1]) < .016) * (g[:, 0] > .045) * (g[:, 0] < .105) * _st(.2, .7, np.sin((g[:, 0] - .045) * 2 * pi / .012)) * (g[:, 2] > .06), .0022, deep=.01)
        C.relief(lambda g: (1 - _st(.0008, .002, np.abs(np.abs(g[:, 1]) - .026 - .2 * np.maximum(0, .1 - g[:, 0])))) * (g[:, 0] > .02) * (g[:, 0] < .115) * (g[:, 2] > .05), -.0012, deep=.01)
    g = C.grid(); X_, Z_ = g[..., 0], g[..., 2]; rim = ((g - a0) @ ud - ((.300 + .25 * X_) if boot else (.012 + .10 * X_))); C.D = np.maximum(np.maximum(C.D, .021 - Z_), np.where(Z_ > .07, rim, -1)).astype(np.float32); kz = int(round((.030 + .01) / C.h)); sl = C.D[:, :, kz]; out = []; th = np.linspace(0, 2 * pi, 120, endpoint=False); rr = []
    for t in th:
        q = np.arange(.01, .2, .0008); px, py = .055 + q * cos(t), q * sin(t); a = np.clip(((px + .13) / C.h).round().astype(int), 0, sl.shape[0] - 1); b = np.clip(((py + .11) / C.h).round().astype(int), 0, sl.shape[1] - 1); ins = sl[a, b] < 0; rr.append(q[np.where(ins)[0].max()] if ins.any() else .02)
    rr = np.array(rr); 
    for _ in range(4): rr = .25 * np.roll(rr, 1) + .5 * rr + .25 * np.roll(rr, -1)
    O = np.stack([.055 + (rr + .0032) * np.cos(th), (rr + .0032) * np.sin(th)], 1); v, q = C.mesh(); v = _smooth(v.astype(float), _edges(q), 2, .7)
    def slab(P, zt, zb):
        n = len(P); c = P.mean(0); I = c + (P - c) * .975; top, bot = zt(P[:, 0]), zb(P[:, 0]); V = np.concatenate([np.c_[I, top], np.c_[P, top - .0015], np.c_[P, bot + .0015], np.c_[I, bot], [[*c, top.mean()], [*c, bot.mean()]]]); F = [[a * n + i, a * n + (i + 1) % n, (a + 1) * n + (i + 1) % n, (a + 1) * n + i][::-1] for a in range(3) for i in range(n)] + [[4 * n, i, (i + 1) % n] for i in range(n)] + [[4 * n + 1, 3 * n + (i + 1) % n, 3 * n + i] for i in range(n)]; return V, F
    spring = lambda x: .006 * _st(.13, .23, x); hp = O[O[:, 0] < .004]; hp = hp[np.argsort(np.arctan2(hp[:, 1], hp[:, 0] + .03))]; G = lambda v: (np.asarray(v) * k) @ Rz.T + np.array([A[0], A[1], 0])
    out.append(('boot' if boot else 'shoe', 'leather', G(v), q)); V, F = slab(O, lambda x: .0225 + spring(x) * .3, lambda x: .011 * (1 - _st(.03, .085, x)) + spring(x)); out.append(('sole', 'sole', G(V), F)); V, F = slab(hp, lambda x: 0 * x + .013, lambda x: 0 * x); out.append(('heel', 'sole', G(V), F)); return out
def figure(kind, p, size, table=None, cache=None):
    """everything of one man as [(name, material, V, F)], seated, local frame"""
    W = _weights(); D, H = pose(p, size); 
    import pickle
    if cache and os.path.exists(cache): X = pickle.load(open(cache, 'rb'))
    else:
        X = dress(W, D, H, size, kind, log=lambda *a: print(*a, flush=True))
        if cache: pickle.dump(X, open(cache, 'wb'))
    E = _edges(_F); out = []; hd = W[:, _IX['head']] + .6 * W[:, _IX['neck']]; ft = W[:, _IX['footL']] + W[:, _IX['footR']]
    V = _smooth(_V, E, p.get('blank', 26), np.clip(hd, 0, 1)); V = _smooth(V, E, 40, np.clip(ft * 1.5, 0, 1)); V = V + _norm(V, _F) * (.012 * np.clip(ft * 1.5, 0, 1))[:, None]; V[:, 2] = np.maximum(V[:, 2], -.004); hand = W[:, _IX['handL']] + W[:, _IX['handR']] + W[:, _IX['fore2L']] + W[:, _IX['fore2R']]
    B = skin(V, W, D, H, size); i, f = _cut(hand > .3); out.append(('skin', 'skin', B[i], f)); hv, hf, hw = blankhead(W); out.append(('head', 'skin', skin(hv, hw, D, H, size), hf)); i, f = _cut((ft + W[:, _IX['shinL']] + W[:, _IX['shinR']] > .8) & (_V[:, 2] < .15) & (_V[:, 2] > .07)); out.append(('sock', 'dark', skin(_V, W, D, H, size)[i], f))
    for sd in 'LR': out += footwear(kind == 'uniform', D, H, sd, size)
    for n, (x, f, i, P0) in X.items() if False else [(n, X[n]) for n in ('jacket', 'trousers')]:
        x = _smooth(_rimsmooth(x, f), _edges(f), 3 if n == 'jacket' else 1, .8)
        el = lambda A: np.linalg.norm(A[f] - A[np.roll(f, -1, 1)], axis=2); 
        if n == 'jacket': vt = (P0[:, 0] < 0) * (1 - _st(.05, .09, np.abs(P0[:, 1]))) * (1 - _st(.78, .82, P0[:, 2])); f = f[~((np.abs(P0[f][:, :, 1]).max(1) < .045) & (P0[f][:, :, 2].min(1) < .735) & (P0[f][:, :, 0].max(1) < 0))]; x = _smooth(x, _edges(f), 40, vt)
        f = f[(el(x) / np.maximum(el(P0), .002)).max(1) < (2.4 if n == 'jacket' else 9)]           # torn threads at the vent
        if n == 'trousers':
            cr = _st(.72, .78, P0[:, 2]) * (1 - _st(.94, .98, P0[:, 2])) * (1 - _st(.07, .12, np.abs(P0[:, 1]))); x = _smooth(x, _edges(f), 45, cr)
            if kind == 'uniform': f = f[(P0[f][:, :, 2] > .352 + .045 * _st(.02, -.03, P0[f][:, :, 0])).all(1)]
        up = np.where(P0[:, 1] > 0, p['armL']['w'][2] > .75, p['armR']['w'][2] > .75)
        if table: q = up & (x[:, 0] > table) & (x[:, 2] < .772) & (x[:, 2] > .66) & (n == 'jacket') & (_V[i, 2] < 1.25) & (np.abs(_V[i, 1]) > .2); x[q, 2] = .772
        if n == 'jacket':                                                # calm the front, where things are sewn on
            y0, z0 = np.abs(P0[:, 1]), P0[:, 2]; fr = (P0[:, 0] > .02) * _st(1.07, 1.12, z0) * (1 - _st(1.36, 1.40, z0)); x = _smooth(x, _edges(f), 34 if kind == 'uniform' else 14, .6 * fr * (1 - _st(.15, .19, y0)))
            if kind != 'uniform': x = _smooth(x, _edges(f), 60, fr * (1 - _st(.055, .11, y0)))
        X[n] = (x, f, i, P0); out.append((n, 'cloth', x, f))
    x, f, i, P0 = X['jacket']; return out + outfit(kind, Bind(_rimsmooth(P0, f), f, x), D, H, size)
