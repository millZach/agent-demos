"""Grass Stains: the fall. MuJoCo body of capsules on this soil, started from the running pose at the trip; many small variations, best kept.
python motion_fall.py search N   -> fall_best.npz (and fall_top.npz)"""
import numpy as np, sys, json, os, time
import mujoco as mjc
from motion_lib import *
DT = 1 / 960.; SK = 8                                 # every 8th step = 120 Hz
J3 = dict(chest=((-50, 22), (-28, 28), (-38, 38)), neck=((-32, 25), (-18, 18), (-35, 35)), head=((-32, 25), (-18, 18), (-35, 35)), thigh=((-25, 118), (-42, 42), (-40, 40)), foot=((-52, 32), (-22, 22), (-22, 22)), hand=((-60, 65), (-28, 28), (-70, 70)))
J1 = dict(shin=(-148, -1.5), forearm=(3, 145), toes=(-15, 60))
X0, X1, Y0, Y1, RES = -7.0, 8.0, 54.0, 86.0, 0.05

def model():
    nx, ny = int((X1 - X0) / RES) + 1, int((Y1 - Y0) / RES) + 1; X, Y = np.meshgrid(np.linspace(X0, X1, nx), np.linspace(Y0, Y1, ny)); H = TR.height(X, Y); lo, hi = H.min(), H.max()
    out = [f'<mujoco><compiler angle="degree" autolimits="true"/><option timestep="{DT}" integrator="implicitfast" cone="elliptic" impratio="4"/><size memory="40M"/>',
           f'<asset><hfield name="h" nrow="{ny}" ncol="{nx}" size="{(X1-X0)/2} {(Y1-Y0)/2} {hi-lo} 2"/></asset>',
           '<default><geom solref="0.022 1.0" solimp="0.90 0.97 0.010" condim="4"/><joint armature="0.004"/></default><worldbody>',
           f'<geom name="soil" type="hfield" hfield="h" pos="{(X0+X1)/2} {(Y0+Y1)/2} {lo}" contype="1" conaffinity="2"/>']
    kids = {}
    for p in BIG: kids.setdefault(S.PARENT[p], []).append(p)
    def body(p):
        q = S.PARENT[p]; b = p.split("_")[0]; pos = PV[p] - (PV[q] if q else 0); out.append(f'<body name="{p}" pos="{pos[0]} {pos[1]} {pos[2]}">')
        if q is None: out.append('<freejoint name="root"/>')
        elif b in J3:
            for ax, v, r in zip("xyz", ("1 0 0", "0 1 0", "0 0 1"), J3[b]): out.append(f'<joint name="{p}_{ax}" axis="{v}" range="{r[0]} {r[1]}" stiffness="1" damping="0.5"/>')
        elif b in J1: out.append(f'<joint name="{p}" axis="1 0 0" range="{J1[b][0]} {J1[b][1]}" stiffness="1" damping="0.3"/>')
        else: out.append(f'<joint name="{p}" type="ball" range="0 165" stiffness="1" damping="0.4"/>')
        vol = [np.pi * r * r * np.linalg.norm(bb - a) + 4 / 3 * np.pi * r ** 3 for a, bb, r in CAPS[p]]
        for i, ((a, bb, r), v) in enumerate(zip(CAPS[p], vol)):
            out.append(f'<geom name="{p}.{i}" type="capsule" fromto="{" ".join(f"{x:.5f}" for x in (*a, *bb))}" size="{r}" mass="{S.MASS[b]*v/sum(vol):.4f}" contype="2" conaffinity="3"/>')
        for c in kids.get(p, []): body(c)
        out.append('</body>')
    body("pelvis"); out.append('</worldbody><contact>')
    near = [(p, S.PARENT[p]) for p in BIG if S.PARENT[p]] + [("neck", "upperarm_R"), ("neck", "upperarm_L"), ("head", "chest"), ("upperarm_R", "pelvis"), ("upperarm_L", "pelvis"), ("thigh_R", "thigh_L"), ("chest", "thigh_R"), ("chest", "thigh_L"), ("head", "upperarm_R"), ("head", "upperarm_L")] + [("toes_" + s, "shin_" + s) for s in "RL"] + [("hand_" + s, "upperarm_" + s) for s in "RL"]
    near = [(a, b) for a, b in near if not (a == "chest" and b.startswith("thigh"))]
    out += [f'<exclude body1="{a}" body2="{b}"/>' for a, b in near]
    out.append('</contact><equality><connect name="pin" body1="toes_R" anchor="0 0 0" active="false" solref="0.012 1" solimp="0.8 0.95 0.02"/></equality></mujoco>')
    m = mjc.MjModel.from_xml_string("\n".join(out)); m.hfield_data[:] = ((H - lo) / (hi - lo)).ravel(); return m

