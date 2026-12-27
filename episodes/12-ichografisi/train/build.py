"""Ep12 · the saloon of carriage A 90 (Mannerheim's, 1930) with the recording gear, built in Blender from photographs.
Reference: the museum photo of the restored room (Mikkeli), Yle archive photos of a 1940s tape machine, microphone and amplifier.
x = along the train (0 = end wall with the sofa and the corridor door), y = across (0 = door side, W = window side), z = up. Metres.
Sizes: solved from the photograph (camera pose + room fitted together, 5 px mean error on 1400 px): about right, not measured."""
import bpy, bmesh, math, random, numpy as np
from mathutils import Vector, Matrix, Euler
from math import sin, cos, pi, radians
L, W, HW, HC = 4.95, 2.88, 1.86, 2.74            # length, width, top of the side walls, crown of the ceiling
random.seed(4)
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
COL = {}
def coll(n):
    if n not in COL: COL[n] = bpy.data.collections.new(n); S.collection.children.link(COL[n])
    return COL[n]
CUR = 'room'

# ---------------------------------------------------------------- materials
def mat(name, color, rough=.5, metal=0, coat=0, bump=None, tex=None, spec=.5, sheen=0, emit=None, trans=0):
    m = bpy.data.materials.new(name); m.use_nodes = True; N, K = m.node_tree.nodes, m.node_tree.links; b = N['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = .12; b.inputs['Specular IOR Level'].default_value = spec
    b.inputs['Sheen Weight'].default_value = sheen; b.inputs['Transmission Weight'].default_value = trans
    if emit: b.inputs['Emission Color'].default_value = (*emit[0], 1); b.inputs['Emission Strength'].default_value = emit[1]
    if tex: tex(N, K, b, m)
    if bump and not b.inputs['Normal'].links:
        kind, scale, strength, dist = bump
        t = N.new('ShaderNodeTexNoise' if kind == 'noise' else 'ShaderNodeTexVoronoi'); t.inputs['Scale'].default_value = scale
        c = N.new('ShaderNodeTexCoord'); K.new(c.outputs['Object'], t.inputs['Vector'])
        u = N.new('ShaderNodeBump'); u.inputs['Strength'].default_value = strength; u.inputs['Distance'].default_value = dist
        K.new(t.outputs[0], u.inputs['Height']); K.new(u.outputs['Normal'], b.inputs['Normal'])
    return m
def wood(dark, light, scale=1, axis='X'):
    def f(N, K, b, m):
        c = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); s = {'X': (1.2, 22, 22), 'Y': (22, 1.2, 22), 'Z': (22, 22, 1.2)}[axis]
        mp.inputs['Scale'].default_value = [q * scale for q in s]; n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 1.6; n.inputs['Detail'].default_value = 7; n.inputs['Distortion'].default_value = .9
        r = N.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position = .32; r.color_ramp.elements[1].position = .70
        r.color_ramp.elements[0].color = (*dark, 1); r.color_ramp.elements[1].color = (*light, 1)
        K.new(c.outputs['Object'], mp.inputs['Vector']); K.new(mp.outputs[0], n.inputs['Vector']); K.new(n.outputs[0], r.inputs[0]); K.new(r.outputs[0], b.inputs['Base Color'])
    return f
def image(name, arr, uv=True, scale=1):
    h, w = arr.shape[:2]; im = bpy.data.images.new(name, w, h); a = np.ones((h, w, 4), np.float32); a[..., :3] = arr[::-1]; im.pixels.foreach_set(a.ravel()); im.pack()
    def f(N, K, b, m):
        t = N.new('ShaderNodeTexImage'); t.image = im; c = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (scale, scale, scale)
        K.new(c.outputs['UV' if uv else 'Object'], mp.inputs['Vector']); K.new(mp.outputs[0], t.inputs['Vector'])
        if not uv: t.projection = 'BOX'; t.projection_blend = .15
        K.new(t.outputs[0], b.inputs['Base Color'])
    return f
# scanned surfaces (tex.py, Poly Haven, CC0). Our colours and patterns stay; grain, weave, pile, gloss and relief come from the scan
TEX = os.environ.get('EP12', '/home/user/ep12') + '/tex/'; import json as _j; DIM = _j.load(open(TEX + 'dims.json')) if os.path.exists(TEX + 'dims.json') else None
def pic(N, K, vec, name, kind, box=False):
    p = TEX + f'{name}_{kind}.jpg'; im = bpy.data.images.get(os.path.basename(p)) or bpy.data.images.load(p); im.colorspace_settings.name = 'Non-Color'; t = N.new('ShaderNodeTexImage'); t.image = im; t.interpolation = 'Cubic'; K.new(vec, t.inputs['Vector'])
    if box: t.projection = 'BOX'; t.projection_blend = .15
    lo, mid, hi = [sum(q) / 3 for q in DIM[name][kind]]; r = N.new('ShaderNodeMapRange'); r.clamp = True; r.inputs['From Min'].default_value = lo; r.inputs['From Max'].default_value = max(hi, lo + .01); K.new(t.outputs[0], r.inputs['Value']); return r.outputs[0]      # 0 dark end, 1 light end
def relief(N, K, b, h, dist):
    u = N.new('ShaderNodeBump'); u.inputs['Strength'].default_value = 1; u.inputs['Distance'].default_value = dist; K.new(h, u.inputs['Height']); old = b.inputs['Normal'].links
    K.new(u.outputs[0], b.inputs['Normal'])
def spread(N, K, v, a, c): r = N.new('ShaderNodeMapRange'); r.inputs['To Min'].default_value = a; r.inputs['To Max'].default_value = c; K.new(v, r.inputs['Value']); return r.outputs[0]
def veneer(name, dark, light, axis='X', gloss=(.2, .4), size=1., along='X', depth=.00025, wear=0):
    def f(N, K, b, m):                                 # the grain runs along `axis`; across it the two other coordinates are added, so every face of a board gets a true picture and edges carry on round the corner
        c = N.new('ShaderNodeTexCoord'); x = N.new('ShaderNodeSeparateXYZ'); K.new(c.outputs['Object'], x.inputs[0]); i = 'XYZ'.index(axis); o = [q for q in range(3) if q != i]; w = [q / size for q in DIM[name]['size']]; info = N.new('ShaderNodeObjectInfo')
        def math(op, a, v): q = N.new('ShaderNodeMath'); q.operation = op; K.new(a, q.inputs[0]); (K.new(v, q.inputs[1]) if hasattr(v, 'links') else setattr(q.inputs[1], 'default_value', v)); return q.outputs[0]
        nn = N.new('ShaderNodeSeparateXYZ'); K.new(c.outputs['Normal'], nn.inputs[0]); end = math('GREATER_THAN', math('ABSOLUTE', nn.outputs[i], 0.), .75); a, e = (o[0], o[1]) if o[0] != 2 else (o[1], o[0])      # on the end face of a board the picture lies flat, along the longer edge
        def pick(p_, q_): m_ = N.new('ShaderNodeMix'); K.new(end, m_.inputs[0]); K.new(p_, m_.inputs[2]); K.new(q_, m_.inputs[3]); return m_.outputs[0]
        rnd = math('MULTIPLY', info.outputs['Random'], 7.3); u = math('ADD', math('DIVIDE', pick(x.outputs[i], x.outputs[a]), w[0]), rnd); v = math('ADD', math('DIVIDE', pick(math('ADD', x.outputs[o[0]], x.outputs[o[1]]), x.outputs[e]), w[1]), math('MULTIPLY', rnd, 1.7)); co = N.new('ShaderNodeCombineXYZ'); K.new(u, co.inputs[0 if along == 'X' else 1]); K.new(v, co.inputs[1 if along == 'X' else 0]); vec = co.outputs[0]
        g = pic(N, K, vec, name, 'col'); r = N.new('ShaderNodeMix'); r.data_type = 'RGBA'; r.inputs[6].default_value = (*dark, 1); r.inputs[7].default_value = (*light, 1); K.new(g, r.inputs[0]); K.new(r.outputs[2], b.inputs['Base Color'])
        K.new(spread(N, K, pic(N, K, vec, name, 'rough'), *gloss), b.inputs['Roughness']); relief(N, K, b, g, depth)
        if wear:                                       # the polish: hand marks and fine scratches, from the scan of a used table
            wv = N.new('ShaderNodeMapping'); wv.inputs['Scale'].default_value = (.9, .9, .9); K.new(c.outputs['Object'], wv.inputs['Vector']); K.new(spread(N, K, pic(N, K, wv.outputs[0], 'wood_table_001', 'rough'), .05, .05 + wear), b.inputs['Coat Roughness'])
    return f
