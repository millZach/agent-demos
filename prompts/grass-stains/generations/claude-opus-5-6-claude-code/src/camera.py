"""Grass Stains: the friend's phone. Reads cache/motion.npz, writes cache/camera.npz and cache/stamps_friend.npy.
  pos (F, 3), R (F, 3, 3) camera to world (x right, y up, z back), Rsub (F, 7, 3, 3) rotations across one frame (-0.5 .. +0.5 of a frame) for the rolling shutter, friend (F, 4) x, y, ground z, heading of the friend's body, phone (F, 3)
Everything is a smooth function of time plus steps and breath: the hand is late, it never jumps."""
import numpy as np, sys, os
try:
    from scipy.ndimage import gaussian_filter1d as gf
    from scipy.interpolate import PchipInterpolator as Pchip
except ImportError: pass                                           # inside Blender only the constants are used
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import skeleton as S, terrain
from timeline import FPS, FRAMES, T
CACHE = "/work/grass/cache/"; SUB = 6; HZ = FPS * SUB          # work at 180 Hz
PHONE = (-0.66, 68.50, 0.62)                                    # where the phone is from 32 to 40.5 s: x, y, height over the soil
LEAN = 0.34                                                    # how far the phone goes towards its eye at 37.5 s
KNEE_FROM = (-0.25, -0.60, 0.76)                               # from which side the phone looks at the stain
HILL_X = 0.10; HILL = 8.0                                                     # degrees up when it has swung round to the hill: the friend's shadow below, sky above
LIFT = float(os.environ.get("LIFT", 0.34))
FOCAL = 26.0; SENSOR = 36.0

def smooth(x, sec): return gf(x, sec * HZ, axis=0, mode="nearest")
def noise(n, sec, seed, k=1):
    r = np.random.default_rng(seed).normal(0, 1, (n + 8 * int(sec * HZ) + 8, k)); y = gf(r, sec * HZ, axis=0)[4 * int(sec * HZ):][:n]; return y / y.std(0)
def unit(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)

