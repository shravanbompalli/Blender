# Lens & camera display cabinet on the left wall (between the shutter and the desk).
# Run inside garage.py's namespace: exec(open('lenscab.py').read()). Uses box, cyl, pbr, flat, new_mat, link, img, group, adopt, sc, X0, A.
# Local frame of the cabinet: x across (-W/2..W/2), front faces -y, back against the wall at y=0, z up from the floor.
import bmesh

CW, CD, CH = 1.2, 0.38, 2.0            # width, depth, height (sized to its contents: a full, curated display, not a half-empty one)
CY = 2.6                               # cabinet centre along the left wall (world y)
SHELF = (0.62, 1.04, 1.36, 1.67, 1.975) # top of the display floor, three shelves, the cabinet ceiling (inner)
CAB_IN = os.path.join(A, 'models', 'cabinet_in')

# ---------------------------------------------------------------- materials
M_WAL = pbr('walnut', 'white_oak_veneer', 0.9, tint=(0.36, 0.21, 0.12), rough=(0.28, 0.5), bump=0.6, coat=0.25)
M_FELT = pbr('felt', 'rough_linen', 0.1, tint=(0.05, 0.048, 0.05), rough=(0.85, 1.0), bump=1.4)
M_BRASS = flat('brass', (0.78, 0.58, 0.3), 0.26, 1.0)
M_CHROME = flat('chrome', (0.92, 0.92, 0.92), 0.1, 1.0)
M_SATIN = flat('satin_chrome', (0.8, 0.8, 0.8), 0.24, 1.0)
M_LBLK = flat('lens_black', (0.018, 0.018, 0.02), 0.42, 0.3)
M_RUB = flat('rubber', (0.014, 0.014, 0.014), 0.78)
M_LGRY = flat('lens_grey', (0.7, 0.7, 0.68), 0.42)
M_CAMB = flat('cam_body', (0.03, 0.03, 0.032), 0.38, 0.2)
M_CINE = flat('cine_body', (0.06, 0.06, 0.065), 0.36, 0.6)
M_RED = flat('rec_red', (0.6, 0.02, 0.02), 0.3, emit=(1, 0.05, 0.03), estr=2.0)
M_LEATH = pbr('leatherette', 'fabric_leather_02', 0.06, tint=(0.07, 0.07, 0.07), rough=(0.45, 0.75), bump=1.6)
M_SCREEN = flat('cam_screen', (0.004, 0.004, 0.005), 0.05)
M_LED = flat('led_strip', (1, 1, 1), 0.3, emit=(1.0, 0.78, 0.55), estr=6.0)

def lens_glass():
    m, nt, b = new_mat('lens_glass')
    b.inputs['Base Color'].default_value = (1, 1, 1, 1); b.inputs['Roughness'].default_value = 0.0
    b.inputs['Transmission Weight'].default_value = 1.0; b.inputs['IOR'].default_value = 1.52
    try:   # multi-coating: thin film gives the purple / green glint of real lens glass
        b.inputs['Thin Film Thickness'].default_value = 380.0; b.inputs['Thin Film IOR'].default_value = 1.38
    except KeyError: pass
    return m
M_LGLASS = lens_glass()