def woven(name, tint, amount, depth, gloss=(.8, 1), box=True, size=1.):      # tint: a colour, or one of our pictures: its colours, crossed by real threads
    def f(N, K, b, m):
        if callable(tint): tint(N, K, b, m); src = b.inputs['Base Color'].links[0].from_socket
        c = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = [size / DIM[name]['size'][0]] * 3; K.new(c.outputs['Object'], mp.inputs['Vector']); vec = mp.outputs[0]; g = spread(N, K, pic(N, K, vec, name, 'col', box), 1 - amount, 1 + amount * .6)
        x = N.new('ShaderNodeVectorMath'); x.operation = 'SCALE'; K.new(g, x.inputs['Scale'])
        if callable(tint): K.new(src, x.inputs[0])
        else: x.inputs[0].default_value = tint
        K.new(x.outputs[0], b.inputs['Base Color']); K.new(spread(N, K, pic(N, K, vec, name, 'rough', box), *gloss), b.inputs['Roughness']); relief(N, K, b, pic(N, K, vec, name, 'disp', box), depth)
    return f
def upholstery():                                     # pale violet cloth, small woven diamonds
    n = 256; y, x = np.mgrid[0:n, 0:n] / n; d = lambda k: np.abs(((x * k) % 1) - .5) + np.abs(((y * k) % 1) - .5)
    a = d(4); ring = np.exp(-((a - .40) / .035) ** 2) + .8 * np.exp(-((a - .22) / .05) ** 2); g = np.random.default_rng(1).normal(0, .03, (n, n))
    base = np.array([.56, .485, .55]); return np.clip(base * (1 + g[..., None]) * (1 - .38 * ring[..., None]), 0, 1).astype(np.float32)
def rug(w, h, field, border, line, motif, seed, medal=True):      # own design in the manner of a Persian carpet: borders, medallion, small flowers
    rng = np.random.default_rng(seed); y, x = np.mgrid[0:h, 0:w].astype(np.float32); e = np.minimum(np.minimum(x, w - 1 - x), np.minimum(y, h - 1 - y)); u = min(w, h)
    X = np.abs(x - w / 2); Y = np.abs(y - h / 2); out = np.ones((h, w, 3), np.float32) * field
    def paint(mask, c, k=1): out[:] = out * (1 - (mask * k)[..., None]) + np.array(c, np.float32) * (mask * k)[..., None]
    if medal:                                         # lobed medallion with pendants
        Xn, Yn = X / (w * .20), Y / (h * .27); r = np.hypot(Xn, Yn); a = np.arctan2(Yn, Xn); s = 1 + .055 * np.abs(np.cos(a * 6)) ** .6 - .03
        r = np.minimum(r, np.hypot((X - w * .245) / (w * .035), Y / (h * .07)))
        for lim, c in ((1.0, line), (.955, border), (.80, line), (.775, motif), (.60, line), (.58, field), (.36, border), (.20, line), (.15, motif)): paint((r < lim * s).astype(np.float32), c)
        fl = np.abs(np.sin(a * 12)) * .10; paint(((r > .66 + fl) & (r < .72 + fl) & (r < .775)).astype(np.float32), line, .8); paint(((r > .84 + fl * .4) & (r < .88 + fl * .4)).astype(np.float32), motif, .9)
        ca = np.hypot((w / 2 - X) / (w * .19), (h / 2 - Y) / (h * .30)); at = np.arctan2(h / 2 - Y, w / 2 - X); sc = 1 + .05 * np.abs(np.cos(at * 8)) ** .6
        for lim, c in ((1.0, line), (.965, border), (.86, motif), (.82, border)): paint(((ca < lim * sc) & (e > u * .16)).astype(np.float32), c)
    else: r = np.full_like(X, 9); s = 1; ca = r
    gx, gy = X % 46, Y % 46; q = np.hypot(gx - 23, gy - 23); t = np.arctan2(gy - 23, gx - 23)
    inside = (e > u * .17) & (r > 1.05 * s) & (ca > 1.08)
    paint((inside & (q < 10 + 4 * np.cos(5 * t))).astype(np.float32), motif, .8); paint((inside & (q < 4)).astype(np.float32), line)
    paint((inside & (np.abs(np.sin((X + 9 * np.sin(Y / 17)) / 15)) < .10)).astype(np.float32), line, .55)
    b0, b1 = u * .045, u * .155; paint(((e > b0) & (e < b1)).astype(np.float32), border)
    al = np.where(np.minimum(x, w - 1 - x) < np.minimum(y, h - 1 - y), y, x); p = al % 58; m = np.hypot(p - 29, (e - (b0 + b1) / 2) * 1.15); th = np.arctan2(e - (b0 + b1) / 2, p - 29)
    band = (e > b0) & (e < b1); paint((band & (m < 16 + 6 * np.cos(6 * th))).astype(np.float32), motif); paint((band & (m < 8)).astype(np.float32), line); paint((band & (np.abs(e - (b0 + b1) / 2 - 9 * np.sin(al / 9.2)) < 1.6)).astype(np.float32), line, .8)
    for c0, wd, c in ((.036, .008, line), (.158, .007, line), (.020, .012, border), (.006, .010, line)): paint(((e > u * c0) & (e < u * (c0 + wd))).astype(np.float32), c)
    out *= (1 + rng.normal(0, .07, (h, w, 1)) + .05 * np.sin(y * pi / 2)[..., None]); return np.clip(out, 0, 1).astype(np.float32)

