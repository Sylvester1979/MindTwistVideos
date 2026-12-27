"""Previz of the whole film from shots.py: Cycles renders every STEPth frame small, with depth; warp makes the frames between (previz_cut.py).
python previz.py outdir W H samples step SET [stills] [names,...]      SET: men | empty | gone | gear · stills = only first, middle, last frame of each shot · FRAMES=60,65 in the environment = only these frames, for tests"""
import sys, os; D = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, D)
from shots import SHOTS, T, FPS, look_of, spin, REELS
a = sys.argv[1:]; OD, w_, h_, spp, STEP, SET = a[0], a[1], a[2], a[3], int(a[4]), a[5]; STILLS = 'stills' in a[6:]; ONLY = next((q.split(',') for q in a[6:] if q != 'stills'), None)
sys.argv = ['x', '--', '/tmp/none.png', {'men': 'men_wide', 'empty': 'men_wide_', 'gone': 'men_wide_mrk', 'gear': 'gear'}[SET], w_, h_, spp]
src = open(os.path.join(D, 'shot.py')).read().replace("os.path.dirname(os.path.abspath(__file__))", repr(D)); exec(src.split('bpy.ops.render.render(')[0].split('    from bpy_extras.object_utils')[0])
import time; cam = S.camera; cam.data.dof.use_dof = False; cam.data.sensor_width = cam.data.sensor_height = 36; COL['mic'].hide_render = SET == 'gear'; C.max_bounces = 4; C.diffuse_bounces = 3
g = bpy.data.node_groups.new('z', 'CompositorNodeTree'); S.view_layers[0].use_pass_z = True; S.compositing_node_group = g; rl = g.nodes.new('CompositorNodeRLayers'); fo = g.nodes.new('CompositorNodeOutputFile'); g.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor'); go = g.nodes.new('NodeGroupOutput'); g.links.new(rl.outputs['Image'], go.inputs[0])
R.compositor_device = 'CPU'; fo.format.media_type = 'IMAGE'; fo.format.file_format = 'OPEN_EXR'; fo.format.color_depth = '32'; fo.file_output_items.new('FLOAT', 'z'); fo.directory = OD; g.links.new(rl.outputs['Depth'], fo.inputs[0])
def curve(K, t):                                        # smooth path through the keys, soft start and stop
    t = t * t * (3 - 2 * t) * .6 + t * .4; X = [k[0] for k in K]; V = [np.array([*k[1], *(np.ravel(k[2]) if len(k) > 2 else ()), *k[3:]], float) for k in K]
    if len(K) == 1: return V[0]
    i = max(0, min(len(X) - 2, sum(t >= q for q in X) - 1)); d = X[i + 1] - X[i]; u = (t - X[i]) / d; tan = lambda j: (V[min(j + 1, len(V) - 1)] - V[max(j - 1, 0)]) / (X[min(j + 1, len(V) - 1)] - X[max(j - 1, 0)])
    return (2 * u ** 3 - 3 * u ** 2 + 1) * V[i] + (u ** 3 - 2 * u ** 2 + u) * d * tan(i) + (-2 * u ** 3 + 3 * u ** 2) * V[i + 1] + (u ** 3 - u ** 2) * d * tan(i + 1)
def point(K, t):                                        # focus: straight from point to point
    i = max(0, min(len(K) - 1, sum(t >= k[0] for k in K) - 1)); j = min(i + 1, len(K) - 1); u = 0 if i == j else (t - K[i][0]) / (K[j][0] - K[i][0]); u = min(1, max(0, u)); u = u * u * (3 - 2 * u); return np.array(K[i][1]) * (1 - u) + np.array(K[j][1]) * u
