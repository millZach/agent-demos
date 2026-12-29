"""The red sock from 0:19.2 to 0:26: carried through the air along the planned path, tumbling and fluttering, then free:
it falls on the moving fingertip, folds over it and hangs. Same wool as wool.py (springs of the knit, small steps).
  blender -b -t 1 -P flight.py -- <out.npz> [key=value ...]          bake, about 20 s
P[k] = (sock.RS+1)*sock.CS points in world metres at second T[k] (60 a second)."""
import math, os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sock, wool
from wool import CS, RS
from curve import Curve

ROOT = os.environ.get('ATEASE', '/work/atease')
T0, T1, TOUCH = 19.2, 26.2, 22.45
TOP = np.array([-18., -26., 12.8])
u_ = lambda v: np.asarray(v, float) / np.linalg.norm(v)


def rot(axis, deg):
    a, (x, y, z) = math.radians(deg), u_(axis)
    K = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K


def rotvec(R):
    c = np.clip((np.trace(R) - 1) / 2, -1, 1)
    a = math.acos(c)
    w = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]])
    return w * (.5 if a < 1e-5 else a / (2 * math.sin(a)) if a < 3.1 else 0)


class Path:
    """Where the middle of the wool goes and how the sock is turned until it is let go."""
    def __init__(s, X, front, zmax, set_, droop=28., lean=0.):
        a = math.radians(set_[3])
        s.al, s.sd = np.array([math.cos(a), math.sin(a), 0]), np.array([-math.sin(a), math.cos(a), 0])
        lay = front - np.array([math.cos(math.radians(-13)), math.sin(math.radians(-13)), 0]) * set_[0] - s.al * set_[1] - s.sd * set_[2]
        lay[2] = zmax
        s.lay = lay
        d = math.radians(droop)
        dn = s.al * math.cos(d) - np.array([0, 0, math.sin(d)])           # cuff to heel at the landing
        s.E = np.stack([s.sd, -np.cross(dn, s.sd), -dn], 1)
        s.mid = X.mean(0)
        c = lay + s.E @ s.mid + np.array([0, 0, .030])                    # just above the rubber at the landing
        K = [(18.6, (-8.4, -12.2, 15.1)), (19., (-11.1, -14.2, 15.87)), (19.5, (-13.3, -17.7, 16.3)), (20., (-14.7, -21.4, 15.55)), (20.4, (-15.5, -24.2, 14.2)), (20.75, (-16., -26.1, 13.15)),
             (21.1, (-16.45, -26.85, 12.80)), (21.5, (-17.05, -26.85, 12.88)), (21.95, (-17.65, -26.42, 13.02)), (TOUCH, c)]
        s.pos = Curve([k[0] for k in K], [k[1] for k in K], v1=np.array([-.12, .25, -.68]))
        import json
        C = json.load(open(ROOT + '/flow/camera.json'))
        s.eye = Curve([q['t'] for q in C], [q['pos'] for q in C])
        # turning like a leaf, side on to the camera: angle in the picture (0 = toe down), how far the flat side turns away from us
        s.ang = Curve([18.6, 19.2, 19.7, 20.1, 20.5, 20.95, 21.4, 21.8, 22.15, TOUCH], [-30, 14, -16, 6, -62, -190, -300, -362, -392, -405], v1=np.array([-6.]))
        s.yaw = Curve([18.6, 19.4, 20., 20.6, 21.1, 21.6, TOUCH], [20, -26, 24, -22, 26, -10, 0], v1=np.array([0.]))
        s.pit = Curve([18.6, 19.6, 20.3, 20.9, 21.5, TOUCH], [-10, 14, -16, 14, -8, 0], v1=np.array([0.]))

    def R(s, t):
        a, b, c = (math.radians(float(q(t)[..., 0])) for q in (s.ang, s.yaw, s.pit))
        back = u_(s.eye(t) - s.pos(t))
        r = u_(np.cross((0, 0, 1.), back)); up = np.cross(back, r)
        leg, x = -math.cos(a) * up + math.sin(a) * r, math.cos(a) * r + math.sin(a) * up
        F = np.stack([x, -back, -leg], 1)
        F = rot((0, 0, 1), math.degrees(b)) @ rot(r, math.degrees(c)) @ F
        k = min(1., max(0., (t - 21.75) / (TOUCH - .04 - 21.75))); k = k * k * k * (10 - 15 * k + 6 * k * k)
        w = rotvec(s.E @ F.T)
        n = np.linalg.norm(w)
        return F if n < 1e-9 or k == 0 else rot(w / n, math.degrees(n * k)) @ F

    def spin(s, t, e=1e-3):
        return rotvec(s.R(t + e) @ s.R(t - e).T) / (2 * e)


def still(t):
    """The fingertip in pose `catch`, not moving (until heron_move.py is there)."""
    return np.eye(4)


