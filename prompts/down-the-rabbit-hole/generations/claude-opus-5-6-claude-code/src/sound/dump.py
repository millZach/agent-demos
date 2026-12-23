"""Blender: write what the sound needs from the film scene (positions, pendulum swings, leaves). bl dump.py -- in.blend out.json"""
import bpy, json, sys, os
src, out = sys.argv[sys.argv.index('--') + 1:][:2]
bpy.ops.wm.open_mainfile(filepath=src, load_ui=False)
sc = bpy.context.scene; sc.frame_set(1200)
def curves(o):
    a = o.animation_data and o.animation_data.action; r = {}
    if not a: return r
    for lay in a.layers:
        for st in lay.strips:
            for cb in st.channelbags:
                if o.animation_data.action_slot and cb.slot_handle != o.animation_data.action_slot.handle: continue
                for fc in cb.fcurves:
                    n = len(fc.keyframe_points); v = [0.0] * (2 * n); fc.keyframe_points.foreach_get('co', v); r[f'{fc.data_path}/{fc.array_index}'] = (v[::2], [round(x, 5) for x in v[1::2]])
    return r
S = dict(static=[], pend=[], moving=[])
for o in sc.objects:
    p = [round(x, 4) for x in o.matrix_world.translation]; ic = o.instance_collection.name if o.instance_type == 'COLLECTION' and o.instance_collection else ''
    if 'pendulum' in o.name and o.name.startswith('CLK'):
        c = curves(o).get('rotation_euler/1'); S['pend'].append(dict(name=o.name, p=p, f0=c[0][0] if c else None, step=(c[0][1] - c[0][0]) if c else None, a=c[1] if c else None))
    elif ic:
        c = curves(o)
        if ic.startswith(('ERT_leaf', 'ERT_clod', 'ERT_daisy')) and c:
            z = c.get('location/2'); x = c.get('location/0'); y = c.get('location/1'); S['moving'].append(dict(name=ic, f=z[0][::3], x=x[1][::3], y=y[1][::3], z=z[1][::3]))
        else: S['static'].append([ic, p, bool(c)])
    elif o.parent is None and o.name.split('_')[0] in ('CLK', 'PRP', 'JNR', 'LMP', 'ERT', 'BK'): S['static'].append([o.name, p, bool(o.animation_data)])
json.dump(S, open(out + '.tmp', 'w')); os.replace(out + '.tmp', out); print('DUMP', {k: len(v) for k, v in S.items()})
