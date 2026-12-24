# finger poses, worked out from the bones themselves: curl about the axis across the palm. Writes hands.json
def _hands():
    o, ax, D, Sd = gaunt.frame_hand(); from poses import turn
    out = {}
    def curl(bn, deg, axis, spread=0.):
        R = rig.data.bones[bn].matrix_local.to_quaternion(); q = Quaternion(Vector(axis), math.radians(deg)); q = Quaternion(Vector(D), math.radians(spread)) @ q if spread else q; return R.inverted() @ q @ R
    SG = 1 if (np.cross(Sd, ax) @ D) < 0 else -1       # turning about Sd by +SG brings the finger towards the palm
    P = dict(open=dict(index=(-4, -6, -4, 4), middle=(-3, -8, -4, 1), ring=(-3, -8, -4, -3), pinky=(-2, -8, -4, -8)), fist=dict(index=(62, 82, 48, 0), middle=(66, 80, 48, 0), ring=(66, 76, 46, 0), pinky=(68, 72, 46, 0)), claw=dict(index=(-10, 48, 34, 8), middle=(-6, 48, 34, 2), ring=(-6, 46, 34, -5), pinky=(-8, 44, 34, -13)))
    TH = dict(open=(0, -6, -4), fist=(18, 30, 42), claw=(-6, 22, 22)); si = 1 if (H('index_01_l') - o) @ Sd > 0 else -1
    pn = o + ax * .085 - D * .035
    def fk(rots, chain):
        # positions of the joints of a chain after turning each bone by a world-axis rotation (rest frame of its parent)
        Rm = np.eye(3); p = H(chain[0]); out_ = [p]
        for i, b_ in enumerate(chain): Rm = Rm @ rots[i]; e_ = H(chain[i + 1]) if i < len(chain) - 1 else T_(b_); p = p + Rm @ (e_ - H(b_)); out_.append(p)
        return np.array(out_), Rm
    rm = lambda ax_, a: np.array(Quaternion(Vector(ax_), a).to_matrix())
    def thumb_fist(f):
        # lay the thumb across the curled index and middle finger
        ch = lambda n: [f'{n}_0{i}_l' for i in (1, 2, 3)]; pos = {n: fk([rm(Sd, SG * math.radians(a)) for a in f[n][:3]], ch(n))[0] for n in ('index', 'middle')}
        front = lambda n: (pos[n][1] + pos[n][2]) / 2; Dn = unit(np.cross(unit(pos['index'][2] - pos['index'][1]), Sd)); Dn = Dn if Dn @ ax > 0 else -Dn
        t2 = (pos['index'][2] * .6 + pos['index'][3] * .4) - D * .024 - ax * .000 + Sd * si * .006; t3 = (pos['middle'][2] * .6 + pos['middle'][3] * .4) - D * .022 + Sd * si * .004
        c = ch('thumb'); g_ = np.random.default_rng(1); best = (9, None); x0 = np.zeros(5); sg_ = .5
        flex = unit(np.cross(unit(T_(c[1]) - H(c[1])), pn - H(c[1])))
        def rots(x): return [rm(A(1, 0, 0), x[0]) @ rm(A(0, 1, 0), x[1]) @ rm(A(0, 0, 1), x[2]), rm(flex, x[3]), rm(flex, x[4])]
        for k in range(6000):
            x = (best[1] if best[1] is not None else x0) + g_.normal(size=5) * sg_ * (.9995 ** k); x[3] = np.clip(x[3], -.1, 1.0); x[4] = np.clip(x[4], 0, 1.1); q = fk(rots(x), c)[0]; e_ = np.linalg.norm(q[2] - t2) + np.linalg.norm(q[3] - t3) * 1.2 + .004 * np.abs(x[:3]).sum()
            if e_ < best[0]: best = (e_, x)
        print('thumb', round(best[0], 4), best[1].round(2)); return rots(best[1]), c
    for name, d in P.items():
        r = {}
        for f, (a, b_, c, sp) in d.items():
            for i, v in enumerate((a, b_, c)): r[f'{f}_0{i + 1}_l'] = curl(f'{f}_0{i + 1}_l', SG * v, Sd, 0)
            if sp: q = Quaternion(Vector(D), math.radians(sp) * (1 if np.cross(D, ax) @ (Sd * si) > 0 else -1)); R = rig.data.bones[f'{f}_01_l'].matrix_local.to_quaternion(); r[f'{f}_01_l'] = R.inverted() @ q @ R @ r[f'{f}_01_l']
        for i, v in enumerate(TH[name]):
            bn = f'thumb_0{i + 1}_l'; t = unit(T_(bn) - H(bn)); tgt = pn if i else o + ax * .10 - D * .03; axis = unit(np.cross(t, tgt - H(bn))); r[bn] = curl(bn, v, axis)
        if name == 'fist':
            for R_, bn in zip(*thumb_fist(d)): R = rig.data.bones[bn].matrix_local.to_quaternion(); r[bn] = R.inverted() @ Matrix(R_.tolist()).to_quaternion() @ R
        for k in list(r):
            q = r[k]; R = rig.data.bones[k].matrix_local.to_quaternion(); w = R @ q @ R.inverted(); w2 = Quaternion((w.w, w.x, -w.y, -w.z)); kr = swap(k); Rr = rig.data.bones[kr].matrix_local.to_quaternion(); r[kr] = Rr.inverted() @ w2 @ Rr
        out[name] = {k: [round(x, 5) for x in q] for k, q in r.items()}
    json.dump(out, open('/root/work/anime/body/hands.json', 'w'), indent=0)
_hands()
