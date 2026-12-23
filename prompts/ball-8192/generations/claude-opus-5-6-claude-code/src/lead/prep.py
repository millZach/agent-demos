"""shapes.json (broken pieces) + colliders.json (room) -> two flat text files for burst.cpp, everything in drum-local metres"""
import json, sys
Z0 = .95; B = '/root/work/ball/'
D = json.load(open(B + 'breaking/shapes.json')); P = D['pieces']; wd = sorted(D['wall_deg']); r3 = next(p for p in P if p['name'] == 'R3')
open(B + 'lead/wall.txt', 'w').write(f"{(wd[-1] - 360) if wd[-1] > 361 else wd[0]:.4f} {wd[0] if wd[-1] > 361 else wd[1]:.4f}\n")
with open(B + 'lead/pieces.txt', 'w') as f:
    f.write(f'{len(P)}\n')
    for p in P:
        c = p['com']; f.write(f"{p['name']} {p['mass']:.9g} {c[0]:.9g} {c[1]:.9g} {c[2]:.9g} " + ' '.join(f'{v:.9g}' for r in p['inertia'] for v in r) + f" {len(p['prisms'])}\n")
        for r in p['prisms']:
            f.write(f"{len(r['poly'])} {r['z0'] - c[2]:.9g} {r['z1'] - c[2]:.9g} " + ' '.join(f'{x - c[0]:.9g} {y - c[1]:.9g}' for x, y in r['poly']) + '\n')
S = json.load(open(B + 'workshop/colliders.json'))['shapes']; out = []; dyn = []
def one(s, pos, q):   # type x y z  qw qx qy qz  a b c d
    t = s['type']; h = f'{pos[0]:.9g} {pos[1]:.9g} {pos[2]:.9g} ' + ' '.join(f'{v:.9g}' for v in q)
    if t == 'box': a = s['size']; return f'1 {h} {a[0]/2:.9g} {a[1]/2:.9g} {a[2]/2:.9g} 0'
    if t == 'cylinder': return f"2 {h} {s['radius']:.9g} {s['height']/2:.9g} 0 0"
    if t == 'tube': return f"3 {h} {s['radius_in']:.9g} {s['radius_out']:.9g} {s['height']/2:.9g} 0"
    raise SystemExit('unknown ' + t)
def qmul(a, b): return [a[0]*b[0]-a[1]*b[1]-a[2]*b[2]-a[3]*b[3], a[0]*b[1]+a[1]*b[0]+a[2]*b[3]-a[3]*b[2], a[0]*b[2]-a[1]*b[3]+a[2]*b[0]+a[3]*b[1], a[0]*b[3]+a[1]*b[2]-a[2]*b[1]+a[3]*b[0]]
def qrot(q, v): r = qmul(qmul(q, [0, *v]), [q[0], -q[1], -q[2], -q[3]]); return r[1:]
for s in S:
    if s['type'] == 'plane':
        if s['name'] == 'W_floor': continue
        if s['name'] == 'W_ceiling': out.append(f'1 0 0 {-s["d"] + .2 - Z0:.9g} 1 0 0 0 5.4 5.4 .2 0'); continue
        if s['name'] == 'W_wall_window':
            op = s['openings']; x0 = -4.2; ys = [-4.8] + [v for o in op for v in (o['y0'], o['y1'])] + [4.4]
            for a, b in zip(ys[0::2], ys[1::2]): out.append(f'1 {x0-.2:.9g} {(a+b)/2:.9g} {2.6-Z0:.9g} 1 0 0 0 .2 {(b-a)/2:.9g} 2.7 0')
            for o in op:
                m, hh = (o['y0'] + o['y1']) / 2, (o['y1'] - o['y0']) / 2
                out.append(f"1 {x0-.2:.9g} {m:.9g} {(o['z0']-.04)/2-Z0:.9g} 1 0 0 0 .2 {hh:.9g} {(o['z0']-.04)/2:.9g} 0"); out.append(f"1 {x0-.2:.9g} {m:.9g} {(o['z1']+5.3)/2-Z0:.9g} 1 0 0 0 .2 {hh:.9g} {(5.3-o['z1'])/2:.9g} 0"); out.append(f"1 {o['glass_x']-.2:.9g} {m:.9g} {2.6-Z0:.9g} 1 0 0 0 .2 {hh:.9g} 2.7 0")
            continue
        n, d = s['normal'], s['d']; c = [n[i] * (d - .2) for i in range(3)]; c[2] = 2.6 - Z0; h = [.2 if abs(n[i]) > .5 else 5.2 for i in range(3)]; h[2] = 2.7
        out.append(f'1 {c[0]:.9g} {c[1]:.9g} {c[2]:.9g} 1 0 0 0 {h[0]:.9g} {h[1]:.9g} {h[2]:.9g} 0'); continue
    p = [s['pos'][0], s['pos'][1], s['pos'][2] - Z0]; q = s['quat_wxyz']
    if s['mass'] > 0:
        if s['type'] == 'compound': dyn.append((s, p, q, [one(c, c['pos'], c['quat_wxyz']) for c in s['parts']]))
        else: dyn.append((s, p, q, [f"4 0 0 0 1 0 0 0 {s['radius_bottom']:.9g} {s['radius_top']:.9g} {s['bottom_z']:.9g} {s['height']:.9g}"]))
    elif s['type'] == 'compound':
        for c in s['parts']: r = qrot(q, c['pos']); out.append(one(c, [p[i] + r[i] for i in range(3)], qmul(q, c['quat_wxyz'])))
    else: out.append(one(s, p, q))
with open(B + 'lead/room.txt', 'w') as f:
    f.write(f'{len(out)}\n' + '\n'.join(out) + f'\n{len(dyn)}\n')
    for s, p, q, L in dyn: f.write(f"{s['name']} {s['mass']:.9g} {p[0]:.9g} {p[1]:.9g} {p[2]:.9g} " + ' '.join(f'{v:.9g}' for v in q) + f' {len(L)}\n' + '\n'.join(L) + '\n')
print(len(P), 'pieces', len(out), 'fixed shapes', len(dyn), 'loose things')
