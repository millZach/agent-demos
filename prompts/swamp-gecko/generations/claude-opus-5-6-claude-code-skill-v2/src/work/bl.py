"""Shared Blender helpers: mesh from arrays, clay render rig, Cycles on the GPU."""
import bpy, sys, math, os, numpy as np
from mathutils import Vector, Matrix
ROOT = '/path/to/gecko'
def args(): return sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
def wipe():
    bpy.ops.wm.read_factory_settings(use_empty=True)
def mesh_from(name, v, faces, smooth=True, col=None):
    me = bpy.data.meshes.new(name)
    if isinstance(faces, np.ndarray):
        n, k = faces.shape
        me.vertices.add(len(v)); me.vertices.foreach_set('co', np.asarray(v, np.float32).ravel())
        me.loops.add(n * k); me.loops.foreach_set('vertex_index', faces.astype(np.int32).ravel())
        me.polygons.add(n); me.polygons.foreach_set('loop_start', np.arange(0, n * k, k, dtype=np.int32))
        me.update(calc_edges=True)
    else:
        me.from_pydata([tuple(x) for x in v], [], [tuple(int(i) for i in f) for f in faces]); me.update()
    me.validate()
    if smooth: me.shade_smooth()
    ob = bpy.data.objects.new(name, me); (col or bpy.context.scene.collection).objects.link(ob)
    return ob
def verts(me):
    a = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', a); return a.reshape(-1, 3).astype(float)
def clay(name, col=(.55, .53, .50), rough=.55, spec=.4):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Specular IOR Level'].default_value = spec
    return m
def gpu():
    p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.refresh_devices()
    for d in p.devices: d.use = d.type == 'OPTIX'
def studio(res=(900, 700), samples=48, ground=True, world=(.42, .45, .48), strength=.55):
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; gpu(); sc.cycles.device = 'GPU'
    sc.cycles.samples = samples; sc.cycles.use_denoising = True; sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.image_settings.file_format = 'PNG'; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (*world, 1); w.node_tree.nodes['Background'].inputs[1].default_value = strength
    def area(n, loc, e, size, col=(1, 1, 1)):
        l = bpy.data.lights.new(n, 'AREA'); l.energy = e; l.size = size; l.color = col
        o = bpy.data.objects.new(n, l); sc.collection.objects.link(o); o.location = loc
        o.rotation_euler = (Vector((0, -.1, .2)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
    area('key', (1.4, -1.9, 1.9), 42, .9, (1, .96, .90)); area('fill', (-2.0, -1.2, 1.0), 14, 1.6, (.85, .93, 1)); area('rim', (-.8, 2.0, 1.6), 34, .8, (1, 1, .95))
    if ground:
        g = mesh_from('ground', [(-4, -4, 0), (4, -4, 0), (4, 4, 0), (-4, 4, 0)], [(0, 1, 2, 3)]); g.data.materials.append(clay('gr', (.30, .31, .30), .9, .1))
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
    return sc
VIEWS = {'front': (0, 6, (0,-.1,.2), 2.4), 'side': (90, 4, (0,.09,.2), 3.3), 'back': (180, 12), 'top': (0, 89, (0,.09,.2), 3.6), 'tq': (38, 16), 'tqb': (150, 26), 'low': (22, -2), 'game': (160, 30)}
def shoot(path, yaw, elev, target=(0, .1, .19), dist=2.6, lens=70, ortho=None):
    """yaw 0 = looking at the face, 90 = character's left side"""
    sc = bpy.context.scene; c = sc.camera; y, e = math.radians(yaw), math.radians(elev); t = Vector(target)
    c.location = t + dist * Vector((math.sin(y) * math.cos(e), -math.cos(y) * math.cos(e), math.sin(e)))
    c.rotation_euler = (t - c.location).to_track_quat('-Z', 'Y').to_euler(); c.data.lens = lens
    c.data.type = 'ORTHO' if ortho else 'PERSP'
    if ortho: c.data.ortho_scale = ortho
    sc.render.filepath = path; bpy.ops.render.render(write_still=True)
