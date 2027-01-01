"""bk30.py: two muddy trail bikes for the film.
  import bk30;  b = bk30.Bike("woman" | "man", col);  b.pose(j, k, M, roll, crank, steer=0, fork=.03, shock=.02)
j = instant 0, 1, 2 (scene frames), M = 4x4 bike frame -> world, all other values from ride.args(who, k).  b.pose_args(j, a) takes the dictionary of ride.args.
Bike frame: origin on the ground between the wheels, +y forward, +x to the rider's right, metres. Contact points: GRIP(side), PEDAL(side, crank), SADDLE (never move in the bike frame; the wheels move against it).
fork = .030 and shock = .020 (rolling) put both axles at z .365."""
import math, os, numpy as np
LIB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib", "bk30.blend")
BB = np.array([0, -.17, .34]); RA = np.array([0, -.60, .365]); FA = np.array([0, .62, .365]); WHEEL_R = .365; CRANK = .17; SADDLE = np.array([0, -.44, .885])
A0 = np.array([0, .5798, .3471]); UU = np.array([0, -.4067, .9135]); FF = np.array([0, .9135, .4067])          # steering axis: foot, direction, forward across it
def sa(s, o=0., x=0.): return A0 + UU * s + FF * o + np.array([x, 0, 0])
def _side(side): return 1. if side in ("R", "r", "right", 1) else -1.
def GRIP(side):
    """centre, axis (unit, pointing outwards), radius of the grip"""
    q = _side(side); return np.array([q * .335, .32, 1.045]), np.array([q * .98864, -.1225, .0872]), .0160
def PEDAL(side, crank=0.):
    """centre of the pedal and the normal of its level platform; shoe sole at centre z + .011"""
    q = _side(side); return BB + np.array([q * .13, q * .17 * math.cos(crank), q * .17 * math.sin(crank)]), np.array([0, 0, 1.])
# rear end, neutral (shock = .020): places in the plane (y, z)
P_ = np.array([-.197, .395]); D_ = np.array([-.590, .400]); R_ = np.array([-.243, .606]); U_ = np.array([-.352, .628]); S_ = np.array([-.177, .606]); L_ = np.array([-.116, .430]); RA2 = RA[1:]; BB2 = BB[1:]; SAG = (.030, .020)
_rot = lambda a, v: np.array([math.cos(a) * v[0] - math.sin(a) * v[1], math.sin(a) * v[0] + math.cos(a) * v[1]]); _ang = lambda v: math.atan2(v[1], v[0]); _wr = lambda a: (a + math.pi) % (2 * math.pi) - math.pi
def _solve(phi):
    d = P_ + _rot(phi, D_ - P_); a, b = np.linalg.norm(U_ - D_), np.linalg.norm(U_ - R_); q = R_ - d; L = np.linalg.norm(q); x = (a * a - b * b + L * L) / 2 / L; h = math.sqrt(max(a * a - x * x, 0)); n = q / L; m = np.array([-n[1], n[0]]); c = [d + n * x + m * h, d + n * x - m * h]; u = min(c, key=lambda p: np.linalg.norm(p - U_)); rho = _wr(_ang(u - R_) - _ang(U_ - R_)); s = R_ + _rot(rho, S_ - R_); return d, u, rho, s
_PH = np.linspace(-.20, .24, 221); _LN = np.array([np.linalg.norm(_solve(p)[3] - L_) for p in _PH]); _L0 = np.linalg.norm(S_ - L_)
def rear(shock):
    phi = float(np.interp(_L0 - (shock - SAG[1]), _LN[::-1], _PH[::-1])) if _LN[0] > _LN[-1] else float(np.interp(_L0 - (shock - SAG[1]), _LN, _PH))
    d, u, rho, s = _solve(phi); return dict(phi=phi, D=d, U=u, rho=rho, S=s, psi=_wr(_ang(u - d) - _ang(U_ - D_)), sig=_wr(_ang(s - L_) - _ang(S_ - L_)), RA=P_ + _rot(phi, RA2 - P_))
