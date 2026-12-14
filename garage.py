"""Garage lounge: classic car bay + workshop wall + sitting area, in one room.
Run:  python garage.py [preview|final]   (needs the `bpy` package, Blender 5.x)
Everything is built from code so the room can be changed by editing numbers here.
"""
import bpy, math, random, sys, os
from mathutils import Vector, Euler, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
A = os.path.join(HERE, 'assets')
TEX = os.path.join(A, 'tex')
PH = os.path.join(A, 'models', 'ph')
LIGHTING = os.environ.get('LIGHTING', 'sunrise')    # sunrise | sunset
SHUT = float(os.environ.get('SHUT', '1'))           # shutter: 1 = fully open, 0 = closed
HAZE = os.environ.get('HAZE', '0') == '1'   # off by default: at 64 samples the volume left blotchy noise on the paint and dark surfaces
MODE = sys.argv[-1] if sys.argv[-1] in ('preview', 'final', 'blend', 'rays') else 'preview'
random.seed(11)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

# ---------------------------------------------------------------- room size
X0, X1 = -6.2, 4.0      # left wall, right (window) wall
Y0, Y1 = -4.0, 4.4      # front (behind camera), back (workshop) wall
H = 3.6                 # ceiling height
WIN_B = [(1.45, 2.15, 1.05, 1.85), (2.35, 3.05, 1.05, 1.85)]
DOOR = (-3.9, 0.7, 0.0, 2.9)      # the ONE roller shutter, left wall beside the car: y from, y to, z from, z to (fully open)
PLINTH = 0.25                      # bare concrete base under the plywood  # back wall windows: x0,x1,z0,z1

# ---------------------------------------------------------------- helpers
def link(nt, a, b):
    nt.links.new(a, b)

def new_mat(name):
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    return m, m.node_tree, m.node_tree.nodes['Principled BSDF']

_imgs = {}
def img(path, data=False):
    if path not in _imgs:
        i = bpy.data.images.load(path)
        if data: i.colorspace_settings.name = 'Non-Color'
        _imgs[path] = i
    return _imgs[path]

def pbr(name, folder, size, tint=None, rough=(0.0, 1.0), bump=1.0, coat=0.0, rand=True, box=True, world=False, grime=0.0):
    """Real photo-scanned texture set (diffuse, normal, roughness) at real-world size in metres."""
    m, nt, b = new_mat(name); N = nt.nodes
    tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1 / size,) * 3
    if rand:   # each panel / object gets its own patch of the texture: no visible repeats
        oi = N.new('ShaderNodeObjectInfo'); mul = N.new('ShaderNodeVectorMath'); mul.operation = 'MULTIPLY'
        mul.inputs[1].default_value = (37.1, 53.7, 11.3)
        link(nt, oi.outputs['Random'], mul.inputs[0])
        add = N.new('ShaderNodeVectorMath'); add.operation = 'ADD'
        link(nt, tc.outputs['Object'], add.inputs[0]); link(nt, mul.outputs[0], add.inputs[1])
        link(nt, add.outputs[0], mp.inputs['Vector'])
    else:
        if world:
            geo = N.new('ShaderNodeNewGeometry'); link(nt, geo.outputs['Position'], mp.inputs['Vector'])
        else:
            link(nt, tc.outputs['Object'], mp.inputs['Vector'])
    def tex(f, data):
        t = N.new('ShaderNodeTexImage'); t.image = img(os.path.join(TEX, folder, f + '.jpg'), data)
        if box: t.projection = 'BOX'; t.projection_blend = 0.2
        link(nt, mp.outputs['Vector'], t.inputs['Vector']); return t
    d = tex('diff', False)
    col = d.outputs['Color']
    if tint:
        mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'
        mx.inputs[0].default_value = 1.0
        link(nt, col, mx.inputs[6]); mx.inputs[7].default_value = (*tint, 1)
        col = mx.outputs[2]
    if grime:   # procedural dirt: darker in corners/crevices (AO) and in blotches (noise)
        ao = N.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = 0.35
        nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1.8; nz.inputs['Detail'].default_value = 10
        geo2 = N.new('ShaderNodeNewGeometry'); link(nt, geo2.outputs['Position'], nz.inputs['Vector'])
        inv = N.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; link(nt, ao.outputs['AO'], inv.inputs[1])
        m1 = N.new('ShaderNodeMath'); m1.operation = 'MULTIPLY'; m1.inputs[1].default_value = grime * 1.6; link(nt, inv.outputs[0], m1.inputs[0])
        cr_ = N.new('ShaderNodeMapRange'); cr_.inputs['From Min'].default_value = 0.45; cr_.inputs['From Max'].default_value = 0.75
        cr_.inputs['To Max'].default_value = grime; link(nt, nz.outputs['Fac'], cr_.inputs['Value'])
        ad = N.new('ShaderNodeMath'); ad.operation = 'ADD'; ad.use_clamp = True; link(nt, m1.outputs[0], ad.inputs[0]); link(nt, cr_.outputs['Result'], ad.inputs[1])
        mg = N.new('ShaderNodeMix'); mg.data_type = 'RGBA'; mg.blend_type = 'MULTIPLY'
        link(nt, ad.outputs[0], mg.inputs[0]); link(nt, col, mg.inputs[6]); mg.inputs[7].default_value = (0.32, 0.27, 0.22, 1)
        col = mg.outputs[2]
    link(nt, col, b.inputs['Base Color'])
    r = tex('rough', True)
    mr = N.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value, mr.inputs['To Max'].default_value = rough
    link(nt, r.outputs['Color'], mr.inputs['Value']); link(nt, mr.outputs['Result'], b.inputs['Roughness'])
    n = tex('nor', True); nm = N.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = bump
    link(nt, n.outputs['Color'], nm.inputs['Color']); link(nt, nm.outputs['Normal'], b.inputs['Normal'])
    if coat:
        b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = 0.08
    return m

def flat(name, color, rough=0.5, metal=0.0, emit=None, estr=0.0):
    m, nt, b = new_mat(name)
    b.inputs['Base Color'].default_value = (*color, 1)
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 6.0; nz.inputs['Detail'].default_value = 6
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = max(rough - .09, .02); mr.inputs['To Max'].default_value = min(rough + .09, 1)
    link(nt, nz.outputs['Fac'], mr.inputs['Value']); link(nt, mr.outputs['Result'], b.inputs['Roughness'])
    b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = estr
    return m

