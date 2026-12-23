"""Bakes all shapes of the dna place from real structures (public domain PDB files). Farm, processor only:
  py/bin/python dna/make.py helix|spool|hero|links|bits        (all without a name)
Writes out/dna/*.npz: v (vertices, nm), f (triangles), and per vertex: cav (0 deep in a crevice .. 1 open), warm (element / kind), kind (0 protein, 1 DNA backbone, 2 DNA base)."""
import gzip, os, sys, time
import numpy as np, gemmi, numba as nb
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from skimage.measure import marching_cubes
H = "/root/work/beats"; OUT = f"{H}/out/dna"; os.makedirs(OUT, exist_ok=True)
RISE, TWIST = .334, np.radians(34.3)
RAD = {"C": .170, "N": .156, "O": .152, "P": .182, "S": .180}; WARM = {"C": .5, "N": .22, "O": .78, "P": .95, "S": .8}
KS = 2.6                                   # how hard an edge an atom has: small = melting into each other


def load(name):
    return gemmi.make_structure_from_block(gemmi.cif.read_string(gzip.open(f"{H}/ref/pdb/{name}.cif.gz").read().decode())[0])


def atoms(chain):
    p, e, n, r = [], [], [], []
    for res in chain:
        if res.name in ("HOH", "MN", "MG"):
            continue
        for a in res:
            if a.element.name in RAD and a.altloc in ("\0", "A"):
                p.append(a.pos.tolist()); e.append(a.element.name); n.append(a.name); r.append(res.seqid.num)
    return np.array(p) / 10, np.array(e), np.array(n), np.array(r)


@nb.njit(cache=True)
def splat(g, o, h, p, R, k, val, gv):
    for i in range(len(p)):
        c = R[i] * 2.05; q = (p[i] - o) / h; a = c / h
        for x in range(max(int(q[0] - a), 0), min(int(q[0] + a) + 2, g.shape[0])):
            for y in range(max(int(q[1] - a), 0), min(int(q[1] + a) + 2, g.shape[1])):
                for z in range(max(int(q[2] - a), 0), min(int(q[2] + a) + 2, g.shape[2])):
                    d2 = ((x - q[0]) ** 2 + (y - q[1]) ** 2 + (z - q[2]) ** 2) * h * h / (R[i] * R[i])
                    if d2 < 4.2:
                        w = np.exp(k * (1 - d2)); g[x, y, z] += w
                        for j in range(val.shape[1]):
                            gv[x, y, z, j] += w * val[i, j]


def surface(p, R, h, val, k=KS, level=1.0, wide=.55, cut=None, big=True):
    """The skin of a sum of soft balls. val: (n, j) values that are carried to the skin."""
    m = .45; o = p.min(0) - m; n = np.ceil((p.max(0) + m - o) / h).astype(int) + 1
    if cut is not None:
        o[2], n[2] = cut[0] - m, int((cut[1] - cut[0] + 2 * m) / h)
    g = np.zeros(n, np.float32); gv = np.zeros((*n, val.shape[1]), np.float32); splat(g, o, h, p, R, k, val.astype(np.float32), gv)
    v, f, nn, _ = marching_cubes(np.log(np.maximum(g, 1e-5)), np.log(level))          # the logarithm is almost straight between grid points: smooth reflections
    f = f[:, ::-1]; q = v.T
    w = ndi.map_coordinates(g, q, order=1); vals = np.stack([ndi.map_coordinates(gv[..., j], q, order=1) / w for j in range(val.shape[1])], 1)
    s = max(int(round(.12 / h)), 1); occ = np.clip(g[::s, ::s, ::s], 0, 1); H2 = h * s; nrm = -nn / (np.linalg.norm(nn, axis=1, keepdims=True) + 1e-9)
    def open_(sig, off):
        b = ndi.gaussian_filter(occ, sig / H2, mode="constant"); return ndi.map_coordinates(b, ((v * h + nrm * off) / H2).T, order=1, mode="nearest")
    # nn points along the rising or falling field, whichever: take the side that is emptier
    a, b = open_(.2, .15), None; nrm = -nrm; b = open_(.2, .15); sign = np.where(np.median(a - b) > 0, 1, -1)
    if sign < 0:
        nrm = -nrm
    c1, c2 = open_(.22, .2), open_(wide, wide * .9); cav = np.clip(1.25 - 1.35 * c1 - 1.0 * c2, 0, 1)
    return (v * h + o).astype(np.float32), f.astype(np.int32), cav.astype(np.float32), vals.astype(np.float32)


