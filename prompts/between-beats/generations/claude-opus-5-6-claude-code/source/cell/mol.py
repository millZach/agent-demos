"""True molecular surfaces for the cell, as npz meshes in cell units (10 nm). py/bin/python cell/mol.py [names]"""
import gemmi, numpy as np, os, sys, urllib.request, time
from scipy import ndimage as nd
from skimage import measure
R = "/root/work/beats/ref/pdb"; O = "/root/work/beats/assets/cell"; os.makedirs(O, exist_ok=True)

def get(code, d=R):
    p = f"{d}/{code}.cif.gz"
    if not os.path.exists(p):
        p = f"{O}/{code}.cif.gz"
        if not os.path.exists(p):
            urllib.request.urlretrieve(f"https://files.rcsb.org/download/{code}.cif.gz", p + ".t"); os.replace(p + ".t", p)
    st = gemmi.read_structure(p); st.setup_entities(); return st

def pts(model, keep=None, every=False):
    P, C = [], []
    for i, ch in enumerate(model):
        if keep and ch.name not in keep: continue
        for r in ch:
            if r.name == "HOH": continue
            for a in r:
                if every or a.name in ("CA", "P", "CB", "C4'", "N9", "N1"):
                    P.append((a.pos.x, a.pos.y, a.pos.z)); C.append(i)
    return np.array(P) / 100.0, np.array(C)                      # angstrom to units of 10 nm

def asm(st, name=None):
    if st.assemblies:
        try:
            return gemmi.make_assembly(st.assemblies[0], st[0], gemmi.HowToNameCopiedChain.AddNumber)
        except Exception as e: print("asm", e)
    return st[0]

def surf(P, vox, sig, level, C=None, name="", step=1, period=None):
    """gaussian density of the points -> mesh, with cav = how deep in a crevice (0 deep .. 1 proud) and part = which chain"""
    lo = P.min(0) - 5 * sig; n = np.ceil((P.max(0) + 5 * sig - lo) / vox).astype(int) + 1
    g = np.zeros(n, np.float32); ix = (P - lo) / vox; i = np.floor(ix).astype(int); f = ix - i
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                np.add.at(g, (i[:, 0] + a, i[:, 1] + b, i[:, 2] + c), abs(1 - a - f[:, 0]) * abs(1 - b - f[:, 1]) * abs(1 - c - f[:, 2]))
    d = nd.gaussian_filter(g, sig / vox); ref = np.percentile(d[tuple(i.T)], 50); v, fa, _, _ = measure.marching_cubes(d, level * ref, step_size=step)
    w = nd.gaussian_filter(g, 3.2 * sig / vox); cav = nd.map_coordinates(w, v.T, order=1); a, b = np.percentile(cav, [4, 96]); cav = 1 - np.clip((cav - a) / (b - a), 0, 1)
    part = np.zeros(len(v), np.float32)
    if C is not None:
        from scipy.spatial import cKDTree
        _, k = cKDTree(P).query(v * vox + lo); part = (np.array(C)[k] * .61803 % 1).astype(np.float32)
    v = v * vox + lo; return v.astype(np.float32), fa[:, ::-1].astype(np.int32), cav.astype(np.float32), part

def save(name, m):
    v, f, c, p, *no = m; np.savez(f"{O}/{name}.npz", v=v, f=f, cav=c, part=p, **(dict(no=no[0]) if no else {})); print(name, len(v), "points", len(f), "faces, size", np.round(np.ptp(v, axis=0), 2), flush=True)

def cut(v, f, cav, part, keep):
    """only the faces of one tile (no overlap: that showed as a dark line. The grid step divides the tile length, so both ends have the same edge), with the normals of the uncut surface: neighbours then join without a visible seam"""
    k = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); no = np.zeros_like(v)
    for i in range(3): np.add.at(no, f[:, i], k)
    no /= np.maximum(np.linalg.norm(no, axis=1), 1e-12)[:, None]; f = f[keep]; u, inv = np.unique(f, return_inverse=True); return v[u], inv.reshape(-1, 3).astype(np.int32), cav[u], part[u], no[u]

def frame_mt():
    st = get("3J2U"); m = st[0]; info = {}
    for ch in m:
        P, _ = pts(m, [ch.name]); print("3J2U chain", ch.name, len(P), np.round(P.mean(0), 2), st.get_entity_of(ch[0:]).name if 0 else "")
        info[ch.name] = P
    return info

