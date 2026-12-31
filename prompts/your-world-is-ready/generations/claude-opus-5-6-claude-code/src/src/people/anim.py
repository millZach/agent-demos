"""A clip on one of our skeletons: bones of the right length, feet that stay where they stand, hands that hold what they hold."""
import numpy as np

from people import body
from people.mocap import J, JN, OUT, PARENT

z = np.array([0, 0, 1.0])


def fromto(a, b):
    """shortest rotation from a to b (arrays of vectors)"""
    a, b = np.broadcast_arrays(np.asarray(a, float), np.asarray(b, float))
    a = a / np.linalg.norm(a, axis=-1, keepdims=True)
    b = b / np.linalg.norm(b, axis=-1, keepdims=True)
    v, c = np.cross(a, b), np.sum(a * b, -1)
    K = np.zeros(v.shape[:-1] + (3, 3))
    K[..., 0, 1], K[..., 0, 2], K[..., 1, 0], K[..., 1, 2], K[..., 2, 0], K[..., 2, 1] = -v[..., 2], v[..., 1], v[..., 2], -v[..., 0], -v[..., 1], v[..., 0]
    return np.eye(3) + K + K @ K / np.maximum(1 + c, 1e-6)[..., None, None]


def clip(name):
    d = np.load(f"{OUT}/{name}.npz")
    return {k: d[k] for k in d.files}


def axis(ax, deg):
    a = np.radians(np.asarray(deg, float))
    ax = np.asarray(ax, float)
    K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
    return np.eye(3) + np.sin(a)[..., None, None] * K + (1 - np.cos(a))[..., None, None] * (K @ K)


def fk(S, T, root):
    F = len(T)
    P = np.zeros((F, len(JN), 3))
    P[:, 0] = root
    for j in range(1, len(JN)):
        q = PARENT[j]
        P[:, j] = P[:, q] + np.einsum("fab,b->fa", T[:, q], S[j] - S[q])
    return P


def bend(S, T, P, a, b, c, goal, w=1.0, hint=None, knee=False):
    """two bones a-b-c reach the goal with c. w = how much (0..1), hint = where the elbow points"""
    pa, pb, pc = P[:, a], P[:, b], P[:, c]
    g = pc + (goal - pc) * np.reshape(w, (-1, 1))
    l1, l2 = np.linalg.norm(S[b] - S[a]), np.linalg.norm(S[c] - S[b])
    d = g - pa
    D = np.linalg.norm(d, axis=1)
    Dc = np.clip(D, abs(l1 - l2) * 1.02, (l1 + l2) * .9985)
    d = d / D[:, None]
    e = pb - pa if hint is None else (pb - pa) * (1 - np.reshape(w, (-1, 1))) + hint * np.reshape(w, (-1, 1)) * l1
    e = e - np.sum(e * d, 1)[:, None] * d
    if knee:                                                          # a leg that is nearly straight has no plane of its own, the noise of the recording would turn it: then the knee looks where the front of the thigh looks
        q = T[:, a, :, 1] - np.sum(T[:, a, :, 1] * d, 1)[:, None] * d
        e = e + q / (np.linalg.norm(q, axis=1)[:, None] + 1e-9) * .05
    e /= np.linalg.norm(e, axis=1)[:, None] + 1e-9
    ca = np.clip((l1 ** 2 + Dc ** 2 - l2 ** 2) / (2 * l1 * Dc), -1, 1)
    nb = pa + d * (l1 * ca)[:, None] + e * (l1 * np.sqrt(1 - ca ** 2))[:, None]
    nc = pa + d * Dc[:, None]
    T[:, a] = fromto(pb - pa, nb - pa) @ T[:, a]
    T[:, b] = fromto(pc - pb, nc - nb) @ T[:, b]
    P[:, b], P[:, c] = nb, nc
    return T, P