M = dict(
    mahog=mat('mahogany', (.12, .03, .012), .26, coat=.7, tex=veneer('sapele_veneer_02', (.034, .009, .005), (.150, .043, .018))),
    mahogy=mat('mahogany_y', (.12, .03, .012), .26, coat=.7, tex=veneer('sapele_veneer_02', (.034, .009, .005), (.150, .043, .018), axis='Y')),
    mahogz=mat('mahogany_z', (.12, .03, .012), .26, coat=.7, tex=veneer('sapele_veneer_02', (.034, .009, .005), (.150, .043, .018), axis='Z')),
    oak=mat('sash', (.5, .22, .07), .32, coat=.5, tex=veneer('oak_veneer_01', (.20, .070, .018), (.52, .225, .070), along='Y', gloss=(.28, .5))),
    oakz=mat('sash_z', (.5, .22, .07), .32, coat=.5, tex=veneer('oak_veneer_01', (.20, .070, .018), (.52, .225, .070), axis='Z', along='Y', gloss=(.28, .5))),
    table=mat('table', (.4, .17, .06), .16, coat=1, tex=veneer('rosewood_veneer_02', (.115, .036, .012), (.40, .160, .054), gloss=(.22, .42), wear=.24)),
    tablein=mat('table_inlay', (.5, .22, .08), .16, coat=1, tex=veneer('oak_veneer_01', (.24, .09, .026), (.52, .24, .085), along='Y', wear=.24)),
    rib=mat('ribbed', (.088, .052, .040), .55, bump=('noise', 220, .15, .002)),
    blue=mat('blue', (.020, .036, .058), .62, bump=('noise', 160, .2, .002)),
    white=mat('ceiling', (.70, .69, .66), .48, bump=('noise', 9, .05, .01)),
    floor=mat('floor', (.24, .060, .034), .38, bump=('noise', 40, .06, .004)),
    cloth=mat('cloth', (.4, .34, .4), .92, sheen=.35, tex=woven('poly_wool_herringbone', image('uph', upholstery(), uv=False, scale=5.2), .55, .0009), spec=.25),
    curt=mat('curtain', (.19, .030, .013), .85, sheen=.5, spec=.2, tex=woven('velour_velvet', (.19, .030, .013), .45, .0010)),
    brass=mat('brass', (.42, .29, .12), .34, metal=1), chrome=mat('chrome', (.72, .72, .70), .16, metal=1), steel=mat('steel', (.45, .45, .45), .32, metal=1),
    alu=mat('alu', (.80, .80, .78), .30, metal=1), radiator=mat('radiator', (.17, .115, .06), .42, metal=.85, bump=('noise', 30, .08, .004)),
    black=mat('bakelite', (.012, .012, .012), .22, coat=.5), leather=mat('leatherette', (.014, .013, .013), .42, bump=('voronoi', 520, .55, .0012)),
    deck=mat('deck', (.022, .022, .024), .36, bump=('noise', 420, .45, .0010)), trim=mat('trim', (.07, .055, .045), .5),
    grey=mat('mic_grey', (.34, .345, .33), .40, metal=.35), greyd=mat('amp_grey', (.30, .30, .28), .5, bump=('noise', 300, .2, .0008)), panel=mat('panel', (.10, .105, .11), .4),
    tape=mat('tape', (.145, .040, .016), .36, spec=.6), paper=mat('paper', (.75, .72, .62), .8), glassw=mat('globe', (.85, .82, .72), .25, emit=((1, .60, .28), 9)),
    cable=mat('cable', (.015, .014, .013), .6), ceramic=mat('ceramic', (.8, .8, .76), .15, coat=.6), shade=mat('lampshade', (.012, .016, .012), .2, coat=.8),
    crystal=mat('glass', (1, 1, 1), .02, trans=1), coffee=mat('coffee', (.02, .008, .003), .08), needle=mat('needle', (.5, .03, .02), .4),
    rugA=mat('rugA', (.5, .3, .3), .97, sheen=.25, spec=.1, tex=woven('dirty_carpet', image('rugA', rug(1500, 1000, (.52, .245, .225), (.045, .065, .125), (.66, .58, .46), (.50, .13, .11), 3)), .75, .0016, (.96, 1), False, 2.6), bump=('noise', 700, .5, .003)),
    rugB=mat('rugB', (.4, .3, .2), .97, sheen=.25, spec=.1, tex=woven('dirty_carpet', image('rugB', rug(1100, 460, (.54, .46, .31), (.20, .095, .035), (.62, .52, .34), (.045, .060, .125), 5, False)), .75, .0016, (.96, 1), False, 2.6), bump=('noise', 700, .5, .003)),
    runner=mat('runner', (.3, .02, .03), .97, sheen=.25, spec=.1, tex=woven('dirty_carpet', image('runner', rug(2400, 420, (.34, .016, .030), (.14, .012, .020), (.55, .40, .27), (.05, .02, .03), 8, False)), .75, .0016, (.96, 1), False, 2.6), bump=('noise', 700, .5, .003)),
)

# ---------------------------------------------------------------- shapes
def obj(name, me, m, smooth=False, auto=None):
    o = bpy.data.objects.new(name, me); coll(CUR).objects.link(o); me.materials.append(M[m] if isinstance(m, str) else m)
    if smooth or auto:
        for p in me.polygons: p.use_smooth = True
    return o
def bevel(o, w, seg=3):
    b = o.modifiers.new('b', 'BEVEL'); b.width = w; b.segments = seg; b.limit_method = 'ANGLE'; b.angle_limit = radians(40); b.harden_normals = True
    for p in o.data.polygons: p.use_smooth = True
    return o
def box(a, b, m, bv=.004, seg=2, rot=None, name='box'):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); c = [(p + q) / 2 for p, q in zip(a, b)]; s = [abs(q - p) for p, q in zip(a, b)]
    for v in bm.verts: v.co = Vector((v.co.x * s[0], v.co.y * s[1], v.co.z * s[2]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = obj(name, me, m); o.location = c
    if rot: o.rotation_euler = rot
    if bv: bevel(o, min(bv, min(s) * .45), seg)
    return o
def soft(a, b, m, r, puff=.0, rot=None):              # a cushion: rounded box that swells
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); s = [abs(q - p) for p, q in zip(a, b)]; c = [(p + q) / 2 for p, q in zip(a, b)]
    bmesh.ops.subdivide_edges(bm, edges=bm.edges, cuts=15, use_grid_fill=True)
    for v in bm.verts:
        p = Vector([v.co[i] * s[i] for i in range(3)]); h = Vector([s[i] / 2 for i in range(3)]); q = Vector([max(-h[i] + r, min(h[i] - r, p[i])) for i in range(3)]); d = p - q
        if d.length > 1e-6: p = q + d.normalized() * r
        n = [p[i] / h[i] for i in range(3)]
        for i in range(3):
            j, k = (i + 1) % 3, (i + 2) % 3; p[i] += puff * n[i] * (1 - n[j] ** 2) * (1 - n[k] ** 2)
        v.co = p
    me = bpy.data.meshes.new('soft'); bm.to_mesh(me); bm.free(); o = obj('soft', me, m, True); o.location = c
    if rot: o.rotation_euler = rot
    return o
def lathe(pr, m, loc=(0, 0, 0), axis='Z', n=64, name='lathe'):
    vs, fs = [], []
    for r, z in pr:
        for i in range(n): a = 2 * pi * i / n; vs.append((r * cos(a), r * sin(a), z))
    for k in range(len(pr) - 1):
        for i in range(n): j = (i + 1) % n; fs.append((k * n + i, k * n + j, (k + 1) * n + j, (k + 1) * n + i))
    me = bpy.data.meshes.new(name); me.from_pydata(vs, [], fs); me.validate(); o = obj(name, me, m, True); o.location = loc
    if axis == 'X': o.rotation_euler = (0, pi / 2, 0)
    if axis == 'Y': o.rotation_euler = (-pi / 2, 0, 0)
    es = o.modifiers.new('e', 'EDGE_SPLIT'); es.split_angle = radians(35)
    return o
def cyl(a, b, r, m, n=32, r2=None):
    a, b = Vector(a), Vector(b); d = b - a; r2 = r if r2 is None else r2
    o = lathe([(0.0001, 0), (r, 0), (r2, d.length), (.0001, d.length)], m, a, n=n); o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); return o