def image_mat(name, path, rough=0.6):
    m, nt, b = new_mat(name); N = nt.nodes
    t = N.new('ShaderNodeTexImage'); t.image = img(path)
    tc = N.new('ShaderNodeTexCoord'); link(nt, tc.outputs['UV'], t.inputs['Vector'])
    link(nt, t.outputs['Color'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = rough
    return m

def glass_mat():
    m, nt, b = new_mat('glass'); N = nt.nodes
    out = N['Material Output']
    b.inputs['Base Color'].default_value = (0, 0, 0, 1); b.inputs['Roughness'].default_value = 0.02
    tr = N.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value = (0.96, 0.97, 0.96, 1)
    add = N.new('ShaderNodeAddShader'); link(nt, tr.outputs[0], add.inputs[0]); link(nt, b.outputs[0], add.inputs[1])
    lp = N.new('ShaderNodeLightPath'); mx = N.new('ShaderNodeMixShader')
    mxf = N.new('ShaderNodeMath'); mxf.operation = 'MAXIMUM'
    link(nt, lp.outputs['Is Shadow Ray'], mxf.inputs[0]); link(nt, lp.outputs['Is Diffuse Ray'], mxf.inputs[1])
    tr2 = N.new('ShaderNodeBsdfTransparent')
    link(nt, mxf.outputs[0], mx.inputs[0]); link(nt, add.outputs[0], mx.inputs[1]); link(nt, tr2.outputs[0], mx.inputs[2])
    link(nt, mx.outputs[0], out.inputs['Surface'])
    return m

def box(name, a, b, mat, bevel=None):
    a, b = Vector(a), Vector(b)
    if bevel is None:   # real objects never have razor edges
        m_ = min(abs(b.x - a.x), abs(b.y - a.y), abs(b.z - a.z))
        bevel = 0.003 if m_ > .012 else 0.0
    bpy.ops.mesh.primitive_cube_add(size=1, location=(a + b) / 2)
    o = bpy.context.object; o.name = name; o.scale = b - a
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        bv = o.modifiers.new('bv', 'BEVEL'); bv.width = bevel; bv.segments = 2; bv.limit_method = 'ANGLE'
    o.data.materials.append(mat); return o

def cyl(name, loc, r, h, mat, verts=32, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h, location=loc, rotation=rot)
    o = bpy.context.object; o.name = name; o.data.materials.append(mat)
    bpy.ops.object.shade_smooth(); return o

def plane_img(name, center, w, h, mat, facing='-y'):
    bpy.ops.mesh.primitive_plane_add(size=1, location=center)
    o = bpy.context.object; o.name = name; o.scale = (w, h, 1)
    if facing == '-y': o.rotation_euler = (math.pi / 2, 0, 0)
    bpy.ops.object.transform_apply(location=False, scale=True, rotation=True)
    o.data.materials.append(mat); return o

def gltf(name, loc, rot_z=0.0, scale=1.0, rot=None):
    """Import a Poly Haven scanned model and place it. rot_z in degrees."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(PH, name, name + '.gltf'))
    new = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new(name + '_root', None); sc.collection.objects.link(root)
    for o in new:
        if o.parent is None: o.parent = root
    root.location = loc; root.scale = (scale,) * 3
    root.rotation_euler = rot if rot else (0, 0, math.radians(rot_z))
    return root

def rect_minus(r, holes):
    """Split rectangle r=(u0,u1,v0,v1) into pieces that avoid the holes."""
    out = [r]
    for h in holes:
        nxt = []
        for (u0, u1, v0, v1) in out:
            hu0, hu1, hv0, hv1 = h
            if hu1 <= u0 or hu0 >= u1 or hv1 <= v0 or hv0 >= v1: nxt.append((u0, u1, v0, v1)); continue
            if v0 < hv0: nxt.append((u0, u1, v0, hv0))
            if hv1 < v1: nxt.append((u0, u1, hv1, v1))
            mv0, mv1 = max(v0, hv0), min(v1, hv1)
            if u0 < hu0: nxt.append((u0, hu0, mv0, mv1))
            if hu1 < u1: nxt.append((hu1, u1, mv0, mv1))
        out = nxt
    return [p for p in out if p[1] - p[0] > 0.01 and p[3] - p[2] > 0.01]

# ---------------------------------------------------------------- materials
M_PLY = pbr('plywood', 'plywood', 1.1, tint=(1.0, 0.9, 0.74), rough=(0.45, 0.75), bump=0.6)
M_BRICK = pbr('brick', 'brick_wall_001', 1.1, tint=(0.95, 0.9, 0.86), rough=(0.7, 1.0), bump=1.6, rand=False, world=True, grime=0.35)
M_CWALL = pbr('raw_concrete', 'concrete_wall_008', 2.7, tint=(0.78, 0.76, 0.72), rough=(0.65, 0.95), bump=1.0, rand=False, world=True, grime=0.4)
M_DECK = pbr('steel_deck', 'corrugated_iron_02', 2.7, tint=(0.55, 0.55, 0.55), rough=(0.35, 0.7), bump=2.0, rand=False, world=True, grime=0.3)
M_PLANK = pbr('planks', 'weathered_brown_planks', 1.8, tint=(0.95, 0.85, 0.75), rough=(0.5, 0.85), bump=1.0, grime=0.2)
M_PINE = pbr('pine', 'coated_pine', 1.2, tint=(1.0, 0.85, 0.65), rough=(0.4, 0.7))
M_CONC = pbr('concrete', 'concrete_floor_worn_001', 3.0, tint=(0.86, 0.84, 0.8), rough=(0.2, 0.55), bump=0.35, coat=0.4, rand=False, world=True, grime=0.22)
def rug_mat():
    m, nt, b = new_mat('kilim'); N = nt.nodes
    t = N.new('ShaderNodeTexImage'); t.image = img(os.path.join(A, 'rug_kilim.png')); tc = N.new('ShaderNodeTexCoord')
    link(nt, tc.outputs['UV'], t.inputs['Vector'])
    hs = N.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = 1.15; hs.inputs['Value'].default_value = 0.5
    link(nt, t.outputs['Color'], hs.inputs['Color']); link(nt, hs.outputs['Color'], b.inputs['Base Color'])
    n = N.new('ShaderNodeTexImage'); n.image = img(os.path.join(TEX, 'rough_linen', 'nor.jpg'), True)
    mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (14, 10, 1); link(nt, tc.outputs['UV'], mp.inputs['Vector']); link(nt, mp.outputs[0], n.inputs['Vector'])
    nm = N.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 1.5; link(nt, n.outputs['Color'], nm.inputs['Color']); link(nt, nm.outputs['Normal'], b.inputs['Normal'])
    b.inputs['Roughness'].default_value = 0.95; b.inputs['Sheen Weight'].default_value = 0.4
    return m
M_RUG = rug_mat()
M_BACK = flat('wall_back', (0.05, 0.04, 0.03), 0.9)
M_STEEL = flat('black_steel', (0.03, 0.03, 0.03), 0.45, 0.8)
M_ALU = flat('aluminium', (0.75, 0.75, 0.76), 0.3, 1.0)
M_GREY = flat('grey_steel_cab', (0.18, 0.19, 0.2), 0.35, 0.6)
M_WHITE = flat('white_paint', (0.82, 0.82, 0.8), 0.5)
M_TUBE = flat('tube', (1, 1, 1), 0.3, emit=(1.0, 0.95, 0.88), estr=1.6)
M_PEG = flat('pegboard', (0.36, 0.22, 0.12), 0.7)
M_GLASS = glass_mat()

# pegboard holes
nt = M_PEG.node_tree; N = nt.nodes; b = N['Principled BSDF']
t = N.new('ShaderNodeTexImage'); t.image = img(os.path.join(A, 'peg.png'), True); tc = N.new('ShaderNodeTexCoord')
mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (40, 40, 40)
link(nt, tc.outputs['Object'], mp.inputs['Vector']); link(nt, mp.outputs[0], t.inputs['Vector']); t.projection = 'BOX'
mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; link(nt, t.outputs['Color'], mx.inputs[0])
mx.inputs[6].default_value = (0.01, 0.01, 0.01, 1); mx.inputs[7].default_value = (0.36, 0.22, 0.12, 1)
link(nt, mx.outputs[2], b.inputs['Base Color'])

# records: one material, each sleeve a different muted colour
M_REC, nt, b = new_mat('records'); N = nt.nodes
oi = N.new('ShaderNodeObjectInfo'); cr = N.new('ShaderNodeValToRGB')
cols = [(0.05, 0.05, 0.05), (0.85, 0.8, 0.7), (0.6, 0.15, 0.08), (0.12, 0.2, 0.35), (0.75, 0.55, 0.2), (0.3, 0.3, 0.28), (0.9, 0.9, 0.88), (0.2, 0.35, 0.25)]
cr.color_ramp.interpolation = 'CONSTANT'
for i, c in enumerate(cols):
    e = cr.color_ramp.elements[i] if i < 2 else cr.color_ramp.elements.new(0)
    e.position = i / len(cols); e.color = (*c, 1)
link(nt, oi.outputs['Random'], cr.inputs[0]); link(nt, cr.outputs[0], b.inputs['Base Color'])
b.inputs['Roughness'].default_value = 0.55

# ---------------------------------------------------------------- shell
T = 0.012  # plywood thickness
box('floor', (X0 - .3, Y0 - .3, -.2), (X1 + .3, Y1 + .3, 0), M_CONC)
# dark backing shell (keeps light out except through windows)
def backing():
    sh = 0.25
    box('back_floor', (X0 - 1, Y0 - 1, -.5), (X1 + 1, Y1 + 1, -.2), M_BACK)
    box('back_ceil', (X0 - 1, Y0 - 1, H + T + .01), (X1 + 1, Y1 + 1, H + .4), M_BACK)
    for i, (u0, u1, v0, v1) in enumerate(rect_minus((Y0 - 1, Y1 + 1, 0, H + .4), [DOOR])):
        box(f'back_left{i}', (X0 - T - sh, u0, v0), (X0 - T - .005, u1, v1), M_BACK)
    box('back_front', (X0 - 1, Y0 - T - sh, 0), (X1 + 1, Y0 - T - .005, H + .4), M_BACK)
    box('back_right', (X1 + T + .005, Y0 - 1, 0), (X1 + T + sh, Y1 + 1, H + .4), M_BACK)
    for i, (u0, u1, v0, v1) in enumerate(rect_minus((X0 - 1, X1 + 1, 0, H + .4), WIN_B)):
        box(f'back_back{i}', (u0, Y1 + T + .005, v0), (u1, Y1 + T + sh, v1), M_BACK)
backing()

def ply_wall(axis, fixed, inward, u0, u1, holes):
    """Plywood sheets 1.22 x 2.44 m with 4 mm shadow gaps."""
    g = 0.004; k = 0
    u = u0
    while u < u1 - 0.01:
        ue = min(u + 1.22, u1)
        for (v0, v1) in [(PLINTH, PLINTH + 2.44), (PLINTH + 2.44, H)]:
            for (a0, a1, b0, b1) in rect_minus((u + g / 2, ue - g / 2, v0 + g / 2, v1 - g / 2), holes):
                if axis == 'x':   # wall at x=fixed
                    p0 = (fixed if inward > 0 else fixed - T, a0, b0); p1 = (fixed + T if inward > 0 else fixed, a1, b1)
                else:
                    p0 = (a0, fixed if inward > 0 else fixed - T, b0); p1 = (a1, fixed + T if inward > 0 else fixed, b1)
                box(f'ply_{axis}{fixed}_{k}', p0, p1, M_PLY); k += 1
        u = ue

def solid_wall(axis, fixed, inward, u0, u1, holes, mat, th=.06):
    for i, (a0, a1, b0, b1) in enumerate(rect_minus((u0, u1, 0, H), holes)):
        if axis == 'x':
            p0 = (fixed if inward > 0 else fixed - th, a0, b0); p1 = (fixed + th if inward > 0 else fixed, a1, b1)
        else:
            p0 = (a0, fixed if inward > 0 else fixed - th, b0); p1 = (a1, fixed + th if inward > 0 else fixed, b1)
        box(f'wall_{axis}{i}', p0, p1, mat)
solid_wall('x', X0, -1, Y0, Y1, [DOOR], M_CWALL)
solid_wall('x', X1, +1, Y0, Y1, [], M_CWALL)
solid_wall('y', Y1, +1, X0 - .06, X1 + .06, WIN_B, M_BRICK)
solid_wall('y', Y0, -1, X0 - .06, X1 + .06, [], M_CWALL)
# corrugated steel deck on black steel I-beams
box('deck', (X0 - .1, Y0 - .1, H), (X1 + .1, Y1 + .1, H + .03), M_DECK)
for yb in (-2.6, -0.2, 2.2):
    box('ibeam_top', (X0, yb - .09, H - .02), (X1, yb + .09, H), M_STEEL)
    box('ibeam_web', (X0, yb - .007, H - .34), (X1, yb + .007, H - .02), M_STEEL)
    box('ibeam_bot', (X0, yb - .09, H - .36), (X1, yb + .09, H - .34), M_STEEL)
# exposed spiral duct (galvanised) along the room, on hangers
M_GALV = flat('galvanised', (0.62, 0.63, 0.64), 0.32, 0.95)
def duct(x0, x1, y, z, r):
    cyl('duct', ((x0 + x1) / 2, y, z), r, x1 - x0, M_GALV, verts=40, rot=(0, math.pi / 2, 0))
    xx = x0 + .1
    while xx < x1:
        cyl('duct_seam', (xx, y, z), r + .005, .012, M_GALV, verts=40, rot=(0, math.pi / 2, 0)); xx += .33
    for xh in (x0 + .4, (x0 + x1) / 2, x1 - .4):
        cyl('duct_hanger', (xh, y, (z + r + H) / 2), .005, H - z - r, M_STEEL, verts=8)
duct(X0 + .3, X1 - .3, 0.95, H - .62, .2)
duct(X0 + .3, -1.0, -3.2, H - .55, .14)
# exposed conduit along the walls
M_COND = flat('conduit', (0.45, 0.46, 0.47), 0.4, 0.9)
cyl('conduit_b', ((X0 + X1) / 2, Y1 - .05, H - .5), .012, X1 - X0, M_COND, verts=12, rot=(0, math.pi / 2, 0))
cyl('conduit_b2', ((X0 + X1) / 2, Y1 - .05, H - .56), .009, X1 - X0, M_COND, verts=12, rot=(0, math.pi / 2, 0))
for xc in (-1.2, 1.25, 3.4):
    cyl('conduit_drop', (xc, Y1 - .05, (H - .5 + 1.25) / 2), .01, H - .5 - 1.25, M_COND, verts=12)
    box('switch_box', (xc - .05, Y1 - .07, 1.15), (xc + .05, Y1 - .02, 1.3), M_COND, bevel=.004)

# ---------------------------------------------------------------- garage cues
# saw-cut joints in the slab
M_JOINT = flat('joint', (0.06, 0.06, 0.06), 0.9)
for xj in [X0 + 3.4 * i for i in range(1, 4) if X0 + 3.4 * i < X1]:
    box('jointx', (xj - .004, Y0, -.001), (xj + .004, Y1, .0008), M_JOINT)
for yj in (-1.2, 2.0):
    box('jointy', (X0, yj - .004, -.001), (X1, yj + .004, .0008), M_JOINT)
# roll-up steel shutters (real scanned shutter texture)
M_SHUT = pbr('shutter', 'painted_metal_shutter', 1.6, tint=(0.85, 0.85, 0.84), rough=(0.35, 0.7), bump=1.2, rand=False)
def roll_shutter(fixed, out, u0, u1, z_open, z_top):
    # out = direction from the room to outside (+1 right wall, -1 left wall)
    xc = fixed + out * .03
    box('shutter', (xc - .012, u0, z_open), (xc + .012, u1, z_top + .02), M_SHUT)
    box('shutter_bar', (xc - .03, u0, z_open - .01), (xc + .03, u1, z_open + .05), M_STEEL)
    for uu in (u0 - .07, u1 + .01):
        box('guide', (xc - .05, uu, 0), (xc + .05, uu + .06, z_top + .02), M_GREY)
    a, b_ = sorted((fixed, fixed - out * .55))
    box('drum', (a, u0 - .1, z_top), (b_, u1 + .1, z_top + .5), M_SHUT, bevel=.01)
def open_shutter(fixed, u0, u1, z_top):
    for uu in (u0 - .07, u1 + .01):
        box('guide', (fixed - .08, uu, 0), (fixed + .02, uu + .06, z_top + .02), M_GREY)
    box('drum', (fixed, u0 - .12, z_top), (fixed + .6, u1 + .12, z_top + .55), M_SHUT, bevel=.012)
    box('threshold', (fixed - .12, u0, -.004), (fixed + .05, u1, .006), M_STEEL)
open_shutter(X0, DOOR[0], DOOR[1], DOOR[3])
M_SHUTW = pbr('shutter_w', 'painted_metal_shutter', 1.6, tint=(0.8, 0.8, 0.78), rough=(0.35, 0.7), bump=1.2, rand=False, world=False, grime=.25)
def shutter_curtain(fixed, u0, u1, z_top):
    # the curtain slides up inside the wall (it is thinner than the wall), slats move with it
    me = bpy.data.meshes.new('shutter_curtain')
    xa, xb = fixed - .045, fixed - .025
    v = [(xa, u0, 0), (xb, u0, 0), (xb, u1, 0), (xa, u1, 0), (xa, u0, z_top + .05), (xb, u0, z_top + .05), (xb, u1, z_top + .05), (xa, u1, z_top + .05)]
    f = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    me.from_pydata(v, [], f); cur = bpy.data.objects.new('shutter_curtain', me); sc.collection.objects.link(cur)
    me.materials.append(M_SHUTW)
    bar = box('shutter_bar', (fixed - .07, u0, -.03), (fixed + .0, u1, .03), M_STEEL, bevel=.006)
    handle = box('shutter_handle', (fixed + .0, (u0 + u1) / 2 - .12, .0), (fixed + .03, (u0 + u1) / 2 + .12, .025), M_STEEL, bevel=.004)
    handle.parent = bar
    bar0 = bar.location.copy()   # box() puts the origin at the box centre: move the bar relative to where it was built
    def setf(fr, frame=None):
        fr = min(max(fr, 0.0), 1.0)
        cur.location = (0, 0, z_top * fr); bar.location = (bar0.x, bar0.y, bar0.z + z_top * fr + .03)
        cur.hide_render = fr > .995 and frame is None
        if frame is not None:
            cur.keyframe_insert('location', frame=frame); bar.keyframe_insert('location', frame=frame)
    return cur, bar, setf
CURTAIN, SBAR, set_shutter = shutter_curtain(X0, DOOR[0], DOOR[1], DOOR[3])
set_shutter(SHUT)
# outside: concrete apron, then forest floor running into the forest view
M_APRON = pbr('apron', 'concrete_floor_worn_001', 2.4, tint=(0.62, 0.6, 0.56), rough=(0.6, 0.95), bump=1.2, rand=False, world=True, grime=0.5)
box('apron', (X0 - 4.0, DOOR[0] - 2.5, -.2), (X0 - .06, DOOR[1] + 2.5, -.01), M_APRON)
M_FGROUND = pbr('forest_floor', 'brown_mud_leaves_01', 2.5, tint=(0.62, 0.58, 0.5), rough=(0.75, 1.0), bump=2.0, rand=False, world=True)
box('forest_floor', (X0 - 160, Y0 - 160, -.6), (X0 - 4.0, Y1 + 160, -.03), M_FGROUND)
box('forest_floor_e', (X0 - 4.0, Y1 + 60, -.6), (X1 + 160, Y1 + 160, -.03), M_FGROUND)
box('forest_floor_e2', (X0 - .06, Y1 + .3, -.6), (X1 + 160, Y1 + 60, -.03), M_FGROUND)
box('forest_floor_e3', (X1 + .3, Y0 - 160, -.6), (X1 + 160, Y1 + .3, -.03), M_FGROUND)
box('forest_floor_e4', (X0 - .06, Y0 - 160, -.6), (X1 + .3, Y0 - .3, -.03), M_FGROUND)
box('forest_floor_s', (X0 - 4.0, Y0 - 160, -.6), (X0 - .06, DOOR[0] - 2.5, -.03), M_FGROUND)
box('forest_floor_n', (X0 - 4.0, DOOR[1] + 2.5, -.6), (X0 - .06, Y1 + 160, -.03), M_FGROUND)

# ---------------------------------------------------------------- windows
def steel_window(axis, fixed, u0, u1, v0, v1, cols=1, rows=1):
    f = 0.045; d = 0.07
    def bar(a, b_):  # a,b in (u,v); depth across wall
        if axis == 'x': box('win_bar', (fixed - d / 2, a[0], a[1]), (fixed + d / 2, b_[0], b_[1]), M_STEEL)
        else: box('win_bar', (a[0], fixed - d / 2, a[1]), (b_[0], fixed + d / 2, b_[1]), M_STEEL)
    bar((u0, v0), (u1, v0 + f)); bar((u0, v1 - f), (u1, v1))
    bar((u0, v0), (u0 + f, v1)); bar((u1 - f, v0), (u1, v1))
    for i in range(1, cols):
        uu = u0 + (u1 - u0) * i / cols; bar((uu - f / 3, v0), (uu + f / 3, v1))
    for j in range(1, rows):
        vv = v0 + (v1 - v0) * j / rows; bar((u0, vv - f / 3), (u1, vv + f / 3))
    if axis == 'x': box('glass', (fixed - .003, u0, v0), (fixed + .003, u1, v1), M_GLASS)
    else: box('glass', (u0, fixed - .003, v0), (u1, fixed + .003, v1), M_GLASS)

for (a, b_, c, d) in WIN_B: steel_window('y', Y1 + .03, a, b_, c, d, cols=2)
# deep window sill on right

# ---------------------------------------------------------------- workshop wall (back)
BX0, BX1, BD, BH = -1.6, 2.85, 0.68, 0.92
bz = Y1 - BD
box('bench_top', (BX0, bz, BH - .06), (BX1, Y1, BH), M_PLANK, bevel=.004)
box('bench_kick', (BX0 + .05, Y1 - .55, 0), (BX1 - .05, Y1, .1), M_BACK)
for xl in (BX0 + .03, BX0 + 1.3, 2.5, BX1 - .08):
    box('bench_leg', (xl, bz + .04, 0), (xl + .05, bz + .09, BH - .06), M_STEEL)
    box('bench_leg_b', (xl, Y1 - .07, 0), (xl + .05, Y1 - .02, BH - .06), M_STEEL)
box('bench_rail', (BX0, bz + .04, BH - .12), (BX1, bz + .09, BH - .06), M_STEEL)
box('bench_shelf', (BX0, bz + .05, .3), (BX1, Y1, .34), M_PLANK)
# drawer cabinet under middle of bench (grey steel, like a workshop)
for i in range(4):
    z0 = .12 + i * .19
    box(f'drawer{i}', (1.0, bz + .02, z0), (1.75, bz + .1, z0 + .17), M_GREY, bevel=.004)
    box(f'handle{i}', (1.15, bz - .005, z0 + .12), (1.6, bz + .02, z0 + .135), M_ALU)
box('drawer_body', (1.0, bz + .1, .1), (1.75, Y1, BH - .05), M_GREY)
# pegboard + tools
PX0, PX1 = -1.5, 1.2
box('pegboard', (PX0, Y1 - .012, 1.0), (PX1, Y1, 1.85), M_PEG)
tools = [('combination_wrench', (math.pi / 2, 0, 0)), ('combination_wrench', (math.pi / 2, 0, 0)),
         ('adjustable_wrench', None), ('cross_pein_hammer', None), ('pipe_wrench', None),
         ('combination_wrench', (math.pi / 2, 0, 0)), ('adjustable_wrench', None), ('cross_pein_hammer', None)]
for i, (tname, rot) in enumerate(tools):
    x = PX0 + .18 + i * .3
    gltf(tname, (x, Y1 - .04, 1.42), rot=rot if rot else (0, 0, 0), scale=1.0)
# open shelves above bench
for zs in (2.05, 2.5):
    box(f'shelf{zs}', (BX0, Y1 - .34, zs - .04), (BX1, Y1, zs), M_PLANK, bevel=.003)
    for xb in (BX0 + .4, 1.3, BX1 - .4):
        box('bracket', (xb - .01, Y1 - .3, zs - .2), (xb + .01, Y1, zs - .025), M_STEEL)
# records on both shelves
for zs, xa, xb in ((2.05, -1.5, 0.9), (2.5, -1.5, 3.6), (2.05, 2.2, 3.6)):
    x = xa
    while x < xb:
        if random.random() < 0.04: x += random.uniform(.05, .15); continue   # small gaps
        th = random.uniform(.003, .007)
        o = box('rec', (x, Y1 - .325, zs), (x + th, Y1 - .015, zs + .315), M_REC)
        o.rotation_euler = (0, random.uniform(-.03, .03), 0)
        x += th + .0006
# workshop clutter: paint cans and storage boxes
CAN_COLS = [(0.7, 0.12, 0.06), (0.1, 0.2, 0.4), (0.85, 0.65, 0.15), (0.8, 0.8, 0.78), (0.15, 0.3, 0.2)]
M_CAN = flat('can_metal', (0.6, 0.6, 0.6), 0.3, 1.0)
for (x0, x1, z, n) in ((-1.5, 0.9, .34, 14), (1.85, 2.9, .34, 6), (-0.3, 0.6, BH, 4), (2.1, 2.7, BH, 3), (-1.5, 1.3, 2.05, 0)):
    x = x0
    for i in range(n):
        if random.random() < .45:
            r = random.uniform(.06, .1); h = random.uniform(.12, .22)
            cyl('can', (x + r, Y1 - .25 + random.uniform(-.05, .05), z + h / 2), r, h, M_CAN, verts=24)
            cyl('label', (x + r, Y1 - .25, z + h / 2), r + .002, h * .6, flat('lab', random.choice(CAN_COLS), .6), verts=24)
            x += 2 * r + .03
        else:
            w = random.uniform(.18, .34); h = random.uniform(.12, .26)
            box('bin', (x, Y1 - .5, z), (x + w, Y1 - .05, z + h), flat('bin', random.choice([(0.55, 0.42, 0.28), (0.12, 0.12, 0.13), (0.6, 0.1, 0.05), (0.5, 0.4, 0.3)]), .7), bevel=.004)
            x += w + .03
        if x > x1: break
# posters above shelves
for (x, w, hgt, f) in ((-0.8, .55, .72, 'poster1.png'), (0.3, .55, .72, 'poster2.png'), (2.35, .8, .56, 'poster3.png')):
    box('frame', (x - w / 2 - .02, Y1 - .025, 2.86 - hgt / 2 - .02 - .2), (x + w / 2 + .02, Y1, 2.86 + hgt / 2 + .02 - .2), M_STEEL)
    plane_img('poster', (x, Y1 - .027, 2.66), w, hgt, image_mat(f, os.path.join(A, f)))

# things on the bench
gltf('desk_lamp_arm_01', (-1.2, Y1 - .3, BH), rot_z=200)
gltf('metal_toolbox', (2.9, Y1 - .3, BH), rot_z=8)
gltf('portable_cassette_player', (0.7, Y1 - .15, BH), rot_z=-10)
# caged lamps over the bench
gltf('caged_hanging_light', (0.0, Y1 - .45, H - .05), rot_z=0)
gltf('caged_hanging_light', (2.4, Y1 - .45, H - .05), rot_z=0)
for (x, y) in ((-0.42, Y1 - .45), (0.42, Y1 - .45), (1.98, Y1 - .45), (2.82, Y1 - .45)):
    bpy.ops.object.light_add(type='POINT', location=(x, y, H - .65)); l = bpy.context.object.data
    l.energy = 55; l.color = (1.0, 0.72, 0.45); l.shadow_soft_size = .03

# ---------------------------------------------------------------- left: car bay
CARX, CARY = X0 + 2.6, -2.75          # car on the south side so the sun pours past it into the room
CAR_FILE = next((os.path.join(A, 'models', f) for f in ('porsche911.glb', 'porsche911.gltf', 'porsche911.usdz', 'porsche911.usd', 'porsche911.fbx', 'porsche911.obj')
                 if os.path.exists(os.path.join(A, 'models', f))), None)
def place_car(path, loc, heading_deg, length=4.2):
    """Import any car model, find its long axis, scale it to real size, sit it on the floor."""
    before = set(bpy.data.objects)
    ext = path.rsplit('.', 1)[-1].lower()
    if ext in ('glb', 'gltf'): bpy.ops.import_scene.gltf(filepath=path)
    elif ext in ('usdz', 'usd', 'usdc', 'usda'): bpy.ops.wm.usd_import(filepath=path)
    elif ext == 'fbx': bpy.ops.import_scene.fbx(filepath=path)
    else: bpy.ops.wm.obj_import(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new('car_root', None); sc.collection.objects.link(root)
    for o in new:
        if o.parent is None: o.parent = root
    bpy.context.view_layer.update()
    for o in new:   # helper planes meant to be invisible (shadow catchers etc.)
        if o.type == 'MESH' and o.material_slots and all(sl.material and 'invisible' in sl.material.name.lower() for sl in o.material_slots):
            o.hide_render = True; o.hide_viewport = True
    pts = [o.matrix_world @ Vector(c) for o in new if o.type == 'MESH' and not o.hide_render for c in o.bound_box]
    mn = Vector([min(p[i] for p in pts) for i in range(3)]); mx = Vector([max(p[i] for p in pts) for i in range(3)])
    size = mx - mn; L_ = max(size.x, size.y)
    k = 1.0 if 3.6 < L_ < 5.2 else length / L_      # already in metres: keep its true size
    along_x = size.x > size.y
    root.scale = (k,) * 3
    c = (mn + mx) / 2
    root.location = Vector(loc) - Vector((c.x * k, c.y * k, mn.z * k))
    # rotate about the car centre so its length runs along +y, then apply the heading
    pivot = bpy.data.objects.new('car_pivot', None); sc.collection.objects.link(pivot); pivot.location = loc
    root.parent = pivot; root.location = Vector(root.location) - Vector(loc)
    pivot.rotation_euler = (0, 0, math.radians(heading_deg + (90 if along_x else 0)))
    print('CAR', os.path.basename(path), 'raw size', [round(v, 2) for v in size], 'scale', round(k, 4))
    return pivot
def red_paint(objs):
    for o in objs:
        for sl in getattr(o, 'material_slots', []):
            m = sl.material
            if not m or not m.node_tree or not m.name.startswith('body_main') or m.get('painted'): continue
            b = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
            for l in list(b.inputs['Base Color'].links) + list(b.inputs['Roughness'].links) + list(b.inputs['Metallic'].links): m.node_tree.links.remove(l)   # the model's metal map left blotches in the paint
            b.inputs['Base Color'].default_value = (0.36, 0.008, 0.009, 1); b.inputs['Metallic'].default_value = 0.0
            b.inputs['Roughness'].default_value = 0.3; b.inputs['Specular IOR Level'].default_value = float(os.environ.get('PAINT_SPEC', '.5')); b.inputs['Coat Weight'].default_value = 1.0; b.inputs['Coat Roughness'].default_value = 0.025
            nt_ = m.node_tree; tcn = nt_.nodes.new('ShaderNodeTexCoord')          # orange peel in the clearcoat
            npl = nt_.nodes.new('ShaderNodeTexNoise'); npl.inputs['Scale'].default_value = 2.6; npl.inputs['Detail'].default_value = 2   # mesh is in cm (object scale .01): 2.6/cm = 260/m
            nt_.links.new(tcn.outputs['Object'], npl.inputs['Vector'])
            bmp = nt_.nodes.new('ShaderNodeBump'); bmp.inputs['Strength'].default_value = .01; bmp.inputs['Distance'].default_value = .0005
            nt_.links.new(npl.outputs['Fac'], bmp.inputs['Height']); nt_.links.new(bmp.outputs['Normal'], b.inputs['Coat Normal'])
            m['painted'] = True
if CAR_FILE:
    CAR = place_car(CAR_FILE, (CARX, CARY, 0), 90)   # length along x, nose toward the open shutter
    red_paint(list(CAR.children_recursive))
else: CAR = gltf('covered_car', (CARX, CARY, 0), rot_z=90)       # stand-in until a car model arrives
exec(open(os.path.join(HERE, 'robot.py')).read())             # the red 'Fixer' robot at the engine lid
gltf('tire_pump', (X0 + .45, 1.25, 0), rot_z=60)
# bicycle hook rail + wall lamp
gltf('industrial_wall_lamp', (X0 + .02, 2.6, 2.4), rot_z=90)
gltf('industrial_wall_lamp', (X0 + .02, 1.25, 2.4), rot_z=90)

# ---------------------------------------------------------------- creator desk (beside the car, on the back wall)
def group(loc, rot_z):
    e = bpy.data.objects.new('grp', None); sc.collection.objects.link(e)
    e.location = loc; e.rotation_euler = (0, 0, math.radians(rot_z)); return e
def adopt(parent, objs):
    for o in objs: o.parent = parent
def screen_mat(name, path, strength=2.2):
    m, nt, b = new_mat(name); N = nt.nodes
    t = N.new('ShaderNodeTexImage'); t.image = img(path); tc = N.new('ShaderNodeTexCoord')
    link(nt, tc.outputs['UV'], t.inputs['Vector'])
    b.inputs['Base Color'].default_value = (0.005, 0.005, 0.005, 1); b.inputs['Roughness'].default_value = 0.12
    link(nt, t.outputs['Color'], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = strength
    return m
M_OAK = pbr('oak', 'white_oak_veneer', 1.2, tint=(0.78, 0.62, 0.45), rough=(0.3, 0.55))
M_BLACK = flat('matte_black', (0.015, 0.015, 0.016), 0.45)
M_MESH = pbr('chair_fabric', 'rough_linen', 0.15, tint=(0.05, 0.05, 0.055), rough=(0.7, 0.95), bump=1.2)

DX0, DX1 = X0 + .35, X0 + 4.1           # desk span along the back wall
DC = DX0 + 1.75                         # where you sit
DD, DZ = 0.78, 0.76                       # depth, top height
box('desk_top', (DX0, Y1 - DD, DZ - .05), (DX1, Y1, DZ), M_PLANK, bevel=.004)
for xb in (DX0 + .25, (DX0 + DX1) / 2, DX1 - .25):   # steel wall brackets (desk hangs off the wall)
    box('desk_bracket', (xb - .02, Y1 - DD + .08, DZ - .1), (xb + .02, Y1, DZ - .04), M_STEEL)
    box('desk_bracket_v', (xb - .02, Y1 - .04, DZ - .55), (xb + .02, Y1, DZ - .04), M_STEEL)
box('desk_mat', (DC - .8, Y1 - .72, DZ), (DC + .8, Y1 - .5, DZ + .004), flat('felt', (0.07, 0.07, 0.075), 0.95), bevel=.002)
box('keyboard', (DC - .22, Y1 - .7, DZ + .004), (DC + .22, Y1 - .56, DZ + .026), M_ALU, bevel=.004)
box('keys', (DC - .21, Y1 - .695, DZ + .02), (DC + .21, Y1 - .565, DZ + .029), M_BLACK)
box('mouse', (DC + .38, Y1 - .7, DZ + .004), (DC + .45, Y1 - .59, DZ + .035), M_BLACK, bevel=.012)
# warm LED strip behind the monitors (bias light)
box('led_strip', (DX0 + .2, Y1 - .015, DZ + .62), (DX1 - .5, Y1 - .005, DZ + .635), flat('led', (1, 1, 1), .5, emit=(1.0, 0.62, 0.32), estr=25))

MON = os.path.join(A, 'models', 'monitors')
def import_clean(path):
    """Import a model, bake all transforms into the meshes, drop helper empties."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in new if o.type == 'MESH']
    bpy.context.view_layer.update()
    for o in meshes:
        mw = o.matrix_world.copy(); o.parent = None; o.data = o.data.copy(); o.data.transform(mw); o.matrix_world = Matrix()
    for o in new:
        if o.type != 'MESH': bpy.data.objects.remove(o)
    return meshes
def real_monitor(kind, loc, rot, img_name):
    """kind: 'wide' (49-inch curved) or 'standard' (34-inch). Screen faces get our own screen image."""
    from PIL import Image as _I
    objs = import_clean(os.path.join(MON, 'scene.gltf'))
    keep = [o for o in objs if any(sl.material and kind in sl.material.name for sl in o.material_slots)]
    for o in objs:
        if o not in keep: bpy.data.objects.remove(o)
    mask = _I.open(os.path.join(MON, f'{kind}_mask.png')).convert('RGB'); mw_, mh_ = mask.size
    pts = [v.co for o in keep for v in o.data.vertices]
    mn = Vector([min(p[i] for p in pts) for i in range(3)]); mx = Vector([max(p[i] for p in pts) for i in range(3)])
    shift = Matrix.Translation(-Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z)))
    g = group(loc, rot); scr_mat = screen_mat(img_name, os.path.join(A, img_name), 2.0)
    for o in keep:
        o.data.transform(shift)
        uv = o.data.uv_layers.active.data
        sel = []
        for poly in o.data.polygons:   # glossy patch on the roughness map = the panel's screen
            u = sum(uv[li].uv[0] for li in poly.loop_indices) / poly.loop_total
            v = sum(uv[li].uv[1] for li in poly.loop_indices) / poly.loop_total
            r_, g_, b_ = mask.getpixel((min(int(u % 1 * mw_), mw_ - 1), min(int((1 - v % 1) * mh_), mh_ - 1)))
            if g_ < 95 and r_ > 150: sel.append(poly.index)
        if sel:
            o.data.materials.append(scr_mat); si = len(o.data.materials) - 1
            xs = [o.data.vertices[vi].co.x for pi in sel for vi in o.data.polygons[pi].vertices]
            zs = [o.data.vertices[vi].co.z for pi in sel for vi in o.data.polygons[pi].vertices]
            x0_, x1_, z0_, z1_ = min(xs), max(xs), min(zs), max(zs)
            ny = sum(o.data.polygons[pi].normal.y for pi in sel)
            for pi in sel:
                poly = o.data.polygons[pi]; poly.material_index = si
                for li in poly.loop_indices:
                    co = o.data.vertices[o.data.loops[li].vertex_index].co
                    uu = (co.x - x0_) / (x1_ - x0_)
                    uv[li].uv = ((1 - uu) if ny > 0 else uu, (co.z - z0_) / (z1_ - z0_))
            print('SCREEN', kind, len(sel), 'faces', round(x1_ - x0_, 3), 'x', round(z1_ - z0_, 3), 'facing', '+y' if ny > 0 else '-y')
            g['facing'] = 1 if ny > 0 else -1
        o.parent = g
    if g.get('facing', -1) > 0: g.rotation_euler = (0, 0, math.radians(rot) + math.pi)   # turn the screen toward the room
    return g
