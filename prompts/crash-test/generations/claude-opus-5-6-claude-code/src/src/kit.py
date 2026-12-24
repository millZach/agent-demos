"""Crash Test helpers for Blender. Import with: import sys; sys.path.insert(0, '/work/crash/src'); from kit import *"""
import bpy, bmesh, math, os, sys, time
import numpy as np
from mathutils import Vector, Matrix, Quaternion, Euler
ROOT = os.environ.get('CRASH', '/work/crash')
# finish name: (colour linear, roughness, metallic, transmission). Give parts these material NAMES; the real shaders come from src/mats.py later
FINISH = dict(paint_red=((.33, .006, .012), .08, 0, 0), paint_white=((.78, .76, .70), .1, 0, 0), chrome=((.82, .82, .84), .03, 1, 0), stainless=((.62, .62, .63), .25, 1, 0),
    window=((.93, .97, .95), 0, 0, 1), headlamp=((.95, .97, 1), .02, 0, 1), lamp_red=((.55, .01, .01), .05, 0, .6), lamp_amber=((.8, .3, .02), .05, 0, .5), lamp_clear=((.9, .9, .9), .05, 0, .7),
    tire=((.018, .018, .019), .55, 0, 0), whitewall=((.68, .66, .62), .5, 0, 0), seal=((.012, .012, .013), .5, 0, 0), chassis=((.02, .02, .022), .4, 0, 0), iron=((.09, .10, .13), .4, .3, 0),
    aluminum=((.62, .63, .65), .3, 1, 0), piston=((.62, .63, .65), .3, 1, 0), brass=((.55, .36, .12), .3, 1, 0), vinyl_white=((.72, .70, .64), .35, 0, 0), vinyl_red=((.26, .012, .016), .35, 0, 0), cloth_dark=((.035, .03, .032), .9, 0, 0),
    dash_red=((.24, .008, .012), .3, 0, 0), steer_white=((.74, .72, .66), .2, 0, 0), carpet=((.10, .008, .01), 1, 0, 0), gauge=((.02, .02, .022), .15, 0, 0), dummy_yellow=((.80, .47, .03), .42, 0, 0),
    dummy_dark=((.03, .03, .03), .5, 0, 0), belt=((.12, .12, .12), .8, 0, 0), sticker_yellow=((.85, .55, .02), .4, 0, 0), sticker_black=((.015, .015, .015), .4, 0, 0), dark=((.008, .008, .008), .9, 0, 0))
def mat(name):
    """quick stand-in material with the right name"""
    m = bpy.data.materials.get(name)
    if m: return m
    c, r, me, tr = FINISH[name]; m = bpy.data.materials.new(name); m.use_nodes = True; b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = r; b.inputs['Metallic'].default_value = me; b.inputs['Transmission Weight'].default_value = tr; b.inputs['IOR'].default_value = 1.45
    if name.startswith('paint'): b.inputs['Coat Weight'].default_value = 1; b.inputs['Coat Roughness'].default_value = .02; b.inputs['Roughness'].default_value = .35
    m.diffuse_color = (*c, 1); return m
def fresh():
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.unit_settings.system = 'METRIC'; return sc
def coll(name, parent=None):
    c = bpy.data.collections.get(name)
    if not c: c = bpy.data.collections.new(name); (parent or bpy.context.scene.collection).children.link(c)
    return c
def mesh(name, verts, faces, smooth=True):
    """fast mesh from arrays. faces: list of index tuples or an (n,3)/(n,4) array"""
    me = bpy.data.meshes.new(name); v = np.asarray(verts, np.float32).reshape(-1, 3)
    if isinstance(faces, np.ndarray): n, k = faces.shape; li = faces.astype(np.int32).ravel(); ls = np.arange(n, dtype=np.int32) * k
    else: n = len(faces); li = np.fromiter((i for f in faces for i in f), np.int32); ls = np.concatenate([[0], np.cumsum([len(f) for f in faces])[:-1]]).astype(np.int32) if n else np.zeros(0, np.int32)
    me.vertices.add(len(v)); me.vertices.foreach_set('co', v.ravel()); me.loops.add(len(li)); me.loops.foreach_set('vertex_index', li); me.polygons.add(n); me.polygons.foreach_set('loop_start', ls)
    me.polygons.foreach_set('use_smooth', np.full(n, smooth)); me.update(calc_edges=True); return me
def part(c, name, me, material, kind, thick=.008, mover='body', group=''):
    """put a finished car part into collection c. kind: 'sheet' (one layer, the outer skin, normals out) or 'solid' (closed). material: finish name or list of names (face material_index picks)"""
    o = bpy.data.objects.new(name, me); c.objects.link(o); me.materials.clear()
    for m in ([material] if isinstance(material, str) else material): me.materials.append(mat(m))
    o['kind'], o['thick'], o['mover'], o['group'] = kind, float(thick), mover, group; return o
