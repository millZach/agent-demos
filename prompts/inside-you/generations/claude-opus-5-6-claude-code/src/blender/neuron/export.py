"""Browser version of the whole neuron: tubes from the skeleton, the cell body, insulation, spines as copies.
   python export.py skeleton.npz surface2.npz fibres.npz outdir"""
import sys, os, json, numpy as np, trimesh
from scipy.spatial import cKDTree
sk, su, fi, out = sys.argv[1:5]; os.makedirs(out, exist_ok=True); k = np.load(sk); pos, par, r = k['pos'].astype('f8'), k['par'], k['r'].astype('f8'); N = len(pos)
Y = lambda p: np.stack([p[..., 0], p[..., 2], -p[..., 1]], -1)                         # z up -> y up
kids = [[] for _ in range(N)]
for i in range(1, N): kids[par[i]].append(i)
lead = [max(c, key=lambda j: r[j]) if c else -1 for c in kids]; runs = []               # the thickest child carries the tube on
for i in range(1, N):
    if lead[par[i]] != i or par[i] == 0:
        c = [par[i], i]
        while lead[c[-1]] >= 0: c.append(lead[c[-1]])
        runs.append(np.array(c))
V, F, n0 = [], [], 0
MID = np.array([0.6, 0, -12.5]); sd = np.load(su); near_body = sd['v'][np.linalg.norm(sd['v'] - MID, axis=1) < 110].astype('f8'); skin = cKDTree(near_body)
def tube(p, q, sides, cap=True, fit=False):
    global n0
    t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1)[:, None] + 1e-9; a = np.cross(t, [0.05, 1, 0.02]); a /= np.linalg.norm(a, axis=1)[:, None] + 1e-9; b = np.cross(t, a); g = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    v = (p[:, None] + q[:, None, None] * (np.cos(g)[None, :, None] * a[:, None] + np.sin(g)[None, :, None] * b[:, None])).reshape(-1, 3); m = len(p)
    if fit:                                                                           # near the body the tube lies exactly on the real surface
        o = v - np.repeat(p, sides, 0); o /= np.linalg.norm(o, axis=1)[:, None] + 1e-9; R = np.repeat(q, sides)[:, None]; T = np.linspace(0.75, 2.3, 26)[None] * R; e, _ = skin.query(np.repeat(p, sides, 0)[:, None] + o[:, None] * T[..., None], workers=2); e = np.where(e < 0.5, e, 9.); b_ = np.argmin(e + 0.12 * np.abs(T / R - 1), 1); hit = (e[np.arange(len(v)), b_] < 0.5) & (np.linalg.norm(v - MID, axis=1) > 60); v = np.where(hit[:, None], np.repeat(p, sides, 0) + o * (T[np.arange(len(v)), b_][:, None] - 0.05), v)
    i = np.arange(m - 1)[:, None] * sides; j = np.arange(sides)[None]; A, B, C, D = i + j, i + (j + 1) % sides, i + sides + (j + 1) % sides, i + sides + j
    f = np.concatenate([np.stack([A, B, C], -1).reshape(-1, 3), np.stack([A, C, D], -1).reshape(-1, 3)]); v = np.concatenate([v, [p[0]], [p[-1] + t[-1] * q[-1] * 0.8]]); e = np.arange(sides); o = (m - 1) * sides
    f = np.concatenate([f, np.stack([np.full(sides, m * sides), (e + 1) % sides, e], -1), np.stack([np.full(sides, m * sides + 1), o + e, o + (e + 1) % sides], -1)]); V.append(v); F.append(f + n0); n0 += len(v)
for c in runs:
    thick = r[c[1:]].max(); step = 1 if thick > 1.6 else 2 if len(c) > 5 else 1; keep = np.unique(np.concatenate([np.arange(0, len(c), step), [len(c) - 1]])); c = c[keep]; q = r[c].copy(); q[0] = min(q[0], q[1] * 1.25)
    far = np.linalg.norm(pos[c] - MID, axis=1); q = q * np.interp(far, [58, 64], [0.86, 1]); tube(pos[c], q, 20 if thick > 2.6 else 12 if thick > 1.6 else 7 if thick > 0.8 else 5, fit=thick > 1.6 and far.max() > 58)
