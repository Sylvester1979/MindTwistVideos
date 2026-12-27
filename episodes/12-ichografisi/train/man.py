"""The four men from one ready-made seated figure (CC BY 4.0, see facts.md): clay heads (face.py), bones, new poses, and for the two officers a closed tunic, breeches and boots.
python man.py prep model.glb   -> base/raw.npz      python man.py h m r k   -> fig/<who>.pkl  (same format as fig_make.py, read by shot.py)
Local frame: facing +x, his left +y, floor z = 0, metres. Needs: bpy, numpy, scipy, scikit-image."""
import sys, os, pickle, numpy as np, scipy.sparse as sp, scipy.sparse.csgraph
from scipy.sparse.linalg import cg
from scipy.spatial import cKDTree
import bpy
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from math import sin, cos, pi, radians
E12 = os.environ.get('EP12', '/home/user/ep12') + '/'; BASE = E12 + 'base/'; HERE = os.path.dirname(os.path.abspath(__file__)); SC, SHIFT, LIFT = .70, .14, .092
def nz(a): a = np.asarray(a, float); return a / np.linalg.norm(a)
def st(a, b, x): t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def prep(glb):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=glb); o = [o for o in bpy.context.scene.objects if o.type == 'MESH'][0]; bpy.context.view_layer.update(); me = o.data
    img = [l.from_node.image for m in me.materials for l in m.node_tree.links if l.to_socket.name == 'Base Color'][0]; w, h = img.size; px = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(px); px = px.reshape(h, w, 4)[..., :3]
    V = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', V); M = np.array(o.matrix_world); V = V.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; me.calc_loop_triangles(); T = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('vertices', T); Q = np.empty_like(T); me.loop_triangles.foreach_get('loops', Q)
    uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2); c = px[np.clip((uv[:, 1] * h).astype(int), 0, h - 1), np.clip((uv[:, 0] * w).astype(int), 0, w - 1)]
    u, ix = np.unique(np.round(V, 6), axis=0, return_inverse=True); T = ix.ravel()[T].reshape(-1, 3); C = np.zeros((len(u), 3)); n = np.zeros(len(u)); np.add.at(C, T.ravel(), c[Q]); np.add.at(n, T.ravel(), 1); T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]
    os.makedirs(BASE, exist_ok=True); np.savez(BASE + 'raw.npz', v=np.stack([-u[:, 1], u[:, 0], u[:, 2] - u[:, 2].min()], 1), f=T, c=C / n[:, None])
# ---------------------------------------------------------------- mesh helpers
def lap(F, n):
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); e = np.unique(np.sort(e, 1), axis=0); A = sp.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (n, n)).tocsr(); A = A + A.T; d = np.asarray(A.sum(1)).ravel(); return sp.diags(1 / np.maximum(d, 1)) @ A, d
def smooth(V, P, d, lam):                                               # implicit: features smaller than ~ edge * sqrt(lam) melt, lam per vertex
    W = sp.diags(np.maximum(d, 1)); i = np.where(lam > 1e-3)[0]; X = V.copy(); lam = np.asarray(lam, float); L = (sp.identity(len(V)) - P).tocsr(); S = (sp.diags(1 / lam[i]) + L[i][:, i]); w = np.maximum(d[i], 1); S = sp.diags(w) @ S; o = np.ones(len(V), bool); o[i] = False; R = V[i] / lam[i][:, None] - L[i][:, o] @ V[o]; R = R * w[:, None]
    M = sp.diags(1 / S.diagonal())
    for k in range(V.shape[1]): X[i, k] = cg(S, R[:, k], x0=V[i, k], rtol=1e-6, maxiter=3000, M=M)[0]
    return X
def creases(V, X, F, P, d, lam):                                        # the folds and the lapel of the model at rest, turned with the clay and laid back on the smoothed part
    U = smooth(V, P, d, lam); D = V - U; i = np.where(lam > 1e-3)[0]
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); e = np.concatenate([e, e[:, ::-1]]); M = np.zeros((len(V), 3, 3)); a, b = U[e[:, 1]] - U[e[:, 0]], X[e[:, 1]] - X[e[:, 0]]; np.add.at(M, e[:, 0], b[:, :, None] * a[:, None, :])
    nu, nx = normals(U, F), normals(X, F); s = np.abs(np.trace(M, axis1=1, axis2=2))[:, None, None] + 1e-9; M = M + s * nx[:, :, None] * nu[:, None, :]
    for _ in range(3): M = .5 * M + .5 * (P @ M.reshape(len(V), 9)).reshape(-1, 3, 3)
    u, _, vt = np.linalg.svd(M[i]); g = np.sign(np.linalg.det(u @ vt)); u[:, :, 2] *= g[:, None]; R = u @ vt; O = np.zeros_like(V); O[i] = np.einsum('nij,nj->ni', R, D[i]); l = np.linalg.norm(O, axis=1, keepdims=True); print('creases mm', np.percentile(l[i] * 1000, (50, 90, 99, 100)).round(1)); return O * np.minimum(1, .016 / np.maximum(l, 1e-9))
def fair(V, P, d, m): lam = np.where(m, 1e7, 0.); return smooth(V, P, d, lam)     # membrane across a region
def normals(V, F):
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); N = np.zeros_like(V); [np.add.at(N, F[:, i], n) for i in range(3)]; return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
def sub(V, F, keep): f = F[keep]; i = np.unique(f); r = np.full(len(V), -1); r[i] = np.arange(len(i)); return i, r[f]
# ---------------------------------------------------------------- bones, joints read off the mesh (after scale, shift and lift)
J = dict(pelvis=(-.05, 0, .56), waist=(-.05, 0, .71), chest=(-.06, 0, .90), neck=(-.045, 0, 1.165), head=(-.015, 0, 1.235), top=(.0, 0, 1.42),
         colL=(-.06, .04, 1.11), shoL=(-.065, .185, 1.075), elbL=(-.035, .262, .790), wriL=(.150, .172, .722), hndL=(.235, .105, .665), colR=(-.06, -.04, 1.11), shoR=(-.065, -.185, 1.075), elbR=(-.035, -.262, .785), wriR=(.128, -.098, .765), hndR=(.185, -.005, .765),
         hipL=(-.03, .095, .560), kneL=(.335, .165, .560), ankL=(.285, .085, .135), toeL=(.480, .080, .03), hipR=(-.03, -.095, .560), kneR=(.335, -.185, .560), ankR=(.285, -.135, .135), toeR=(.480, -.150, .03)); J = {k: np.array(v, float) for k, v in J.items()}
