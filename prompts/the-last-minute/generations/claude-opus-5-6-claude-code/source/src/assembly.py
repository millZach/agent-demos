"""The Last Minute: which real parts each piece of the film uses. A part that does not exist yet, or fails, is replaced by its grey stand-in. Owner: the lead."""
from stage import *
import timeline as tl, importlib, traceback
from parts import block
# name of the real module -> the stand-in functions it replaces
STAND = dict(roof=['roof'], city=['city'], deep=['shaft_', 'deep'], well=['wall'], machine=['machine'], drum=['drums'])
USE = dict(roof=('roof', 'city'), fall=('roof', 'city', 'deep', 'well', 'machine', 'drum'), well=('well', 'machine', 'drum'), swap=('well', 'machine', 'drum'), years=('well', 'machine', 'drum'), dive=('well', 'deep'), stone=('well', 'deep'), rise=('well', 'machine', 'drum', 'deep'),
           new=('well', 'machine', 'drum', 'deep'), up=('roof', 'city', 'deep', 'well', 'machine', 'drum'), tick=('roof', 'city'), midnight=('roof', 'city'))
D = {}
def drums(seg, mod):
    """the two hero drums and their motion"""
    c = coll('hero_drums'); D.clear(); Y = Vector((0, 1, 0))
    if seg in ('fall', 'well', 'swap', 'years', 'rise', 'new'): D['26'] = mod.year(2026, 'hero', c); dyn(D['26'])
    if seg in ('rise', 'new', 'up'): D['27'] = mod.year(2027, 'hero', c); dyn(D['27'])
    def pose(t):
        if '26' in D: D['26'].location = tl.drum26(t); D['26'].rotation_quaternion = tl.drum26_tilt(t).to_quaternion() @ Quaternion(Y, tl.spin(t) if t < 30 else 0)
        if '27' in D: D['27'].location = tl.drum27(t); D['27'].rotation_quaternion = Quaternion(Y, tl.spin(t))
    return pose
def tune(seg):
    """light balance between the parts, judged by the lead on full film frames"""
    for o in bpy.data.objects:
        if o.type != 'LIGHT' or not o.name.startswith('beamlamp'): continue
        if o.data.energy > 5000: o.data.energy *= 1.8                     # the hard lamp that rakes across the number of the drum on the crane
    if seg == 'up' and 'parts.machine' in sys.modules and sys.modules['parts.machine'].G.get('links'):      # the crab of the crane waits 60 m higher, above the ceiling of the Well, so that 2027 can come down past it. That is above the street, so here it is hidden, and so are the chains above the ceiling
        G = sys.modules['parts.machine'].G; sys.modules['parts.machine'].pose_crane(48.5); n = 0
        for o in [o for r in (G['crab'], G['bridge']) for o in (r, *r.children_recursive)] + [o for L in G['links'] for o in L if o.location.z > Z_CEIL + .3]: o.hide_render = True; n += 1
        print(f'[assembly] up: {n} objects of the crane above the ceiling are hidden', flush=True)
def build(seg, stand=()):
    poses = []; block.H.clear(); grey = []; told = []
    for p in USE[seg]:
        t0 = time.time()
        try:
            if p in stand: raise ImportError('stand-in wanted')
            m = importlib.import_module('parts.' + p)
            if p == 'drum': poses.append(drums(seg, m))
            else: m.build(seg); poses.append(m.pose)
            told.append(f'{p} {time.time() - t0:.0f} s')
        except Exception as e:
            if not isinstance(e, ImportError): traceback.print_exc()
            for f in STAND[p]:
                if f in block.PARTS[seg]: getattr(block, f)(seg)
            grey.append(p); told.append(f'{p} STAND-IN ({type(e).__name__}: {str(e)[:80]})')
    if grey: poses.append(block.pose)
    tune(seg)
    n = sum(len(m.vertices) for m in bpy.data.meshes); print(f'[assembly] {seg}: ' + ', '.join(told) + f' | {n / 1e6:.2f} M points, {sum(1 for o in bpy.data.objects if o.type == "LIGHT")} lights', flush=True); return poses