def engraved(name, base, rough=0.4, metal=0.0, n=60, arc=(0.58, 0.92), zmin=0.0):
    """Ring finish with painted scale ticks on the part of the ring that faces you (object coords: ring axis = z)."""
    m, nt, b = new_mat(name); N = nt.nodes
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    tc = N.new('ShaderNodeTexCoord'); gr = N.new('ShaderNodeTexGradient'); gr.gradient_type = 'RADIAL'
    link(nt, tc.outputs['Object'], gr.inputs['Vector'])
    def mth(op, a, v):
        o = N.new('ShaderNodeMath'); o.operation = op; link(nt, a, o.inputs[0]); o.inputs[1].default_value = v; return o.outputs[0]
    t1 = mth('LESS_THAN', mth('FRACT', mth('MULTIPLY', gr.outputs['Fac'], n), 0), 0.07)         # short ticks
    t2 = mth('LESS_THAN', mth('FRACT', mth('MULTIPLY', gr.outputs['Fac'], n / 5), 0), 0.016)    # long ticks every fifth
    sep = N.new('ShaderNodeSeparateXYZ'); link(nt, tc.outputs['Object'], sep.inputs[0])
    up = mth('GREATER_THAN', sep.outputs['Z'], zmin)
    a0 = mth('GREATER_THAN', gr.outputs['Fac'], arc[0]); a1 = mth('LESS_THAN', gr.outputs['Fac'], arc[1])
    mx_ = N.new('ShaderNodeMath'); mx_.operation = 'MAXIMUM'; link(nt, mth('MULTIPLY', t1, 1.0), mx_.inputs[0]); link(nt, t2, mx_.inputs[1])
    mask = mth('MULTIPLY', mth('MULTIPLY', mth('MULTIPLY', mx_.outputs[0], 1.0), 1.0), 1.0)
    mm = N.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'; link(nt, mask, mm.inputs[0]); link(nt, up, mm.inputs[1])
    mm2 = N.new('ShaderNodeMath'); mm2.operation = 'MULTIPLY'; link(nt, mm.outputs[0], mm2.inputs[0]); link(nt, a0, mm2.inputs[1])
    mm3 = N.new('ShaderNodeMath'); mm3.operation = 'MULTIPLY'; link(nt, mm2.outputs[0], mm3.inputs[0]); link(nt, a1, mm3.inputs[1])
    mc = N.new('ShaderNodeMix'); mc.data_type = 'RGBA'; link(nt, mm3.outputs[0], mc.inputs[0])
    mc.inputs[6].default_value = (*base, 1)
    mc.inputs[7].default_value = (0.85, 0.83, 0.78, 1) if sum(base) < 1.2 else (0.02, 0.02, 0.02, 1)   # white paint on black, black fill on chrome
    link(nt, mc.outputs[2], b.inputs['Base Color'])
    return m
M_ENG_BLK = engraved('eng_black', (0.02, 0.02, 0.022), 0.45, 0.2, zmin=0.0)
M_ENG_CHR = engraved('eng_chrome', (0.85, 0.85, 0.85), 0.16, 1.0, zmin=0.0)
M_ENG_CINE = engraved('eng_cine', (0.02, 0.02, 0.022), 0.5, 0.2, n=40, arc=(0.55, 0.95), zmin=-1.0)

# ---------------------------------------------------------------- small mesh helpers (all in the current local frame)
def ring(name, r, h, z0, mat, verts=64, smooth=True):
    o = cyl(name, (0, 0, z0 + h / 2), r, h, mat, verts=verts)
    if not smooth: bpy.ops.object.shade_flat()
    return o
def ridged(name, r, h, z0, n, depth, mat):
    """Knurled grip / ribbed rubber / gear teeth: every other vertex pulled in."""
    o = cyl(name, (0, 0, z0 + h / 2), r, h, mat, verts=2 * n)
    for v in o.data.vertices:
        a = math.atan2(v.co.y, v.co.x); k = int(round(a / (math.pi / n)))
        if k % 2: s = (r - depth) / r; v.co.x *= s; v.co.y *= s
    bpy.ops.object.shade_flat(); return o
def front_glass(ri, z_top, parent_objs):
    """Recessed front: black inner tube, two coated glass elements, black iris behind."""
    parent_objs.append(ring('lens_inner', ri, .03, z_top - .03, M_RUB, verts=48))
    for (rr, dz, sq) in ((ri * .96, .004, .16), (ri * .62, .016, .25)):      # elements sit recessed below the front ring
        bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=rr, location=(0, 0, z_top - dz - rr * sq))
        g = bpy.context.object; g.scale = (1, 1, sq); g.name = 'lens_element'; g.data.materials.append(M_LGLASS)
        bpy.ops.object.shade_smooth(); parent_objs.append(g)
    parent_objs.append(ring('lens_iris', ri * .99, .002, z_top - .028, M_RUB, verts=7, smooth=False))   # 7-blade aperture outline

def proc_lens(spec, loc, rot=(0, 0, 0), parent=None):
    """spec: list of (kind, r, h, material[, extra]) stacked from the mount upward. kinds: ring, ridge, gear."""
    g = bpy.data.objects.new('lens', None); sc.collection.objects.link(g)
    g.location = loc; g.rotation_euler = tuple(math.radians(v) for v in rot)
    objs = []; z = 0.0; rmax = 0
    for s in spec:
        kind, r, h, mat = s[:4]
        if kind == 'ring': objs.append(ring('lens_ring', r, h, z, mat))
        elif kind == 'ridge': objs.append(ridged('lens_grip', r, h, z, s[4] if len(s) > 4 else 60, .0012, mat))
        elif kind == 'gear': objs.append(ridged('lens_gear', r, h, z, s[4] if len(s) > 4 else 90, .0018, mat))
        z += h; rmax = r
    front_glass(spec[-1][1] * .82, z, objs)
    adopt(g, objs)
    if parent: g.parent = parent
    return g, z