BONES = [('pelvis', 'pelvis', 'waist', None), ('spine', 'waist', 'chest', 'pelvis'), ('chest', 'chest', 'neck', 'spine'), ('neck', 'neck', 'head', 'chest'), ('head', 'head', 'top', 'neck')]
for s in 'LR': BONES += [('col' + s, 'col' + s, 'sho' + s, 'chest'), ('arm' + s, 'sho' + s, 'elb' + s, 'col' + s), ('fore' + s, 'elb' + s, 'wri' + s, 'arm' + s), ('hand' + s, 'wri' + s, 'hnd' + s, 'fore' + s), ('thigh' + s, 'hip' + s, 'kne' + s, 'pelvis'), ('shin' + s, 'kne' + s, 'ank' + s, 'thigh' + s), ('foot' + s, 'ank' + s, 'toe' + s, 'shin' + s)]
IX = {b[0]: i for i, b in enumerate(BONES)}
def lift(z): return z + LIFT * st(.10, .42, z)
def split(V, F, A, f):                                                   # cut the triangles along f = 0, so that a border between two materials is a clean line
    g = np.where(np.abs(f) < 1e-9, 1e-9, f); sg = g > 0; m = sg[F].sum(1); cut = (m == 1) | (m == 2); T = F[cut]; one = np.where((m[cut] == 1)[:, None], sg[T], ~sg[T]).argmax(1); r = np.arange(len(T)); a, b, c = T[r, one], T[r, (one + 1) % 3], T[r, (one + 2) % 3]
    e = np.concatenate([np.c_[a, b], np.c_[a, c]]); e.sort(1); u, ix = np.unique(e, axis=0, return_inverse=True); ix = ix.ravel() + len(V); t = np.clip(g[u[:, 0]] / (g[u[:, 0]] - g[u[:, 1]]), .04, .96)[:, None]; mix = lambda q: np.concatenate([q, q[u[:, 0]] * (1 - t) + q[u[:, 1]] * t]); p, q = ix[:len(T)], ix[len(T):]
    fn = np.concatenate([f, np.zeros(len(u))]); return mix(V), np.concatenate([F[~cut], np.c_[a, p, q], np.c_[p, b, c], np.c_[p, c, q]]), [mix(k) for k in A], fn
def base():
    c = BASE + 'base2.npz'
    if os.path.exists(c): d = np.load(c); return [d[k] for k in ('v', 'f', 'lab', 'fl', 'w', 'part')]
    d = np.load(BASE + 'raw.npz'); V = d['v'] * SC + (SHIFT, 0, 0); F = d['f']; C = d['c']; V[:, 2] = lift(V[:, 2]); n = len(V); P, dg = lap(F, n); z = V[:, 2]; mx, mn = C.max(1), C.min(1); sat = (mx - mn) / np.maximum(mx, 1e-3)
    lab = np.zeros(n, int); lab[(mx > .45) & (sat < .25)] = 1; lab[(C[:, 0] - C[:, 2] > .12) & (mx > .25)] = 2; lab[(z < .136)] = 3
    neck = 1.165 + .30 * np.clip(-.02 - V[:, 0], 0, .2); lab[(z > neck + .02) & (lab != 1)] = 2; lab[z > 1.27] = 2; lab[(V[:, 0] > .015) & (z > 1.150) & (np.abs(V[:, 1]) < .075) & ((lab != 1) | (z > 1.185))] = 2; H = np.eye(4)[lab]            # 0 cloth 1 shirt 2 skin 3 shoe; hair counts as head
    for _ in range(12): H = .5 * H + .5 * (P @ H)
    H[z > 1.27] = (0, 0, 1, 0)
    for k in (3, 2, 1): f = H[:, k] - np.delete(H, k, 1).max(1); V, F, (H,), f = split(V, F, [H], f)
    lab = H.argmax(1); fl = H[F].mean(1).argmax(1); n = len(V); P, dg = lap(F, n); z = V[:, 2]
    hd = (lab == 2) & (z > 1.10)
    N = normals(V, F)
    # which points belong to the arm beyond the elbow (1 left, 2 right) and which only touch it: the hands are fused with the shirt and the thigh in the model
    e = F[(fl == 1)]; g = sp.coo_matrix((np.ones(len(e) * 2), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 2]])), (n, n)); _, cc = sp.csgraph.connected_components(g, directed=False); front = cc == np.bincount(cc[lab == 1]).argmax(); part = np.zeros(n); free = np.zeros(n, bool)
    for i, s in enumerate('LR'):
        A, B = J['elb' + s], J['wri' + s]; ab = B - A; t = (V - A) @ ab / (ab @ ab); q = V - (A + np.clip(t, 0, 1)[:, None] * ab); r = np.linalg.norm(q, axis=1); out = (N * q).sum(1) / np.maximum(r, 1e-6); near = np.linalg.norm(V - J['hnd' + s], axis=1) < .16
        m = ((lab == 0) & (r < .088) & (out > .25) & (t > .0) & (t < 1.15)) | ((lab == 2) & (z < 1.) & near & (V[:, 1] * (1 if s == 'L' else -1) > (.0 if s == 'L' else -.09))) | ((lab == 1) & ~front & (r < .075)); m &= part == 0
        if s == 'L': m &= ~((lab == 2) & (z > .735) & (V[:, 1] < .10))
        A2 = J['sho' + s]; ab = A - A2; tu = (V - A2) @ ab / (ab @ ab); q = V - (A2 + np.clip(tu, 0, 1)[:, None] * ab); ru = np.linalg.norm(q, axis=1); ou = (N * q).sum(1) / np.maximum(ru, 1e-6); m |= (lab == 0) & (tu > .42) & (ru < .095) & (ou > .20) & (part == 0) & (tu < 1.3)
        h = m.astype(float)
        for _ in range(10): h = .5 * h + .5 * (P @ h)
        part[(h > .5) & (part == 0)] = i + 1; free |= (tu < .50) & (ru < .17) & (z > .93)
    # bone heat on a light copy, then carried over
    bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; me = bpy.data.meshes.new('b'); me.from_pydata(V.tolist(), [], F.tolist()); o = bpy.data.objects.new('b', me); S.collection.objects.link(o); m = o.modifiers.new('d', 'DECIMATE'); m.ratio = .10; me2 = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = me2
    am = bpy.data.armatures.new('a'); ao = bpy.data.objects.new('a', am); S.collection.objects.link(ao); vl = bpy.context.view_layer; vl.objects.active = ao; bpy.ops.object.mode_set(mode='EDIT')
    for b, h, t, p in BONES: e = am.edit_bones.new(b); e.head, e.tail = J[h], J[t]; e.parent = am.edit_bones[p] if p else None
    bpy.ops.object.mode_set(mode='OBJECT'); [x.select_set(False) for x in S.objects]; o.select_set(True); ao.select_set(True); vl.objects.active = ao; bpy.ops.object.parent_set(type='ARMATURE_AUTO'); W2 = np.zeros((len(me2.vertices), len(BONES))); ix = {g.index: IX[g.name] for g in o.vertex_groups}
    for v in me2.vertices:
        for g in v.groups: W2[v.index, ix[g.group]] = g.weight
    print('unweighted', (W2.sum(1) < .01).sum(), 'of', len(W2)); V2 = np.array([v.co for v in me2.vertices]); N2 = np.array([v.normal for v in me2.vertices]); dd, ii = cKDTree(np.c_[V2, N2 * .02]).query(np.c_[V, N * .02], k=4); q = 1 / (dd + 1e-4); W = (W2[ii] * q[..., None]).sum(1) / q.sum(1, keepdims=True)
    W[hd & (z > 1.24)] = np.eye(len(BONES))[IX['head']]; ids = lambda *n: [IX[k] for k in n]; body = ids('pelvis', 'spine', 'chest', 'neck', 'thighL', 'thighR', 'shinL', 'shinR')
    for i, s in enumerate('LR'): W[np.ix_(part == i + 1, [k for k in range(len(BONES)) if k not in ids('arm' + s, 'fore' + s, 'hand' + s)])] = 0
    b0 = (part == 0) & ~free; W[np.ix_(b0, ids('foreL', 'foreR', 'handL', 'handR'))] = 0; W[np.ix_(front, ids('armL', 'armR'))] = 0; W += 1e-9; W[:, ids('footL', 'footR')] -= 1e-9; W /= W.sum(1, keepdims=True)
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); q = (part[e[:, 0]] != part[e[:, 1]]) & ~(free[e[:, 0]] | free[e[:, 1]]); e = e[~q]; A = sp.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (n, n)); A = (A + A.T).tocsr(); P2 = sp.diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A
    for _ in range(16): W = .5 * W + .5 * (P2 @ W)
    W /= np.maximum(W.sum(1, keepdims=True), 1e-9); part = np.where(free, 9, part); np.savez(c, v=V, f=F, lab=lab, fl=fl, w=W, part=part); return V, F, lab, fl, W, part
