"""Shared look for Inside You. Usage inside Blender:
   import sys; sys.path.insert(0, '/root/work/insideyou/lead'); import look
   look.scene(size=8.0); m = look.tissue('membrane', 'ivory'); look.render('/path.png', 1600, 1000, 96)"""
import bpy, math
from mathutils import Vector

# Scene-linear base colour and the colour light takes inside the material.
TONES = {
    'ivory': ((0.62, 0.52, 0.39), (0.80, 0.45, 0.24)),
    'amber': ((0.44, 0.285, 0.145), (0.74, 0.40, 0.19)),
    'rose':  ((0.50, 0.335, 0.285), (0.74, 0.36, 0.26)),
    'liver': ((0.20, 0.105, 0.075), (0.52, 0.20, 0.12)),
    'grey':  ((0.36, 0.35, 0.33), (0.50, 0.42, 0.34)),
    'bone':  ((0.70, 0.64, 0.54), (0.80, 0.58, 0.38)),
}

def tissue(name, tone, scatter=0.35, rough=0.38, wet=0.5, bump=0.25, grain=6.0):
    """Wet translucent tissue. scatter: depth of light in units. grain: bumps per unit."""
    base, inner = TONES[tone]
    m = bpy.data.materials.new(name); m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    p = next(x for x in n if x.type == 'BSDF_PRINCIPLED')
    geo = n.new('ShaderNodeTexCoord')
    big = n.new('ShaderNodeTexNoise'); big.inputs['Scale'].default_value = grain * 0.12; big.inputs['Detail'].default_value = 5
    small = n.new('ShaderNodeTexNoise'); small.inputs['Scale'].default_value = grain; small.inputs['Detail'].default_value = 6
    for t in (big, small): l.new(geo.outputs['Object'], t.inputs['Vector'])
    ramp = n.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.32, 0.70
    ramp.color_ramp.elements[0].color = (*[c * 0.62 for c in base], 1)
    ramp.color_ramp.elements[1].color = (*[min(1, c * 1.18) for c in base], 1)
    l.new(big.outputs['Fac'], ramp.inputs['Fac']); l.new(ramp.outputs['Color'], p.inputs['Base Color'])
    p.inputs['Subsurface Weight'].default_value = 0.85
    p.inputs['Subsurface Radius'].default_value = inner
    p.inputs['Subsurface Scale'].default_value = scatter
    p.inputs['Roughness'].default_value = rough
    p.inputs['Coat Weight'].default_value = wet
    p.inputs['Coat Roughness'].default_value = 0.20
    p.inputs['Coat IOR'].default_value = 1.38
    b = n.new('ShaderNodeBump'); b.inputs['Strength'].default_value = bump; b.inputs['Distance'].default_value = 0.35 / grain
    l.new(small.outputs['Fac'], b.inputs['Height']); l.new(b.outputs['Normal'], p.inputs['Normal'])
    return m

def _area(name, where, target, size, watts, colour, fog=1.0):
    d = bpy.data.lights.new(name, 'AREA'); d.shape = 'DISK'; d.size = size; d.energy = watts; d.color = colour
    o = bpy.data.objects.new(name, d); o.location = where
    o.rotation_euler = (Vector(target) - Vector(where)).to_track_quat('-Z', 'Y').to_euler()
    o.visible_camera = False; o.visible_volume_scatter = fog > 0  # fog 0: the lamp does not light the fluid
    bpy.context.scene.collection.objects.link(o); return o

def scene(size, centre=(0, 0, 0), haze=0.15):
    """One key from behind and above that shines through, a weak warm fill, cloudy dark fluid. size: width of the subject in units."""
    s = bpy.context.scene; c = Vector(centre); k = size * size
    _area('key', c + Vector((-0.9, 1.1, 1.3)) * size, c, size * 0.9, 95 * k, (1.0, 0.90, 0.76), 0.30)
    _area('fill', c + Vector((1.3, -1.5, 0.3)) * size, c, size * 2.0, 14 * k, (0.80, 0.88, 1.0), 0.0)
    _area('rim', c + Vector((1.4, 1.0, -0.5)) * size, c, size * 0.5, 26 * k, (1.0, 0.78, 0.60), 0.0)
    w = bpy.data.worlds.new('fluid'); s.world = w; w.use_nodes = True
    b = next(x for x in w.node_tree.nodes if x.type == 'BACKGROUND')
    b.inputs[0].default_value = (0.010, 0.0085, 0.0075, 1); b.inputs[1].default_value = 1.0
    if haze > 0:
        bpy.ops.mesh.primitive_cube_add(size=size * 9, location=c); box = bpy.context.object; box.name = 'fluid'
        m = bpy.data.materials.new('fluid'); m.use_nodes = True; t = m.node_tree; t.nodes.clear()
        v = t.nodes.new('ShaderNodeVolumePrincipled'); o = t.nodes.new('ShaderNodeOutputMaterial')
        v.inputs['Density'].default_value = haze * 0.12 / size; v.inputs['Color'].default_value = (0.80, 0.70, 0.58, 1)
        v.inputs['Anisotropy'].default_value = 0.55
        t.links.new(v.outputs[0], o.inputs['Volume']); box.data.materials.append(m)

