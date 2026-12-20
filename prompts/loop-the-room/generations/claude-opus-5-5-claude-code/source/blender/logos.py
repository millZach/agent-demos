# The four logos as real objects: chrome, enamel, moulded plastic, glass, and the game's own track and car. Lit like a small thing in a photo studio, no background.
# usage: blender -b --factory-startup --python blender/logos.py -- [--only a,b] [--width 2000] [--samples 160]      reads work/logos/shapes.json, writes work/logos/<key>.png
import bpy, json, math, os, sys
import numpy as np
from mathutils import Vector, Matrix
arg = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []; opt = lambda n, d: arg[arg.index(n) + 1] if n in arg else d
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); W = os.path.join(HERE, 'work'); data = json.load(open(os.path.join(W, 'logos', 'shapes.json')))
only = opt('--only', ','.join(data)).split(','); width, samples = int(opt('--width', 2000)), int(opt('--samples', 160))

def material(name):
    if name in bpy.data.materials: return bpy.data.materials[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; s = lambda k, v: b.inputs[k].__setattr__('default_value', v)
    def col(h): c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]; return [((x + .055) / 1.055) ** 2.4 if x > .04 else x / 12.92 for x in c] + [1]
    kind, _, which = name.partition('_')
    if kind == 'chrome': s('Base Color', (.93, .94, .95, 1)); s('Metallic', 1); s('Roughness', .045)
    elif kind == 'enamel': s('Base Color', col(dict(red='#b3070c', navy='#0b1a4a', white='#f4efe2', black='#08090b', yellow='#ffb400')[which])); s('Roughness', .25); s('Coat Weight', 1); s('Coat Roughness', .03)
    elif kind == 'plastic': s('Base Color', col(dict(navy='#101c4c', white='#f7f5ef', red='#e01f14', yellow='#ffbe0a', blue='#1763dc', green='#22a836', orange='#ff5a08')[which])); s('Roughness', .28); s('Coat Weight', .5); s('Coat Roughness', .08); s('Subsurface Weight', .12); s('Subsurface Radius', (.06, .03, .02))
    elif kind == 'glass': s('Base Color', (1, 1, 1, 1)); s('Transmission Weight', 1); s('Roughness', .0); s('IOR', 1.5)
    elif kind == 'twist': c = col(['#ff3b1f', '#1f7bff', '#ffc21a'][int(which)]); s('Base Color', c); s('Roughness', .4); s('Emission Color', c); s('Emission Strength', .35)
    elif kind == 'paint': t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(HERE, 'game', 'assets', 'cars.webp')); m.node_tree.links.new(t.outputs[0], b.inputs['Base Color']); s('Roughness', .25); s('Coat Weight', 1); s('Coat Roughness', .03); s('Metallic', .25)
    elif kind == 'toy': a = m.node_tree.nodes.new('ShaderNodeVertexColor'); a.layer_name = 'c'; m.node_tree.links.new(a.outputs[0], b.inputs['Base Color']); s('Roughness', .25); s('Coat Weight', 1); s('Coat Roughness', .04); s('Metallic', .15)
    return m

def link(me, mat, name='o'): o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); o.data.materials.append(material(mat)); return o
def flat(l):
    for rings in l['polys']:
        cu = bpy.data.curves.new('f', 'CURVE'); cu.dimensions = '2D'; cu.fill_mode = 'BOTH'; cu.extrude = max(.001, l['depth'] / 2 - l['bevel']); cu.bevel_depth = l['bevel']; cu.bevel_resolution = 5; cu.offset = -l['bevel']
        for r in rings:
            s = cu.splines.new('POLY'); s.points.add(len(r) - 1); s.points.foreach_set('co', [v for x, y in r for v in (x, y, 0, 1)]); s.use_cyclic_u = True
        o = link(cu, l['mat']); o.location.z = l['z'] + l['depth'] / 2
        for s in cu.splines: s.use_smooth = True