real_monitor('wide', (DC, Y1 - .36, DZ), 0, 'screen_wide.png')               # centre 49": assistant + code
real_monitor('standard', (DC - 1.12, Y1 - .5, DZ), 32, 'screen_left.png')     # left 34": video timeline
real_monitor('standard', (DC + 1.12, Y1 - .5, DZ), -32, 'screen_right.png')   # right 34": 3D viewport

# small aluminium desktop computer (Mac Studio-like proportions, no branding)
ms = box('mini_pc', (DC + .72, Y1 - .74, DZ), (DC + .917, Y1 - .543, DZ + .095), flat('alu_bead', (0.8, 0.8, 0.82), 0.32, 1.0), bevel=.022)
ms.modifiers['bv'].segments = 6
for k in range(2):
    box('port', (DC + .76 + k * .02, Y1 - .7405, DZ + .03), (DC + .768 + k * .02, Y1 - .74, DZ + .036), M_BLACK)
box('port_wide', (DC + .83, Y1 - .7405, DZ + .028), (DC + .87, Y1 - .74, DZ + .034), M_BLACK)

# glass-sided PC: vertical triple-fan graphics card + liquid-cooled CPU, glass faces the room (+x)
M_BLADE = flat('fan_blade', (0.025, 0.025, 0.028), .45)
def fan(parent, loc, r, axis_rot, ring=(0.9, 0.95, 1.0), e=6, frame=False):
    """Fan with real blades: hub, 9 pitched blades, a thin lit ring (e=0 for a plain dark ring)."""
    hub = bpy.data.objects.new('fan', None); sc.collection.objects.link(hub)
    hub.location = loc; hub.rotation_euler = axis_rot; hub.parent = parent
    rm = flat('fan_led', (1, 1, 1), .4, emit=ring, estr=e) if e else flat('fan_ring', (0.04, 0.04, 0.045), .5)
    bpy.ops.mesh.primitive_torus_add(major_radius=r + .002, minor_radius=.0035, major_segments=48, minor_segments=8, location=(0, 0, 0))
    ring_ = bpy.context.object; ring_.name = 'fan_ring'; ring_.data.materials.append(rm); bpy.ops.object.shade_smooth()
    parts = [ring_, cyl('fan_hub', (0, 0, .002), r * .3, .012, M_GREY)]
    inner = cyl('fan_back', (0, 0, -.009), r, .002, M_BLACK, verts=40); parts.append(inner)
    for i in range(9):
        b_ = box('blade', (r * .28, -.011, -.0008), (r * .97, .011, .0008), M_BLADE, bevel=0)
        for v in b_.data.vertices: v.co += b_.location          # pivot on the fan axis, not the blade centre
        b_.location = (0, 0, 0)
        b_.rotation_euler = (math.radians(28), 0, 2 * math.pi * i / 9); parts.append(b_)
    if frame:
        for sx_, sy_ in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
            parts.append(box('fan_corner', (sx_ * (r + .002) - .008, sy_ * (r + .002) - .008, -.004), (sx_ * (r + .002) + .008, sy_ * (r + .002) + .008, .004), M_CASE if 'M_CASE' in globals() else M_BLACK, bevel=0))
    for o in parts: o.parent = hub
