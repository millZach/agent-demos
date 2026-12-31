"""The other chair at the right end of the table: a striped shirt dries over its back, a sock on the shoulder, jeans on the seat. All cloth comes from laundry_sim.py (cloth simulation, cache/kitchen/laundry.npz)."""
import os

import numpy as np

from kitchen.kit import *
from kitchen.room import woodmat

A3 = np.array([1, 1, 0.0])
AT, TURN = (1.14, .0, 0), 2.70        # its back towards the camera, the seat towards the window


def chair_parts():
    """old bentwood chair, front looks along -y of its own space. [(V, F)]"""
    P = []
    r, h = .195, .455
    a = np.linspace(0, 2 * np.pi, 49)[:-1]
    ring = np.stack([r * np.cos(a), .97 * r * np.sin(a), np.full(48, h - .012)], -1)
    P.append(sweep(np.vstack([ring, ring[:1]]), .017, 12, False, (1, .9)))
    V = [(0, 0, h - .016)] + [(q * .19 * math.cos(b), q * .185 * math.sin(b), h - .010 - .006 * (1 - q)) for q in (.35, .7, 1) for b in a]
    F = [(0, 1 + i, 1 + (i + 1) % 48) for i in range(48)] + [(1 + k * 48 + i, 1 + (k + 1) * 48 + i, 1 + (k + 1) * 48 + (i + 1) % 48, 1 + k * 48 + (i + 1) % 48) for k in range(2) for i in range(48)]
    P.append((np.array(V), F))
    for s in (-1, 1):
        P.append(sweep(smoothpath([(s * .135, -.135, h - .02), (s * .150, -.155, .25), (s * .165, -.180, 0)], 6), [.0165, .0145, .0115], 12))
    back = smoothpath([(-.180, .215, 0), (-.158, .168, .25), (-.150, .150, h), (-.158, .185, .66), (-.142, .225, .82), (-.075, .245, .895), (0, .250, .910), (.075, .245, .895), (.142, .225, .82), (.158, .185, .66), (.150, .150, h), (.158, .168, .25), (.180, .215, 0)], 8)
    P.append(sweep(back, [.0120, .015, .015, .014, .014, .015, .015, .0120], 12))
    inner = smoothpath([(-.085, .168, h), (-.090, .188, .62), (-.070, .218, .76), (0, .233, .815), (.070, .218, .76), (.090, .188, .62), (.085, .168, h)], 8)
    P.append(sweep(inner, .0095, 10))
    ring = np.stack([.142 * np.cos(a), .142 * np.sin(a) + .005, np.full(48, .215)], -1)
    P.append(sweep(np.vstack([ring, ring[:1]]), .0085, 10, False))
    return P


