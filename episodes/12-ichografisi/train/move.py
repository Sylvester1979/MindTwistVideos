"""Camera move through the saloon: Cycles renders every STEPth frame with depth, warp.cpp makes the frames between.
blender -b -P move.py -- outdir width height samples step nframes [part parts]"""
import sys, os, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); D = os.path.dirname(os.path.abspath(__file__))
ARGS = a = sys.argv[sys.argv.index('--') + 1:]; OD, w_, h_, spp, STEP, NF = a[0], a[1], a[2], a[3], int(a[4]), int(a[5]); os.makedirs(OD, exist_ok=True)
sys.argv = ['x', '--', '/tmp/none.png', 'wide', w_, h_, spp]
src = open(os.path.join(D, 'shot.py')).read().replace("os.path.dirname(os.path.abspath(__file__))", repr(D)); exec(src.split('bpy.ops.render.render(')[0])
cam = S.camera; cam.data.dof.use_dof = False; cam.data.sensor_width = cam.data.sensor_height = 36
# keys: frame part 0..1, position, look-at, lens
KEY = [(0, (4.62, .50, 1.62), (1.30, 1.55, .98), 19), (.30, (4.50, 1.00, 1.50), (1.45, 1.72, .96), 20), (.60, (4.25, 1.78, 1.40), (1.75, 1.88, 1.00), 23), (.82, (3.92, 2.42, 1.345), (2.20, 2.02, 1.09), 29), (1, (3.72, 2.62, 1.335), (2.30, 2.03, 1.105), 34)]
def ease(t): return t * t * (3 - 2 * t) * .55 + t * .45
def at(t):
    t = ease(t); T = [k[0] for k in KEY]; V = [np.array([*k[1], *k[2], k[3]], float) for k in KEY]; i = max(0, min(len(T) - 2, sum(t >= q for q in T) - 1)); u = (t - T[i]) / (T[i + 1] - T[i])
    def tan(j): return (V[min(j + 1, len(V) - 1)] - V[max(j - 1, 0)]) / (T[min(j + 1, len(V) - 1)] - T[max(j - 1, 0)])
    d = T[i + 1] - T[i]; return (2 * u ** 3 - 3 * u ** 2 + 1) * V[i] + (u ** 3 - 2 * u ** 2 + u) * d * tan(i) + (-2 * u ** 3 + 3 * u ** 2) * V[i + 1] + (u ** 3 - u ** 2) * d * tan(i + 1)
def setcam(f):
    v = at(f / (NF - 1)); cam.location = v[:3]; cam.rotation_euler = (Vector(v[3:6]) - Vector(v[:3])).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = v[6]
rows = []
for f in range(NF):
    setcam(f); m = Matrix.LocRotScale(cam.location, cam.rotation_euler, None); fpx = cam.data.lens / 36 * max(RW, RH); rows.append([*m.translation, *m.col[0][:3], *m.col[1][:3], *(-m.col[2])[:3], fpx])
np.array(rows, np.float32).tofile(os.path.join(OD, 'cam.f32'))
S.view_layers[0].use_pass_z = True; S.use_nodes = True; nt = S.node_tree; nt.nodes.clear(); rl = nt.nodes.new('CompositorNodeRLayers'); co_ = nt.nodes.new('CompositorNodeComposite'); fo = nt.nodes.new('CompositorNodeOutputFile'); nt.links.new(rl.outputs['Image'], co_.inputs[0]); nt.links.new(rl.outputs['Depth'], fo.inputs[0])
fo.base_path = OD; fo.format.file_format = 'OPEN_EXR'; fo.format.color_mode = 'RGB'; fo.format.color_depth = '32'; fo.format.exr_codec = 'ZIP'; fo.file_slots[0].path = 'z'
if len(ARGS) > 6 and ARGS[6] == 'cam': print('CAM ONLY'); sys.exit()
for f in sorted(set(list(range(0, NF, STEP)) + [NF - 1])):
    p = os.path.join(OD, f'k{f:04d}.png')
    if os.path.exists(p): continue
    S.frame_set(f); setcam(f); R.filepath = p[:-4] + '_t.png'; bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(os.path.join(OD, f'z{f:04d}.exr')); px = np.empty(RW * RH * 4, np.float32); im.pixels.foreach_get(px); px.reshape(RH, RW, 4)[::-1, :, 0].tofile(p[:-4] + '.z'); bpy.data.images.remove(im); os.remove(os.path.join(OD, f'z{f:04d}.exr'))
    os.rename(p[:-4] + '_t.png', p); print('KEY', f, px[::4].min(), px[::4].max(), flush=True)
print('ALLKEYS')