def mesh(v, t, mat, colours=None, smooth=True):
    me = bpy.data.meshes.new('m'); me.from_pydata([tuple(x) for x in v], [], [tuple(int(i) for i in f) for f in t]); o = link(me, mat)
    if colours is not None: a = me.color_attributes.new('c', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.c_[colours, np.ones(len(colours))].astype(np.float32).ravel())
    if smooth: me.shade_smooth()
    return o
def marble(x, y, r, which):
    z = .16 + r * .62; bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=64, radius=r, location=(x, y, z)); o = bpy.context.object; bpy.ops.object.shade_smooth(); o.data.materials.append(material('glass'))
    for k in range(3): # a twist of colour inside
        n = 40; rows = []
        for i in range(n + 1):
            u = i / n * 2 - 1; rad = r * .66 * math.sqrt(max(0, 1 - u * u)); a = u * 2.1 + k * 2.094
            for j in range(9): w = (j / 8 - .5) * 1.15; rows.append((rad * math.cos(a + w), rad * math.sin(a + w) , u * r * .80))
        f = [(i * 9 + j, i * 9 + j + 1, i * 9 + j + 10, i * 9 + j + 9) for i in range(n) for j in range(8)]
        t = mesh(rows, f, f'twist_{(which + k) % 3 if which < 2 else which}'); t.matrix_world = Matrix.Translation((x, y, z)) @ Matrix.Rotation(.9 + which, 4, 'X') @ Matrix.Rotation(.6, 4, 'Y')
def frames(path):
    c = np.array(path); t = np.gradient(c, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; r = np.cross(t, [0, 0, 1.0]); r /= np.linalg.norm(r, axis=1)[:, None]; u = np.cross(r, t); return c, t, r, u
def track(path, half):
    c, t, r, u = frames(path); h = half; prof = [(-h, -.02), (-h, .15), (-h + .035, .165), (-h + .06, .15), (-h + .065, .05), (-h + .10, .04)]
    for k in range(1, 6): x = -h + .10 + (2 * h - .20) * k / 6; prof += [(x - .012, .04), (x, .028), (x + .012, .04)]
    prof += [(h - .10, .04), (h - .065, .05), (h - .06, .15), (h - .035, .165), (h, .15), (h, -.02)]; p = np.array(prof); n = len(p)
    v = (c[:, None] + r[:, None] * p[None, :, :1] + u[:, None] * p[None, :, 1:]).reshape(-1, 3); f = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(c) - 1) for j in range(n)] + [tuple(range(n)), tuple((len(c) - 1) * n + j for j in reversed(range(n)))]
    o = mesh(v, f, 'plastic_orange'); m = o.modifiers.new('e', 'EDGE_SPLIT'); m.split_angle = math.radians(35)
def UVFIX(uv): w, h = bpy.data.images['cars.webp'].size; return np.c_[uv[:, 0] / w, 1 - uv[:, 1] / h] # the blue car is the first picture of the sheet
def car(path, at, scale):
    c, t, r, u = frames(path); i = int(at * (len(c) - 1)); M = np.stack([r[i], u[i], -t[i]], 1) * scale; base = c[i] + u[i] * .05
    def put(name, off=(0, 0, 0), k=(1, 1, 1), mat='toy'):
        z = np.load(os.path.join(W, 'toys', name + '.npz')); q = (z['v'] * np.array(k) + np.array(off)) @ M.T + base; o = mesh(q, z['t'], mat, z['c'])
        if mat == 'paint': uv = o.data.uv_layers.new(name='uv'); at = np.zeros(len(o.data.loops), np.int32); o.data.loops.foreach_get('vertex_index', at); uv.data.foreach_set('uv', UVFIX(z['uv'])[at].astype(np.float32).ravel())
    put('you', mat='paint')
    for x, y, zed, rad in json.load(open(os.path.join(W, 'logos', 'wheels.json'))): put('wheel', (x, y, zed), (rad * (1 if x > 0 else -1), rad, rad))