def bake(out, a):
    sub = 24
    d = np.load(ROOT + '/heron/tip_catch.npz')
    TP, TF = d['P'].astype(float), d['F']
    C = np.eye(4); C[:3, 0], C[:3, 2] = u_(d['along']), u_(d['up'])
    C[:3, 1] = np.cross(C[:3, 2], C[:3, 0]); C[:3, 3] = d['tip']
    move = still
    try:                                                                     # tip(t) @ C^-1 moves the fingertip away from its place in `catch`
        import heron_move
        Ci = np.linalg.inv(np.array(heron_move.tip(23.)))
        move = lambda t: np.array(heron_move.tip(t)) @ Ci
        print('tip from heron_move: 21.5', move(21.5)[:3, 3].round(3), 'at 25', move(25.)[:3, 3].round(3))
    except Exception as e:
        print('NO heron_move yet, fingertip stands still:', repr(e))
    from mathutils.bvhtree import BVHTree
    tree = BVHTree.FromPolygons(TP.tolist(), TF.tolist(), all_triangles=True)
    X = wool.grid()
    n = len(X)
    G = wool.springs(X)
    ax = np.array([math.cos(math.radians(-13)), math.sin(math.radians(-13)), 0])
    front = TP[np.argmax(TP @ ax)]
    SET = [float(k) for k in a.get('set', '.12,.02,.05,-80').split(',')]
    path = Path(X, front, 0, SET, float(a.get('droop', 28)))
    near = np.hypot(*(TP[:, :2] - path.lay[:2]).T) < .06
    path = Path(X, front, TP[near, 2].max(), SET, float(a.get('droop', 28)))
    print('lands at', path.lay.round(3), 'middle', path.pos(TOUCH).round(3))
    P = path.pos(T0) + (X - path.mid) @ path.R(T0).T
    V = np.tile(path.pos(T0, 1), (n, 1)) + np.cross(path.spin(T0), P - P.mean(0))
    m, h, t = .046 / n, 1 / 60 / sub, T0
    Q, N, hit = np.zeros_like(P), np.zeros_like(P), np.zeros(n, bool)
    XC, limp = X - path.mid, float(a.get('limp', 2.))
    seq, T, rep = [P.copy()], [T0], []
    frames = round((T1 - T0) * 60)
    for f in range(frames):
        deep = 0.
        for s in range(sub):
            t = T0 + (f * sub + s + 1) * h
            g = float(np.clip((TOUCH - .02 - t) / .10, 0, 1)); g = g * g * (3 - 2 * g)                # 1 = carried, 0 = free
            M0, M1 = (move(t - h), move(t)) if t > 21.3 else (None, None)
            if M1 is not None and s % 4 == 0:
                Mi = np.linalg.inv(M1)
                L = P @ Mi[:3, :3].T + Mi[:3, 3]
                hit[:] = False
                if (np.linalg.norm(L.mean(0) - TOP) < 1.2):
                    for k in range(n):
                        q, nn, _, _ = tree.find_nearest(L[k], .05)
                        if q is not None:
                            hit[k], Q[k], N[k] = True, q, nn
            c = P.mean(0)
            q = P.reshape(RS + 1, CS, 3)
            e1, e2 = np.roll(q, -1, 1) - np.roll(q, 1, 1), np.gradient(q, axis=0) * 2
            nn = np.cross(e1, e2).reshape(-1, 3) * .25
            k = min(1., max(0., (t - 22.62) / .6)) * (1 - .62 * min(1., max(0., (t - 24.05) / .5))) * float(a.get('gust', 2.6))                      # after the landing the storm plays with the toe
            air = wool.wind_at(P - c + np.array([t * 1.7, t * 1.1, 0]), t, 1.2 + k * (.9 + 1.1 * math.sin(t * 3.7 + .6) + .6 * math.sin(t * 8.3)), .6 + 1.5 * g + .9 * k)
            if g > 0:                                                    # in the air: what blows past the sock, mostly from below
                air = air * (1 - g) + g * (V.mean(0) + np.array([.5, .9, 4.2]) * (1 + .25 * math.sin(t * 5.3) + .15 * math.sin(t * 8.9 + 1)) + (air - air.mean(0)) * float(a.get('flutter', 2.)))
            rel = air - V
            force = .5 * 1.2 * 1.1 * (np.abs((nn * rel).sum(1)) / np.maximum(np.linalg.norm(nn, axis=1), 1e-9))[:, None] * nn * np.sign((nn * rel).sum(1))[:, None] * .5
            acc = force / m + np.array([0, 0, -9.81]) - (V - (V.mean(0) if g > 0 else 0)) * .55
            if g > 0:
                r = P - c
                U, _, Vt = np.linalg.svd(r.T @ XC)
                Rc = U @ np.diag([1, 1, np.linalg.det(U @ Vt)]) @ Vt
                vm = V.mean(0)
                w = np.linalg.solve(np.einsum('ij,ij->', r, r) * np.eye(3) - r.T @ r, np.cross(r, V - vm).sum(0))
                al = 260. * rotvec(path.R(t) @ Rc.T) + 26. * (path.spin(t) - w)
                q = np.repeat(np.arange(RS + 1) / RS, CS)[:, None]                # wet wool is limp: waves run along it from cuff to toe
                e = (.35 + 1.3 * np.abs(q - .5)) * float(a.get('whip', 22.)) * (.7 + .3 * math.sin(t * 2.9) + .25 * math.sin(t * 7.1 + 2))
                e = e * (1 - .8 * min(1., max(0., (t - 21.6) / .5)))                 # calmer before it lands
                acc = acc + g * e * (np.sin(2 * math.pi * (1.3 * q - 2.6 * t)) * Rc[:, 1] + .8 * np.sin(2 * math.pi * (.9 * q - 1.9 * t + .3)) * Rc[:, 0])
                lin = path.pos(t, 2) + 160. * (path.pos(t) - c) + 25. * (path.pos(t, 1) - vm)
                acc = acc + g * (lin - acc.mean(0) + np.cross(al, r))
            V += h * acc
            old = P.copy()
            P = P + V * h
            for i, j, rest, soft in G:
                dd = P[i] - P[j]
                ln = np.sqrt((dd * dd).sum(1)) + 1e-9
                lam = (ln - rest) / (2 + soft * np.where(soft > 4e-3, 1 + limp * g, 1) * 1e-3 * .0004 / (h * h) / m * 1e-1 + 1e-12)
                dd *= (lam / ln)[:, None]
                P[i] -= dd; P[j] += dd
            if hit.any():
                q1 = Q @ M1[:3, :3].T + M1[:3, 3]; n1 = N @ M1[:3, :3].T
                dist = ((P - q1) * n1).sum(1) - .0022
                cc = hit & (dist < 0)
                if cc.any():
                    deep = min(deep, dist[cc].min())
                    P[cc] -= dist[cc][:, None] * n1[cc]
                    D = M1 @ np.linalg.inv(M0)                           # how the rubber itself has moved in this step
                    mv = P[cc] - (old[cc] @ D[:3, :3].T + D[:3, 3])
                    tn = mv - (mv * n1[cc]).sum(1)[:, None] * n1[cc]
                    lt = np.linalg.norm(tn, axis=1, keepdims=True)
                    P[cc] -= tn * np.minimum(1, wool.GRIP * (np.abs(dist[cc])[:, None] + 9.81 * h * h * 3) / np.maximum(lt, 1e-9))
            V = (P - old) / h
            vm = V.mean(0)
            dv = V - vm
            sp = np.linalg.norm(dv, axis=1, keepdims=True)
            V = vm + dv * np.minimum(1, 12 / np.maximum(sp, 1e-9))
            vq = V.reshape(RS + 1, CS, 3)
            av = (np.roll(vq, 1, 1) + np.roll(vq, -1, 1) + np.concatenate([vq[:1], vq[:-1]]) + np.concatenate([vq[1:], vq[-1:]])) * .25
            V += (av.reshape(-1, 3) - V) * .10
        seq.append(P.copy()); T.append(T0 + (f + 1) / 60)
        if f % 12 == 11:
            tt = T[-1]
            L = (P - M1[:3, 3]) @ M1[:3, :3] if M1 is not None else P
            rep.append((round(tt, 2), np.linalg.norm(P.mean(0) - path.pos(tt)).round(3) if tt < TOUCH - .1 else -1, int((hit & (((L - Q) * N).sum(1) < .006)).sum()) if hit.any() else 0, round(deep * 1000, 1), np.abs(V - V.mean(0)).max().round(2)))
    uu, vv = np.tile(np.arange(sock.CS) / sock.CS, sock.RS + 1), np.repeat(np.arange(sock.RS + 1) / sock.RS, sock.CS)
    fine = np.array([sock.on_surface(q.reshape(RS + 1, CS, 3), uu, vv) for q in seq])
    np.savez_compressed(out, P=fine, T=np.array(T))
    st = np.concatenate([np.sqrt(((P[i] - P[j]) ** 2).sum(1)) / r for i, j, r, s in G for ok in [s < 1e-4] if ok.any() for i, j, r in [(i[ok], j[ok], r[ok])]])
    print('second, off the path (m), points on the rubber, deepest step (mm), own speed'); [print('  ', *r) for r in rep]
    j2 = np.abs(np.diff(fine.mean(1), 2, axis=0)).max(1) * 3600
    print('FLIGHT ok, nan', bool(np.isnan(fine).any()), 'stretch', st.min().round(3), st.max().round(3), 'largest acceleration of the middle', j2.max().round(1), 'at', T[int(j2.argmax()) + 1])


if __name__ == '__main__':
    q = sys.argv[sys.argv.index('--') + 1:]
    t0 = time.time()
    bake(q[0], dict(k.split('=', 1) for k in q[1:]))
    print('seconds', round(time.time() - t0, 1))