def bake(o):
    """apply modifiers and transform: the mesh ends up in car coordinates"""
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); me.transform(o.matrix_world)
    if o.matrix_world.determinant() < 0: me.flip_normals()
    k = dict(o.items()); o.modifiers.clear(); o.parent = None; o.data = me; o.matrix_world = Matrix(); [o.__setitem__(a, b) for a, b in k.items() if a not in o]; return o
def save(c, name):
    """write one collection to parts/<name>.blend (whole file replaced in one step)"""
    p = f'{ROOT}/parts/{name}.blend'; bpy.data.libraries.write(p + '.tmp', {c}, fake_user=True, compress=False); os.replace(p + '.tmp', p); print('saved', p, sum(len(o.data.vertices) for o in c.all_objects if o.type == 'MESH'), 'vertices')
def load(name, parent=None):
    """append parts/<name>.blend; returns its collection"""
    with bpy.data.libraries.load(f'{ROOT}/parts/{name}.blend') as (a, b): b.collections = list(a.collections)
    c = b.collections[0]; (parent or bpy.context.scene.collection).children.link(c); return c
def gpu(spp=48, res=(1280, 720), denoise=True, bounces=8, trans=12):
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices()
    for d in p.devices: d.use = d.type == 'OPTIX'
    sc.cycles.device = 'GPU'; sc.cycles.samples = spp; sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = .02; sc.cycles.use_denoising = denoise
    if denoise: sc.cycles.denoiser = 'OPENIMAGEDENOISE'; sc.cycles.denoising_use_gpu = True
    c = sc.cycles; c.max_bounces = max(bounces, trans); c.diffuse_bounces = 4; c.glossy_bounces = bounces; c.transmission_bounces = trans; c.transparent_max_bounces = 24; c.caustics_reflective = False; c.caustics_refractive = False; c.sample_clamp_indirect = 6
    sc.render.resolution_x, sc.render.resolution_y = res; sc.render.resolution_percentage = 100; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    print('cards:', [d.name for d in p.devices if d.use]); return sc
def studio(floor=True):
    """neutral test light like the crash hall: long bright strips overhead, darker sides, so reflections show every dent"""
    c = coll('STUDIO'); sc = bpy.context.scene; w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.10, .105, .11, 1)
    for i, y in enumerate((-3.2, -1.1, 1.1, 3.2)):
        l = bpy.data.lights.new(f'strip{i}', 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = 12, .55; l.energy = 420; o = bpy.data.objects.new(f'strip{i}', l); c.objects.link(o); o.location = (3, y, 4.6)
    if floor:
        o = bpy.data.objects.new('floor', mesh('floor', [(-20, -20, 0), (26, -20, 0), (26, 20, 0), (-20, 20, 0)], [(0, 1, 2, 3)])); c.objects.link(o); m = bpy.data.materials.new('floor'); m.use_nodes = True; b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value = (.42, .42, .41, 1); b.inputs['Roughness'].default_value = .35; o.data.materials.append(m)
VIEWS = dict(front34=((-4.2, -4.0, 1.25), (2.3, 0, .62), 50), side=((2.86, -11, .9), (2.86, 0, .68), 60), rear34=((9.6, -4.4, 1.35), (3.4, 0, .66), 50), front=((-8.5, 0, .9), (1, 0, .68), 70), rear=((14, 0, 1), (4, 0, .7), 70), top=((2.86, -.01, 12), (2.86, 0, .5), 60),
    high=((-3.0, -4.5, 3.6), (2.4, 0, .5), 45), nose=((-1.6, -1.9, .85), (.35, -.45, .62), 45), fin=((7.2, -2.2, 1.15), (5.0, -.6, .75), 50), hood=((-.6, -1.6, 2.1), (1.3, 0, .8), 35), door=((2.7, -3.0, 1.35), (2.75, 0, .85), 35))
def shot(path, view, res=(1280, 720), spp=48):
    """render one still. view: a name from VIEWS or (camera position, target, lens mm)"""
    sc = bpy.context.scene; p, t, f = VIEWS[view] if isinstance(view, str) else view; cam = sc.camera
    if not cam: cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
    cam.location = p; cam.rotation_euler = (Vector(t) - Vector(p)).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = f; cam.data.clip_start = .02; sc.render.resolution_x, sc.render.resolution_y = res; sc.cycles.samples = spp
    path = path if path.startswith('/') else f'{ROOT}/{path}'; os.makedirs(os.path.dirname(path), exist_ok=True); sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 90; sc.render.filepath = path; t0 = time.time(); bpy.ops.render.render(write_still=True); print(f'shot {path} {time.time() - t0:.1f} s', flush=True)
def rng(*key):
    import zlib; return np.random.default_rng(zlib.crc32(repr(key).encode()))