def studio(key):
    sc = bpy.context.scene; w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; n, L = w.node_tree.nodes, w.node_tree.links; n.clear(); out = n.new('ShaderNodeOutputWorld'); bg = n.new('ShaderNodeBackground'); tc = n.new('ShaderNodeTexCoord'); sep = n.new('ShaderNodeSeparateXYZ'); mp = n.new('ShaderNodeMapRange'); mp.inputs[1].default_value = -1; ra = n.new('ShaderNodeValToRGB')
    L.new(tc.outputs['Generated'], sep.inputs[0]); L.new(sep.outputs['Y'], mp.inputs[0]); L.new(mp.outputs[0], ra.inputs[0]); L.new(ra.outputs[0], bg.inputs[0]); L.new(bg.outputs[0], out.inputs[0]); bg.inputs[1].default_value = 1.0
    e = ra.color_ramp.elements; stops = [(0, (.50, .30, .16)), (.40, (.16, .09, .05)), (.49, (.015, .015, .02)), (.52, (.80, .84, .92)), (.575, (.28, .35, .47)), (.66, (.56, .67, .84)), (.78, (1.1, 1.12, 1.15)), (1, (.30, .50, .85))]
    while len(e) < len(stops): e.new(.5)
    for q, (p, c) in zip(e, stops): q.position = p; q.color = (*c, 1)
    def lamp(loc, size, power, col=(1, 1, 1)): d = bpy.data.lights.new('l', 'AREA'); d.size = size; d.energy = power; d.color = col; o = bpy.data.objects.new('l', d); o.location = loc; o.rotation_euler = (-Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); o.visible_glossy = False; bpy.context.collection.objects.link(o) # lamps light, the sky reflects
    lamp((-6, 7, 9), 5, 1500, (1, .95, .88)); lamp((8, 3, 5), 3, 380, (.8, .9, 1)); lamp((0, -8, 4), 4, 260, (1, .75, .5))
def shoot(key):
    sc = bpy.context.scene; pts = [o.matrix_world @ Vector(c) for o in sc.objects if o.type in ('MESH', 'CURVE') for c in o.bound_box]; lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)]); mid = (lo + hi) / 2; sx, sy = hi.x - lo.x, hi.y - lo.y
    cam = bpy.data.cameras.new('c'); o = bpy.data.objects.new('c', cam); bpy.context.collection.objects.link(o); sc.camera = o; cam.lens = 85; cam.sensor_width = 36; dist = sx * 1.10 * 85 / 36; way = Vector((-.10, -.20, 1)).normalized(); o.location = mid + way * dist; right = Vector((0, 1, 0)).cross(way).normalized(); o.rotation_euler = Matrix((right, way.cross(right), way)).transposed().to_euler()
    sc.render.resolution_x = width; sc.render.resolution_y = int(width * (sy * 1.12 + .25) / (sx * 1.10)); sc.render.film_transparent = True; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'; sc.render.image_settings.color_depth = '16'
    sc.render.engine = 'CYCLES'; pr = bpy.context.preferences.addons['cycles'].preferences
    for kind in ('OPTIX', 'CUDA'):
        try: pr.compute_device_type = kind; pr.get_devices(); [setattr(d, 'use', d.type == kind) for d in pr.devices]; sc.cycles.device = 'GPU'; break
        except Exception: pass
    sc.cycles.samples = samples; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 14; sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.render.filepath = os.path.join(W, 'logos', key + '.png'); bpy.ops.render.render(write_still=True); print('WROTE', key, sc.render.resolution_x, sc.render.resolution_y)
for key in only:
    bpy.ops.wm.read_factory_settings(use_empty=True); d = data[key]
    for l in d['layers']: flat(l)
    for m in d.get('marbles', []): marble(*m)
    if 'track' in d: track(**d['track'])
    if 'car' in d: car(d['track']['path'], **d['car'])
    bpy.context.view_layer.update(); studio(key); shoot(key)