def save(name, **k):
    np.savez(f"{OUT}/{name}.npz", **k); print(f"{name}: " + ", ".join(f"{a} {b.shape}" for a, b in k.items() if hasattr(b, 'shape')), flush=True)


# ---------------------------------------------------------------- the ideal double helix, from the crystal 1BNA
BB = ["P", "OP1", "OP2", "O5'", "C5'", "C4'", "O4'", "C3'", "O3'", "C2'", "C1'"]
BONDS = [("P", "OP1", .148), ("P", "OP2", .148), ("P", "O5'", .159), ("O5'", "C5'", .144), ("C5'", "C4'", .151), ("C4'", "O4'", .145), ("C4'", "C3'", .153), ("C3'", "O3'", .143), ("C3'", "C2'", .153), ("C2'", "C1'", .152), ("O4'", "C1'", .141)]


def helix():
    st = load("1BNA")[0]; ch = [c for c in st if c.name in "AB"]; res = {}
    for c in ch:
        for r in c:
            if r.name in ("DA", "DT", "DG", "DC"):
                res[c.name, r.seqid.num] = (r.name[1], {a.name: np.array(a.pos.tolist()) / 10 for a in r})
    pairs = [(("A", i), ("B", 25 - i)) for i in range(1, 13)]
    # helix axis: the direction in which all C1' step alike, then the centre by least squares over the rotated copies
    X = np.array([[res[a][1]["C1'"], res[b][1]["C1'"]] for a, b in pairs]); P0, P1 = X[:-1].reshape(-1, 3), X[1:].reshape(-1, 3)
    best = None; ca, cb = P0.mean(0), P1.mean(0); U, S, Vt = np.linalg.svd((P0 - ca).T @ (P1 - cb)); D = np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))]); R = Vt.T @ D @ U.T; T = cb - R @ ca
    ang = np.arccos((np.trace(R) - 1) / 2); ax = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]]) / (2 * np.sin(ang)); rise = T @ ax
    print(f"1BNA mean step: twist {np.degrees(ang):.2f} deg, rise {rise:.4f} nm")
    c0 = np.linalg.lstsq(np.eye(3) - R, T - rise * ax, rcond=None)[0]
    if rise < 0:
        ax = -ax
    # each pair's own frame: x along its dyad (towards the major groove), z along the axis
    bb = {n: [] for n in BB}; base = {k: {} for k in "ATGC"}
    for a, b in pairs[1:-1]:
        for me, ot, up in ((a, b, 1), (b, a, -1)):
            z = ax * up; c1, c2 = res[me][1]["C1'"], res[ot][1]["C1'"]; mid = (c1 + c2) / 2; o = c0 + ax * ((mid - c0) @ ax)
            # both strands seen alike: turn by the dyad
            y = c1 - c2; y -= z * (y @ z); y /= np.linalg.norm(y); x = np.cross(y, z); F = np.stack([x, y, z]); 
            for n, p in res[me][1].items():
                q = F @ (p - o)
                m = {"O1P": "OP1", "O2P": "OP2"}.get(n, n)
                if m in bb:
                    bb[m].append(q)
                else:
                    base[res[me][0]].setdefault(m, []).append(q)
    t = {n: np.mean(v, 0) for n, v in bb.items()}; print("spread of the backbone, nm:", {n: round(float(np.std(v, 0).max()), 3) for n, v in bb.items()})
    bs = {k: {n: np.mean(v, 0) for n, v in d.items()} for k, d in base.items()}
    def rot(p, k):
        c, s = np.cos(TWIST * k), np.sin(TWIST * k); return np.array([c * p[0] - s * p[1], s * p[0] + c * p[1], p[2] + RISE * k])
    def irot(p, k):
        return rot(p, -k)
    print("O3'-P before", np.linalg.norm(rot(t["P"], 1) - t["O3'"]), np.linalg.norm(rot(t["P"], -1) - t["O3'"]))
    up = 1 if np.linalg.norm(rot(t["P"], 1) - t["O3'"]) < np.linalg.norm(rot(t["P"], -1) - t["O3'"]) else -1
    for it in range(400):
        for a, b, L in BONDS:
            d = t[b] - t[a]; l = np.linalg.norm(d); d *= (l - L) / l * .4; t[a] = t[a] + d; t[b] = t[b] - d
        p = rot(t["P"], up); d = p - t["O3'"]; l = np.linalg.norm(d); d *= (l - .160) / l * .4; t["O3'"] = t["O3'"] + d; t["P"] = irot(p - d, up)
    print("O3'-P after", np.linalg.norm(rot(t["P"], up) - t["O3'"]), "radius of P", np.hypot(*t["P"][:2]), "strand goes", up)
    for k, d in bs.items():
        print(k, {n: [round(float(c), 3) for c in p] for n, p in d.items() if n in ("C7", "C5", "N1", "N9")})
    np.save(f"{OUT}/helix.npy", dict(bb=t, base=bs, up=up), allow_pickle=True)


