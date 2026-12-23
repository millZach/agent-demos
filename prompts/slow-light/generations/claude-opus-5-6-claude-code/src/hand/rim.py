"""How our hands rest on the two slabs at the pool:  python hand/rim.py   finds wrist places, tilts and finger bends on the real stones, writes hand/rim.json, prints what touches.
For a still:   v = values(v, at, heading)             the wrists of a pose exactly on the slabs
For the film:  v = reach(v, at, heading, te, amount)  the hands go out as far as the arms reach, land, and stay while the body sinks on
hand/api.py then closes the fingers on the stone in every single pose (hold.py). Plain numpy."""
import importlib.util as _u, json, math, pathlib, sys, time
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parent; A = lambda *v: np.array(v, float)
def _own(name):
    n = "hand_" + name
    if n not in sys.modules: q = _u.spec_from_file_location(n, HERE / f"{name}.py"); m = _u.module_from_spec(q); sys.modules[n] = m; q.loader.exec_module(m)
    return sys.modules[n]
S, FL, HO = _own("solver"), _own("flesh"), _own("hold")
RIM = np.array([3.10, 30.30, -6.0])                                                      # where shots/pool.py stands the body
# wrist (world, metres), where the fingers point, where the back of the hand faces, bends to start closing from (bend, bend, bend, lean)
def _route():
    """The walk builder's edges of the two slabs: x of the edge towards the middle, y of the front edge."""
    try: sys.path[:0] = [str(ROOT / q) for q in ("src", "walk", "land")]; import route; return route.EDGES
    except Exception: return dict(left=dict(inner=2.865, front=30.56), right=dict(inner=3.525, front=30.58))
_e = _route(); _r, _l = _e["right"], _e["left"]
# On the two river stones (python hand/_frame.py R|L searches): every digit lies on the stone, both long fingers stand in the picture until 23.8 s, and at 24.0 s nothing of either hand is left in it, seen directly or in the water
WISH = dict(R=dict(hand=(_r["inner"] + .200, _r["front"] - .290, -6.355), point=(-.2419, .9703, -.02), back=(.02, .0, 1.), elbow=(1., -.75, .35), start=dict(f1=(-10, 6, 6, 3), f2=(-10, 6, 6, 3), t1=(-14, 5, 4, 22), t2=(-14, 5, 4, 4))),
            L=dict(hand=(_l["inner"] - .200, _l["front"] - .290, -6.355), point=(.3420, .9397, -.02), back=(-.04, .0, 1.), elbow=(-1., -.65, .35), start=dict(f1=(-10, 6, 6, 3), f2=(-10, 6, 6, 3), t1=(-14, 5, 4, 32), t2=(-14, 5, 4, 4))))
def table():
    """How both hands lie on the stones that are in this folder."""
    return HO.which()[1] if (HERE / "rim.json").exists() else {k: dict(v) for k, v in WISH.items()}
def values(v, at=RIM, heading=0.0, sides="RL", amount=1.0, table_=None):
    """Pose values v (alien/pose.py) with the wrists on the stones. at, heading: where the body's root stands in the world (metres, degrees)."""
    T = table_ or table(); v = dict(v); h = math.radians(heading); c, s = math.cos(h), math.sin(h); turn = lambda w: A(w[0] * c - w[1] * s, w[0] * s + w[1] * c, w[2])
    for n in sides:
        q = T[n]; new = {f"hand_{n}": turn(A(*q["hand"]) - A(*at)) * 100, f"point_{n}": turn(q["point"]), f"back_{n}": turn(q["back"]), f"elbow_{n}": A(*q["elbow"])}
        for k, x in new.items(): v[k] = tuple(float(e) for e in (x if amount >= 1 else A(*v[k]) * (1 - amount) + x * amount))
    return {k: x for k, x in v.items() if k[:-2] not in ("from", "joints", "wrist")}                # only words alien/pose.py knows
