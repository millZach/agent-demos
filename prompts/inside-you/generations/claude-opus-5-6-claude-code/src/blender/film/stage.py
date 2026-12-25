"""stage.py: camera, light, water, look and picture loop shared by every scene of the film. Used inside Blender.

   A scene is a file film/scene_<name>.py with
       def build(st): ...            # puts everything into the Blender scene once (frame G: 1 unit = 100 nm)
       def at(st, t): ...            # changes what moves, for time t in seconds (called before every picture)
   Draw it:  lead/card.sh blender -b --factory-startup -t 8 --python-exit-code 3 -P film/stage.py -- <name> <first s> <last s> <step in frames> <width> <height> <samples> [out folder]
   FPS=24 (default). Pictures: film/frames/<name>/<frame number>.png; pictures that exist are skipped unless AGAIN=1."""
import sys, os, math, json, importlib, time; import numpy as np, bpy; from mathutils import Vector
HERE = '/root/work/insideyou/film'; sys.path[:0] = [HERE, '/root/work/insideyou/lead']; import look, path
FPS = float(os.environ.get('FPS', 24)); PAL = json.load(open('/root/work/insideyou/lead/palette.json')); S = None
def lerp(x, keys):
    """value between (distance, value) keys, over the logarithm of the distance"""
    k = sorted(keys); return float(np.interp(np.log(x), np.log([a for a, _ in k]), [b for _, b in k]))
# --- things a scene needs ---------------------------------------------------------------------------------------------
def mesh(name, v, f, mats, n=None, m=None, smooth=True):
    """one mesh object; mats: a material or a list, m: material number per face, n: normals per point"""
    q = bpy.data.meshes.new(name); fill(q, v, f, n, m, smooth); [q.materials.append(x) for x in (mats if isinstance(mats, (list, tuple)) else [mats])]; o = bpy.data.objects.new(name, q); S.collection.objects.link(o); return o
def fill(q, v, f, n=None, m=None, smooth=True):
    """(re)fills a mesh: use it in at() to swap the shape of an object for the next picture"""
    q.clear_geometry(); v, f = np.asarray(v, 'f4'), np.asarray(f, 'i4'); q.vertices.add(len(v)); q.vertices.foreach_set('co', v.ravel()); q.loops.add(f.size); q.loops.foreach_set('vertex_index', f.ravel()); q.polygons.add(len(f)); q.polygons.foreach_set('loop_start', np.arange(0, f.size, f.shape[1], dtype='i4'))
    if m is not None: q.polygons.foreach_set('material_index', np.asarray(m, 'i4'))
    q.update(calc_edges=True); q.polygons.foreach_set('use_smooth', np.full(len(f), smooth))
    if n is not None: q.normals_split_custom_set_from_vertices(np.asarray(n, 'f4'))
def crowd(name, a, source):
    """copies of one hidden mesh object at rows x y z qx qy qz qw size; returns the object. Move them with place()."""
    q = bpy.data.meshes.new(name); o = bpy.data.objects.new(name, q); S.collection.objects.link(o); source.hide_render = True; g = bpy.data.node_groups.new(name, 'GeometryNodeTree')
    for io in ('INPUT', 'OUTPUT'): g.interface.new_socket('G', in_out=io, socket_type='NodeSocketGeometry')
    n, l = g.nodes, g.links; i, u, p, b = n.new('NodeGroupInput'), n.new('NodeGroupOutput'), n.new('GeometryNodeInstanceOnPoints'), n.new('GeometryNodeObjectInfo'); b.inputs['Object'].default_value = source; b.inputs['As Instance'].default_value = True
    t, z = n.new('GeometryNodeInputNamedAttribute'), n.new('GeometryNodeInputNamedAttribute'); t.data_type = 'QUATERNION'; t.inputs['Name'].default_value = 'turn'; z.data_type = 'FLOAT'; z.inputs['Name'].default_value = 'size'
    l.new(i.outputs[0], p.inputs['Points']); l.new(b.outputs['Geometry'], p.inputs['Instance']); l.new(t.outputs['Attribute'], p.inputs['Rotation']); l.new(z.outputs['Attribute'], p.inputs['Scale']); l.new(p.outputs[0], u.inputs[0]); place(o, a); o.modifiers.new('g', 'NODES').node_group = g; return o
def place(o, a):
    q, a = o.data, np.asarray(a, 'f4').reshape(-1, 8)
    if len(q.vertices) != len(a): q.clear_geometry(); q.vertices.add(len(a))
    for k, kind in (('turn', 'QUATERNION'), ('size', 'FLOAT')):
        if k not in q.attributes: q.attributes.new(k, kind, 'POINT')
    q.vertices.foreach_set('co', a[:, :3].ravel()); q.attributes['turn'].data.foreach_set('value', a[:, [6, 3, 4, 5]].ravel()); q.attributes['size'].data.foreach_set('value', a[:, 7].copy()); q.update()