def unstick(V, F, fl, part, onarm):
    """part hand and sleeve from what they rest on: cut a strip along the contact, tidy the rims, close the holes. Returns the new mesh, its labels, and which points are new or near a cut"""
    import bmesh; q = part[F]; bad = ((q == 9).sum(1) == 0) & (q.max(1) != q.min(1)); A = lap(F, len(V))[0]; b = np.zeros(len(V)); b[F[bad].ravel()] = 1; A = (A > 0).astype(float)
    for _ in range(2): b = ((A @ b + b) > 0).astype(float)
    fr = part == 9; keep = ~(bad | ((b[F].min(1) > 0) & ~fr[F].any(1) & (fl != 2)))
    for it_ in range(300):                                                # no ears, no pinched points, no crumbs
        G = F[keep]; e = np.sort(np.concatenate([G[:, [0, 1]], G[:, [1, 2]], G[:, [2, 0]]]), 1); u, ix, c = np.unique(e, axis=0, return_inverse=True, return_counts=True); rim = (c[ix.ravel()] == 1).reshape(3, -1); cnt = np.bincount(u[c == 1].ravel(), minlength=len(V)); g = sp.coo_matrix((np.ones(len(u)), (u[:, 0], u[:, 1])), (len(V),) * 2); _, cc = sp.csgraph.connected_components(g, directed=False); sz = np.bincount(cc[G[:, 0]], minlength=cc.max() + 1)
        w = (rim.sum(0) >= 2) | (cnt[G] > 2).any(1) | (sz[cc[G[:, 0]]] < 1500); 
        if not w.any(): break
        keep[np.where(keep)[0][w]] = False
    me = bpy.data.meshes.new('u'); G = F[keep]; me.from_pydata(V.tolist(), [], G.tolist()); bm = bmesh.new(); bm.from_mesh(me); lay = bm.faces.layers.int.new('l'); bm.verts.ensure_lookup_table(); n0 = len(V); rimv = np.unique(u[c == 1])
    for f, l in zip(bm.faces, fl[keep]): f[lay] = int(l) + 1
    nb = {}
    for p, q in u[c == 1]: nb.setdefault(p, []).append(q); nb.setdefault(q, []).append(p)
    polys, seen = [], set()
    for v0 in nb:
        if v0 in seen: continue
        L_, pv, v = [v0], None, v0; seen.add(v0)
        while True:
            nx = [k for k in nb[v] if k != pv and k not in seen]
            if not nx: break
            pv, v = v, nx[0]; seen.add(v); L_.append(v)
        n = len(L_); k = onarm[L_].astype(float); w = np.exp(-.5 * (np.arange(-20, 21) / 8.) ** 2); k = sum(q * np.roll(k, j) for q, j in zip(w / w.sum(), range(-20, 21))) > .5                 # a rim that runs along the arm and back along the body is two holes
        if k.all() or not k.any() or n < 60: polys.append(L_); continue
        s0 = int(np.where(~k & np.roll(k, -1))[0][0]) + 1; o_ = [L_[(s0 + j) % n] for j in range(n)]; k = np.roll(k, -s0); rest, run = [], []
        for v, a in list(zip(o_, k)) + [(None, False)]:
            if a: run.append(v); continue
            if run: polys.append(run) if len(run) > 2 else None; rest += [run[0], run[-1]] if len(run) > 1 else run; run = []
            if v is not None: rest.append(v)
        polys.append(rest) if len(rest) > 2 else None
    r = []
    print("tidy rounds", it_)
    for p in [p for p in polys if len(p) > 2]:
        try: r.append(bm.faces.new([bm.verts[int(i)] for i in p]))
        except ValueError as e: print('hole left open', len(p), e)
    print('cut', (~keep).sum(), 'faces, filled', [len(p) for p in polys])
    for f in r: k = [g[lay] for e in f.edges for g in e.link_faces if g[lay]]; f[lay] = max(set(k), key=k.count) if k else 1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); new = set(bmesh.ops.triangulate(bm, faces=r)['faces'])
    for _ in range(6):
        E = {e for f in new if f.is_valid for e in f.edges if e.calc_length() > .007 and all(g in new for g in e.link_faces)}
        if not E: break
        res = bmesh.ops.subdivide_edges(bm, edges=list(E), cuts=1); fs = {g for g in res['geom'] if isinstance(g, bmesh.types.BMFace)} | {f for f in new if f.is_valid}; new = {f for f in fs if f.is_valid and len(f.verts) == 3} | set(bmesh.ops.triangulate(bm, faces=[f for f in fs if f.is_valid and len(f.verts) > 3])['faces'])
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3]); bm.verts.index_update(); X = np.array([v.co for v in bm.verts]); G = np.array([[v.index for v in f.verts] for f in bm.faces]); L = np.array([f[lay] - 1 for f in bm.faces]); bm.free()
    near = np.zeros(len(X)); near[n0:] = 1; near[rimv] = 1; P = lap(G, len(X))[0] > 0
    for _ in range(4): near = ((P @ near + near) > 0).astype(float)
    return X, G, np.maximum(L, 0), near > 0, n0
