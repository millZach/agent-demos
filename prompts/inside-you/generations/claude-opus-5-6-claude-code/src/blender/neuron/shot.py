"""blender -b neuron.blend -t 8 -P shot.py -- light view out.png width height samples [light view out.png ...]"""
import os, sys, bpy, math; from mathutils import Vector
sys.path.insert(0, '/root/work/insideyou/lead'); import look
a = os.environ['SHOT'].split() if 'SHOT' in os.environ else sys.argv[sys.argv.index('--') + 1:]; O = bpy.data.objects; S = bpy.context.scene
VIEWS = {'whole': ((-250, -1130, 190), (4, 0, 112), 27, 0.45), 'body': ((-62, -128, 20), (1, 0, -8), 27, 0.016), 'twigs': ((36, -58, 262), (30, 0, 258), 26, 0.045), 'low': ((-300, -520, -60), (20, 0, 150), 34, 0.10)}
C = Vector((0, 0, 140))
def lamp(name, where, size, watts, colour):
    o = O[name]; o.location = C + Vector(where); o.data.size = size; o.data.energy = watts; o.data.color = colour; o.rotation_euler = (-Vector(where)).to_track_quat('-Z', 'Y').to_euler(); o.visible_volume_scatter = name == 'mist'
LIGHTS = {   # A: strong side light from the left and above; B: light from behind, shining through, with a soft front
 'A': lambda: (lamp('key', (-620, -260, 470), 260, 3.4e7, (1, 0.90, 0.77)), lamp('fill', (700, -800, 60), 900, 1.6e6, (0.78, 0.87, 1)), lamp('rim', (520, 420, 260), 240, 1.7e7, (1, 0.80, 0.62))),
 'B': lambda: (lamp('key', (-430, 330, 620), 330, 1.5e8, (1, 0.89, 0.74)), lamp('fill', (-620, -900, 300), 480, 2.0e7, (0.93, 0.96, 1.0)), lamp('rim', (640, 260, -40), 260, 3.4e7, (1, 0.80, 0.62))),
 'C': lambda: (lamp('key', (-520, 210, 520), 240, 1.7e8, (1, 0.89, 0.74)), lamp('fill', (-760, -640, 420), 300, 2.6e7, (0.96, 0.97, 1.0)), lamp('rim', (560, 330, 40), 300, 5.0e7, (1, 0.78, 0.58)))}
mist = O['key'].copy(); mist.data = O['key'].data.copy(); mist.name = 'mist'; S.collection.objects.link(mist)      # lights only the water, faintly
for k in ('visible_diffuse', 'visible_glossy', 'visible_transmission', 'visible_camera'): setattr(mist, k, False)
LIGHTS['D'] = lambda: (lamp('key', (-470, 270, 560), 260, 8.5e7, (1, 0.89, 0.74)), lamp('fill', (-620, -860, 330), 380, 1.9e7, (0.95, 0.97, 1.0)), lamp('rim', (600, 300, 0), 260, 3.0e7, (1, 0.78, 0.58)), lamp('mist', (-520, 520, 420), 420, 2.6e6, (1, 0.86, 0.70)))
LIGHTS['T'] = lambda: (lamp('key', (-520, 170, 330), 190, 6.0e7, (1, 0.89, 0.74)), lamp('fill', (-200, -900, 260), 420, 2.6e6, (0.90, 0.95, 1.0)), lamp('rim', (560, 330, 60), 240, 3.4e7, (1, 0.78, 0.58)), lamp('mist', (-520, 520, 420), 420, 3e5, (1, 0.86, 0.70)))   # close views: side light, dark water
S.view_settings.exposure = 0.35
LIGHTS['E'] = lambda: (lamp('key', (-640, 40, 430), 200, 9.5e7, (1, 0.90, 0.77)), lamp('fill', (-300, -1000, 200), 420, 5.5e6, (0.86, 0.93, 1.0)), lamp('rim', (520, 330, 160), 260, 5.0e7, (1, 0.76, 0.55)), lamp('mist', (120, 620, 240), 420, 2.2e6, (1, 0.86, 0.70)))
fog = bpy.data.materials['fluid'].node_tree.nodes
v = next(n for n in fog if n.type == 'PRINCIPLED_VOLUME'); v.inputs['Density'].default_value = 0.00125; v.inputs['Color'].default_value = (0.30, 0.235, 0.19, 1)   # dark cloudy water: distance fades to black, not to brown
for i, (x, y, z) in enumerate([(-520, 640, -45), (380, 900, 10), (-60, 1350, 0)]): O[f'neighbour{i}'].location = (x, y, z)
b = bpy.data.materials['neuron'].node_tree.nodes; p = next(n for n in b if n.type == 'BSDF_PRINCIPLED'); p.inputs['Subsurface Scale'].default_value = 1.7; p.inputs['Subsurface Radius'].default_value = (0.62, 0.47, 0.36); p.inputs['Roughness'].default_value = 0.5; p.inputs['Coat Weight'].default_value = 0.35
ps = next(n for n in bpy.data.materials['spine'].node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
nb = next(n for n in b if n.type == 'BUMP'); nb.inputs['Strength'].default_value = 0.55
for i in range(0, len(a), 6):
    li, vi, out, w, h, n = a[i:i + 6]; LIGHTS[li](); q = VIEWS[vi]
    cam = look.camera(q[0], q[1], q[2], q[3]); cam.data.sensor_fit = 'VERTICAL'; cam.data.angle = math.radians(q[2]); thin = vi == 'twigs'
    for o in O:                                                          # close up: only this cell, before dark water
        if o.name.startswith('neighbour'): o.hide_render = thin or (vi == 'body' and o.name == 'neighbour1' and not os.environ.get('REAL'))
    if not os.environ.get('REAL'):                                        # strong colours: hard light that follows the camera, blue glow in the water behind the cell
        S['own_light'] = 1; look.detail(q[1], 700 if vi in ('whole', 'low') else 420, gain=float(os.environ.get('G', {'whole': 6.5, 'body': 3.2, 'twigs': 2.2, 'low': 8}[vi]))); back = cam.matrix_world.to_3x3(); m_ = O['mist']; m_.location = Vector(q[1]) + back @ Vector((60, 160, -620)); m_.rotation_euler = (Vector(q[1]) - m_.location).to_track_quat('-Z', 'Y').to_euler(); m_.data.size = 420; m_.data.energy = float(os.environ.get('MIST', 5e6)); m_.data.color = (0.30, 0.66, 1.0)
        if q[3] and vi == 'body': cam.data.dof.aperture_fstop = 0.035
    p.inputs['Subsurface Scale'].default_value = 0.32 if thin else 1.7 if os.environ.get('REAL') else 0.7; ps.inputs['Subsurface Scale'].default_value = 0.20 if thin else 0.5       # close up, light must not go straight through a thin branch
    S.view_settings.exposure = {'whole': 0.62, 'body': 0.42, 'twigs': float(os.environ.get('EV', -0.35)), 'low': 0.6}[vi]; look.render(out, int(w), int(h), int(n))