def tissue(name, tone, colour, scatter=.3, rough=.38, wet=.5, bump=.3, grain=12., vary=0.0):
    """look.tissue with the approved strong colour: colour is a key of palette.json ('spine.neuron_membrane') or an rgb triple. vary: every copy a little lighter or darker."""
    m = look.tissue(name, tone, scatter * .6, rough, wet * .6, min(1, bump * 1.7), grain); n, l = m.node_tree.nodes, m.node_tree.links; r = next(x for x in n if x.type == 'VALTORGB'); p = next(x for x in n if x.type == 'BSDF_PRINCIPLED'); c = PAL[colour] if isinstance(colour, str) else colour
    e = r.color_ramp.elements; e[0].color = (*[x * .62 for x in c], 1); e[1].color = (*[min(1, x * 1.18) for x in c], 1); p.inputs['Subsurface Radius'].default_value = [.95 * x ** .6 for x in c]; p.inputs['Coat Roughness'].default_value = .28
    if vary: i, q, h = n.new('ShaderNodeObjectInfo'), n.new('ShaderNodeMapRange'), n.new('ShaderNodeHueSaturation'); q.inputs['To Min'].default_value, q.inputs['To Max'].default_value = 1 - vary, 1 + vary * .6; l.new(i.outputs['Random'], q.inputs['Value']); l.new(q.outputs['Result'], h.inputs['Value']); l.new(r.outputs['Color'], h.inputs['Color']); l.new(h.outputs['Color'], p.inputs['Base Color'])
    return m
# --- the shared world -------------------------------------------------------------------------------------------------
def start():
    global S
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.preferences.addon_enable(module='cycles'); S = bpy.context.scene; S.render.fps = int(round(FPS)); S['strong'] = 1; S['own_light'] = 1
    look.scene(size=560, centre=(0, 0, 0), haze=0)                       # makes key, fill, rim and the dark world; moved for every picture
    look.camera((0, -10, 0), (0, 0, 0), path.FOV, 1.0); c = S.camera.data; c.sensor_fit = 'VERTICAL'; c.angle = math.radians(path.FOV); look.glow(); look.grade(1.20); S.view_settings.look = 'AgX - Punchy'
def light(t):
    """camera and lamps for time t. The lamps stand as in the approved pictures: fixed to the view, their distance grows with the frame."""
    q = path.camera(t); d = q['d']; o = S.camera; o.location = q['pos']; o.rotation_mode = 'XYZ'; o.rotation_euler = (Vector(q['target']) - Vector(q['pos'])).to_track_quat('-Z', 'Y').to_euler(); c = o.data; c.clip_start, c.clip_end = d / 400, d * 60
    c.dof.use_dof = True; c.dof.focus_distance = d; c.dof.aperture_fstop = c.lens / 1000 / (q['aperture'] * d); bpy.context.view_layer.update()
    size = d * lerp(d, [(1, .56), (75, .56), (1500, .62), (8000, .62)]); gain = float(os.environ.get('G', 1)) * lerp(d, GAIN); look.detail(q['target'], size, gain); bpy.data.objects['rim2'].data.energy *= lerp(d, [(34, 1), (90, .30), (1200, .35), (8000, .7)]); S.view_settings.exposure = lerp(d, EXPOSURE); return q
GAIN = [(.5, .90), (30, .85), (300, 1.15), (1500, 1.05), (3000, 1.35), (5000, 2.3), (8000, 6.3), (9400, 11)]; EXPOSURE = [(30, 0.0), (1500, .15), (8000, .55), (9400, .7)]
def main():
    a = sys.argv[sys.argv.index('--') + 1:]; name = a[0]; t0, t1 = float(a[1]), float(a[2]); step, w, h, n = (int(x) for x in a[3:7]); out = a[7] if len(a) > 7 else f'{HERE}/frames/{name}'; os.makedirs(out, exist_ok=True)
    me = sys.modules['__main__']; sys.modules['stage'] = me; start(); sc = importlib.import_module('scene_' + name); T = time.time(); sc.build(me); print(f'BUILT {name} in {time.time() - T:.0f} s', flush=True)
    keep = S.view_settings.look; look.settings(w, h, n); S.view_settings.look = keep; look.cards(); S.render.image_settings.color_depth = '8'; S.render.use_motion_blur = os.environ.get('BLUR', '1') == '1'; S.render.motion_blur_shutter = .45; S.render.use_persistent_data = getattr(sc, 'STILL', False)      # only for scenes in which nothing but camera and lamps move
    for f in range(math.ceil(t0 * FPS - 1e-6), math.floor(t1 * FPS + 1e-6) + 1, step):
        p = f'{out}/{f:05d}.png'
        if os.path.exists(p) and not os.environ.get('AGAIN'): continue
        T = time.time(); t = f / FPS; S.frame_set(f); sc.at(me, t); q = light(t)
        for k, dt in ((-1, -.5), (0, 0.), (1, .5)):                        # the camera moves through the open shutter
            v = path.camera(t + dt / FPS); S.camera.location = v['pos']; S.camera.rotation_mode = 'QUATERNION'; S.camera.rotation_quaternion = (Vector(v['target']) - Vector(v['pos'])).to_track_quat('-Z', 'Y'); [S.camera.keyframe_insert(x, frame=f + dt) for x in ('location', 'rotation_quaternion')]
        S.render.filepath = p + '.part.png'; bpy.ops.render.render(write_still=True); os.replace(p + '.part.png', p); S.camera.animation_data_clear(); print(f'PICTURE {name} {f} t {t:.2f} d {q["d"]:.2f} {time.time() - T:.1f} s', flush=True)
if __name__ == '__main__' and '--' in sys.argv: main()