REACH = dict(R=101.0, L=97.0)                                                             # cm from the shoulder to the wrist while the arm is held out: the elbow is never straighter than about 120 degrees (the arm is 117 long)
AIR = dict(R=dict(point=(-.20, .42, -.88), back=(.12, .90, .40)), L=dict(point=(.12, .30, -.95), back=(-.10, .94, .30)))      # limp from the wrist while they come down, they turn flat just before they land
FEEL = dict(R=dict(point=(-.27, .90, -.34), back=(.07, .36, .93), open=dict(f1=(-.02, .09, .10), f2=(.09, .15, .12), t1=(-.14, .10, .08), t2=(-.20, .10, .10))),                # then they open, palm to the ground, finger tips a little lower: they feel for the stone
            L=dict(point=(.36, .83, -.42), back=(-.10, .46, .88), open=dict(f1=(.13, .20, .15), f2=(.03, .12, .10), t1=(-.08, .14, .10), t2=(-.10, .18, .14))))
POLE = dict(R=((.60, -.78, .12), (.92, .36, .82)), L=((-.48, -.86, .10), (-.95, .14, .60)))    # where the elbows go: first back along the body, then out, up and forward beside the head as the weight comes on
HOLDING = dict(R=dict(f1=(-.42, .26, .20), f2=(-.30, .32, .25), t1=(-.55, .36, .22), t2=(-.50, .34, .22)), L=dict(f1=(-.32, .32, .25), f2=(-.44, .24, .20), t1=(-.50, .34, .22), t2=(-.55, .38, .22)))
def _smin(a, b, k): h = max(k - abs(a - b), 0.0) / k; return min(a, b) - h * h * k * .25
def reach(v, at, heading=0.0, te=0.0, amount=1.0, sides="RL", heavy=1.0, feel=1.0, lift=0.0, longer=0.0):
    """Pose values with both hands held out towards the stones; they land when the shoulders have come near enough, and then do not move any more. amount: 0 the arms of the pose, 1 all of this. heavy: how much weight is on the arms, 0 to 1. feel: 0 the hand hangs from the wrist, 1 it is open and flat over the ground. lift: cm it still keeps over its place. longer: cm the arm may reach further."""
    if amount <= 0: return dict(v)
    T = table(); v = dict(v); h = math.radians(heading); c, s = math.cos(h), math.sin(h); turn = lambda w: A(w[0] * c - w[1] * s, w[0] * s + w[1] * c, w[2]); M = S.pose(**v); mix = lambda x, y, k: np.asarray(x, float) * (1 - k) + np.asarray(y, float) * k
    for n in sides:
        q = T[n]; F = A(1 if n == "R" else -1, 1, 1); Sh = S.app(M[f"clav_{n}"], S.SHOULDER * F); d = turn(A(*q["hand"]) - A(*at)) * 100 - Sh; D = float(np.linalg.norm(d)); r = _smin(REACH[n] + longer, D, 9.0); far = D - r; on = 1 - HO.smooth(0, 30, far)
        W = Sh + d / D * r + A(0, 0, 5.0) * HO.smooth(0, 26, far) + A(0, 0, lift); on *= 1 - .55 * HO.smooth(0, 9, lift); air = {k: S.unit(mix(AIR[n][k], FEEL[n][k], feel)) for k in ("point", "back")}; W = W - A(0, 0, .10) * on * (1 + math.sin(te * 1.9 + (0 if n == "R" else 2.1)))                  # the weight goes from one hand to the other
        new = dict(hand=W, point=S.unit(mix(air["point"], turn(q["point"]), on)), back=S.unit(mix(air["back"], turn(q["back"]), on)), elbow=S.unit(mix(*POLE[n], heavy)), spread=float(mix(.12 if n == "R" else .06, .62 if n == "R" else .5, max(feel, on))))
        for k, x in new.items(): y = mix(v[f"{k}_{n}"], x, amount); v[f"{k}_{n}"] = float(y) if np.ndim(y) == 0 else tuple(float(e) for e in y)
        own = v.get(f"fingers_{n}") or {}; v[f"fingers_{n}"] = {f: tuple(float(e) for e in mix(mix(np.resize(np.atleast_1d(own.get(f, v[f"curl_{n}"])), 3), FEEL[n]["open"][f], amount * feel), HOLDING[n][f], amount * on)) for f in S.JOINTS}
    return {k: x for k, x in v.items() if k[:-2] not in ("from", "joints", "wrist")}