deep = np.load(fi.replace('.npz', '_shade.npy')); tree = cKDTree(Y(sd['spine_at']))
def near_shade(p): e, i = tree.query(p, k=6, workers=2); s = np.where(e.min(1) > 6, 235, deep[i].mean(1)); w = np.clip((np.linalg.norm(p - Y(MID), axis=1) - 32) / 45, 0, 1); return (235 * (1 - w) + s * w).astype('u1')
def geom(name, scene, shade_near=False):
    global V, F, n0
    m = trimesh.Trimesh(Y(np.concatenate(V)), np.concatenate(F), process=False); V, F, n0 = [], [], 0
    if m.volume < 0: m.invert()
    if shade_near: c = np.repeat(near_shade(m.vertices)[:, None], 4, 1); c[:, 3] = 255; m.visual = trimesh.visual.ColorVisuals(m, vertex_colors=c)
    m.vertex_normals; scene.add_geometry(m, node_name=name, geom_name=name); return len(m.faces)
S = trimesh.Scene(); count = {'branches': geom('neuron.branches', S, True)}
for c in runs:                                                                          # the same branches with far fewer triangles, for seeing the whole cell
    thick = r[c[1:]].max(); st = 3 if thick > 1.6 else 5; keep = np.unique(np.concatenate([[0], np.arange(1, len(c), st), [len(c) - 1]])); c = c[keep]; q = r[c].copy(); q[0] = min(q[0], q[1] * 1.25); tube(pos[c], q, 7 if thick > 1.6 else 4 if thick > 0.8 else 3)
count['branches_far'] = geom('neuron.branches_far', S, True)
Z = np.load(fi)
for kind in ('basket', 'climbing'):
    for i in range(len(Z['cut']) - 1):
        a_, b_ = Z['cut'][i], Z['cut'][i + 1]; q_ = Z['r'][a_:b_].astype('f8')
        if (q_.min() < 0.25) == (kind == 'basket'): m_ = np.arange(len(q_)); keep = (m_ % (2 if kind == 'climbing' else 3) == 0) | (m_ == len(q_) - 1) | (q_ > q_.min() * 1.25) | (np.append(q_[1:], 0) > q_.min() * 1.25); tube(Z['p'][a_:b_][keep].astype('f8'), q_[keep], 6 if kind == 'climbing' else 5)   # every point of a swelling, fewer between
    count[kind] = geom('neuron.' + kind, S, kind == 'climbing')
for i in range(len(Z['cut']) - 1):
    a_, b_ = Z['cut'][i], Z['cut'][i + 1]; q_ = Z['r'][a_:b_].astype('f8')
    if q_.min() < 0.25: keep = np.unique(np.append(np.arange(0, b_ - a_, 7), b_ - a_ - 1)); tube(Z['p'][a_:b_][keep].astype('f8'), np.full(len(keep), q_.mean() * 1.15), 3)
count['basket_far'] = geom('neuron.basket_far', S)
rt = np.load(os.path.dirname(os.path.abspath(su)) + '/root.npz'); b = trimesh.Trimesh(Y(rt['v'].astype('f8')), rt['f'], process=False)     # the body and the roots of its branches: a piece of the real surface (root.py)
co = np.repeat(near_shade(b.vertices)[:, None], 4, 1); co[:, 3] = 255; b.visual = trimesh.visual.ColorVisuals(b, vertex_colors=co); b.vertex_normals; S.add_geometry(b, node_name='neuron.body', geom_name='neuron.body'); count['body'] = len(b.faces)
ax, ar, ad = k['axon'].astype('f8'), k['axon_r'].astype('f8'), k['axon_d']; tube(ax[::2], ar[::2], 12); count['fibre'] = geom('neuron.fibre', S); s0 = 42.0
while s0 < ad[-1] - 5:
    s1 = min(s0 + 88, ad[-1]); s = np.linspace(s0, s1, 60); tube(np.stack([np.interp(s, ad, ax[:, i]) for i in range(3)], 1), 0.66 + 0.62 * np.clip(np.minimum(s - s0, s1 - s) / 2.6, 0, 1) ** 0.5, 12); s0 = s1 + 1.6
