"""Procedural palm trees for the garage scene (no outside model needed).

make_palm_variants(...) builds a few different palms (ringed curved trunk, a crown of
drooping fronds with V-shaped leaflets, hanging dead fronds, coconuts) as hidden
collections; palm_instance(...) drops a cheap instanced copy anywhere.
"""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix


def _link(nt, a, b): nt.links.new(a, b)


def _mat(name):
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    return m, nt, b


def trunk_material():
    m, nt, b = _mat('palm_trunk'); N = nt.nodes
    tc = N.new('ShaderNodeTexCoord'); oi = N.new('ShaderNodeObjectInfo')
    # rings: leaf scars along the trunk (UV v is metres along the trunk). Kept uneven on purpose:
    # the spacing wobbles and the scars fade in and out in patches, so they never read as a coil.
    wn = N.new('ShaderNodeTexNoise'); wn.inputs['Scale'].default_value = 2.5; wn.inputs['Detail'].default_value = 2
    _link(nt, tc.outputs['UV'], wn.inputs['Vector'])
    wsub = N.new('ShaderNodeVectorMath'); wsub.operation = 'SUBTRACT'; wsub.inputs[1].default_value = (.5, .5, .5)
    _link(nt, wn.outputs['Color'], wsub.inputs[0])
    wsc = N.new('ShaderNodeVectorMath'); wsc.operation = 'SCALE'; wsc.inputs['Scale'].default_value = .09
    _link(nt, wsub.outputs[0], wsc.inputs[0])
    wadd = N.new('ShaderNodeVectorMath'); wadd.operation = 'ADD'
    _link(nt, tc.outputs['UV'], wadd.inputs[0]); _link(nt, wsc.outputs[0], wadd.inputs[1])
    wav = N.new('ShaderNodeTexWave'); wav.wave_type = 'BANDS'; wav.bands_direction = 'Y'
    wav.inputs['Scale'].default_value = 7.0; wav.inputs['Distortion'].default_value = 1.2
    wav.inputs['Detail'].default_value = 2.0; wav.inputs['Detail Scale'].default_value = 1.0
    _link(nt, wadd.outputs[0], wav.inputs['Vector'])
    rr = N.new('ShaderNodeValToRGB'); rr.color_ramp.elements[0].position = .55; rr.color_ramp.elements[1].position = .95
    _link(nt, wav.outputs['Fac'], rr.inputs[0])
    mk = N.new('ShaderNodeTexNoise'); mk.inputs['Scale'].default_value = .9; mk.inputs['Detail'].default_value = 1
    _link(nt, tc.outputs['UV'], mk.inputs['Vector'])
    mkr = N.new('ShaderNodeMapRange'); mkr.inputs['From Min'].default_value = .38; mkr.inputs['From Max'].default_value = .62
    mkr.inputs['To Min'].default_value = .1; mkr.inputs['To Max'].default_value = .75
    _link(nt, mk.outputs['Fac'], mkr.inputs['Value'])
    ring = N.new('ShaderNodeMath'); ring.operation = 'MULTIPLY'
    _link(nt, rr.outputs['Color'], ring.inputs[0]); _link(nt, mkr.outputs[0], ring.inputs[1])
    # long fibres + blotches
    mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (40, 1.2, 1)
    _link(nt, tc.outputs['UV'], mp.inputs['Vector'])
    nf = N.new('ShaderNodeTexNoise'); nf.inputs['Scale'].default_value = 6; nf.inputs['Detail'].default_value = 8
    _link(nt, mp.outputs[0], nf.inputs['Vector'])
    nb = N.new('ShaderNodeTexNoise'); nb.inputs['Scale'].default_value = 1.4; nb.inputs['Detail'].default_value = 4
    _link(nt, tc.outputs['UV'], nb.inputs['Vector'])
    c1 = N.new('ShaderNodeMix'); c1.data_type = 'RGBA'
    c1.inputs[6].default_value = (0.2, 0.18, 0.155, 1); c1.inputs[7].default_value = (0.1, 0.085, 0.07, 1)   # weathered grey-brown bark, darker scars (paler read as concrete)
    _link(nt, ring.outputs[0], c1.inputs[0])
    c2 = N.new('ShaderNodeMix'); c2.data_type = 'RGBA'; c2.blend_type = 'OVERLAY'
    _link(nt, nf.outputs['Fac'], c2.inputs[0]); c2.inputs[0].default_value = .5
    _link(nt, c1.outputs[2], c2.inputs[6]); _link(nt, nb.outputs['Color'], c2.inputs[7])
    c3 = N.new('ShaderNodeMix'); c3.data_type = 'RGBA'; c3.blend_type = 'MULTIPLY'; c3.inputs[0].default_value = .35
    _link(nt, c2.outputs[2], c3.inputs[6]); c3.inputs[7].default_value = (0.75, 0.62, 0.48, 1)
    _link(nt, c3.outputs[2], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = .85
    bm = N.new('ShaderNodeBump'); bm.inputs['Strength'].default_value = .45; bm.inputs['Distance'].default_value = .02
    ad = N.new('ShaderNodeMath'); ad.operation = 'MULTIPLY_ADD'; ad.inputs[1].default_value = .5   # fibres lead, scars follow
    _link(nt, ring.outputs[0], ad.inputs[2]); _link(nt, nf.outputs['Fac'], ad.inputs[0])
    _link(nt, ad.outputs[0], bm.inputs['Height']); _link(nt, bm.outputs[0], b.inputs['Normal'])
    return m


def leaf_material(name, green, tip, trans, rough=.5):
    """Thin palm leaflet: lit from behind it glows (translucent mix). UV u runs base->tip."""
    m, nt, b = _mat(name); N = nt.nodes; out = next(n for n in N if n.type == 'OUTPUT_MATERIAL')
    tc = N.new('ShaderNodeTexCoord'); oi = N.new('ShaderNodeObjectInfo')
    sep = N.new('ShaderNodeSeparateXYZ'); _link(nt, tc.outputs['UV'], sep.inputs[0])
    ns = N.new('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = 3.0; ns.inputs['Detail'].default_value = 3
    _link(nt, tc.outputs['Object'], ns.inputs['Vector'])
    # tips go dry
    t0 = N.new('ShaderNodeMath'); t0.operation = 'MULTIPLY_ADD'; t0.inputs[1].default_value = .35
    _link(nt, ns.outputs['Fac'], t0.inputs[0]); _link(nt, sep.outputs[0], t0.inputs[2])
    rmp = N.new('ShaderNodeMapRange'); rmp.inputs['From Min'].default_value = .98; rmp.inputs['From Max'].default_value = 1.2
    _link(nt, t0.outputs[0], rmp.inputs['Value'])
    mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'
    mx.inputs[6].default_value = (*green, 1); mx.inputs[7].default_value = (*tip, 1)
    _link(nt, rmp.outputs[0], mx.inputs[0])
    # per-tree and per-patch hue/value shift
    hsv = N.new('ShaderNodeHueSaturation'); _link(nt, mx.outputs[2], hsv.inputs['Color'])
    hm = N.new('ShaderNodeMath'); hm.operation = 'MULTIPLY_ADD'; hm.inputs[1].default_value = .06; hm.inputs[2].default_value = .47
    _link(nt, oi.outputs['Random'], hm.inputs[0]); _link(nt, hm.outputs[0], hsv.inputs['Hue'])
    vm = N.new('ShaderNodeMath'); vm.operation = 'MULTIPLY_ADD'; vm.inputs[1].default_value = .5; vm.inputs[2].default_value = .78
    _link(nt, ns.outputs['Fac'], vm.inputs[0]); _link(nt, vm.outputs[0], hsv.inputs['Value'])
    _link(nt, hsv.outputs[0], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough
    try: b.inputs['Specular IOR Level'].default_value = .45
    except Exception: pass
    tr = N.new('ShaderNodeBsdfTranslucent'); _link(nt, hsv.outputs[0], tr.inputs['Color'])
    trm = N.new('ShaderNodeMix'); trm.data_type = 'RGBA'; trm.blend_type = 'MULTIPLY'; trm.inputs[0].default_value = 1
    _link(nt, hsv.outputs[0], trm.inputs[6]); trm.inputs[7].default_value = (1.6, 1.7, .6, 1)
    _link(nt, trm.outputs[2], tr.inputs['Color'])
    ms = N.new('ShaderNodeMixShader'); ms.inputs[0].default_value = trans
    _link(nt, b.outputs[0], ms.inputs[1]); _link(nt, tr.outputs[0], ms.inputs[2])
    _link(nt, ms.outputs[0], out.inputs['Surface'])
    return m


def _frame(t):
    t = t.normalized(); up = Vector((0, 0, 1))
    side = t.cross(up)
    if side.length < 1e-4: side = Vector((0, 1, 0))
    side.normalize(); nrm = side.cross(t).normalized()
    return t, side, nrm


def _add_frond(bm, uv, M, rng, L, elev, droop, leaf_len, mi_leaf, mi_rach, dead=False):
    """One frond in local space (+x out from the crown), transformed by M into the palm."""
    n = 22; pts = []; dirs = []
    p = Vector((0, 0, 0)); pitch = elev
    for i in range(n + 1):
        tt = i / n
        d = Vector((math.cos(pitch), 0, math.sin(pitch)))
        pts.append(p.copy()); dirs.append(d)
        p = p + d * (L / n)
        pitch -= droop / n * (0.4 + 1.8 * tt)
    def at(tt):
        f = tt * n; i = min(int(f), n - 1); a = f - i
        return pts[i].lerp(pts[i + 1], a), dirs[i].lerp(dirs[i + 1], a).normalized()
    # rachis: two crossed tapered ribbons
    for (wv, ) in ((Vector((0, 1, 0)),), (None,)):
        prev = None
        for i in range(n + 1):
            tt = i / n; c, d = at(min(tt, .999)); _, side, nrm = _frame(d)
            w = .035 * (1 - tt) + .004
            vec = side if wv is not None else nrm
            a = bm.verts.new(M @ (c + vec * w)); b_ = bm.verts.new(M @ (c - vec * w))
            if prev:
                f = bm.faces.new((prev[0], prev[1], b_, a)); f.material_index = mi_rach; f.smooth = True
                for lp, (uu, vv) in zip(f.loops, ((tt - 1 / n, 0), (tt - 1 / n, 1), (tt, 1), (tt, 0))): lp[uv].uv = (uu, vv)
            prev = (a, b_)
    # leaflets
    nst = int(46 * (0.85 + .3 * rng.random()))
    for s in range(nst):
        tt = .1 + .88 * s / nst
        c, d = at(tt); _, side, nrm = _frame(d)
        prof = math.sin(math.pi * min(1, tt * .9 + .08)) ** .6
        for k in (-1, 1):
            if rng.random() < (.12 if dead else .035): continue        # torn / missing leaflets
            ll = leaf_len * prof * rng.uniform(.82, 1.12)
            if dead: ll *= .8
            fwd = math.radians(rng.uniform(30, 48))
            keel = rng.uniform(.18, .38) if not dead else -rng.uniform(.9, 1.4)   # V shape up; dead ones fold down
            ldir = (side * k * math.cos(fwd) + d * math.sin(fwd) + nrm * keel).normalized()
            m = 4; w = rng.uniform(.028, .04) * (.6 + .4 * prof)
            base = c + side * k * .01
            q = base; edges = []
            for j in range(m + 1):
                jt = j / m
                dj = (ldir + Vector((0, 0, -(.55 if not dead else 1.2) * jt * jt))).normalized()
                wvec = d - dj * d.dot(dj)
                if wvec.length < 1e-4: wvec = nrm
                wvec.normalize()
                ww = w * (1 - .92 * jt ** 2)
                edges.append((q + wvec * ww, q - wvec * ww, jt))
                q = q + dj * (ll / m)
            prev = None
            for (ea, eb, jt) in edges:
                va = bm.verts.new(M @ ea); vb = bm.verts.new(M @ eb)
                if prev:
                    f = bm.faces.new((prev[0], prev[1], vb, va)); f.material_index = mi_leaf; f.smooth = True
                    j0 = prev[2]
                    for lp, (uu, vv) in zip(f.loops, ((j0, 0), (j0, 1), (jt, 1), (jt, 0))): lp[uv].uv = (uu, vv)
                prev = (va, vb, jt)


def build_palm(name, seed, height, mats):
    rng = random.Random(seed)
    bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap')
    # ---- trunk: curved, tapered, flared base
    lean = rng.uniform(.04, .16); bend = rng.uniform(-.06, .06)
    r0 = rng.uniform(.15, .19); r1 = r0 * rng.uniform(.62, .75)
    nseg = int(height / .07); nr = 20; rings = []
    def centre(t): return Vector((lean * height * t ** 1.6 + bend * height * math.sin(math.pi * t), .25 * bend * height * math.sin(2 * math.pi * t), height * t))
    arc = 0.0; prevc = centre(0)
    for i in range(nseg + 1):
        t = i / nseg; c = centre(t); arc += (c - prevc).length; prevc = c
        tan = (centre(min(1, t + 1e-3)) - centre(max(0, t - 1e-3))).normalized()
        _, s_, n_ = _frame(tan)
        r = r1 + (r0 - r1) * (1 - t) ** 1.5 + .16 * math.exp(-t * height / .35) + .05 * math.exp(-(1 - t) * height / .5)
        ring = []
        for k in range(nr):
            a = 2 * math.pi * k / nr
            rr = r * (1 + .025 * math.sin(3 * a + seed))
            ring.append(bm.verts.new(c + (s_ * math.cos(a) + n_ * math.sin(a)) * rr))
        rings.append((ring, arc))
    for i in range(nseg):
        (ra, va), (rb, vb) = rings[i], rings[i + 1]
        for k in range(nr):
            k2 = (k + 1) % nr
            f = bm.faces.new((ra[k], ra[k2], rb[k2], rb[k])); f.material_index = 0; f.smooth = True
            u0, u1 = k / nr, (k + 1) / nr
            for lp, (uu, vv) in zip(f.loops, ((u0, va), (u1, va), (u1, vb), (u0, vb))): lp[uv].uv = (uu, vv)
    top = centre(1.0)
    # ---- crown: live fronds in two whorls, dead ones hanging below
    nf = rng.randint(15, 20)
    for i in range(nf):
        az = 2 * math.pi * i / nf + rng.uniform(-.15, .15)
        young = i % 3 == 0
        elev = math.radians(rng.uniform(45, 70) if young else rng.uniform(-5, 35))
        L = rng.uniform(2.6, 3.6) * (.85 if young else 1)
        M = Matrix.Translation(top + Vector((0, 0, rng.uniform(-.25, .1)))) @ Matrix.Rotation(az, 4, 'Z') @ Matrix.Rotation(rng.uniform(-.15, .15), 4, 'X')
        _add_frond(bm, uv, M, rng, L, elev, math.radians(rng.uniform(55, 95)), rng.uniform(.7, .95), 1, 2)
    for i in range(rng.randint(3, 7)):
        az = rng.uniform(0, 2 * math.pi)
        M = Matrix.Translation(top + Vector((0, 0, -.35 - rng.uniform(0, .3)))) @ Matrix.Rotation(az, 4, 'Z')
        _add_frond(bm, uv, M, rng, rng.uniform(2.0, 2.8), math.radians(rng.uniform(-80, -60)), math.radians(10), rng.uniform(.5, .7), 3, 3, dead=True)
    # ---- coconuts
    for i in range(rng.randint(3, 9)):
        a = rng.uniform(0, 2 * math.pi); r = rng.uniform(.14, .26)
        pos = top + Vector((math.cos(a) * r, math.sin(a) * r, -.3 - rng.uniform(0, .25)))
        res = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=rng.uniform(.09, .12), matrix=Matrix.Translation(pos))
        for v in res['verts']:
            for f in v.link_faces: f.material_index = 4; f.smooth = True
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for mm in mats: me.materials.append(mm)
    o = bpy.data.objects.new(name, me)
    return o


def make_palm_variants(scene, count=6, seed=7):
    mats = [trunk_material(),
            leaf_material('palm_leaf', (0.07, 0.15, 0.03), (0.42, 0.32, 0.12), .35),
            leaf_material('palm_rachis', (0.22, 0.24, 0.08), (0.4, 0.33, 0.16), .1, rough=.6),
            leaf_material('palm_dead', (0.3, 0.2, 0.1), (0.22, 0.14, 0.07), .2, rough=.8),
            leaf_material('coconut', (0.14, 0.17, 0.05), (0.22, 0.16, 0.06), .02, rough=.55)]
    holder = bpy.data.collections.new('palm_variants'); scene.collection.children.link(holder)
    variants = []
    for i in range(count):
        col = bpy.data.collections.new(f'palm_v{i}'); holder.children.link(col)
        o = build_palm(f'palm_v{i}', seed * 100 + i, height=7.5 + 1.1 * i + random.Random(i).uniform(-.5, .5), mats=mats)
        col.objects.link(o); variants.append(col)
    holder.hide_render = True; holder.hide_viewport = True
    # instances must not inherit the hidden flag: hide via the view layer instead
    holder.hide_render = False
    lc = bpy.context.view_layer.layer_collection.children[holder.name]; lc.exclude = True
    return variants


def palm_instance(scene, variants, loc, rot_z, scale, k):
    e = bpy.data.objects.new('palm', None); e.instance_type = 'COLLECTION'
    e.instance_collection = variants[k % len(variants)]
    e.location = loc; e.rotation_euler = (0, 0, rot_z); e.scale = (scale,) * 3
    scene.collection.objects.link(e); return e