def flesh(side):
    z = np.load(ROOT / "assets" / f"hand_{side}.npz"); moves = {k[2:]: (z[k], z["a_" + k[2:]].astype("f4")) for k in z.files if k[:2] == "i_"}; f = FL.Flesh(side, z["skin/v"].astype(float), z["skin/n"].astype(float), z["skin/twist"], z["skin/wrist"], z["skin/who"], z["skin/joint"].astype("f4"), moves, [str(d) for d in z["digits"]]); return f, HO.Touch(f, z["skin/who"], z["skin/joint"].astype("f4")), z
def leaning(h=.55):
    k = float(np.clip((.45 - h) / .316, -1.2, 1)); v = S.mix("lean_pool", "drink", max(k, 0)); v["eye_at"] = (0., 36. + 1. * max(k, 0), 100 * (h - .5)); return v
def wish(side, x, y, turn, bend=6):
    """A place to try: wrist x, y (metres), fingers turned by so many degrees (+ to the right), how bent the long fingers start."""
    return dict(WISH[side], hand=(x, y, -6.355), point=(math.sin(math.radians(turn)), math.cos(math.radians(turn)), -.02), start=dict(f1=(-10, bend, bend, 3), f2=(-10, bend, bend, 3), t1=(-14, 5, 4, 3), t2=(-14, 5, 4, 4)))
def fit(side, what=None):
    """Lays one hand down: the wrist sinks until the palm lies, then every digit closes on the stone."""
    t = time.time(); W = np.eye(4); W[:3, 3] = RIM; f, touch, z = flesh(side); st = HO.Stone(side, HO.name_of(HO.boxes())); q = json.loads(json.dumps(what or WISH[side]))
    def arm(): I = {}; S.pose(I, **values(leaning(), sides=side, table_={side: q})); return I[side]
    for _ in range(3): w, pt, bk, how, left = HO.lay(touch, arm(), st, W); q["hand"] = [float(x) for x in w * .01 + RIM]; q["point"], q["back"] = [float(x) for x in pt], [float(x) for x in bk]
    I = arm(); got = HO.close(touch, I, st, W, side, q["start"]); q["start"] = {d: [round(float(x), 2) for x in a] for d, a in got["angles"].items()}
    Rh, wr = HO.frame(I); el = I["E"]; P = f.points(got) @ W[:3, :3].T.astype("f4") + (W[:3, 3] * 100).astype("f4"); d = st.at(P); who, jo = z["skin/who"], z["skin/joint"]; low = {k: round(float(P[who == i][:, 2].min() * .01), 3) for i, k in enumerate(f.digits)}
    say = [f"{side} last step: sink {how[0]:.2f} cm, nose {how[1]:.1f}, roll {how[2]:.1f} degrees; heel and pads still {np.round(left, 2)} cm from carrying; the back of the hand faces {np.round(q['back'], 2)}", f"{side} wrist {np.round(q['hand'], 3)} reached {np.round(wr * .01 + RIM, 3)} elbow {np.round(el * .01 + RIM, 2)} wrist bend {math.degrees(math.acos(np.clip(S.unit(wr - el) @ (Rh @ (S.Z_H * (A(1, 1, 1) if side == 'R' else A(-1, 1, 1)))), -1, 1))):.0f} twist {I['t']:.0f}", f"   bends {q['start']}", f"   deepest {d.min():.2f} cm; points in the stone {int((d < 0).sum())}; lowest point of each digit {low}" + ("" if min(low.values()) > -6.49 else "   <-- IN THE WATER"),
           "   tips " + str({k: np.round(P[(who == i) & (jo[:, 2] > .99)].mean(0) * .01, 3).tolist() for i, k in enumerate(f.digits)}) + f"  {time.time() - t:.0f} s"]
    return side, q, "\n".join(say)
if __name__ == "__main__":
    import multiprocessing as mp
    with mp.get_context("spawn").Pool(2) as p: got = p.map(fit, "RL")
    f = HERE / "rim.json"; lays = json.loads(f.read_text()) if f.exists() else {}; box = HO.boxes(); k = HO.name_of(box); lays[k] = dict(made=time.strftime("%Y-%m-%d %H:%M:%S"), box=box, **{s: q for s, q, _ in got}); lays = dict(sorted(lays.items(), key=lambda q: q[1]["made"])[-4:]); f.write_text(json.dumps(lays, indent=1)); print("\n".join(x for _, _, x in got) + f"\nlay {k}, of {len(lays)} known")