PCX, PCY = DX1 - .17, Y1 - .4            # tower stands on the desk's right end
pc = group((0, 0, 0), 0); P = []
tw, td, th = .24, .46, .5                # width (x), depth (y), height
x0, x1, y0, y1, z0, z1 = PCX - tw / 2, PCX + tw / 2, PCY - td / 2, PCY + td / 2, DZ, DZ + th
M_CASE = flat('case_black', (0.02, 0.02, 0.022), 0.4, 0.5)
P += [box('case_l', (x0, y0, z0), (x0 + .006, y1, z1), M_CASE),
      box('case_top', (x0, y0, z1 - .008), (x1, y1, z1), M_CASE, bevel=.003),
      box('case_bot', (x0, y0, z0), (x1, y1, z0 + .02), M_CASE, bevel=.003),
      box('case_front', (x0, y0, z0), (x1, y0 + .012, z1), M_CASE, bevel=.003),
      box('case_back', (x0, y1 - .006, z0), (x1, y1, z1), M_CASE),
      box('case_glass', (x1 - .005, y0 + .012, z0 + .02), (x1, y1 - .006, z1 - .008), M_GLASS),
      box('mobo', (x0 + .006, y0 + .1, z0 + .14), (x0 + .012, y1 - .02, z1 - .03), flat('pcb', (0.03, 0.035, 0.035), .5)),
      box('psu_shroud', (x0 + .006, y0 + .012, z0 + .02), (x1 - .006, y1 - .006, z0 + .12), M_CASE)]
# RAM with light bars
for k in range(4):
    yy = y0 + .2 + k * .012
    P.append(box('ram', (x0 + .012, yy, z1 - .2), (x0 + .045, yy + .007, z1 - .07), M_BLACK))
    P.append(box('ram_led', (x0 + .012, yy, z1 - .07), (x0 + .045, yy + .007, z1 - .062), flat('ram_glow', (1, 1, 1), .4, emit=(0.75, 0.85, 1.0), estr=8)))
# liquid cooler: pump block on the CPU + radiator with 3 fans under the roof + two tubes
pump = (x0 + .035, y0 + .29, z1 - .17)
P.append(cyl('pump', pump, .036, .04, M_CASE, rot=(0, math.pi / 2, 0)))
P.append(cyl('pump_cap', (pump[0] + .021, pump[1], pump[2]), .03, .004, flat('pump_glow', (1, 1, 1), .3, emit=(0.8, 0.9, 1.0), estr=10), rot=(0, math.pi / 2, 0)))
P.append(box('radiator', (x0 + .03, y0 + .05, z1 - .045), (x1 - .03, y1 - .05, z1 - .02), M_GREY))
for k in range(3):
    fan(pc, (PCX, y0 + .1 + k * .13, z1 - .055), .055, (0, 0, 0), e=2.5)