def dna_atoms(seq, first=0):
    """Straight DNA along +z, pair i at z = (first + i) * RISE. Gives positions, elements, names, pair number, strand, is-base."""
    d = np.load(f"{OUT}/helix.npy", allow_pickle=True).item(); P, E, N, I, S, B = [], [], [], [], [], []; comp = dict(A="T", T="A", G="C", C="G")
    for i, s in enumerate(seq):
        k = first + i; c, sn = np.cos(TWIST * k), np.sin(TWIST * k)
        for strand, letter in ((0, s), (1, comp[s])):
            for n, p in [*d["bb"].items(), *d["base"][letter].items()]:
                q = p if strand == 0 else p * [1, -1, -1]
                P.append([c * q[0] - sn * q[1], sn * q[0] + c * q[1], q[2] + RISE * k]); E.append(n[0]); N.append(n); I.append(k); S.append(strand); B.append(n not in d["bb"])
    return np.array(P), np.array(E), np.array(N), np.array(I), np.array(S), np.array(B)


def look_of(E, B, prot=False):
    R = np.array([RAD[e] for e in E]); w = np.array([WARM[e] for e in E]); kind = np.zeros(len(E)) if prot else np.where(B, 2.0, 1.0); return R, np.stack([w, kind], 1)


def seq(n, seed):
    return "".join(np.random.default_rng(seed).choice(list("ATGC"), n))


# ---------------------------------------------------------------- the spool, with loose tails
def coil(rng, start, away, n, box=None):
    """A loose protein chain: n residues, wandering outwards from start."""
    p = np.array(start, float); d = np.array(away, float); d /= np.linalg.norm(d); P, E = [], []
    for i in range(n):
        d = d + rng.normal(0, .62, 3) + .10 * np.array(away) / np.linalg.norm(away); d /= np.linalg.norm(d); p = p + d * .36; side = np.cross(d, rng.normal(0, 1, 3)); side /= np.linalg.norm(side)
        P += [p, p - d * .13 + side * .06, p + d * .13 - side * .05, p + d * .14 - side * .17]; E += ["C", "N", "C", "O"]
        q = p.copy()
        for j in range(rng.integers(1, 6)):
            side = side + rng.normal(0, .35, 3); side /= np.linalg.norm(side); q = q + side * .15; P.append(q.copy()); E.append(rng.choice(["C", "C", "C", "N", "O"]))
    return P, E


