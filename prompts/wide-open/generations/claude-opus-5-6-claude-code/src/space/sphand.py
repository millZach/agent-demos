"""Our right hand in the river of stars: loose fingers that trail, and one after the other dip in on every half beat of the music (34.744 s, then every .292 s). Each leaves a small bright wake.
  pose(t), tip(t, finger) -> (river metre, across, height over the water), touches() -> [(t, finger)], wakes(c, rail) -> mesh, reach(h, api, f0, f1, light)"""
import functools, math, os, sys
sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "hands"))
import numpy as np
import skel
import sppath as P
from clock import BEAT, smooth

H = skel.Hand(); ORDER = (2, 3, 4, 5); FIRST = 23
LOOSE = {2: (12, 8, 11.5), 3: (15, 10, 1.5), 4: (18, 12, -8.5), 5: (20, 13, -19.0)}      # bend of the middle and last joint, and how far it is spread


def touches():
    out = []; k = 0
    while P.M_(FIRST + k) < 36.10: out.append((P.M_(FIRST + k), ORDER[k % 4])); k += 1
    return out


_T = touches()


def wrist(t):
    M = P.hand_matrix(t).copy(); M[:3, 3] = M[:3, 3] - M[:3, 1] * .075; return M


def _aim(t, i):
    """How high over the water this fingertip is meant to be."""
    d = sum(math.exp(-((t - T) / (.10 if t < T else .15)) ** 2) for T, j in _T if j == i); return .0045 + .003 * math.sin(t * 2.3 + i * 1.4) - .0175 * min(1, d)


@functools.lru_cache(4000)
def _solve(t):
    h = P.hand_pose(t); M = P.hand_matrix(t); F = P.frame_on_river(P.along(t) + h["ahead"], float(P._x(t)) + h["lat"], 0.0); W = np.linalg.inv(F) @ wrist(t); p = {"mc1": (-4, 5, 0), "pp1": (6 + 2 * math.sin(t * 2.1), 0, 0), "dp1": (9 + 3 * math.sin(t * 2.1 - .6), 0, 0)}; tips = {}
    for i, (mp, dp, sp) in LOOSE.items():
        want = _aim(t, i); lo, hi = -22.0, 40.0; play = 4.5 * math.sin(t * 3.1 - i * .9)

        def at(x):
            c = max(0, x - 4) * .22; q = {f"mc{i}": (0, 0, 0), f"pp{i}": (x, sp + 1.2 * math.sin(t * 1.7 + i * 2), 0), f"mp{i}": (mp + play + c, 0, 0), f"dp{i}": (dp + .6 * play + c * .6, 0, 0)}; m = W
            for b in ("mc", "pp", "mp", "dp"): m = m @ H.mount[f"{b}{i}"] @ skel.mat(skel.joint(*q[f"{b}{i}"]), (0, 0, 0))
            return q, (m @ np.array([0, H.length[f"dp{i}"], 0, 1]))[:3]
        for _ in range(16):
            x = (lo + hi) / 2; q, e = at(x)
            if e[2] > want: lo = x
            else: hi = x
        p.update(q); tips[i] = (P.along(t) + h["ahead"] + e[1], float(P._x(t)) + h["lat"] + e[0], e[2])
    return p, tips


def pose(t): return _solve(round(t, 4))[0]
def tip(t, i): return _solve(round(t, 4))[1][i]


def reach(h, api, f0, f1, light, shoulder):
    def fun(t): m = wrist(t); return dict(hand=m, pose=pose(t), shoulder=np.array(shoulder(t)), pole=m[:3, 0] * .55 - m[:3, 2] * .80)
    api.key_hand(h, "R", fun, f0, f1); api.veins(h, f0, f1, light)


