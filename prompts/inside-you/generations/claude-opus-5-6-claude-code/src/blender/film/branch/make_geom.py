"""Makes geom_b.py and place_b.py from the approved mitochondrion's scripts (blender/mito): straighter tube that fits the twig, a short side bud,
   and two chosen cristae on the slice plane: a hook (J) and a plain one beside it (K), whose edges run away into depth. python make_geom.py <mito dir>"""
import sys; A = sys.argv[1]
def sub(s, pairs):
    for a, b in pairs: assert s.count(a) == 1, (s.count(a), a); s = s.replace(a, b)
    return s
g = open(A + '/geom.py').read()
g = sub(g, [
 ("os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pylib')", "'/root/work/insideyou/mito/pylib'"),
 ("main = np.array([[0, 0, 0], [330, 75, 25], [760, 40, 60], [1180, -75, 15], [1600, -70, -55]], float)", "main = np.array([[-20, 44, 2], [330, 74, 32], [760, 62, 44], [1180, 40, 14], [1620, 66, 0]], float)"),
 ("br = np.array([[1000, -30, 40], [1075, 130, 85], [1165, 300, 80], [1260, 450, 20]], float)", "br = np.array([[1010, 48, 30], [1035, 70, 55], [1062, 96, 84], [1090, 118, 108]], float)"),
 ("r1 = 226 + 15 * np.sin(S1 / 173 + 0.6) + 8 * np.sin(S1 / 71 + 2) - 78 *", "r1 = 203 + 11 * np.sin(S1 / 173 + 0.6) + 6 * np.sin(S1 / 71 + 2) - 66 *"),
 ("np.exp(-((S1 - 640) / 95) ** 2)", "np.exp(-((S1 - 668) / 88) ** 2)"),
 ("r2 = 164 + 9 * np.sin(S2 / 60) + 10 * (S2 / L2)", "r2 = 138 + 0 * S2"),
 ("b = b + 7.0 * rough(190, 5)", "b = b + 5.0 * rough(190, 5)"),
 ("nuc = np.array([[95, -60, -20], [905, 95, 75]], float)     # room left for two DNA nucleoids", "sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import hook\nnuc = np.r_[np.c_[np.array([[70, 60, 20], [930, 70, 50]], float), [60, 60]], hook.pocket()]     # room left for two DNA nucleoids and for the view of the hook"),
 ("ee = sx(ee, 60-np.sqrt((px-nuc[m,0])**2+(py-nuc[m,1])**2+(pz-nuc[m,2])**2), 12.)", "ee = sx(ee, nuc[m,3]-np.sqrt((px-nuc[m,0])**2+(py-nuc[m,1])**2+(pz-nuc[m,2])**2), 12.)"),
 ("order = rng.permutation(len(jobs))", '''@nb.njit(parallel=True, fastmath=True)
def carve2(q0, w, e, L, E, body, n1, n2, n3, n4, h, LUM, RIM):
    """a lamella given by its middle surface w and outline e; same lumen shape as in carve"""
    X, Y, Z = w.shape
    for x in nb.prange(X):
        for y in range(Y):
            for z in range(Z):
                i, j, k = x+q0[0], y+q0[1], z+q0[2]; w[x,y,z] += 3.5*n1[i,j,k]/4096+1.2*n2[i,j,k]/4096; e[x,y,z] = sx(sx(e[x,y,z]+3.*n2[i,j,k]/4096, 44+4*n2[i,j,k]/4096+body[i,j,k], 24.), 29+3*n4[i,j,k]/4096-L[i,j,k], 14.)
    for x in nb.prange(1, X-1):
        for y in range(1, Y-1):
            for z in range(1, Z-1):
                if abs(w[x,y,z]) > 60 or e[x,y,z] > 60: continue
                a, b, c = w[x+1,y,z]-w[x-1,y,z], w[x,y+1,z]-w[x,y-1,z], w[x,y,z+1]-w[x,y,z-1]; g = np.sqrt(a*a+b*b+c*c)+1e-6; a/=g; b/=g; c/=g; ww = abs(w[x,y,z])*2*h/g
                p, q, r = e[x+1,y,z]-e[x-1,y,z], e[x,y+1,z]-e[x,y-1,z], e[x,y,z+1]-e[x,y,z-1]; t = p*a+q*b+r*c; g = np.sqrt(max(p*p+q*q+r*r-t*t, 0.))/(2*h)
                i, j, k = x+q0[0], y+q0[1], z+q0[2]; ee = e[x,y,z]/min(max(g, .45), 3.); e1 = ee+RIM; s = sx(ww-LUM, e1, 5.); d = -sx(-s, -(np.sqrt(e1*e1+ww*ww)-RIM), 6.)
                if d < L[i,j,k]: L[i,j,k] = d; E[i,j,k] = ee
for nm in ('J', 'K'):                                                # the chosen cristae come first, the others keep their distance
    c0, c1 = hook.box(nm); sl = box(np.array(c0, float), np.array(c1, float)); q = [a[s_] for a, s_ in zip(ax, sl)]; w_, e_ = hook.sheet(nm, *np.meshgrid(*q, indexing='ij')); carve2(np.array([s_.start for s_ in sl]), w_.astype(np.float32), e_.astype(np.float32), L, E, body, n1, n2, n3, n4, H, LUM, RIM); say('chosen crista', nm)
order = rng.permutation(len(jobs))'''),
 ("far = np.min([np.linalg.norm(X - p, axis=-1) for p in nuc], 0) > 74", "far = np.min([np.linalg.norm(X - p[:3], axis=-1) - p[3] for p in nuc], 0) > 14"),
 ("    pts = pts * H + lo; want", "    pts = pts * H + lo; pts_ = pts[hook.off_ridge(pts) > 62]; pts = pts_ if len(pts_) > 20 else pts; want"),
])
open('geom_b.py', 'w').write(g)
p = open(A + '/place.py').read()
p = sub(p, [
 ("HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE + '/pylib')", "HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, '/root/work/insideyou/mito/pylib']; import hook"),
 ("PITCH = 13.0; tr = cKDTree(q); free = np.ones(len(q), bool); chain = []", '''PITCH = 13.0
def fixed():
    """the pairs we look at: evenly along the edge of the hook, the first one just behind the slice"""
    global HK
    c, d = hook.ridge(.7, 13.4, 17); c = snap(c, 6); c, ok = crest(c)
    for _ in range(4): c = c + (hook.ridge(.7, 13.4, 17)[0] - c)[:, 1:2] * d / d[:, 1:2]; c = snap(c, 4)
    nn = gr(D, c, 2.5); e = np.cross(d, nn); e /= np.linalg.norm(e, axis=1)[:, None]; e = np.where((e[:, 0] < 0)[:, None], -e, e); a, na, da = side(c, nn, e, .76); b, nb_, db = side(c, nn, -e, .76); 
    for x, k in ((a, na), (b, nb_)): x[0, 1] = CEN[1] + .7; k[0, 1] = 0; k[0] /= np.linalg.norm(k[0])          # the slice opens the first pair along its shafts
    say('chosen pairs', len(c), 'usable', (da & db).sum()); return a, na, b, nb_, e, da & db
FX = fixed(); near_h = lambda x: hook.off_ridge(x, 'J') < 30
tr = cKDTree(q); free = ~near_h(q); chain = []'''),
 ("a, na, b, nb_, ee = a[ok], na[ok], b[ok], nb_[ok], ee[ok]; vx", "a, na, b, nb_, ee = [np.r_[f[FX[5]], x[ok]] for f, x in zip(FX[:5], (a, na, b, nb_, ee))]; NF = int(FX[5].sum()); vx"),
 ("P_ = np.stack([a[sel], b[sel]], 1)", "say('chosen pairs placed', sel[:NF]); np.save(OUT + '/hero.npy', np.stack([np.c_[(a[:NF] - CEN) / 100, Ro.from_matrix(RA[:NF]).as_quat()], np.c_[(b[:NF] - CEN) / 100, Ro.from_matrix(RB[:NF]).as_quat()]], 1)[sel[:NF]])\nP_ = np.stack([a[sel], b[sel]], 1)"),
 ("nuc = np.array([[95, -60, -20], [905, 95, 75]], float)", "nuc = np.array([[70, 60, 20], [930, 70, 50]], float)"),
])
open('place_b.py', 'w').write(p)