def spool():
    st = load("1AOI")[0]; rng = np.random.default_rng(5); dp, de, dn, dr, dc = [], [], [], [], []; pp, pe = [], []; ends = []
    for c in st:
        p, e, n, r = atoms(c)
        if not len(p):
            continue
        if c.name in "IJ":
            dp.append(p); de.append(e); dn.append(n); dr.append(r); dc += [c.name] * len(p)
        else:
            pp.append(p); pe.append(e); ca = p[n == "CA"]; ends.append(ca[0]); ends.append(ca[-1]); print(c.name, r.min(), r.max(), len(p))
    dp, de, dn, dr, dc = np.concatenate(dp), np.concatenate(de), np.concatenate(dn), np.concatenate(dr), np.array(dc); pp, pe = np.concatenate(pp), np.concatenate(pe)
    i = {r: dp[(dc == "I") & (dn == "C1'") & (dr == r)][0] for r in np.unique(dr[dc == "I"])}; j = {r: dp[(dc == "J") & (dn == "C1'") & (dr == r)][0] for r in np.unique(dr[dc == "J"])}; kj = np.array(list(j)); pj = np.array(list(j.values()))
    print("I", min(i), max(i), "J", min(j), max(j)); ki = sorted(i); mid = []
    tot = min(((s, np.mean([abs(np.linalg.norm(i[k] - j[s - k]) - 1.05) for k in ki if s - k in j])) for s in range(min(i) + min(j), max(i) + max(j) + 1) if sum(s - k in j for k in ki) > 100), key=lambda x: x[1]); print("pairs sum", tot); s = tot[0]
    ks = [k for k in ki if s - k in j]; mid = np.array([(i[k] + j[s - k]) / 2 for k in ks]); axis = np.stack([np.convolve(np.pad(mid[:, a], 5, mode="reflect", reflect_type="odd"), np.ones(11) / 11, "valid") for a in range(3)], 1)
    o = pp.mean(0); u, sv, vt = np.linalg.svd(axis - axis.mean(0), full_matrices=False); F = vt * np.sign(np.linalg.det(vt)); o = axis.mean(0)
    tr = lambda x: (np.asarray(x) - o) @ F.T; dp, pp, axis, ends = tr(dp), tr(pp), tr(axis), tr(ends)
    TP, TE = [], []
    for e in ends:
        r = e.copy(); r[2] *= 2.2; a, b = coil(rng, e, r / np.linalg.norm(r), int(rng.integers(9, 26))); TP += a; TE += b
    pp = np.concatenate([pp, TP]); pe = np.concatenate([pe, TE]); isb = np.array([not ("'" in n or n in ("P", "OP1", "OP2", "O1P", "O2P")) for n in dn])
    R1, V1 = look_of(de, isb); R2, V2 = look_of(pe, None, True); p = np.concatenate([dp, pp]); R = np.concatenate([R1, R2]); V = np.concatenate([V1, V2]); print("size", np.ptp(dp, axis=0), len(p), "atoms")
    t0 = axis[0] - axis[4]; t1 = axis[-1] - axis[-5]; info = dict(e0=axis[0], t0=t0 / np.linalg.norm(t0), e1=axis[-1], t1=t1 / np.linalg.norm(t1)); print(info)
    for name, h in (("spool_a", .066), ("spool_b", .10), ("spool_c", .22)):
        k = KS if h < .2 else 1.6; v, f, cav, val = surface(p, R * (1 if h < .2 else 1.08), h, V, k=k); save(name, v=v, f=f, cav=cav, warm=val[:, 0], kind=val[:, 1], **info)


# ---------------------------------------------------------------- the loose stretch in front of us, straight along z; scene.py bends it
NPAIR = 131


def hero():
    s = list(seq(NPAIR, 21)); m = NPAIR // 2
    s[m - 2:m + 3] = list("CATGA"); s = "".join(s); P, E, N, I, S, B = dna_atoms(s, -m); R, V = look_of(E, B)
    R = np.where(N == "C7", .178, R) * .92; it = np.where((I == 0) & (N == "C7"))[0]; print("candidates", [(k, P[k], S[k]) for k in it]); tg = it[0]; P = P.copy(); a = np.arctan2(P[tg, 1], P[tg, 0]); z0 = P[tg, 2]
    c, sn = np.cos(-a), np.sin(-a); P = np.stack([c * P[:, 0] - sn * P[:, 1], sn * P[:, 0] + c * P[:, 1], P[:, 2] - z0], 1); target = P[tg]; print("target", target, "atoms", len(P))       # the target now lies on +x of the straight helix, at s = 0
    d = np.linalg.norm(P - target, axis=1); o = np.argsort(d)[:14]; print("neighbours", [(N[k], I[k], round(float(d[k]), 3), np.round(P[k] - target, 3).tolist()) for k in o])
    np.savez(f"{OUT}/hero_atoms.npz", p=P, R=R, e=E, target=target, tg=tg, w=V[:, 0])
    tree = cKDTree(P); L = 4.2
    def skin(name, h, cut, keep, k=2.9, level=1.0, scale=1.0):
        near = (P[:, 2] > cut[0] - .5) & (P[:, 2] < cut[1] + .5); v, f, cav, val = surface(P[near], R[near] * scale, h, V[near], k=k, level=level, cut=cut); z = v[f][:, :, 2].mean(1); f = f[keep(z)]; use = np.unique(f); re = np.full(len(v), -1); re[use] = np.arange(len(use)); v, cav, val, f = v[use], cav[use], val[use], re[f].astype(np.int32)
        dd, ii = tree.query(v, 4, workers=4); w = np.exp(3 * (1 - (dd / R[ii]) ** 2)); w /= w.sum(1, keepdims=True); save(name, v=v, f=f, cav=cav, warm=val[:, 0], kind=val[:, 1], ai=ii.astype(np.int32), aw=w.astype(np.float32))
    zmax = P[:, 2].max()
    skin("hero_far", .036, (P[:, 2].min(), zmax), lambda z: np.abs(z) > L); skin("hero_near", .018, (-L - .2, L + .2), lambda z: np.abs(z) <= L + .07)
    skin("hero_core", .013, (-1.9, 1.9), lambda z: z < 99, k=2.2, scale=.60)