def wakes(c, rail):
    """One ribbon on the water for each finger, along the way its tip takes through the stream. It is drawn where the finger has been: a fine thread of light behind the tip, a V of thin lines that opens from it, small ripples inside the V, a soft glow, and a few sparks. All of it spreads and fades."""
    import spkit as kit, spsky as S
    V, F, A = [], [], {k: [] for k in ("q", "lat", "hgt", "tt", "vv", "k")}; o = 0; T = np.arange(34.50, 36.30, 1 / 90); U = 25; u = np.linspace(-1, 1, U); wide = .17
    for i in LOOSE:
        e = np.array([tip(t, i) for t in T]); q = e[:, 0] - np.array([S.flow(t) for t in T]); y = e[:, 1]; box = np.ones(13) / 13; soft = lambda a: np.convolve(np.pad(a, 6, mode="edge"), box, "valid"); dq, dy = np.gradient(soft(q)), np.gradient(soft(y)); n = np.hypot(dq, dy) + 1e-9
        k = np.clip((.0125 - e[:, 2]) / .012, .12, 1) * np.array([smooth(34.60, 34.80, t) * (1 - smooth(36.08, 36.26, t)) for t in T]); w = wide
        A["q"].append((q[:, None] - dy[:, None] / n[:, None] * u * w).ravel()); A["lat"].append((y[:, None] + dq[:, None] / n[:, None] * u * w).ravel()); A["hgt"].append(np.full(len(T) * U, .0035 + i * .0004)); A["tt"].append(np.repeat(T, U)); A["vv"].append(np.tile(u * w, len(T))); A["k"].append(np.repeat(k, U)); F.append(kit.grid(len(T), U) + o); o += len(T) * U
    A = {k: np.concatenate(v) for k, v in A.items()}

    def fn(n):
        t = S.clock(n)[0]; age = n.sub(t, n.attr("tt")); on = n.ramp(age, 0, .010); x = n.math("ABSOLUTE", n.attr("vv")); q, l = n.attr("q"), n.attr("lat"); fade = lambda k: n.math("EXPONENT", n.mul(age, -k)); bell = lambda a, w: (lambda d: n.math("EXPONENT", n.mul(d, d, -1.0)))(n.div(a, w))
        slow = n.sub(n.noise(n.join(n.mul(q, 11.0), n.mul(l, 11.0), n.mul(t, .8)), 1.0, 2, .5), .5); gap = n.noise(n.join(n.mul(q, 46.0), n.mul(l, 46.0), n.mul(t, 2.2)), 1.0, 4, .62); wob = n.mul(slow, n.ramp(age, .05, .7), .055)
        arm = n.add(.004, n.mul(.150, n.inv(fade(1.75)))); y = n.sub(x, n.add(arm, wob)); line = n.mul(bell(y, n.mul(n.add(.0016, n.mul(age, .0085)), n.ramp(gap, .30, .70, .45, 1.5))), fade(2.7), n.ramp(gap, .34, .64, .10, 1.0))
        inside = n.mul(n.inv(n.ramp(y, -.004, .002)), n.math("EXPONENT", n.mul(y, 26.0))); crest = n.math("POWER", n.add(.5, n.mul(.5, n.math("COSINE", n.mul(y, 420.0)))), 5.0); small = n.mul(crest, inside, fade(2.0), n.ramp(gap, .42, .70))
        core = n.mul(bell(n.add(n.attr("vv"), n.mul(wob, .35)), n.mul(n.add(.0022, n.mul(age, .0110)), n.ramp(gap, .30, .70, .5, 1.5))), fade(3.4), n.ramp(gap, .30, .60, .20, 1.0)); glow = n.mul(bell(x, n.add(.012, n.mul(arm, .85))), fade(3.2))
        vo = n.t.nodes.new("ShaderNodeTexVoronoi"); n.set(vo.inputs["Vector"], n.join(n.mul(q, 150.0), n.mul(l, 150.0), 0.0)); vo.inputs["Scale"].default_value = 1.0; r1 = n.xyz(vo.outputs["Color"])[0]; spark = n.mul(n.inv(n.ramp(vo.outputs["Distance"], .04, .16)), n.ramp(r1, .90, 1.0), n.inv(n.ramp(y, -.01, .004)), fade(1.8))
        col = n.mix(n.ramp(age, .02, .34), (1.0, .47, .13), (1.0, .26, .42)); col = n.mix(n.ramp(age, .30, .95), col, (.22, .72, 1.0))
        s = n.mul(functools.reduce(n.add, (n.mul(line, 1.35), n.mul(small, .5), n.mul(core, 2.1), n.mul(glow, .15), n.mul(spark, 10.0))), n.attr("k"), on, n.inv(n.ramp(x, wide * .82, wide * .98))); return n.shadd(n.clear(), n.emit(col, s))
    m = kit.material("space wakes", fn, shadow=False); ob = kit.mesh("space wakes", np.zeros((o, 3)), np.concatenate(F), m, c=c, **A)

    def build(n, gi):
        sm = n.t.nodes.new("GeometryNodeSetMaterial"); n.set(sm.inputs[0], S.ride(n, gi.outputs[0], rail)); sm.inputs["Material"].default_value = m
        v = n.t.nodes.new("ShaderNodeValue"); v.name = "here"; sw = n.t.nodes.new("GeometryNodeSwitch"); sw.input_type = "GEOMETRY"; n.t.links.new(v.outputs[0], sw.inputs["Switch"]); n.set(sw.inputs["True"], sm.outputs[0]); return sw.outputs[0]          # they ride on the river, not on the gate of the flight (scene.py): so it switches them off here
    kit.geo(ob, "wakes", build); return ob
