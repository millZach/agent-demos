"""curves.py -- <film.blend> : every movement in the film, looked at between whole frames. A turn stored with its sign changed, or a jump from one frame to the next, makes a thing spin or
smear inside one exposure although every whole frame looks right."""
import bpy, sys, os, numpy as np
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(sys.argv[sys.argv.index('--') + 1])); users = {}
for o in bpy.data.objects:
    ad = o.animation_data
    if not ad: continue
    if ad.action: users.setdefault(ad.action.name, []).append(o.name)
    for t in ad.nla_tracks:
        for s in t.strips:
            if s.action: users.setdefault(s.action.name, []).append(f'{o.name} from {s.frame_start:.0f}')
n = 0; out = []
for a in bpy.data.actions:
    if a.name not in users: continue
    G = {}
    for la in a.layers:
        for st in la.strips:
            for cb in st.channelbags:
                for fc in cb.fcurves: G.setdefault(fc.data_path, {})[fc.array_index] = fc
    for path, d in G.items():
        if 'hide' in path or 'energy' in path or 'frame' in path: continue
        k = sorted(d); r = [d[i].range() for i in k]; f0, f1 = int(np.ceil(min(x[0] for x in r))), int(max(x[1] for x in r)); n += 1
        if f1 - f0 < 2: continue
        F = np.arange(f0, f1 + 1); V = np.array([[d[i].evaluate(float(f)) for f in F] for i in k]).T
        if path.endswith('quaternion') and len(k) == 4:
            q = V / np.maximum(np.linalg.norm(V, axis=1, keepdims=True), 1e-9); dot = (q[1:] * q[:-1]).sum(1); ang = np.degrees(2 * np.arccos(np.clip(np.abs(dot), 0, 1)))
            for i in np.nonzero(dot < 0)[0]: out.append((999, f'FLIP {a.name} {path} between {F[i]} and {F[i] + 1}, real turn {ang[i]:.1f} deg | {users[a.name][:3]}'))
            m = np.median(ang)
            for i in np.nonzero(ang > 25)[0]: out.append((ang[i], f'TURN {a.name} {path} {ang[i]:.0f} deg between {F[i]} and {F[i] + 1} | {users[a.name][:3]}'))
        elif 'euler' in path:
            D = np.abs(np.diff(V, axis=0)).max(1)
            for i in np.nonzero(D > np.radians(30))[0]: out.append((np.degrees(D[i]), f'SPIN {a.name} {path} {np.degrees(D[i]):.0f} deg between {F[i]} and {F[i] + 1} | {users[a.name][:3]}'))
        elif path == 'location' or path.endswith('.location'):
            D = np.linalg.norm(np.diff(V, axis=0), axis=1); e = np.array([np.median(D[max(0, i - 5):i + 6]) for i in range(len(D))])
            for i in np.nonzero(D > 4 * e + .02)[0]: out.append((D[i], f'JUMP {a.name} {path} {D[i]:.3f} m between {F[i]} and {F[i] + 1}, usual {e[i]:.4f} | {users[a.name][:3]}'))
print('curves looked at', n)
for s, t in sorted(out, key=lambda x: -x[0])[:60]: print(t[:260])
print('done', len(out)); sys.stdout.flush(); os._exit(0)