def camera(position, target, fov=32, blur=None):
    """fov in degrees. blur: f-number, focus on target."""
    d = bpy.data.cameras.new('cam'); o = bpy.data.objects.new('cam', d); s = bpy.context.scene
    s.collection.objects.link(o); s.camera = o; o.location = position
    v = Vector(target) - Vector(position); o.rotation_euler = v.to_track_quat('-Z', 'Y').to_euler()
    d.angle = math.radians(fov); d.clip_start = v.length / 1000; d.clip_end = v.length * 50
    if blur: d.dof.use_dof = True; d.dof.focus_distance = v.length; d.dof.aperture_fstop = blur
    return o

def settings(w=1600, h=1000, samples=96):
    s = bpy.context.scene; r = s.render; s.render.engine = 'CYCLES'; c = s.cycles
    r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100
    c.samples = samples; c.use_adaptive_sampling = True; c.adaptive_threshold = 0.02; c.use_denoising = True
    c.max_bounces = 8; c.volume_bounces = 1; c.use_animated_seed = True; c.use_light_tree = True
    s.view_settings.view_transform = 'AgX'; s.view_settings.look = 'AgX - Medium High Contrast'
    r.image_settings.file_format = 'PNG'

def cards():
    p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices()
    for d in p.devices: d.use = d.type == 'OPTIX'
    bpy.context.scene.cycles.device = 'GPU'

def render(path, w=1600, h=1000, samples=96):
    settings(w, h, samples); cards(); bpy.context.scene.render.filepath = path; bpy.ops.render.render(write_still=True)

