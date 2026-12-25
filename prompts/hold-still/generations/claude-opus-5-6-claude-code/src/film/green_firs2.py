"""the fir at the left edge of 1905 to 1913 (number 1276, 34 m high, 40 m away): today's model beside other ones, at the size it has in the film (lens 48, 1280 wide -> here lens 24, 2560 wide, four trees).
-- t=old,oldhi,new,newhi,old6,new6,new10hi ... [spp=48] [dist=40 metres from the camera] [z=3.4]     or  -- save=/root/work/holdstill/share/green_firs2.blend : the library for green.py firs2=1 (green_zfir_0 = 22 m, green_zfir_1 = 15 m, each also as _hi; 10, 6 and 3 m only light, near the lens green.py takes the old ones with real needles)"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from green_bpy import *
import green_lib as Lb, green_trees as T, green_boughs as N_, look, time
A = argv(); clean(); S = bpy.context.scene; t0 = time.time(); W = A.get('t', 'old,oldhi,new,newhi').split(','); H = 34.6; bw = dict(N_.SPEC['white'])
from green_firshape import SHAPE, shaped
def young(name, hi, H=34.6):
    """a white fir that stands in the light down to its foot: limbs of white fir (fans of twigs with gaps, sinking, ends turned up), long at the bottom"""
    with shaped(H) as q: Lb.tree(name, 'white', H, q['seed'], hi=hi, base=q['base'])
if 'save' in A:
    for k, h in ((0, 34.6), (1, 15.), (2, 10.), (3, 6.), (4, 3.), (5, 34.1), (6, 34.2), (7, 34.3), (8, 15.1), (9, 15.2), ('x_0', 10.1), ('x_1', 10.2)):
        for e, hi in (('', None), ('_hi', 1))[:2 if k in (0, 1) else 1]: young(f'green_zfir{k}{e}' if isinstance(k, str) else f'green_zfir_{k}{e}', hi, h)
    for c in bpy.data.collections: c.use_fake_user = True          # without it Blender leaves unused collections out of the file
    for m in bpy.data.materials: m.name += '_zf'          # names of their own: weather.snowable() goes by the name, the second of two equal names would never get snow
    f = A['save']; assert os.path.basename(f) == 'green_firs2.blend' and 'share_ro' not in f; bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=f, compress=False, relative_remap=False); print('saved', f, round(os.path.getsize(f) / 1e6), 'MB', flush=True); sys.exit(0)
for j, w in enumerate(W):
    n = f'f{j}_{w}'
    q = float(''.join(c for c in w if c.isdigit()) or 34.6); q = q / 10 if q > 100 else q
    if w.startswith('old') and q < 20: Lb.tree(n, 'youngfir', q, {3.: 52, 6.: 53, 10.: 54, 15.: 55}[q], hi=(1 if q > 12 else 2) if w.endswith('hi') else None, **(dict(base=.10) if q == 15. else {})); s = (1, 1, 1)
    elif w.startswith('old'): Lb.tree(n, 'youngfir', 22., 56, hi=1 if w.endswith('hi') else None, base=.16); s = (1.35, 1.35, 1.57)
    else: young(n, 1 if w.endswith('hi') else None, q); s = (1, 1, 1)
    o = bpy.data.objects.new(n + 'i', None); o.instance_type = 'COLLECTION'; o.instance_collection = bpy.data.collections[n]; o.scale = s; o.location = ((j - (len(W) - 1) / 2) * 1.45 * float(A.get('dist', 40.)) / len(W), 0, 0); S.collection.objects.link(o)
    tri = sum(len(x.data.polygons) for x in bpy.data.collections[n].objects if x.type == 'MESH' and x.data.materials and 'green_' in x.name); pass
bpy.ops.mesh.primitive_plane_add(size=300); bpy.context.object.data.materials.append(wood_mat('fl', (.06, .04, .028), (.15, .10, .07))); look.start(res=(int(A.get('w', 2560)), int(A.get('h', 900))), spp=int(A.get('spp', 48))); look.sky(az=float(A.get('sun', 330)), el=float(A.get('el', 48))); z = float(A.get('z', 3.4)); look.camera((0, -float(A.get('dist', 40.)), z), (0, 0, z + float(A.get('up', 5.))), lens=24., fstop=None); print('built', round(time.time() - t0, 1), flush=True); look.render(os.path.abspath('out/' + A.get('out', 'firs2') + '.exr'))