# lens recipes: (kind, radius, height, material[, teeth]) from mount to front
VINT_50 = [('ring', .022, .004, M_CHROME), ('ring', .025, .010, M_ENG_CHR), ('ridge', .026, .009, M_SATIN, 72), ('ring', .0255, .012, M_ENG_CHR), ('ring', .024, .006, M_CHROME)]
VINT_35 = [('ring', .022, .004, M_CHROME), ('ring', .024, .008, M_ENG_CHR), ('ridge', .025, .007, M_SATIN, 64), ('ring', .0235, .009, M_CHROME)]
VINT_90 = [('ring', .022, .004, M_CHROME), ('ring', .026, .012, M_ENG_CHR), ('ridge', .027, .01, M_SATIN, 72), ('ring', .026, .03, M_ENG_CHR), ('ring', .0275, .022, M_LBLK)]
ZEBRA = [('ring', .023, .004, M_CHROME), ('ring', .028, .008, M_LBLK), ('ring', .028, .006, M_ENG_CHR), ('ridge', .029, .008, M_LBLK, 60),
         ('ring', .028, .005, M_SATIN), ('ring', .028, .008, M_ENG_BLK), ('ring', .0285, .005, M_SATIN), ('ring', .027, .008, M_LBLK)]
PANCAKE = [('ring', .023, .003, M_SATIN), ('ring', .028, .007, M_ENG_BLK), ('ridge', .028, .006, M_LBLK, 80), ('ring', .0265, .004, M_LBLK)]
CINE = [('ring', .03, .008, M_SATIN), ('ring', .038, .012, M_ENG_CINE), ('gear', .041, .008, M_LBLK, 96), ('ring', .039, .02, M_ENG_CINE),
        ('gear', .043, .008, M_LBLK, 100), ('ring', .042, .016, M_LBLK), ('ring', .0475, .02, M_LBLK)]
TELE = [('ring', .028, .006, M_SATIN), ('ring', .036, .04, M_LGRY), ('ring', .041, .02, M_LGRY), ('ridge', .043, .045, M_RUB, 90),
        ('ring', .042, .012, M_ENG_BLK), ('ring', .043, .05, M_LGRY), ('ring', .046, .03, M_LGRY), ('ring', .0465, .004, M_RUB)]
KIT = [('ring', .028, .005, M_SATIN), ('ring', .031, .012, M_LBLK), ('ridge', .032, .022, M_RUB, 90), ('ring', .031, .01, M_ENG_BLK), ('ring', .0305, .008, M_LBLK)]
CINE_ON_CAM = [('ring', .028, .008, M_SATIN), ('ring', .034, .012, M_ENG_CINE), ('gear', .037, .008, M_LBLK, 90), ('ring', .036, .018, M_ENG_CINE),
               ('gear', .039, .008, M_LBLK, 96), ('ring', .042, .018, M_LBLK)]

# ---------------------------------------------------------------- user models: load once, place as instances
def lib(name, path):
    before = set(bpy.data.objects)
    ext = path.rsplit('.', 1)[-1].lower()
    if ext == 'usdz': bpy.ops.wm.usd_import(filepath=path)
    elif ext == 'fbx': bpy.ops.import_scene.fbx(filepath=path)
    elif ext == 'blend':
        with bpy.data.libraries.load(path, link=False) as (src, dst): dst.objects = src.objects
        for o in dst.objects:
            if o: sc.collection.objects.link(o)
    new = [o for o in bpy.data.objects if o not in before]
    coll = bpy.data.collections.new('LIB_' + name); sc.collection.children.link(coll)
    for o in new:
        for c in list(o.users_collection): c.objects.unlink(o)
        coll.objects.link(o)
    bpy.context.view_layer.layer_collection.children[coll.name].exclude = True
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in new if o.type == 'MESH' and not o.hide_render for c in o.bound_box]
    mn = Vector([min(p[i] for p in pts) for i in range(3)]); mx = Vector([max(p[i] for p in pts) for i in range(3)])
    return coll, new, mn, mx