def tube(pts, r, m, res=8):
    cu = bpy.data.curves.new('tube', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 5; cu.resolution_u = res
    s = cu.splines.new('NURBS'); s.points.add(len(pts) - 1); s.use_endpoint_u = True; s.order_u = 4
    for p, q in zip(s.points, pts): p.co = (*q, 1)
    o = bpy.data.objects.new('tube', cu); coll(CUR).objects.link(o); cu.materials.append(M[m]); return o
def prism(poly, z0, z1, m, bv=.004, seg=2, name='prism'):
    n = len(poly); vs = [(x, y, z0) for x, y in poly] + [(x, y, z1) for x, y in poly]; fs = [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    me = bpy.data.meshes.new(name); me.from_pydata(vs, [], fs); o = obj(name, me, m)
    if bv: bevel(o, bv, seg)
    return o
def grid(f, nu, nv, m, name='grid', smooth=True):
    vs = [f(i / (nu - 1), j / (nv - 1)) for j in range(nv) for i in range(nu)]; fs = [(j * nu + i, j * nu + i + 1, (j + 1) * nu + i + 1, (j + 1) * nu + i) for j in range(nv - 1) for i in range(nu - 1)]
    me = bpy.data.meshes.new(name); me.from_pydata(vs, [], fs); uv = me.uv_layers.new(name='UVMap')
    for p in me.polygons:
        for li in p.loop_indices: v = me.loops[li].vertex_index; uv.data[li].uv = ((v % nu) / (nu - 1), (v // nu) / (nv - 1))
    return obj(name, me, m, smooth)
def move(objs, loc, rz=0, scale=1):
    e = bpy.data.objects.new('grp', None); coll(CUR).objects.link(e); e.location = loc; e.rotation_euler = (0, 0, rz); e.scale = (scale,) * 3
    for o in objs: o.parent = e
    return e
class group:                                          # collect what is made inside, then place it as one
    def __enter__(s): s.a = set(coll(CUR).objects); return s
    def __exit__(s, *k): s.o = [o for o in coll(CUR).objects if o not in s.a and o.parent is None]

# ---------------------------------------------------------------- room
WZ0, WZ1, WW = .89, 1.745, .87
WIN = [.95, 2.93]
def ribbed(x0, x1, y, z0, z1, out):                   # upper wall covering, fine vertical ribs
    n = max(3, int((x1 - x0) / .0045)); f = lambda u, v: (x0 + u * (x1 - x0), y + out * .0028 * abs(sin(pi * (x0 + u * (x1 - x0)) / .021)), z0 + v * (z1 - z0)); return grid(f, n, 2, 'rib', 'ribbed')
def sidewall(y, out):                                 # out = +1 if the room lies towards +y
    t = -out * .10; ed = [0.0]
    for c in WIN: ed += [c - WW / 2, c + WW / 2]
    ed.append(L); q = lambda a, b: (min(a, b), max(a, b)); y0, y1 = q(y, y + t)
    box((0, y0, 0), (L, y1, WZ0), 'blue', 0); box((0, y0, WZ1), (L, y1, HW + .05), 'rib', 0)
    for i in range(0, len(ed), 2): box((ed[i], y0, WZ0), (ed[i + 1], y1, WZ1), 'rib', 0); ribbed(ed[i], ed[i + 1], y + out * .001, WZ0 - .06, HW, out)
    for i in range(len(WIN)): ribbed(WIN[i] - WW / 2, WIN[i] + WW / 2, y + out * .001, WZ1, HW, out)
    a, b = q(y, y + out * .020); box((0, a, WZ0 - .085), (L, b, WZ0 - .045), 'oak', .006); a, b = q(y, y + out * .035); box((0, a, HW - .015), (L, b, HW + .04), 'mahog', .010, 3)
    a, b = q(y, y + out * .016); box((0, a, 0), (L, b, .09), 'mahog', .006)
    for c in WIN:
        a, b = q(y + t * .15, y + out * .028); x0, x1 = c - WW / 2, c + WW / 2
        box((x0 - .03, a, WZ0 - .045), (x1 + .03, y + out * .06 if out > 0 else b, WZ0 - .005) if out > 0 else (x1 + .03, b, WZ0 - .005), 'oak', .006)
        for zz in ((WZ0 - .005, WZ0 + .045), (WZ1 - .05, WZ1)): box((x0, a, zz[0]), (x1, b, zz[1]), 'oak', .006)
        for xx in ((x0, x0 + .05), (x1 - .05, x1)): box((xx[0], a, WZ0), (xx[1], b, WZ1), 'oakz', .006)
        a2, b2 = q(y + t * .30, y + out * .012); box((x0 + .05, a2, WZ0 + .55), (x1 - .05, b2, WZ0 + .615), 'oak', .006); box((c - .06, a, WZ0 + .565), (c + .06, y + out * .024 if out > 0 else y - .024, WZ0 + .598), 'brass', .005)
        a, b = q(y + out * .02, y + out * .135); box((x0 - .13, a, WZ1 + .035), (x1 + .13, b, WZ1 + .185), 'mahog', .010, 3); a, b = q(y + out * .015, y + out * .15); box((x0 - .145, a, WZ1 + .18), (x1 + .145, b, WZ1 + .205), 'mahog', .008, 3)
        for s in (-1, 1):                             # curtains, drawn aside
            xa = c + s * (WW / 2 + .055); wd = .27; ph = random.random() * 6
            grid(lambda u, v, xa=xa, s=s, ph=ph: (xa - s * .02 + (u - .5) * wd * (1 - .28 * sin(pi * min(1, v * 1.25)) ** 2 * .6) - s * .03 * (1 - v), y + out * (.072 + (.030 + .010 * (1 - v)) * sin(u * 2 * pi * 4.5 + ph + .5 * sin(v * 3)) * (.7 + .3 * sin(u * 9 + ph)) + .012 * (1 - v)), .66 + v * (WZ1 + .09 - .66)), 130, 40, 'curt', 'curtain')
        if y > 1:                                     # heater box below the window
            a, b = q(y, y + out * .115); box((c - .27, a, .13), (c + .27, b, .72), 'radiator', .012, 3)
            for k in range(9): box((c - .20 + k * .045, y + out * .1135 - .002, .17), (c - .18 + k * .045, y + out * .1135 + .002, .25), 'black', 0)
            for sx in (-.2, .2): cyl((c + sx, y + out * .115, .60), (c + sx, y + out * .125, .60), .012, 'brass', 20)
sidewall(W, -1); sidewall(0, 1)
box((-.06, -.1, -.05), (L + .1, W + .1, 0), 'floor', 0)
YC = W / 2                                            # ceiling: a shallow vault with a cove
def vault(u, v):
    a = (u - .5) * 2; s = 1 if a > 0 else -1; k = abs(a) ** 2.6; return (-.02 + v * (L + .04), YC + a * (W / 2), HW + .03 + (HC - HW - .03) * (1 - k) ** .42)
grid(vault, 90, 3, 'white', 'ceiling')
def pipe(y): cyl((0, y, HW + .10), (L, y, HW + .10), .028, 'white', 24)
pipe(W - .05); pipe(.05)
# end wall with the corridor door
DY0, DY1, DH = .09, .76, 2.00
def endface(x, out, y0, y1, corridor=True):
    grid(lambda u, v: (x + out * .0028 * abs(sin(pi * (y0 + u * (y1 - y0)) / .021)), y0 + u * (y1 - y0), WZ0 - .06 + v * (HW - WZ0 + .06)), int((y1 - y0) / .0045), 2, 'rib', 'ribbed')
    box((x - .03, y0, 0), (x, y1, WZ0 - .05), 'blue', 0) if out > 0 else box((x, y0, 0), (x + .03, y1, WZ0 - .05), 'blue', 0)
    a, b = sorted((x, x + out * .02)); box((a, y0, WZ0 - .085), (b, y1, WZ0 - .045), 'oakz', .006); a, b = sorted((x, x + out * .035)); box((a, y0, HW - .015), (b, y1, HW + .04), 'mahogy', .010, 3); a, b = sorted((x, x + out * .016)); box((a, y0, 0), (b, y1, .09), 'mahogy', .006)
box((-.06, DY1, 0), (-.002, W + .1, HC + .25), 'white', 0); box((-.06, -.1, DH + .02), (-.002, DY1, HC + .25), 'white', 0); box((-.06, -.1, 0), (-.002, DY0, DH + .02), 'rib', 0)   # no two faces in the same plane: they come out black
endface(0, 1, DY1 + .06, W)
for a, b in (((-.08, DY0 - .04, 0), (.035, DY0 + .025, DH + .05)), ((-.08, DY1 - .025, 0), (.035, DY1 + .06, DH + .05))): box(a, b, 'mahogz', .010, 3)
box((-.084, DY0 - .044, DH), (.039, DY1 + .064, DH + .075), 'mahogy', .010, 3); box((-.08, DY0, -.01), (.03, DY1, .015), 'brass', .004)
box((L, -.1, 0), (L + .06, W + .1, HC + .25), 'white', 0); endface(L, -1, 0, W)
# door in the far wall behind the armchairs, closed
box((L - .03, .55, 0), (L, 1.30, 1.95), 'mahogz', .008); box((L - .042, .66, 1.05), (L - .028, 1.19, 1.82), 'mahogz', .012); box((L - .042, .66, .18), (L - .028, 1.19, .92), 'mahogz', .012); lathe([(.001, 0), (.012, 0), (.012, .03), (.024, .04), (.024, .055), (.001, .062)], 'brass', (L - .03, .62, 1.0), 'X').rotation_euler = (0, -pi / 2, 0)
# corridor
CX = -5.2
box((CX, -.1, -.05), (-.06, 1.02, 0), 'floor', 0); box((CX, -.12, 2.12), (-.06, 1.02, 2.16), 'white', 0); box((CX - .04, -.1, 0), (CX, 1.0, 2.2), 'mahogz', 0)
box((CX, .94, 0), (-.06, 1.0, 2.12), 'mahog', 0)
for i in range(5):
    x = -.55 - i * .95
    for a, b in ((-.36, -.32), (.32, .36)): box((x + a, .905, 0), (x + b, .945, 2.0), 'oakz', .008)
    box((x - .32, .918, .02), (x + .32, .942, 1.98), 'mahogz', .004); box((x - .24, .910, 1.0), (x + .24, .925, 1.85), 'oakz', .010); box((x - .24, .910, .16), (x + .24, .925, .88), 'oakz', .010); cyl((x + .27, .92, 1.0), (x + .27, .87, 1.0), .009, 'brass', 20); cyl((x + .275, .873, 1.0), (x + .17, .873, 1.0), .008, 'brass', 20)
    box((x - .48, -.1, 0), (x - .34, .02, 2.12), 'mahog', .004); box((x - .34, -.1, 0), (x + .48, .02, .92), 'mahog', .004); box((x - .34, -.1, 1.82), (x + .48, .02, 2.12), 'mahog', .004); box((x - .34, -.05, 1.42), (x + .48, .0, 1.48), 'oak', .004)
grid(lambda u, v: (CX + u * (-CX - .10), .15 + v * .60, .010), 2, 2, 'runner', 'runner')

# ---------------------------------------------------------------- rugs
def carpet(x0, x1, y0, y1, m): grid(lambda u, v: (x0 + u * (x1 - x0), y0 + v * (y1 - y0), .011 + .0012 * sin(u * 31) * sin(v * 23)), 60, 40, m, 'rug'); box((x0, y0, 0), (x1, y1, .008), 'trim', 0)
carpet(.46, 3.95, .82, 2.70, 'rugA'); carpet(1.15, 2.70, .12, .72, 'rugB')

# ---------------------------------------------------------------- furniture
def leg(x, y, z, m='mahogz', s=.03): lathe([(.001, 0), (s * .55, 0), (s * .62, z * .1), (s, z), (.001, z)], m, (x, y, 0), n=24)
def seat(w, d, arms=.17, back=.86, cushions=1):       # sofa or armchair, facing +x, centred on y = 0
    with group() as g:
        h = .23; soft((-.02, -w / 2 + arms * .7, h - .05), (d - .03, w / 2 - arms * .7, h + .10), 'cloth', .035)
        cw = (w - 2 * arms) / cushions
        for i in range(cushions): soft((.14, -w / 2 + arms + i * cw + .003, h + .08), (d + .015, -w / 2 + arms + (i + 1) * cw - .003, h + .235), 'cloth', .055, .018)
        soft((-.10, -w / 2 + arms * .55, h - .03), (.13, w / 2 - arms * .55, back), 'cloth', .075, .028, rot=(0, radians(-9), 0))
        for s in (-1, 1):
            y0, y1 = sorted((s * w / 2, s * (w / 2 - arms))); soft((-.03, y0 + .012, h - .06), (d - .02, y1 - .012, .52), 'cloth', .045, .006); o = soft((-.02, y0 - .012, .455), (d + .004, y1 + .012, .625), 'cloth', .082, .004); o.rotation_euler = (0, radians(3), 0)
            lathe([(.001, 0), (.050, 0), (.055, .004), (.001, .010)], 'cloth', (d + .002, (y0 + y1) / 2, .535), 'X', 32)
        for x in (.05, d - .07):
            for s in (-1, 1): leg(x, s * (w / 2 - .09), .17)
    return g.o
move(seat(1.66, .74, cushions=1), (.165, 1.80, .011), 0)
for y, r in ((1.42, 172), (2.30, 184)): move(seat(.78, .74), (4.16, y, .011), radians(r))
def chair():                                          # facing +x
    with group() as g:
        w, d = .44, .42; soft((-.01, -w / 2 + .012, .425), (d, w / 2 - .012, .505), 'cloth', .030, .014)
        for a, b in (((-.02, -w / 2, .39), (d, -w / 2 + .024, .445)), ((-.02, w / 2 - .024, .39), (d, w / 2, .445)), ((d - .024, -w / 2, .39), (d, w / 2, .445)), ((-.02, -w / 2, .39), (.004, w / 2, .445))): box(a, b, 'mahog', .005)
        for s in (-1, 1):
            y = s * (w / 2 - .018); tube([(d - .02, y, .44), (d - .012, y, .3), (d - .02, y, .12), (d - .035, y, 0)], .017, 'mahogz'); tube([(-.075, y, 0), (-.025, y, .2), (0, y, .42), (-.03, y, .65), (-.095, y * .96, .91)], .0165, 'mahogz'); box((.0, y - .008, .17), (d - .02, y + .008, .20), 'mahog', .004)
        o = soft((-.075, -w / 2 + .045, .55), (-.035, w / 2 - .045, .83), 'cloth', .018, .012, rot=(0, radians(-13), 0)); box((-.115, -w / 2 + .012, .845), (-.080, w / 2 - .012, .925), 'mahogy', .014, 3, rot=(0, radians(-13), 0)); box((-.05, -w / 2 + .02, .52), (-.028, w / 2 - .02, .555), 'mahogy', .006, rot=(0, radians(-9), 0)); box((.17, -w / 2 + .02, .17), (.19, w / 2 - .02, .195), 'mahogy', .004)
    return g.o
TX, TY = 2.09, 1.92; TL, TW, TH = 1.36, .85, .755    # table
c = .11; poly = [(-TL / 2 + c, -TW / 2), (TL / 2 - c, -TW / 2), (TL / 2, -TW / 2 + c), (TL / 2, TW / 2 - c), (TL / 2 - c, TW / 2), (-TL / 2 + c, TW / 2), (-TL / 2, TW / 2 - c), (-TL / 2, -TW / 2 + c)]
with group() as g:
    prism(poly, TH - .030, TH, 'tablein', .006, 3); prism([(x * .885, y * .815) for x, y in poly], TH - .01, TH + .0006, 'table', 0); prism([(x * .895, y * .83) for x, y in poly], TH - .01, TH + .0003, 'mahog', 0)
    for s in (-1, 1): box((-TL / 2 + .13, s * (TW / 2 - .075) - .011, TH - .115), (TL / 2 - .13, s * (TW / 2 - .075) + .011, TH - .03), 'table', .003); box((s * (TL / 2 - .095) - .011, -TW / 2 + .11, TH - .115), (s * (TL / 2 - .095) + .011, TW / 2 - .11, TH - .03), 'table', .003)
    for sx in (-1, 1):
        for sy in (-1, 1): x, y = sx * (TL / 2 - .105), sy * (TW / 2 - .085); tube([(x, y, TH - .03), (x + sx * .014, y + sy * .014, .52), (x - sx * .012, y - sy * .012, .22), (x + sx * .018, y + sy * .018, 0)], .029, 'mahogz')
move(g.o, (TX, TY, .011))
PEOPLE = globals().get('PEOPLE', False)
# where they sit: end of the table (towards the sofa), window side, door side twice
SEATS = [(TX - .95, 1.93, 2), (TX - .02, 2.585, 270), (TX - .33, 1.255, 90), (TX + .30, 1.255, 90)] if PEOPLE else [(TX - .92, 2.04, 4), (TX - .02, 2.50, 268), (TX - .33, 1.32, 90), (TX + .30, 1.27, 86)]
for (x, y, r), b_ in zip(SEATS, (.195, .200, .195, .200) if PEOPLE else (0, 0, 0, 0)): move(chair(), (x - b_ * cos(radians(r)), y - b_ * sin(radians(r)), .011), radians(r))   # the chair back goes behind his back
# wall lamps over the sofa
for y in (1.38, 2.10):
    with group() as g:
        prism([(-.045, 0), (.045, 0), (.052, .05), (.03, .10), (.018, .145), (0, .165), (-.018, .145), (-.03, .10), (-.052, .05)], 0, .018, 'oakz', .006, 3); tube([(0, .02, .02), (0, -.02, .07), (0, -.085, .09), (0, -.115, .10)], .008, 'black')
    e = move(g.o, (.034, y, 1.70), 0); e.rotation_euler = Euler((-pi / 2, 0, pi / 2), 'XYZ')
    lathe([(.014, .085), (.020, .080), (.026, .05), (.052, .012), (.060, 0), (.057, .001), (.024, .046), (.012, .078)], 'shade', (.135, y, 1.775)); lathe([(.001, 0), (.016, .004), (.020, .018), (.012, .038), (.001, .042)], 'glassw', (.135, y, 1.792), n=24)
box((.002, .885, 1.36), (.014, .930, 1.62), 'ceramic', .008); box((.014, .902, 1.42), (.0155, .912, 1.59), 'needle', 0)   # thermometer
# coffee for four
def cup(x, y, a=0):
    z = TH + .012; lathe([(.001, 0), (.030, 0), (.036, .004), (.068, .012), (.070, .014), (.036, .007), (.001, .006)], 'ceramic', (x, y, z)); lathe([(.001, .008), (.020, .008), (.024, .012), (.037, .040), (.040, .062), (.0385, .062), (.035, .042), (.001, .030)], 'ceramic', (x, y, z)); lathe([(.001, .052), (.0375, .052)], 'coffee', (x, y, z)); ca, sa = cos(a), sin(a)
    tube([(x + ca * .036, y + sa * .036, z + .052), (x + ca * .062, y + sa * .062, z + .052), (x + ca * .058, y + sa * .058, z + .026), (x + ca * .032, y + sa * .032, z + .024)], .0035, 'ceramic')
for x, y, a in (((1.86, 1.87, 1), (2.23, 1.62, 2), (1.86, 2.07, 4), (1.59, 1.78, 3)) if PEOPLE else ((TX - .33, 1.65, 1), (TX + .32, 1.64, 2), (TX - .02, 2.19, 4), (TX - .53, 1.98, 3))): cup(x, y, a)
lathe([(.001, 0), (.045, 0), (.075, .018), (.082, .030), (.080, .031), (.045, .008), (.001, .006)], 'crystal', (TX + .10, 1.90, TH + .012))

# ---------------------------------------------------------------- microphone (condenser bottle, after the Yle photo), y-up built on z
CUR = 'mic'
def microphone(z=0):
    r = .0335
    with group() as g:
        lathe([(.001, 0), (.013, 0), (.0145, .030), (.018, .032), (.024, .038), (.024, .052), (.022, .054), (.022, .062), (r + .003, .066), (r + .004, .070), (r + .004, .092), (r, .096), (r, .215), (r + .003, .218), (r + .004, .222), (r + .004, .236), (r - .002, .242), (.008, .246), (.008, .252), (.001, .252)], 'grey')
        lathe([(.001, -.0095), (.022, -.0095), (.0245, -.007), (.0245, .007), (.022, .0095), (.001, .0095)], 'steel', (0, 0, .277), 'X', 64)     # capsule: a drum on edge
        for s in (-1, 1): m = grid(lambda u, v, s=s: (s * .0100, .021 * (v ** .5) * cos(2 * pi * u), .277 + .021 * (v ** .5) * sin(2 * pi * u)), 60, 14, 'mesh', 'capsule mesh')
        lathe([(.001, 0), (.0052, 0), (.0055, .003), (.001, .0035)], 'black', (r + .003, 0, .081), 'X', 24)
        box((r - .004, -.018, .108), (r + .0012, .018, .122), 'black', .001)
    return g.o
def meshmat():
    def f(N, K, b, m):
        c = N.new('ShaderNodeTexCoord'); w = [N.new('ShaderNodeTexWave') for _ in range(2)]
        for t, d in zip(w, 'YZ'): t.bands_direction = d; t.inputs['Scale'].default_value = 330; K.new(c.outputs['Object'], t.inputs['Vector'])
        a = N.new('ShaderNodeMath'); a.operation = 'MAXIMUM'; K.new(w[0].outputs[1], a.inputs[0]); K.new(w[1].outputs[1], a.inputs[1]); r = N.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position = .45; r.color_ramp.elements[1].position = .7; r.color_ramp.elements[0].color = (.01, .01, .01, 1); r.color_ramp.elements[1].color = (.6, .6, .58, 1)
        K.new(a.outputs[0], r.inputs[0]); K.new(r.outputs[0], b.inputs['Base Color'])
    return mat('capsule_mesh', (.5, .5, .5), .35, metal=.8, tex=f)
M['mesh'] = meshmat()
MX, MY, MZ = 3.06, 2.36, 1.02                          # on a floor stand, in plain sight beside the table
with group() as g:
    for a in (90, 210, 330): t = radians(a); tube([(0, 0, .13), (cos(t) * .05, sin(t) * .05, .125), (cos(t) * .16, sin(t) * .16, .055), (cos(t) * .23, sin(t) * .23, .012)], .0085, 'steel'); lathe([(.001, 0), (.012, 0), (.012, .012), (.001, .016)], 'black', (cos(t) * .23, sin(t) * .23, 0), n=24)
    cyl((0, 0, .10), (0, 0, .64), .012, 'steel'); cyl((0, 0, .60), (0, 0, MZ), .0075, 'chrome'); lathe([(.012, 0), (.018, .004), (.018, .034), (.012, .038)], 'black', (0, 0, .61))
move(g.o, (MX, MY, .011)); move(microphone(), (MX, MY, MZ + .008), radians(205))
tube([(MX, MY, MZ + .02), (MX + .02, MY + .03, MZ - .06), (MX + .03, MY + .03, .6), (MX + .02, MY + .02, .25), (MX + .06, MY + .10, .03), (MX - .2, MY + .38, .019), (MX - 1.0, 2.62, .018), (.9, 2.60, .018)], .0045, 'cable')
tube([(MX + .06, MY - .02, .018), (MX - .2, .98, .017), (1.6, .86, .017), (.7, .72, .017), (.1, .55, .020), (-.8, .28, .02), (-2.6, .24, .018)], .0045, 'cable')

# ---------------------------------------------------------------- tape machine and battery amplifier, on their own bench (where they really stood is not known)
CUR = 'gear'; GX, GY, GZ = 0, 0, 0
def recorder():
    A, D, Hh = .66, .44, .30
    with group() as g:
        box((-A / 2, -D / 2, 0), (A / 2, D / 2, Hh), 'leather', .008, 3); box((-A / 2 + .012, -D / 2 + .012, Hh), (A / 2 - .012, D / 2 - .012, Hh + .010), 'deck', .003)
        for sx in (-1, 1):
            for sy in (-1, 1):
                x, y = sx * A / 2, sy * D / 2; box((min(x + sx * .0015, x - sx * .026), y - .0012 if sy < 0 else y - .001, .004), (max(x + sx * .0015, x - sx * .026), y + .001 if sy < 0 else y + .0012, Hh - .004), 'trim', 0); box((x - .0012 if sx < 0 else x - .001, min(y, y - sy * .026), .004), (x + .001 if sx < 0 else x + .0012, max(y, y - sy * .026), Hh - .004), 'trim', 0)
                for zc in (0, Hh): box((x - sx * .034, y - .003, zc - .017 if zc else -.002), (x + sx * .003, y + .003, zc + .002 if zc else .017), 'chrome', .002)
                for k in range(9): lathe([(.001, 0), (.0022, 0), (.0016, .0012), (.001, .0014)], 'brass', (x - sx * .013, y + sy * .0012, .025 + k * .031), 'Y', 10).rotation_euler = (pi / 2 * (-1 if sy > 0 else 1), 0, 0)
        for zc in (.006, Hh - .012): box((-A / 2 + .03, -D / 2 - .0016, zc), (A / 2 - .03, -D / 2, zc + .010), 'trim', 0)
        for x0, zc in ((-.245, .165), (.03, .075)):   # vents
            box((x0, -D / 2 - .003, zc), (x0 + .20, -D / 2, zc + .052), 'deck', .0015)
            for i in range(4):
                for j in range(7): k = x0 + .012 + j * .0255 + (i % 2) * .008; box((k, -D / 2 - .0034, zc + .010 + i * .0095), (k + .016, -D / 2 - .0022, zc + .0135 + i * .0095), 'black', 0)
        box((-.055, -D / 2 - .010, .205), (-.018, -D / 2, .285), 'chrome', .003); box((-.050, -D / 2 - .016, .235), (-.023, -D / 2 - .008, .262), 'steel', .003); cyl((-.052, -D / 2 - .012, .272), (-.021, -D / 2 - .012, .272), .005, 'chrome', 20)
        top = Hh + .010; R = []
        for i, (x, rt) in enumerate(((-.165, .068), (.165, .112))):    # two flat plates, tape wound on open hubs
            y = .058; with_ = [lathe([(.001, .020), (.143, .020), (.1445, .0212), (.143, .0225), (.001, .0225)], 'alu', (x, y, top), n=160), cyl((x, y, top), (x, y, top + .020), .022, 'black')]
            n = 26; pr = [(.036, .0227)] + [(.036 + (rt - .036) * k / n, .0292 + .00018 * (k % 2)) for k in range(n + 1)] + [(rt, .0227)]; p = lathe(pr, 'tape', (x, y, top), n=128, name='pancake')
            h = [p, lathe([(.001, .0228), (.036, .0228), (.036, .0300), (.034, .0308), (.001, .0308)], 'alu', (x, y, top)), lathe([(.001, .0308), (.012, .0308), (.012, .036), (.007, .040), (.001, .041)], 'steel', (x, y, top))]
            for a in range(3):
                t = 2 * pi * a / 3 + .4 + i; o = box((-.004, -.004, 0), (.021, .004, .008), 'steel', .002); o.location = (x + cos(t) * .015, y + sin(t) * .015, top + .0365); o.rotation_euler = (0, 0, t); h.append(o); q = lathe([(.001, 0), (.0042, 0), (.0042, .0006), (.001, .0006)], 'black', (x + cos(t + 1) * .027, y + sin(t + 1) * .027, top + .0309), n=16); h.append(q)
            e = bpy.data.objects.new(f'reel{i}', None); coll(CUR).objects.link(e); e.location = (x, y, 0); R.append((e, h, x, y))
        yb = -.128; hb = prism([(-.15, -.030), (.045, -.030), (.052, -.036), (.150, -.036), (.150, .030), (.055, .030), (.045, .036), (-.15, .036)], top, top + .052, 'deck', .010, 4); hb.location = (0, yb, 0)
        box((-.072, yb - .0315, top + .024), (-.030, yb - .0295, top + .040), 'steel', .001)
        cyl((-.195, yb + .02, top), (-.195, yb + .02, top + .022), .024, 'chrome'); cyl((-.195, yb + .02, top + .022), (-.195, yb + .02, top + .046), .015, 'chrome'); cyl((.182, yb + .012, top), (.182, yb + .012, top + .040), .019, 'crystal'); cyl((.182, yb + .012, top), (.182, yb + .012, top + .041), .008, 'chrome'); cyl((.196, yb - .024, top), (.196, yb - .024, top + .044), .009, 'chrome')
        lathe([(.001, 0), (.028, 0), (.030, .004), (.030, .014), (.027, .018), (.0245, .016), (.001, .0155)], 'black', (.035, yb + .072, top + .006)); lathe([(.001, 0), (.0245, 0)], 'paper', (.035, yb + .072, top + .0222)); box((.034, yb + .070, top + .0225), (.036, yb + .092, top + .0232), 'black', 0)
        for i, m in enumerate(('black', 'black', 'black', 'ceramic')): x = -.285 + i * .032; lathe([(.001, 0), (.010, 0), (.010, .010), (.0125, .012), (.0125, .021), (.010, .024), (.001, .0245)], m, (x, -.150, top)); box((x - .011, -.180, top), (x + .011, -.172, top + .0012), 'paper', 0)
        for x, y in ((.255, -.100), (.292, -.100)): lathe([(.001, 0), (.017, 0), (.017, .006), (.012, .008), (.012, .020), (.010, .022), (.001, .022)], 'black', (x, y, top))
        cyl((.262, -.160, top), (.262, -.160, top + .006), .009, 'chrome'); cyl((.262, -.160, top + .004), (.268, -.166, top + .024), .003, 'chrome'); cyl((.268, -.166, top + .022), (.271, -.169, top + .034), .006, 'black', r2=.005); cyl((.215, -.165, top), (.215, -.165, top + .012), .010, 'steel')
        # the tape itself: from the full reel, past the heads, to the empty one
        zt = top + .0258; pts = [(.165 - .112 * cos(1.05), .058 - .112 * sin(1.05)), (.196 + .009, yb - .024), (.15, yb), (-.15, yb), (-.195 - .015, yb + .02), (-.165 - .068, .058 - .01)]
        pts = [(.165 + .1115 * cos(-.75), .058 + .1115 * sin(-.75)), (.206, yb - .024), (.196, yb - .034), (.152, yb - .004), (-.152, yb - .002), (-.196, yb + .004), (-.2105, yb + .022), (-.165 - .0675 * cos(.35), .058 - .0675 * sin(.35))]
        vs = [(x, y, zt - .00325 + k * .0065) for x, y in pts for k in (0, 1)]; me = bpy.data.meshes.new('tape'); me.from_pydata(vs, [], [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(len(pts) - 1)]); obj('tape', me, 'tape')
        box((A / 2, -.09, .15), (A / 2 + .004, -.02, .24), 'steel', .003); box((A / 2 + .004, -.075, .175), (A / 2 + .055, -.035, .215), 'chrome', .008, 3); tube([(A / 2 + .05, -.055, .195), (A / 2 + .10, -.055, .19), (A / 2 + .13, -.07, .10), (A / 2 + .10, -.12, .02), (A / 2 + .02, -.25, .008), (A / 2 - .2, -.42, .008), (A / 2 - .75, -.40, .008)], .0068, 'cable')
        tube([(A / 2 + .004, .02, .19), (A / 2 + .035, .03, .19), (A / 2 + .035, .15, .19), (A / 2 + .004, .16, .19)], .011, 'leather')
    for e, h, x, y in R:
        for o in h: o.parent = e; o.location = (o.location.x - x, o.location.y - y, o.location.z)
    return [o for o in g.o if o.parent is None]
def amplifier():
    with group() as g:
        w, d, h1, h2 = .30, .21, .165, .140; box((-w / 2 - .01, -d / 2 - .008, 0), (w / 2 + .012, d / 2, h1), 'greyd', .006, 3); box((-w / 2 + .012, -d / 2 - .010, .012), (w / 2 - .012, -d / 2 - .006, h1 - .012), 'greyd', .002)
        box((-w / 2, -d / 2 + .02, h1), (w / 2, d / 2, h1 + h2), 'greyd', .006, 3); f = -d / 2 + .02; box((-w / 2 + .012, f - .003, h1 + .010), (w / 2 - .012, f, h1 + h2 - .010), 'panel', .0015)
        zc = h1 + .098; box((-.028, f - .014, zc - .034), (.032, f, zc + .034), 'black', .004); lathe([(.001, 0), (.022, 0)], 'paper', (.002, f - .0145, zc), 'Y').rotation_euler = (pi / 2, 0, 0); o = box((-.0007, -.0004, 0), (.0007, .0004, .021), 'needle', 0); o.location = (.002, f - .0155, zc - .008); o.rotation_euler = (0, radians(24), 0)
        for x in (-.046, .030): lathe([(.001, 0), (.023, 0), (.023, .004), (.019, .006), (.018, .020), (.001, .021)], 'black', (x, f - .003, h1 + .034), 'Y').rotation_euler = (pi / 2, 0, 0)
        for x, z in ((-.105, .108), (-.062, .108), (-.062, .070), (.055, .108), (.055, .070), (.088, .108)): lathe([(.001, 0), (.007, 0), (.007, .008), (.004, .016), (.001, .017)], 'black' if x < .08 else 'chrome', (x, f - .003, h1 + z), 'Y').rotation_euler = (pi / 2, 0, 0)
        for x in (-.128, .124): tube([(x, f - .003, h1 + .045), (x, f - .024, h1 + .047), (x, f - .024, h1 + .103), (x, f - .003, h1 + .105)], .0032, 'chrome')
        tube([(-.075, .02, h1 + h2 + .002), (-.07, .02, h1 + h2 + .035), (0, .02, h1 + h2 + .046), (.07, .02, h1 + h2 + .035), (.075, .02, h1 + h2 + .002)], .008, 'leather')
        for z in (.018, .034): cyl((.112, f - .003, h1 + z), (.105, f - .040, h1 + z - .004), .0055, 'black' if z < .03 else 'steel')
        for x, m in ((-.045, 'chrome'), (.055, 'black')): e = lathe([(.001, 0), (.026, 0), (.029, .004), (.029, .012), (.022, .017), (.008, .018), (.001, .015)], m, (x, f - .12, .016), n=48); e.rotation_euler = (radians(55), 0, radians(10 if x > 0 else -14))
        tube([(-.052, f - .11, .03), (-.05, f - .05, .085), (0, f - .035, .108), (.045, f - .05, .085), (.06, f - .11, .03)], .0028, 'steel'); tube([(.105, f - .040, h1 + .014), (.10, f - .07, .12), (.09, f - .08, .03), (.14, f - .12, .004), (.10, f - .16, .004), (.03, f - .15, .004), (.05, f - .125, .02)], .0024, 'cable')
    return g.o
