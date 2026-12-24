"""blender -b -P shot.py -- out.png view width height samples   (views: ref wide seat mic plan gear reels)"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
argv = sys.argv[sys.argv.index('--') + 1:]; OUT, VIEW, RW, RH, SPP = argv[0], argv[1], int(argv[2]), int(argv[3]), int(argv[4])
PEOPLE = VIEW.startswith('men'); GRAINS, FLIP = 230000, 1
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'build.py')).read())
if PEOPLE:
    exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'men.py')).read())
    P = lambda i: (SEATS[i][0], SEATS[i][1], radians(SEATS[i][2]))
    talk = (((.25, -.31, .84), (.45, -.17, 1.005), (.55, .35, .60), (.25, .80, .10)), ((.24, .27, .802), (.47, .13, .797), (1, -.40, 0)))
    folded = (((.23, -.27, .802), (.42, -.10, .797), (.80, .62, 0)), ((.24, .27, .802), (.47, .10, .800), (.80, -.60, 0)))
    knees = (((.08, -.31, .80), (.30, -.17, .700), (1, .10, -.22)), ((.08, .31, .80), (.30, .17, .700), (1, -.10, -.22)))
    who = VIEW.split('_')[2] if VIEW.count('_') > 1 else 'hmrk'
    if 'h' in who: seatman('h', *P(0), lean=.20, hyaw=.20, hpitch=.02, hands=talk, seed=1)
    if 'm' in who: seatman('m', *P(1), lean=.02, hyaw=-.55, hpitch=.02, hands=folded, size=1.0, seed=2)
    if 'r' in who: seatman('r', *P(2), lean=.10, hyaw=.55, hpitch=.10, hands=folded, seed=3)
    if 'k' in who: seatman('k', *P(3), lean=.0, hyaw=.62, hpitch=.0, hands=knees, seed=4)
    VIEW_ = VIEW; VIEW = 'wide' if VIEW.split('_')[1] not in ('mic', 'ref') else VIEW.split('_')[1]
R = S.render; R.engine = 'CYCLES'; C = S.cycles; C.device = 'CPU'; C.samples = SPP; C.use_adaptive_sampling = True; C.adaptive_threshold = .03; C.use_denoising = True; C.denoiser = 'OPENIMAGEDENOISE'
C.max_bounces = 7; C.diffuse_bounces = 4; C.glossy_bounces = 3; C.transmission_bounces = 5; C.sample_clamp_indirect = 6; C.caustics_reflective = C.caustics_refractive = False; C.use_light_tree = True
R.resolution_x, R.resolution_y, R.resolution_percentage = RW, RH, 100; R.image_settings.file_format = 'PNG'; R.filepath = OUT; R.use_persistent_data = True
S.view_settings.view_transform = 'AgX'; S.view_settings.look = 'AgX - Medium High Contrast'; S.view_settings.exposure = 0
def light(kind, loc, rot, energy, color, size=1, sy=None, portal=False):
    l = bpy.data.lights.new('l', kind); l.energy = energy; l.color = color
    if kind == 'AREA': l.size = size; l.shape = 'RECTANGLE'; l.size_y = sy or size; l.cycles.is_portal = portal
    if kind == 'SUN': l.angle = radians(1.1)
    if kind in ('POINT', 'SPOT'): l.shadow_soft_size = size
    o = bpy.data.objects.new('l', l); S.collection.objects.link(o); o.location = loc; o.rotation_euler = rot; return o
def look(loc, at, mm, focus=None, f=2.8):
    c = bpy.data.cameras.new('c'); c.lens = mm; c.sensor_fit = 'VERTICAL' if RH > RW else 'HORIZONTAL'; c.sensor_width = 36; c.sensor_height = 36; c.clip_start = .01; o = bpy.data.objects.new('c', c); S.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(at) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); S.camera = o
    if focus: c.dof.use_dof = True; c.dof.focus_distance = (Vector(focus) - Vector(loc)).length; c.dof.aperture_fstop = f
    return o
w = bpy.data.worlds.new('w'); S.world = w; w.use_nodes = True; N, K = w.node_tree.nodes, w.node_tree.links; bg = N['Background']
co = N.new('ShaderNodeTexCoord'); sp = N.new('ShaderNodeSeparateXYZ'); ra = N.new('ShaderNodeValToRGB'); K.new(co.outputs['Generated'], sp.inputs[0]); K.new(sp.outputs[2], ra.inputs[0]); K.new(ra.outputs[0], bg.inputs[0])
e = ra.color_ramp.elements; e[0].position = 0; e[0].color = (.30, .33, .24, 1); e[1].position = .5; e[1].color = (.62, .74, .92, 1); q = e.new(.09); q.color = (.95, .93, .86, 1); bg.inputs[1].default_value = 19
room = VIEW in ('ref', 'wide', 'seat', 'mic', 'plan')
if room:
    sd = Vector((.42, -.80, -.42)).normalized(); light('SUN', (0, 5, 4), sd.to_track_quat('-Z', 'Y').to_euler(), 30, (1, .85, .64))
    for c in WIN:
        light('AREA', (c, W + .11, (WZ0 + WZ1) / 2), (radians(-90), 0, 0), 1, (1, 1, 1), WW, WZ1 - WZ0, True); light('AREA', (c, -.11, (WZ0 + WZ1) / 2), (radians(90), 0, 0), 1, (1, 1, 1), WW, WZ1 - WZ0, True)
    for y in (1.38, 2.10): light('SPOT', (.135, y, 1.77), (0, radians(-12), 0), 16, (1, .55, .22), .015).data.spot_size = radians(120)
    light('POINT', (-2.4, .5, 1.9), (0, 0, 0), 30, (1, .72, .45), .08)
    if VIEW == 'plan':
        for o in list(S.objects):
            if o.name.startswith('ceiling'): o.hide_render = True
else:
    cur = CUR; CUR = 'gear'; r = move(recorder(), (0, 0, 0)); a = move(amplifier(), (-.62, .06, 0), radians(12)); m = move(microphone(), (.60, -.22, .034), radians(150)); m.rotation_euler = (0, radians(90), radians(38)); 
    box((-1.6, -.75, -.05), (1.6, .75, 0), 'table', .01, 3); bg.inputs[1].default_value = .10
    for c in ('room',): COL[c].hide_render = True
    COL['mic'].hide_render = True
    light('AREA', (-1.4, .9, 1.3), Vector((1.4, -.9, -1.15)).to_track_quat('-Z', 'Y').to_euler(), 60, (1, .82, .62), .5, .8); light('AREA', (1.5, .7, .8), Vector((-1.5, -.7, -.6)).to_track_quat('-Z', 'Y').to_euler(), 26, (.62, .78, 1), .3, .9); light('AREA', (0, -1.6, 1.5), Vector((0, 1.6, -1.3)).to_track_quat('-Z', 'Y').to_euler(), 26, (1, .92, .84), 1.2)
if VIEW == 'ref':                                      # the museum photographer's own viewpoint, solved from the photo
    o = look((4.028, .408, 2.41), (0, 0, 0), 18.51); f = Vector((-.7136, .4234, -.5581)); dn = Vector((.4912, -.2657, -.8296)); o.rotation_euler = Matrix((f.cross(-dn), -dn, -f)).transposed().to_euler()
if VIEW == 'wide': look((4.55, .55, 1.50), (1.2, 1.75, .98), 19)
if VIEW == 'seat': look((3.50, .78, 1.16), (1.6, 2.02, .84), 24, (TX, TY, .8), 5.6)
if VIEW == 'mic': look((3.72, 2.62, 1.34), (2.30, 2.02, 1.10), 34, (MX, MY, MZ + .28), 2)
if VIEW == 'plan': look((2.375, 1.43, 7.4), (2.375, 1.431, 0), 36 * 7.4 / 5.4 if RW > RH else 48)
if PEOPLE:
    v = VIEW_.split('_')[1]
    if v == 'face': look((TX + .06, 1.72, 1.27), (SEATS[0][0] + .16, 1.95, 1.16), 46, (SEATS[0][0] + .26, 1.95, 1.27), 4)
    if v == 'table': look((3.42, 1.70, 1.42), (1.65, 1.95, 1.02), 30, (1.6, 1.95, 1.1), 5.6)
    if v == 'mann': look((TX - .55, 1.62, 1.28), (TX - .02, 2.45, 1.19), 44, (TX, 2.42, 1.30), 4)
if VIEW == 'gear': look((.95, -1.35, .86), (-.02, -.02, .20), 40 if RW > RH else 46, (.05, -.1, .32), 5.6)
if VIEW == 'reels': look((-.42, -.52, .62), (.03, .0, .30), 40, (0, -.05, .32), 4)
bpy.ops.render.render(write_still=True); print('DONE', VIEW)