def mirrored(V, F, W, Jt):
    sw = [IX[b[0][:-1] + {'L': 'R', 'R': 'L'}[b[0][-1]]] if b[0][-1] in 'LR' else IX[b[0]] for b in BONES]; return V * (1, -1, 1), F[:, ::-1], W[:, sw], {k: Jt[k[:-1] + {'L': 'R', 'R': 'L'}[k[-1]] if k[-1] in 'LR' else k] * (1, -1, 1) for k in Jt}
# ---------------------------------------------------------------- pose
def ax(a, deg): return np.array(Matrix.Rotation(radians(deg), 3, a))
def mr(a, b): return np.array(Vector(nz(a)).rotation_difference(Vector(nz(b))).to_matrix())
def pose(p, Jt):
    """p: turns (deg) of the trunk as (bend, twist); arm: wrist target w, elbow side e, finger direction f, palm direction n; leg: (dx, dy) of the foot, dy of the knee"""
    D, H = {}, {}; H['pelvis'] = Jt['pelvis']; D['pelvis'] = ax('Y', p.get('pel', 0)); at = lambda par, j: H[par] + D[par] @ (Jt[j] - Jt[[b[1] for b in BONES if b[0] == par][0]])
    for n, a, b, par in BONES[1:5]: H[n] = at(par, a); y, z = p.get(n, (0, 0)); D[n] = ax('Z', z) @ D[par] @ ax('Y', y)
    for s, sg in (('L', 1), ('R', -1)):
        H['col' + s] = at('chest', 'col' + s); D['col' + s] = D['chest']; H['arm' + s] = at('col' + s, 'sho' + s); a = p.get('arm' + s); S0 = H['arm' + s]
        if a is None:
            for n, j in (('arm', 'sho'), ('fore', 'elb'), ('hand', 'wri')): D[n + s] = D['chest']; H[n + s] = at('chest', j + s)
        else:
            u0, f0, h0 = Jt['elb' + s] - Jt['sho' + s], Jt['wri' + s] - Jt['elb' + s], Jt['hnd' + s] - Jt['wri' + s]; L1, L2 = np.linalg.norm(u0), np.linalg.norm(f0); W0 = np.array(a['w'], float); d = W0 - S0; r = np.linalg.norm(d); m = (L1 + L2) * .985
            if r > m: print('REACH', s, round(r - m, 3)); W0 = S0 + d / r * m; d = W0 - S0; r = m
            u = d / r; x = (r * r + L1 * L1 - L2 * L2) / (2 * r); h = np.sqrt(max(0, L1 * L1 - x * x)); e = np.array(a.get('e', (-.3, sg * .6, -1)), float); e = nz(e - u * (e @ u)); E = S0 + u * x + e * h
            hinge0, hinge1 = nz(np.cross(u0, f0)), nz(np.cross(E - S0, W0 - E)); fr = lambda t, h: np.stack([nz(t), h, np.cross(nz(t), h)], 1); D['arm' + s] = fr(E - S0, hinge1) @ fr(u0, hinge0).T; Df = fr(W0 - E, hinge1) @ fr(f0, hinge0).T; H['fore' + s] = E; H['hand' + s] = W0; q = Df
            if 'f' in a:
                f = nz(a['f']); q = mr(Df @ h0, f) @ Df
                if 'n' in a: n1 = q @ PALM[s]; n1 = nz(n1 - f * (n1 @ f)); n2 = np.array(a['n'], float); n2 = nz(n2 - f * (n2 @ f)); an = np.arctan2(np.cross(n1, n2) @ f, n1 @ n2); q = np.array(Matrix.Rotation(an, 3, Vector(f))) @ q; Df = np.array(Matrix.Rotation(an * .5, 3, Vector(nz(W0 - E)))) @ Df
            D['fore' + s] = Df; D['hand' + s] = q
        H['thigh' + s] = Jt['hip' + s]; l = np.array(p.get('leg' + s, (0, 0, 0)), float) + (0, (.050 if Jt['kne' + s][1] > 0 else -.050) if abs(Jt['ank' + s][1]) < .1 else (.034 if Jt['kne' + s][1] > 0 else -.034), 0); K = Jt['kne' + s] + (0, l[2], 0); A = Jt['ank' + s] + (l[0], l[1], 0); D['thigh' + s] = mr(Jt['kne' + s] - Jt['hip' + s], K - Jt['hip' + s]); H['shin' + s] = K; D['shin' + s] = mr(Jt['ank' + s] - Jt['kne' + s], A - K); H['foot' + s] = K + D['shin' + s] @ (Jt['ank' + s] - Jt['kne' + s]); H['foot' + s][2] = Jt['ank' + s][2]; D['foot' + s] = ax('Z', p.get('toe' + s, sg * 5))
    return D, H
def skin(V, W, D, H, Jt):                                                # dual quaternion blend
    Q = np.zeros((len(BONES), 4)); T = np.zeros((len(BONES), 4))
    for i, (n, a, b, p) in enumerate(BONES):
        q = np.array(Matrix(D[n]).to_quaternion())
        if i and q @ Q[IX[p]] < 0: q = -q
        t = H[n] - D[n] @ Jt[a]; Q[i] = q; w, x, y, z = q; tx, ty, tz = t; T[i] = .5 * np.array([-tx * x - ty * y - tz * z, tx * w + ty * z - tz * y, -tx * z + ty * w + tz * x, tx * y - ty * x + tz * w])
    r, d = W @ Q, W @ T; n = np.linalg.norm(r, axis=1, keepdims=True); r, d = r / n, d / n; w, u = r[:, :1], r[:, 1:]; R = V + 2 * np.cross(u, np.cross(u, V) + w * V); return R + 2 * (w * d[:, 1:] - d[:, :1] * u + np.cross(u, d[:, 1:]))
PALM = {}
# ---------------------------------------------------------------- clothes and sewn-on pieces, placed at rest and carried by the surface
_src = open(os.path.join(HERE, 'figure.py')).read(); _cut = lambda a, b: _src[_src.index(a):_src.index(b)]                 # Bind, footwear and their helpers come from figure.py
_st, _nz = st, nz; exec(open(os.path.join(HERE, 'clay.py')).read()); exec(_cut('def _edges', 'def _cut(')); exec(_cut('class Bind', 'def collar(').replace("np.concatenate([f[:, [0, 1, 2]], f[:, [0, 2, 3]]])", "np.asarray(f)").replace("l.x < 0)", "l.x < -.1)")); exec(_cut('def footwear', 'def figure('))
_put = Bind.put
def put(s, q, h):                                                       # s.rig: a stiff piece (a pocket) keeps its cut when the arm pulls the cloth; it only lies down on the surface
    if getattr(s, 'rig', None) is None: return _put(s, q, h)
    R, c0, c1, n, b = s.rig; o = R @ (np.array(q) - c0) + c1; o -= n * ((o - c1) @ n); l, *_ = b.ray_cast(Vector(o + n * .05), Vector(-n)); return (np.array(l) if l is not None else o) + n * h
