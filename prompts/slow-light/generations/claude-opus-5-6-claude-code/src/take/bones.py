"""Our body's bones at every moment, and which moment the eye, the shadow and the water show of each. Plain numpy.
Bones: 4x4 matrices in the world, metres, that carry resting points (metres) to where they are. Worked out once into take/cache/bones.npz and read back by every job."""
import hashlib, importlib.util, math, os, pathlib, sys
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parent; sys.path[:0] = [p for p in (str(HERE), str(ROOT / "src")) if p not in sys.path]
import sections, late, path, plan
def module(name, file):
    s = importlib.util.spec_from_file_location(name, file); m = importlib.util.module_from_spec(s); sys.modules[name] = m; s.loader.exec_module(m); return m
P = module("alien_pose", ROOT / "alien" / "pose.py"); NAMES = P.NAMES; PARENT = [NAMES.index(P.B[n][0]) if P.B[n][0] else -1 for n in NAMES]
MID = np.array([(P.B[n][1] * .5 + P.B[n][2] * .5) * .01 for n in NAMES])                         # the middle of each bone decides its moment
HZ = 2 * plan.FPS; T0, T1 = -9.0, 25.4; CACHE = HERE / "cache" / ("bones.npz" if HZ == 60 else f"bones_{HZ}.npz")          # twice as fine as the film; between two rows it goes in a straight line, which at 60 a second is at most 0.1 mm beside the true curve
def world_bones(t):
    b = path.body(t); M = P.pose(**b["values"]); h = math.radians(b["heading"]); R = np.eye(4); R[:2, :2] = [[math.cos(h), math.sin(h)], [-math.sin(h), math.cos(h)]]; R[:3, 3] = b["at"]; o = np.stack([M[n] for n in NAMES]); o[:, :3, 3] *= .01; return R @ o
def table():
    f = CACHE; key = hashlib.md5(b"".join((ROOT / x).read_bytes() for x in ("take/path.py", "src/plan.py", "alien/pose.py", "alien/bones.json", "take/bones.py", *(path.ARMS.FILES if path.ARMS else ())) if (ROOT / x).exists()) + b"".join((HERE / q).read_bytes() for q in ("ground.npz", "under.npy") if (HERE / q).exists())).hexdigest()
    if f.exists():
        with np.load(f) as z:
            if str(z["key"]) == key: return z["T"], z["M"].astype(float)
    T = np.arange(int(T0 * HZ), int(T1 * HZ) + 1) / HZ; M = np.stack([world_bones(t) for t in T]); f.parent.mkdir(exist_ok=True); g = f.with_name(f"bones.{key[:6]}.{os.getpid()}.npz"); np.savez(g, T=T, M=M.astype("f4"), key=key); g.replace(f); return T, M
class Bones:
    """Matrices of all bones, each at its own moment."""
    def __init__(s): s.T, s.M = table(); s.track = late.Track(s.T, np.einsum("tbij,bj->tbi", s.M[..., :3, :3], MID) + s.M[..., :3, 3])
    def at(s, te): a, u = s.track.index(np.broadcast_to(te, len(NAMES))); n = np.arange(len(NAMES)); u = u[:, None, None]; return s.M[a, n] * (1 - u) + s.M[a + 1, n] * u
    def moments(s, t, what="seen", ground=None):
        """The moment of each bone we see now: what = now, seen, shadow, mirror. Neighbours are evened out a little so that skin does not tear."""
        E = path.eye(t)[0]; te = np.full(len(NAMES), float(t)) if what == "now" else s.track.seen(t, E) if what == "seen" else s.track.shadow(t, E, ground or path.ground) if what == "shadow" else s.track.mirror(t, E, plan.WATER); return te
if __name__ == "__main__":
    import time; t = time.time(); b = Bones(); print(f"{len(NAMES)} bones, {len(b.T)} moments, {time.time() - t:.1f} s"); i = {n: NAMES.index(n) for n in ("head", "hand_R", "f1_3_R", "arm2_R", "foot_R" if "foot_R" in NAMES else "toes_R", "chest")}; from beats import project
    for t in np.r_[np.arange(0, 7, .25), 12, 13, 14, 15, 16, 17]:
        E = path.eye(t)[0]; a, q, now = b.moments(t), b.moments(t, "shadow"), b.moments(t, "now"); pa, pq = b.track.at(a), b.track.at(q); S, k = late.shadow_place(pq, path.ground); pj, sj = project(pa, t), project(S, t); print(f"{t:5.2f}", "  ".join(f"{n}: seen ({pj[j,0]:.2f},{pj[j,1]:.2f}) -{t-a[j]:.2f}s shadow ({sj[j,0]:.2f},{sj[j,1]:.2f}) -{t-q[j]:.2f}s" for n, j in i.items() if n in ("head", "hand_R", "f1_3_R")))