def setcam(s, t): v = curve(s[4], t); cam.location = v[:3]; cam.rotation_euler = (Vector(v[3:6]) - Vector(v[:3])).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = v[6]
def hubs(s, NF, d, cams):                               # the turning hubs: only these few pixels are rendered on every single frame, with motion blur; warp.cpp lays them in
    E = [bpy.data.objects['reel0'], bpy.data.objects['reel1']]; lim = R.use_compositing; R.use_compositing = False; R.use_motion_blur = True; R.motion_blur_shutter = .5; TOP = .310
    for i, e in enumerate(E):
        e.animation_data_clear()
        for f in range(-1, NF + 1): e.rotation_euler = (0, 0, spin(s[0], f / FPS, REELS[i][2])); e.keyframe_insert('rotation_euler', index=2, frame=f)
    for f in range(NF):
        p = f'{d}/h{f:04d}.bin'
        if os.path.exists(p): continue
        S.frame_set(f); setcam(s, f / (NF - 1)); c = cams[f]; out = []
        for (x, y, _), e in zip(REELS, E):
            a = np.linspace(0, 2 * pi, 24); Q = np.array([(x + .036 * cos(b), y + .036 * sin(b), z) for b in a for z in (TOP + .028, TOP + .045)]) - c[:3]; z = Q @ c[9:12]
            if z.min() < .05: continue
            X, Y = RW / 2 + Q @ c[3:6] / z * c[12], RH / 2 - Q @ c[6:9] / z * c[12]; x0, x1, y0, y1 = max(0, int(X.min()) - 1), min(RW, int(X.max()) + 2), max(0, int(Y.min()) - 1), min(RH, int(Y.max()) + 2)
            if x1 - x0 < 3 or y1 - y0 < 3: continue
            R.use_border = R.use_crop_to_border = True; R.border_min_x, R.border_max_x, R.border_min_y, R.border_max_y = (x0 + .01) / RW, (x1 + .01) / RW, (RH - y1 + .01) / RH, (RH - y0 + .01) / RH; R.filepath = f'{d}/h_t.png'; bpy.ops.render.render(write_still=True)
            im = bpy.data.images.load(R.filepath); w, h = im.size; px = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(px); bpy.data.images.remove(im); assert (w, h) == (x1 - x0, y1 - y0), (w, h, x1 - x0, y1 - y0); out.append((x0, y0, w, h, (px.reshape(h, w, 4)[::-1, :, :3] * 255 + .5).astype(np.uint8)))
        with open(p + '_', 'wb') as o:
            o.write(np.int32(len(out)).tobytes())
            for x0, y0, w, h, q in out: o.write(np.int32((x0, y0, w, h)).tobytes()); o.write(q.tobytes())
        os.rename(p + '_', p)
    R.use_border = False; R.use_motion_blur = False; R.use_compositing = lim; [e.animation_data_clear() for e in E]
for s, (_, NF) in zip(SHOTS, T):
    if s[1] != SET or (ONLY and s[0] not in ONLY) or (not ONLY and s[0] in ("34", "35")): continue      # 34-35 are vanish.py
    ex, la = look_of(s[0], SET); S.view_settings.exposure = ex; lamps(la); d = os.path.join(OD, s[0]); os.makedirs(d, exist_ok=True); rows, fo_ = [], []
    for f in range(NF):
        t = f / (NF - 1); setcam(s, t); m = Matrix.LocRotScale(cam.location, cam.rotation_euler, None); rows.append([*m.translation, *m.col[0][:3], *m.col[1][:3], *(-m.col[2])[:3], cam.data.lens / 36 * max(RW, RH)]); fo_.append(max(.05, float((point(s[5], t) - np.array(cam.location)) @ np.array(rows[-1][9:12]))))
    np.array(rows, np.float32).tofile(d + '/cam.f32'); np.array(fo_, np.float32).tofile(d + '/focus.f32'); q = time.time()
    for f in ([0, NF // 2, NF - 1] if STILLS else [int(q) for q in os.environ['FRAMES'].split(',')] if 'FRAMES' in os.environ else sorted(set(range(0, NF, STEP)) | {NF - 1})):
        p = f'{d}/{"s" if STILLS else "k"}{f:04d}'
        if os.path.exists(p + '.png'): continue
        S.frame_set(f); setcam(s, f / (NF - 1)); fo.file_name = f'{s[0]}_{f:04d}_'; R.filepath = p + '_t.png'; bpy.ops.render.render(write_still=True); e = next(os.path.join(OD, n) for n in os.listdir(OD) if n.startswith(fo.file_name))
        im = bpy.data.images.load(e); px = np.empty(RW * RH * 4, np.float32); im.pixels.foreach_get(px); px.reshape(RH, RW, 4)[::-1, :, 0].tofile(p + '.z'); bpy.data.images.remove(im); os.remove(e); os.rename(p + '_t.png', p + '.png')
    if SET == 'gear' and not STILLS and 'FRAMES' not in os.environ: hubs(s, NF, d, np.array(rows))
    print('SHOT', s[0], NF, '%.1fs' % (time.time() - q), flush=True)
print('ALL', SET)