_cast = Bind.cast
def cast(s, u, v, ax='x'): l = _cast(s, u, v, ax); return np.array((s.rig[1][0], u, v)) if l is None and getattr(s, 'rig', None) is not None else l
def stiff(s, y, z, a, b, body):
    s.rig = None; Q = [s.cast(u, v) for u in np.linspace(y - a, y + a, 7) for v in np.linspace(z - b, z + b, 7)]; Q = np.array([q for q in Q if q is not None]); X = np.array([_put(s, q, 0) for q in Q]); c0, c1 = Q.mean(0), X.mean(0)
    U, _, Vt = np.linalg.svd((Q - c0).T @ (X - c1)); R = Vt.T @ np.diag((1, 1, np.sign(np.linalg.det(Vt.T @ U.T)))) @ U.T; n = np.linalg.svd(X - c1)[2][2]; n = n * np.sign(n @ R[:, 0]); s.rig = (R, c0, c1, n, body)
Bind.put, Bind.cast, Bind.stiff = put, cast, stiff
def pack(parts, c, r=.015, h=.0015, box=(.13, .13, .10)):                # clay pressed into the narrow gaps round the neck (behind an open collar): the closing of the surfaces by a ball of radius r, behind the point c
    from scipy.ndimage import distance_transform_edt as edt, gaussian_filter; from skimage.measure import marching_cubes
    P = []; lo = np.array(c) - box; n = (2 * np.array(box) / h).astype(int)
    for V, F in parts:
        T = V[np.asarray(F)]; T = T[(np.abs(T.mean(1) - c) < np.array(box) - .003).all(1)]; k = 6; u = [(i / k, j / k) for i in range(k + 1) for j in range(k + 1 - i)]; P += [T[:, 0] * (1 - a - b) + T[:, 1] * a + T[:, 2] * b for a, b in u]
    P = np.concatenate(P); g = np.ones(n, bool); i = ((P - lo) / h).astype(int); i = i[((i >= 0) & (i < n)).all(1)]; g[tuple(i.T)] = False
    e = edt(edt(g) * h < r) * h - r - h * 1.1; q = np.stack(np.meshgrid(*[lo[k] + h * (np.arange(n[k]) + .5) for k in range(3)], indexing='ij'), -1); e = np.minimum(e, c[0] + .022 - q[..., 0]); e = gaussian_filter(e, 1.6); e[[0, -1]] = -1; e[:, [0, -1]] = -1; e[:, :, [0, -1]] = -1
    v, f, *_ = marching_cubes(e, 0); return v * h + lo + h / 2, f[:, ::-1]
def mirror(P): return [(-y, z) for y, z in P][::-1]
def plate(V, F, m):                                                     # thin-plate fill: a dent becomes a smooth, full surface
    from scipy.sparse.linalg import splu
    P, d = lap(F, len(V)); L = (sp.identity(len(V)) - P).tocsr(); m = m & (d > 0); i = np.where(m)[0]; o = np.where(~m)[0]; A = (L.T @ L).tocsr()[i]; s_ = splu((A[:, i] + 1e-9 * sp.identity(len(i))).tocsc()); X = V.copy(); X[i] = s_.solve(-(A[:, o] @ V[o])); return X
def ring(V, F, prof, gap, front, back, n=96):                           # a collar: a band round the neck. prof: (outwards, up)
    b = BVHTree.FromPolygons(V.tolist(), F.tolist()); Q, G = [], []; th = np.linspace(gap, 2 * pi - gap, n); R = []
    for t in th: z = front + (back - front) * st(0, 1, .5 - .5 * cos(t)); o = Vector((-.036, 0, z + .028)); l, *_ = b.ray_cast(o, Vector((cos(t), sin(t), 0))); R.append(min((l - o).length, .070) if l else .064)
    R = np.array(R); 
    for _ in range(12): R[1:-1] = .25 * R[:-2] + .5 * R[1:-1] + .25 * R[2:]
    R = np.minimum(R, .058 + .012 * st(.9, .2, np.cos(th)))
    for t, r in zip(th, R):
        z = front + (back - front) * st(0, 1, .5 - .5 * cos(t))
        for d, u in prof: Q.append((-.036 + cos(t) * (r + d), sin(t) * (r + d), z + u))
    m = len(prof); return np.array(Q), [[i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j] for i in range(n - 1) for j in range(m - 1)]
