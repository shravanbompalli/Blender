"""Studio photo of the 911's rear, used as the framed print above the desk."""
import bpy, math, os
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__))
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
bpy.ops.wm.usd_import(filepath=os.path.join(HERE, 'assets', 'models', 'porsche911.usdz'))
def paint(m):
    if not m or not m.node_tree: return
    b = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if not b: return
    for l in list(b.inputs['Base Color'].links): m.node_tree.links.remove(l)
    b.inputs['Base Color'].default_value = (0.36, 0.008, 0.009, 1); b.inputs['Metallic'].default_value = 0.0
    for l in list(b.inputs['Roughness'].links): m.node_tree.links.remove(l)
    b.inputs['Roughness'].default_value = 0.32; b.inputs['Coat Weight'].default_value = 1.0; b.inputs['Coat Roughness'].default_value = 0.02
for o in sc.objects:
    for s in getattr(o, 'material_slots', []):
        if s.material and s.material.name.startswith('body_main'): paint(s.material)
        if s.material and 'invisible' in s.material.name: o.hide_render = True
# seamless dark backdrop
bpy.context.view_layer.update()
tz = min((o.matrix_world @ Vector(c)).z for o in sc.objects if o.type == 'MESH' and any(sl.material and 'tire' in sl.material.name for sl in o.material_slots) for c in o.bound_box)
print('TIRE_Z', tz)
bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, tz)); fl = bpy.context.object
m = bpy.data.materials.new('floor'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
b.inputs['Base Color'].default_value = (0.03, 0.03, 0.032, 1); b.inputs['Roughness'].default_value = 0.3; fl.data.materials.append(m)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.004, 0.004, 0.005, 1)
def soft(loc, size, energy, col=(1, 1, 1)):
    bpy.ops.object.light_add(type='AREA', location=loc); L = bpy.context.object
    L.data.size = size; L.data.energy = energy; L.data.color = col; L.visible_camera = False
    L.rotation_euler = (Vector((0, 0, .5)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
soft((0, 0, 5), 4, 900)                     # overhead strip
soft((-6, 3, 1.5), 2.5, 500, (1, .85, .7))  # warm rim from rear-left
soft((-3, -5, 2), 2, 250, (.8, .9, 1))      # cool kicker
cd = bpy.data.cameras.new('c'); cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); sc.camera = cam
cam.location = (-8.6, 4.2, 1.0); cam.rotation_euler = (Vector((0.2, -0.1, 0.5)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
cd.lens = 70; cd.dof.use_dof = True; cd.dof.focus_distance = 6.7; cd.dof.aperture_fstop = 5.6
sc.render.engine = 'CYCLES'; sc.cycles.samples = 96; sc.cycles.use_denoising = True
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
sc.render.resolution_x, sc.render.resolution_y = 1500, 1000
sc.render.filepath = os.path.join(HERE, 'assets', 'print_911_rear.png'); bpy.ops.render.render(write_still=True); print('PRINT done')