def inst(coll, offset, loc, rot=(0, 0, 0), scale=1.0, parent=None):
    e = bpy.data.objects.new('inst_' + coll.name, None); sc.collection.objects.link(e)
    e.instance_type = 'COLLECTION'; e.instance_collection = coll; coll.instance_offset = offset
    e.location = loc; e.rotation_euler = tuple(math.radians(v) for v in rot)
    e.scale = scale if isinstance(scale, tuple) else (scale,) * 3
    if parent: e.parent = parent
    return e

# lens A (usdz): its UVs send part of the barrel into the black, empty part of the texture -> never darker than the barrel itself
LA, LA_objs, LA_mn, LA_mx = lib('lensA', os.path.join(CAB_IN, 'camera_lens.usdz'))
for o in LA_objs:
    for sl in getattr(o, 'material_slots', []):
        m = sl.material
        if not m or not m.node_tree or m.get('fixed'): continue
        b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        lk = b.inputs['Base Color'].links
        if lk:
            src = lk[0].from_socket; lt = m.node_tree.nodes.new('ShaderNodeMix'); lt.data_type = 'RGBA'; lt.blend_type = 'LIGHTEN'
            lt.inputs[0].default_value = 1.0; link(m.node_tree, src, lt.inputs[6]); lt.inputs[7].default_value = (0.035, 0.035, 0.037, 1)
            link(m.node_tree, lt.outputs[2], b.inputs['Base Color'])
        m['fixed'] = True
LA_rear = Vector((LA_mx.x, (LA_mn.y + LA_mx.y) / 2, (LA_mn.z + LA_mx.z) / 2)); LA_d = LA_mx.y - LA_mn.y

# lens B (.blend): relink its baked textures, drop the photo of a lens front, add real glass instead
LB, LB_objs, LB_mn, LB_mx = lib('lensB', os.path.join(CAB_IN, 'lenszip', 'source', 'lence.blend'))
LBT = os.path.join(CAB_IN, 'lenszip', 'textures')
# lib() measured lens B before its object transforms were applied (one part is rotated and scaled): measure again properly
_lc_ = bpy.context.view_layer.layer_collection.children[LB.name]; _lc_.exclude = False; bpy.context.view_layer.update()
_pts = [o.matrix_world @ Vector(c) for o in LB_objs if o.type == 'MESH' and not o.name.startswith('rt') for c in o.bound_box]
LB_mn = Vector([min(p[i] for p in _pts) for i in range(3)]); LB_mx = Vector([max(p[i] for p in _pts) for i in range(3)])
_lc_.exclude = True; bpy.context.view_layer.update()
for o in list(LB_objs):
    if o.name.startswith('rt'):
        LB.objects.unlink(o); continue
    for sl in o.material_slots:
        m = sl.material; N = m.node_tree.nodes; b = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
        pre = o.name[:2]
        for n in N:
            if n.type != 'TEX_IMAGE' or not n.image: continue
            if 'diffuse' in n.image.name:
                n.image = img(os.path.join(LBT, pre + '_Bake1_pbr_diffuse.png')); link(m.node_tree, n.outputs['Color'], b.inputs['Base Color'])
            elif 'roughness' in n.image.name:
                n.image = img(os.path.join(LBT, pre + '_Bake1_pbr_roughness@channels=G.png'), True); link(m.node_tree, n.outputs['Color'], b.inputs['Roughness'])
            else:
                for l in list(n.outputs[0].links): m.node_tree.links.remove(l)
LB_rear = Vector((LB_mx.x, (LB_mn.y + LB_mx.y) / 2, (LB_mn.z + LB_mx.z) / 2)); LB_d = LB_mx.y - LB_mn.y
# glass for lens B, built in its own model space (front at min x, axis along x)
_b4 = set(bpy.data.objects); _tmp = []
front_glass(.039 * .86, 0.0, _tmp)                     # built in metres for a 78 mm lens, then scaled into lens B's units
_k = LB_d / .078; _R = Matrix.Rotation(math.radians(-90), 3, 'Y')   # local +z (front) -> -x
for o in _tmp:
    o.rotation_euler = (0, math.radians(-90), 0)
    o.location = Vector((LB_mn.x + .03 * LB_d, LB_rear.y, LB_rear.z)) + _R @ (Vector(o.location) * _k)
    o.scale = Vector(o.scale) * _k
    for c in list(o.users_collection): c.objects.unlink(o)
    LB.objects.link(o)

