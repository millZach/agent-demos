"""env.py - the world of the anime remake.
    import env;  W = env.build_env(scene)          appends share/env.blend, returns handles
    W.slide(near=deg, far=deg, frame=f)            clouds move sideways (degrees)
    W.rings([(x, y, start_seconds, strength), ..]) up to 12 rings on the lake
    W.lake['waves' | 'teal' | 'gold' | 'lines']    value nodes (.outputs[0].default_value, may be keyframed)
    env.place_moon(W.moon, az, el, radius_deg)"""
import bpy, math
from mathutils import Vector
BLEND = '/root/work/anime/share/env.blend'; NR = 12


def place_moon(e, az, el, rad, dist=8300.0, roll=0.0):
    """degrees; az to the right of the sun, rad = half its width in the sky"""
    a, h = math.radians(az), math.radians(el); d = Vector((math.sin(a) * math.cos(h), math.cos(a) * math.cos(h), math.sin(h))); e.location = d * dist
    q = d.to_track_quat('Y', 'Z'); e.rotation_mode = 'QUATERNION'; e.rotation_quaternion = q @ Vector((0, 1, 0)).rotation_difference(Vector((0, 1, 0))); k = dist * math.tan(math.radians(rad)); e.scale = (k, k, k)
    if roll: from mathutils import Quaternion; e.rotation_quaternion = q @ Quaternion((0, 1, 0), math.radians(roll))


class World: pass


def build_env(scene, t0=0.0, fps=24.0):
    """t0: film time in seconds at frame 0 of this scene (waves, rings and dust run on film time)"""
    with bpy.data.libraries.load(BLEND, link=False) as (a, b): b.collections = [c for c in a.collections if c == 'ENV']
    c = b.collections[0]; scene.collection.children.link(c); W = World(); W.collection = c; ob = {o.name.split('.')[0]: o for o in c.all_objects}; W.objects = ob
    W.sky = {k: ob[k] for k in ('sky_base', 'sky_far', 'sky_near', 'sun_disc')}; W.moon = ob['MOON']; W.moon_parts = [o for n, o in ob.items() if n.startswith('moon_')]
    n = ob['lake'].data.materials[0].node_tree.nodes; W.lake = n; W.lake_object = ob['lake']
    d = n['time'].outputs[0].driver_add('default_value').driver; d.type = 'SCRIPTED'; d.expression = f'{t0} + frame / {fps}'
    for k in ('dust', 'birds'):
        if k in ob:
            g = ob[k].modifiers[0].node_group.nodes; W.__dict__[k] = ob[k]
            d = g['time'].outputs[0].driver_add('default_value').driver; d.type = 'SCRIPTED'; d.expression = f'{t0} + frame / {fps}'
    def rings(tab):
        for i in range(NR):
            x, y, s, k = tab[i] if i < len(tab) else (0, 0, 1e6, 0)
            for q, v in (('X', x), ('Y', y), ('Start', s), ('Strength', k)): n[f'r{i:02d}_{q}'].outputs[0].default_value = v
    W.rings = rings
    def slide(near=None, far=None, frame=None):
        for k, v in (('sky_near', near), ('sky_far', far)):
            if v is None: continue
            o = ob[k].data.materials[0].node_tree.nodes['slide'].outputs[0]; o.default_value = v
            if frame is not None: o.keyframe_insert('default_value', frame=frame)
    W.slide = slide
    if scene.world is None: scene.world = bpy.data.worlds.new('w')
    scene.world.use_nodes = True; bg = scene.world.node_tree.nodes.get('Background')
    if bg: bg.inputs[0].default_value = (.85, .42, .28, 1)
    return W