def solve(p, c, looped=True, hold=None, lean=0.0, look=None, head=None, nod0=4.0, sit=None, rest=None):
    """c: clip dict. hold: {"Left"/"Right": dict(at=(x,y,z) in parts of the height from the chest joint, rot=3x3 of the hand in the frame of the walker, w=1)}.
    returns M (F,J,3,4): rest space -> the walker's own space (feet on z = 0, walks along +Y on the spot), and the speed in m/s"""
    S = body.skeleton(p)
    H = p["H"]
    R = c["R"].astype(float)
    F = len(R)
    leg = np.linalg.norm(S[J["LeftLeg"]] - S[J["LeftUpLeg"]]) + np.linalg.norm(S[J["LeftFoot"]] - S[J["LeftLeg"]])
    C = np.repeat(np.eye(3)[None], len(JN), 0)
    for s in ("Left", "Right"):
        C[J[s + "UpLeg"]] = fromto(S[J[s + "Leg"]] - S[J[s + "UpLeg"]], c[s + "Leg"])
        C[J[s + "Leg"]] = fromto(S[J[s + "Foot"]] - S[J[s + "Leg"]], c[s + "Foot"])
        d = S[J[s + "ForeArm"]] - S[J[s + "Arm"]]
        for b in ("Arm", "ForeArm", "Hand"):
            C[J[s + b]] = fromto(d, c[s + "ForeArm"])
    T = R @ C[None]
    if lean:                                                         # an old back
        for b, k in (("LowerBack", .3), ("Spine", .6), ("Spine1", 1.0), ("Neck", .9), ("Neck1", .5), ("Head", .35)):
            T[:, J[b]] = axis((1, 0, 0), np.full(F, -lean * k)) @ T[:, J[b]]
    if c.get("straight"):
        T = straight(T, *(() if c["straight"] is True else c["straight"]))
    if c.get("close"):
        T = close(T, S, *(() if c["close"] is True else c["close"]))
    f0 = T[:, J["Head"], :, 1].mean(0)                                # recordings differ in how the head marker sat: the mean look is level and straight on
    a0, b0 = np.degrees(np.arctan2(f0[0], f0[1])), np.degrees(np.arcsin(np.clip(f0[2] / np.linalg.norm(f0), -1, 1)))
    want = nod0
    for b, k in (("Neck", .3), ("Neck1", .6), ("Head", 1.0)):
        T[:, J[b]] = axis((0, 0, 1), np.full(F, np.clip(a0, -40, 40) * k)) @ axis((1, 0, 0), np.full(F, (-want - b0) * k)) @ T[:, J[b]]
    if head is not None:                                             # extra turn of the head: (nod down, turn right) in degrees, may change with time
        nod, turn = [np.broadcast_to(np.asarray(v, float), (F,)) for v in head]
        for b, k in (("Neck", .25), ("Neck1", .55), ("Head", 1.0)):
            T[:, J[b]] = axis((0, 0, 1), -turn * k) @ axis((1, 0, 0), -nod * k) @ T[:, J[b]]
    if c.get("calm"):
        T = calm(T, *(() if c["calm"] is True else c["calm"]), looped=looped)
    r = np.degrees(np.arcsin(np.clip(T[:, J["Head"], 2, 0], -1, 1)))     # no head hangs on its side: the mean tilt goes, single moments keep 12 degrees
    e = r - np.clip(r - r.mean() * .85, -12, 12)
    ker = np.hanning(25); ker /= ker.sum()
    e = np.convolve(np.pad(e, 12, mode="wrap" if looped else "edge"), ker, "valid")
    fwd = T[:, J["Head"], :, 1] * (1, 1, 0)
    fwd /= np.linalg.norm(fwd, axis=1)[:, None] + 1e-9
    K_ = np.zeros((F, 3, 3))
    K_[:, 0, 1], K_[:, 0, 2], K_[:, 1, 0], K_[:, 1, 2], K_[:, 2, 0], K_[:, 2, 1] = -fwd[:, 2], fwd[:, 1], fwd[:, 2], -fwd[:, 0], -fwd[:, 1], fwd[:, 0]
    for b, k in (("Neck", .25), ("Neck1", .6), ("Head", 1.0)):
        q = np.radians(e * k)[:, None, None]
        T[:, J[b]] = (np.eye(3) + np.sin(q) * K_ + (1 - np.cos(q)) * (K_ @ K_)) @ T[:, J[b]]
    if sit:
        return seated(p, S, T, c["root"].astype(float) * leg, sit, hold), 0.0
    # soles flat while they carry
    root = c["root"].astype(float) * leg
    if c.get("sway") is not None:                                    # weight from one leg to the other: only the hips travel, the feet are held below
        root = root + np.stack([T[:, J["Hips"]].mean(0)[0, 0] * c["sway"], T[:, J["Hips"]].mean(0)[1, 0] * c["sway"], 0 * c["sway"]], 1)
    P = fk(S, T, root)
    v = float(c["v"]) * leg if looped else 0.0
    N = 3 if looped else 1
    out = {}
    for s in ("Left", "Right"):
        f, t = J[s + "Foot"], J[s + "ToeBase"]
        T[:, t] = T[:, f] @ fromto(z, z)                              # toes start in line with the foot
        low = P[:, f, 2] < np.percentile(P[:, f, 2], 45 if looped else 90)
        n = np.einsum("fab,a->fb", T[:, f], z)[low].mean(0)
        T[:, f] = T[:, f] @ fromto(z, n)
        T[:, t] = T[:, f]
    P = fk(S, T, root)

    def soles(P, T):
        """heel, ball, tip of both feet: (F, 2, 3, 3)"""
        r = []
        for s in ("Left", "Right"):
            f, t = J[s + "Foot"], J[s + "ToeBase"]
            a = S[f]
            k = H / 1.75
            q = [(f, np.array([a[0], a[1] - .062 * k, 0])), (f, np.array([a[0], a[1] + .115 * k, 0])), (t, np.array([a[0], a[1] + .185 * k, 0]))]
            r.append(np.stack([P[:, j] + np.einsum("fab,b->fa", T[:, j], x - S[j]) for j, x in q], 1))
        return np.stack(r, 1)

    # toes bend when the heel is up: the tip never goes under the ground of the ball
    for i, s in enumerate(("Left", "Right")):
        f, t = J[s + "Foot"], J[s + "ToeBase"]
        fw = T[:, f, :, 1]
        pitch = np.degrees(np.arcsin(np.clip(fw[:, 2], -1, 1)))        # below 0: heel is up
        up = np.clip(-pitch, 0, 38)
        T[:, t] = T[:, f] @ axis((1, 0, 0), up)
    P = fk(S, T, root)
    X = soles(P, T)
    zlow = X[..., 2].min(2)                                            # (F, 2)
    base = np.percentile(zlow.min(1), 20)
    root = root - (0, 0, base)
    P[:, :, 2] -= base
    X[..., 2] -= base
    zlow = X[..., 2].min(2)
    k = X[..., 2].argmin(2)
    con = np.take_along_axis(X, k[:, :, None, None].repeat(3, -1), 2)[:, :, 0]
    tile = lambda a: np.concatenate([a] * N)
    Xt = tile(X)
    kt = tile(k)
    FF = len(Xt)
    vel = np.zeros((FF, 2, 2))
    ix = np.arange(FF)
    nx = (ix + 1) % FF if looped else np.minimum(ix + 1, FF - 1)
    for i in range(2):
        vel[:, i] = (Xt[nx, i, kt[:, i], :2] - Xt[ix, i, kt[:, i], :2]) * 60
    slow = np.linalg.norm(vel + (0, v), axis=2)
    h_ = tile(zlow)
    st = (h_ < .035) & (slow < (.75 if looped else .5))
    if looped:                                                       # the speed at which the standing foot really stands still
        m = (h_ < .02) & (slow < .5)
        if m.sum() > 10:
            v = float(-np.median(vel[..., 1][m]))
    vel = vel + (0, v)
    goal = np.zeros((FF, 2, 3))
    wz = np.zeros((FF, 2))
    for i in range(2):
        s_ = st[:, i].copy()
        for _ in range(2):                                           # close short holes
            s_ = s_ | (np.roll(s_, 1) & np.roll(s_, -1))
        off = np.zeros((FF, 2))
        a = 0
        segs = []
        while a < FF:
            if s_[a]:
                b = a
                while b + 1 < FF and s_[b + 1]:
                    b += 1
                o = np.concatenate([[[0, 0]], np.cumsum(-vel[a:b, i] / 60, 0)]) if b > a else np.zeros((1, 2))
                off[a:b + 1] = o - o.mean(0)
                segs.append((a, b))
                a = b + 1
            else:
                a += 1
        kn = np.zeros(FF, bool)
        for a, b in segs:
            kn[a:b + 1] = True
        if len(segs):
            zz = -h_[:, i]
            x_ = np.flatnonzero(kn)
            for q in range(2):
                goal[:, i, q] = np.interp(ix, x_, off[x_, q])
            goal[:, i, 2] = np.interp(ix, x_, zz[x_])
        goal[:, i, 2] = np.maximum(goal[:, i, 2], -h_[:, i])            # never under the ground
    if looped:
        goal = goal[F:2 * F]
    ker = np.array([.25, .5, .25])
    for i in range(2):
        for q in range(3):
            y = goal[:, i, q]
            y = np.concatenate([y[-3:], y, y[:3]]) if looped else np.pad(y, 3, mode="edge")
            for _ in range(3):
                y = np.convolve(y, ker, "same")
            goal[:, i, q] = y[3:-3]
    aim = {n: P[:, J[n + "Foot"]].copy() + goal[:, i] for i, n in enumerate(("Left", "Right"))}
    if rest:
        far = max(np.ptp(a[60:510, :2], axis=0).max() for a in aim.values())        # the seconds -3 .. 4.5
        if far > .12:
            print(f"   resting leg left out: the feet step {far:.2f} m in this recording", flush=True)
            rest = None
    if rest:                                                         # one leg carries, the other rests: hip out over the standing foot, pelvis hangs to the resting side, shoulders tilt the other way
        fd = P[:, J["RightFoot"]] - P[:, J["LeftFoot"]]
        wg = np.median(((P[:, 0] - (P[:, J["RightFoot"]] + P[:, J["LeftFoot"]]) / 2) * fd)[:, :2].sum(1) / np.maximum((fd[:, :2] ** 2).sum(1), .02))
        s_ = "Left" if wg > 0 else "Right"                              # the leg that rests in the recording too
        g = -1 if s_ == "Left" else 1
        tl = rest.get("tilt", 6.0)
        fw = T[:, 0, :, 1] * (1, 1, 0)
        fw /= np.linalg.norm(fw, axis=1)[:, None]
        rt = np.stack([fw[:, 1], -fw[:, 0], 0 * fw[:, 0]], 1)
        K_ = np.zeros((F, 3, 3))
        K_[:, 0, 1], K_[:, 0, 2], K_[:, 1, 0], K_[:, 1, 2], K_[:, 2, 0], K_[:, 2, 1] = -fw[:, 2], fw[:, 1], fw[:, 2], -fw[:, 0], -fw[:, 1], fw[:, 0]
        for n, k in (("Hips", 1), ("LowerBack", .35), ("Spine", -.25), ("Spine1", -.6), ("LeftShoulder", -.6), ("RightShoulder", -.6), ("Neck", -.3), ("Neck1", -.1)):
            q = np.radians(g * tl * k)
            T[:, J[n]] = (np.eye(3) + np.sin(q) * K_ + (1 - np.cos(q)) * (K_ @ K_)) @ T[:, J[n]]
        stand = aim["Right" if g < 0 else "Left"]
        mid = (P[:, J["LeftUpLeg"]] + P[:, J["RightUpLeg"]]) / 2
        gap = ((stand - mid) * rt).sum(1)                                # how far the standing foot is to the side of the middle
        root = root + rt * ((gap - gap.mean()) * 0 + gap.mean() + g * rest.get("off", .045))[:, None]
        P = fk(S, T, root)
        dn = P[:, J["RightUpLeg" if g < 0 else "LeftUpLeg"]]              # the standing leg is nearly straight, never too long
        ho = ((dn - stand)[:, :2] ** 2).sum(1)
        dz = np.sqrt(np.maximum((leg * .993) ** 2 - ho, .01)) - (dn - stand)[:, 2]
        dz = np.convolve(np.pad(np.clip(dz, -.08, .06), 20, mode="edge"), np.ones(41) / 41, "valid")
        root[:, 2] += dz
        P = fk(S, T, root)
        o_, f_ = rest.get("step", (.05, .06))
        aim[s_] = aim[s_] * (0, 0, 1) + np.stack([np.convolve(np.pad(stand[:, q] * (q < 2), 20, mode='edge'), np.ones(41) / 41, 'valid') for q in range(3)], 1) + rt * (g * (.155 + o_)) + fw * f_ if rest.get("place", True) else aim[s_]
        a_ = np.radians(-g * rest.get("out", 22))
        Z = np.array([[np.cos(a_), -np.sin(a_), 0], [np.sin(a_), np.cos(a_), 0], [0, 0, 1]])
        for n in ("Foot", "ToeBase"):
            T[:, J[s_ + n]] = Z @ T[:, J[s_ + n]]
    for i, s in enumerate(("Left", "Right")):
        a, b, f, t = J[s + "UpLeg"], J[s + "Leg"], J[s + "Foot"], J[s + "ToeBase"]
        T, P = bend(S, T, P, a, b, f, aim[s], knee=True)
        P[:, t] = P[:, f] + np.einsum("fab,b->fa", T[:, f], S[t] - S[f])
    T, P = hands(p, S, T, P, hold)
    M = np.concatenate([T, (P - np.einsum("fjab,jb->fja", T, S))[..., None]], -1)
    return M, v


