"""A square still of every year, in its real cradle: stills.py -- <decade> [size spp] [only these years ...]   e.g.  -- 1980 1440 192"""
import sys; sys.path[:0] = ['/root/work/lastminute/src', '/root/work/lastminute']
from stage import *; import timeline as tl
from parts import drum as D, well
a = sys.argv[sys.argv.index('--') + 1:]; OUT = 'out/stills_v1'; dec, size, spp = int(a[0]), int(a[1]) if len(a) > 1 else 1440, int(a[2]) if len(a) > 2 else 192; Y = [int(x) for x in a[3:]] or [y for y in range(dec, dec + 10) if 1940 <= y <= 2026]
fresh(); setup((size, size), spp, blur=False, noise=.012); well.build('years', rows=(dec, dec), drums=False, deep=dec - 20, lamps_to=dec); bake([well.pose], range(1919, 1922), 60); c = coll('still'); near = {}
for y in range(dec, dec + 10):
    if 1940 <= y <= 2026: near[y] = D.year(y, 'wall', c); near[y].location = cradle(y)
hazed = False
for y in Y:
    p = cradle(y); near[y].hide_render = True; o = D.year(y, 'still', c); o.location = p; s = 1 if p.x < 0 else -1
    if not hazed: haze('well'); hazed = True
    lamp('soft', c, p + Vector((-3.5 * s, -7.5, -2.5)), 'AREA', p, 260, 3.0, (1, .92, .82)); camera(p + Vector((-2.3 * s, -7.6, 2.1)), p + Vector((.12 * s, .6, -.02)), 47)
    render(f'{OUT}/{y}', 1920); os.remove(f'{ROOT}/{OUT}/{y}.exr'); bpy.data.objects.remove(bpy.data.objects['soft'], do_unlink=True); me = o.data; bpy.data.objects.remove(o, do_unlink=True); bpy.data.meshes.remove(me); near[y].hide_render = False
