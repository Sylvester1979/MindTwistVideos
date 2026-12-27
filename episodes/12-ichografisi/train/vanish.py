"""Plates for the end (shots 34-35): the same locked frame with him and without him, and how far every point is.
python vanish.py outdir W H samples   -> a.png b.png (picture) za.f32 zb.f32 (depth, metres) cam.f32      then vanish.cpp makes him go"""
import sys, os; D = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, D); from shots import SHOTS, look_of
OD, w_, h_, spp = sys.argv[1:5]; os.makedirs(OD, exist_ok=True); sys.argv = ['x', '--', OD + '/a.png', 'men_wide', w_, h_, spp]
exec(open(D + '/shot.py').read().replace("os.path.dirname(os.path.abspath(__file__))", repr(D)).split('    from bpy_extras.object_utils')[0])
pv = open(D + '/previz.py').read(); exec(pv[pv.index('def curve('):pv.index('for s, (_, NF)')]); cam = S.camera; cam.data.sensor_width = cam.data.sensor_height = 36; sh = next(q for q in SHOTS if q[0] == '34'); setcam(sh, 1)
ax = cam.rotation_euler.to_matrix(); ex, la = look_of('34', 'men'); S.view_settings.exposure = ex; lamps(la); cam.data.dof.focus_distance = (Vector(sh[5][0][1]) - cam.location).dot(-ax.col[2]); cam.data.dof.aperture_fstop = 5.6
np.array([*cam.location, *ax.col[0], *ax.col[1], *(-ax.col[2]), cam.data.lens / 36 * max(RW, RH)], np.float32).tofile(OD + '/cam.f32')
def depth(p):                                           # one ray through the middle of every pixel: no lens blur, no averaging of near and far
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); o = np.array(cam.location); k = cam.data.lens / 36 * max(RW, RH); r, u, f = (np.array(q) for q in (ax.col[0], ax.col[1], -ax.col[2])); z = np.full((RH, RW), 50., np.float32); O = Vector(o)
    for j in range(RH):
        for i in range(RW):
            d = f + r * ((i + .5 - RW / 2) / k) + u * ((RH / 2 - j - .5) / k); hit, l, *_ = S.ray_cast(dg, O, Vector(d))
            if hit: z[j, i] = (np.array(l) - o) @ f
    z.tofile(p)
HIM = [o for o in S.objects if o.name.startswith('man_h')]; print(len(HIM), 'pieces of him', flush=True)
for n in 'ab':
    for o in HIM: o.hide_render = o.hide_viewport = n == 'b'
    cam.data.dof.use_dof = True; R.filepath = f'{OD}/{n}.png'; bpy.ops.render.render(write_still=True); print('picture', n, flush=True)
    depth(f'{OD}/z{n}.f32'); print('depth', n, flush=True)
