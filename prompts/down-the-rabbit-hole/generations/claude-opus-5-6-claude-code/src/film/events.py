"""lists every moment at which something is switched on or off inside one section, with its place as seen by the camera.
blender -b build/sec/<film>_<first>_<last>.blend -P src/film/events.py"""
import bpy, re
import numpy as np
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

sc = bpy.context.scene; m = re.search(r'_(\d{4})_(\d{4})\.blend', bpy.data.filepath); A, B = int(m.group(1)), int(m.group(2)); ev = []


def curves(idb):
    ad = idb.animation_data
    if not ad or not ad.action: return []
    try: return list(ad.action.fcurves)
    except AttributeError: pass
    out = []
    for la in ad.action.layers:
        for st in la.strips:
            for cb in st.channelbags:
                if ad.action_slot is None or cb.slot_handle == ad.action_slot.handle: out += list(cb.fcurves)
    return out


for o in sc.objects:
    for fc in curves(o):
        if fc.data_path == 'hide_render':
            v = [round(fc.evaluate(f)) for f in range(A, B + 1)]
            for i in range(1, len(v)):
                if v[i] != v[i - 1]: ev.append((A + i, o.name, o.type, 'off' if v[i] else 'on'))
for f in sorted({e[0] for e in ev}):
    for q in (f - 1, f):
        sc.frame_set(q); cam = sc.camera
        for e in ev:
            if e[0] != f or (q == f) != (e[3] == 'on'): continue
            o = bpy.data.objects[e[1]]; p = o.matrix_world.translation; c = world_to_camera_view(sc, cam, p); d = (p - cam.matrix_world.translation).length
            w = ' %.1f W' % o.data.energy if o.type == 'LIGHT' else ''
            print('EVENT %4d %5.2fs %-3s %-6s %-44s in picture (%.2f, %.2f) depth %.2f, %.2f m from her eye%s' % (f, f / 60, e[3], e[2], e[1], c.x, c.y, c.z, d, w))
print('EVENTS', A, B, len(ev))