CAMS_IN = {}
for key, f in (('speed', 'speed_graphic.usdz'), ('k8mm', 'old_8mm_camera.usdz'), ('anafi', os.path.join('anafi', 'source', 'qtr.fbx'))):
    CAMS_IN[key] = lib(key, os.path.join(CAB_IN, f))
# drone: link its textures, hide the lens-flare sprite
_, AN_objs, _, _ = CAMS_IN['anafi']
ANT = os.path.join(CAB_IN, 'anafi', 'textures')
for o in AN_objs:
    if 'flare' in o.name: o.hide_render = True; continue
    for sl in getattr(o, 'material_slots', []):
        m = sl.material
        if not m or m.name != 'qtr' or m.get('fixed'): continue
        N = m.node_tree.nodes; b = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
        for n in [n for n in N if n.type == 'TEX_IMAGE']: N.remove(n)
        tc = N.new('ShaderNodeTexCoord')
        def tx(f, data):
            t = N.new('ShaderNodeTexImage'); t.image = img(os.path.join(ANT, f), data); link(m.node_tree, tc.outputs['UV'], t.inputs['Vector']); return t
        link(m.node_tree, tx('qtr_t.png', False).outputs['Color'], b.inputs['Base Color'])
        link(m.node_tree, tx('qtr_r.png', True).outputs['Color'], b.inputs['Roughness'])
        nm = N.new('ShaderNodeNormalMap'); link(m.node_tree, tx('qtr_nm.png', True).outputs['Color'], nm.inputs['Color']); link(m.node_tree, nm.outputs['Normal'], b.inputs['Normal'])
        b.inputs['Metallic'].default_value = 0.0; m['fixed'] = True
def base_of(key):
    _, objs, mn, mx = CAMS_IN[key]
    return Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z)), mx - mn

# ---------------------------------------------------------------- the cabinet
CAB = group((X0, CY, 0), 90)     # local -y (front) -> world +x
P = []
P.append(box('cab_plinth', (-CW / 2 + .03, -CD + .05, 0), (CW / 2 - .03, -.02, .08), M_STEEL))
P.append(box('cab_side_l', (-CW / 2, -CD, .08), (-CW / 2 + .025, 0, CH), M_WAL, bevel=.002))
P.append(box('cab_side_r', (CW / 2 - .025, -CD, .08), (CW / 2, 0, CH), M_WAL, bevel=.002))
P.append(box('cab_top', (-CW / 2, -CD, CH - .025), (CW / 2, 0, CH), M_WAL, bevel=.002))
P.append(box('cab_bottom', (-CW / 2 + .025, -CD, .08), (CW / 2 - .025, -.02, .105), M_WAL))
P.append(box('cab_back', (-CW / 2 + .025, -.02, .105), (CW / 2 - .025, 0, CH - .025), M_FELT, bevel=0))
# drawers (storage for caps, filters, cards) with brass bar pulls
for (xa, xb) in ((-CW / 2 + .025, -.002), (.002, CW / 2 - .025)):
    P.append(box('drawer', (xa + .002, -CD, .108), (xb - .002, -CD + .02, SHELF[0] - .024), M_WAL, bevel=.002))
    xm = (xa + xb) / 2
    P.append(box('pull', (xm - .08, -CD - .022, .41), (xm + .08, -CD - .012, .422), M_BRASS, bevel=.002))
    for xx in (xm - .075, xm + .075): P.append(box('pull_post', (xx - .004, -CD - .016, .412), (xx + .004, -CD, .42), M_BRASS))
# display floor and three walnut shelves, felt tops, brass front edge, warm LED + a real light under each
for i, z in enumerate(SHELF[:-1]):
    t = .022
    P.append(box('shelf', (-CW / 2 + .025, -CD + .015, z - t), (CW / 2 - .025, -.02, z - .003), M_WAL, bevel=.0015))
    P.append(box('shelf_felt', (-CW / 2 + .025, -CD + .02, z - .003), (CW / 2 - .025, -.02, z), M_FELT, bevel=0))
    P.append(box('shelf_brass', (-CW / 2 + .025, -CD + .013, z - .006), (CW / 2 - .025, -CD + .015, z), M_BRASS, bevel=0))
