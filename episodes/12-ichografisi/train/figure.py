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