def tube(pts, r=.0065):
    cu = bpy.data.curves.new('tube', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 4
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(len(pts) - 1)
    for bp, p_ in zip(sp.bezier_points, pts): bp.co = p_; bp.handle_left_type = bp.handle_right_type = 'AUTO'
    o = bpy.data.objects.new('tube', cu); sc.collection.objects.link(o); o.data.materials.append(M_BLACK); return o
P.append(tube([(pump[0] + .02, pump[1] - .02, pump[2] + .02), (pump[0] + .06, pump[1] - .05, pump[2] + .09), (PCX, y0 + .08, z1 - .06)]))
P.append(tube([(pump[0] + .02, pump[1] + .02, pump[2] + .02), (pump[0] + .07, pump[1] + .05, pump[2] + .1), (PCX, y1 - .1, z1 - .06)]))
# vertical-mounted graphics card, fans facing the glass
gx = x1 - .05; gy0, gy1, gz0, gz1 = y0 + .05, y1 - .07, z0 + .16, z0 + .31
P.append(box('gpu_shroud', (gx - .045, gy0, gz0), (gx, gy1, gz1), flat('gpu_shroud', (0.06, 0.06, 0.065), .35, .7), bevel=.006))
P.append(box('gpu_accent', (gx - .046, gy0 + .01, gz1 - .012), (gx + .001, gy1 - .01, gz1 - .006), flat('gpu_accent', (1, 1, 1), .3, emit=(0.55, 0.95, 0.35), estr=2.5)))
for k in range(3):
    fan(pc, (gx + .004, gy0 + .06 + k * (gy1 - gy0 - .12) / 2, (gz0 + gz1) / 2), .048, (0, math.pi / 2, 0), e=0)   # graphics card fans: no RGB
P.append(box('riser', (x0 + .012, gy0 + .05, gz0 + .06), (gx - .045, gy0 + .07, gz0 + .08), M_GREY))
bpy.ops.object.light_add(type='POINT', location=(PCX - .02, PCY, DZ + .36)); il = bpy.context.object
il.data.energy = 22; il.data.color = (0.85, 0.9, 1.0); il.data.shadow_soft_size = .04; P.append(il)
P.append(box('case_strip', (x1 - .03, y0 + .02, z1 - .015), (x1 - .02, y1 - .02, z1 - .009), flat('case_led', (1, 1, 1), .4, emit=(0.9, 0.95, 1.0), estr=12)))
adopt(pc, P)
pv = group((PCX, PCY, 0), -42); pc.parent = pv; pc.location = (-PCX, -PCY, 0)   # glass side turned toward the room

# office chair
def office_chair(loc, rot):
    g = group(loc, rot); Q = []
    for k in range(5):
        a = k * 2 * math.pi / 5
        leg = box('leg', (-.015, 0, .06), (.015, .33, .09), M_ALU, bevel=.008); leg.rotation_euler = (0, 0, a); Q.append(leg)
        Q.append(cyl('caster', (-.31 * math.sin(a), .31 * math.cos(a), .03), .028, .03, M_BLACK, rot=(0, math.pi / 2, a)))
    Q.append(cyl('gas', (0, 0, .25), .025, .34, M_ALU))
    Q.append(box('seat', (-.25, -.25, .42), (.25, .25, .5), M_MESH, bevel=.03))
    back = box('back', (-.23, .22, .55), (.23, .27, 1.15), M_MESH, bevel=.03); back.rotation_euler = (math.radians(-8), 0, 0); Q.append(back)
    Q.append(box('spine', (-.03, .24, .44), (.03, .28, .7), M_BLACK))
    for sx in (-.27, .27):
        Q.append(box('arm_post', (sx - .015, -.05, .5), (sx + .015, .05, .66), M_BLACK))
        Q.append(box('arm_pad', (sx - .04, -.16, .66), (sx + .04, .1, .69), M_BLACK, bevel=.012))
    adopt(g, Q)
office_chair((DC, Y1 - 1.15, 0), 172)
gltf('caged_hanging_light', (DC, Y1 - .5, H - .05), rot_z=0)
for xo in (-.42, .42):
    bpy.ops.object.light_add(type='POINT', location=(DC + xo, Y1 - .5, H - .65)); l = bpy.context.object.data
    l.energy = 45; l.color = (1.0, 0.72, 0.45); l.shadow_soft_size = .03
# framed 911 rear print above the desk: black frame, white mat, a touch of glass
PZ, PW, PH_ = 2.05, 1.2, 0.8
PXC = DC + .06                                    # deliberately not dead-centre over the monitors
box('print_frame', (PXC - PW / 2 - .045, Y1 - .035, PZ - PH_ / 2 - .045), (PXC + PW / 2 + .045, Y1 - .002, PZ + PH_ / 2 + .045), flat('frame_black', (0.012, 0.012, 0.013), 0.5), bevel=.004)
box('print_mat', (PXC - PW / 2, Y1 - .037, PZ - PH_ / 2), (PXC + PW / 2, Y1 - .034, PZ + PH_ / 2), flat('mat_white', (0.78, 0.77, 0.74), 0.9), bevel=0)
pr = plane_img('print911', (PXC, Y1 - .0385, PZ), PW - .16, (PW - .16) / 1.5, image_mat('print911', os.path.join(A, 'print_911_rear.png'), rough=.45))
gl = box('print_glass', (PXC - PW / 2, Y1 - .041, PZ - PH_ / 2), (PXC + PW / 2, Y1 - .0395, PZ + PH_ / 2), M_GLASS, bevel=0)
bpy.ops.object.light_add(type='SPOT', location=(PXC, Y1 - .55, H - .25)); l = bpy.context.object
l.data.energy = 60; l.data.spot_size = math.radians(55); l.data.spot_blend = .6; l.data.color = (1, .8, .6); l.data.shadow_soft_size = .05
l.rotation_euler = (Vector((PXC, Y1, PZ)) - l.location).to_track_quat('-Z', 'Y').to_euler()

# desk life: mug, headphones, notebook, cables
M_CER = flat('mug_ceramic', (0.62, 0.6, 0.55), 0.25)
mug = cyl('mug', (DC - .62, Y1 - .62, DZ + .05), .042, .1, M_CER, verts=40)
bpy.ops.mesh.primitive_torus_add(major_radius=.03, minor_radius=.007, location=(DC - .62 + .047, Y1 - .62, DZ + .055), rotation=(math.pi / 2, 0, 0))
bpy.context.object.data.materials.append(M_CER); bpy.ops.object.shade_smooth()
cyl('coffee', (DC - .62, Y1 - .62, DZ + .092), .037, .004, flat('coffee', (0.03, 0.012, 0.004), 0.05), verts=40)
bpy.ops.mesh.primitive_torus_add(major_radius=.095, minor_radius=.012, location=(DC + .78, Y1 - .55, DZ + .03), rotation=(0, math.radians(78), math.radians(20)))
hp = bpy.context.object; hp.data.materials.append(M_BLACK); bpy.ops.object.shade_smooth()
for k in (-1, 1):
    cyl('ear_cup', (DC + .78 + k * .02, Y1 - .55 + k * .085, DZ + .035), .045, .03, M_BLACK, verts=32, rot=(math.radians(90), 0, math.radians(20)))
nb = box('notebook', (-.105, -.15, 0), (.105, .15, .016), flat('nb_cover', (0.09, 0.08, 0.07), 0.7), bevel=.003)
nb.location = (DC - .95, Y1 - .5, DZ); nb.rotation_euler = (0, 0, math.radians(-11))
box('pen', (DC - .93, Y1 - .52, DZ + .016), (DC - .79, Y1 - .51, DZ + .024), M_ALU, bevel=.003).rotation_euler = (0, 0, math.radians(14))
def cable(pts, r=.0035, mat=M_BLACK):
    cu = bpy.data.curves.new('cable', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 3
    sp = cu.splines.new('NURBS'); sp.points.add(len(pts) - 1)
    for i, p_ in enumerate(pts): sp.points[i].co = (*p_, 1)
    sp.use_endpoint_u = True; sp.order_u = 3
    o = bpy.data.objects.new('cable', cu); sc.collection.objects.link(o); o.data.materials.append(mat); return o
for xo in (-1.1, -.2, .3, 1.1):     # monitor + PC cables dropping behind the desk to a floor strip
    cable([(DC + xo, Y1 - .12, DZ + .01), (DC + xo * .8, Y1 - .05, DZ - .02), (DC + xo * .6 + .1, Y1 - .04, .4), (DC + .5 + xo * .2, Y1 - .12, .01), (DC + .6, Y1 - .3, .01)])
box('power_strip', (DC + .5, Y1 - .36, 0), (DC + .82, Y1 - .3, .04), flat('strip', (0.75, 0.74, 0.72), 0.5), bevel=.006)

# vintage race poster (original artwork) on the concrete wall by the desk
box('frame4', (X0 + .005, 1.04, 1.12), (X0 + .03, 1.8, 2.18), M_STEEL)   # moved beside the shutter: the lens cabinet has this wall
p4 = plane_img('poster4', (X0 + .032, 1.42, 1.65), .7, 1.0, image_mat('poster4.png', os.path.join(A, 'poster4.png')), facing='none')
p4.rotation_euler = (math.pi / 2, 0, math.pi / 2)

# ---------------------------------------------------------------- weight: structure, drums, tyres, stains
def steel_column(x, y):
    box('col_fl1', (x - .1, y - .1, 0), (x + .1, y - .085, H - .36), M_STEEL)
    box('col_fl2', (x - .1, y + .085, 0), (x + .1, y + .1, H - .36), M_STEEL)
    box('col_web', (x - .007, y - .085, 0), (x + .007, y + .085, H - .36), M_STEEL)
    box('col_base', (x - .18, y - .18, 0), (x + .18, y + .18, .02), M_STEEL)
    for dx in (-.13, .13):
        for dy in (-.13, .13):
            cyl('bolt', (x + dx, y + dy, .03), .012, .03, M_ALU, verts=6)
steel_column(-0.2, 2.2); steel_column(3.8, 2.2)
def oil_drum(loc, col, rot=0):
    m = pbr('drum_' + str(loc[0]), 'concrete_floor_worn_001', 1.0, tint=col, rough=(0.35, 0.65), bump=0.3, grime=0.45)
    m.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value = 0.6
    d = cyl('drum', (loc[0], loc[1], .44), .29, .88, m, verts=48)
    for zr in (.03, .3, .58, .85):
        cyl('drum_rib', (loc[0], loc[1], zr), .296, .025, m, verts=48)
    cyl('drum_lid', (loc[0], loc[1], .885), .27, .01, M_STEEL, verts=48)
oil_drum((-1.35, 3.15), (0.42, 0.06, 0.04))
for k in range(4):   # stack of old tyres
    gltf('old_tyre', (3.35, -3.45, .08 + k * .165), rot=(math.pi / 2, 0, k * .7))
gltf('metal_tool_chest', (3.35, 4.05, 0), rot_z=0, scale=1.65)
# oil stains and tyre scuffs on the slab
def stain(name, center, size, seed, dark=0.6):
    bpy.ops.mesh.primitive_plane_add(size=1, location=(center[0], center[1], .0012))
    o = bpy.context.object; o.name = name; o.scale = (size[0], size[1], 1); bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    m, nt, b = new_mat(name); N = nt.nodes; out = N['Material Output']
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 2.2; nz.inputs['Detail'].default_value = 12
    nz.noise_dimensions = '4D'; nz.inputs['W'].default_value = seed
    tc = N.new('ShaderNodeTexCoord'); link(nt, tc.outputs['Object'], nz.inputs['Vector'])
    gr = N.new('ShaderNodeTexGradient'); gr.gradient_type = 'SPHERICAL'; link(nt, tc.outputs['Object'], gr.inputs['Vector'])
    mul = N.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; link(nt, nz.outputs['Fac'], mul.inputs[0]); link(nt, gr.outputs['Fac'], mul.inputs[1])
    mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.12; mr.inputs['From Max'].default_value = 0.4
    mr.inputs['To Max'].default_value = dark; link(nt, mul.outputs[0], mr.inputs['Value'])
    b.inputs['Base Color'].default_value = (0.02, 0.018, 0.015, 1); b.inputs['Roughness'].default_value = 0.15
    tr = N.new('ShaderNodeBsdfTransparent'); mx = N.new('ShaderNodeMixShader')
    link(nt, mr.outputs['Result'], mx.inputs[0]); link(nt, tr.outputs[0], mx.inputs[1]); link(nt, b.outputs[0], mx.inputs[2])
    link(nt, mx.outputs[0], out.inputs['Surface'])
    o.data.materials.append(m); o.visible_shadow = False
    return o
stain('oil1', (CARX - .6, CARY), (3.4, 2.0), 1.3, 0.35)      # light wear only: a collector keeps it clean
stain('drip', (CARX + 1.3, CARY - .1), (.7, .6), 4.1, 0.3)
stain('scuff', (X0 + 1.2, CARY), (2.6, 3.4), 9.9, 0.18)       # tyre path in from the shutter
stain('bench', (0.9, 3.4), (2.4, 1.2), 7.7, 0.2)

# ---------------------------------------------------------------- lounge
LX, LY = 1.4, -0.75                                   # centre of the sitting area
def persian_mat():
    """Rug: the knotted design, a scanned carpet pile on top (normal + fibre tone), soft sheen."""
    m, nt, b = new_mat('persian'); N = nt.nodes
    t = N.new('ShaderNodeTexImage'); t.image = img(os.path.join(A, 'rug_persian.png')); tc = N.new('ShaderNodeTexCoord')
    um = N.new('ShaderNodeMapping'); um.inputs['Scale'].default_value = (1 / 3.2, 1 / 2.2, 1); um.inputs['Location'].default_value = (.5, .5, 0)
    link(nt, tc.outputs['Object'], um.inputs['Vector']); link(nt, um.outputs[0], t.inputs['Vector'])
    hs = N.new('ShaderNodeHueSaturation'); hs.inputs['Value'].default_value = 0.85; hs.inputs['Saturation'].default_value = 0.85
    link(nt, t.outputs['Color'], hs.inputs['Color'])
    pm = N.new('ShaderNodeMapping'); pm.inputs['Scale'].default_value = (1 / .6, 1 / .6, 1)      # carpet scan tile = 0.6 m
    link(nt, tc.outputs['Object'], pm.inputs['Vector'])
    cd_ = N.new('ShaderNodeTexImage'); cd_.image = img(os.path.join(TEX, 'dirty_carpet', 'diff.jpg')); link(nt, pm.outputs[0], cd_.inputs['Vector'])
    bw = N.new('ShaderNodeRGBToBW'); link(nt, cd_.outputs['Color'], bw.inputs[0])
    gain = N.new('ShaderNodeMapRange'); gain.inputs['From Min'].default_value = .15; gain.inputs['From Max'].default_value = .65
    gain.inputs['To Min'].default_value = .72; gain.inputs['To Max'].default_value = 1.12; link(nt, bw.outputs[0], gain.inputs['Value'])
    mul = N.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs[0].default_value = 1
    link(nt, hs.outputs['Color'], mul.inputs[6]); link(nt, gain.outputs[0], mul.inputs[7])
    link(nt, mul.outputs[2], b.inputs['Base Color'])
    n = N.new('ShaderNodeTexImage'); n.image = img(os.path.join(TEX, 'dirty_carpet', 'nor.jpg'), True); link(nt, pm.outputs[0], n.inputs['Vector'])
    nm = N.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 1.6; link(nt, n.outputs['Color'], nm.inputs['Color']); link(nt, nm.outputs['Normal'], b.inputs['Normal'])
    b.inputs['Roughness'].default_value = 0.97; b.inputs['Sheen Weight'].default_value = 0.5; b.inputs['Sheen Roughness'].default_value = 0.35
    try: b.inputs['Specular IOR Level'].default_value = 0.2
    except Exception: pass
    return m
M_RUG = persian_mat()
rug = box('rug', (-1.6, -1.1, 0), (1.6, 1.1, .01), M_RUG, bevel=.003)
rug.location = (LX - .1, LY, .005); rug.rotation_euler = (0, 0, math.radians(3.5))
M_FRINGE = flat('fringe', (0.75, 0.68, 0.55), 0.9)
for side in (-1, 1):            # cotton fringe on the short ends
    for k in range(70):
        yy = -1.08 + k * (2.16 / 69)
        f = box('fringe', (side * 1.6 - (0 if side > 0 else .07), yy - .003, 0), (side * 1.6 + (.07 if side > 0 else 0), yy + .003, .004), M_FRINGE, bevel=0)
        f.parent = rug
gltf('industrial_coffee_table', (LX - .1, LY + .05, 0.01), rot_z=4, scale=0.66)
gltf('mid_century_lounge_chair', (LX - .5, LY + 1.5, 0.01), rot_z=-17)
# tan leather chesterfield (scanned sofa, re-covered with a scanned tan leather)
def tan_sofa(loc, rot):
    root = gltf('sofa_02', loc, rot_z=rot, scale=1.12)
    M_TAN = pbr('tan_leather', 'fabric_leather_02', 0.45, tint=(0.95, 0.72, 0.5), rough=(0.3, 0.6), bump=0.7, box=False, rand=False)
    for o in root.children_recursive:
        for sl in getattr(o, 'material_slots', []):
            if not sl.material: continue
            b = next((n for n in sl.material.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
            if b and b.inputs['Base Color'].links:
                src = b.inputs['Base Color'].links[0].from_node
                lum = sum(src.image.pixels[i] for i in range(0, 4000, 4)) / 1000 if getattr(src, 'image', None) else 0
                if lum < 0.12:   # the black leather, not the wooden feet
                    nt2 = sl.material.node_tree; N2 = nt2.nodes
                    tx = N2.new('ShaderNodeTexImage'); tx.image = img(os.path.join(TEX, 'fabric_leather_02', 'diff.jpg'))
                    uvn = N2.new('ShaderNodeUVMap'); mp2 = N2.new('ShaderNodeMapping'); mp2.inputs['Scale'].default_value = (3, 3, 3)
                    link(nt2, uvn.outputs[0], mp2.inputs['Vector']); link(nt2, mp2.outputs[0], tx.inputs['Vector'])
                    mx2 = N2.new('ShaderNodeMix'); mx2.data_type = 'RGBA'; mx2.blend_type = 'MULTIPLY'; mx2.inputs[0].default_value = 1
                    link(nt2, tx.outputs['Color'], mx2.inputs[6]); mx2.inputs[7].default_value = (0.95, 0.72, 0.52, 1)
                    link(nt2, mx2.outputs[2], b.inputs['Base Color'])
    return root
tan_sofa((X1 - .62, LY + .05, 0), -90)
# beanbags: cloth simulated so they slump like real ones
def beanbag(name, loc, r, mat, rot=0.0, seed=1):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=r, location=(0, 0, r * 1.02))
    o = bpy.context.object; o.name = name
    for v in o.data.vertices:
        v.co.z *= 0.9; v.co.x *= 1.0 + 0.04 * random.Random(seed).uniform(-1, 1)
    bpy.ops.mesh.primitive_plane_add(size=6, location=(0, 0, 0)); fl = bpy.context.object; fl.modifiers.new('col', 'COLLISION')
    for ob_ in bpy.context.selected_objects: ob_.select_set(False)
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    cl = o.modifiers.new('cloth', 'CLOTH'); st = cl.settings
    st.quality = 6; st.mass = 0.6; st.tension_stiffness = 8; st.compression_stiffness = 8; st.shear_stiffness = 5; st.bending_stiffness = 0.6
    st.use_pressure = True; st.uniform_pressure_force = 1.6; st.pressure_factor = 1.0
    st.use_internal_springs = False
    cl.collision_settings.use_self_collision = False; cl.collision_settings.distance_min = 0.008
    cl.point_cache.frame_start = 1; cl.point_cache.frame_end = 45
    for f in range(1, 46): sc.frame_set(f)
    bpy.ops.object.modifier_apply(modifier='cloth')
    bpy.data.objects.remove(fl); sc.frame_set(1)
    # gentle crease detail + smooth surface
    tx = bpy.data.textures.new(name + '_wr', 'CLOUDS'); tx.noise_scale = 0.09 * r
    d = o.modifiers.new('creases', 'DISPLACE'); d.texture = tx; d.strength = 0.012 * r
    o.modifiers.new('sub', 'SUBSURF').levels = 2
    bpy.ops.object.shade_smooth()
    zmin = min(v.co.z for v in o.data.vertices)
    o.location = (loc[0], loc[1], loc[2] - zmin); o.rotation_euler = (0, 0, math.radians(rot))
    o.data.materials.append(mat); return o
M_BEAN1 = pbr('bean_rust', 'rough_linen', 0.35, tint=(0.38, 0.15, 0.07), rough=(0.8, 1.0), bump=1.1)
M_BEAN2 = pbr('bean_leather', 'brown_leather', 0.4, tint=(0.42, 0.32, 0.24), rough=(0.4, 0.65), bump=0.6)
M_BEAN3 = pbr('bean_olive', 'rough_linen', 0.35, tint=(0.24, 0.26, 0.16), rough=(0.85, 1.0), bump=1.1)
for _m in (M_BEAN1, M_BEAN3): _m.node_tree.nodes['Principled BSDF'].inputs['Sheen Weight'].default_value = 0.5
BB = os.path.join(A, 'models', 'beanbags.blend')
def sim_bag(oname, loc, rot, mat):
    with bpy.data.libraries.load(BB) as (src, dst): dst.objects = [oname]
    o = dst.objects[0]; sc.collection.objects.link(o)
    o.data = o.data.copy(); o.data.materials.clear(); o.data.materials.append(mat)
    o.location = loc; o.rotation_euler = (0, 0, math.radians(rot))
    sub = o.modifiers.new('sub', 'SUBSURF'); sub.levels = sub.render_levels = 1
    return o
if os.path.exists(BB):
    sim_bag('bb_lounger_a', (LX - 1.55, LY - .5, 0.008), 168, M_BEAN1)      # facing the sofa across the table
    sim_bag('bb_pear', (LX - 1.2, LY + .8, 0.008), 196, M_BEAN2)                # classic pear-shaped bag
    sim_bag('bb_sack', (LX + .35, LY + 2.05, 0.0), 30, M_BEAN3)
else:
    beanbag('beanbag1', (LX - 1.25, LY - .55, 0.01), 0.52, M_BEAN1, rot=30, seed=1)
    beanbag('beanbag2', (LX - 1.05, LY + .55, 0.01), 0.48, M_BEAN2, rot=-20, seed=2)
    beanbag('beanbag3', (LX + .45, LY - 1.6, 0.01), 0.46, M_BEAN3, rot=80, seed=3)
# books and magazines on the coffee table
ttop = 0.01 + 0.64 * 0.66
zz = ttop
for i, (w, d, h, c) in enumerate(((.32, .25, .03, (.82, .8, .74)), (.29, .23, .028, (.55, .12, .08)), (.27, .21, .022, (.08, .08, .09)), (.24, .18, .035, (.86, .84, .78)))):
    o = box(f'book{i}', (-w / 2, -d / 2, 0), (w / 2, d / 2, h), flat(f'book{i}', c, 0.55), bevel=.002)
    o.location = (LX - .2, LY, zz + h / 2); o.rotation_euler = (0, 0, random.uniform(-.3, .3)); zz += h
mg = box('magazine', (-.105, -.14, 0), (.105, .14, .006), image_mat('mag', os.path.join(A, 'poster4.png')), bevel=0)
mg.location = (LX + .12, LY + .15, ttop + .003); mg.rotation_euler = (0, 0, .5)

# ---------------------------------------------------------------- right wall: plywood section, bike, jersey, shelves
ply_wall('x', X1, -1, -2.0, 2.0, [])
def rod(p1, p2, r, mat, name='rod'):
    p1, p2 = Vector(p1), Vector(p2); d = p2 - p1
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=r, depth=d.length, location=(p1 + p2) / 2)
    o = bpy.context.object; o.name = name; o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    o.data.materials.append(mat); bpy.ops.object.shade_smooth(); return o
def road_bike(loc, rot_z):
    g = group(loc, rot_z); Q = []
    M_FR = flat('bike_frame', (0.42, 0.62, 0.6), 0.25, 0.3); M_FR.node_tree.nodes['Principled BSDF'].inputs['Coat Weight'].default_value = 0.8
    M_TY = flat('tyre_rubber', (0.025, 0.022, 0.02), 0.75); M_RIM = flat('rim', (0.72, 0.72, 0.74), 0.25, 1.0)
    M_BT = flat('bar_tape', (0.5, 0.36, 0.22), 0.8)
    for (wx, wz) in ((0, 0), (1.0, 0)):
        for rr, mm, mn_ in ((.335, M_TY, .013), (.31, M_RIM, .009)):
            bpy.ops.mesh.primitive_torus_add(major_radius=rr, minor_radius=mn_, major_segments=72, minor_segments=10, location=(wx, 0, wz), rotation=(math.pi / 2, 0, 0))
            t_ = bpy.context.object; t_.data.materials.append(mm); bpy.ops.object.shade_smooth(); Q.append(t_)
        Q.append(cyl('hub', (wx, 0, wz), .022, .1, M_RIM, rot=(math.pi / 2, 0, 0)))
        for k in range(28):
            a = k * 2 * math.pi / 28; side = .03 if k % 2 else -.03
            Q.append(rod((wx, side, wz), (wx + .305 * math.cos(a), 0, wz + .305 * math.sin(a)), .0012, M_RIM, 'spoke'))
    BB, SC, HT, HB, FA = (.41, 0, -.07), (.29, 0, .5), (.95, 0, .47), (.92, 0, .32), (1.0, 0, 0)
    for a_, b_, r_ in ((BB, SC, .015), (SC, HT, .013), (BB, HB, .016), (HB, HT, .018), ((0, 0, 0), BB, .01), ((0, 0, 0), SC, .009)):
        Q.append(rod(a_, b_, r_, M_FR, 'tube'))
    for sy in (-.045, .045): Q.append(rod((HB[0], sy * .5, HB[2]), (FA[0], sy, FA[2]), .011, M_FR, 'fork'))
    Q.append(rod(SC, (.26, 0, .66), .011, M_RIM, 'seatpost'))
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.1, location=(.27, 0, .69)); sd = bpy.context.object; sd.scale = (1.35, .5, .22)
    sd.data.materials.append(flat('saddle', (0.05, 0.04, 0.035), .5)); bpy.ops.object.shade_smooth(); Q.append(sd)
    Q.append(rod(HT, (1.0, 0, .58), .012, M_RIM, 'stem'))
    Q.append(rod((1.0, -.2, .58), (1.0, .2, .58), .011, M_BT, 'bar'))
    for sy in (-.2, .2):
        Q.append(rod((1.0, sy, .58), (1.08, sy, .5), .011, M_BT, 'drop')); Q.append(rod((1.08, sy, .5), (1.03, sy, .4), .011, M_BT, 'drop2'))
    Q.append(cyl('chainring', (BB[0], .05, BB[2]), .1, .006, M_RIM, rot=(math.pi / 2, 0, 0)))
    Q.append(rod((BB[0], .06, BB[2]), (BB[0] + .05, .07, BB[2] - .16), .01, M_RIM, 'crank'))
    adopt(g, Q); return g
road_bike((X1 - .25, 1.2, 1.6), -90)          # hung flat on the plywood wall above the sofa
for yy in (1.05, 0.25):                        # wall hooks under the top tube
    box('bike_hook', (X1 - .3, yy - .01, 2.0), (X1, yy + .01, 2.03), M_STEEL)
# framed cycling jersey (shadow box)
box('jersey_box', (X1 - .09, -1.55, 1.25), (X1, -0.75, 2.15), M_BLACK, bevel=.004)
box('jersey_back', (X1 - .091, -1.51, 1.29), (X1 - .085, -0.79, 2.11), flat('felt_grey', (0.18, 0.18, 0.19), .95), bevel=0)
mj, ntj, bj = new_mat('jersey'); Nj = ntj.nodes
tj = Nj.new('ShaderNodeTexImage'); tj.image = img(os.path.join(A, 'jersey.png')); tcj = Nj.new('ShaderNodeTexCoord'); link(ntj, tcj.outputs['UV'], tj.inputs['Vector'])
link(ntj, tj.outputs['Color'], bj.inputs['Base Color']); link(ntj, tj.outputs['Alpha'], bj.inputs['Alpha']); bj.inputs['Roughness'].default_value = 0.85; bj.inputs['Sheen Weight'].default_value = .5
pj = plane_img('jersey', (0, 0, 0), .66, .74, mj, facing='none'); pj.location = (X1 - .095, -1.15, 1.7); pj.rotation_euler = (math.pi / 2, 0, -math.pi / 2)
bx_g = box('jersey_glass', (X1 - .092, -1.53, 1.27), (X1 - .089, -0.77, 2.13), M_GLASS, bevel=0)
# steel shelving with books and boxes, front-right corner
gltf('steel_frame_shelves_02', (X1 - .32, 2.65, 0), rot_z=90)
gltf('steel_frame_shelves_02', (X1 - .32, 3.25, 0), rot_z=90)
for zsh in (0.45, 0.93, 1.41):
    gltf('book_encyclopedia_set_01', (X1 - .35, 2.9, zsh), rot_z=90)
gltf('wall_clock', (X1 - .02, 3.2, 2.5), rot_z=90)
gltf('korean_fire_extinguisher_01', (X0 + .3, 1.05, 0), rot_z=-90)
gltf('metal_jerrycan', (CARX + 2.6, CARY - .85, 0), rot_z=20)
gltf('metal_trash_can', (-0.7, Y0 + .35, 0), rot_z=0)
gltf('leather_cleaner_can', (1.9, Y1 - .3, BH), rot_z=30)
gltf('lubricant_spray', (2.2, Y1 - .25, BH), rot_z=0)
gltf('oil_tin', (-0.7, Y1 - .45, .34), rot_z=10)
gltf('Camera_01', (DC + 1.3, Y1 - .68, DZ), rot_z=200)
gltf('tool_cart', (-1.15, 3.05, 0), rot_z=180)
exec(open(os.path.join(HERE, 'lenscab.py')).read())          # lens & camera display cabinet on the left wall
gltf('potted_plant_02', (X0 + .2, CY + .5, CH), rot_z=-20, scale=.5)   # a small plant on top of it
gltf('potted_plant_02', (3.5, 3.75, 0), rot_z=40, scale=1.5)

# ---------------------------------------------------------------- ceiling: fans + tube lights
gltf('ceiling_fan', (-3.0, -1.0, H), rot_z=10)
gltf('ceiling_fan', (1.3, -1.0, H), rot_z=35)
for yt in (-1.4, 1.6):
    for xt in (X0 + .5, X0 + 3.3, X0 + 6.1, X0 + 8.9 - 1.0):
        box('tube_housing', (xt, yt - .06, H - .07), (xt + 2.3, yt + .06, H), M_WHITE, bevel=.004)
        cyl('tube', (xt + 1.15, yt, H - .085), .016, 2.2, M_TUBE, verts=12, rot=(0, math.pi / 2, 0))
        bpy.ops.object.light_add(type='AREA', location=(xt + 1.15, yt, H - .11)); l = bpy.context.object.data
        l.shape = 'RECTANGLE'; l.size, l.size_y = 2.2, .08; l.energy = 55; l.color = (1.0, 0.9, 0.78)

M_BULB = flat('edison', (1, 0.8, 0.5), 0.2, emit=(1.0, 0.62, 0.3), estr=14)
for (px_, py_, zb) in ((LX - .7, LY + .2, 2.3), (LX - .1, LY + .5, 2.1), (LX + .45, LY + .05, 2.4)):
    cyl('cord', (px_, py_, (H + zb + .1) / 2), .004, H - zb - .1, M_BLACK, verts=8)
    cyl('socket', (px_, py_, zb + .1), .018, .05, M_STEEL, verts=16)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.055, location=(px_, py_, zb)); bb = bpy.context.object
    bb.scale = (1, 1, 1.25); bb.data.materials.append(M_BULB); bpy.ops.object.shade_smooth()
    bpy.ops.object.light_add(type='POINT', location=(px_, py_, zb - .02)); l = bpy.context.object.data
    l.energy = 30; l.color = (1.0, 0.6, 0.3); l.shadow_soft_size = .04