for i, z in enumerate(SHELF[1:]):
    zt = z - (.022 if i < 3 else .0)
    P.append(box('led', (-CW / 2 + .04, -CD + .03, zt - .004), (CW / 2 - .04, -CD + .038, zt - .001), M_LED, bevel=0))
    L = bpy.data.lights.new('cab_led', 'AREA'); L.shape = 'RECTANGLE'; L.size = CW - .1; L.size_y = .02
    L.energy = 5.0; L.color = (1.0, 0.8, 0.6)
    lo = bpy.data.objects.new('cab_led', L); sc.collection.objects.link(lo); lo.location = (0, -CD + .06, zt - .008); lo.parent = CAB
    lo.visible_camera = False
# glass doors over the display part: left one shut, right one a little open (nothing in a lived-in room is perfectly square)
def door(xa, xb, hinge_x, ang):
    d = bpy.data.objects.new('door', None); sc.collection.objects.link(d); d.parent = CAB
    d.location = (hinge_x, -CD - .002, 0); d.rotation_euler = (0, 0, math.radians(ang))
    z0, z1 = SHELF[0] - .02, CH - .03; f = .018; objs = []
    xa_, xb_ = xa - hinge_x, xb - hinge_x
    objs.append(box('door_f', (xa_, -.012, z0), (xa_ + f, 0, z1), M_STEEL, bevel=.0015))
    objs.append(box('door_f', (xb_ - f, -.012, z0), (xb_, 0, z1), M_STEEL, bevel=.0015))
    objs.append(box('door_f', (xa_, -.012, z0), (xb_, 0, z0 + f), M_STEEL, bevel=.0015))
    objs.append(box('door_f', (xa_, -.012, z1 - f), (xb_, 0, z1), M_STEEL, bevel=.0015))
    objs.append(box('door_glass', (xa_ + f, -.008, z0 + f), (xb_ - f, -.004, z1 - f), M_GLASS, bevel=0))
    xp = xa_ + .035 if hinge_x > xa else xb_ - .035      # pull on the side away from the hinge
    objs.append(box('door_pull', (xp - .006, -.03, 1.1), (xp + .006, -.018, 1.5), M_BRASS, bevel=.003))
    for zz in (1.13, 1.47): objs.append(box('door_pull_post', (xp - .004, -.02, zz), (xp + .004, -.012, zz + .008), M_BRASS))
    adopt(d, objs)
door(-CW / 2 + .004, -.002, -CW / 2 + .004, float(os.environ.get('LEFT_DOOR', '0')))   # LEFT_DOOR=-100 opens it (used for the lens close-up)
door(.002, CW / 2 - .004, CW / 2 - .004, 72)    # swung wide open, as if someone is browsing the collection
P.append(box('door_stop', (-.004, -CD - .004, SHELF[0] - .02), (.004, -CD + .006, CH - .03), M_STEEL))
# brass label plates and a small dial hygrometer (collectors keep lenses dry)
def plate(x, z): P.append(box('label', (x - .028, -CD + .011, z - .02), (x + .028, -CD + .013, z - .009), M_BRASS, bevel=0))
hy = cyl('hygro', (CW / 2 - .07, -.03, SHELF[3] + .18), .028, .012, M_BRASS, verts=48, rot=(math.pi / 2, 0, 0)); P.append(hy)
P.append(cyl('hygro_face', (CW / 2 - .07, -.037, SHELF[3] + .18), .024, .002, flat('dial', (0.85, 0.83, 0.78), 0.5), verts=48, rot=(math.pi / 2, 0, 0)))
P.append(box('hygro_needle', (CW / 2 - .071, -.0395, SHELF[3] + .18), (CW / 2 - .069, -.0385, SHELF[3] + .2), M_RUB, bevel=0))
adopt(CAB, P)

def cradle(x, y, z, w=.05):
    """Small walnut V-cradle for a lens lying on its side."""
    objs = [box('cradle', (x - w / 2, y - .025, z), (x + w / 2, y + .025, z + .012), M_WAL, bevel=.002)]
    for s in (-1, 1):
        o = box('cradle_v', (x - w / 2, y + s * .016 - .003, z + .004), (x + w / 2, y + s * .016 + .003, z + .034), M_WAL, bevel=.0015)
        o.rotation_euler = (math.radians(-35 * s), 0, 0); objs.append(o)   # the two cheeks lean outward: a V the barrel rests in
    adopt(CAB, objs); return objs

