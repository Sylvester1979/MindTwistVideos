"""body mesh, one subdivision level, quads -> body1.npz"""
import bpy, glob, numpy as np
bpy.ops.wm.open_mainfile(filepath=glob.glob('/home/user/ep12/hbm/**/*.blend', recursive=True)[0]); o = bpy.data.objects['GEO-body_male_realistic']
for m in o.modifiers: m.levels = 1
if o.name not in bpy.context.view_layer.objects: bpy.context.scene.collection.objects.link(o)
o.hide_viewport = False; me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); print('DUMP', len(me.vertices), {len(p.vertices) for p in me.polygons})
np.savez('/home/user/ep12/hbm/body1.npz', v=np.array([v.co for v in me.vertices], np.float32), f=np.array([list(p.vertices) for p in me.polygons if len(p.vertices) == 4], np.int32))