# chain: ring, cog, two pulleys
PIT = .0127; pr = lambda T: PIT / 2 / math.sin(math.pi / T)
T_RING, T_COG, T_U, T_L = 32, 16, 12, 14; X_RING, X_COG = .0520, .0557; PU_ = np.array([-.578, .283]); CAGE = .092; NL = 106
def belt(cs):
    """cs: (centre, radius, spin); closed path in the order of the chain's movement; returns for every circle (arrive angle, sweep) and the straight pieces"""
    n = len(cs); seg = []
    for i in range(n):
        (a, ra, sa_), (b, rb, sb) = cs[i], cs[(i + 1) % n]; D = b - a; k = sb * rb - sa_ * ra; th = _ang(D) - math.asin(np.clip(k / np.linalg.norm(D), -1, 1)); d = np.array([math.cos(th), math.sin(th)]); nn = np.array([d[1], -d[0]]); seg.append((a + sa_ * ra * nn, b + sb * rb * nn))
    arc = []
    for i in range(n): c, r, sp = cs[i]; a0 = _ang(seg[i - 1][1] - c); a1 = _ang(seg[i][0] - c); arc.append((a0, sp * ((sp * (a1 - a0)) % (2 * math.pi))))
    return seg, arc
def chain_path(ra, pu, cage):
    lo = pu + CAGE * np.array([math.cos(cage), math.sin(cage)]); cs = [(BB2, pr(T_RING), -1), (lo, pr(T_L), -1), (pu, pr(T_U), 1), (ra, pr(T_COG), -1)]; seg, arc = belt(cs); pts, xs = [], [X_RING, X_COG, X_COG, X_COG]
    for i in range(4):
        c, r, _ = cs[i]; m = max(3, int(abs(arc[i][1]) / .05)); a = arc[i][0] + arc[i][1] * np.linspace(0, 1, m); pts.append(np.c_[np.full(m, xs[i]), c[0] + r * np.cos(a), c[1] + r * np.sin(a)]); 
    p = np.concatenate(pts + [pts[0][:1]]); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p[:, 1:], axis=0), axis=1))]; return p, s, abs(arc[0][1])
def chain(phi, crank):
    """places (NL, 3) and directions of the links' middle points for a turned rear end; the cage takes up the slack"""
    ra = P_ + _rot(phi, RA2 - P_); pu = P_ + _rot(phi, PU_ - P_); a, b = -2.9, -.25
    for _ in range(26):
        m = (a + b) / 2; L = chain_path(ra, pu, m)[1][-1]
        if L > NL * PIT: a = m          # turning backwards makes the way longer
        else: b = m
    cage = (a + b) / 2; p, s, arc = chain_path(ra, pu, cage); L = s[-1]; ph = -(crank * pr(T_RING)) - pr(T_RING) * (_ang(p[0, 1:] - BB2) - math.pi / T_RING); q = (ph + np.arange(NL + 1) * L / NL); q = q - L * math.floor(q[0] / L); f = lambda t: np.stack([np.interp(t % L, s, p[:, c]) for c in range(3)], 1); return f(q), cage, pu, ra
# ---------------------------------------------------------------- the class
def _fc(ob):
    ad = ob.animation_data; ac = ad.action; return ac.layers[0].strips[0].channelbag(ad.action_slot).fcurves