# ---------------------------------------------------------------- light: low sun behind a palm forest
SKY = {'sunrise': dict(hdr='qwantani_sunrise_puresky_4k.hdr', sun_col=(1.0, 0.62, 0.36), energy=24.0, sky=1.25, cool=(0.85, 0.95, 1.18)),
       'sunset':  dict(hdr='qwantani_sunset_puresky_4k.hdr',  sun_col=(1.0, 0.34, 0.11), energy=20.0, sky=0.9,  cool=(1.08, 0.86, 0.72))}[LIGHTING]
SUN_EL, SUN_AZ = 10.0, -160.0    # degrees; azimuth from +x: the sun sits beyond the open shutter
HDRI_SUN_AZ = -36.0              # where the sun is in both qwantani skies
w = sc.world = bpy.data.worlds.new('sky')
try: w.use_nodes = True
except Exception: pass
nt = w.node_tree; N = nt.nodes; bg = N['Background']
env = N.new('ShaderNodeTexEnvironment'); env.image = img(os.path.join(A, SKY['hdr']))
tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping')
mp.inputs['Rotation'].default_value = (0, 0, math.radians(-(SUN_AZ - HDRI_SUN_AZ)))
link(nt, tc.outputs['Generated'], mp.inputs['Vector']); link(nt, mp.outputs[0], env.inputs['Vector'])
# lighting copy: the sky's own sun clipped (the sun lamp does that job) and tinted = sky fill
sep = N.new('ShaderNodeSeparateColor'); com = N.new('ShaderNodeCombineColor'); link(nt, env.outputs[0], sep.inputs[0])
for i, k in enumerate(SKY['cool']):
    mn = N.new('ShaderNodeMath'); mn.operation = 'MINIMUM'; mn.inputs[1].default_value = 4.0
    ml = N.new('ShaderNodeMath'); ml.operation = 'MULTIPLY'; ml.inputs[1].default_value = k
    link(nt, sep.outputs[i], mn.inputs[0]); link(nt, mn.outputs[0], ml.inputs[0]); link(nt, ml.outputs[0], com.inputs[i])