def seated(p, S, T, root, sit, hold):
    """on a saddle, a chair or somebody's shoulders: trunk and arms from the recording of a standing person, legs reach their places"""
    F = len(T)
    H = p["H"]
    yaw0 = fromto(T[:, 0, :, 1] * (1, 1, 0), np.array([0, 1.0, 0]))
    T = yaw0[:, None] @ T
    ln = sit.get("lean", 0)
    for b, k in (("Hips", .55), ("LowerBack", .7), ("Spine", .85), ("Spine1", 1.0), ("Neck", .7), ("Neck1", .45), ("Head", .2)):
        T[:, J[b]] = axis((1, 0, 0), np.full(F, -ln * k)) @ T[:, J[b]]
    r = np.broadcast_to(np.asarray(sit["root"], float), (F, 3)) + (root - root.mean(0)) * .25
    for s in ("Left", "Right"):
        for b in ("UpLeg", "Leg", "Foot", "ToeBase"):
            T[:, J[s + b]] = np.eye(3)
    P = fk(S, T, r)
    for i, s in enumerate(("Left", "Right")):
        a, b, f, t = J[s + "UpLeg"], J[s + "Leg"], J[s + "Foot"], J[s + "ToeBase"]
        g = np.broadcast_to(np.asarray(sit["feet"][i], float), (F, 3))
        hint = np.broadcast_to(np.array([(-1 if i == 0 else 1) * sit.get("open", .12), 1.0, .5]), (F, 3))
        T, P = bend(S, T, P, a, b, f, g, np.ones(F), hint)
        T[:, f] = axis((1, 0, 0), np.broadcast_to(np.asarray(sit.get("toe", (0, 0))[i], float), (F,)))
        T[:, t] = T[:, f]
        P[:, t] = P[:, f] + np.einsum("fab,b->fa", T[:, f], S[t] - S[f])
    # arms were hung on before the trunk leaned: put them back on
    P2 = fk(S, T, P[:, 0])
    k = [J[n] for n in JN if "Leg" not in n and "Foot" not in n and "Toe" not in n]
    P[:, k] = P2[:, k]
    T, P = hands(p, S, T, P, hold)
    M = np.concatenate([T, (P - np.einsum("fjab,jb->fja", T, S))[..., None]], -1)
    if sit.get("on") is not None:                                     # carried by another body
        Q, q = sit["on"]
        M = np.concatenate([Q[:, None] @ M[..., :3], (Q[:, None] @ M[..., 3:])[..., 0][..., None] + q[:, None, :, None]], -1)
    return M