def build(sc, t, q="draft"):
    wd = woodmat("CHAIR_OLD", (.17, .075, .030), .34)
    e = empty("CHAIR2", AT, (0, 0, TURN))
    V, F = join(chair_parts())
    mesh("chair2", V, F, wd, True, e)
    p = CACHE + "/laundry.npz"
    if not os.path.exists(p):
        print("no laundry yet", flush=True)
        return
    d = np.load(p)
    if "shirt_side" not in d.files:
        print("old laundry, run laundry_sim.py", flush=True)
        return
    stripe = dict(col=(.40, .41, .41), stripes=(.0165, .42, (.055, .095, .180), 0), thread=.0008, fuzz=.15)

    def piece(name, V, F, mat, uv, thick, level=1):
        u, F = np.unique(F, return_inverse=True)
        F = F.reshape(-1, 4)
        ob = mesh(name, V[u], F, mat, True, e, uv=uv[u])
        s = ob.modifiers.new("S", "SUBSURF")
        s.levels = s.render_levels = level
        s = ob.modifiers.new("T", "SOLIDIFY")
        s.thickness, s.offset = float(thick), 0
        return ob
    piece("wash_jeans", d["jeans_v"], d["jeans_f"], cloth("WASH_jeans", (.040, .062, .105), (.095, .125, .17), .0012, (1, 1), .1), d["jeans_uv"], d["jeans_t"])
    # ---- shirt: body with stripes down, sleeves with stripes along the arm, white cuffs, collar, front edge with buttons
    V, F, uv = d["shirt_v"], d["shirt_f"], d["shirt_uv"]
    c = np.abs(uv[F][..., 0].mean(1))
    m = cloth("WASH_shirt", uvscale=(1, 1), **stripe)
    white = cloth("WASH_white", (.47, .47, .45), None, .0008, (1, 1), .15)
    piece("wash_shirt", V, F[c < .25], m, uv, .0009)
    piece("wash_sleeves", V, F[(c >= .25) & (c < .69)], m, uv[:, ::-1], .0009)
    piece("wash_cuffs", V, F[c >= .685], white, uv, .0026)
    N = np.zeros_like(V)
    n_ = np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]])
    for k in range(4):
        np.add.at(N, F[:, k], n_)
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
    front = np.zeros(len(V), bool)
    front[F[d["shirt_side"] == 0]] = True
    if (N[front & (np.abs(uv[:, 0]) < .1)][:, 1]).mean() < 0:
        N = -N
    line = np.where(front & (np.abs(uv[:, 0]) < .001) & (uv[:, 1] > .001))[0]
    line = line[np.argsort(uv[line, 1])]
    C, Nc = V[line], N[line]
    right = np.where(front & (np.abs(uv[:, 0] - .0125) < .001) & (uv[:, 1] > .001))[0]
    right = right[np.argsort(uv[right, 1])]
    S = V[right] - C
    S /= np.linalg.norm(S, axis=1, keepdims=True)
    G = np.stack([C + S * w + Nc * h for w, h in ((-.0165, .0004), (-.016, .0030), (0, .0036), (.016, .0030), (.0165, .0004))], 1)
    q, k = np.meshgrid(np.arange(len(C) - 1), np.arange(4), indexing="ij")
    q = (q * 5 + k).ravel()
    vv = np.repeat(uv[line, 1], 5)
    piece("wash_placket", G.reshape(-1, 3), np.stack([q, q + 1, q + 6, q + 5], -1), white, np.c_[np.tile([-.016, -.015, 0, .015, .016], len(C)), vv], .0006)
    bt = plastic("BUTTON", (.55, .53, .47), .25)

    def button(p, n):
        M = Vector(n).to_track_quat("Z", "Y").to_euler()
        lathe("button", [(0, .0012), (.0030, .0012), (.0042, .0024), (.0056, .0022), (.0058, .0006), (.0050, 0)], bt, 24, e, loc=p, rot=M)
    for y in np.arange(.045, .56, .078):
        k = int(np.argmin(np.abs(uv[line, 1] - y)))
        button(C[k] + Nc[k] * .0044, Nc[k])
    for sg in (-1, 1):
        k = np.where(front & (np.abs(uv[:, 0] - sg * .725) < .004) & (np.abs(uv[:, 1] - .05) < .004))[0][0]
        button(V[k] + N[k] * .003, N[k])
    # collar: a band that stands up and folds over, open in front
    L = V[d["shirt_neck"]]
    i0 = int(np.argmin(np.abs(uv[d["shirt_neck"]][:, 0]) + (~front[d["shirt_neck"]]) * 9))
    L = np.roll(L, -i0, 0)
    L = np.vstack([L, L[:1]])
    for _ in range(2):
        L[1:-1] = (L[:-2] + L[2:] + 2 * L[1:-1]) / 4
    ce = L.mean(0)
    O = (L - ce) * A3
    O /= np.maximum(np.linalg.norm(O, axis=1, keepdims=True), 1e-6)
    s_ = np.linspace(0, 1, len(L))
    tip = np.exp(-(np.minimum(s_, 1 - s_) / .07) ** 2)[:, None]            # the two points in front are longer
    up = np.array([0, 0, 1.0])
    K = []
    for o_, h in ((-.001, -.004), (.001, .016), (.004, .029), (.010, .034), (.017, .028), (.026, .010), (.033, -.006)):
        K.append(L + O * o_ * (1 + .25 * tip) + up * (h - tip * max(o_ - .012, 0) * 1.0))
    K = np.stack(K, 1)
    n0, n1 = K.shape[:2]
    q, k = np.meshgrid(np.arange(n0 - 1), np.arange(n1 - 1), indexing="ij")
    q = (q * n1 + k).ravel()
    piece("wash_collar", K.reshape(-1, 3), np.stack([q, q + 1, q + n1 + 1, q + n1], -1), m, np.c_[np.repeat(s_ * .42, n1), np.tile(np.linspace(0, .08, n1), n0)], .0018)
    # ---- sock: red wool, pale heel and toe
    V, F, uv = d["sock_v"], d["sock_f"], d["sock_uv"]
    x, y = uv[F].mean(1).T
    pale = (x > .068) | (x < .0) & (y < -.12) | (y > .118)
    piece("wash_sock", V, F[~pale], cloth("WASH_sock", (.27, .045, .035), None, .0016, (1, 1), .6), uv, d["sock_t"])
    piece("wash_sock_ends", V, F[pale], cloth("WASH_sock_ends", (.50, .46, .38), None, .0016, (1, 1), .6), uv, d["sock_t"])