def build(motion=CACHE + "motion.npz"):
    m = np.load(motion); M = m["M"].astype(float); t0 = np.arange(FRAMES) / FPS; n = FRAMES * SUB; t = np.arange(n) / HZ - 0.5 / FPS + 0.5 / HZ
    up = lambda a: np.column_stack([np.interp(t, t0, a[:, i]) for i in range(a.shape[1])])
    P = lambda name, off=(0, 0, 0): up(np.einsum("fij,j->fi", M[:, S.INDEX[name], :, :3], np.asarray(off, float)) + M[:, S.INDEX[name], :, 3])
    chest, head, pel, knee = P("chest", (0, 0, .1)), P("head", (0, .02, .08)), P("pelvis"), P("shin_R", (0, .02, 0)); rt = P("index3_R", (0, 0, -.015)); eye = P("head", (.045, .08, .09))
    body = 0.45 * chest + 0.25 * head + 0.30 * pel
    ry = np.interp(t, t0, M[:, S.INDEX["pelvis"], 1, 3]); rx = np.interp(t, t0, M[:, S.INDEX["pelvis"], 0, 3])
    # where the friend's body is: a lag behind the robot, then the walk into the cloud
    rest_y = np.median(ry[(t > 23) & (t < 28)]); rest_x = np.median(rx[(t > 23) & (t < 28)])
    lag = Pchip([0, 4, 5.4, 7, 9, 12, 15, 17, 19], [2.25, 2.30, 2.75, 3.1, 3.3, 3.7, 4.4, 5.1, 6.1])(np.clip(t, 0, 19)); fy = np.where(t < 19, smooth(ry, 0.35) - lag, 0)
    i19 = np.searchsorted(t, 19.0); y19, v19 = fy[i19 - 1], (fy[i19 - 1] - fy[i19 - 30]) * HZ / 29
    k = Pchip([19, 20.0, 21.2, 22.6, 24.4, 26.4, 28.6, 30.6, 32.2, 39, 40.6, 42.2, 48], np.r_[y19, y19 + 0.86 * v19, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0] + np.r_[0, 0, [PHONE[1] - 0.42 - q for q in (5.2, 3.6, 2.5, 1.6, 1.0, 0.35, 0.0, 0.0, 0.0, -0.10, 0.0)]])
    fy = np.where(t < 19, fy, k(np.clip(t, 19, 48))); fy = smooth(np.maximum.accumulate(np.where(t < 39, fy, -1e9)) * (t < 39) + fy * (t >= 39), 0.18)
    fx = Pchip([0, 4, 9, 14, 18.5, 22, 26, 31, 39, 41.6, 44, 48], [-1.15, -1.12, -1.35, -1.75, -1.60, rest_x - 0.55, PHONE[0] - 0.02, PHONE[0], PHONE[0], PHONE[0] - 0.05, PHONE[0], PHONE[0] + 0.05])(np.clip(t, 0, 48))
    v = np.hypot(np.gradient(fy), np.gradient(fx)) * HZ; vs = smooth(v, 0.2)
    # steps
    cad = np.interp(vs, [0, 0.25, 1.0, 3, 6.5], [0, 0.6, 1.7, 2.6, 3.05]); ph = np.cumsum(cad) / HZ; amp = np.interp(vs, [0, 0.5, 2, 5, 7], [0, 0.012, 0.030, 0.043, 0.048]); q = 2 * np.pi * ph
    bob = -amp * (np.abs(np.cos(q / 2)) ** 1.5 - 0.6) * 1.5; sway = amp * 0.75 * np.sin(q / 2); surge = amp * 0.35 * np.sin(q + 0.9)
    crouch = Pchip([0, 3.6, 8.0, 27.0, 29.4, 31.6, 38.9, 40.6, 42.6, 48], [1.00, 1.00, 1.46, 1.50, 1.25, PHONE[2] - 0.20, PHONE[2] - 0.20, 0.80, 1.36, 1.46])(np.clip(t, 0, 48))
    x = np.clip((t - 42.6) / 3.0, 0, 1); crouch = crouch + LIFT * x ** 3 * (10 - 15 * x + 6 * x * x)      # the arm goes up to see over the grass as it runs off
    gz = smooth(terrain.height(fx, fy), 0.12); breath = np.interp(t, [0, 12, 19, 26, 32, 40, 48], [0.2, 0.7, 1.4, 1.5, 0.9, 0.7, 0.7]); br = np.sin(2 * np.pi * np.cumsum(np.interp(breath, [0.2, 1.5], [0.28, 0.62])) / HZ)
    rel = body - np.column_stack([fx, fy, gz + crouch]); fwd = unit(smooth(rel, 0.5) * (1, 1, 0)); side = np.column_stack([fwd[:, 1], -fwd[:, 0], 0 * t]); reach = 0.42
    hand = np.column_stack([noise(n, 0.55, 3)[:, 0], noise(n, 0.6, 4)[:, 0], noise(n, 0.5, 5)[:, 0]]) * np.interp(vs, [0, 3], [0.0065, 0.017])[:, None]
    pos = np.column_stack([fx, fy, gz + crouch]) + fwd * (reach + surge)[:, None] + side * sway[:, None] + np.array([0, 0, 1.0]) * (bob + 0.005 * br * breath)[:, None] + hand
    # the friend leans over to see the stain from above, the robot's face still in the top of the picture
    cap = P("shin_R", (.006, .042, -.045)); over = Pchip([0, 31.0, 32.7, 34.9, 36.5, 48], [0, 0, 1, 1, 0, 0])(np.clip(t, 0, 48))[:, None]; e_ = np.array(KNEE_FROM); pos = pos + over * (smooth(cap, 0.6) + e_ / np.linalg.norm(e_) * 0.49 - smooth(pos, 0.6))
    # the friend leans in to see the eye, then back again as the ears come up
    lean = Pchip([0, 35.7, 37.2, 37.75, 39.0, 48], [0, 0, 1, 1, 0, 0])(np.clip(t, 0, 48))[:, None]; pos = pos + lean * LEAN * unit(smooth(eye - pos, 0.6))
    # what it looks at: always late
    w = lambda ts, vs_: Pchip(ts, vs_)(np.clip(t, ts[0], ts[-1]))[:, None]
    tgt = body.copy(); ahead = np.array([0, 1.0, -0.42]); tgt = tgt + ahead * w([0, 3.6, 7, 12, 19, 21, 48], [0.0, 0.0, 0.45, 0.9, 0.7, 0.0, 0.0]) + np.array([0, 0, 1.0]) * w([0, 3.6, 7, 12, 18.8, 20.5, 21.7, 25.0, 28, 31, 48], [-0.16, -0.16, 0.06, 0.25, 0.30, 2.05, 2.0, 0.12, 0.05, 0.0, 0.0])
    tgt = tgt + np.array([1.0, 0, 0]) * w([0, 3.6, 7, 48], [-0.20, -0.20, 0.0, 0.0])      # at the brow the robot stands right of the middle, the sun left of it
    a = w([30.0, 31.6, 34.6, 35.6], [0, 1, 1, 0]); tgt = tgt * (1 - a) + (0.70 * cap + 0.30 * head) * a
    a = w([34.7, 36.3, 39.9, 40.7], [0, 1, 1, 0.0]); tgt = tgt * (1 - a) + (0.80 * eye + 0.20 * head + np.array([0, 0, 1.0]) * w([34, 36, 37.9, 38.7, 48], [0.0, 0.0, 0.0, 0.075, 0.075])) * a
    late = w([0, 4, 9, 19, 23, 31, 39, 40, 43, 48], [0.22, 0.16, 0.17, 0.20, 0.30, 0.24, 0.24, 0.20, 0.24, 0.22])[:, 0]; lagd = np.empty_like(tgt); s1 = tgt[0].copy(); s2 = tgt[0].copy()   # critically damped follow, two stages: smooth start and stop
    for i in range(n): g = 1 - np.exp(-1 / (HZ * late[i] * 0.5)); s1 += (tgt[i] - s1) * g; s2 += (s1 - s2) * g; lagd[i] = s2
    lead = w([0, 5, 9, 19, 20.5, 48], [0, 0.4, 0.8, 0.8, 0.2, 0.2]); lagd = lagd + lead * smooth(np.gradient(body, axis=0) * HZ, 0.3) * late[:, None] * 0.9
    d = lagd - pos; yaw = np.unwrap(np.arctan2(d[:, 0], d[:, 1])); pit = np.arctan2(d[:, 2], np.hypot(d[:, 0], d[:, 1]))
    # the swing round to the hill: one arc of fixed shape, from the robot's face to straight up its path
    i0, i1 = np.searchsorted(t, 40.55), np.searchsorted(t, 43.15); x = np.clip((t - t[i0]) / (t[i1] - t[i0]), 0, 1); e = x ** 3 * (10 - 15 * x + 6 * x * x); up_yaw = np.pi * np.sign(1.0) + 0.0
    hill = np.column_stack([rest_x * 0 + HILL_X * np.ones(n) - pos[:, 0], -14 * np.ones(n)]); yh = np.arctan2(hill[:, 0], hill[:, 1]); yh = yh % (2 * np.pi); y0 = yaw.copy(); base = y0[i0 - 1]; yh = base + ((yh - base) % (2 * np.pi)); trk = yaw % (2 * np.pi); trk = base + ((trk - base) % (2 * np.pi))
    soft = np.clip((t - 43.0) / 2.5, 0, 1); soft = soft * soft * (3 - 2 * soft); goal = yh * (1 - 0.42 * soft) + (0.42 * soft) * np.where(t > 42.8, trk, yh); yaw = np.where(t < t[i0], yaw, y0[i0 - 1] * (1 - e) + goal * e + (np.where(t < t[i1], (y0 - y0[i0 - 1]) * (1 - x) ** 3, 0) * (np.abs(y0 - y0[i0 - 1]) < 1.0)))
    ph_ = np.radians(HILL) + 0.35 * (np.where(t > 42.8, pit, np.radians(HILL)) - np.radians(HILL)) * soft; pit = np.where(t < t[i0], pit, pit[i0 - 1] * (1 - e) + ph_ * e); yaw, pit = smooth(yaw, 0.05), smooth(pit, 0.05)
    act = np.interp(vs, [0, 1, 3, 6.5], [0.30, 0.55, 0.85, 1.25]); j = np.radians(np.column_stack([noise(n, 0.42, 8)[:, 0] * 0.62 + noise(n, 0.11, 9)[:, 0] * 0.16, noise(n, 0.40, 10)[:, 0] * 0.55 + noise(n, 0.10, 11)[:, 0] * 0.16, noise(n, 0.7, 12)[:, 0] * 0.9])) * act[:, None]
    yaw = yaw + j[:, 0] + np.radians(0.55) * amp / 0.045 * np.sin(q / 2 + 0.5); pit = pit + j[:, 1] + np.radians(0.75) * amp / 0.045 * np.sin(q + 1.9) + np.radians(0.12) * br * breath; roll = np.radians(-1.2) + j[:, 2] + np.radians(0.9) * amp / 0.045 * np.sin(q / 2 + 1.2)
    f = np.column_stack([np.sin(yaw) * np.cos(pit), np.cos(yaw) * np.cos(pit), np.sin(pit)]); r = unit(np.cross(f, (0, 0, 1.0))); u = np.cross(r, f); c, s = np.cos(roll)[:, None], np.sin(roll)[:, None]; R = np.stack([r * c + u * s, u * c - r * s, -f], -1)
    g = terrain.height(pos[:, 0], pos[:, 1]); pos[:, 2] = np.maximum(pos[:, 2], g + 0.16)
    mid = np.arange(FRAMES) * SUB + SUB // 2; pf = 0.5 * (pos[mid - 1] + pos[mid]); Rf = R[mid]; sub = np.stack([R[np.clip(mid + o, 0, n - 1)] for o in range(-3, 4)], 1)
    # the friend's own footprints
    st = []; b = np.floor(ph).astype(int)
    for i in np.where(np.diff(b) > 0)[0]:
        sd = 1 if b[i] % 2 else -1; h = np.arctan2(fwd[i, 0], fwd[i, 1]); st.append((max(0, t[i]) * FPS, fx[i] + sd * 0.09 * side[i, 0], fy[i] + sd * 0.09 * side[i, 1], h, 0.15, 0.055, fwd[i, 0], fwd[i, 1], np.interp(vs[i], [0, 1, 5], [0.5, 0.75, 1.0])))
    for x_, y_ in ((-1.24, -2.02), (-1.06, -1.98)): st.insert(0, (0, x_, y_, 0.0, 0.15, 0.055, 0, 1, 0.9))
    phase = ph[mid]
    dist = np.linalg.norm(tgt - pos, axis=1); hunt = Pchip([0, 23.9, 24.35, 24.75, 25.2, 25.7, 26.2, 48], [0, 0, 0.9, 0.35, 0.75, 0.12, 0, 0])(np.clip(t, 0, 48)); inv = smooth(1 / np.clip(dist, 0.25, 60), 0.16); inv = inv + (1 / 0.75 - inv) * hunt; focus = 1 / inv[mid]   # it hunts once, among the seeds
    return dict(pos=pf.astype("f4"), R=Rf.astype("f4"), Rsub=sub.astype("f4"), friend=np.column_stack([fx[mid], fy[mid], gz[mid], np.arctan2(fwd[mid, 0], fwd[mid, 1])]).astype("f4"), crouch=crouch[mid].astype("f4"), speed=vs[mid].astype("f4"), phase=phase.astype("f4"), breath=breath[mid].astype("f4"), focus=focus.astype("f4")), np.array(st, "f4"), body[mid], head[mid]