def heading(ch):
    """where the chest looks in the long run, as a turn about the vertical.   It was the direction of the first picture: whoever turned by 75 degrees to set off held cup, bag and pocket 37 degrees beside the body, elbow far out"""
    a = np.unwrap(np.arctan2(-ch[:, 0, 1], ch[:, 1, 1]))
    if np.ptp(a) < np.radians(40):                                    # walkers and those who only look about: as before
        return np.eye(3)
    k = np.exp(-.5 * (np.arange(-60, 61) / 18.0) ** 2)
    a = np.convolve(np.pad(a, 60, mode="edge"), k / k.sum(), "valid")
    c, s, o = np.cos(a), np.sin(a), np.zeros(len(a))
    return np.stack([np.stack([c, -s, o], 1), np.stack([s, c, o], 1), np.stack([o, o, o + 1], 1)], 1)


def hands(p, S, T, P, hold):
    F, H = len(T), p["H"]
    if hold:
        ch, hp = T[:, J["Spine1"]], P[:, J["Spine1"]]
        for s, o in hold.items():
            a, b, h = J[s + "Arm"], J[s + "ForeArm"], J[s + "Hand"]
            w = np.broadcast_to(np.asarray(o.get("w", 1.0), float), (F,))
            soft = .5 * ch + .5 * heading(ch)                       # swings only half as much as the chest
            q = hp + np.einsum("fab,fb->fa", soft, np.broadcast_to(np.array(o["at"], float) * H, (F, 3)))
            sg = -1 if s == "Left" else 1
            hint = np.einsum("fab,b->fa", ch, np.array(o.get("elbow", (sg * .45, -.25, -1.0)), float))
            T, P = bend(S, T, P, a, b, h, q, w, hint)
            if "rot" in o:                                            # rows: direction of the fingers, thumb side, back of the hand -> as columns
                d0 = np.array([sg * np.cos(body.ARM), 0, -np.sin(body.ARM)])
                rest = np.stack([d0, [0, 1.0, 0], [sg * np.sin(body.ARM), 0, np.cos(body.ARM)]], 1)
                R1 = soft_rot(ch) @ np.array(o["rot"], float).T @ rest.T
                from people.mocap import mix
                T[:, h] = mix(T[:, h], R1, w)
            else:                                                     # hand in line with the forearm
                T[:, h] = T[:, h] * (1 - w[:, None, None]) + T[:, b] * w[:, None, None]
                u_, _, vt = np.linalg.svd(T[:, h])
                T[:, h] = u_ @ vt
            P[:, h] = P[:, b] + np.einsum("fab,b->fa", T[:, b], S[h] - S[b])
    return T, P