class Bike:
    GROUPS = "F C S K U V T L W1 W2 T1 T2 Q R PR PL G".split()
    def __init__(s, who, col, freehub=False):
        import bpy; from mathutils import Matrix, Vector, Quaternion
        s.who = who; s.M_, s.V_ = Matrix, Vector; s.free = freehub; s.ob = {}; need = ["bk30_" + g for g in s.GROUPS if g != "T2" and "bk30_" + g not in bpy.data.meshes] + [n for n in ("bk30_chain", "bk30_hoses") if n not in bpy.data.meshes]
        mats = [n for n in ("bk30 paint red", "bk30 paint black") if n not in bpy.data.materials]
        if need or mats:
            with bpy.data.libraries.load(LIB, link=False) as (a, b): b.meshes = [n for n in need if n in a.meshes]; b.materials = [n for n in mats if n in a.materials]
        paint = bpy.data.materials["bk30 paint red" if who == "woman" else "bk30 paint black"]
        def mk(g, me):
            o = bpy.data.objects.new("bk30_%s_%s" % (who, g), me); col.objects.link(o); o.rotation_mode = "QUATERNION"
            for sl in o.material_slots:
                if sl.material and sl.material.name.startswith("bk30 paint"): sl.link = "OBJECT"; sl.material = paint
            o["seed"] = 0.0 if who == "woman" else 7.31
            for f in (0, 1, 2): o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_quaternion", frame=f)
            c = {(q.data_path, q.array_index): q for q in _fc(o)}; s.fc[g] = [c["location", i] for i in range(3)] + [c["rotation_quaternion", i] for i in range(4)]
            for q in s.fc[g]:
                for kp in q.keyframe_points: kp.interpolation = "LINEAR"
            s.ob[g] = o; return o
        s.fc = {}; s.q = {}
        for g in s.GROUPS: mk(g, bpy.data.meshes["bk30_" + ("T1" if g == "T2" else g)])
        for g in ("chain", "hoses"):
            me = bpy.data.meshes["bk30_" + g].copy(); o = mk(g, me); o.shape_key_add(name="Basis")
            for i in range(3):
                kb = o.shape_key_add(name="i%d" % i); kb.slider_min = 0; kb.slider_max = 1
                for f in range(3): kb.value = float(f == i); kb.keyframe_insert("value", frame=f)
            for q in _fc_keys(me):
                for kp in q.keyframe_points: kp.interpolation = "LINEAR"
        co = np.empty(len(s.ob["chain"].data.vertices) * 3, np.float32); s.ob["chain"].data.vertices.foreach_get("co", co); s.link = co.reshape(2, -1, 3); s.last = {}
        s.hose = [dict(r=float(r), n=int(n), m=int(m)) for r, n, m in np.array(bpy.data.meshes["bk30_hoses"]["spec"]).reshape(-1, 3)]
        for j in range(3): s.pose(j, 0, np.eye(4), 0, 0)
    def _set(s, g, j, M):
        l, q, _ = M.decompose(); r = s.q.get(g)
        if r is not None and r.dot(q) < 0: q.negate()
        s.q[g] = q
        for f, v in zip(s.fc[g], (*l, *q)): f.keyframe_points[j].co = (j, v)
    def pose_args(s, j, a): return s.pose(j, a["k"], a["M"], a["roll"], a["crank"], a.get("steer", 0.), a["fork"], a["shock"])
    def pose(s, j, k, M, roll, crank, steer=0., fork=.030, shock=.020):
        Mx, V = s.M_, s.V_; W = Mx([list(map(float, r)) for r in M]); T = lambda p: Mx.Translation(V(p)); X = lambda a: Mx.Rotation(a, 4, "X"); yz = lambda p: (0., float(p[0]), float(p[1])); r = rear(min(shock, .0465)); pts, cage, pu, ra = chain(r["phi"], crank)
        st = T(A0) @ Mx.Rotation(steer, 4, V(UU)) @ T(-A0); lo = st @ T(UU * (fork - SAG[0])); cas = crank * T_RING / T_COG if s.free else roll
        L = dict(F=Mx.Identity(4), C=T(yz(P_)) @ X(r["phi"]), S=T(yz(r["D"])) @ X(r["psi"]), K=T(yz(R_)) @ X(r["rho"]), U=T(yz(r["S"])) @ X(r["sig"]), V=T(yz(L_)) @ X(r["sig"]), T=st, L=lo, W1=lo @ T(FA) @ X(roll), W2=T(yz(r["RA"])) @ X(roll + 1.3), Q=T(yz(r["RA"])) @ X(cas), R=T(BB) @ X(crank), PR=T(PEDAL("R", crank)[0]), PL=T(PEDAL("L", crank)[0]), G=T(yz(pu)) @ X(cage + math.pi / 2), chain=Mx.Identity(4), hoses=Mx.Identity(4)); L["T1"] = L["W1"]; L["T2"] = L["W2"]
        for g, m in L.items(): s._set(g, j, W @ m)
        key = lambda o: o.data.shape_keys.key_blocks["i%d" % j].data
        # chain links
        a, b = pts[:-1], pts[1:]; c = (a + b) / 2; d = b - a; d /= np.linalg.norm(d, axis=1)[:, None]; m = s.link.shape[1] * 2 // NL; tm = s.link.reshape(NL, m, 3); up = np.cross(np.array([1., 0, 0])[None], d); sx = np.cross(d, up); co = c[:, None] + tm[..., 0:1] * sx[:, None] + tm[..., 1:2] * d[:, None] + tm[..., 2:3] * up[:, None]; key(s.ob["chain"]).foreach_set("co", co.astype(np.float32).ravel())
        # hoses from the bar to frame and fork
        A, Lo = np.array(st), np.array(lo); out = []
        for h, P in zip(s.hose, hose_paths(A, Lo)): out.append(hose_ring(P, h["r"], h["n"], h["m"]))
        key(s.ob["hoses"]).foreach_set("co", np.concatenate(out).astype(np.float32).ravel())
        for g in ("chain", "hoses"): s.ob[g].data.update()
        for o in s.ob.values(): o.update_tag()
        s.ob["chain"].animation_data.action.update_tag()