count['insulation'] = geom('neuron.insulation', S)
z = np.array([-0.08, 0.62, 0.90, 1.08]) * 1.2; q = np.array([0.10, 0.085, 0.215, 0.12]); bent = lambda z: np.stack([z * 0 + 0.05 * np.sin(z * 2), z * 0, z], 1); keepY = Y; Y = lambda p: p; tube(bent(z), q, 4); count['spine_far'] = geom('neuron.spine_far', S)
z1 = np.array([0.0, 0.86]) * 1.2; tube(bent(z1), np.array([0.075, 0.20]), 3); count['spine_dot'] = geom('neuron.spine_dot', S)
z = np.array([-0.08, 0.25, 0.55, 0.69, 0.79, 0.91, 1.02, 1.09]) * 1.2; tube(bent(z), np.array([0.135, 0.092, 0.086, 0.135, 0.205, 0.225, 0.165, 0.075]), 7); count['spine'] = geom('neuron.spine', S); Y = keepY
d = np.load(su); at, dr, sc = Y(d['spine_at']), Y(d['spine_dir']), d['spine_scale']; c = np.random.default_rng(3).permutation(len(at)); at, dr, sc = at[c], dr[c], sc[c]; deep[c].tofile(out + '/neuron.spine.shade.bin')     # shuffled, so fewer copies thin out evenly
quat = np.stack([-dr[:, 1], dr[:, 0], np.zeros(len(dr)), 1 + dr[:, 2]], 1); quat[quat[:, 3] < 1e-4] = [1, 0, 0, 0]; quat /= np.linalg.norm(quat, axis=1)[:, None]                 # turns +z onto the direction
lo, span = at.min(0), np.ptp(at, axis=0)                                                  # packed: 10 bytes for each spine instead of 32
np.concatenate([np.round((at - lo) / span * 65535).astype('<u2').view('u1').reshape(-1, 6), np.round(dr * 127).astype('i1').view('u1'), np.round(np.clip(sc / 2, 0, 1) * 255).astype('u1')[:, None]], 1).tofile(out + '/neuron.spine.bin'); S.export(out + '/raw.glb')
L = lambda n, c, g, until=None, start=None, **k: {**dict(name='neuron.' + n, colour=c, em_grey=g, look=k), **({'until': until} if until else {}), **({'from': start} if start else {})}   # until, from: distance of the camera at which the coarse version takes over
json.dump(dict(part='neuron', nm_per_unit=1000, slice_nm=100000, stain=130, micro_cut=0.01, tint=[1.0, 0.93, 0.80], micro_name='Golgi stain', layers=[L('branches', 'ivory', 0.55, until=420, grain=0.9, bump=0.2, depth=0.8), L('branches_far', 'ivory', 0.55, start=420, grain=1.6, bump=0, depth=0.8), L('basket_far', 'grey', 0.45, start=230, grain=2, bump=0), L('body', 'ivory', 0.55, grain=0.9, bump=0.2, depth=0.8), L('fibre', 'ivory', 0.5, grain=1.5), L('insulation', 'bone', 0.15, grain=1.2, wet=0.6), L('basket', 'grey', 0.45, until=230, grain=2, bump=0), L('climbing', 'rose', 0.45, grain=2, bump=0)],
    instances=[dict(name='spines', mesh='neuron.spine', file='neuron.spine.bin', count=len(at), colour='bone', em_grey=0.5, shade='neuron.spine.shade.bin', tile=45, near=260, mesh_far='neuron.spine_far', far_beyond_units=75, mesh_dot='neuron.spine_dot', dot_beyond_units=170, packed=dict(min=lo.tolist(), size=span.tolist()), look=dict(depth=0.5, wet=0.3))], views=[dict(name='whole', position=[-250, 190, 1130], target=[4, 112, 0], fov=27), dict(name='cell body', position=[-62, 20, 128], target=[1, -8, 0], fov=27), dict(name='branch tips', position=[36, 262, 58], target=[30, 258, 0], fov=26), dict(name='along the fan', position=[-420, 60, 210], target=[-20, 130, 0], fov=34)]), open(out + '/neuron.json', 'w'))
print(count, len(at), 'spines')
