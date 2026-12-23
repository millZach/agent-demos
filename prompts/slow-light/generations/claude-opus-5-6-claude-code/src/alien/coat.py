"""The listener's coat: real hairs. Every hair is three points and hangs on the skin weights of its root, so it follows the rig like the skin does. Built in the resting pose, in centimetres."""
from kit import *
from body import EYES, SHOULDER, D1, UPPER, Y_H
def grow(V, Q, table, dens, flow, length, radius, lean=36, seed=0, tone=None, dust=None, keep=None, curl=.35, messy=.16, clump=(2.6, .22), tuft=None, split=.0):
    """Hairs on the skin V, Q. dens = hairs per square cm at each point, flow(P, N) = the way they lie, length, radius (cm), lean (degrees off the skin): numbers or one per point. clump = how many tufts per cm and how hard tips lean together."""
    rng = np.random.default_rng(seed); T = tris(Q); a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]; ar = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2; k = rng.poisson(ar * np.asarray(dens, float)[T].mean(1)); f = np.repeat(np.arange(len(T)), k); u, v = rng.random((2, len(f))); s = u + v > 1; u, v = np.where(s, 1 - u, u), np.where(s, 1 - v, v); w = np.stack([1 - u - v, u, v], 1); I = T[f]; mix = lambda q: (q[I] * (w if q.ndim == 1 else w[..., None])).sum(1); P = mix(V); N = unit(mix(normals(V, Q)))
    if keep is not None: m = keep(P); P, N, I, w = P[m], N[m], I[m], w[m]
    n = len(P); mix = lambda q: np.full(n, float(q)) if np.ndim(q) == 0 else (q[I] * (w if q.ndim == 1 else w[..., None])).sum(1); F = flow(P, N); F = F + messy * np.stack([noise(P, .9, 41 + i) for i in range(3)], 1) + messy * .6 * np.stack([noise(P, 4.1, 51 + i) for i in range(3)], 1) + rng.normal(0, .09, (n, 3)); F = unit(F - (F * N).sum(1, keepdims=True) * N); an = np.radians(np.clip(mix(lean) + rng.normal(0, 8, n), 10, 80))[:, None]
    L = mix(length) * rng.uniform(.68, 1.18, n) * (1 + .16 * noise(P, 1.4, 61)); r = mix(radius) * rng.uniform(.8, 1.2, n); d = F * np.cos(an) + N * np.sin(an); d2 = unit(d + curl * F - .10 * N); T_ = np.stack([noise(P, clump[0], 71 + i) for i in range(3)], 1); T_ = T_ * clump[1]
    if tuft is not None: k = mix(tuft)[:, None]; T_ = lerp(T_, .62 * np.stack([noise(P, .72, 81 + i) for i in range(3)], 1) + .25 * T_ / clump[1], k)          # long hair falls in tufts
    T_ = T_ - (T_ * N).sum(1, keepdims=True) * N; C = np.stack([P - N * .02, P + (d + T_ * .4) * L[:, None] * .52, P + d * L[:, None] * .52 + (d2 + T_ * 1.6) * L[:, None] * .48], 1)
    top = I[np.arange(n), w.argmax(1)]; B, W = table; rad = np.stack([r, r * .82, r * .20], 1); tn = np.zeros(n) if tone is None else mix(tone); tn = np.clip(.2 + .8 * smooth(.22, .78, tn + rng.normal(0, .17, n) * (tn > .02)) * (tn > -.5) if split else tn + rng.normal(0, .05, n), 0, 1); du = np.zeros(n) if dust is None else np.clip(mix(dust) * rng.uniform(.5, 1.3, n), 0, 1)
    b, w = B[top], W[top]; o = np.argsort(-w, 1)[:, :2]; b, w = np.take_along_axis(b, o, 1), np.take_along_axis(w, o, 1); w = np.where(w < .04, 0, w); w /= w.sum(1, keepdims=True)          # two bones are plenty for a hair
    return C.reshape(-1, 3).astype(np.float32), np.repeat(b, 3, 0), np.repeat(w, 3, 0), dict(radius=rad.ravel() * .01, look=np.repeat(np.round(tn * 15) + np.clip(du, 0, .98), 3), normal=N)          # look: shade in 15 steps (0 black-brown, 3 charcoal, 15 bone) + dust, in one number; skin.py takes it apart
