"""blender -b -P shot.py -- out.png view width height samples   (views: ref wide seat mic plan gear reels)"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
argv = sys.argv[sys.argv.index('--') + 1:]; OUT, VIEW, RW, RH, SPP = argv[0], argv[1], int(argv[2]), int(argv[3]), int(argv[4])
PEOPLE = VIEW.startswith('men')
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'build.py')).read())
if PEOPLE:
    import pickle                                       # grey stand-ins, made by fig_make.py
    def clay(n, c=(.255, .235, .215), marks=.6):          # one clay for everything they are made of: skin, cloth, buttons, boots (user, 25/12)
        m = bpy.data.materials.new(n); m.use_nodes = True; N, K = m.node_tree.nodes, m.node_tree.links; b = N['Principled BSDF']; b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = .74; b.inputs['Specular IOR Level'].default_value = .32; tc = N.new('ShaderNodeTexCoord'); last = None
        for sc, di, det, ro in ((38, .0032 * marks, 2, .4), (130, .0009 * marks, 3, .6), (900, .00012, 2, .5)):      # thumb, tool, grain
            q = N.new('ShaderNodeTexNoise'); q.inputs['Scale'].default_value = sc; q.inputs['Detail'].default_value = det; q.inputs['Roughness'].default_value = ro; q.inputs['Distortion'].default_value = .8; K.new(tc.outputs['Object'], q.inputs['Vector']); B = N.new('ShaderNodeBump'); B.inputs['Distance'].default_value = di; B.inputs['Strength'].default_value = 1; K.new(q.outputs[0], B.inputs['Height'])
            if last: K.new(last.outputs[0], B.inputs['Normal'])
            last = B
        at = N.new('ShaderNodeAttribute'); at.attribute_name = 'tone'; mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs[6].default_value = (*c, 1); mx.inputs[7].default_value = (*[q * .30 for q in c], 1); K.new(at.outputs['Fac'], mx.inputs[0]); K.new(mx.outputs[2], b.inputs['Base Color'])      # hair and moustache: a darker clay
        K.new(last.outputs[0], b.inputs['Normal']); return m
    M['clay'] = clay('clay'); CUR = 'men'
    who = VIEW.split('_')[2] if VIEW.count('_') > 1 else 'hmrk'
    for w_ in who:
        x, y, r = SEATS['hmrk'.index(w_)]; r = radians(r); c, s_ = cos(r), sin(r)
        for n, m, V, F in pickle.load(open(os.environ.get('EP12', '/home/user/ep12') + '/fig/%s.pkl' % w_, 'rb')):
            me = bpy.data.meshes.new(n); me.from_pydata(np.stack([x + V[:, 0] * c - V[:, 1] * s_, y + V[:, 0] * s_ + V[:, 1] * c, V[:, 2] + .011], 1).tolist(), [], F); me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); o = obj('man_' + w_ + n, me, 'clay'); n == 'head' and me.attributes.new('tone', 'FLOAT', 'POINT').data.foreach_set('value', np.load('/home/user/ep12/fig/%s_tone.npy' % w_))
            if len(V) < 20000 and n in ('jacket', 'trousers', 'skin'): b = o.modifiers.new('s', 'SUBSURF'); b.levels = b.render_levels = 1
            if len(V) < 20000 and n in ('jacket', 'collar', 'scollar'): b = o.modifiers.new('t', 'SOLIDIFY'); b.thickness = .0022; b.offset = -1
    VIEW_ = VIEW; VIEW = 'wide' if VIEW.split('_')[1] not in ('mic', 'ref') else VIEW.split('_')[1]
R = S.render; R.engine = 'CYCLES'; C = S.cycles; C.device = 'CPU'; C.samples = SPP; C.use_adaptive_sampling = True; C.adaptive_threshold = .03; C.use_denoising = True; C.denoiser = 'OPENIMAGEDENOISE'
C.max_bounces = 7; C.diffuse_bounces = 4; C.glossy_bounces = 3; C.transmission_bounces = 5; C.sample_clamp_indirect = 6; C.caustics_reflective = C.caustics_refractive = False; C.use_light_tree = True
R.resolution_x, R.resolution_y, R.resolution_percentage = RW, RH, 100; R.image_settings.file_format = 'PNG'; R.filepath = OUT; R.use_persistent_data = True
S.view_settings.view_transform = 'AgX'; S.view_settings.look = 'AgX - Medium High Contrast'; S.view_settings.exposure = .85 if VIEW in ('ref', 'wide', 'seat', 'mic', 'plan') else .35
def light(kind, loc, rot, energy, color, size=1, sy=None, portal=False):
    l = bpy.data.lights.new('l', kind); l.energy = energy; l.color = color
    if kind == 'AREA': l.size = size; l.shape = 'RECTANGLE'; l.size_y = sy or size; l.cycles.is_portal = portal
    if kind == 'SUN': l.angle = radians(1.1)
    if kind in ('POINT', 'SPOT'): l.shadow_soft_size = size
    o = bpy.data.objects.new('l', l); S.collection.objects.link(o); o.location = loc; o.rotation_euler = rot; return o
def lamps(L, old=[]):                                    # extra lamps for one shot (shots.LOOK); the previous shot's go away
    while old: bpy.data.objects.remove(old.pop())
    for a, b, e, size, col in L: old.append(light('AREA', a, (Vector(b) - Vector(a)).to_track_quat('-Z', 'Y').to_euler(), e, col, size)); old[-1].visible_camera = old[-1].visible_glossy = False
def look(loc, at, mm, focus=None, f=2.8):
    c = bpy.data.cameras.new('c'); c.lens = mm; c.sensor_fit = 'VERTICAL' if RH > RW else 'HORIZONTAL'; c.sensor_width = 36; c.sensor_height = 36; c.clip_start = .01; o = bpy.data.objects.new('c', c); S.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(at) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); S.camera = o
    if focus: c.dof.use_dof = True; c.dof.focus_distance = (Vector(focus) - Vector(loc)).length; c.dof.aperture_fstop = f
    return o
w = bpy.data.worlds.new('w'); S.world = w; w.use_nodes = True; N, K = w.node_tree.nodes, w.node_tree.links; bg = N['Background']
co = N.new('ShaderNodeTexCoord'); sp = N.new('ShaderNodeSeparateXYZ'); ra = N.new('ShaderNodeValToRGB'); K.new(co.outputs['Generated'], sp.inputs[0]); K.new(sp.outputs[2], ra.inputs[0]); K.new(ra.outputs[0], bg.inputs[0])
e = ra.color_ramp.elements; e[0].position = 0; e[0].color = (.30, .33, .24, 1); e[1].position = .5; e[1].color = (.62, .74, .92, 1); q = e.new(.09); q.color = (.95, .93, .86, 1); bg.inputs[1].default_value = 19 * float(os.environ.get('SKY', .24))
if VIEW in ('ref', 'wide', 'seat', 'mic', 'plan') and os.path.exists(TEX + 'forest.hdr'):                  # what is seen through the glass: a scanned pine wood; the light stays ours
    ev = N.new('ShaderNodeTexEnvironment'); ev.image = bpy.data.images.load(TEX + 'forest.hdr'); em = N.new('ShaderNodeMapping'); em.inputs['Rotation'].default_value = (0, radians(-3), radians(float(os.environ.get('TURN', 0)))); K.new(co.outputs['Generated'], em.inputs['Vector']); K.new(em.outputs[0], ev.inputs['Vector']); b2 = N.new('ShaderNodeBackground'); b2.inputs[1].default_value = float(os.environ.get('WOOD', 2.2)); K.new(ev.outputs[0], b2.inputs[0]); lp = N.new('ShaderNodeLightPath'); ms = N.new('ShaderNodeMixShader'); K.new(lp.outputs['Is Camera Ray'], ms.inputs[0]); K.new(bg.outputs[0], ms.inputs[1]); K.new(b2.outputs[0], ms.inputs[2]); K.new(ms.outputs[0], N['World Output'].inputs[0])
room = VIEW in ('ref', 'wide', 'seat', 'mic', 'plan')
if room:
    sd = Vector((.42, -.80, -.42)).normalized(); light('SUN', (0, 5, 4), sd.to_track_quat('-Z', 'Y').to_euler(), 30 * float(os.environ.get('SUN', .8)), (1, .85, .64))
    for c in WIN:
        light('AREA', (c, W + .11, (WZ0 + WZ1) / 2), (radians(-90), 0, 0), 1, (1, 1, 1), WW, WZ1 - WZ0, True); light('AREA', (c, -.11, (WZ0 + WZ1) / 2), (radians(90), 0, 0), 1, (1, 1, 1), WW, WZ1 - WZ0, True)
    for y in (1.38, 2.10): light('SPOT', (.135, y, 1.77), (0, radians(-12), 0), 16 * float(os.environ.get('LAMP', 1.6)), (1, .55, .22), .015).data.spot_size = radians(120)
    light('POINT', (-2.4, .5, 1.9), (0, 0, 0), 30, (1, .72, .45), .08)
    if VIEW == 'plan':
        for o in list(S.objects):
            if o.name.startswith('ceiling'): o.hide_render = True
else:
    cur = CUR; CUR = 'gear'; r = move(recorder(), (0, 0, 0)); a = move(amplifier(), (-.62, .06, 0), radians(12)); m = move(microphone(), (.60, -.22, .034), radians(150)); m.rotation_euler = (0, radians(90), radians(38)); 
    M['back'] = mat('back', (.085, .055, .038), .9); box((-5, 1.75, -1), (5, 1.80, 4), 'back', 0); light('AREA', (-1.3, 1.1, 1.7), Vector((.7, .65, -1.0)).to_track_quat('-Z', 'Y').to_euler(), 16, (1, .62, .34), .7); light('AREA', (1.9, 1.0, 1.2), Vector((-.5, .8, -.4)).to_track_quat('-Z', 'Y').to_euler(), 7, (.55, .72, 1), .7)      # a plain wall far behind, so that the machine does not float in black
    box((-1.6, -.75, -.05), (1.6, .75, 0), 'table', .01, 3); bg.inputs[1].default_value = .035
    for c in ('room',): COL[c].hide_render = True
    COL['mic'].hide_render = True
    light('AREA', (-1.4, .9, 1.3), Vector((1.4, -.9, -1.15)).to_track_quat('-Z', 'Y').to_euler(), 60, (1, .82, .62), .5, .8); light('AREA', (1.5, .7, .8), Vector((-1.5, -.7, -.6)).to_track_quat('-Z', 'Y').to_euler(), 26, (.62, .78, 1), .3, .9); light('AREA', (0, -1.6, 1.5), Vector((0, 1.6, -1.3)).to_track_quat('-Z', 'Y').to_euler(), 7, (1, .90, .80), 1.2)
if VIEW == 'ref':                                      # the museum photographer's own viewpoint, solved from the photo
    o = look((4.028, .408, 2.41), (0, 0, 0), 18.51); f = Vector((-.7136, .4234, -.5581)); dn = Vector((.4912, -.2657, -.8296)); o.rotation_euler = Matrix((f.cross(-dn), -dn, -f)).transposed().to_euler()
if VIEW == 'wide': look((4.55, .55, 1.50), (1.2, 1.75, .98), 19)
if VIEW == 'seat': look((3.50, .78, 1.16), (1.6, 2.02, .84), 24, (TX, TY, .8), 5.6)
if VIEW == 'mic': look((3.72, 2.62, 1.34), (2.30, 2.02, 1.10), 34, (MX, MY, MZ + .28), 2)
if VIEW == 'plan': look((2.375, 1.43, 7.4), (2.375, 1.431, 0), 36 * 7.4 / 5.4 if RW > RH else 48)
if PEOPLE:
    v = VIEW_.split('_')[1]
    if v == 'face': look((TX + .16, 1.74, 1.27), (SEATS[0][0] + .14, 1.95, 1.14), 44, (SEATS[0][0] + .20, 1.93, 1.27), 5.6)
    if v == 'table': look((3.78, 1.74, 1.50), (1.70, 1.93, 1.00), 29, (1.35, 1.95, 1.15), 5.6)
    if v == 'mann': look((TX - .62, 1.52, 1.27), (TX - .02, 2.45, 1.15), 42, (TX, 2.45, 1.30), 5.6)
if VIEW == 'gear': look((.95, -1.35, .86), (-.02, -.02, .20), 40 if RW > RH else 46, (.05, -.1, .32), 5.6)
if VIEW == 'reels': look((-.42, -.52, .62), (.03, .0, .30), 40, (0, -.05, .32), 4)
if PEOPLE:
    if VIEW_.split('_')[1] == 'feet': look((3.18, 1.74, .56), (1.70, 1.93, .40), 17, (1.9, 1.93, .4), 8); S.view_settings.exposure = 1.1      # low, along the table: every shoe and boot
    if VIEW_.split('_')[1] == 'full': look((3.52, .34, 1.12), (1.98, 1.98, .60), 23, (1.75, 1.7, .9), 8)
    from bpy_extras.object_utils import world_to_camera_view as wc; import json; bpy.context.view_layer.update(); A = {}
    for w_ in who:                                    # where the heads are in the picture, for the name tags
        x, y, r = SEATS['hmrk'.index(w_)]; r = radians(r); V = next(q[2] for q in pickle.load(open(os.environ.get('EP12', '/home/user/ep12') + '/fig/%s.pkl' % w_, 'rb')) if q[0] == 'head'); V = V[V[:, 2] > V[:, 2].max() - .24]; P2 = [wc(S, S.camera, Vector((x + q[0] * cos(r) - q[1] * sin(r), y + q[0] * sin(r) + q[1] * cos(r), q[2] + .011))) for q in V[::40]]; A[w_] = [min(q.x for q in P2), 1 - max(q.y for q in P2), max(q.x for q in P2), 1 - min(q.y for q in P2)]
    json.dump(A, open(OUT.replace('.png', '.json'), 'w'))
bpy.ops.render.render(write_still=True); print('DONE', VIEW)