def steady(R, looped):
    """recordings have pictures in which one marker jumped (a foot turned by 80 degrees for a sixtieth of a second), and a little noise everywhere: R (pictures, bones, 3, 3)"""
    from people.mocap import mat, quat
    q = quat(np.asarray(R, float))
    F, n = len(q), 6
    s = np.sign(np.sum(q[1:] * q[:-1], -1))
    s[s == 0] = 1
    q[1:] *= np.cumprod(s, 0)[..., None]
    if looped:                                                       # the ring may come back with the other sign
        g = np.where(np.sum(q[:1] * q[-1:], -1, keepdims=True) < 0, -1.0, 1.0)
        q = np.concatenate([q[-n:] * g, q, q[:n] * g])
    else:
        q = np.concatenate([np.repeat(q[:1], n, 0), q, np.repeat(q[-1:], n, 0)])
    W = np.lib.stride_tricks.sliding_window_view(np.pad(q, [(3, 3), (0, 0), (0, 0)], mode="edge"), 7, axis=0)
    m = np.median(W, -1)
    m /= np.linalg.norm(m, axis=-1, keepdims=True)
    off = np.degrees(2 * np.arccos(np.clip(np.abs(np.sum(q * m, -1)), 0, 1)))
    usual = np.degrees(2 * np.arccos(np.clip(np.abs(np.sum(m[1:] * m[:-1], -1)), 0, 1)))                # what the bone turns in one picture anyway
    bad = off > np.maximum(9, 3.5 * np.concatenate([usual[:1], usual]))
    q = np.where(bad[..., None], m, q)
    k = np.exp(-.5 * (np.arange(-3, 4) / 1.1) ** 2)
    k /= k.sum()
    p = np.pad(q, [(3, 3), (0, 0), (0, 0)], mode="edge")
    q = sum(k[i] * p[i:len(p) - 6 + i] for i in range(7))
    return mat(q[n:n + F]), int(bad[n:n + F].sum())


