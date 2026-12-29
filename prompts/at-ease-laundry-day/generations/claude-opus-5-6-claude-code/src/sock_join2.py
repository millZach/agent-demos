"""New table of the red sock (2026-12-28): the old one, the insert and the new pieces -> sock_move.npz. Everything not named stays bit for bit.
  blender -b -t 1 -P sock_join2.py -- <old sock_move.npz> <out.npz> [i=<insert.npz>] [a=<a.npz from 14.20 to 19.95>] [c=<drape.npz from 42.70>[,<rest.npz from 47.60>]]
Keys added: insP (229 pictures of the insert, packed like P), insmid, inspin; day2 (the two old pictures after 14.20) and daypin2, so that nothing is ever drawn between day and night."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sock, sock_bake as B, line_move as line
sys.modules.setdefault('sock_bake', B)
CUT, NI = 14.2, 229
q = sys.argv[sys.argv.index('--') + 1:]; o = dict(k.split('=', 1) for k in q[2:])
d = np.load(q[0]); z = {k: d[k] for k in d.files}
A = z['P']
for a in (2, 1, 0): A = np.cumsum(A, axis=a, dtype=np.int16)
Q, T0 = float(z['scale']), float(z['T0']); mid = z['mid'].copy(); raw = A.reshape(len(A), -1, 3).copy(); pin, op = z['pin'].copy(), z['open'].copy()
n = lambda t: int(round((t - T0) * 60)); kc = n(CUT); e0 = int(z['exact0'])
full = lambda k: mid[k] + (z['exact'][k - e0] if 0 <= k - e0 < len(z['exact']) else raw[k] * Q)


def push(P, t, M, O, new):
    """as clear() in sock_bake, for these pictures; tells how much was moved"""
    r = np.zeros(3)
    for k in range(len(P)):
        s = t[k]; p = P[k]
        if s < 15.4 or s > 43.5: r[0] = max(r[0], B.off_rope(p, s, .0062))
        if s < 15.12 or s > 46.3:
            r[1] = max(r[1], B.squeeze(p, M[k], O[k], .25 * max(0., s - B.BREAK) if s < 20 else 0., (.0035, .0085) if s < 20 else (.0015, .0055), False)); B.off_rope(p, s, .0050)
            r[2] = max(r[2], B.boards(p, M[k], O[k], None, 0., .0057, 0.))
    print(new, 'moved off the rope', *(r * 1000).round(2), 'mm: rope, squeezed between the boards, deepest still in the wood'); return P


def put(k0, P):
    """these pictures into the table"""
    m = P.mean(1, keepdims=True).astype(mid.dtype); i = np.round((P - m) / Q); assert np.abs(i).max() < 32767
    mid[k0:k0 + len(P)] = m; raw[k0:k0 + len(P)] = i.astype(np.int16)


out = {}
if 'i' in o:
    i = np.load(o['i']); P = i['P'].astype(float); assert len(P) == NI
    P = push(P, np.full(NI, CUT), i['pin'], i['open'], 'insert')
    w = np.clip(1 - np.arange(NI) / 18, 0, 1); w = w * w * (3 - 2 * w); d0 = full(kc) - P[0]; print('u = 0 was off the old picture by mm', np.abs(d0).max() * 1000)
    P += w[:, None, None] * d0; IP = i['pin'].astype(float).copy(); IP[0] = pin[kc]
    m = P.mean(1, keepdims=True); out.update(insP=B.pack(np.round((P - m) / Q).astype(np.int16)), insmid=m, inspin=IP, day2=np.stack([full(kc + 1), full(kc + 2)]).astype('f'), daypin2=pin[kc + 1:kc + 3].copy(), cut=CUT)
    last = P[-3:].copy()
elif 'insP' in z: out.update({k: z[k] for k in ('insP', 'insmid', 'inspin', 'day2', 'daypin2', 'cut')})
if 'a' in o:
    a = np.load(o['a']); k0 = n(CUT); assert abs(a['T'][0] - CUT) < 1e-6
    ts = a['T']; m = n(19.95) - k0; P = push(a['P'][:m].astype(float), ts[:m], np.array([a['pin'][min(k, n(B.BREAK) - k0)] for k in range(m)]), a['open'], 'gust, break and flight')
    print('insert and gust meet within mm', np.abs(P[0] - last[-1]).max() * 1000)
    v = [np.linalg.norm(x, axis=1).max() for x in (last[-1] - last[-2], P[1] - last[-1], P[1] - 2 * last[-1] + last[-2])]; print('speed before and after m/s', v[0] * 60, v[1] * 60, 'push m/s2', v[2] * 3600)
    put(k0 + 1, P[1:]); pin[k0 + 1:k0 + m] = a['pin'][1:m]; op[k0 + 1:k0 + m] = a['open'][1:m]; pin[k0 + m:n(25.)] = a['pin'][m]; op[k0 + m:n(25.)] = a['open'][m]
    z.update(B.halves(a['pin'][n(B.BREAK) - k0].astype(float), B.BREAK, np.arange(B.BREAK * 60, 19 * 60) / 60, 0))
if 'c' in o:
    F = [np.load(k) for k in o['c'].split(',')]
    for j, c in enumerate(F):
        k0 = n(c['T'][0]); m = (n(F[j + 1]['T'][0]) - k0) if j < len(F) - 1 else min(len(c['T']), len(mid) - k0)
        P = push(c['P'][:m].astype(float), c['T'][:m], c['pin'][:m], c['open'][:m], f'drape piece {j + 1}')
        if j == 0:
            d0 = full(k0) - P[0]; w = np.clip(1 - np.arange(m) / 15, 0, 1); w = w * w * (3 - 2 * w); print('42.70 was off the old picture by mm', np.abs(d0).max() * 1000); P += w[:, None, None] * d0; put(k0 + 1, P[1:]); 
        else: put(k0, P)
        pin[k0:k0 + m] = c['pin'][:m]; op[k0:k0 + m] = c['open'][:m]
z.update(out, P=B.pack(raw), mid=mid, pin=pin, open=op)
np.savez_compressed(q[1], **z); print('JOINED', q[1], os.path.getsize(q[1]) // 1000000, 'MB')
G = np.array([full(k) for k in range(n(14.), n(48.) + 1)]); a2 = np.linalg.norm(G[2:] - 2 * G[1:-1] + G[:-2], axis=2).max(1) * 3600
for t in (15., 19.2, 19.95, 25., 42.7, 43.5, 47., 47.5, 47.6):
    k = n(t) - n(14.) - 1; print(f'seam {t:6.2f}: hardest push {a2[k - 1:k + 2].max():5.0f} m/s2, around it {np.delete(a2[k - 14:k + 14], slice(12, 17)).max():5.0f}')