# ---------------------------------------------------------------- procedural cameras (generic, no makers' marks)
def mirrorless(loc, yaw):
    g = bpy.data.objects.new('mirrorless', None); sc.collection.objects.link(g); g.parent = CAB
    g.location = loc; g.rotation_euler = (0, 0, math.radians(yaw)); o = []
    o.append(box('ml_body', (-.064, -.021, .0), (.064, .022, .07), M_CAMB, bevel=.006))
    o.append(box('ml_skin', (-.06, -.0222, .008), (.03, -.02, .058), M_LEATH, bevel=.001))
    o.append(box('ml_grip', (.032, -.042, .004), (.066, -.018, .066), M_LEATH, bevel=.01))
    o.append(box('ml_evf', (-.02, -.012, .068), (.016, .026, .09), M_CAMB, bevel=.005))
    o.append(box('ml_shoe', (-.011, -.006, .09), (.007, .012, .093), M_SATIN, bevel=.0008))
    o.append(box('ml_screen', (-.052, .022, .012), (.034, .0236, .058), M_SCREEN, bevel=.001))
    o.append(cyl('ml_mount', (-.006, -.0225, .036), .029, .004, M_SATIN, verts=64, rot=(math.pi / 2, 0, 0)))
    for (x, r, h) in ((.046, .011, .008), (-.042, .012, .007)):
        d = ridged('ml_dial', r, h, .0, 48, .0006, M_CAMB); d.location = (x, .004, .07 + h / 2); o.append(d)
    o.append(cyl('ml_shutter', (.05, -.03, .068), .0052, .004, M_SATIN, verts=32))
    for s in (-1, 1): o.append(box('ml_lug', (s * .065 - .002, -.003, .058), (s * .065 + .002, .003, .064), M_SATIN))
    adopt(g, o)
    lg, _ = proc_lens(KIT, (-.006, -.0245, .036), rot=(90, 0, 0), parent=g)
    return g
def cinema(loc, yaw):
    g = bpy.data.objects.new('cinema', None); sc.collection.objects.link(g); g.parent = CAB
    g.location = loc; g.rotation_euler = (0, 0, math.radians(yaw)); o = []
    o.append(box('cine_body', (-.052, -.05, .0), (.052, .055, .104), M_CINE, bevel=.004))
    for i in range(9):
        zz = .014 + i * .009
        for s in (-1, 1): o.append(box('cine_fin', (s * .052 - .0, -.03, zz), (s * .052 + s * .005, .04, zz + .0035), M_CINE, bevel=0))
    for xx in (-.035, .035): o.append(box('cine_post', (xx - .006, -.02, .104), (xx + .006, -.008, .125), M_STEEL, bevel=.002))
    hb = cyl('cine_handle', (0, -.014, .127), .008, .09, M_RUB, verts=24, rot=(0, math.pi / 2, 0)); o.append(hb)
    o.append(cyl('cine_rec', (.053, .02, .07), .005, .004, M_RED, verts=24, rot=(0, math.pi / 2, 0)))
    o.append(box('cine_batt', (-.04, .055, .01), (.04, .085, .09), M_RUB, bevel=.004))
    o.append(box('cine_lcd', (-.053, -.03, .055), (-.0525, .02, .09), M_SCREEN, bevel=0))
    o.append(cyl('cine_mount', (0, -.054, .052), .036, .01, M_SATIN, verts=64, rot=(math.pi / 2, 0, 0)))
    adopt(g, o)
    proc_lens(CINE_ON_CAM, (0, -.058, .052), rot=(90, 0, 0), parent=g)
    return g

# ---------------------------------------------------------------- contents (front edge of shelves at y = -CD + .02)
YM = -CD / 2 - .02          # middle of the shelf depth
def spot(x, shelf_i, y=YM, power=1.6, size=40):
    """A tiny recessed pin spot in the shelf above, aimed straight down at one item (how good display cabinets light pieces)."""
    zt = SHELF[shelf_i + 1] - (.022 if shelf_i < 3 else 0) - .002
    P2 = [cyl('puck', (x, y, zt - .002), .011, .004, M_SATIN, verts=32), cyl('puck_lens', (x, y, zt - .0042), .007, .0006, M_LED, verts=24)]
    adopt(CAB, P2)
    L = bpy.data.lights.new('pin', 'SPOT'); L.energy = power * float(os.environ.get('SPOT_GAIN', '1')); L.spot_size = math.radians(size); L.spot_blend = .6
    L.shadow_soft_size = .006; L.color = (1.0, 0.84, 0.66)
    o = bpy.data.objects.new('pin', L); sc.collection.objects.link(o); o.parent = CAB; o.location = (x, y, zt - .006)
    o.visible_camera = False
