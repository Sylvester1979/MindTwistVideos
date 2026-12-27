"""QUICK=1 blender -b -P heads.py -- out.png [who]   : the four heads, front and three-quarter, for checking faces fast."""
import sys, os; D = os.path.dirname(os.path.abspath(__file__)); argv = sys.argv[sys.argv.index('--') + 1:]; PEOPLE = False; GRAINS, FLIP = 230000, 1; VIEW = 'plan'
exec(open(os.path.join(D, 'build.py')).read())
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
exec(open(os.path.join(D, 'men.py')).read()); WHO = argv[1] if len(argv) > 1 else 'hmrk'
for i, w in enumerate(WHO):
    for j, r in enumerate((0., .75)): seatman(w, .60 * i, -3.0 * j, -pi / 2 + r, seed='hmrk'.index(w) + 1) if False else seatman(w, .52 * i + .0, 0 if j == 0 else 6., -pi / 2 + r, seed='hmrk'.index(w) + 1)
R = S.render; R.engine = 'CYCLES'; C = S.cycles; C.samples = 24; C.use_denoising = True; C.denoiser = 'OPENIMAGEDENOISE'; C.max_bounces = 3; S.view_settings.view_transform = 'AgX'; S.view_settings.look = 'AgX - Medium High Contrast'
wd = bpy.data.worlds.new('w'); S.world = wd; wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[0].default_value = (.5, .6, .8, 1); wd.node_tree.nodes['Background'].inputs[1].default_value = .12
R.resolution_x, R.resolution_y = 270 * len(WHO), 330; R.image_settings.file_format = 'PNG'; R.use_persistent_data = True; n = len(WHO)
for j, y0 in enumerate((0., 6.)):
    l = bpy.data.lights.new('l', 'AREA'); l.energy = 60; l.size = .5; l.color = (1, .85, .7); o = bpy.data.objects.new('l', l); S.collection.objects.link(o); o.location = (.26 * (n - 1) - 1.6, y0 - 1.6, 2.3); o.rotation_euler = (Vector((.26 * (n - 1), y0, 1.25)) - o.location).to_track_quat('-Z', 'Y').to_euler()
    c = bpy.data.cameras.new('c'); c.type = 'ORTHO'; c.ortho_scale = .52 * n; c.sensor_fit = 'HORIZONTAL'; o = bpy.data.objects.new('c', c); S.collection.objects.link(o); o.location = (.26 * (n - 1), y0 - 3, 1.29); o.rotation_euler = (pi / 2, 0, 0); S.camera = o; R.filepath = argv[0].replace('.png', '_%d.png' % j); bpy.ops.render.render(write_still=True)
