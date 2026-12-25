"""A tiny stand-in part (nested closed layers and copies) to test cutting and the microscope view. python testpart.py outdir"""
import sys, json, numpy as np, trimesh, os
o = sys.argv[1]; os.makedirs(o, exist_ok=True)
def ball(r, squash=(1.9, 1, 1), amp=0.05):
    m = trimesh.creation.icosphere(subdivisions=5, radius=1.0); n = m.vertices; w = 1 + amp * np.sin(n[:, 0] * 5 + 1) * np.sin(n[:, 1] * 4) ; m.vertices = n * w[:, None] * (np.array(squash) * 3 - 3 + r)[None]; return m
def shell(a, b): i = b.copy(); i.invert(); return trimesh.util.concatenate([a, i])
s = trimesh.Scene(); L = [('test.outer', shell(ball(3.0), ball(2.86)), 'ivory', 0.18), ('test.space', shell(ball(2.86), ball(2.62)), 'grey', 0.72), ('test.inner', shell(ball(2.62), ball(2.48)), 'amber', 0.15), ('test.fill', ball(2.48), 'rose', 0.5)]
for n, m, c, g in L: m.fix_normals = None; s.add_geometry(m, node_name=n, geom_name=n)
p = trimesh.creation.icosphere(subdivisions=2, radius=0.11); p.apply_scale([1, 1, 1.6]); s.add_geometry(p, node_name='test.protein', geom_name='test.protein')
rng = np.random.default_rng(1); q = rng.normal(0, 1, (3000, 3)); q = q / np.linalg.norm(q, axis=1)[:, None] * rng.random((3000, 1)) ** (1 / 3) * np.array([5.0, 2.1, 2.1]); r = rng.normal(0, 1, (3000, 4)); r /= np.linalg.norm(r, axis=1)[:, None]
np.concatenate([q, r, rng.uniform(0.7, 1.3, (3000, 1))], 1).astype('f4').tofile(o + '/test.protein.bin'); s.export(o + '/test.glb')
json.dump(dict(part='test', nm_per_unit=100, layers=[dict(name=n, colour=c, em_grey=g) for n, m, c, g in L], instances=[dict(name='protein', mesh='test.protein', file='test.protein.bin', count=3000, colour='liver', em_grey=0.3, shake=0.004)]), open(o + '/test.json', 'w'))
