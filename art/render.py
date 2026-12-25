"""Blender side: blender -b --python art/render.py -- <outdir> <shard> <shards> [filter]
Writes light + id passes per frame; art/pixelize.py turns those into palette sprites."""
import bpy, sys, os
import numpy as np
import xml.etree.ElementTree as ET
from math import radians
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from figures import FIGURES
from geo import rot, V, unit
out, shard, shards, *flt = sys.argv[sys.argv.index('--') + 1:]; shard, shards = int(shard), int(shards)
root = ET.parse(HERE + '/../data/sprites.xml').getroot(); ss = int(root.get('supersample'))
ramps = [r.get('name') for r in ET.parse(HERE + '/../data/palette.xml').getroot()]
views = {v.get('id'): v.attrib for v in root.iter('view')}
byid = {a.get("id"): a for a in root.iter("anim")}
def frames(a):
    """Frames of an animation, following like= and applying the <pose> overrides."""
    own = list(a.iter("f")); base = [dict(f.attrib) for f in own] if own else frames(byid[a.get("like")]); o = a.find("pose")
    if o is None: return base
    return [{**f, **o.attrib} if not own else {**o.attrib, **f} for f in base]
def pose(f):
    p = {}
    for k, v in f.items():
        n = [float(x) for x in v.split(',')]; p[k] = n if len(n) > 1 else n[0]
    return p
jobs = []
for a in root.iter('anim'):
    for t in (a.get('turns') or '0').split():
        for i, f in enumerate(frames(a)): jobs.append((a, float(t), i, pose(f)))
jobs = [j for j in jobs if not flt or any(x in j[0].get('id') for x in flt)][shard::shards]

s = bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
s.render.engine = 'CYCLES'; s.cycles.samples = int(root.get('samples')); s.cycles.use_denoising = False
s.cycles.max_bounces = 1; s.render.threads_mode = 'FIXED'; s.render.threads = 1
s.render.film_transparent = True; s.view_settings.view_transform = 'Raw'; s.cycles.pixel_filter_type = 'BOX'; s.cycles.filter_width = 0.01
s.render.image_settings.file_format = 'OPEN_EXR_MULTILAYER'; s.render.image_settings.color_depth = '32'; s.render.use_persistent_data = False
L = s.view_layers[0]; L.use_pass_object_index = L.use_pass_material_index = L.use_pass_z = True
w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); s.collection.objects.link(cam); s.camera = cam; cam.data.type = 'ORTHO'
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); s.collection.objects.link(sun); sun.data.angle = .12
lamp = bpy.data.objects.new('lamp', bpy.data.lights.new('lamp', 'POINT')); s.collection.objects.link(lamp); lamp.data.shadow_soft_size = .08
mats = {}
def mat(ramp, level):
    idx = ramps.index(ramp) * 8 + (0 if level is None else level + 1) + 8
    if idx not in mats:
        m = bpy.data.materials.new(str(idx)); m.use_nodes = True; m.pass_index = idx; n = m.node_tree.nodes; n.clear()
        o = n.new('ShaderNodeOutputMaterial'); d = n.new('ShaderNodeBsdfDiffuse'); d.inputs[0].default_value = (1, 1, 1, 1)
        m.node_tree.links.new(d.outputs[0], o.inputs[0]); mats[idx] = m
    return mats[idx]
from mathutils import Vector
os.makedirs(out, exist_ok=True)
for a, turn, i, p in jobs:
    v = views[a.get('view')]; W, H, sc = int(v['w']), int(v['h']), float(v['scale']); pitch = radians(float(v['pitch']))
    s.render.resolution_x, s.render.resolution_y = W * ss, H * ss
    w.node_tree.nodes['Background'].inputs[0].default_value = (1, 1, 1, 1); w.node_tree.nodes['Background'].inputs[1].default_value = float(v['ambient'])
    cam.data.ortho_scale = max(W, H) / sc; cd = V(0, -np.cos(pitch), np.sin(pitch)); cu = V(0, np.sin(pitch), np.cos(pitch))
    ctr = V(1, 0, 0) * ((W/2 - float(v['originX'])) / sc) + cu * ((float(v['groundY']) - H/2) / sc)
    cam.location = ctr + cd * 20; cam.rotation_euler = (radians(90) - pitch, 0, 0)
    sun.data.energy = float(v['sun']); sun.rotation_euler = Vector([float(x) for x in v['light'].split()]).to_track_quat('Z', 'Y').to_euler()
    if 'sideYaw' in v and turn in (0, 180):      # profile rows cheat toward the viewer so faces read
        k = 1 if turn == 0 else -1; p['yaw'] = p.get('yaw', 0) - k*float(v['sideYaw']); p['hyaw'] = p.get('hyaw', 0) - k*float(v['sideHead'])
    parts, glow = FIGURES[a.get('figure')](p, bool(v.get('chibi')))
    M = rot('z', turn) @ (np.diag([-1., 1, 1]) if a.get('flip') else np.eye(3))
    objs, names, wts = [], {}, []
    for part in parts:
        me = bpy.data.meshes.new('m'); me.from_pydata((part.verts @ M.T).tolist(), [], part.faces); me.update()
        me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.materials.append(mat(part.ramp, part.level))
        o = bpy.data.objects.new('o', me); s.collection.objects.link(o); names.setdefault(part.name, len(names) + 1); o.pass_index = names[part.name]
        if part.level is not None and part.ramp in ('flame', 'gloom'): o.visible_shadow = o.visible_diffuse = False
        objs.append(o); wts.append((names[part.name], part.weight))
    lamp.hide_render = glow is None
    if glow is not None: lamp.location = M @ (glow + V(0, -.12, 0)); lamp.data.energy = float(v['lantern'])
    name = f"{a.get('id')}@{int(turn)}@{i:02d}"
    s.render.filepath = f'{out}/{name}.exr'; bpy.ops.render.render(write_still=True)
    np.save(f'{out}/{name}.npy', np.array(sorted(dict(wts).items()), float))
    for o in objs: me = o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(me)