def dummy(h=.0028):                                                     # the stand-in head: one modelled shape, no face, only the planes that catch the light
    from skimage.measure import marching_cubes; g = [np.arange(a, b, h) for a, b in ((-.13, .14), (-.115, .115), (1.06, 1.45))]; p = np.stack(np.meshgrid(*g, indexing='ij'), -1); p[..., 1] = np.abs(p[..., 1])
    def ell(c, r, ry=0.): q = p - np.array(c); q = np.stack([q[..., 0] * cos(ry) - q[..., 2] * sin(ry), q[..., 1], q[..., 0] * sin(ry) + q[..., 2] * cos(ry)], -1); r = np.array(r); a = np.sqrt(((q / r) ** 2).sum(-1)); b = np.sqrt(((q / r ** 2) ** 2).sum(-1)); return a * (a - 1) / np.maximum(b, 1e-6)
    def cap(a, b, ra, rb): a, b = np.array(a), np.array(b); t = np.clip((p - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1); return np.linalg.norm(p - a - t[..., None] * (b - a), axis=-1) - (ra + (rb - ra) * t)
    def un(a, b, k): t = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b + (a - b) * t - k * t * (1 - t)
    cut = lambda a, b, k: -un(-a, b, k); d = ell((-.014, 0, 1.328), (.100, .078, .090)); d = un(d, ell((.028, 0, 1.268), (.060, .056, .080)), .030); d = un(d, ell((.050, 0, 1.206), (.034, .026, .024)), .030); d = un(d, cap((-.012, .048, 1.236), (.045, .018, 1.198), .014, .014), .030)
    d = cut(d, ell((.112, .032, 1.290), (.030, .024, .014)), .030); d = un(d, cap((.080, 0, 1.302), (.101, 0, 1.258), .007, .0100), .016); d = un(d, cap((.088, .0085, 1.255), (.092, .006, 1.255), .006, .006), .010)
    d = un(d, cap((-.046, 0, 1.12), (-.030, 0, 1.235), .060, .055), .025); d = un(d, cap((-.056, 0, 1.05), (-.050, 0, 1.13), .078, .058), .02); e = ell((-.016, .0745, 1.274), (.019, .0085, .030), -.22); e = cut(e, ell((-.010, .0835, 1.278), (.0105, .0060, .018), -.22), .005); d = un(d, e, .010)
    V, F, *_ = marching_cubes(d, 0., spacing=(h,) * 3); V = V + [a[0] for a in g]; F = F[:, ::-1] if ((normals(V, F) * (V - V.mean(0))).sum(1) > 0).mean() < .5 else F; F = F[V[F][:, :, 2].min(1) > 1.075]; i, F = sub(V, F, np.ones(len(F), bool)); V = V[i]; P, dg = lap(F, len(V)); V = smooth(V, P, dg, np.full(len(V), 1.2) * (dg > 4)); w = np.zeros((len(V), len(BONES)))
    t = st(1.145, 1.215, V[:, 2] + .3 * (V[:, 0] + .03)); c = st(1.165, 1.095, V[:, 2]) * (1 - t); w[:, IX['head']] = t; w[:, IX['chest']] = c; w[:, IX['neck']] = 1 - t - c; return V, F, w
def clayhead(w):                                                        # a modelled face (face.py), hung on the same bones
    import face; global TONE; V, F, TONE = face.head(w); W = np.zeros((len(V), len(BONES))); t = st(1.145, 1.215, V[:, 2] + .3 * (V[:, 0] + .03)); c = st(1.165, 1.095, V[:, 2]) * (1 - t); W[:, IX['head']] = t; W[:, IX['chest']] = c; W[:, IX['neck']] = 1 - t - c; return V, F, W
def cuff(V, F, fl, W, part, s='L', i=1, n=72):                            # the wristwatch goes, a plain shirt cuff takes its place
    A = J['wri' + s]; ax = nz(J['hnd' + s] - J['elb' + s]); u = nz(np.cross(ax, (0, 0, 1))); v = np.cross(ax, u); q = V - A; t = q @ ax; own = part == i; fo = own[F].all(1); ft = t[F].mean(1); drop = fo & ((fl == 1) | ((fl == 0) & (ft > .030))); th = np.linspace(0, 2 * pi, n, endpoint=False)
    def shape(k, a, b, g, qn): f = F[fo & (fl == k) & (ft > a) & (ft < b)]; w = q[np.unique(f)]; c = np.array([w @ u, w @ v]); m = c.mean(1); an, r = np.arctan2(c[1] - m[1], c[0] - m[0]), np.hypot(*(c - m[:, None])); B = lambda x: np.stack([np.ones_like(x), np.cos(x), np.sin(x), np.cos(2 * x), np.sin(2 * x)], -1); y = B(an); co = np.linalg.lstsq(y, r, rcond=None)[0]; e = np.quantile(r - y @ co, qn); return m, B(th) @ co + e + g
    (m0, r0), (m1, r1) = shape(0, -.005, .022, -.004, .5), shape(2, .044, .062, .001, .35); r1 = .5 * r1 + .5 * np.minimum(r1, .037); Q, G = [], []; prof = [(-.004, 0, 0), (.020, .45, 0), (.040, .9, .001), (.054, 1, .0012), (.0565, 1, .0004), (.0565, 1, -.0012), (.053, 1, -.002), (.052, 1, -.012), (.051, 1, -.022), (.050, 1, -.030), (.049, 1, -.050)]
    for a, k, o in prof: m = m0 + (m1 - m0) * k; r = np.maximum(r0 + (r1 - r0) * k + o, .004); Q.append(A + ax * a + np.outer(m[0] + np.cos(th) * r, u) + np.outer(m[1] + np.sin(th) * r, v))
    for j in range(len(prof) - 1): a = j * n + np.arange(n); b = j * n + (np.arange(n) + 1) % n; G += [np.c_[a, b, b + n], np.c_[a, b + n, a + n]]
    Q, G = np.concatenate(Q), np.concatenate(G); o = own & (np.abs(t - .03) < .05); w = W[o]; _, k = cKDTree(V[o]).query(Q, k=60); return Q, G, w[k].mean(1), drop, np.full(len(G), 1)
def figure(kind, p, size=(1, 1, 1), flip=False, who=None):
    V, F, lab, fl, W, part = base(); Jt = dict(J); a_ = lambda n: W[:, IX[n + 'L']] + W[:, IX[n + 'R']]; V, F, fl, new, n0 = unstick(V, F, fl, part, (a_('arm') + a_('fore') + a_('hand')) > .5); more = len(V) - n0
    if more:                                                             # new points take weight and label from their neighbours, then relax into a smooth patch
        W = np.concatenate([W, np.zeros((more, W.shape[1]))]); lab = np.concatenate([lab, np.zeros(more, int)]); part = np.concatenate([part, np.zeros(more)]); isn = np.arange(len(V)) >= n0; P, dg = lap(F, len(V)); W = fair(W, P, dg, isn); W /= W.sum(1, keepdims=True); used = np.zeros(len(V), bool); used[F.ravel()] = True; V = plate(fair(V, P, dg, isn), F, (new & used & ((lab != 2) | isn))); q = np.zeros((len(V), 4)); np.add.at(q, F.ravel(), np.eye(4)[np.repeat(fl, 3)]); lab[n0:] = q[n0:].argmax(1)
    v = (lab == 2) & (V[:, 2] > 1.) & (V[:, 2] < 1.165) & (V[:, 0] > 0); fl = np.where((fl == 2) & v[F].all(1), 1, fl); lab[v] = 1; k_ = v * st(1.115, 1.150, V[:, 2]) * bool(who); r_ = np.hypot(V[:, 0] + .040, V[:, 1]); q_ = np.minimum(1, .052 / np.maximum(r_, 1e-6)); q_ = 1 - k_ * (1 - q_); V[:, 0] = -.040 + (V[:, 0] + .040) * q_; V[:, 1] *= q_      # its torn upper edge sinks into the clay of the neck
    Q1, G1, w1, d1, f1 = cuff(V, F, fl, W, part); Q2, G2, w2 = clayhead(who) if who else dummy(); g = ~d1 & ~((fl == 2) & (V[F][:, :, 2].mean(1) > 1.)); e = np.concatenate([F[g][:, [0, 1]], F[g][:, [1, 2]]]); _, cc = sp.csgraph.connected_components(sp.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (len(V),) * 2), directed=False); sz = np.bincount(cc[F[g][:, 0]], minlength=cc.max() + 1); g &= (sz[cc[F[:, 0]]] > 900) | (V[F][:, :, 2].mean(1) < .2); n1 = len(V); n2 = n1 + len(Q1)
    V = np.concatenate([V, Q1, Q2]); W = np.concatenate([W, w1, w2]); F = np.concatenate([F[g], G1 + n1, G2 + n2]); fl = np.concatenate([fl[g], f1, np.full(len(G2), 2)]); lab = np.concatenate([lab, np.full(len(Q1), 1), np.full(len(Q2), 2)]); part = np.concatenate([part, np.full(len(Q1), 1), np.zeros(len(Q2))]); hands = (lab == 2) & (V[:, 2] < 1.)
    if flip: V, F, W, Jt = mirrored(V, F, W, Jt)
    P, dg = lap(F, len(V)); arm = a_('arm') + a_('fore') + a_('hand'); x, y, z = V.T; uni = kind == 'uniform'
    for s, sg in (('L', 1), ('R', -1)): h = hands & (W[:, IX['hand' + s]] > .8); c = V[h] - V[h].mean(0); n = np.linalg.svd(c, full_matrices=False)[2][2]; f = nz(Jt['hnd' + s] - Jt['wri' + s]); n = nz(n - f * (n @ f)); hint = np.array((-.6, 0, -.6)) if s == ('L' if flip else 'R') else np.array((0, 0, -1.)); PALM[s] = n * np.sign(n @ hint)
    nk = np.hypot(x + .036, y); L = []; loose = []
    if uni:
        m = ((lab == 1) & (arm < .5) & (z > .69)) | ((arm < .35) & (np.abs(y) < .15) & (x > -.02) & (z > .68) & (z < 1.15) & (lab != 2)) | ((nk < .135) & (z > 1.085) & (lab != 2)); mm = m.astype(float)
        for _ in range(6): mm = P @ mm
        m = (mm > .30) & (lab != 2) & (arm < .6); V = plate(V, F, m); fl = np.where((fl == 1) & m[F].any(1), 0, fl); lab[m & (lab == 1)] = 0; soft_ = m.astype(float)
        for _ in range(8): soft_ = P @ soft_
        V = smooth(V, P, dg, 10 * soft_)
        r = np.hypot(V[:, 0] + .036, V[:, 1]); top = 1.118 + .058 * st(0, 1, .5 - .5 * (V[:, 0] + .036) / np.maximum(r, 1e-6)) + .004 - .30 * (r - .060) + .25 * np.clip(r - .098, 0, None); own = np.zeros(len(V), bool); own[F[fl < 2].ravel()] = True; g = own & (V[:, 2] > 1.) & (r < .16); V[:, 2] = np.where(g & (V[:, 2] > top), top + .04 * (V[:, 2] - top), V[:, 2])      # what is left of the open collar lies flat under the new one
        g = (g & (r < .13) & (V[:, 2] > 1.06)).astype(float)
        for _ in range(8): g = P @ g
        V = smooth(V, P, dg, 12 * g * own)
    else:
        m = (arm < .5) & (np.abs(y) < .135) & (x > .0) & (z > .68) & (z < .895 + .5 * np.abs(y)) & (lab != 2) & (W[:, IX['thighL']] + W[:, IX['thighR']] < .5); mm = m.astype(float)
        for _ in range(4): mm = P @ mm
        V = plate(V, F, mm > .3); fl = np.where((fl == 1) & (V[F][:, :, 2].mean(1) < .895 + .9 * np.abs(V[F][:, :, 1].mean(1) + .012)) & (arm[F].max(1) < .5), 0, fl)          # the jacket is buttoned
    T = (arm[F].max(1) < .45) & (part[F] % 9 == 0).all(1); ti, tf = sub(V, F, T & (V[F][:, :, 2].min(1) > .60)); Vr = V.copy()
    legs = a_('shin')
    if uni:                                                             # breeches: wide at the thigh, narrow at the knee, inside the boots
        for s in 'LR':
            K, A = Jt['kne' + s], Jt['ank' + s]; w = st(.2, .6, W[:, IX['shin' + s]] + W[:, IX['foot' + s]]) * (1 - st(.448, .478, V[:, 2])); t = np.clip((K[2] - V[:, 2]) / (K[2] - A[2]), 0, 1); c = K + (A - K) * t[:, None]; d = V - c; d[:, 2] = 0; r = np.linalg.norm(d, axis=1); V = V - d * (w * np.clip(1 - .060 / np.maximum(r, 1e-6), 0, 1))[:, None]
            th = W[:, IX['thigh' + s]]; sg = np.sign(K[1]); u = np.clip((V[:, 0] - .02) / .26, 0, 1); V[:, 1] += sg * .022 * th * np.sin(pi * u) * st(0, .06, (V[:, 1] - (Jt['hip' + s] + (K - Jt['hip' + s]) * u[:, None])[:, 1]) * sg)
    D, H = pose(p, Jt); X = skin(V, W, D, H, Jt)
    e = np.unique(np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1), axis=0); q = np.linalg.norm(X[e[:, 0]] - X[e[:, 1]], axis=1) / np.maximum(np.linalg.norm(V[e[:, 0]] - V[e[:, 1]], axis=1), 1e-4); q = np.maximum(q, 1 / np.maximum(q, .2)); sr = np.zeros(len(V)); np.maximum.at(sr, e[:, 0], q); np.maximum.at(sr, e[:, 1], q); sr = st(1.12, 1.7, sr) * (lab == 0) * (V[:, 2] > .66)
    for _ in range(14): sr = .5 * sr + .5 * (P @ sr)
    lm = 140 * np.where(sr > .03, sr, 0); X = smooth(X, P, dg, lm)
    ck_ = skin(np.array([(-.040, 0, 1.125)]), np.eye(len(BONES))[[IX['chest']]] * .75 + np.eye(len(BONES))[[IX['neck']]] * .25, D, H, Jt)[0]; X = X + creases(V, X, F, P, dg, lm) * (st(.10, .16, np.linalg.norm(X - ck_, axis=1)) * (lab != 2) * (1 - st(.15, .6, a_('fore') + a_('hand'))))[:, None]; B = Bind(V[ti], tf, X[ti]); add = lambda n, m, q: L.append((n, m, q[0], q[1])); both = lambda n, m, P_, h, **a: (add(n + 'L', m, B.patch(P_, h, **a)), add(n + 'R', m, B.patch(mirror(P_), h, **a)))
    cw = np.zeros((1, len(BONES))); cw[0, IX['chest']] = .75; cw[0, IX['neck']] = .25; band = lambda q: (skin(q[0], np.repeat(cw, len(q[0]), 0), D, H, Jt), q[1])
    if uni:
        add('front', 'cloth', B.patch([(-.020, .70), (.012, .70), (.012, 1.120), (-.020, 1.120)], .0035)); [add('b', 'metal', B.button(-.004, z_, h=.006)) for z_ in np.linspace(1.095, .755, 5)]
        y0, z0, a, b = .081, .965, .043, .052; body = BVHTree.FromPolygons(X.tolist(), F[lab[F].max(1) < 2].tolist())
        for sd, sg in (('L', 1), ('R', -1)):
            one = lambda n, P_, h, **k: add(n + sd, 'cloth', B.patch(P_ if sg > 0 else mirror(P_), h, **k)); B.stiff(sg * y0, z0, a, b, body)
            one('pocket', [(y0 - a, z0 - b), (y0 + a, z0 - b), (y0 + a, z0 + b), (y0 - a, z0 + b)], .004); one('pleat', [(y0 - .012, z0 - b + .004), (y0 + .012, z0 - b + .004), (y0 + .012, z0 + b * .4), (y0 - .012, z0 + b * .4)], .0025, base=.004)
            one('flap', [(y0 - a - .003, z0 + b * .46), (y0, z0 + b * .18), (y0 + a + .003, z0 + b * .46), (y0 + a + .003, z0 + b + .005), (y0 - a - .003, z0 + b + .005)], .004, base=.0045); add('b', 'metal', B.button(sg * y0, z0 + b * .42, .007, .010)); B.rig = None
        add('collar', 'cloth', band(ring(Vr, F[(lab[F] == 2).all(1) & (Vr[F][:, :, 2].min(1) > 1.05)], [(.006, -.045), (.006, .022), (.008, .030), (.012, .032), (.016, .028), (.021, .008), (.028, -.016), (.029, -.019), (.025, -.019)], .03, 1.118, 1.176)))
    else:
        add('blade', 'dark', B.patch([(-.013, 1.088), (.013, 1.088), (.026, .915), (0, .893), (-.026, .915)], .006)); add('knot', 'dark', B.patch([(-.020, 1.122), (.020, 1.122), (.013, 1.080), (-.013, 1.080)], .011, base=.002))
        if kind == 'double': [add('b', 'dark', B.button(q, z_, .0095, .006)) for q in (-.045, .040) for z_ in (.875, .795)]
        else: add('edge', 'cloth', B.patch([(-.030, .70), (-.016, .70), (-.014, .895), (-.030, .895)], .004)); [add('b', 'dark', B.button(-.004, z_, .009, .006)) for z_ in (.870, .785)]
    zf = V[F][:, :, 2].max(1); leg = (legs + a_('foot'))[F].mean(1) > .5
    drop = np.zeros(len(F), bool)
    if uni:
        drop = leg & (zf < .405); L += [q for sd in 'LR' for q in footwear(True, D, H, sd, 1.0)]
    for n, k, m in (('jacket', 0, 'cloth'), ('shirt', 1, 'shirt'), ('hand', 2, 'skin'), ('shoe', 3, 'leather')):
        g = (fl == k) & ~drop
        if k == 2: hd = V[F][:, :, 2].mean(1) > 1.; i, f = sub(X, F, g & hd); hi = X[i]; c = H['head']; L.append(('head', 'skin', hi, f)); globals().update(HEADTONE=np.r_[np.zeros(len(V) - len(TONE)), TONE][i] if who else None); g &= ~hd
        i, f = sub(X, F, g); L.append((n, m, X[i], f)) if len(f) else None
    if who and not uni: ck = skin(np.array([(-.040, 0, 1.125)]), cw, D, H, Jt)[0]; near = (np.abs(X - ck) < .16).all(1); L.append(('fill', 'cloth', *pack([(X, F[near[F].all(1)])], ck)))
    G = np.array(size); return [(n, m, np.asarray(q, float) * G, [list(map(int, dict.fromkeys(map(int, t)))) for t in f]) for n, m, q, f in L]
