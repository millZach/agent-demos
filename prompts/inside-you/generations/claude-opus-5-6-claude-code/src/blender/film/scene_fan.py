"""The whole neuron and the dive to one bump of one twig. 0.00 to 4.60 s."""
import os, sys, numpy as np, bpy, path, near; from mathutils import Matrix, Vector
STILL = True; FILL = {}
P = '/root/work/insideyou/spine/tmp/web'
def build(st):
    q = near.build(st); S = bpy.context.scene; Rz = Matrix.Rotation(-path.TURN, 4, 'Z')
    # other Purkinje cells of the same row, further back in the water: dim and cool, so that they stay behind and never burn beside a lamp
    far = bpy.data.materials.new('other_cells'); far.use_nodes = True; b = next(x for x in far.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value = (.115, .085, .075, 1); b.inputs['Roughness'].default_value = .75; b.inputs['Specular IOR Level'].default_value = .15
    dim = q['cell'].data.copy(); dim.materials.clear(); dim.materials.append(far)
    for i, (x, y, z, m) in enumerate([(-520, 640, -45, 1), (380, 900, 10, -1), (-60, 1350, 0, 1)]):
        for o in [q['cell']] + (q['bumps'] if i == 0 else []):
            c = o.copy(); c.name = f'other{i}_{o.name}'; S.collection.objects.link(c)
            if o.type == 'MESH' and o is q['cell']: c.data = dim
            else: c.hide_render = True
            c.matrix_world = Matrix.Translation(path.g(np.array([x, y, z], float) + path.SPOT)) @ Matrix.Diagonal((m, 1, 1, 1))
    fog(st)
    model(st)
def fog(st):
    bpy.ops.mesh.primitive_cube_add(size=60000, location=path.FAN); b = bpy.context.object; b.name = 'fluid'; m = bpy.data.materials.new('fluid'); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); v = t.nodes.new('ShaderNodeVolumePrincipled'); o = t.nodes.new('ShaderNodeOutputMaterial'); v.inputs['Density'].default_value = .000125; v.inputs['Color'].default_value = (.10, .25, .37, 1); v.inputs['Anisotropy'].default_value = .55; t.links.new(v.outputs[0], o.inputs['Volume']); b.data.materials.append(m)
    l = bpy.data.lights.new('mist', 'AREA'); l.shape = 'DISK'; o = bpy.data.objects.new('mist', l); o.visible_camera = o.visible_diffuse = o.visible_glossy = o.visible_transmission = False; o.visible_volume_scatter = True; bpy.context.scene.collection.objects.link(o); l.color = (.30, .66, 1.0)
def model(st):
    """the detailed bump, ending and glia, whole. The spine helper's longer twig replaces this when it is there."""
    import importlib.util
    if importlib.util.find_spec('scene_spine') and not os.environ.get('OLD'):
        import scene_spine
        if hasattr(scene_spine, 'whole'): return scene_spine.whole(st)
    for l, tone, sc, g in (('neuron_membrane', 'ivory', .8, 12), ('axon_membrane', 'grey', .7, 12), ('glia_membrane', 'bone', .35, 12)): d = np.load(f'{P}/{l}.npz'); st.mesh(l, d['v'], d['t'], st.tissue(l, tone, 'spine.' + l, sc, .33, .65, .42, g), d['n'])
    for l in ('neuron_cytosol', 'axon_cytosol', 'glia_cytosol'): d = np.load(f'{P}/{l}.npz'); st.mesh(l, d['v'], d['t'], st.tissue(l, 'rose', 'spine.' + l, .3, .5, .35, .6, 22), d['n'])
def at(st, t):
    q = path.camera(t); o = bpy.data.objects['mist']; b = Vector(q['pos']) - Vector(q['target']); b.normalize(); side = Vector((0, 0, 1)).cross(b); o.location = Vector(path.FAN) + side * 600 + Vector((0, 0, 1600)) - b * 6200; o.rotation_euler = (Vector(path.FAN) - o.location).to_track_quat('-Z', 'Y').to_euler(); o.data.size = 4200; o.data.energy = 5e8 * st.lerp(q['d'], [(1500, .30), (4000, .45), (8000, 1.)]); f = FILL.setdefault('fill', st.look.DETAIL['fill']); st.look.DETAIL['fill'] = (*f[:2], f[2] * st.lerp(q['d'], [(300, 1.), (900, .45), (5000, .45), (8000, 1.)]), *f[3:])      # in the dive less haze and less light from the front, else the fan turns pale