def views():
    """From where the pool looks at us, from the first moment our image shows until the end: for each moment the turned bones and the eye's place in the mirror, both in the body's own space, cm."""
    import math, sys; sys.path[:0] = [q for q in (str(ROOT / "take"), str(ROOT / "src"), str(ROOT)) if q not in sys.path]; import path, plan, pose, acting, skeleton as sk; out = []
    for t in (20.2, 20.7, 21.2, 21.7, 22.2, 22.7, 23.2, 23.6, 24.0, 24.4, 24.9):
        for late in (.05, .6): B = path.body(t - late); M = pose.pose(**{k: x for k, x in {**B["values"], **acting.face(t - late)}.items() if k in pose.STAND}); h = math.radians(B["heading"]); Rz = np.array([[math.cos(h), math.sin(h), 0], [-math.sin(h), math.cos(h), 0], [0, 0, 1]]); E = np.asarray(path.eye(t)[0], float) * 100; E[2] = 200 * plan.WATER - E[2]; out.append((np.stack([np.asarray(M[k], float) for k in sk.NAMES]), (E - np.asarray(B["at"], float) * 100) @ Rz))
    return out
def thin(c, say=""):
    """Leaves out the hairs that never show in the pool: those that grow on the side turned away from it at every moment. Long hairs stay further round, because they stand out over the outline. The others stay as they are, one by one."""
    P, b, w, d = c; d = dict(d); N = d.pop("normal"); P3 = P.reshape(-1, 3, 3).astype(float); R = P3[:, 0]; L = np.linalg.norm(P3[:, 2] - R, axis=1); b0 = b[::3][np.arange(len(R)), w[::3].argmax(1)]; best = np.full(len(R), -1.)
    for K, E in views(): G = K[b0]; x = np.einsum("nij,nj->ni", G[:, :3, :3], R) + G[:, :3, 3]; n = np.einsum("nij,nj->ni", G[:, :3, :3], N); best = np.maximum(best, (unit(n) * unit(E - x)).sum(1))
    m = best > -(.20 + .17 * np.minimum(L, 3.)); k = np.repeat(m, 3)
    if say: print(f"{say}: {len(m):,} hairs, {m.sum():,} of them can show in the pool", flush=True)
    return P[k], b[k], w[k], {a: q[k] for a, q in d.items()}
def flow_head(P, N):
    """Away from the muzzle over the face, round the eyes, back over the skull, then down the neck."""
    q = P - EYES; f = unit(q - A(0, 13.5, -16)) + A(0, -.35, .05); back = smooth(-3, -11, q[:, 1])[:, None]; low = (smooth(-7, -14, q[:, 2]) * smooth(4, -3, q[:, 1]))[:, None]
    for sd in (1, -1): c = q - A(7.4 * sd, -1.9, .2); r = np.linalg.norm(c, axis=1); f = f + (1.3 * np.exp(-((r - 3.2) / 1.7) ** 2))[:, None] * unit(c * A(1, .2, 1))          # combed outwards from the lids
    return lerp(lerp(f, np.broadcast_to(A(0, -.5, -1.), f.shape), back), np.broadcast_to(A(0, -.25, -1.), f.shape), low)
def flow_body(P, N):
    sd = np.sign(P[:, :1]); arm = smooth(17, 25, np.abs(P[:, 0]))[:, None]; f = np.concatenate([sd * .30 * smooth(3, 14, np.abs(P[:, :1])), np.full((len(P), 1), -.12), np.full((len(P), 1), -1.)], 1); return lerp(f, D1 * np.concatenate([sd, np.ones((len(P), 2))], 1), arm)
def fur_head(V, Q, table, m, more, neck):
    """Velvet on brow, cheeks and skull: short on the face, sparse where it is worn, gone on scars, parted along the creases. V standing."""
    coat = m["skin"][:, 0]; dust, scar, worn = m["life"].T; g = more["lid"]; tip = more["tip"]; y = V[:, 1]; short = np.clip(np.minimum(lerp(.35, 1, smooth(.4, 2.6, g)), lerp(.40, 1, smooth(5, 11, tip))), 0, 1); d = 430 * coat ** 1.3 * lerp(1.25, .62, smooth(0, -11, y)) * (1 - .97 * scar) * (1 - .45 * worn) * (1 - .55 * more["crease"]); d = np.where((more["ear"] < 9) & (y < -7.5), d * .4, d); d = d * smooth(.05, .35, more["rag"])
    ax, z = np.abs(V[:, 0]), V[:, 2]; crown = smooth(6.5, 10.5, z); ragged = 1 + .45 * noise(V * A(.5, 1, 1), .9, 61) + .25 * noise(V, 2.3, 62); comb = np.exp(-(ax / (1.15 * np.clip(ragged, .4, 2))) ** 2) * smooth(8.6, 12.5, z) + np.exp(-(ax / 1.5) ** 2) * smooth(-9, -13, y) * smooth(-4, 4, z) * .8; comb = np.clip(comb * (more["ear"] > 8), 0, 1); d = d * lerp(1, 1.45, crown * (1 - comb))
    c = grow(V, Q, table, d, flow_head, .31 * short * lerp(1, 1.35, crown) + 1.15 * comb * np.clip(ragged, .5, 1.6), .0050 * lerp(.75, 1, short) * lerp(1, 1.25, comb), 36 - 8 * worn, 1, m["mark"][:, 0] - 2 * np.maximum(more["deep"], .8 * comb), dust, keep=lambda P: neck(P) > .05, split=1, clump=(3.2, .30)); return c
