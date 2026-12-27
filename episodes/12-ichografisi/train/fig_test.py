import sys, os; D0 = os.path.dirname(os.path.abspath(__file__)); argv = sys.argv[sys.argv.index('--') + 1:]
import bpy, math, numpy as np
from mathutils import Vector, Matrix, Euler
from math import sin, cos, pi, radians
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene
exec(open(os.path.join(D0, 'figure.py')).read())
flat = dict(w=(.36, .13, .80), f=(1, -.45, -.05)); flatR = dict(w=(.36, -.13, .80), f=(1, .45, -.05))
P = dict(armL=flat, armR=dict(w=(.36, -.20, 1.02), f=(.5, .25, .8), n=(.35, .9, 0), e=(-.1, -.5, -1)), sp=(12, 0), ch=(12, 0), nk=(-8, 0), hd=(-6, 0))
W = _weights(); D, H = pose(P, 1.04); X = dress(W, D, H, 1.04)
for h in S.objects: h.hide_viewport = False
np.savez('/home/user/ep12/hbm/test.npz', **{n: q[0] for n, q in X.items()})
_mesh('body', *X['body']); _mesh('j', *X['jacket'][:2]).modifiers.new('s', 'SOLIDIFY').thickness = .004; _mesh('t', *X['trousers'][:2]); X = X['body'][0]
S.render.engine = 'BLENDER_WORKBENCH'; S.display.shading.light = 'STUDIO'; S.display.shading.show_cavity = True; S.render.resolution_x = 640; S.render.resolution_y = 700; print('MIN', X.min(0), X.max(0))
for i, (l, r) in enumerate((((5, 0, .72), (pi / 2, 0, pi / 2)), ((0, -5, .72), (pi / 2, 0, 0)), ((3.4, -3, 2.6), (radians(67), 0, radians(48.6))))):
    c = bpy.data.cameras.new('c'); c.type = 'ORTHO'; c.ortho_scale = 1.55; k = bpy.data.objects.new('c', c); k.location = l; k.rotation_euler = r; S.collection.objects.link(k); S.camera = k; S.render.filepath = '/tmp/f%d.png' % i; bpy.ops.render.render(write_still=True)