def qpos_of(m, A):
    """pose matrices (P,3,4) -> qpos"""
    q = np.zeros(m.nq); I = S.INDEX
    for j in range(m.njnt):
        nm = m.joint(j).name; a = m.jnt_qposadr[j]; p = m.body(m.jnt_bodyid[j]).name; R = A[I[p], :, :3]
        if nm == "root": q[a:a + 3] = A[I[p], :, 3]; x = Rot.from_matrix(R).as_quat(); q[a + 3:a + 7] = x[[3, 0, 1, 2]]; continue
        L = A[I[S.PARENT[p]], :, :3].T @ R; b = p.split("_")[0]
        if b in J3: q[a] = Rot.from_matrix(L).as_euler("XYZ")["xyz".index(nm[-1])]
        elif b in J1: q[a] = np.arctan2(L[2, 1], L[1, 1])
        else: x = Rot.from_matrix(L).as_quat(); q[a:a + 4] = x[[3, 0, 1, 2]]
    return q

def target(m, pose):
    """pose: {part: (flex, side, twist) deg | flex deg | rotvec for shoulders} -> qpos_spring vector"""
    q = np.zeros(m.nq)
    for j in range(m.njnt):
        nm = m.joint(j).name; a = m.jnt_qposadr[j]; p = m.body(m.jnt_bodyid[j]).name; b = p.split("_")[0]
        if nm == "root": continue
        v = pose.get(p, pose.get(b))
        if b in J3: q[a] = np.radians((v or (0, 0, 0))["xyz".index(nm[-1])]) * (1 if nm[-1] == "x" or p[-1] != "L" or b in ("chest", "neck", "head") else -1)
        elif b in J1: q[a] = np.radians(v if v is not None else dict(shin=-20, forearm=25, toes=5)[b])
        else:
            fl, ab, tw = v or (0, 10, 0); k = KS[p[-1]]; x = Rot.from_matrix(ry(np.radians(-k * ab)) @ rx(np.radians(fl)) @ rz(np.radians(k * tw))).as_quat(); q[a:a + 4] = x[[3, 0, 1, 2]]
    return q
POSES = dict(
    reach=dict(chest=(-18, 0, 0), neck=(8, 0, 0), head=(8, 0, 0), upperarm=(105, 25, 0), forearm=35, thigh_R=(10, 0, 0), thigh_L=(45, 0, 0), shin=-55, foot=(-15, 0, 0), hand=(35, 0, 0)),
    tuck=dict(chest=(-40, 0, 0), neck=(-28, 0, 0), head=(-26, 0, 0), upperarm=(55, 18, 0), forearm=95, thigh=(82, 8, 0), shin=-98, foot=(-10, 0, 0)),
    open=dict(chest=(-6, 0, 0), neck=(-6, 0, 0), head=(-4, 0, 0), upperarm=(40, 75, 0), forearm=35, thigh=(28, 22, 0), shin=-48, foot=(-20, 0, 0)),
    rest=dict(chest=(-7, 2, 4), neck=(-6, 0, 8), head=(-4, 0, 6), upperarm_R=(5, 62, 0), forearm_R=48, upperarm_L=(28, 34, 10), forearm_L=88, thigh_L=(62, 10, 0), shin_L=-92, thigh_R=(14, 14, -12), shin_R=-26, foot=(-22, 0, 0)))