lp = N.new('ShaderNodeLightPath'); mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'
camsky = N.new('ShaderNodeMix'); camsky.data_type = 'RGBA'; camsky.blend_type = 'MULTIPLY'; camsky.inputs[0].default_value = 1
link(nt, env.outputs[0], camsky.inputs[6]); camsky.inputs[7].default_value = (.55, .55, .55, 1)   # seen directly the sky is held back so it doesn't blow out
link(nt, lp.outputs['Is Camera Ray'], mx.inputs[0]); link(nt, com.outputs[0], mx.inputs[6]); link(nt, camsky.outputs[2], mx.inputs[7])
link(nt, mx.outputs[2], bg.inputs['Color']); bg.inputs['Strength'].default_value = SKY['sky']

el, az = math.radians(SUN_EL), math.radians(SUN_AZ)
to_sun = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)))
bpy.ops.object.light_add(type='SUN'); sun = bpy.context.object
sun.rotation_euler = (-to_sun).to_track_quat('-Z', 'Y').to_euler()
sun.data.energy = SKY['energy']; sun.data.angle = math.radians(1.0); sun.data.color = SKY['sun_col']

# ---------------------------------------------------------------- palm forest outside
sys.path.insert(0, HERE)
import palms
PALMS = palms.make_palm_variants(sc, count=6, seed=7)
prng = random.Random(42)
taken = []
def free(x, y, d):
    return all((x - a) ** 2 + (y - b) ** 2 > d * d for a, b in taken)
def inside_lot(x, y, m=1.5):   # the garage (plus margin m) and a clearing in front of the shutter stay empty
    if X0 - m < x < X1 + m and Y0 - m < y < Y1 + m: return True
    if X0 - 5.5 < x < X0 and DOOR[0] - 1.8 < y < DOOR[1] + 1.8: return True
    return False
dc = (DOOR[0] + DOOR[1]) / 2
sx_, sy_ = math.cos(az), math.sin(az)
def in_corridor(x, y, half, t0=-1, t1=1e9):     # the band the low sun travels through to reach the open shutter
    dx, dy = x - X0, y - dc; t = dx * sx_ + dy * sy_
    return t0 < t < t1 and abs(dx * sy_ - dy * sx_) < half + t * .06
for t, off in ((5.5, -1.6), (7.5, .45), (9.5, 2.1), (11.5, -.4), (14, -1.1), (16, 1.6), (19, .2), (22, 1.0), (38, 3.6), (58, -4.2), (75, 3.9)):   # a few trunks in the beam, crowns only clip it
    x, y = X0 + sx_ * t - sy_ * off, dc + sy_ * t + sx_ * off       # palms standing in the sun's path
    taken.append((x, y)); palms.palm_instance(sc, PALMS, (x, y, -.03), prng.uniform(0, 6.3), prng.uniform(.85, 1.2), prng.randrange(6))
tries = 0
while tries < 16000 and len(taken) < 700:
    tries += 1
    r = 4 + 140 * prng.random() ** 1.25; a = prng.uniform(0, 2 * math.pi)
    x, y = (X0 + X1) / 2 + r * math.cos(a), (Y0 + Y1) / 2 + r * math.sin(a)
    if inside_lot(x, y) or not free(x, y, 2.6 + r * .03) or in_corridor(x, y, 4.0, 19, 92): continue
    taken.append((x, y)); palms.palm_instance(sc, PALMS, (x, y, -.03), prng.uniform(0, 6.3), prng.uniform(.8, 1.25), prng.randrange(6))
print('palms', len(taken))
# undergrowth near the garage (instanced scans)
def proto(name):
    """Import a scanned plant pack once; split it into one hidden collection per plant (packs hold several side by side)."""
    root = gltf(name, (0, 0, 0)); bpy.context.view_layer.update()
    groups = {}
    for o in list(root.children_recursive):
        if o.type != 'MESH': continue
        tail = o.name.split('.')[0].rsplit('_', 1)[-1]
        key = tail if len(tail) == 1 else 'all'
        groups.setdefault(key, []).append(o)
    cols = []
    for key, objs in sorted(groups.items()):
        col = bpy.data.collections.new(f'proto_{name}_{key}'); sc.collection.children.link(col)
        pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
        cx_ = sum(p.x for p in pts) / len(pts); cy_ = sum(p.y for p in pts) / len(pts); zmin_ = min(p.z for p in pts)
        for o in objs:
            mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = Matrix.Translation((0, 0, -500)) @ mw
            for c_ in o.users_collection: c_.objects.unlink(o)
            col.objects.link(o)
        col.instance_offset = (cx_, cy_, zmin_ - 500)          # each copy stands on its own base
        bpy.context.view_layer.layer_collection.children[col.name].exclude = True
        cols.append(col)
    return cols