def livelier(R, Q, head=1.0, chest=.7, mirror=False):
    """who stands like a doll looks round: head and chest move as in a second recording Q (pictures, bones, 3, 3), added to what they do themselves. Only differences from the middle position of Q count, so the stance stays"""
    from people.mocap import mat, mix, quat
    if mirror:                                                        # left and right changed over: only hips, chest and head of Q are read
        m = np.array([-1.0, 1, 1]); Q = Q * m[:, None] * m
    n, F = len(Q), len(R)
    if n < F:                                                         # there and back
        k = np.arange(F)
        Q = Q[np.abs((k + n - 1) % (2 * n - 2) - (n - 1))]
    Q = Q[:F]

    def off(a, b):                                                    # how b is turned against a, without the middle
        r = np.einsum("fba,fbc->fac", Q[:, J[a]], Q[:, J[b]])
        q = quat(r)
        q *= np.sign(np.sum(q * q[:1], -1, keepdims=True) + 1e-12)
        return r @ mat(q.mean(0)).T
    I = np.repeat(np.eye(3)[None], F, 0)
    part = lambda D, k: mix(I, D, np.full(F, k))
    R = R.astype(float).copy()
    turn = lambda D, frame: frame @ D @ np.swapaxes(frame, 1, 2)
    C = turn(part(off("Hips", "Spine1"), chest), R[:, J["Hips"]])
    R[:, J["Spine"]] = turn(part(off("Hips", "Spine1"), chest * .5), R[:, J["Hips"]]) @ R[:, J["Spine"]]
    for b in ("Spine1", "Neck", "Neck1", "Head", "LeftShoulder", "LeftArm", "LeftForeArm", "LeftHand", "RightShoulder", "RightArm", "RightForeArm", "RightHand"):
        R[:, J[b]] = C @ R[:, J[b]]
    D = off("Spine1", "Head")
    for b, k in (("Neck", .25), ("Neck1", .6), ("Head", 1.0)):
        R[:, J[b]] = turn(part(D, head * k), R[:, J["Spine1"]]) @ R[:, J[b]]
    return R


def straight(T, free=9.0, most=6.5):
    """whoever waits may bend, not bow: some recordings bow by 40 degrees in the middle of a talk. Up to `free` degrees as recorded, beyond that softly less, never more than free + most. The legs stay, chest, arms and head come along"""
    from people.mocap import smooth
    u = T[:, J["LowerBack"], :, 2] * .3 + T[:, J["Spine"], :, 2] * .35 + T[:, J["Spine1"], :, 2] * .35
    u = smooth(u / np.linalg.norm(u, axis=1, keepdims=True), 9)
    h = np.linalg.norm(u[:, :2], axis=1)
    b = np.degrees(np.arctan2(h, u[:, 2]))
    less = np.radians(b - np.where(b > free, free + most * np.tanh((b - free) / most), b))
    ax = np.stack([-u[:, 1], u[:, 0], 0 * h], 1) / np.maximum(h, 1e-6)[:, None]          # turning about it by a positive angle takes z to u
    K = np.zeros((len(T), 3, 3))
    K[:, 0, 1], K[:, 0, 2], K[:, 1, 0], K[:, 1, 2], K[:, 2, 0], K[:, 2, 1] = -ax[:, 2], ax[:, 1], ax[:, 2], -ax[:, 0], -ax[:, 1], ax[:, 0]
    T = T.copy()
    for j, n in enumerate(JN):
        k = 0.0 if "Leg" in n or "Foot" in n or "Toe" in n else .5 if n in ("Hips", "LHipJoint", "RHipJoint") else 1.0
        if k:
            q = -(less * k)[:, None, None]
            T[:, j] = (np.eye(3) + np.sin(q) * K + (1 - np.cos(q)) * (K @ K)) @ T[:, j]
    return T