# ---------------------------------------------------------------- short straight pieces and small proteins
def rod(rng, L, r=.75, amp=.55, pitch=7):
    """Two or three protein strands wound loosely round each other: nuclear threads."""
    n = int(L * 95); z = rng.uniform(0, L, n); k = rng.integers(0, 3, n); a = 2 * np.pi * (z / pitch + k / 3); q = rng.normal(0, 1, (n, 3)); q /= np.linalg.norm(q, axis=1, keepdims=True); q *= (rng.random(n) ** .4)[:, None] * r
    return np.stack([amp * np.cos(a) + q[:, 0] * (1 + .25 * np.sin(z * 1.7 + k)), amp * np.sin(a) + q[:, 1], z + q[:, 2]], 1), rng.choice(list("CCCNO"), n)


def bits():
    P, E, N, I, S, B = dna_atoms(seq(120, 3)); R, V = look_of(E, B); v, f, cav, val = surface(P, R, .055, V); save("dna_a", v=v, f=f, cav=cav, warm=val[:, 0], kind=val[:, 1]); v, f, cav, val = surface(P, R, .11, V, k=2.0); save("dna_b", v=v, f=f, cav=cav, warm=val[:, 0], kind=val[:, 1])
    rng = np.random.default_rng(8)
    for i in range(3):
        p, e = rod(rng, 90); 
        for z in np.arange(4, 86, 5):
            a = rng.uniform(0, 6.28); q, w = coil(rng, [np.cos(a), np.sin(a), z], [np.cos(a), np.sin(a), rng.normal(0, .6)], int(rng.integers(5, 15))); p = np.concatenate([p, q]); e = np.concatenate([e, w])
        R, V = look_of(e, None, True); v, f, cav, val = surface(p, R * 1.1, .19, V, k=1.7); save(f"thread{i}", v=v, f=f, cav=cav, warm=val[:, 0], kind=val[:, 1])
    for name, src, chains in (("prot0", "2HHB", "A"), ("prot1", "1TUB", "A"), ("prot2", "1ATN", "A"), ("prot3", "1ATN", "D"), ("prot4", "2HHB", "ABCD"), ("prot5", "3KIN", "A")):
        st = load(src)[0]; pp, pe = [], []
        for c in st:
            if c.name in chains:
                p, e, n, r = atoms(c)
                if len(p):
                    pp.append(p); pe.append(e)
        p = np.concatenate(pp); e = np.concatenate(pe); o = p.mean(0); p = p - o
        if name == "prot5":
            p, e = p[np.linalg.norm(p, axis=1) < 4], e[np.linalg.norm(p, axis=1) < 4]
        q, w = coil(rng, p[0], p[0], 14); p = np.concatenate([p, q]); e = np.concatenate([e, w]); R, V = look_of(e, None, True); v, f, cav, val = surface(p, R, .085, V, k=2.2); save(name, v=v, f=f, cav=cav, warm=val[:, 0], kind=val[:, 1])
    p = np.array([[0, 0, 0], [.056, .043, 0], [-.056, .043, 0]]); v, f, cav, val = surface(p, np.array([.135, .115, .115]), .012, np.array([[.8, 0], [.3, 0], [.3, 0]]), k=2.4); save("water", v=v, f=f, cav=cav, warm=val[:, 0], kind=val[:, 1])


if __name__ == "__main__":
    for n in sys.argv[1:] or ["helix", "spool", "hero", "bits"]:
        t = time.time(); globals()[n](); print(f"== {n} {time.time() - t:.0f} s", flush=True)
