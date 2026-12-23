"""no pictures, no card: does anything jump from one frame to the next, and does a piece of the film start with the same things in the same places as the piece before ends?
nice -n 10 blender -b --factory-startup -t 2 -P lead/jumps.py -- <piece>        then: py/bin/python lead/joins.py"""
import sys; sys.path[:0] = ['/root/work/lastminute/src', '/root/work/lastminute']
from stage import *
import common, timeline as tl, cam, assembly, json, time as _t
seg = sys.argv[sys.argv.index('--') + 1]; ORDER = ['roof', 'fall', 'well', 'swap', 'years', 'dive', 'stone', 'rise', 'new', 'up', 'tick', 'midnight']; CUT = [0, 4.6, 7.86, 15.9, 24.1, 31.9, 35.4, 37.7, 40.1, 48.4, 51.8, 56.0, 60.0]; i = ORDER.index(seg); t0, t1 = CUT[i], CUT[i + 1]
fresh(60); poses = assembly.build(seg); objs = list(dict.fromkeys(common.DYN)); vals = [v for v in common.DYNV]; print('[j] example of a changing number:', vals[0] if vals else None)
def getv(v):
    try: return float(v[0]() if callable(v[0]) else v[0].path_resolve(v[1])[v[2]] if v[2] >= 0 else v[0].path_resolve(v[1]))
    except Exception: return float('nan')
def snap(t):
    for p in poses: p(t)
    bpy.context.view_layer.update(); out = {}
    for o in bpy.data.objects:
        if o.hide_render or o.type not in ('MESH', 'LIGHT', 'CURVE'): continue
        m = o.matrix_world; k = o.name; out[k] = [round(x, 3) for x in m.translation] + [round(m.to_scale().x, 3), len(o.data.vertices) if o.type == 'MESH' else round(o.data.energy, 1) if o.type == 'LIGHT' else 0] + [round(x, 3) for x in m.to_euler()]
    return out
os.makedirs('/root/work/lastminute/out/joins', exist_ok=True); json.dump(dict(first=snap(t0), last=snap(t1)), open(f'/root/work/lastminute/out/joins/{seg}.json', 'w'))
F = np.arange(round(t0 * 60) - 1, round(t1 * 60) + 2); P = np.zeros((len(F), len(objs), 3)); A = np.zeros((len(F), len(objs), 4)); S = np.zeros((len(F), len(objs), 3)); H = np.zeros((len(F), len(objs)), bool); V = np.zeros((len(F), len(vals)))
for n, f in enumerate(F):
    for p in poses: p(f / 60)
    for k, o in enumerate(objs): P[n, k] = o.location; A[n, k] = o.rotation_quaternion; S[n, k] = o.scale; H[n, k] = o.hide_render
    for k, v in enumerate(vals): V[n, k] = getv(v)
for n in range(1, len(F)): s = np.sign((A[n] * A[n - 1]).sum(-1)); A[n] *= np.where(s == 0, 1, s)[:, None]
d1 = np.linalg.norm(np.diff(P, axis=0), axis=-1); d2 = np.linalg.norm(np.diff(P, 2, axis=0), axis=-1); r1 = 2 * np.degrees(np.arccos(np.clip(np.abs((A[1:] * A[:-1]).sum(-1)), 0, 1))); L = []
cm = np.array([cam.state(f / 60)[0] for f in F])
for k, o in enumerate(objs):      # a jump (dust and grit fade by themselves)
    if o.name.startswith(('dust', 'grit')): continue
    # a jump: the step changes by much more than the steps around it
    for n in np.argsort(-d2[:, k])[:3]:
        a = d2[n, k]; near = np.median(d2[max(0, n - 6):n + 7, k]); dist = np.linalg.norm(P[n + 1, k] - cm[n + 1])
        if a > .004 and a > 6 * near and dist < 90 and not (H[n + 1, k] and H[n + 2 if n + 2 < len(F) else n + 1, k]): L.append((a / max(dist, .3), f'{F[n + 1] / 60:6.3f} s  {o.name:28s} step changes by {a:.3f} m ({dist:.1f} m from the camera)'))
    n = int(np.argmax(r1[:, k])); near = np.median(r1[max(0, n - 6):n + 7, k])
    if r1[n, k] > 2 and r1[n, k] > 6 * near + .5: L.append((r1[n, k] / 60, f'{F[n + 1] / 60:6.3f} s  {o.name:28s} turns by {r1[n, k]:.1f} degrees in one frame'))
    for n in np.nonzero(H[1:, k] != H[:-1, k])[0]:
        dist = np.linalg.norm(P[n + 1, k] - cm[n + 1]); L.append((.02 if dist > 60 else .1, f'{F[n + 1] / 60:6.3f} s  {o.name:28s} {"disappears" if H[n + 1, k] else "appears"} ({dist:.1f} m from the camera)'))
for q, s in sorted(L, reverse=True)[:40]: print(f'[j] {seg} {s}')
W = []
for k, v in enumerate(vals):
    x = V[:, k]; m = np.nanmax(np.abs(x)) if np.isfinite(x).any() else 0
    if m <= 0 or str(v[1]) == 'hide_render': continue
    j = np.abs(np.diff(x)) / m; n = int(np.nanargmax(j))
    if j[n] > .12: W.append((j[n], f'{F[n + 1] / 60:6.3f} s  {getattr(v[0], "name", v[0])} {str(v[1])[:60]} jumps by {100 * j[n]:.0f} % of its largest value ({x[n]:.3g} to {x[n + 1]:.3g})'))
for q, s in sorted(W, reverse=True)[:25]: print(f'[j] {seg} value {s}')
print(f'[j] {seg}: {len(objs)} moving things, {len(vals)} changing numbers, {len(F)} frames looked at')