def close(T, S, upper=10.0, fore=16.0, keep=1.0):
    """arms that swing out to the side stay by the body: seen from the chest the upper arm goes at most `upper` degrees outward, the forearm at most `fore` (softly from half of it on); keep = share of the swing around its middle that stays"""
    from people.mocap import mat, mix, quat
    T = T.copy(); F = len(T); E = T[:, J["Spine1"]]; I = np.repeat(np.eye(3)[None], F, 0)
    soft = lambda a, m: np.where(a > .5 * m, .5 * m + .5 * m * np.tanh((a - .5 * m) / (.5 * m)), a)

    def inward(b, e, most, k, chain):
        d = np.einsum("fba,fbc,c->fa", E, T[:, J[b]], (S[J[e]] - S[J[b]]) / np.linalg.norm(S[J[e]] - S[J[b]]))      # where the bone points, seen from the chest
        a = np.degrees(np.arcsin(np.clip(d[:, 0] * k, -1, 1))); less = np.radians(a - soft(a, most))
        h = d * (1, 0, 0); ax = np.cross(d, h - d * (d * h).sum(1, keepdims=True)); ax /= np.maximum(np.linalg.norm(ax, axis=1, keepdims=True), 1e-9)      # about it the bone goes outward
        K = np.zeros((F, 3, 3)); K[:, 0, 1], K[:, 0, 2], K[:, 1, 0], K[:, 1, 2], K[:, 2, 0], K[:, 2, 1] = -ax[:, 2], ax[:, 1], ax[:, 2], -ax[:, 0], -ax[:, 1], ax[:, 0]
        q = -np.maximum(less, 0)[:, None, None]; D = E @ (np.eye(3) + np.sin(q) * K + (1 - np.cos(q)) * (K @ K)) @ np.swapaxes(E, 1, 2)
        for n in chain:
            T[:, J[n]] = D @ T[:, J[n]]
        return a.max()
    for s, k in (("Left", -1), ("Right", 1)):
        if keep < 1:
            for b, on, chain in ((s + "ForeArm", s + "Arm", ("ForeArm", "Hand")), (s + "Arm", "Spine1", ("Arm", "ForeArm", "Hand"))):      # first the elbow, then the shoulder
                U = T[:, J[on]].copy(); r = np.einsum("fba,fbc->fac", U, T[:, J[b]]); q = quat(r); q *= np.sign(np.sum(q * q[:1], -1, keepdims=True) + 1e-12); m = mat(q.mean(0)); D = r @ m.T
                D = U @ mix(I, D, np.full(F, keep)) @ np.swapaxes(D, 1, 2) @ np.swapaxes(U, 1, 2)
                for n in chain:
                    T[:, J[s + n]] = D @ T[:, J[s + n]]
        u, f = inward(s + "Arm", s + "ForeArm", upper, k, (s + "Arm", s + "ForeArm", s + "Hand")), inward(s + "ForeArm", s + "Hand", fore, k, (s + "ForeArm", s + "Hand"))
        print(f"   {s} arm went out by {u:.0f} degrees, forearm {f:.0f}; now at most {upper:.0f} and {fore:.0f}", flush=True)
    return T


def calm(T, back=26.0, side=72.0, down=42.0, trunk=.5, looped=False):
    """a head tips back at most `back` degrees against chest and ground, down at most `down`, and turns at most `side` degrees over the shoulder (softly from 60 % on); the neck takes its share.
    Of what is too much to the side chest, shoulders and arms take over the part `trunk`, up to 24 degrees: who looks far round turns the upper body along"""
    from people.mocap import smooth
    def even(x, w=13):
        if looped: x = np.concatenate([x[-30:], x, x[:30]]); return smooth(x[:, None], w)[30:-30, 0]
        return smooth(x[:, None], w)[:, 0]
    H, C = T[:, J["Head"]], T[:, J["Spine1"]]
    soft = lambda a, m: np.where(a > .6 * m, .6 * m + .4 * m * np.tanh((a - .6 * m) / (.4 * m)), a)
    R = np.einsum("fba,fbc->fac", C, H)
    nose, rel = np.degrees(np.arcsin(np.clip(H[:, 2, 1], -1, 1))), np.degrees(np.arcsin(np.clip(R[:, 2, 1], -1, 1)))
    yaw = np.degrees(np.unwrap(np.arctan2(-R[:, 0, 1], R[:, 1, 1])))
    nod = even(np.maximum(nose - soft(nose, back), rel - soft(rel, back)) + np.minimum(rel + soft(-rel, down), 0) * (rel < 0))
    trn = even(yaw - np.sign(yaw) * soft(np.abs(yaw), side))
    lead = even(np.clip(trn * trunk, -24, 24), 25)
    T = T.copy(); r = H[:, :, 0].copy(); r[:, 2] = 0; r /= np.linalg.norm(r, axis=1)[:, None]
    for b, k in (("LowerBack", .25), ("Spine", .6)):
        T[:, J[b]] = axis((0, 0, 1), lead * k) @ T[:, J[b]]
    for b in ("Spine1", "LeftShoulder", "LeftArm", "LeftForeArm", "LeftHand", "RightShoulder", "RightArm", "RightForeArm", "RightHand"):
        T[:, J[b]] = axis((0, 0, 1), lead) @ T[:, J[b]]
    for b, k in (("Neck", .3), ("Neck1", .6), ("Head", 1.0)):
        q = np.radians(-nod * k)[:, None, None]; K = np.zeros((len(T), 3, 3))
        K[:, 0, 1], K[:, 0, 2], K[:, 1, 0], K[:, 1, 2], K[:, 2, 0], K[:, 2, 1] = -r[:, 2], r[:, 1], r[:, 2], -r[:, 0], -r[:, 1], r[:, 0]
        T[:, J[b]] = axis((0, 0, 1), -trn * k + lead) @ (np.eye(3) + np.sin(q) * K + (1 - np.cos(q)) * (K @ K)) @ T[:, J[b]]
    return T


