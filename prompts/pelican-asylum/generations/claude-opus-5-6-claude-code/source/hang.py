"""Hang the orderlies' capes and aprons with the cloth solver, into cache/.  blender -b -P hang.py -- a b [frames=52]"""
import os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'src'))
from assets import render, orderly, geo
from assets.pelican import STAND, Pelican
arg = sys.argv[sys.argv.index('--') + 1:]
o = dict(a.split('=') for a in arg if '=' in a)
for kind in [a for a in arg if '=' not in a]:
    render.clear()
    t = time.time()
    spec = orderly.SPECS[kind]
    class Bare(Pelican):            # only as far as the skin: the cloth needs no more
        def __init__(self):
            pass
    b = Bare()
    import numpy as np
    from assets.pelican import SHAPE, BODY, skeleton
    b.shape = dict(SHAPE, **orderly.GUARD); b.body_table = BODY; b.name = 'bare'; b.jacketed = True; b.seed = spec['seed']
    b.scruff, b.detail, b.lod, b.closeup, b.morphs, b.parts, b.worn = 0.8, 1.0, 1, False, [], [], []
    b.p = dict(STAND, **spec['carriage']); b.root = geo.empty('bare', None)
    b._frames(); b.bind, b.neck_pts = skeleton(b.p); b.muzzle_obs = []
    b._skin()
    g = orderly.Garb(b, spec)
    print('built pattern %.1f s, solid %d faces, cape %d verts' % (time.time() - t, len(g.solid[1]), len(g.cape['v'])), flush=True)
    g.hang(int(o.get('frames', 52)))
    print('built %s hung in %.1f s' % (kind, time.time() - t), flush=True)
