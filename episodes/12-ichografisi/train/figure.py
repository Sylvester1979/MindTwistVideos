"""Grey stand-ins, as documentaries use them: an anatomical body (Blender Studio Human Base Meshes, CC0), boned, posed, dressed, one matt grey.
Local frame: facing +x, his left +y, seat centre at the origin, floor z = 0, metres. Runs inside build.py's namespace."""
_B = np.load('/home/user/ep12/hbm/body1.npz'); _V = np.stack([-_B['v'][:, 1], _B['v'][:, 0], _B['v'][:, 2]], 1).astype(np.float64); _F = _B['f']
J = dict(pelvis=(-.02, 0, .93), waist=(-.012, 0, 1.06), chest=(-.012, 0, 1.22), neck=(-.045, 0, 1.415), head=(-.012, 0, 1.505), top=(-.01, 0, 1.69),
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
    global _WG; c = '/home/user/ep12/hbm/weights1.npz'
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
def _along(s, a='elb', b='wri'): d = JJ[b + s] - JJ[a + s]; return ((_V - JJ[a + s]) @ d) / (d @ d)
def _mesh(name, V, F, col=None):
    me = bpy.data.meshes.new(name); me.from_pydata(np.asarray(V).tolist(), [], np.asarray(F).tolist()); me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); o = bpy.data.objects.new(name, me); (col or S.collection).objects.link(o); return o
def garments(W):
    N = _norm(_V, _F); E = _edges(_F); armw = sum(W[:, _IX[n + s]] for n in ('arm', 'fore', 'fore2') for s in 'LR'); hand = W[:, _IX['handL']] + W[:, _IX['handR']]; low = _st(.92, .86, _V[:, 2]) if False else 0
    hd = W[:, _IX['head']] + W[:, _IX['neck']]; isarm = (np.abs(_V[:, 1]) > .19) & (_V[:, 2] < 1.33) & (armw + hand > .5); t = np.where(_V[:, 1] > 0, _along('L'), _along('R')); G = {}
    trunk = _smooth(_V, E, 90, (1 - np.clip(armw + hand, 0, 1)) * (hd < .3)); trunk = _smooth(trunk, E, 12, np.clip(armw, 0, 1) * (hand < .1))
    def off(P, d): g = np.sum((P - _V) * N, 1); return P + N * np.maximum(0, d - g)[:, None]
    waist = .018 * np.exp(-((_V[:, 2] - 1.05) / .09) ** 2) * ~isarm; sl = np.where(isarm, .014 + .006 * _st(.2, 1, t), .012 + waist)
    jm = ((isarm & (t < .955)) | (~isarm & (_V[:, 2] > .80) & (hand < .05) & (_V[:, 2] < 1.415 + .030 * _st(.03, -.06, _V[:, 0])) & (hd < .97))); G['jacket'] = (jm, off(trunk, sl))
    leg = W[:, _IX['thighL']] + W[:, _IX['thighR']] + W[:, _IX['shinL']] + W[:, _IX['shinR']] + W[:, _IX['pelvis']]; tm = ~isarm & (hand < .05) & (_V[:, 2] < 1.02) & (_V[:, 2] > .115); G['trousers'] = (tm, off(_smooth(_V, E, 25), .010 + .010 * _st(.75, .5, _V[:, 2])))
    return G
def dress(W, D, H, k, frames=60, settle=34, table=None, only=None, log=print):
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
    body = animated('body', _V, W, _F); body.modifiers.new('c', 'COLLISION'); body.collision.thickness_outer = .003; body.collision.thickness_inner = .01; body.collision.cloth_friction = 12; G = garments(W); S.gravity = (0, 0, -9.81)
    for name, (mask, P) in G.items():
        if only and name not in only: continue
        i, f = _cut(mask); Wg = W[i].copy(); Wg = _smooth(Wg, _edges(f), 6); o = animated(name, P[i], Wg, f); z = _V[i, 2]; ed = _edges(f); cnt = np.unique(np.sort(np.concatenate([f[:, [a, (a + 1) % 4]] for a in range(4)]), 1), axis=0, return_counts=True); rim = np.zeros(len(i), bool); rim[cnt[0][cnt[1] == 1].ravel()] = True
        pin = np.full(len(i), .02); sh = _st(1.33, 1.39, z) * (name == 'jacket'); pin = np.maximum(pin, .9 * sh); pin = np.where(rim & (np.abs(_V[i, 1]) > .3), .55, pin); pin = np.maximum(pin, (name == 'trousers') * np.where(z > .98, .9, .03)); g = o.vertex_groups.new(name='pin')
        for v in np.unique(pin.round(2)): g.add(np.where(pin.round(2) == v)[0].tolist(), float(v), 'REPLACE')
        m = o.modifiers.new('cloth', 'CLOTH'); c = m.settings; c.quality = 9; c.mass = .35; c.air_damping = 2; c.tension_stiffness = c.compression_stiffness = 22; c.shear_stiffness = 9; c.bending_stiffness = 1.6; c.tension_damping = c.compression_damping = 12; c.shear_damping = 8; c.bending_damping = .8; c.vertex_group_mass = 'pin'; c.pin_stiffness = 1.0
        q = m.collision_settings; q.use_collision = True; q.distance_min = .004; q.collision_quality = 3; q.use_self_collision = True; q.self_distance_min = .004; m.point_cache.frame_start = 1; m.point_cache.frame_end = frames + settle
        for h in S.objects:
            if h is not o and h is not body: h.hide_viewport = True
        for fnr in range(1, frames + settle + 1): S.frame_set(fnr)
        e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); X = np.empty(len(i) * 3, np.float32); e.data.vertices.foreach_get('co', X); X = X.reshape(-1, 3).astype(np.float64); out[name] = (X, f, i, P[i]); log(name, len(i), 'verts', round(time.time() - t0, 1), 's', X.min(0).round(2), X.max(0).round(2)); bpy.data.objects.remove(o)
    out['body'] = (skin(_V, W, D, H, k), _F); bpy.data.objects.remove(body); S.frame_set(1); return out