def project(c, X, W=2560, H=1440):
    d = np.einsum("fji,fj->fi", c["R"], X - c["pos"]); f = FOCAL / SENSOR * W; z = np.maximum(-d[:, 2], 1e-3); return np.column_stack([W / 2 + f * d[:, 0] / z, H / 2 - f * d[:, 1] / z, -d[:, 2]])

if __name__ == "__main__":
    OUT = os.environ.get("CAM_OUT", CACHE); c, st, body, head = build(*(sys.argv[1:2])); np.savez(OUT + "camera.tmp.npz", **c); os.replace(OUT + "camera.tmp.npz", OUT + "camera.npz"); np.save(OUT + "stamps_friend.npy", st)
    p = project(c, body); f = -c["R"][:, :, 2]; w = np.degrees(np.arccos(np.clip((f[1:] * f[:-1]).sum(1), -1, 1))) * FPS; yaw = np.degrees(np.unwrap(np.arctan2(f[:, 0], f[:, 1]))); acc = np.abs(np.diff(yaw, 2)) * FPS * FPS
    print("t   robot in picture (x, y)   distance   friend speed   turn deg/s   height over ground")
    for i in range(0, FRAMES, 30): print(f"{i/FPS:4.0f}  {p[i,0]:6.0f} {p[i,1]:6.0f}   {p[i,2]:5.2f}   {c['speed'][i]:5.2f}   {w[min(i, len(w)-1)]:6.1f}   {c['pos'][i,2]-terrain.height(c['pos'][i,0], c['pos'][i,1]):.2f}")
    out = (p[:, 0] < 0) | (p[:, 0] > 2560) | (p[:, 1] < 0) | (p[:, 1] > 1440) | (p[:, 2] < 0); print("robot's middle out of the picture:", [round(x / FPS, 1) for x in np.where(np.diff(out.astype(int)) != 0)[0]]); k = np.argsort(-acc)[:6]; print("sharpest turns at", [(round(x / FPS, 1), round(acc[x])) for x in k], "deg/s2; fastest", round(w.max()), "deg/s at", round(w.argmax() / FPS, 1))
