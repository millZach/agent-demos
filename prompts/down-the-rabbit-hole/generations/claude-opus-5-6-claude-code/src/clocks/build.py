"""bl build.py [names...|all] [--test]   builds the clocks and moves assets/clocks.blend into place (or cache/clk_test.blend)"""
import sys, os, json, time, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
for c in list(bpy.data.collections): bpy.data.collections.remove(c)
import clib, clocks_a as a
argv = sys.argv[sys.argv.index('--') + 1:]; test = '--test' in argv; names = [q for q in argv if not q.startswith('--')]
F = {'longcase_walnut': a.longcase_walnut, 'english_dial': a.english_dial, 'lantern': a.lantern, 'regulator': a.regulator, 'pocketwatch': a.pocketwatch}
KIND = dict(longcase_walnut='standing', longcase_oak='standing', longcase_ebony='standing', bracket='standing', skeleton='standing', carriage='standing', pocketwatch='loose', movement='floating', loose_wheels='floating')
mods = [a]
try:
    import clocks_b as b2; F.update(b2.F); mods.append(b2)
except ImportError as e: print('no clocks_b', e)
try:
    import clocks_c as c3; F.update(c3.F); mods.append(c3)
except ImportError as e: print('no clocks_c', e)
if not names or names == ['all']: names = list(F)
MATS = clib.materials(); MATS.setdefault('lid', MATS['silver'])
for m in mods: m.M.update(MATS)
out = []; bad = []
for n in names:
    t = time.time(); clib.rng = __import__('numpy').random.default_rng(sum(map(ord, n)))
    try: A = F[n]()
    except Exception: traceback.print_exc(); bad.append(n); continue
    bpy.context.view_layer.update(); c = bpy.data.collections[A]; lo = [9e9] * 3; hi = [-9e9] * 3; tris = 0
    for o in c.objects:
        tris += o.get('tris', 0)
        for v in o.bound_box:
            w = o.matrix_world @ clib.Vector(v)
            for i in range(3): lo[i] = min(lo[i], w[i]); hi[i] = max(hi[i], w[i])
    d = [round(hi[i] - lo[i], 3) for i in range(3)]; note = {'standing': 'origin bottom centre, back flat for a wall', 'loose': 'lies on its back, face up; origin on the ground under the dial centre', 'floating': 'origin at the middle'}.get((KIND.get(n) or ('floating' if n.startswith('debris') else 'wall')), 'origin = hanging point on the wall plane y=0; part of the clock is above it')
    out.append(dict(name=A, w=d[0], d=d[1], h=d[2], tris=tris, kind=(KIND.get(n) or ('floating' if n.startswith('debris') else 'wall')), z_range=[round(lo[2], 3), round(hi[2], 3)], y_range=[round(lo[1], 3), round(hi[1], 3)], moving=a.INFO[A], note=note)); print('BUILT', A, d, 'z', out[-1]['z_range'], 'y', out[-1]['y_range'], 'tris', tris, round(time.time() - t, 1), 's', flush=True)
for im in list(bpy.data.images):
    if not im.users: bpy.data.images.remove(im)
for im in bpy.data.images: im.filepath = bpy.path.abspath(im.filepath)
R = '/root/work/alice/'; dst = R + ('cache/clk_test.blend' if test else 'assets/clocks.blend'); tmp = dst.replace('.blend', '_tmp.blend')
bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=tmp, compress=False, relative_remap=False); os.replace(tmp, dst)
if not test: json.dump(out, open(R + 'assets/clocks.json.tmp', 'w'), indent=1); os.replace(R + 'assets/clocks.json.tmp', R + 'assets/clocks.json')
print('SAVED', dst, 'failed:', bad)
