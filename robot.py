# "Fixer" robot (user's model), repainted in the car's red, working on the 911's rear engine lid.
# Run inside garage.py's namespace after the car is placed: exec(open('robot.py').read()).
RB = os.path.join(A, 'models', 'robot_in')
RT = os.path.join(RB, 'textures')
_before = set(bpy.data.objects)
bpy.ops.import_scene.fbx(filepath=os.path.join(RB, 'source', 'Fixer.fbx'))
ROBOT = [o for o in bpy.data.objects if o not in _before]

def robot_mat(m, part):
    """Rebuild the material from its texture set. Red panels (picked by hue) become the car's clearcoat red; metal, rubber, decals stay."""
    nt = m.node_tree; N = nt.nodes
    for n in list(N): N.remove(n)
    out = N.new('ShaderNodeOutputMaterial'); b = N.new('ShaderNodeBsdfPrincipled'); link(nt, b.outputs[0], out.inputs[0])
    tc = N.new('ShaderNodeTexCoord')
    def tx(f, data):
        t = N.new('ShaderNodeTexImage'); t.image = img(os.path.join(RT, f), data); link(nt, tc.outputs['UV'], t.inputs['Vector']); return t
    alb = tx('Fixer_A_t.png' if part == 'A' else 'Fixer_B_t_Lagst.png', False)
    met = tx('Fixer_%s_m.png' % part, True); rgh = tx('Fixer_%s_r.png' % part, True); nor = tx('Fixer_%s_n.png' % part, True)
    hsv = N.new('ShaderNodeSeparateColor'); hsv.mode = 'HSV'; link(nt, alb.outputs['Color'], hsv.inputs[0])
    def mth(op, a, v, clamp=False):
        o = N.new('ShaderNodeMath'); o.operation = op; o.use_clamp = clamp
        link(nt, a, o.inputs[0]); o.inputs[1].default_value = v; return o.outputs[0]
    hue = mth('MINIMUM', hsv.outputs[0], 1.0)                       # red sits at both ends of the hue circle
    hd = N.new('ShaderNodeMath'); hd.operation = 'MINIMUM'; link(nt, hue, hd.inputs[0])
    link(nt, mth('SUBTRACT', mth('MULTIPLY', hue, -1.0), -1.0), hd.inputs[1])     # distance to red = min(h, 1-h)
    red_h = mth('LESS_THAN', hd.outputs[0], 0.05)
    red_s = N.new('ShaderNodeMapRange'); red_s.inputs['From Min'].default_value = .3; red_s.inputs['From Max'].default_value = .45
    link(nt, hsv.outputs[1], red_s.inputs['Value'])
    mask = N.new('ShaderNodeMath'); mask.operation = 'MULTIPLY'; link(nt, red_h, mask.inputs[0]); link(nt, red_s.outputs[0], mask.inputs[1])
    # car red, keeping the texture's light/dark variation (wear, grime, panel edges)
    shade = N.new('ShaderNodeMapRange'); shade.inputs['From Min'].default_value = .08; shade.inputs['From Max'].default_value = .45
    shade.inputs['To Min'].default_value = .45; shade.inputs['To Max'].default_value = 1.15; link(nt, hsv.outputs[2], shade.inputs['Value'])
    paint = N.new('ShaderNodeMix'); paint.data_type = 'RGBA'; paint.blend_type = 'MULTIPLY'; paint.inputs[0].default_value = 1.0
    paint.inputs[6].default_value = (0.36, 0.008, 0.009, 1); link(nt, shade.outputs[0], paint.inputs[7])
    col = N.new('ShaderNodeMix'); col.data_type = 'RGBA'; link(nt, mask.outputs[0], col.inputs[0])
    link(nt, alb.outputs['Color'], col.inputs[6]); link(nt, paint.outputs[2], col.inputs[7]); link(nt, col.outputs[2], b.inputs['Base Color'])
    mt = N.new('ShaderNodeMix'); link(nt, mask.outputs[0], mt.inputs[0]); link(nt, met.outputs['Color'], mt.inputs[2]); mt.inputs[3].default_value = 0.0
    link(nt, mt.outputs[0], b.inputs['Metallic'])
    rr = N.new('ShaderNodeMix'); link(nt, mask.outputs[0], rr.inputs[0]); link(nt, rgh.outputs['Color'], rr.inputs[2]); rr.inputs[3].default_value = 0.32
    link(nt, rr.outputs[0], b.inputs['Roughness'])
    link(nt, mask.outputs[0], b.inputs['Coat Weight']); b.inputs['Coat Roughness'].default_value = 0.05
    nm = N.new('ShaderNodeNormalMap'); link(nt, nor.outputs['Color'], nm.inputs['Color']); link(nt, nm.outputs['Normal'], b.inputs['Normal'])
    if part == 'B' and os.path.exists(os.path.join(RT, 'Fixer_B_e.png')):
        em = tx('Fixer_B_e.png', False); link(nt, em.outputs['Color'], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 2.0
def face_mat(m):
    nt = m.node_tree; N = nt.nodes
    for n in list(N): N.remove(n)
    out = N.new('ShaderNodeOutputMaterial'); b = N.new('ShaderNodeBsdfPrincipled'); tc = N.new('ShaderNodeTexCoord')
    def tx(f):
        t = N.new('ShaderNodeTexImage'); t.image = img(os.path.join(RT, f)); link(nt, tc.outputs['UV'], t.inputs['Vector']); return t
    link(nt, tx('Glass_Color.png').outputs['Color'], b.inputs['Base Color'])
    link(nt, tx('Glass_Emission.png').outputs['Color'], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 3.0
    b.inputs['Roughness'].default_value = 0.05; b.inputs['Coat Weight'].default_value = 1.0
    link(nt, b.outputs[0], out.inputs[0])
done = set()
for o in ROBOT:
    if o.type != 'MESH': continue
    for sl in o.material_slots:
        m = sl.material
        if not m or m.name in done: continue
        done.add(m.name)
        if 'Glass' in m.name: face_mat(m)
        elif m.name.endswith('A'): robot_mat(m, 'A')
        else: robot_mat(m, 'B')
# place: behind the car, facing it (its front is +y), the tool arm reaching over the rear engine lid
rroot = bpy.data.objects.new('robot_root', None); sc.collection.objects.link(rroot)
for o in ROBOT:
    if o.parent is None: o.parent = rroot
RX, RY = CARX + 2.75, CARY - .25
rroot.location = (RX, RY, 0); rroot.rotation_euler = (0, 0, math.radians(100))
print('ROBOT placed at', RX, RY)