STIFF = dict(chest=60, neck=9, head=8, thigh=38, shin=22, foot=6, toes=1.2, upperarm=13, forearm=7, hand=1.6); DAMP = dict(chest=3.2, neck=.35, head=.3, thigh=2.0, shin=1.0, foot=.25, toes=.03, upperarm=.65, forearm=.3, hand=.05)

def simulate(m, d, q0, v0, pr, t0, dur):
    n = int(round(dur * 120)); mjc.mj_resetData(m, d); d.qpos[:] = q0; d.qvel[:] = v0
    m.geom_friction[:] = [pr["mu"], 0.01, 0.002]; m.geom_solref[:, 0] = pr["soft"]
    part = [m.body(m.jnt_bodyid[j]).name.split("_")[0] for j in range(m.njnt)]; kj = np.array([STIFF.get(p, 0) for p in part]); dj = np.array([DAMP.get(part[m.dof_jntid[i]], 0) for i in range(m.nv)]); dj[:6] = 0; lim_ = np.array([p in ("upperarm", "forearm", "thigh", "shin", "hand", "foot") for p in part])
    P = {k: target(m, v) for k, v in POSES.items()}
    for k in P:                                            # asymmetry, different in every try
        for j in range(m.njnt):
            if m.jnt_type[j] == 3: P[k][m.jnt_qposadr[j]] += pr["asym"][k][j] * 0.30
    ball, tk2 = (pr["ball"], .75) if BALL else (0., .6)                       # BALL: stays partly tucked between the rolls
    seq = [(0, q0), (0.10, P["reach"]), (pr["t_tuck"], P["tuck"]), (pr["t_open"], P["open"] * (1 - ball) + P["tuck"] * ball), (pr["t_tuck2"], P["tuck"] * tk2 + P["open"] * (1 - tk2)), (pr["t_open2"], P["open"]), (pr["t_rest"], P["rest"])]
    tk = np.array([s[0] for s in seq]); e = m.equality("pin").id; b = m.body("toes_R").id
    mjc.mj_forward(m, d); m.eq_data[e, 0:3] = 0; m.eq_data[e, 3:6] = d.xpos[b]; d.eq_active[e] = 1
    out = np.zeros((n, m.nq)); vel = np.zeros((n, m.nv)); nb = m.nbody; frc = np.zeros((n, nb)); d.qvel[3:6] += pr["dw"]
    bid = m.geom_bodyid; soil = m.geom("soil").id; f6 = np.zeros(6)
    for i in range(n * SK):
        t = i * DT
        if i % SK == 0:
            out[i // SK] = d.qpos; vel[i // SK] = d.qvel; k = min(np.searchsorted(tk, t, "right") - 1, len(seq) - 1); a, bq = seq[k], seq[min(k + 1, len(seq) - 1)]; w = 0 if bq is a else float(ss((t - a[0]) / (bq[0] - a[0]))); qs = a[1] * (1 - w) + bq[1] * w
            for j in range(m.njnt):
                if m.jnt_type[j] == 1: c = m.jnt_qposadr[j]; qs[c:c + 4] /= max(np.linalg.norm(qs[c:c + 4]), 1e-6)
            m.qpos_spring[:] = qs; stiff = pr["k"] * np.interp(t, [0, .15, pr["t_rest"] - .4, pr["t_rest"] + .3, 4], [1, 1, .8, .22, .15] if LOOSE else [1, 1, .8, .45, .4]); limp = np.interp(t, [pr["t_rest"] - .1, pr["t_rest"] + .7], [1, .22]); m.jnt_stiffness[:] = kj * stiff * np.where(lim_, limp, 1); m.dof_damping[:] = dj * pr["kd"] * np.interp(t, [0, 2.4, 3.4], [1, 1.2, 1.5] if LOOSE else [1, 1.2, 3.0])
            for c in range(d.ncon):
                g1, g2 = d.contact[c].geom
                if g1 == soil or g2 == soil: mjc.mj_contactForce(m, d, c, f6); frc[i // SK, bid[g2 if g1 == soil else g1]] += f6[0]
        if t > pr["pin"] and d.eq_active[e]: d.eq_active[e] = 0
        # grass: drag on whatever moves low through it
        if i % 4 == 0:
            z = d.xipos[:, 2] - TR.height(d.xipos[:, 0], d.xipos[:, 1]); vb = np.zeros((nb, 3)); d.xfrc_applied[:] = 0
            low = np.clip(1 - z / 0.30, 0, 1); mjc.mj_comVel; vb = d.cvel[:, 3:6] + np.cross(d.cvel[:, 0:3], d.xipos - d.subtree_com[1]); d.xfrc_applied[:, :3] = -vb * (low * m.body_mass * pr["drag"])[:, None]
        mjc.mj_step(m, d)
        if pr.get("quick") and i == int(1.9 / DT) and not (66.3 < d.qpos[1] < 70.2 and -2.0 < d.qpos[0] < 1.0): return None
        if not np.isfinite(d.qpos).all() or abs(d.qvel).max() > 400: return None
    return dict(q=out, v=vel, f=frc)

def world(m, d, Q):
    """qpos list -> (n, P_big...) full pose matrices (n, P, 3, 4) without fingers (fingers follow the hand)"""
    n = len(Q); M = np.zeros((n, len(S.PARTS), 3, 4)); 
    for i in range(n):
        d.qpos[:] = Q[i]; mjc.mj_kinematics(m, d)
        for p in BIG: b = m.body(p).id; M[i, S.INDEX[p], :, :3] = d.xmat[b].reshape(3, 3); M[i, S.INDEX[p], :, 3] = d.xpos[b]
    return M
def rand(rg):
    a = rg.uniform; tt = a(.22, .5); to = tt + a(.35, .9); t2 = to + a(.25, .6); o2 = t2 + a(.3, .7)
    return dict(pin=a(.09, .24), mu=a(.65, 1.15), soft=a(.010, .018), k=a(.6, 1.6), kd=a(.7, 1.8), drag=a(.2, 1.6), t_tuck=tt, t_open=to, t_tuck2=t2, t_open2=o2, t_rest=max(o2 + a(.1, .5), 2.2), dw=np.array([a(-1, .3), a(-1.5, 1.5), a(-1.5, 1.5)]), asym={k: rg.normal(0, 1, 60) for k in POSES}, ball=a(.1, .85))
AMP = float(os.environ.get("AMP", .05))
def vary(pr, seed, amp):
    if seed == 0: return pr
    g = np.random.default_rng(seed + 10 ** 6)
    for k in pr:
        if k == "asym": pr[k] = {a: b + g.normal(0, amp * 3, b.shape) for a, b in pr[k].items()}
        elif k == "dw": pr[k] = pr[k] + g.normal(0, amp * 2, 3)
        else: pr[k] = pr[k] * (1 + g.normal(0, amp))
    return pr
CHAIN = [(int(a.split(":")[0]), float(a.split(":")[1])) for a in os.environ.get("CHAIN", "").split() if a]                  # changes already chosen: "seed:amount seed:amount"
def variant(base, seed, amp=None):
    """small change of a try that already looks good (after the changes in CHAIN)"""
    pr = rand(np.random.default_rng(base))
    for a, b in CHAIN: pr = vary(pr, a, b)
    return vary(pr, seed, amp or AMP)
LOOSE = bool(int(os.environ.get("LOOSE", 0))); BASE = None; BALL = bool(int(os.environ.get("BALL", 1)))
def pick(seed): return rand(np.random.default_rng(seed)) if BASE is None else variant(BASE, seed)
def shape(m, q):
    """a few points of the pose at every 2nd sample: knee fronts, hands, head, shoulders"""
    d = shape.d = getattr(shape, "d", None) or mjc.MjData(m); o = []
    for x in q[::2]:
        d.qpos[:] = x; mjc.mj_kinematics(m, d); g = lambda p, l: d.xpos[m.body(p).id] + d.xmat[m.body(p).id].reshape(3, 3) @ np.array(l)
        o.append([g("shin_R", (0, .036, -.015)), g("shin_L", (0, .036, -.015)), g("hand_R", (0, 0, -.05)), g("hand_L", (0, 0, -.05)), g("head", (0, 0, .06)), g("upperarm_R", (0, 0, 0)), g("upperarm_L", (0, 0, 0)), g("chest", (0, 0, .1))])
    return np.array(o)
def score(m, r, Mk=None):
    q, v = r["q"], r["v"]; n = len(q); R = Rot.from_quat(q[:, [4, 5, 6, 3]]).as_matrix(); w = v[:, 3:6]          # body frame angular velocity
    fwd = -np.cumsum(w[:, 0]) / 120 / 2 / np.pi; turns = np.cumsum(np.linalg.norm(np.where(np.linalg.norm(w, axis=1, keepdims=True) > 1.2, w, 0), axis=1))[-1] / 120 / 2 / np.pi
    sp = np.linalg.norm(v[:, :3], axis=1); i26 = int(3.55 * 120); end = q[min(i26, n - 1)]; up = R[-1][:, 2]; fr = R[-1][:, 1]; z = q[:, 2] - TR.height(q[:, 0], q[:, 1])
    late = sp[int(3.3 * 120):].mean(); stop = np.where(sp > 0.35)[0]; ts = stop[-1] / 120 if len(stop) else 0
    P = shape(m, q); gp = P[:, :, 2] - TR.height(P[:, :, 0], P[:, :, 1]); V = np.gradient(P, axis=0) * 60; tk = np.arange(len(P)) / 60; kn = (gp[:, 0] < (.034 if LOOSE else .022)) & (tk > .05); path = float((np.linalg.norm(V[:, 0], axis=1) * kn).sum() / 60)
    ax = R[-1][:, 2]; hands = [float((P[-1, 2 + i] - P[-1, 5 + i]) @ ax) for i in (0, 1)]; roll = float(np.linalg.norm(w[int(1.9 * 120):int(3.2 * 120)], axis=1).sum() / 120 / 2 / np.pi); knees = [float(-np.degrees(q[-1][m.jnt_qposadr[m.joint("shin_" + x).id]])) for x in "RL"]
    s = 0; s += 2.0 * max(0, abs(end[1] - 69.35) - .35); s += 2.0 * max(0, abs(end[0] + .7) - .4); s += (6 if LOOSE else 5) * max(0, .45 - path); s += 3 * max(0, max(hands) - .02) + 2 * max(0, min(hands) + .10); s += 2.5 * max(0, .45 - roll); s += .02 * max(0, 55 - max(knees)); s += 4 * max(0, abs(turns - 3.05) - .35); hz = [float(gp[-1, 2 + i]) for i in (0, 1)]; s += 4 * max(0, max(hz) - .22) ; s += 1.5 * max(0, 1.4 - fwd[-1]); s += 5 * max(0, late - (.2 if LOOSE else .08)); s += (4 if LOOSE else 2) * max(0, abs(ts - 3.1) - (.2 if LOOSE else .35))
    s += 4 * max(0, .60 - up[1]) + 4 * max(0, .60 - fr[2]); s += 1.5 * max(0, z.max() - 1.15) * 3; return s, dict(knee=round(path, 2), hz=np.round(hz, 2).tolist(), hands=np.round(hands, 2).tolist(), roll=round(roll, 2), knees=np.round(knees).tolist(), turns=round(float(turns), 2), fwd=round(float(fwd[-1]), 2), end=[round(float(x), 2) for x in end[:2]], late=round(float(late), 3), stop=round(ts, 2), head_downhill=round(float(up[1]), 2), front_up=round(float(fr[2]), 2), zmax=round(float(z.max()), 2))

_G = {}
def _init(q0, v0, t0, dur): os.nice(5); _G.update(m=model(), q0=q0, v0=v0, t0=t0, dur=dur); _G["d"] = mjc.MjData(_G["m"])
def _try(seed):
    pr = pick(seed); pr["quick"] = True; r = simulate(_G["m"], _G["d"], _G["q0"], _G["v0"], pr, _G["t0"], _G["dur"])
    return (1e9, seed, None) if r is None else (lambda x: (x[0], seed, x[1]))(score(_G["m"], r))
START = 19.0 + 3 / 120; DUR = 4.4
FROZEN = "/work/grass/motion/fall_start.npz"
def frozen(): return {k: v for k, v in np.load(FROZEN).items()} if os.path.exists(FROZEN) else None
def state():
    """pose and speed at the start of the fall. Kept in a file, so later changes to the run cannot change the chosen tumble (FREEZE=1 writes a new one)"""
    import motion_run as RU
    fz = frozen()
    if fz is not None and not os.environ.get("FREEZE"): return model(), fz["q0"], fz["v0"]
    t, C, g, inf = RU.build(); root, L, _ = solve(C); i = int(round(START * HZ)); M = fk(root[i - 1:i + 2], {k: v[i - 1:i + 2] for k, v in L.items()}); m = model(); q = [qpos_of(m, a) for a in M]; v = np.zeros(m.nv); mjc.mj_differentiatePos(m, v, 2 / HZ, q[0], q[2]); np.savez(FROZEN, q0=q[1], v0=v, root=root[i - 72:i + 2], i0=i - 72, **{"L_" + k: x[i - 72:i + 2] for k, x in L.items()}); return m, q[1], v
if __name__ == "__main__":
    from multiprocessing import Pool
    if len(sys.argv) > 5: BASE = int(sys.argv[5])
    N = int(sys.argv[2]); s0 = int(sys.argv[3]) if len(sys.argv) > 3 else 0; t0 = time.time(); m, q0, v0 = state(); print("dofs", m.nv, "mass", m.body_mass.sum(), "v0", v0[:6])
    res = []; budget = float(os.environ.get("BUDGET", 45))                      # stops by itself in time to report
    with Pool(8, _init, (q0, v0, START, DUR)) as p:
        for r in p.imap_unordered(_try, range(s0, s0 + N), chunksize=1):
            res.append(r)
            if time.time() - t0 > budget: break
        p.terminate()
    res.sort(key=lambda r: r[0]); N = len(res)
    print(N, "tries", round(time.time() - t0), "s, kept", sum(r[0] < 1e8 for r in res)); top = []; tag = sys.argv[4] if len(sys.argv) > 4 else "fall"
    d = mjc.MjData(m)
    for s, seed, inf in [r for r in res[:6] if r[0] < 1e8]:
        print(round(s, 2), seed, inf); r = simulate(m, d, q0, v0, pick(seed), START, DUR); top.append((seed, r))
    np.savez(f"{tag}_top.npz", seeds=[a for a, _ in top], M=np.array([world(m, d, r["q"]) for _, r in top]).astype(np.float32), f=np.array([r["f"] for _, r in top]).astype(np.float32), names=np.array([m.body(i).name for i in range(m.nbody)]))
    import motion_view as V
    from multiprocessing import Process
    A = np.load(f"{tag}_top.npz")["M"].astype(float); ps = [Process(target=V.sheet, args=(A[k][::4], None, range(0, 112, 4), f"{tag}_{k}.jpg", "uq", 170, 150), kwargs=dict(cols=10, scale=1.1)) for k in range(min(3, len(A)))]; [p.start() for p in ps]; [p.join() for p in ps]
