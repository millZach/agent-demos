"""assemble the hero below the neck -> tmp/body/body.blend; `go2.sh share` checks it and hands it over"""
import sys, os, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
import mats, torso, gaunt, boots, scarf, pants, poses
t0 = time.time(); tick = lambda s: print('%-8s %.1f s' % (s, time.time() - t0), flush=True)
arg = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
bpy.ops.wm.read_factory_settings(use_empty=True)
col = bpy.data.collections.new('BODY'); bpy.context.scene.collection.children.link(col)
bd, rig = mh.build('hero', mh.HERO, 1.76, col); bpy.data.objects.remove(bd); ORIG = [x.name for x in rig.data.bones]
# ---- chains that swing, and helper bones for the trousers ----
VB = [((.095, -.135, 1.27), (.100, -.150, 1.20), (.103, -.158, 1.13)), ((-.095, -.135, 1.27), (-.100, -.150, 1.20), (-.103, -.158, 1.13)), ((0, .085, 1.29), (0, .098, 1.225), (0, .105, 1.16))]
chains = scarf.bones()
for i, (p, q, r) in enumerate(VB): chains += [('dyn_vest_%02d_0' % i, p, q, 'spine_03'), ('dyn_vest_%02d_1' % i, q, r, 'dyn_vest_%02d_0' % i)]
SP = A(.105, -.150, .905); chains += [('dyn_strap_00_0', SP, SP + A(.004, -.006, -.075), 'pelvis'), ('dyn_strap_00_1', SP + A(.004, -.006, -.075), SP + A(.010, -.008, -.150), 'dyn_strap_00_0')]
bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='EDIT'); eb = rig.data.edit_bones
for n, p, q, par in chains:
    e = eb.new(n); e.head, e.tail = Vector(p), Vector(q); e.parent = eb[par]
for s, q in (('l', 1), ('r', -1)):
    th = eb['thigh_' + s]; e = eb.new('mech_flex_' + s); e.head, e.tail, e.roll = th.head, th.tail, th.roll; e.parent = eb['pelvis']; e.use_deform = False
    c = Matrix.Translation(th.head) @ (Quaternion((1, 0, 0), math.radians(-85))).to_matrix().to_4x4() @ (Quaternion((0, 1, 0), math.radians(-14 * q))).to_matrix().to_4x4() @ Matrix.Translation(-th.head); e.transform(c)
bpy.ops.object.mode_set(mode='OBJECT')
for pb in rig.pose.bones: pb.rotation_mode = 'QUATERNION'
rig['dyn'] = json.dumps(dict(scarf=dict(stiffness=.12, damping=.25, gravity=.55, radius=.03), vest=dict(stiffness=.75, damping=.5, gravity=.2, radius=.012), strap=dict(stiffness=.35, damping=.35, gravity=.9, radius=.012)))
b = body(rig); mt = mats.all_mats(); g = lambda *k: [mt[x] for x in k]; tick('body')
def keys(ob, D):
    ob.shape_key_add(name='Basis'); V = np.empty(len(ob.data.vertices) * 3); ob.data.vertices.foreach_get('co', V)
    for n, d in D.items(): k = ob.shape_key_add(name=n); k.data.foreach_set('co', V + d.ravel()); k.slider_min, k.slider_max = 0, 1.5; k.value = 0
    return ob