def arm_place(V):
    """Where a point sits on the upper arm: share of its length from shoulder to elbow, angle round it (0 = outer side, 90 = back edge with the point of the elbow, -90 = front, where the elbow bends to, 180 = inner side)."""
    R = V * A(1, 1, 1); R[:, 0] = np.abs(R[:, 0]); q = R - SHOULDER; s = q @ D1 / UPPER; return s, np.degrees(np.arctan2(q @ np.cross(D1, Y_H), q @ Y_H))
def round_arm(ang, c, w):
    """1 at the angle c round the arm, falling off over w degrees."""
    return np.exp(-((((ang - c) + 180) % 360 - 180) / w) ** 2)
def fur_body(V, Q, table, m, more, inside_head):
    """All the pool can show. Short and close on trunk and arms, so that bone and muscle show through it; a ragged mantle over the collar and the shoulders, longer down the nape, tufts at the elbow, and a fringe along the inner side of the upper arms: at the pool the sun behind us finds them at 158 degrees and the outline against the sky lies at 190 and 10 (alien/_sides.py works it out)."""
    x, y, z = np.abs(V[:, 0]), V[:, 1], V[:, 2]; N = normals(V, Q); long = more["long"]; out = smooth(20, 27, x) * (z > 150); s, ang = arm_place(V); rag = np.clip(1 + .55 * noise(V, .32, 63) + .40 * noise(V, .9, 64), .25, 1.9)
    fringe = np.maximum(round_arm(ang, 170, 50), .42 * round_arm(ang, 10, 40)) * out * smooth(1.12, .98, s); tuft = np.exp(-((s - .97) / .09) ** 2) * round_arm(ang, 95, 48) * out; nape = smooth(.25, -.55, N[:, 1]) * smooth(214, 226, z) * smooth(276, 262, z) * (x < 13)
    see = np.maximum(np.maximum(smooth(-.55, -.15, N[:, 1] + .4 * (z > 205)) * smooth(58, 84, z), nape), out); d = m["skin"][:, 0] * see * np.interp(z, [80, 150, 185, 215, 232, 250], [13, 18, 27, 40, 78, 118]) * lerp(1, .8, np.maximum(long, nape)); d = lerp(d, m["skin"][:, 0] * (52 - 16 * np.maximum(fringe, tuft)), out); d = np.where(x > 63, 0, d)
    L = np.interp(z, [80, 150, 180, 210, 240, 265], [.95, .85, .70, .66, .46, .34]) + (2.0 * long + 1.5 * nape * (1 - long)) * rag * (1 - out); L = lerp(L, np.interp(s, [0, .4, 1.], [.95, .72, .62]) + (2.5 * fringe + 1.7 * tuft) * rag + 1.4 * long * rag, out); w = np.maximum.reduce([long, nape, fringe, tuft]); return grow(V, Q, table, d, flow_body, L, np.interp(z, [80, 180, 215, 245], [.0165, .0138, .0122, .0082]) * lerp(1, .85, out), 30 + 8 * w, 2, more["tone"], np.clip(m["life"][:, 0] * (.7 + .5 * long), 0, 1), keep=lambda P: inside_head(P) > .05, curl=.55, clump=(1.7, .30), tuft=np.clip(.18 + .95 * w, 0, 1) * smooth(262, 246, z))
def fuzz_ear(V, Q, table, uv, side):
    """Fine down on both faces of the ear, longer and denser at its edge, where the sun behind catches it."""
    u, q, fr, r = uv.T; edge = smooth(.955, .995, q); d = np.where(fr > .5, 9., 30.) * smooth(7, 13, r) + 240 * edge * (1 + .5 * np.sin(u * 9 + side)); hub = A(11.8 * side, -5.2, -1.0) + EYES
    def flow(P, N): f = unit((P - hub) * A(1, 0, 1)); return f + A(0, -.1, 0)
    return grow(V, Q, table, d, flow, lerp(.26, .48, edge), .0034, 34, 5 + side, .64 + .20 * edge, curl=.5, messy=.3)