def strong(part):
    """Strong colours for showing, from the list the browser uses too (palette.json). Natural colours: set REAL=1."""
    import json, os; P = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'palette.json'))); other = {'neuron': {'fibre': 'parallel'}}.get(part, {}); done, left = [], []
    for m in bpy.data.materials:
        k = m.name.removeprefix('p_').split('.')[0]; c = P.get(f'{part}.{other.get(k, k)}')
        if not m.use_nodes or m.name.startswith('fluid'): continue
        n = m.node_tree.nodes; r = next((x for x in n if x.type == 'VALTORGB'), None); p = next((x for x in n if x.type == 'BSDF_PRINCIPLED'), None)
        if c is None or r is None or p is None: left.append(m.name); continue
        e = r.color_ramp.elements; e[0].color = (*[x * 0.62 for x in c], 1); e[1].color = (*[min(1, x * 1.18) for x in c], 1); p.inputs['Subsurface Radius'].default_value = [0.95 * x ** 0.6 for x in c]; done.append(m.name)
        for h in n:
            if h.type != 'HUE_SAT': continue
            h.inputs['Saturation'].default_value = 1.0; v = h.inputs['Value']
            if not v.is_linked: v.default_value = 1.0; continue
            q = v.links[0].from_node; a, b = q.inputs['To Min'].default_value, q.inputs['To Max'].default_value; q.inputs['To Min'].default_value, q.inputs['To Max'].default_value = 2 * a / (a + b), 2 * b / (a + b)
    if not bpy.context.scene.get('own_light'):                                # parts: lamps from look.scene, so size and centre can be read back from the key
        k = bpy.data.objects.get('key')
        if k: size = k.data.size / 0.9; detail(k.location - Vector((-0.9, 1.1, 1.3)) * size, size, float(os.environ.get('G', 0.85))); glow()
        for m in bpy.data.materials:                                          # less wax, more skin
            q = next((x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'), None) if m.use_nodes else None; b = next((x for x in m.node_tree.nodes if x.type == 'BUMP'), None) if m.use_nodes else None
            if q: q.inputs['Coat Weight'].default_value *= 0.6; q.inputs['Coat Roughness'].default_value = 0.28; q.inputs['Subsurface Scale'].default_value *= 0.6
            if b: b.inputs['Strength'].default_value = min(1, b.inputs['Strength'].default_value * 1.7)
    w = bpy.context.scene.world
    if w and w.use_nodes: next(x for x in w.node_tree.nodes if x.type == 'BACKGROUND').inputs[0].default_value = (0.0030, 0.0085, 0.0165, 1)
    f = bpy.data.materials.get('fluid')
    if f: v = next(x for x in f.node_tree.nodes if x.type == 'PRINCIPLED_VOLUME'); v.inputs['Color'].default_value = (0.10, 0.25, 0.37, 1) if part == 'neuron' else (0.28, 0.58, 0.86, 1)
    bpy.context.scene.view_settings.look = 'AgX - Punchy'; grade(1.08 if part == 'neuron' else 1.22); print('strong colours:', done, 'unchanged:', left, flush=True)

# Light for fine detail: directions seen from the camera (right, up, towards the camera), in units of `size`.
#            where               lamp size  power  colour
DETAIL = {'key': ((-1.35, 1.10, 0.62), 0.20, 120, (1.0, 0.93, 0.83)), 'fill': ((1.3, -0.2, 1.6), 1.3, 15, (0.74, 0.88, 1.0)), 'rim': ((1.55, 0.35, -1.00), 0.30, 135, (0.50, 0.80, 1.0)), 'rim2': ((-1.2, -0.5, -1.4), 0.4, 60, (1.0, 0.55, 0.38))}
def detail(centre, size, gain=1.0):
    cam = bpy.context.scene.camera.matrix_world.to_3x3(); c = Vector(centre)
    for name, (where, wide, power, tone) in DETAIL.items():
        o = bpy.data.objects.get(name)
        if o is None: o = bpy.data.objects.new(name, bpy.data.lights.new(name, 'AREA')); o.data.shape = 'DISK'; o.visible_camera = False; bpy.context.scene.collection.objects.link(o)
        o.visible_volume_scatter = False; o.location = c + cam @ Vector(where) * size; o.data.size = wide * size; o.data.energy = power * size * size * gain; o.data.color = tone
        o.rotation_euler = (c - o.location).to_track_quat('-Z', 'Y').to_euler()

def glow(near=(0.0100, 0.0350, 0.0580), far=(0.0014, 0.0040, 0.0095)):
    """Blue glow in the water behind a part, brightest behind the middle: seen by the camera only."""
    t = bpy.context.scene.world.node_tree; n, l = t.nodes, t.links; b = next(x for x in n if x.type == 'BACKGROUND'); o = next(x for x in n if x.type == 'OUTPUT_WORLD')
    c = n.new('ShaderNodeTexCoord'); m = n.new('ShaderNodeMapping'); m.inputs['Location'].default_value = (-0.56, -0.52, 0); g = n.new('ShaderNodeVectorMath'); g.operation = 'LENGTH'; r = n.new('ShaderNodeValToRGB'); r.color_ramp.interpolation = 'EASE'
    r.color_ramp.elements[0].color = (*near, 1); r.color_ramp.elements[1].color = (*far, 1); r.color_ramp.elements[1].position = 0.78
    e = n.new('ShaderNodeBackground'); p = n.new('ShaderNodeLightPath'); x = n.new('ShaderNodeMixShader')
    l.new(c.outputs['Window'], m.inputs['Vector']); l.new(m.outputs[0], g.inputs[0]); l.new(g.outputs['Value'], r.inputs[0]); l.new(r.outputs[0], e.inputs[0]); l.new(p.outputs['Is Camera Ray'], x.inputs[0]); l.new(b.outputs[0], x.inputs[1]); l.new(e.outputs[0], x.inputs[2]); l.new(x.outputs[0], o.inputs['Surface'])

def grade(more=1.22):
    """A little more colour in the finished picture."""
    s = bpy.context.scene; t = bpy.data.node_groups.new('grade', 'CompositorNodeTree'); t.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor'); s.compositing_node_group = t; s.render.use_compositing = True
    a, h, o = t.nodes.new('CompositorNodeRLayers'), t.nodes.new('CompositorNodeHueSat'), t.nodes.new('NodeGroupOutput'); h.inputs['Saturation'].default_value = more; t.links.new(a.outputs['Image'], h.inputs['Image']); t.links.new(h.outputs['Image'], o.inputs[0])

_plain = render
def render(path, w=1600, h=1000, samples=96):
    import os; names = set(m.name for m in bpy.data.materials); part = 'neuron' if 'neuron' in names else 'spine' if names & {'neuron_membrane', 'vesicle', 'psd'} else 'membrane' if 'head_pc' in names or 'tail_1' in names else 'mito'
    settings(w, h, samples)
    if not os.environ.get('REAL') and not bpy.context.scene.get('strong'): bpy.context.scene['strong'] = 1; strong(part)
    keep = bpy.context.scene.view_settings.look; settings(w, h, samples); bpy.context.scene.view_settings.look = keep; cards(); bpy.context.scene.render.filepath = path; bpy.ops.render.render(write_still=True)
