"""Light, air and render settings. setup(scene, width, height, samples, quality) and dust(). All numbers of the look stand here."""
import bpy, math, os, sys
import numpy as np
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE)); import geo
SUN, SUN_COL, SUN_SIZE_DEG = 9.0, (1., .80, .56), .22      # W/m2; a little smaller than the real .53 deg, else thin bars blur away at the machine
SKY, SKY_COL = 3.4, (.70, .84, 1.)                         # radiance of the sky as the room sees it
FILL, FILL_COL = .18, (.92, .95, 1.)                      # very weak light from the far side, keeps shadows readable
VIEW, LOOK, EXPOSURE = 'AgX', 'AgX - Medium High Contrast', .60

def world():
    """sky for camera, reflections and glass only; the lamps W_sky_* light the room"""
    w = bpy.data.worlds.new('W_world'); bpy.context.scene.world = w; w.use_nodes = True; t = w.node_tree; t.nodes.clear(); L = t.links.new
    def n(k, **s):
        x = t.nodes.new('ShaderNode' + k); [setattr(x, a, b) for a, b in s.items()]; return x
    g = n('NewGeometry'); sep = n('SeparateXYZ'); tc = n('TexCoord'); L(tc.outputs['Generated'], sep.inputs[0]); r = n('ValToRGB'); mr = n('MapRange'); mr.inputs[1].default_value = -.1; mr.inputs[2].default_value = .9; L(sep.outputs[2], mr.inputs[0]); L(mr.outputs[0], r.inputs[0])
    e = r.color_ramp.elements; e[0].position = 0; e[0].color = (.42, .40, .37, 1); e[1].position = 1; e[1].color = (.40, .56, .84, 1)
    for p, c in ((.10, (.95, .86, .74, 1)), (.25, (.90, .90, .88, 1)), (.5, (.62, .74, .92, 1))): x = e.new(p); x.color = c
    s = Vector((math.cos(geo.SUN_EL) * math.cos(geo.SUN_AZ), math.cos(geo.SUN_EL) * math.sin(geo.SUN_AZ), math.sin(geo.SUN_EL)))
    d = n('VectorMath', operation='DOT_PRODUCT'); d.inputs[1].default_value = s; L(tc.outputs['Generated'], d.inputs[0]); m = n('MapRange', interpolation_type='SMOOTHSTEP'); m.inputs[1].default_value = .80; m.inputs[2].default_value = 1.; L(d.outputs['Value'], m.inputs[0])
    mx = n('Mix', data_type='RGBA', blend_type='ADD'); L(m.outputs[0], mx.inputs[0]); L(r.outputs[0], mx.inputs[6]); mx.inputs[7].default_value = (1.3, 1.05, .72, 1)
    b = n('Background'); b.inputs[1].default_value = 1.35; L(mx.outputs[2], b.inputs[0]); o = n('OutputWorld'); L(b.outputs[0], o.inputs[0])
    w.cycles.sampling_method = 'NONE'; v = w.cycles_visibility; v.diffuse = False; v.scatter = False; v.camera = v.glossy = v.transmission = True; return w

QUALITY = {  # samples factor, noise limit, diffuse, glossy, transmission, transparent, total
    'preview': (.5, .06, 2, 3, 10, 12, 12), 'film': (1., .02, 3, 5, 16, 24, 18)}
def setup(scene, width=2560, height=1440, samples=96, quality='film'):
    k, noise, d, g, tr, tp, tot = QUALITY[quality]; r = scene.render; r.engine = 'CYCLES'; c = scene.cycles; p = bpy.context.preferences.addons['cycles'].preferences
    p.compute_device_type = 'OPTIX'; p.get_devices()
    for x in p.devices: x.use = x.type == 'OPTIX'
    c.device = 'GPU'; r.resolution_x, r.resolution_y, r.resolution_percentage = width, height, 100; r.fps = geo.FPS; r.fps_base = 1
    c.samples = max(8, int(samples * k)); c.use_adaptive_sampling = True; c.adaptive_threshold = noise; c.adaptive_min_samples = min(24, c.samples); c.use_light_tree = True
    c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; c.denoising_prefilter = 'ACCURATE'; c.denoising_quality = 'HIGH' if quality == 'film' else 'BALANCED'
    if hasattr(c, 'denoising_use_gpu'): c.denoising_use_gpu = True
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, c.transparent_max_bounces, c.volume_bounces = tot, d, g, tr, tp, 0
    c.caustics_reflective = c.caustics_refractive = False; c.blur_glossy = .6; c.sample_clamp_direct = 0; c.sample_clamp_indirect = 6; c.film_exposure = 1; c.use_auto_tile = False; c.seed = 0
    c.pixel_filter_type = 'BLACKMAN_HARRIS'; c.filter_width = 1.5; r.film_transparent = False; r.use_persistent_data = True
    r.use_motion_blur = True; r.motion_blur_shutter = .5; r.motion_blur_position = 'CENTER'; c.rolling_shutter_type = 'NONE'
    v = scene.view_settings; v.view_transform = VIEW; v.look = LOOK; v.exposure = EXPOSURE; v.gamma = 1; scene.display_settings.display_device = 'sRGB'
    i = r.image_settings; i.file_format = 'PNG'; i.color_mode = 'RGB'; i.color_depth = '8'; r.use_compositing = False; r.use_sequencer = False; return scene