make('hero_arms', both(torso.arms(b)), rig, g('skin'), col, 2.0, 1, 16, lines=1.0); tick('arms')
make('hero_tank', torso.tank(b), rig, g('tank'), col, 1.8, 1, 1, fold=6); tick('tank')
make('hero_vest', torso.vest(b), rig, g('vest', 'vest_in', 'brass', 'mark'), col, 2.0, 0, 1, lines=1.0, fold=5); tick('vest')
bl, info = torso.belts(b); make('hero_belts', bl, rig, g('leather', 'leather2', 'brass'), col, 1.7, 0, 0, lines=.9, sharp=30); tick('belts')
gm, gk = gaunt.gauntlet(b); n = len(gm.V); z = np.zeros((n, 3))
GO = make('hero_gauntlets', both(gm), rig, g('gaunt', 'gaunt2', 'brass', 'leather2', 'core', 'vent', 'chip', 'chip', 'glove'), col, 1.7, 0, 0, lines=.9, sharp=26, extra=lambda o: keys(o, dict(vents_l=np.concatenate([gk, z]), vents_r=np.concatenate([z, gk * A(-1, 1, 1)])))); tick('gaunt')
bt, _ = boots.boots(); make('hero_boots', both(bt), rig, g('boot', 'sole', 'leather', 'brass', 'wrap'), col, 1.9, 0, 1, lines=.9, sharp=34); tick('boots')
m = scarf.wraps(b); m = subdiv(m); make('hero_scarf_wrap', m, rig, g('scarf'), col, 2.0, 0, 1, fold=5); tick('scarf')
for i, e in enumerate(scarf.ends()):
    fr = scarf.fringe(e, seed=i + 1); pin = e.a['pin'].copy(); ob = make('hero_scarf_end_%02d' % i, e, rig, g('scarf_end'), col, 0, 0, 0); ob['sim'] = 'cloth'; vg = ob.vertex_groups.new(name='pin'); [vg.add([int(k)], float(pin[k]), 'REPLACE') for k in np.nonzero(pin > 0)[0]]
    s = ob.modifiers.new('sub', 'SUBSURF'); s.levels = s.render_levels = 1; s = ob.modifiers.new('thick', 'SOLIDIFY'); s.thickness = .0032; s.offset = 0; folds(ob, 5); look.outline(ob, 2.0, blur=0, face=1, cap=.012)
    fo = make('hero_scarf_fringe_%02d' % i, fr, rig, g('scarf_end'), col, 1.4, 0, 0)
tick('ends')
if os.path.exists(pants.D_ + '/pants_rest.npz'):
    m, K = pants.load(b, ORIG); ob = make('hero_pants', m, rig, g('pants'), col, 2.1, 0, 2, fold=5, extra=lambda o: keys(o, K)); 
    for s in 'lr':
        for nm, ex in (('sit', 'h*k'), ('kick', 'h*(1-k)'), ('kneel', '(1-h)*k')):
            if nm + '_' + s not in K: continue
            dr = ob.data.shape_keys.key_blocks[nm + '_' + s].driver_add('value').driver; dr.type = 'SCRIPTED'
            for v, b0, b1 in (('a', 'mech_flex_' + s, 'thigh_' + s), ('c', 'thigh_' + s, 'calf_' + s)):
                vr = dr.variables.new(); vr.name = v; vr.type = 'ROTATION_DIFF'; vr.targets[0].id = rig; vr.targets[0].bone_target = b0; vr.targets[1].id = rig; vr.targets[1].bone_target = b1
            r0 = rig.data.bones['thigh_' + s].matrix_local.to_quaternion().rotation_difference(rig.data.bones['calf_' + s].matrix_local.to_quaternion()).angle
            h = 'max(0,min(1,1-a/1.5))'; k = 'max(0,min(1.25,(c-%.4f)/%.4f))' % (r0, math.radians(95) - r0 * .5); dr.expression = ex.replace('h', '#').replace('k', '@').replace('#', h).replace('@', k)
    tick('pants')
for o in col.objects:
    if o.type == 'MESH': print('%-22s %6d points' % (o.name, len(o.data.vertices)), 'gone wrong!' if not np.isfinite(np.array([v.co[:] for v in o.data.vertices[:500]])).all() else '')
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'handposes.py')).read())
for o in list(bpy.data.objects):
    if o.name not in col.objects: bpy.data.objects.remove(o)
out = '/root/work/anime/tmp/body/body.blend'; bpy.ops.wm.save_as_mainfile(filepath=out, compress=True); tick('saved')