# who, garment, mirrored?, size, pose. The table edge is .24-.27 in front of the seat, its top at .755
down = (0, 0, -1); MEN = dict(
    h=('double', False, (1, 1, 1), dict(spine=(5, 0), chest=(5, 3), neck=(-4, 8), head=(-3, 14), armR=dict(w=(.33, -.20, 1.00), e=(-.2, -.6, -1), f=(.55, .25, .75), n=(.2, .95, 0)), armL=dict(w=(.34, .15, .800), e=(-.2, .7, -.6), f=(1, -.35, -.05), n=down), legR=(.02, .02, 0), legL=(-.05, -.01, 0))),
    m=('uniform', True, (1.0, .97, 1.035), dict(spine=(1, 0), chest=(2, -4), neck=(-2, -12), head=(0, -22), armL=dict(w=(.30, .10, .790), e=(-.2, .8, -.5), f=(.75, -.65, -.05), n=down), legL=(.03, 0, 0), legR=(-.02, 0, 0))),
    r=('suit', True, (.98, .98, .98), dict(spine=(4, 0), chest=(4, 4), neck=(-2, 12), head=(-1, 24), legL=(-.05, .01, 0), legR=(.03, 0, 0))),
    k=('uniform', False, (1.03, 1.05, 1.015), dict(spine=(-1, 0), chest=(1, 4), neck=(-2, 14), head=(0, 26), armR=dict(w=(.30, -.12, .795), e=(-.2, -.8, -.5), f=(.9, .45, -.05), n=down), legR=(0, 0, 0), legL=(.03, .02, 0))))