def inst(col, loc, rz, s_):
    e = bpy.data.objects.new('plant', None); e.instance_type = 'COLLECTION'; e.instance_collection = col
    e.location = loc; e.rotation_euler = (0, 0, rz); e.scale = (s_,) * 3; sc.collection.objects.link(e)
UNDER = [(proto('fern_02'), 2.0, .7), (proto('calathea_orbifolia_01'), 2.6, .5), (proto('shrub_03'), 2.5, .6),
         (proto('pachira_aquatica_01'), 2.4, .3), (proto('island_tree_02'), 1.0, .12)]
n_ = 0
for i in range(5200):
    r = 2.5 + 55 * prng.random() ** 1.5; a = prng.uniform(0, 2 * math.pi)
    x, y = X0 - 1 + r * math.cos(a), dc + r * math.sin(a)
    if inside_lot(x, y): continue
    ki = prng.randrange(len(UNDER)); col, sc_, p_ = UNDER[ki]
    if prng.random() > p_: continue
    if inside_lot(x, y, (1.4, 1.1, .8, 2.6, 3.6)[ki]): continue      # no leaves through the walls
    s2 = sc_ * prng.uniform(.7, 1.3)
    if ki >= 3 and in_corridor(x, y, 3.5, -1, 30): continue      # keep tall plants out of the sun's path
    if in_corridor(x, y, 3.0, -1, 12):
        if ki >= 3 or r < 3.5: continue
        s2 = min(s2, 1.0)                                        # only low ground cover in the beam
    inst(prng.choice(col), (x, y, -.03), prng.uniform(0, 6.3), s2); n_ += 1
print('undergrowth', n_)

def portal(loc, size, rot):
    bpy.ops.object.light_add(type='AREA', location=loc, rotation=rot); p = bpy.context.object.data
    p.shape = 'RECTANGLE'; p.size, p.size_y = size
    try: p.cycles.is_portal = True
    except Exception:
        try: p.is_portal = True
        except Exception: pass
if SHUT > .02: portal((X0 - .1, (DOOR[0] + DOOR[1]) / 2, DOOR[3] * SHUT / 2), (DOOR[1] - DOOR[0], DOOR[3] * SHUT), (0, math.pi / 2, 0))
if HAZE:   # faint dust in the air so the sun shows as shafts
    hz = box('haze', (X0 + .02, Y0 + .02, .01), (X1 - .02, Y1 - .02, H - .4), M_GLASS, bevel=0)
    hm, hnt, hb = new_mat('haze'); hnt.nodes.remove(hb)
    hout = next(n for n in hnt.nodes if n.type == 'OUTPUT_MATERIAL')
    vs = hnt.nodes.new('ShaderNodeVolumeScatter'); vs.inputs['Density'].default_value = 0.0022; vs.inputs['Anisotropy'].default_value = 0.55
    link(hnt, vs.outputs[0], hout.inputs['Volume'])
    hz.data.materials.clear(); hz.data.materials.append(hm)
    hm.cycles.volume_sampling = 'MULTIPLE_IMPORTANCE'
    hz.visible_shadow = False; hz.visible_glossy = False; hz.visible_diffuse = False   # beams for the eye only: in reflections the haze turned paint into blotches
for (a, b_, c, d) in WIN_B:
    portal(((a + b_) / 2, Y1 + .06, (c + d) / 2), (b_ - a, d - c), (-math.pi / 2, 0, 0))

# ---------------------------------------------------------------- cameras (level, like a property photographer)
def make_cam(name, loc, target, lens):
    cd = bpy.data.cameras.new(name); c = bpy.data.objects.new(name, cd); sc.collection.objects.link(c)
    c.location = loc; look = Vector(target) - Vector(loc)
    c.rotation_euler = (math.radians(90), 0, math.atan2(-look.x, look.y))
    cd.lens = lens; cd.sensor_width = 36; cd.clip_end = 200
    cd.shift_y = (target[2] - loc[2]) / max(look.length, .1) * (lens / 36)   # keep verticals straight, aim with lens shift
    cd.dof.use_dof = True; cd.dof.focus_distance = look.length * 0.75; cd.dof.aperture_fstop = 2.8
    return c
_lc = [float(v) for v in os.environ.get('LENS_CAM', '1.2,1.75,1.45,.19,2.55,1.28,40').split(',')]
_LC = ((X0 + _lc[0], _lc[1], _lc[2]), (X0 + _lc[3], _lc[4], _lc[5]), _lc[6])   # lens close-up: loc, target (x relative to the wall), focal mm
CAMS = {'wide':    make_cam('cam_wide',    (3.6, -3.7, 1.4), (-2.8, 2.2, 1.2), 24),
        'car':     make_cam('cam_car',     (-0.8, -0.3, 1.0), (-4.2, -2.9, 0.7), 28),
        'desk':    make_cam('cam_desk',    (-1.95, 1.75, 1.42), (-3.95, 4.4, 1.5), 26),
        'beanbag': make_cam('cam_beanbag', (3.1, -3.45, 1.1), (0.5, -0.5, 0.45), 28),
        'forest':  make_cam('cam_forest',  (0.6, 1.9, 1.5), (-8.0, -2.2, 1.25), 28),
        'cabinet': make_cam('cam_cabinet', (X0 + 2.75, 1.45, 1.25), (X0 + .2, 2.7, 1.15), 32),
        'lenses':  make_cam('cam_lenses',  _LC[0], _LC[1], _LC[2])}   # three-quarter view into the open half of the cabinet
CAMS['lenses'].data.dof.focus_distance = (Vector(_LC[1]) - Vector(_LC[0])).length; CAMS['lenses'].data.dof.aperture_fstop = float(os.environ.get('LENS_F', '2.8'))
sc.camera = CAMS['wide']

# ---------------------------------------------------------------- render settings
sc.render.engine = 'CYCLES'
cy = sc.cycles
cy.device = 'CPU'
cy.use_denoising = True
try: cy.denoiser = 'OPENIMAGEDENOISE'
except Exception: pass
cy.max_bounces = 8; cy.diffuse_bounces = 4; cy.glossy_bounces = 4; cy.transmission_bounces = 8; cy.transparent_max_bounces = 16
cy.caustics_reflective = False; cy.caustics_refractive = False
cy.sample_clamp_indirect = 8
try:
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
except Exception as e: print('view', e)
sc.view_settings.exposure = 1.1
ONLY = os.environ.get('CAMS')           # e.g. CAMS=wide,car to render a subset
if ONLY: CAMS = {k: CAMS[k] for k in ONLY.split(',') if k in CAMS}   # in the order asked
if MODE == 'preview':
    sc.render.resolution_x, sc.render.resolution_y = 768, 432; cy.samples = 28
else:
    sc.render.resolution_x, sc.render.resolution_y = 1920, 1080; cy.samples = int(os.environ.get('SAMPLES', '64'))
    cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.015
sc.render.resolution_percentage = 100
BORDER = os.environ.get('BORDER')        # test crops: BORDER=xmin,xmax,ymin,ymax (0..1, y from bottom)
if BORDER:
    bx = [float(v) for v in BORDER.split(',')]
    sc.render.use_border = True; sc.render.use_crop_to_border = True
    sc.render.border_min_x, sc.render.border_max_x, sc.render.border_min_y, sc.render.border_max_y = bx
sc.render.image_settings.file_format = 'PNG'

if os.environ.get('BARCHECK'):   # which cameras can see the shutter's bottom bar where it sits now?
    from bpy_extras.object_utils import world_to_camera_view
    dg = bpy.context.evaluated_depsgraph_get()
    bmn = SBAR.matrix_world @ Vector(SBAR.bound_box[0]); bmx = SBAR.matrix_world @ Vector(SBAR.bound_box[6])
    print('BAR at', tuple(round(v, 2) for v in bmn), tuple(round(v, 2) for v in bmx))
    for cname, c in CAMS.items():
        seen = 0
        for i in range(60):
            pt = Vector((bmn.x + .5 * (bmx.x - bmn.x), bmn.y + (bmx.y - bmn.y) * (i + .5) / 60, bmn.z + .5 * (bmx.z - bmn.z)))
            v = world_to_camera_view(sc, c, pt)
            if not (0 <= v.x <= 1 and 0 <= v.y <= 1 and v.z > 0): continue
            o_ = c.matrix_world.translation; d_ = (pt - o_)
            hit, loc, nrm, idx, ob, mtx = sc.ray_cast(dg, o_, d_.normalized(), distance=d_.length + .05)
            if hit and ob.name.startswith(('shutter_bar', 'shutter_handle')): seen += 1
        print('BARCHECK', cname, seen, '/ 60 points visible')
    raise SystemExit
if MODE == 'rays':      # debug: what stops the sun reaching the floor?
    dg = bpy.context.evaluated_depsgraph_get()
    vl_objs = set(o.name for o in bpy.context.view_layer.objects)
    for o in bpy.data.objects:
        if o.name in vl_objs and o.type in ('MESH', 'EMPTY'):
            p_ = o.matrix_world.translation
            if X0 < p_.x < X1 and Y0 < p_.y < Y1 and any(k in o.name for k in ('fern', 'calathea', 'shrub', 'pachira', 'island', 'plant', 'palm')):
                print('INSIDE', o.name, tuple(round(v, 2) for v in p_), o.instance_collection.name if o.instance_collection else '', o.parent.name if o.parent else '')
    from bpy_extras.view3d_utils import region_2d_to_vector_3d
    cam = CAMS.get('wide') or list(CAMS.values())[0]
    fr = [cam.matrix_world @ v for v in cam.data.view_frame(scene=sc)]   # tr, br, bl, tl
    for (px_, py_) in ((380, 200), (375, 240), (385, 170)):
        u_, v_ = px_ / 768, py_ / 432
        top = fr[3].lerp(fr[0], u_); bot = fr[2].lerp(fr[1], u_); pt = top.lerp(bot, v_)
        d_ = (pt - cam.matrix_world.translation).normalized()
        hit, loc, nrm, idx, ob, mtx = sc.ray_cast(dg, cam.matrix_world.translation, d_)
        print('PIX', px_, py_, ob.name if hit else None, tuple(round(v, 2) for v in loc), ob.parent.name if hit and ob.parent else '', [c.name for c in ob.users_collection] if hit else '')
    nbad = 0
    for e in sc.objects:
        if e.instance_type != 'COLLECTION' or not e.instance_collection or not e.instance_collection.name.startswith('proto_'): continue
        col = e.instance_collection; off = Vector(col.instance_offset)
        for o in col.objects:
            for c in o.bound_box:
                p_ = e.matrix_world @ (o.matrix_world @ Vector(c) - off)
                if X0 - .05 < p_.x < X1 + .05 and Y0 - .05 < p_.y < Y1 + .05 and p_.z < H:
                    nbad += 1; print('POKES IN', e.name, col.name, tuple(round(v, 1) for v in e.location)); break
            else: continue
            break
    print('PLANTS POKING IN:', nbad)
    print('SUN to_sun', tuple(round(v, 3) for v in to_sun), 'lamp -Z', tuple(round(v, 3) for v in (sun.matrix_world.to_3x3() @ Vector((0, 0, -1)))))
    for px in (X0 + .5, X0 + 1.5, X0 + 3, X0 + 5):
        for py in (-3.5, -2.5, -1.5, -.5, .5, 1.5):
            o_ = Vector((px, py, .02))
            for _k in range(6):
                hit, loc, nrm, idx, ob, mtx = sc.ray_cast(dg, o_, to_sun)
                if hit and ob.name.startswith('haze'): o_ = loc + to_sun * .01; continue
                break
            print('RAY', round(px, 1), py, 'blocked by' if hit else 'SUN', ob.name if hit else '', tuple(round(v, 1) for v in loc) if hit else '')
    sys.exit(0)
if MODE == 'blend':
    sc.frame_start, sc.frame_end = 1, 240
    set_shutter(0.0, frame=1); set_shutter(0.0, frame=30); set_shutter(1.0, frame=150)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'garage.blend'), relative_remap=True)
    bpy.ops.file.make_paths_relative(); bpy.ops.wm.save_mainfile()   # textures load from ./assets on any computer
else:
    for cname, c in CAMS.items():
        sc.camera = c
        tag = LIGHTING + ('' if SHUT > .995 else f'_shut{int(round(SHUT * 100)):02d}')
        out = os.path.join(HERE, 'renders', f'garage_{cname}_{tag}_{MODE}' + ('_crop' if BORDER else '') + '.png')
        sc.render.filepath = out
        bpy.ops.render.render(write_still=True)
        print('SAVED', out)
