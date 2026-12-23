"""Test pictures. bl shot.py <preset> [WxH] [spp]   writes out/earth/<preset>.png"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ertlib import *
a = args(); what = a[0]; W, H = map(int, (a[1] if len(a) > 1 else '960x540').split('x')); spp = int(a[2]) if len(a) > 2 else 48
out = f'{ROOT}out/earth/{what}.png'; wipe(); sc = bpy.context.scene
HD = TEX + 'kloofendal_48d_partly_cloudy_puresky/kloofendal_48d_partly_cloudy_puresky_2k.hdr'


def inst(c, loc=(0, 0, 0), rot=(0, 0, 0), s=1.):
    e = bpy.data.objects.new('I', None); e.instance_type = 'COLLECTION'; e.instance_collection = c; e.location = loc; e.rotation_euler = rot; e.scale = (s,) * 3; sc.collection.objects.link(e); return e


def tube_below():
    mb = MB(); th = np.linspace(0, 6.2832, 64, endpoint=False); mb.add(np.concatenate([np.stack([1.7 * np.cos(th), 1.7 * np.sin(th), np.full(64, z)], 1) for z in (-5, -14)]), grid_faces(64, 2, True), mat=NT('dark').done((.03, .022, .016), .9)); mb.obj('below')


if what.startswith('band'):        # the bare stretch she turns past, with stand-ins for the director's wall and lamps
    sc.collection.children.link(load('mouth')['ERT_mouth']); world(HD, 1.0, rot=.6)
    a_ = float(a[3]) if len(a) > 3 else .8; dz = float(a[4]) if len(a) > 4 else 0; mb = MB(); th = np.linspace(0, 6.2832, 128, endpoint=False); mb.add(np.concatenate([np.stack([1.79 * np.cos(th), 1.79 * np.sin(th), np.full(128, z)], 1) for z in (-4.6, -9.2)]), grid_faces(128, 2, True), mat=NT('dark').done((.05, .03, .016), .9)); mb.obj('below')
    d = Vector((math.cos(a_), math.sin(a_), 0)); lamp(tuple(d * .55 + Vector((-d.y, d.x, 0)) * .75 + Vector((0, 0, -4.9 + dz))), 26, r=.04); lamp(tuple(d * .5 - Vector((-d.y, d.x, 0)) * .9 + Vector((0, 0, -3.6 + dz))), 9, (1, .75, .5), .05)
    out = out.replace('band', f'band{a_:.1f}_{-dz:.0f}'); camera(tuple(-d * .25 + Vector((0, 0, -4.05 + dz))), tuple(d * 1.6 + Vector((0, 0, -4.45 + dz))), 24); cycles(W, H, spp, out, .9)
elif what.startswith('mouth'):
    c = load('mouth')['ERT_mouth']; sc.collection.children.link(c); tube_below(); world(HD, 1.0, rot=.6)
    if what == 'mouth_lip':
        camera((.12, .10, -.32), (-.40, -.28, -.02), 24)
    elif what == 'mouth_lamp':
        world(HD, .15); lamp((.1, .1, -1.35), 14, (1, .8, .6), .05); camera((.25, .2, -1.5), (-.8, -.5, -1.65), 24)
    elif what == 'mouth_wall':
        camera((.25, .2, -1.5), (-.8, -.5, -1.65), 24)
    else:
        z = {'mouth1': -1., 'mouth2': -2.5, 'mouth5': -5.}[what]; camera((.02, .03, z), (.0, .0, 0.), {'mouth1': 20, 'mouth2': 24, 'mouth5': 30}[what])
    ex = {'mouth1': 0, 'mouth2': 1.6, 'mouth5': 3.2, 'mouth_lip': .3, 'mouth_wall': 1.6, 'mouth_lamp': 0}[what]
    cycles(W, H, spp, out, ex)
elif what.startswith('heap'):
    c = load('leaves', ['ERT_heap'])['ERT_heap']; sc.collection.children.link(c)
    mb = MB(); mb.add([[-3, -3, 0], [3, -3, 0], [3, 3, 0], [-3, 3, 0]], [[0, 1, 2, 3]], mat=NT('fl').done((.05, .045, .04), .8)); mb.obj('fl'); world(None, .3, (.01, .011, .014))
    if what == 'heap':
        lamp((-.35, -.75, .95), 60); camera((.15, -1.75, 1.15), (0, -.1, .28), 32, focus=1.75)
    elif what == 'heap_close':
        lamp((-.38, -.62, .80), 28); camera((.12, -.95, .72), (.02, -.45, .42), 40, focus=.57, f=5.6)
    elif what == 'heap_top':
        lamp((.5, -.3, 1.0), 60); camera((0.05, -.25, 1.75), (0, 0, .4), 26, focus=1.3)
    cycles(W, H, spp, out, .3)
elif what.startswith('leaf'):
    cs = load('leaves', [f'ERT_leaf_{i:02d}' for i in range(1, 13)] + [f'ERT_stick_{i:02d}' for i in range(1, 9)])
    for i in range(12):
        inst(cs[f'ERT_leaf_{i+1:02d}'], ((i % 6 - 2.5) * .15, (1 - i // 6) * .19 + .02, .02), (0, 0, .15 * (i % 3 - 1)))
    for i in range(8):
        inst(cs[f'ERT_stick_{i+1:02d}'], (-.25 + (i % 2) * .52, -.13 - .035 * i, .012))
    mb = MB(); mb.add([[-3, -3, -.004], [3, -3, -.004], [3, 3, -.004], [-3, 3, -.004]], [[0, 1, 2, 3]], mat=NT('fl').done((.09, .085, .08), .8)); mb.obj('fl'); world(None, 1, (.02, .022, .026))
    lamp((-.7, .5, .55), 60); lamp((.8, -.4, .7), 20); camera((0, -.55, 1.1), (0, 0, 0), 40); cycles(W, H, spp, out, .2)
elif what.startswith('small'):
    cs = load('small'); world(None, 1, (.03, .033, .04))
    if what == 'small':
        x = -.17
        for i in range(5):
            inst(cs[f'ERT_clod_{i+1:02d}'], (x, 0, .11)); x += .045 + .008 * i
        for i in range(3):
            inst(cs[f'ERT_daisy_{i+1:02d}'], (.12 + .05 * i, 0, .115), (0, .3 * (i - 1), 0))
        inst(cs['ERT_petal'], (.085, -.02, .07)); inst(cs['ERT_daisychain'], (0.03, 0, 0), (.5, 0, 0))
        lamp((-.25, -.3, .3), 9, r=.02); lamp((.4, -.1, .25), 4); camera((0, -.55, .16), (.02, 0, .055), 45)
    else:
        x = -1.5
        for i in range(8):
            inst(cs[f'ERT_root_{i+1:02d}'], (x, 0, 1.15)); x += .33 + .045 * i
        mb = MB(); mb.add([[-3, 0, -3], [3, 0, -3], [3, 0, 3], [-3, 0, 3]], [[0, 1, 2, 3]], mat=NT('fl').done((.10, .085, .07), .8)); mb.obj('fl')
        lamp((-1.5, -1.6, 1.3), 420); lamp((1.6, -1.8, .4), 150); camera((0, -4.6, .2), (0, 0, .1), 42)
    cycles(W, H, spp, out, .2)
elif what.startswith(('land', 'walk')):       # the last picture of the film: sitting in the leaves, looking along the tunnel
    for n, c in load(ROOT + 'assets/earth.blend', ['ERT_heap', 'ERT_passage']).items():      # the delivered file itself
        if n in ('ERT_heap', 'ERT_passage'):
            sc.collection.children.link(c)
    import plan
    world(None, .3, (.012, .013, .017))
    for h in plan.HOOKS:
        lamp((h[0], h[1], h[2] - .42), 45, r=.02)
    lamp((-.55, -.9, 2.3), 170, r=.05)
    if what == 'walk':
        camera((.05, .9, 1.12), (0, 4.2, .25), 27)
    elif what == 'walk3':
        camera((.1, 1.3, 1.12), (-.15, 2.3, .0), 32)
    elif what == 'walk2':
        camera((.0, 1.0, 1.12), (.75, 2.9, .75), 35)
    elif what == 'land':
        camera((.0, -.35, 1.0), (0, 4, .82), 27)
    elif what == 'land_left':
        camera((.0, -.35, 1.0), (-1.25, 1.1, .85), 45)
    elif what == 'land_leaves':
        camera((.0, -.55, 1.0), (.1, .35, .30), 40)
    cycles(W, H, spp, out, .4)
elif what.startswith('pass'):
    c = load('passage')['ERT_passage']; sc.collection.children.link(c); world(None, .3, (.01, .011, .014))
    import json
    import plan
    if what != 'pass_well':
        for h in plan.HOOKS:
            lamp((h[0], h[1], h[2] - .42), 45, r=.02)
    if what == 'pass_well':
        lamp((-.5, -.3, 1.1), 90); lamp((0, plan.HOOKS[0][1], 1.7), 45); camera((.0, -1.45, 1.15), (0, 1.7, .95), 20)
    elif what == 'pass_tunnel':
        camera((.15, 1.2, .95), (0, 9, .95), 24)
    elif what == 'pass_hall':
        camera((.25, 6.1, 1.25), (-.15, 14, 1.0), 22)
    elif what == 'pass_door':
        camera((.7, 8.7, 1.2), (-1.5, 9.7, .85), 24)
    elif what == 'pass_floor':
        camera((.3, 6.6, .75), (-.1, 8.6, 0), 26)
    elif what == 'pass_end':
        camera((.4, 16.4, 1.1), (0, 19.7, .75), 26)
    cycles(W, H, spp, out, .4)