def mt():
    I = frame_mt(); names = sorted(I, key=lambda k: -len(I[k])); print(names)
    tub = [k for k in I if len(I[k]) > 700]; kin = [k for k in I if k not in tub]
    # nearest pair of tubulins along the axis
    com = {k: I[k].mean(0) for k in I}; a, b = min(((x, y) for x in tub for y in tub if x < y), key=lambda q: abs(np.linalg.norm(com[q[0]] - com[q[1]]) - .41))
    ax = com[b] - com[a]; L = np.linalg.norm(ax); ax /= L; k = max(kin, key=lambda q: len(I[q])); mid = (com[a] + com[b]) / 2; out = com[k] - mid; out -= ax * (out @ ax); h = np.linalg.norm(out); out /= h; side = np.cross(ax, out); print("monomer step", L, "motor height", h)
    M = np.stack([out, side, ax]); T = {q: (I[q] - mid) @ M.T for q in (a, b, k)}; RAD = 1.06; rise = .405
    P, C = [], []; N = 20                                        # tile: 20 dimers = 16.2 units along +z; more on both sides so that the ends fit
    for pf in range(13):
        an = 2 * np.pi * pf / 13; c, s = np.cos(an), np.sin(an)
        for j in range(-2, N + 3):
            for q in (a, b):
                X = T[q].copy(); X[:, 0] += RAD; X[:, 2] += j * 2 * rise + pf * 3 * rise / 13
                P.append(np.stack([X[:, 0] * c - X[:, 1] * s, X[:, 0] * s + X[:, 1] * c, X[:, 2]], 1)); C += [(pf * 7 + j * 3 + (q == b)) % 97] * len(X)
    P = np.vstack(P); C = np.array(C)
    for name, vox, sig in (("mt", .06, .06), ("mt_lo", .15, .13)):
        v, f, cav, part = surf(P, vox, sig, .5, C); z = v[f].mean(1)[:, 2]; keep = (z >= 0) & (z < N * 2 * rise); save(name, cut(v, f, cav, part, keep))
    X = T[k].copy(); X[:, 0] += RAD; save("foot", surf(X, .025, .033, .45, np.arange(len(X)) // 60))          # motor head in the tube's own frame (tube axis z, out = +x)

def actin():
    m = get("1ATN")[0]; P, _ = pts(m, ["A"]); P -= P.mean(0); u, s, vt = np.linalg.svd(P, full_matrices=False); X = P @ vt.T; Q, C = [], []
    for j in range(-3, 30 + 3):                                  # 13 actins in 6 turns = 3.6 units
        an = np.radians(-166.15 * j); c, s = np.cos(an), np.sin(an); Y = X[:, [1, 2, 0]].copy(); Y[:, 0] += .16
        Q.append(np.stack([Y[:, 0] * c - Y[:, 1] * s, Y[:, 0] * s + Y[:, 1] * c, Y[:, 2] + j * .275], 1)); C += [j + 9] * len(Y)
    v, f, cav, part = surf(np.vstack(Q), 7.15 / 119, .06, .5, np.array(C)); z = v[f].mean(1)[:, 2]; save("actin", cut(v, f, cav, part, (z >= 0) & (z < 26 * .275)))

def npc():
    st = get("7R5K"); m = asm(st); P, C = pts(m); print("7R5K", len(P), P.min(0), P.max(0), len(m)); c = (P.min(0) + P.max(0)) / 2
    # eightfold axis: the direction with the odd moment
    w, V = np.linalg.eigh(np.cov((P - P.mean(0)).T)); print("moments", w); k = 0 if abs(w[1] - w[2]) < abs(w[0] - w[1]) else 2; ax = V[:, k]; e = np.cross(ax, [0.3, 1, .2]); e /= np.linalg.norm(e); M = np.stack([e, np.cross(ax, e), ax]); X = (P - P.mean(0)) @ M.T
    r = np.hypot(X[:, 0], X[:, 1]); print("radius", np.percentile(r, [0, 1, 5, 50, 95, 100]), "height", X[:, 2].min(), X[:, 2].max())
    np.savez(f"{O}/npc_pts.npz", X=X, C=C); save("npc_hi", surf(X, .085, .085, .4, C)); save("npc", surf(X, .13, .12, .42, C)); save("npc_lo", surf(X, .3, .25, .42, C))

CROWD = dict(c0="1AON", c1="1RYP", c2="1F52", c3="1U8F", c4="1T5A", c5="1I10", c6="2CG9", c7="1ALD", c8="2AKZ", c9="1A4O")
def crowd():
    for n, code in CROWD.items():
        try:
            P, C = pts(asm(get(code))); P -= P.mean(0); save(n, surf(P, .055, .055, .45, C))
        except Exception as e: print(n, code, "failed", e)

def ribo():
    P, C = pts(asm(get("4UG0"))); P -= P.mean(0); save("ribo", surf(P, .075, .07, .5, C)); save("ribo_lo", surf(P, .16, .13, .5, C))

def cage():
    P, C = pts(asm(get("1XI4"))); P -= P.mean(0); print("cage", np.ptp(P, axis=0)); save("cage", surf(P, .11, .10, .4, C))

for n in sys.argv[1:] or ["mt", "actin", "crowd", "ribo", "cage", "npc"]:
    t = time.time(); print("---", n)
    try: globals()[n]()
    except Exception as e:
        import traceback; traceback.print_exc()
    print(f"{time.time() - t:.0f} s", flush=True)
