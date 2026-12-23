"""The room: 0 to 29.8 s and 58.6 to 72.33 s. Loads only the pieces that are on screen in the stretch being rendered and lets them play.
Pieces that do not exist yet are left out with a line "MISSING name" (with --q final they stop the run instead)."""
import math, os, sys, time, traceback
import bpy
import clock, eyes, look, parts

A, B = (-1, 30.2), (58.1, 73)          # before and after the journey


# A picture must not depend on which other frames are in the same Blender run: the final is made of hundreds of short runs. So every run loads what its whole BLOCK (own frames, first to next first - 1) needs, never less.
# Between two blocks heavy things come or go, where nobody sees it. tools/batch.py ends a run at every one of these borders.
BLOCKS = (0, 90, 336, 819, 994, 1276, 1320, 1860, 3474, 3816, 4010, 4400)


def block():
    """(first, last) own frame of the block, or blocks, that this run lies in. BLOCK=4010,4399 in the environment: another one, to see whether a border can be seen."""
    if os.environ.get("BLOCK"):
        return tuple(int(x) for x in os.environ["BLOCK"].split(","))
    a, b = look.RANGE; return max([c for c in BLOCKS if c <= a], default=a), min([c for c in BLOCKS if c > b], default=b + 1) - 1


def on(*spans):
    """Is any of these stretches (seconds) in this block?"""
    t0, t1 = look.RANGE[0] / 60 - .05, look.RANGE[1] / 60 + .05; return any(a <= t1 and b >= t0 for a, b in spans)


def wanted():
    """folder -> what to ask its load() for. The times are when the thing can be seen, or lights what is seen."""
    w = {}
    m = [n for n, s in (("roof", [A, B]), ("frame", [A, B]), ("mats", [(-1, 21.9), B]), ("things", [(1.15, 21.9), B]), ("growth", [(1.15, 21.9), B])) if on(*s)]
    w["maloca"] = dict(parts=tuple(m))
    if on((1.35, 21.9), B):
        w["river"] = {}
    if on((-1, 21.6), B):
        w["hands"] = dict(parts=("room",))
    if on((3.2, 5.5), B):          # to the very end: when he is out of our view, his shadow still lies on the mat
        w["face"] = dict(who="stranger")
    if on((1.45, 21.6), B):          # to the very end, like the healer
        behind = 3816 <= look.RANGE[0]          # from 63.6 s on seats 6 to 9 are behind us and their shadows fall away from us (python lead/seen.py)
        w["people"] = dict(seats=(2, 3, 4, 5) if behind else (2, 3, 4, 5, 6, 7, 8, 9))
    if on((5.4, 10.3), (13.7, 16.5), (23.3, 24.7), (58.1, 70.3)):          # when it is in the picture (butterfly/frames.py)
        w["butterfly"] = dict(lod=0)
    if on(A, B):
        w["air"] = {}
    if on((13.8, 30.2), B):          # to the very end: a leaf still lies on the mat at the upper right
        w["bloom"] = {}
    return w


def call(S, name, fn, *a, **k):
    t, m = time.time(), look.memory()
    try:
        r = fn(*a, **k)
    except Exception:
        if S["strict"]:
            raise
        traceback.print_exc(); print(f"MISSING {name}", flush=True); return None
    print(f"  {name}: {time.time() - t:.1f} s, +{look.memory() - m:.2f} GB", flush=True); return r


def build(q):
    look.RANGE = block(); print(f"  block {look.RANGE[0]} to {look.RANGE[1]}", flush=True)
    only = [x for x in os.environ.get("ONLY", "").split(",") if x]; S = dict(q=q, strict=q == "final" and not os.environ.get("LOOSE"), h={}); S["cam"] = look.camera()
    for name, k in wanted().items():
        if only and name not in only:
            continue
        have = os.path.exists(f"{look.HERE}/{name}/api.py")
        if not have:
            print(f"MISSING {name}: no api.py"); continue
        h = call(S, f"load {name}", lambda: load(name, q, k))
        if h is not None:
            S["h"][name] = h
    return S


def load(name, q, k):
    p = parts.get(name)
    try:
        return p.load(q, **k) or {}
    except TypeError as e:                       # a builder may not take the choice yet
        if "unexpected keyword" not in str(e):
            raise
        print("  ", name, "takes no", list(k)); return p.load(q) or {}