def soft_rot(ch):
    from people.mocap import mix
    return mix(np.broadcast_to(heading(ch), ch.shape).copy(), ch, np.full(len(ch), .5))


def skin(V, W, M):
    """points of the rest pose -> (F, n, 3)"""
    F = len(M)
    out = np.zeros((F, len(V), 3))
    X = np.concatenate([V, np.ones((len(V), 1))], 1)
    for j in np.flatnonzero(W.any(0)):
        k = np.flatnonzero(W[:, j])
        out[:, k] += np.einsum("fab,nb->fna", M[:, j], X[k]) * W[k, j][None, :, None]
    return out


def start(stand, sec, walk, tgo, T0, T1, PRE, turn=0.0):
    """waits, then sets off along +Y: recording of standing, blended in .55 s into a recorded walk"""
    from people.mocap import mix, take
    n = int((T1 - T0) * 60) + PRE
    R, P, off = take(stand, int(sec * 60), n)
    if len(R) < n:                                                    # recording too short: there and back again
        m = len(R) - 1
        q = np.abs((np.arange(n) + m) % (2 * m) - m)
        R, P = R[q], P[q]
    c = clip("loop_" + walk)
    F = len(c["R"])
    f = np.arange(n)
    film = f / 60 - PRE / 60 + T0 - 3.0
    u = np.clip((film - tgo) / .55, 0, 1)
    u = u * u * (3 - 2 * u)
    ph = int(F * .12)                                                 # the walk comes in near the push-off
    k = (ph + np.maximum(f - np.searchsorted(film, tgo), 0)) % F
    D = {}
    for s in ("LeftLeg", "RightLeg", "LeftFoot", "RightFoot", "LeftForeArm", "RightForeArm"):
        D[s] = c[s]
    Rw = c["R"][k].astype(float)
    # each recording has its own rest pose of the legs: bring the standing one over
    from people.mocap import J
    for s in ("Left", "Right"):
        for b, o in (("UpLeg", "Leg"), ("Leg", "Foot"), ("Arm", "ForeArm"), ("ForeArm", "ForeArm"), ("Hand", "ForeArm")):
            R[:, J[s + b]] = R[:, J[s + b]] @ fromto(c[s + o], off[s + o])
    RR = mix(R, Rw, u)
    adv = np.cumsum(u * float(c["v"]) / 60)
    p0 = P.copy()
    p0[:, :2] -= P[max(0, np.searchsorted(film, tgo) - 1), :2] * u[:, None]
    root = p0 * (1 - u[:, None]) + c["root"][k] * u[:, None]
    if turn:                                                          # turns on the first steps: the way bends with the body
        w = np.clip((film - tgo + .35) / 1.15, 0, 1)
        a = np.radians(turn) * w * w * (3 - 2 * w)
        ca, sa = np.cos(a), np.sin(a)
        Z = np.zeros((n, 3, 3)); Z[:, 0, 0], Z[:, 0, 1], Z[:, 1, 0], Z[:, 1, 1], Z[:, 2, 2] = ca, -sa, sa, ca, 1
        RR = np.einsum("fab,fjbc->fjac", Z, RR)
        root = np.einsum("fab,fb->fa", Z, root)
        st = np.diff(adv, prepend=0)
        root[:, 0] += np.cumsum(-sa * st)
        root[:, 1] += np.cumsum(ca * st)
        return dict(R=RR, root=root, v=0.0, **D)
    root[:, 1] += adv
    return dict(R=RR, root=root, v=0.0, **D)