def dust(n=2600, seed=3, collection=None):
    """Tiny motes that drift slowly in the room air around the machine, as a point cloud. Every mote keeps its number.
    Its time is the property ["time"] (seconds) of the object W_dust: drive or key it with the film's own clock so that the dust freezes in the slow motion. By default it follows the frame."""
    rng = np.random.default_rng(seed); P = np.zeros((0, 3))
    while len(P) < n:
        q = rng.uniform((-2.6, -2.6, .12), (2.6, 2.6, 2.9), (n, 3)); r = np.hypot(q[:, 0], q[:, 1]); P = np.concatenate([P, q[(r < 2.6) & ~((r < .36) & (q[:, 2] > .86) & (q[:, 2] < 1.14))]])
    P = P[:n]; me = bpy.data.meshes.new('W_dust'); me.from_pydata(P.tolist(), [], []); f = lambda name, kind, a: me.attributes.new(name, kind, 'POINT').data.foreach_set('vector' if 'VEC' in kind else 'value', np.asarray(a, np.float32 if kind != 'INT' else np.int32).ravel())
    f('id', 'INT', np.arange(n)); f('rad', 'FLOAT', np.clip(rng.lognormal(math.log(.00011), .45, n), .00005, .00032)); f('ph', 'FLOAT_VECTOR', rng.uniform(0, 6.28, (n, 3))); f('w', 'FLOAT_VECTOR', rng.uniform(.10, .55, (n, 3))); f('amp', 'FLOAT_VECTOR', rng.uniform(.010, .045, (n, 3)))
    o = bpy.data.objects.new('W_dust', me); (collection or bpy.data.collections.get('Workshop') or bpy.context.scene.collection).objects.link(o)
    m = bpy.data.materials.new('W_dust'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (.75, .70, .62, 1); b.inputs['Roughness'].default_value = 1; b.inputs['Specular IOR Level'].default_value = 0; me.materials.append(m)
    g = bpy.data.node_groups.new('W_dust', 'GeometryNodeTree'); g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N = lambda k, **s: (lambda x: ([setattr(x, a, b) for a, b in s.items()], x)[1])(g.nodes.new(k)); L = g.links.new; i, out = N('NodeGroupInput'), N('NodeGroupOutput')
    def at(name, kind='FLOAT_VECTOR'): x = N('GeometryNodeInputNamedAttribute', data_type=kind); x.inputs[0].default_value = name; return next(s for s in x.outputs if s.enabled)
    def vm(op, a, b): x = N('ShaderNodeVectorMath', operation=op); L(a, x.inputs[0]); L(b, x.inputs[1] if op != 'SCALE' else x.inputs['Scale']); return x.outputs[0]
    s = N('ShaderNodeVectorMath', operation='SINE'); tv = N('ShaderNodeValue'); L(vm('ADD', vm('SCALE', at('w'), tv.outputs[0]), at('ph')), s.inputs[0]); sp = N('GeometryNodeSetPosition'); L(i.outputs[0], sp.inputs[0]); L(vm('MULTIPLY', s.outputs[0], at('amp')), sp.inputs['Offset'])
    mp = N('GeometryNodeMeshToPoints'); L(sp.outputs[0], mp.inputs[0]); L(at('rad', 'FLOAT'), mp.inputs['Radius']); sm = N('GeometryNodeSetMaterial'); sm.inputs['Material'].default_value = m; L(mp.outputs[0], sm.inputs[0]); L(sm.outputs[0], out.inputs[0])
    md = o.modifiers.new('drift', 'NODES'); md.node_group = g; o['time'] = 0.
    fc = tv.outputs[0].driver_add('default_value').driver; v = fc.variables.new(); v.name = 't'; v.targets[0].id = o; v.targets[0].data_path = '["time"]'; fc.expression = 't'
    d2 = o.driver_add('["time"]').driver; d2.expression = f'frame/{geo.FPS}'; o.visible_shadow = False; o.visible_diffuse = o.visible_glossy = False; return o