_fl = {}


def _flight(t):
    """From 29.2 s our eyes already belong to `space` (its own path, space/sppath.py): both parts show the same view while one takes over from the other, 29.6 to 29.8 s, when the last petal is behind us."""
    if not _fl:
        import importlib.util
        s = importlib.util.spec_from_file_location("space_sppath", f"{look.HERE}/space/sppath.py"); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); _fl["m"] = m
    m = _fl["m"]; e = dict(m.eye(t)); M = e["m"].copy(); M[:3, 3] += m.O; e["m"] = M; e["pos"] = M[:3, 3]; return e


def gaze(t):
    """Our eyes. While the butterfly is what we look at, they are sharp on its wings (butterfly.focus), with soft changes before and after."""
    if 28.9 < t < 45:                # until 28.95 s both give the same numbers; from 29.03 s on our gaze begins to sink
        return _flight(t)
    e = eyes.eye(t); up = lambda a, b: (lambda x: x * x * (3 - 2 * x))(min(1, max(0, (t - a) / (b - a))))
    for a, b, c, d in ((6.3, 6.6, 8.9, 9.4), (22.9, 22.92, 24.93, 24.95), (67.3, 67.9, 68.55, 69.0)):
        if a < t < d:
            far, stop = parts.get("butterfly").focus(t); k = up(a, b) * (1 - up(c, d)); mix = lambda x, y: math.exp(math.log(x) * (1 - k) + math.log(y) * k)
            e["focus"], e["fstop"] = mix(e["focus"], far), mix(e["fstop"], stop)
    if HOME / 60 - .2 < t < HOME / 60 + 1.4:      # out of the gold: first it is as sharp as the last picture of `eye`, then its rim gets soft, then our eyes find the room (the gold hangs VEIL m before them)
        h = lambda n: (HOME + n) / 60; e["fstop"] /= .01 + (VEIL / .25 - .01) * up(h(2), h(14)) + (1 - VEIL / .25) * up(h(36), h(76))
    return e


HOME = 3516                                       # 58.60 s: first frame of the second half of the room. `eye` ends in liquid gold, we begin in the same gold, and it opens in the shape of an eye
VEIL = .04                                        # the gold hangs this near, so that no jewel floats in front of it (worlds2/api.py builds it at .25 m)


def animate(S, f0, f1):
    look.key_camera(S["cam"], gaze, f0, f1); H = S["h"]
    if f1 >= HOME - 8 and f0 <= HOME + 64 and not S.get("gold"):
        S["gold"] = True; o = call(S, "gold", lambda: parts.get("worlds2").veil(S["cam"], first=HOME, last=HOME + 62))
        if o:
            o.location = (0, 0, -VEIL)
            for d in o.animation_data.drivers:
                d.driver.expression = f"{VEIL / .25:g} if frame < {HOME + 63} else 0"
    call(S, "light", lambda: parts.get("river").light(H.get("river"), f0, f1))
    if "air" in H and not S.get("infected"):      # the blue runs through everybody's materials; they are all there now
        S["infected"] = True; S["obs"] = obs = [o for o in bpy.context.scene.objects if o.type == "MESH" and o.name.split("_")[0] in ("maloca", "hands", "people", "face")]
        if on((6.9, 30.2), (58.1, 66.7)):
            call(S, "infect", lambda: parts.get("air").infect(obs))
    if "air" in H and f1 / 60 > 9 and f0 / 60 < 21.9:
        call(S, "breathe", lambda: parts.get("air").breathe([o for o in S["obs"] if o.name.startswith("maloca")], f0, f1))
    for name, h in H.items():
        if not (name == "river" and not hasattr(parts.get("river"), "animate")):
            call(S, f"animate {name}", lambda: parts.get(name).animate(h, f0, f1))
    near = lambda a, b: f1 / 60 > a and f0 / 60 < b
    if "people" in H and (near(15.4, 19) or near(58.1, 63.2)):
        call(S, "hearts", lambda: parts.get("people").hearts(H["people"], f0, f1))
    if "butterfly" in H and near(58.1, 64.6):
        call(S, "flock", lambda: parts.get("butterfly").flock(H["butterfly"], f0, f1))


def update(S, f):
    for name, h in S["h"].items():
        p = parts.get(name)
        if hasattr(p, "update"):
            p.update(h, f)