# display floor: press camera, cinema camera, telephoto on its side
sp_b, sp_s = base_of('speed')
inst(CAMS_IN['speed'][0], sp_b, (-.36, YM + .02, SHELF[0]), rot=(0, 0, 200), parent=CAB); plate(-.36, SHELF[0]); spot(-.36, 0, power=2.4, size=55)
cinema((.02, YM, SHELF[0]), -20); plate(.02, SHELF[0]); spot(.02, 0)
tg, _ = proc_lens(TELE, (.24, YM - .02, SHELF[0] + .064), rot=(0, 90, -15), parent=CAB)
cradle(.3, YM - .036, SHELF[0]); cradle(.44, YM - .072, SHELF[0]); plate(.36, SHELF[0]); spot(.36, 0, y=YM - .05)
# shelf 1: 8 mm cine camera, mirrorless with kit lens, zoom (lens B) upright, cine prime upright
k8_b, k8_s = base_of('k8mm'); k8_k = 0.2 / k8_s.z
inst(CAMS_IN['k8mm'][0], k8_b, (-.43, YM, SHELF[1]), rot=(0, 0, 160), scale=k8_k, parent=CAB); plate(-.43, SHELF[1]); spot(-.43, 1)
mirrorless((-.17, YM - .01, SHELF[1]), -12); plate(-.17, SHELF[1]); spot(-.17, 1)
lbk = .078 / LB_d
inst(LB, LB_rear, (.1, YM, SHELF[1] + .013), rot=(0, 90, 30), scale=lbk, parent=CAB)   # stands on a rear cap, as collectors store them
c_ = cyl('rear_cap', (.1, YM, SHELF[1] + .0065), .031, .013, M_LBLK, verts=48); c_.parent = CAB; plate(.1, SHELF[1]); spot(.1, 1)
proc_lens(CINE, (.34, YM, SHELF[1]), rot=(0, 0, 25), parent=CAB); plate(.34, SHELF[1]); spot(.34, 1)
# shelf 2: two lens A (a 50 and a longer 85), a front cap left out, the drone
lak = .068 / LA_d
inst(LA, LA_rear, (-.46, YM, SHELF[2]), rot=(0, 90, 10), scale=lak, parent=CAB); spot(-.46, 2)
inst(LA, LA_rear, (-.3, YM + .01, SHELF[2]), rot=(0, 90, -40), scale=(lak * 1.45, lak * 1.08, lak * 1.08), parent=CAB); plate(-.38, SHELF[2]); spot(-.3, 2)
an_b, an_s = base_of('anafi')
inst(CAMS_IN['anafi'][0], an_b, (.22, YM, SHELF[2]), rot=(0, 0, -25), parent=CAB); plate(.22, SHELF[2]); spot(.22, 2, power=2.2, size=55)
cap = cyl('lens_cap', (-.15, YM - .07, SHELF[2] + .004), .03, .008, M_LBLK, verts=48); cap.parent = CAB     # a front cap left out
# top shelf: the vintage row
for (x, spec, yaw) in ((-.44, VINT_35, 20), (-.24, VINT_50, -10), (-.03, ZEBRA, 15), (.18, VINT_90, -25), (.38, PANCAKE, 5)):
    proc_lens(spec, (x, YM + (.015 if x > 0 else 0), SHELF[3]), rot=(0, 0, yaw), parent=CAB); plate(x, SHELF[3]); spot(x, 3, power=1.2)
for x in (-.34, .28):   # rear caps beside them
    c_ = cyl('rear_cap', (x, YM - .075, SHELF[3] + .006), .024, .012, M_LBLK, verts=48); c_.parent = CAB
print('LENS CABINET built: 10 lenses, 4 cameras, 1 drone')
if os.environ.get('LBDEBUG'):   # debug: where does lens B really sit?
    dg = bpy.context.evaluated_depsgraph_get()
    for inst_ in dg.object_instances:
        if inst_.is_instance and inst_.instance_object.name in [o.name for o in LB.objects] and inst_.object.type == 'MESH':
            M = inst_.matrix_world; ob = inst_.object
            zs = [(M @ v.co).z for v in ob.data.vertices]
            print('LBDEBUG', ob.name, 'z %.4f..%.4f' % (min(zs), max(zs)))
    print('LBDEBUG shelf top world z', (CAB.matrix_world @ Vector((0, 0, SHELF[1]))).z)
    sys.exit(0)
