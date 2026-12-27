"""blender -b -P fig_make.py -- h|m|r|k   : poses and dresses one man -> /home/user/ep12/fig/<who>.pkl and a grey check sheet. The simulation is kept in <who>_sim4.pkl: delete it when the pose or the garment changes"""
import sys, os; D0 = os.path.dirname(os.path.abspath(__file__)); WHO = sys.argv[sys.argv.index('--') + 1]
import bpy, math, numpy as np, pickle
from mathutils import Vector, Matrix, Euler
from math import sin, cos, pi, radians
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene
exec(open(os.path.join(D0, 'figure.py')).read())
MEN = dict(
    h=('double', 1.04, .35, dict(sp=(12, 0), ch=(12, 4), nk=(-6, 8), hd=(-8, 20), legL=(.15, .05), legR=(.12, -.14), armR=dict(w=(.37, -.19, 1.03), f=(.55, .30, .75), n=(.30, .90, -.1), e=(-.1, -.5, -1)), armL=dict(w=(.42, .13, .797), f=(1, -.40, -.03), e=(-.3, .7, -.6)))),
    m=('uniform', 1.11, .24, dict(hipx=-.08, pel=-9, sp=(7, 0), ch=(9, -4), nk=(-4, -12), hd=(-4, -24), legL=(.17, .02), legR=(.15, .10), armR=dict(w=(.40, -.16, .800), f=(.85, .45, -.04), e=(-.2, -.9, -.4)), armL=dict(w=(.38, .13, .800), f=(.80, -.60, -.02), e=(-.2, .9, -.4)))),
    r=('suit', 1.04, .24, dict(hipx=-.07, sp=(11, 0), ch=(12, 4), nk=(-4, 12), hd=(-2, 24), legL=(.12, -.10), legR=(.14, .03), armR=dict(w=(.36, -.18, .797), f=(1, .35, -.03), e=(-.2, -.9, -.4)), armL=dict(w=(.38, .10, .797), f=(.8, -.6, -.03), e=(-.3, .7, -.6)))),
    k=('uniform', 1.09, .24, dict(hipx=-.09, pel=-10, sp=(4, 0), ch=(7, 4), nk=(-3, 12), hd=(-5, 26), legL=(.16, .06), legR=(.19, .0), armR=dict(w=(.27, -.18, .700), f=(1, .15, -.20), e=(-.5, -.6, -.6)), armL=dict(w=(.37, .15, .800), f=(1, -.45, -.03), e=(-.3, .7, -.6)))))
kind, size, tb, p = MEN[WHO]; os.makedirs('/home/user/ep12/fig', exist_ok=True); L = figure(kind, p, size, tb, '/home/user/ep12/fig/%s_sim4.pkl' % WHO); pickle.dump([(n, m, np.asarray(V, np.float32), [list(map(int, q)) for q in F]) for n, m, V, F in L], open('/home/user/ep12/fig/%s.pkl' % WHO, 'wb'))
for o in list(S.objects): bpy.data.objects.remove(o)
COL = dict(leather=(.10, .10, .10), sole=(.05, .05, .05), skin=(.50, .50, .50), cloth=(.30, .30, .30), shirt=(.62, .62, .62), dark=(.14, .14, .14), metal=(.45, .45, .45))
for n, m, V, F in L:
    o = _mesh(n, V, F); mt = bpy.data.materials.get(m) or bpy.data.materials.new(m); mt.diffuse_color = (*COL[m], 1); o.data.materials.append(mt)
    if n in ('jacket', 'skin'): o.modifiers.new('s', 'SUBSURF').levels = 1
S.render.engine = 'BLENDER_WORKBENCH'; S.display.shading.light = 'STUDIO'; S.display.shading.color_type = 'MATERIAL'; S.display.shading.show_cavity = True; S.display.shading.show_shadows = True; S.render.resolution_x = 640; S.render.resolution_y = 860
for i, (l, r, z) in enumerate((((5, 0, 1.0), (pi / 2, 0, pi / 2), 1.5), ((3.5, -3.5, 2.2), (radians(76), 0, radians(45)), 1.5), ((3, 4, 1.9), (radians(80), 0, radians(143.1)), 1.5))):
    c = bpy.data.cameras.new('c'); c.type = 'ORTHO'; c.ortho_scale = z; k = bpy.data.objects.new('c', c); d = Vector((.14, 0, .70)); k.rotation_euler = r; k.location = d + Matrix(k.rotation_euler.to_matrix()) @ Vector((0, 0, 5)); S.collection.objects.link(k); S.camera = k; S.render.filepath = '/home/user/ep12/fig/%s_%d.png' % (WHO, i); bpy.ops.render.render(write_still=True)