def _fc_keys(me): ad = me.shape_keys.animation_data; return ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves
def _sp(P, n):
    P = np.asarray(P, float); t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; m = np.gradient(P, t, axis=0); u = np.linspace(0, t[-1], n); i = np.clip(np.searchsorted(t, u, "right") - 1, 0, len(t) - 2); h = (t[i + 1] - t[i])[:, None]; q = (u[:, None] - t[i][:, None]) / h
    return (2 * q ** 3 - 3 * q ** 2 + 1) * P[i] + (q ** 3 - 2 * q ** 2 + q) * h * m[i] + (-2 * q ** 3 + 3 * q ** 2) * P[i + 1] + (q ** 3 - q ** 2) * h * m[i + 1]
_SM = {}
def _smooth(m, k=90):
    """a hose bends evenly: the points relax between their fixed ends"""
    if (m, k) not in _SM: A = np.eye(m); i = np.arange(2, m - 2); A[i] = 0; A[i, i] = .5; A[i, i - 1] = A[i, i + 1] = .25; _SM[m, k] = np.linalg.matrix_power(A, k)
    return _SM[m, k]
def hose_ring(P, r, n, m):
    C = _smooth(m) @ _sp(P, m); t = np.gradient(C, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; b = np.array([.3, .1, 1.]); B = np.empty_like(C)
    for i in range(m): b = b - t[i] * (b @ t[i]); b = b / math.sqrt(b @ b); B[i] = b
    A = np.cross(t, B); th = np.linspace(0, 2 * np.pi, n, endpoint=False); return (C[:, None] + r * (B[:, None] * np.cos(th)[None, :, None] + A[:, None] * np.sin(th)[None, :, None])).reshape(-1, 3)
# start in the frame of the bar (turns with steer), end in the frame of bike or fork legs
BAR_E = np.array([.98864, -.1225, .0872]); BAR_G = np.array([0, .898, -.439]); BAR_G = BAR_G - BAR_E * (BAR_G @ BAR_E); BAR_G /= np.linalg.norm(BAR_G); BAR_Q = np.cross(BAR_E, BAR_G); BAR_O = np.array([.335, .32, 1.045]) - BAR_E * .093
def lev(e, g, q, side=1): p = BAR_O + BAR_E * e + BAR_G * g + BAR_Q * q; return p * np.array([side, 1, 1])
def hose_paths(A, Lo):
    a = lambda p: (A @ np.r_[p, 1])[:3]; l = lambda p: (Lo @ np.r_[p, 1])[:3]; f = lambda p: np.array(p, float); mix = lambda p, w=.5: a(p) * w + f(p) * (1 - w)
    return [[a(lev(-.060, .026, -.002, 1)), a(lev(-.085, .030, -.003, 1)), a((.105, .432, .985)), mix((.035, .458, .940)), mix(sa(.592, .078, -.018), .4), f(sa(.5822, .040, -.0350)), f(sa(.5827, .010, -.0282)), f(sa(.5836, -.004, -.0245))],          # rear brake (right lever), into the left port
            [a(lev(-.048, .008, -.024, 1)), a(lev(-.075, .014, -.025, 1)), a((.110, .405, .945)), mix((.078, .430, .910)), mix(sa(.588, .068, .056), .4), f(sa(.5822, .036, .0355)), f(sa(.5827, .009, .0280)), f(sa(.5836, -.004, .0245))],          # shift housing, right port
            [a(lev(-.060, .026, -.002, -1)), a(lev(-.085, .030, -.003, -1)), a((-.116, .430, .975)), a(sa(.575, .080, -.108)), a(sa(.485, .052, -.101)), l(sa(.380, .016, -.0835)), l(sa(.300, .0145, -.0800)), l(sa(.190, .0145, -.0790)), l(sa(.130, .012, -.0700)), l((-.0420, .552, .470)), l((-.0300, .5575, .447))],          # front brake along the left leg to the caliper
            [a(lev(-.040, .006, -.022, -1)), a(lev(-.066, .012, -.024, -1)), a((-.120, .392, .950)), mix((-.088, .418, .905)), mix(sa(.576, .062, -.062), .4), f(sa(.5755, .036, -.0390)), f(sa(.5775, .009, -.0292)), f(sa(.5790, -.006, -.0245))]]          # dropper
HOSE_SPEC = [(.0026, 10, 56), (.0023, 10, 48), (.0026, 10, 64), (.0021, 10, 48)]
