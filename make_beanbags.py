"""Simulate slumped fabric bean bags once and save them to assets/models/beanbags.blend.

Each bag starts as a soft, under-filled fabric box. Gravity drops it against a hidden
lean board while a hidden 'person' sphere presses a seat into it, so it ends with a
backrest, a seat dent and real cloth folds. garage.py appends the finished meshes.
"""
import bpy, math, random, os
from mathutils import Vector

MASS, PF = float(os.environ.get("BB_MASS", ".06")), float(os.environ.get("BB_PF", "6"))
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets', 'models', 'beanbags.blend')
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.frame_start, sc.frame_end = 1, 90


def collider(o, thick=.02):
    m = o.modifiers.new('col', 'COLLISION'); o.collision.thickness_outer = thick; o.collision.cloth_friction = 12


def bag(name, size, lean_deg, seat, seed, pressure=0.9, frames=80, taper=0.0):
    rng = random.Random(seed)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, size[2] / 2 + .25))
    o = bpy.context.object; o.name = name; o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.subdivide(number_cuts=26); bpy.ops.object.mode_set(mode='OBJECT')
    # rounded pillow corners before the sim
    for v in o.data.vertices:
        c = v.co; c.x *= 1 - .12 * (2 * abs(c.z) / size[2]) ** 2
        c.y *= 1 - .12 * (2 * abs(c.z) / size[2]) ** 2
        k_ = 1 - taper * max(0.0, c.z / size[2] + .5) ** 1.5; c.x *= k_; c.y *= k_         # pear: narrower towards the top
        c.x += rng.uniform(-.002, .002); c.y += rng.uniform(-.002, .002)
    a = math.radians(lean_deg + 12); x0 = -size[0] * .28           # ramp foot
    o.rotation_euler = (0, math.radians(lean_deg), 0); o.location = (0, 0, .75)
    bpy.ops.mesh.primitive_plane_add(size=8); fl = bpy.context.object; collider(fl)
    bpy.ops.mesh.primitive_plane_add(size=3, location=(x0 - 1.0 * math.cos(a), 0, 1.0 * math.sin(a)), rotation=(0, a, 0))
    board = bpy.context.object; collider(board)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=seat[2], location=(seat[0], seat[1], 1.6)); sit = bpy.context.object; collider(sit, .01)
    sit.keyframe_insert('location', frame=1)
    sit.location.z = seat[3]; sit.keyframe_insert('location', frame=int(frames * .55))
    sit.keyframe_insert('location', frame=int(frames * .7))
    sit.location.z = 3.5; sit.keyframe_insert('location', frame=frames)
    for ob_ in bpy.context.selected_objects: ob_.select_set(False)
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    cl = o.modifiers.new('cloth', 'CLOTH'); st = cl.settings
    st.quality = 7; st.mass = MASS; st.air_damping = 2
    st.tension_stiffness = 18; st.compression_stiffness = 18; st.shear_stiffness = 8; st.bending_stiffness = .25
    st.use_pressure = True; st.uniform_pressure_force = pressure * .3; st.pressure_factor = PF
    st.target_volume = .82 * size[0] * size[1] * size[2]          # bead-filled: keeps its volume, not inflated
    st.shrink_min = 0.0
    cs = cl.collision_settings; cs.use_self_collision = True; cs.self_distance_min = .006; cs.distance_min = .006; cs.collision_quality = 3
    cl.point_cache.frame_start = 1; cl.point_cache.frame_end = frames
    for f in range(1, frames + 1): sc.frame_set(f)
    bpy.ops.object.modifier_apply(modifier='cloth')
    for x in (fl, board, sit): bpy.data.objects.remove(x)
    sc.frame_set(1)
    # sit it on z=0, centre it
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    vs = [v.co for v in o.data.vertices]
    zmin = min(v.z for v in vs); cx = sum(v.x for v in vs) / len(vs); cy = sum(v.y for v in vs) / len(vs)
    for v in o.data.vertices: v.co -= Vector((cx, cy, zmin))
    bpy.ops.object.shade_smooth()
    print(name, [round(d, 2) for d in o.dimensions])
    return o


# lounger slab bags (seat dent + backrest) and a classic round sack
b1 = bag('bb_lounger_a', (1.4, 1.0, 0.5), 30, (.15, .0, .33, .62), 1, pressure=2, frames=100)
b1.location = (0, 0, 0)
b2 = bag('bb_lounger_b', (1.3, .95, 0.46), 24, (.1, .06, .31, .6), 2, pressure=1.5, frames=100)
b2.location = (3, 0, 0)
b3 = bag('bb_sack', (0.85, 0.85, 0.8), 10, (0.05, .0, .27, .78), 3, pressure=2.5, frames=100)
b3.location = (6, 0, 0)
b4 = bag('bb_pear', (0.95, 0.95, 1.0), 6, (0.08, .0, .28, .72), 4, pressure=2.2, frames=100, taper=.45)
b4.location = (9, 0, 0)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print('saved', OUT)