def make(w):
    os.makedirs(E12 + 'fig', exist_ok=True); kind, flip, size, p = MEN[w]; from mend import mend; L = mend(figure(kind, p, size, flip, w), w); np.save(E12 + 'fig/%s_tone.npy' % w, HEADTONE.astype(np.float32)); pickle.dump([(n, m, np.asarray(v, np.float32), f) for n, m, v, f in L], open(E12 + 'fig/%s.pkl' % w, 'wb')); return L
def sheet(w, L, out, spp=10, res=(460, 660)):                              # grey check sheet: front, two sides, back, always down to the feet
    bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; C = dict(skin=.24, cloth=.11, shirt=.36, dark=.035, metal=.32, leather=.03, sole=.015)
    for n, m, V, F in L:
        me = bpy.data.meshes.new(n); me.from_pydata(V.tolist(), [], F); me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); o = bpy.data.objects.new(n, me); S.collection.objects.link(o); g = bpy.data.materials.get(m)
        if not g: g = bpy.data.materials.new(m); g.use_nodes = True; b = g.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (C[m],) * 3 + (1,); b.inputs['Roughness'].default_value = .35 if m == 'leather' else .75
        me.materials.append(g)
    R = S.render; R.engine = 'CYCLES'; S.cycles.samples = spp; S.cycles.use_denoising = True; S.cycles.max_bounces = 2; R.resolution_x, R.resolution_y = res; wd = bpy.data.worlds.new('w'); S.world = wd; wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[0].default_value = (.7, .72, .75, 1); wd.node_tree.nodes['Background'].inputs[1].default_value = .7
    l = bpy.data.lights.new('l', 'SUN'); l.energy = 4; l.angle = .1; lo = bpy.data.objects.new('l', l); S.collection.objects.link(lo); S.view_settings.view_transform = 'Standard'
    for i, a in enumerate((90, 40, 145, 270)):
        d = Matrix.Rotation(radians(a), 3, 'Z') @ Vector((0, -5, 1.0)); c = bpy.data.cameras.new('c'); c.type = 'ORTHO'; c.ortho_scale = 1.56; k = bpy.data.objects.new('c', c); S.collection.objects.link(k); k.location = Vector((.12, 0, .72)) + d; k.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler(); S.camera = k
        lo.rotation_euler = (-(Matrix.Rotation(radians(a - 50), 3, 'Z') @ Vector((0, -5, 5)))).to_track_quat('-Z', 'Y').to_euler(); R.filepath = out + '_%d.png' % i; bpy.ops.render.render(write_still=True)
if __name__ == '__main__' and len(sys.argv) > 1:
    if sys.argv[1] == 'prep': prep(sys.argv[2])
    else: [sheet(w, make(w), E12 + 'fig/' + w) for w in sys.argv[1:]]
