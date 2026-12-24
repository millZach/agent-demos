"""The film: one scene, any frame, always the same picture for the same frame number. Inside Blender, on the farm:
  python tools/blend.py --gpu --who take take/film.py -- --frames 1-750 --w 960 --samples 64 --out out/rough/raw [--step 10] [--only land us ...] [--no plants ...] [--grey giants ...]
Frames are numbered 1 to 750, film time t = (number - 1) / 30; with --fps 60 they are 1 to 1500 and t = (number - 1) / 60 (take/sections.py). Each is written whole as NNNN.npz (linear light, places, directions, eye, time: what finish/run.py reads); one that exists is skipped,
so any number of jobs can share the film, and a stopped job can simply be started again.  --part i/n takes the i-th of n stretches.

A job loads only what its stretch of the take needs (NEED below, from take/when.py). What is out of the picture is stood in for by a light copy, so that the light around it stays the same.
Nothing is ever hidden or shown between two pictures of a run: what is not there yet is parked far below the land.

How late light is made: every moving thing has up to three copies, each posed at its own moments (take/late.py):
  seen, late (only throws the sun shadow) and mirror (only in the water); src/moments.py keeps them from shading each other."""
import argparse, contextlib, inspect, math, os, pathlib, sys, time, zlib
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parent; sys.path[:0] = [p for p in (str(ROOT), str(ROOT / "src"), str(HERE)) if p not in sys.path]
import bpy, numpy as np
from mathutils import Matrix
import sections          # first: it knows how many pictures a second (--fps 60), plan and path read it from there
import look, shot, world, plan, path, late, bones, cast, slowlight as SL, land_scene, quiet, lighter, steady
NIGHT = shot.NIGHT; FPS = sections.FPS; T0 = time.time()
def gb():
    """Memory this process holds, in GB."""
    try: return int(open("/proc/self/statm").read().split()[1]) * 4096 / 1e9
    except OSError: return 0.0
say = lambda *a: print(f"[film {time.time() - T0:5.1f} s {gb():4.1f} GB]", *a, flush=True)
# Film seconds in which something must be there in full; in a section outside of them its light copy stands in. Measured with the real bodies by take/margin.py: whoever comes nearer to the edge of the picture than 15 % of its width, directly or in the pool, is there in full.
NEED = dict(hand_R=[(.9, 6.3), (20.6, 26)], hand_L=[(8.3, 10.4), (20.6, 26)], body=[(.9, 7.1), (7.8, 10.6), (20.6, 26)], image=[(20.6, 26)], runner=[(14.4, 17.7)], clenchers=[(12.0, 17.0)], hero=[(-1, 12.5)], under=[(-1, 18.9)], left=[(-1, 2.4), (5.4, 16.6)], west=[(-1, 20.2)], bank=[(-1, 21.2)], calf=[(-1, 21.2)], over1=[(-1, 20.2)], over2=[(-1, 20.2)])
FAR = False                                                                                               # the far herds: on with the new giants (their class is there already, their files are not)
OUT = ()                                                                                       # giants that stay out of the film
def needed(what, span): return span is None or any(span[0] <= b and span[1] >= a for a, b in NEED[what])
park = quiet.park
PARTS = ("land", "walk", "plants", "clenchers", "us", "giants", "runner", "scar", "air")
eye_way = lambda: [path.eye(t)[0] for t in np.arange(0, 25.01, .5)]

# ---------------------------------------------------------------- copies: see src/moments.py
class Copies:
    """Collects who is seen, who only throws a late shadow and who shows in the water; link() then gives each kind its own sun."""
    def __init__(s): s.seen, s.late, s.mirror, s.after = [], [], [], []
    def link(s):
        import moments
        gone = moments.link(seen=s.seen, late=s.late, mirror=s.mirror); [f() for f in s.after]; return gone
def grey(name, col=(.30, .27, .25, 1), rough=.85):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = col; b.inputs["Roughness"].default_value = rough; return m
def mesh(name, V, F, mat, smooth=True):
    me = bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set("co", np.ascontiguousarray(V, "f4").ravel()); k = F.shape[1]; me.loops.add(F.size); me.loops.foreach_set("vertex_index", np.ascontiguousarray(F, "i4").ravel()); me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(0, F.size, k, dtype="i4")); me.polygons.foreach_set("use_smooth", np.full(len(F), smooth)); me.materials.append(mat); me.update(); return me
def add(name, me): o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o

# ---------------------------------------------------------------- us
SEEN = ("body", "nails_R", "nails_L", "cord_R", "beads_R", "ring_R", "cord_L", "beads_L", "ring_L")          # what of us we can ever see ourselves (not our snout: the lead took it out of the film); the hair is on neck, face and shoulders
BLOCK = ("head", "halo_R", "halo_L")                                                                                     # light copies of these stand in for our head in the sun that shines on our own arms
def bodies(cord="R", fine=True, image=True, coat=True, light=False):
    """Three copies of us from one reading of the file: what we see of ourselves, a light one for the shadow, and the image in the water in full, with its hair.
    fine False: nothing of us is in the picture, a light copy stands for the light our body keeps away. image False: no copy for the water. coat False: no hair. light: light copies for all three."""
    if light: fine = False
    from alien import api as A
    def wanted(n):
        k = n.removeprefix("low_"); hair = any(k.startswith(q) for q in ("fur_", "fuzz_")); k = k.removesuffix("_lines")
        if n in ("listener_rig", "eye_point") or (k[:-2] in ("cord", "beads", "ring") and k[-1] != cord): return False
        return n.startswith("low_") or (image and not light and (coat or not hair)) or (fine and k in SEEN)
    with bpy.data.libraries.load(str(A.LIB), link=False) as (src, dst): want = [n for n in src.objects if wanted(n)]; dst.objects = ["listener_rig", "eye_point"] + want
    rig, eye = dst.objects[:2]; pairs = [(n, o) for n, o in zip(want, dst.objects[2:])]; full = {o["part"]: o for n, o in pairs if "part" in o and not n.startswith("low_")}; low = {o["part"]: o for n, o in pairs if "part" in o and n.startswith("low_")}; lines = [o for n, o in pairs if "part" not in o]
    def one(name, parts, own, copied=()):
        r, e = (rig, eye) if own else (rig.copy(), eye.copy()); c = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c); got = {}
        for k, o in parts.items():
            o = o.copy() if k in copied else o; got[k] = o; o.name = f"{name}.{k}"; c.objects.link(o)
            if o.parent == rig: o.parent = r
            for m in o.modifiers:
                if m.type == "ARMATURE": m.object = r
        if e.parent == rig: e.parent = r
        for o in (r, e, *(lines if own else ())): c.objects.link(o)                                                          # the lines a coat hangs on follow the first rig, so only the image has a coat
        r.name, e.name = name + ".rig", name + ".eye_point"; r.hide_render = True; r.matrix_world = Matrix(); q = A.Listener(name, r, e, got); q.first_person(False); return q
    mine = {**{k: full[k] for k in SEEN if k in full}, **{k: low[k] for k in BLOCK if k in low}} if fine else dict(low); full.pop("muzzle_view", None); us = one("us", mine, False, copied=tuple(mine)); wet = one("our image", low, False, copied=tuple(low)) if image and light else None
    dark = one("our shadow", low, False); return us, dark, wet or (one("our image", full, True) if image else None)
class Us:
    """Our own body three times: the copy we see, the copy that throws the shadow, the copy in the water. hands: the real ones of hand/."""
    def __init__(s, c, hands=True, span=None, coat=True, light=False):
        s.b = bones.Bones(); s.idx = {n: i for i, n in enumerate(bones.NAMES)}; s.seen, s.late, s.mirror = bodies(fine=needed("body", span), image=needed("image", span), coat=coat, light=light); s.hands = s.wet_hands = None; sides = "".join(q for q in "RL" if needed("hand_" + q, span))
        if hands and (sides or s.mirror):
            H = load_api("hand"); known = {"span": span} if "span" in H.follow.__code__.co_varnames else {}; s.hands = H.follow(s.seen, sides=sides, **known) if sides else None; s.wet_hands = H.follow(s.mirror, detail="mid" if coat else "bare") if s.mirror else None      # with the span the hands leave out the hairs that never come into our view in it
        c.seen += [s.seen]; c.late += [s.late]; c.mirror += [s.mirror] if s.mirror else []; c.after.append(s.after)
        if s.hands: c.seen.append(list(s.hands.parts.values()))
        if s.wet_hands: c.mirror.append(list(s.wet_hands.parts.values()))
        say("us:", len(s.seen.parts), "parts seen,", "hands " + sides if s.hands else "no hands,", "with image" if s.mirror else "no image")
    def after(s):
        s.seen.first_person()
        for o in (*s.seen.parts.values(), *(s.hands.parts.values() if s.hands else ())): o.visible_glossy = False
        if s.mirror: import moments; moments.soft(s.seen.parts, s.mirror.parts)                  # at the pool both stand almost in the same place: only one of them stops bounced light
    def put(s, who, te):
        M = s.b.at(te); m = {n: Matrix(M[i].tolist()) for n, i in s.idx.items()}
        for n, pb in who.rig.pose.bones.items(): p = who.par[n]; r = who.rest[n]; pb.matrix_basis = r.inverted() @ ((m[p].inverted() @ m[n]) if p else m[n]) @ r
    def set(s, t):
        s.put(s.seen, s.b.moments(t, "seen")); s.put(s.late, s.b.moments(t, "shadow", path.ground))
        if s.hands: s.grip(s.hands)
        if s.mirror:
            s.put(s.mirror, s.b.moments(t, "mirror"))
            if s.wet_hands: s.grip(s.wet_hands)
    def grip(s, pair):
        """hand/'s Pair.update without bringing the whole scene up to date first: the bones are read as they were just set, and an update with our coat in it costs seconds."""
        H = load_api("hand"); w = pair.us.rig.matrix_world
        for n, h in pair.hands.items(): h.set(H.bones(pair.us, n), w, move=False)
        if pair.sleeves: m = H.moved(pair.us); [q.set(m) for q in pair.sleeves.values()]

# ---------------------------------------------------------------- the giants (grey until giant/ has its own)
def unpack(n): z = np.load(HERE / "cache" / f"g_{n}.npz"); return z["V"], z["F"]
class Giants:
    LIFTS, SHUTS, WALKS = 72, 8, 24
    def __init__(s, c, names=None):
        s.mat, s.me = grey("giant"), {}; s.o = {}; s.where = {n: cast.place(n) for n in (names or cast.GIANTS)}; s.where.setdefault("hero", cast.place("hero")); E = path.eye(0)[0]; tip0, tip1 = s.world("hero", (-.2, 3.4, 4.2)), s.world("hero", (-1.5, 1.55, 8.8)); s.t0, s.t1 = plan.GIANT_LIFT[0] - np.linalg.norm(tip0 - E) / 4, plan.GIANT_LIFT[1] - np.linalg.norm(tip1 - E) / 4; s.tips = (tip0, tip1)
        for n, (x, y, h) in s.where.items():
            if names and n not in names: continue
            for kind in ("seen", "shadow") if n == "hero" else ("seen",):
                o = add(f"giant {n} {kind}", s.shape("lift_000").copy()); o.location = (x, y, -6); o.rotation_euler = (0, 0, -math.radians(h)); o.scale = (cast.GIANTS[n]["size"],) * 3; s.o[n, kind] = o
                if n == "hero": (c.late if kind == "shadow" else c.seen).append(o)
        s.mast = late.Track(np.arange(-20, 26, .02), s.tip(np.arange(-20, 26, .02))[:, None])
    def world(s, n, p): x, y, h = s.where[n]; a = math.radians(h); return np.array([x + p[0] * math.cos(a) + p[1] * math.sin(a), y - p[0] * math.sin(a) + p[1] * math.cos(a), -6 + p[2]])
    def up(s, te): return float(path.smooth((te - s.t0) / (s.t1 - s.t0)))
    def tip(s, T): k = path.smooth((T - s.t0) / (s.t1 - s.t0)); mid = s.world("hero", (-.4, 3.2, 7.6)); return np.outer((1 - k) ** 2, s.tips[0]) + np.outer(2 * k * (1 - k), mid) + np.outer(k * k, s.tips[1])
    def shape(s, n):
        if n not in s.me: s.me[n] = mesh(n, *unpack(n), s.mat); s.me[n].use_fake_user = True
        return s.me[n]
    def lift(s, te): u = s.up(te); c = float(path.smooth((te - s.t1 + .1) / .8)); return f"shut_{max(1, round(c * s.SHUTS)):03d}" if c > .06 else f"lift_{round(u * s.LIFTS):03d}"
    def set(s, t):
        E = path.eye(t)[0]
        if ("hero", "seen") in s.o: a, b = s.mast.seen(t, E)[0], s.mast.shadow(t, E, path.ground)[0]; s.o["hero", "seen"].data, s.o["hero", "shadow"].data = s.shape(s.lift(a)), s.shape(s.lift(b))
        for n, o in ((n, o) for (n, k), o in s.o.items() if n != "hero"):
            x, y, h = s.where[n]; te = t - np.linalg.norm(np.array([x, y, -2]) - E) / 4; p = cast.GIANTS[n]["pose"]
            if p == "walk":
                v = .45; d = v * (te + 12); a = math.radians(h); o.location = (x + math.sin(a) * d, y + math.cos(a) * d, -6 if y < 90 else o.location[2]); o.data = s.shape(f"walk_{int(round(d / 2.0 * s.WALKS)) % s.WALKS:03d}")
            else: o.data = s.shape("graze" if p in ("browse", "graze") else "listen")

# ---------------------------------------------------------------- the runner: a grey stand-in of the right size and stride
class Runner:
    """Seen twice at once. Every point of the body shows its own moment, so the animal grows out of nothing at the place where its light is overtaken."""
    N = 64
    def __init__(s, c):
        sys.path.insert(0, str(ROOT / "runner")); import gait as G
        s.G = G; s.T = G.T; V, F = s.build(0.0); s.F = F; s.cache = np.stack([s.build(i * s.T / s.N)[0] for i in range(s.N)]).astype("f4"); m = grey("runner", (.16, .12, .11, 1)); s.o = [add(f"runner {k}", mesh(f"runner {k}", V, F if k == "right" else F[:, ::-1], m)) for k in ("left", "right")]; s.sh = [add(f"runner shadow {k}", mesh(f"runner shadow {k}", V, F, m)) for k in ("left", "right")]
        c.seen += s.o; c.late += s.sh; s.place = np.array([plan.RUNNER["x"], plan.RUNNER["y"], -5.95])
    def build(s, t):
        """Tubes along the bones of runner/gait.py."""
        m = s.G.moment(t); P = s.lines(m); V, F, n = [], [], 0
        for pts, r in P:
            pts = np.asarray(pts, float); c = np.gradient(pts, axis=0); c /= np.maximum(np.linalg.norm(c, axis=1, keepdims=True), 1e-9); a = np.cross(c, (1, 0, .01)); a /= np.maximum(np.linalg.norm(a, axis=1, keepdims=True), 1e-9); b = np.cross(c, a); w = np.linspace(0, 2 * math.pi, 14, endpoint=False); R = np.asarray(r, float)[:, None, None]; V.append((pts[:, None] + R * (a[:, None] * np.cos(w)[None, :, None] + b[:, None] * np.sin(w)[None, :, None])).reshape(-1, 3)); k = len(pts); i = np.arange((k - 1) * 14).reshape(k - 1, 14); F.append(np.stack([i, np.roll(i, -1, 1), np.roll(i, -1, 1) + 14, i + 14], -1).reshape(-1, 4) + n); n += k * 14
        return np.concatenate(V), np.concatenate(F)
    def lines(s, m):
        J = m["J"] if isinstance(m, dict) and "J" in m else m; return s.G.lines(J) if hasattr(s.G, "lines") else simple(s.G, m)
    def at(s, te):
        """Every point (n,) at its own moment, in the world."""
        q = np.mod(te, s.T) / s.T * s.N; a = q.astype(int) % s.N; u = (q - np.floor(q))[:, None]; n = np.arange(len(te)); P = s.cache[a, n] * (1 - u) + s.cache[(a + 1) % s.N, n] * u; X = plan.RUNNER["v"] * (te - plan.RUNNER["passes"]) + P[:, 1]; return np.stack([s.place[0] + X, s.place[1] - P[:, 0], s.place[2] + P[:, 2]], 1)
    def moments(s, t, E, shadow=False):
        """The two moments at which each point of the body sent the light that arrives now; nan where there is none."""
        T = np.linspace(-2.0, 26, 5601) if False else np.arange(9, 20, .01); n = s.cache.shape[1]; r = np.full((2, n), np.nan); mean = s.cache.mean(0)
        P = lambda te: np.stack([s.place[0] + plan.RUNNER["v"] * (te - plan.RUNNER["passes"]) + mean[:, 1], np.full(n, s.place[1]) - mean[:, 0], s.place[2] + mean[:, 2]], 1)
        f = np.empty((len(T), n), "f4")
        for i, x in enumerate(T):
            p = P(x)
            if shadow: S, k = late.shadow_place(p, path.ground, 2); f[i] = x + (np.linalg.norm(S - E, axis=1) + k) / 4 - t
            else: f[i] = x + np.linalg.norm(p - E, axis=1) / 4 - t
        sg = (f[1:] > 0) != (f[:-1] > 0); any_ = sg.any(0); i0 = sg.argmax(0); i1 = len(T) - 2 - sg[::-1].argmax(0); j = np.arange(n)
        for q, i in enumerate((i0, i1)): a, b = f[i, j], f[i + 1, j]; r[q] = np.where(any_ & ((q == 0) | (i1 > i0)), T[i] + .01 * np.clip(-a / np.where(np.abs(b - a) < 1e-9, 1e-9, b - a), 0, 1), np.nan)
        return r
    def set(s, t):
        E = path.eye(t)[0]; near = 14.6 < t < 22
        for sh, objs in ((False, s.o), (True, s.sh)):
            r = s.moments(t, E, sh) if near else None
            for q, o in enumerate(objs):
                ok = near and np.isfinite(r[q]).any(); park([o], not ok)
                if ok: te = np.where(np.isfinite(r[q]), r[q], np.nanmean(r[q])); V = s.at(te); o.data.vertices.foreach_set("co", V.astype("f4").ravel()); o.data.update()
def simple(G, m):
    """Joints of gait.moment as tubes, whatever it calls them."""
    out = []; M = m["M"] if "M" in m else m
    y = [np.asarray(M[n])[:3, 3] for n in ("prow", "sf3", "sf2", "sf1", "yoke", "sr2", "sr3", "sr4", "rump") if n in M]; y = np.array(y); u = np.linspace(0, len(y) - 1, 26); P = np.stack([np.interp(u, np.arange(len(y)), y[:, c]) for c in range(3)], 1); q = np.linspace(0, 1, 26); out.append((P, .05 + .22 * np.sin(math.pi * np.clip(q * .92 + .05, 0, 1)) ** .8))
    for k in "FRLB":
        hip, knee, ank, toe = (np.asarray(v) for v in G_leg(G, m, k)); 
        for a, b, r0, r1 in ((hip, knee, .13, .07), (knee, ank, .07, .035), (ank, toe, .035, .02)): w = np.linspace(0, 1, 8)[:, None]; out.append((a + (b - a) * w, r0 + (r1 - r0) * w[:, 0]))
    return out
def G_leg(G, m, k):
    for name in ("joints", "J", "legs"):
        if name in m and k in m[name]: v = m[name][k]; v = [np.asarray(x) for x in (v.values() if isinstance(v, dict) else v)]; v = [x for x in v if x.shape == (3,)]; return (v + [v[-1] - (0, 0, .06)] * 4)[:4]
    raise KeyError(k)

# ---------------------------------------------------------------- the real ones, from the other builders
class Herd:
    """giant/: every finished animal; those that are not there yet stand in grey. One that has left the picture for good is replaced by its light copy."""
    def __init__(s, c, names=None, span=None, light=False):
        from giant import api as G
        s.G, s.seen, s.late, left = G, {}, {}, []
        for n in names or [q for q in cast.GIANTS if q not in OUT]:
            try: s.seen[n] = G.load(n, light=light or not needed(n, span)); s.late[n] = G.load(n, light=True); c.seen.append(s.seen[n]); c.late.append(s.late[n])
            except FileNotFoundError as e: left.append(n); say(f"!!! giant {n} failed, it stands in grey: {e}")
        # clear_sail: the scattered sail in the hero's place (tall 0, already skipped in scatter) has to be gone in every section, its shadow would fall on the pool
        m = bpy.data.materials.get("giant shadow")                                             # the light copies' own colour is plain white; where they stand in for the animal itself they give back as much light as its hide
        if m: m.use_nodes = True; b = next((q for q in m.node_tree.nodes if q.type == "BSDF_PRINCIPLED"), None); b and (setattr(b.inputs["Base Color"], "default_value", (.20, .16, .13, 1)), setattr(b.inputs["Roughness"], "default_value", .85))
        left += [n for n in cast.GIANTS if names and n not in names]; s.grey = Giants(c, left) if left else None; s.far = G.Herd() if FAR else None; getattr(G, "clear_sail", lambda: None)(); say("giants:", ", ".join(f"{n}{'' if needed(n, span) else ' (light)'} {len(g.V0)} points" for n, g in s.seen.items()), "| grey", left)
    def set(s, t):
        E = np.asarray(path.eye(t)[0], float)
        for n, g in s.seen.items(): s.send(g, s.G.moments(g, t, E, "seen"), n, E); d = s.late[n]; s.send(d, s.G.moments(d, t, E, "shadow", getattr(s.G, "ground", None)), n, E)
        if s.grey: s.grey.set(t)
        if s.far: s.far.set(t, E)                                                                  # the herds far away: one light thing, each animal on its own late time
    LEAST = .04                                                                                 # of a finished pixel of a 1920 wide picture
    def send(s, g, te, n, E):
        """Gives the animal its new shape, unless no point of it has moved by a visible amount since the last time: sending a big shape again costs seconds."""
        te = te(g) if callable(te) else te; V = g.shape(te); old = getattr(g, "sent", None); x, y, _ = cast.place(n); far = max(3.0, math.hypot(x - E[0], y - E[1]) - 5.0)
        W = [V, g.ear("L", te), g.ear("R", te)] + (list(g.leaf.seen(g.lips(te) if hasattr(g, "lips") else te)) if getattr(g, "leaf", None) else [])      # ears and its plant move while the skin stands still
        if old is not None and max(float(np.abs(a - b).max()) for a, b in zip(W, old)) / far * 960 < s.LEAST: return
        g.shape = lambda _: V; g.pose(te); del g.shape; g.sent = [np.array(a) for a in W]
class Racer:
    """runner/: the same optics as my grey one, every point at its own moment."""
    CRISP = .5                                                                                   # how much of its own motion blur the runner keeps while the head is still: with all of it (20 pixels and more) it is a smear in the one second in which it has to be understood. The eyes wait for it and do not go with it, so it keeps this share all the way
    def __init__(s, c, light=False):
        R = load_api("runner"); load = lambda n, bare: R.load(n, **(dict(coat=False) if bare and "coat" in inspect.signature(R.load).parameters else {})); s.seen = {k: load("runner " + k, light) for k in ("forward", "backward")}; s.late = {k: load("runner shadow " + k, True) for k in ("forward", "backward")}; c.seen += list(s.seen.values()); c.late += list(s.late.values()); s.way = {}
        for r in (*s.seen.values(), *s.late.values()): r.hide = lambda on=True, r=r: r                      # what cannot be seen yet is parked, never switched off
    def set(s, t):
        E = path.eye(t)[0]; crisp = s.CRISP
        for who, dark in ((s.seen, False), (s.late, True)):
            for k, r in who.items():
                ok = 14.6 < t < 22 and r.see(t, E, k, shadow=dark, **s.way)
                if not ok: park(r.parts.values())
                elif s.way and crisp < 1:
                    for a in filter(None, (o.data.attributes.get("velocity") for o in r.parts.values())): v = np.empty(len(a.data) * 3, "f4"); a.data.foreach_get("vector", v); a.data.foreach_set("vector", v * crisp)
class Torn:
    """runner/scar.py: the clay it tears open, its lumps and dust."""
    def __init__(s, c):
        n = "runner_scar"; import importlib.util as U; sys.path.append(str(ROOT / "runner")); q = U.spec_from_file_location(n, ROOT / "runner" / "scar.py"); m = U.module_from_spec(q); sys.modules[n] = m; q.loader.exec_module(m); s.s = m.load(night=NIGHT); c.seen += list(s.s.seen); c.late += list(s.s.late)
        if getattr(s.s, "dust", None): quiet.put(s.s.dust, "hide_render", False); s.s.dust = quiet.Still(s.s.dust)      # its discs have no size while there is no dust, so it can always stay switched on
    def set(s, t): s.s.show(t, path.eye(t)[0])

# ---------------------------------------------------------------- the clenchers round our feet
class Clenchers:
    """They feel the runner's steps through the ground and shut, one after another from the left, before anyone could see it come. Each is seen as late as its own distance."""
    EARLY = .92
    def __init__(s, c):
        from plants import api as P
        s.P = P; s.who = P.near("clencher", *plan.STAND, 7.0); at = P.places()["clencher_at"][s.who].astype(float) + (0, 0, .1); see = np.zeros(len(at), bool)
        for t in np.arange(13.2, 15.6, .1): M = path.matrix(t); q = (at - M[:3, 3]) @ M[:3, :3]; z = np.maximum(-q[:, 2], 1e-3); see |= (q[:, 2] < 0) & (np.abs(q[:, 0] / z) < 1.12) & (np.abs(q[:, 1] / z) < .68)
        s.who = s.who[see]; s.o = []; f = ROOT / "take" / "clench_first.npz"; first = np.load(f) if f.exists() else dict(who=s.who[:0], start=np.zeros(0))      # those the finished film shows, each with its own start: they stay what they were, the new view only adds some
        s.who = np.r_[first["who"], s.who[~np.isin(s.who, first["who"])]].astype(int); s.at = P.places()["clencher_at"][s.who].astype(float); r = np.random.default_rng(31); R = plan.RUNNER; s.start = R["passes"] - s.EARLY + (s.at[:, 0] - R["x"]) / R["v"] + r.uniform(-.05, .07, len(s.who)); s.start[:len(first["who"])] = first["start"]; s.now = np.full(len(s.who), -1.0)
    def grow(s): s.o = s.P.live("clencher", s.who, NIGHT); s.open = np.array([1 - float(s.P.places()["clencher_open"][i]) for i in s.who]); say(f"{len(s.o)} live clenchers, shut between {s.start.min():.2f} and {s.start.max():.2f}")
    def set(s, t):
        E = path.eye(t)[0]; te = t - np.linalg.norm(s.at + (0, 0, .1) - E, axis=1) / 4; c = s.P.grip(s.who, te - s.start, s.open)
        for i in np.flatnonzero(np.abs(c - s.now) > 1e-4): s.P.shut(s.o[i], float(c[i])); s.now[i] = c[i]

# ---------------------------------------------------------------- the torn clay
class Scar:
    """The track the runner tears open. It is there once its light has reached us: revealed point by point in the shader."""
    def __init__(s):
        P = np.load(ROOT / "tex" / "take_scar.npz")["co"]
        m, k, out = SL.material("torn clay"); g = k.new("ShaderNodeNewGeometry"); p = k.sep(g.outputs["Position"]); s.time = k.new("ShaderNodeValue"); s.eye = k.new("ShaderNodeCombineXYZ"); tau = k.m("ADD", k.m("DIVIDE", k.m("SUBTRACT", p[0], plan.RUNNER["x"]), plan.RUNNER["v"]), plan.RUNNER["passes"]); d = k.v("DISTANCE", g.outputs["Position"], s.eye.outputs[0]); on = k.m("GREATER_THAN", k.m("SUBTRACT", k.m("SUBTRACT", s.time.outputs[0], tau), k.m("DIVIDE", d, 4.0)), 0.0)
        b = k.new("ShaderNodeBsdfPrincipled"); k.put(b.inputs["Base Color"], k.mix(k.noise(g.outputs["Position"], 5.0, 6), (.045, .033, .026, 1), (.13, .10, .078, 1))); b.inputs["Roughness"].default_value = .7; tr = k.new("ShaderNodeBsdfTransparent"); mx = k.new("ShaderNodeMixShader"); k.put(mx.inputs[0], on); k.put(mx.inputs[1], tr.outputs[0]); k.put(mx.inputs[2], b.outputs[0]); k.put(out.inputs[0], mx.outputs[0]); s.o = land_scene.grid("torn clay", P, m)
    def set(s, t): s.time.outputs[0].default_value = t; E = path.eye(t)[0]; [setattr(s.eye.inputs[i], "default_value", float(E[i])) for i in range(3)]

# ---------------------------------------------------------------- everything
def stones():
    """How many loose stones are loaded and a mark of their places. Blender gives every copy its random number (photo and brightness) by its place in the list, so another list in the next section would change the look of the stones at the seam."""
    n = h = 0
    for o in sorted((o for o in bpy.data.objects if o.type == "MESH" and "pick" in o.data.attributes), key=lambda o: o.name): co = np.empty(len(o.data.vertices) * 3, "f4"); o.data.vertices.foreach_get("co", co); n += len(co) // 3; h = zlib.crc32(co.tobytes(), h)
    return n, h
TONES = [(("horn", "scroll", "husk"), (.44, .37, .29)), (("trembler", "tuft", "beard", "tuner"), (.30, .13, .06)), (("done", "plant", "sail", "clencher", "litter"), (.10, .070, .062)), (("giant", "gm_", "drum"), (.23, .185, .15)), (("al_", "hd_", "hand"), (.15, .105, .085)), (("runner", "rn_"), (.13, .10, .085)), (("torn",), (.085, .062, .050)), (("dark",), (.105, .088, .086)), (("cliff", "land", "ground", "mountain", "pale", "shore", "walk"), (.40, .33, .26))]
class Film:
    def __init__(s, w=960, samples=64, parts=PARTS, px=1.0, air=None, grey=(), giants=None, span=None, coat=True, clay=False, section=None):
        """clay: every real shape in plain matt colours, without photographs: small and quick, for judging movement.
        grey: which of hands, giants, runner, scar keep their grey stand-ins. giants: names of the real ones to use (all that exist if left out).
        span: first and last film time this run will show; what they do not need is not loaded. coat: hair on our image in the water.
        section: a letter of take/sections.py. The span is that of the whole section, and what nobody can see from there gets few points (take/lighter.py): every job of a section makes the same scene."""
        if section: span = tuple((f - 1) / FPS for f in sections.SECTIONS[section])
        L = s.light = lighter.Lighter(*span, section if px == 1 else None) if section else None; thin = lambda **k: L.during(**k) if L else contextlib.nullcontext(); eyes = [path.eye(t)[0] for t in np.arange(span[0], span[1] + .1, .25)] if section else eye_way()
        s.lazy, s.lit, s.steady, s.quick, s.known = False, None, None, True, -1; s.grey = set(grey); s.parts, s.air = parts, pathlib.Path(air) if air else None; sc = look.start(); sc.render.use_persistent_data = True; c = sc.cycles; c.seed = 7; c.use_animated_seed = False; c.samples = samples; c.adaptive_threshold = .02; sc.render.fps = FPS; sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, w * 9 // 16, 100; s.w, s.h = w, w * 9 // 16
        s.copies = Copies(); look.sun(); look.sky(); s.things = []; W = None; s.P = None; s.falls = quiet.Falls() if "land" in parts and not clay else None
        if "land" in parts and not clay: import clouds; s.attempt("clouds", clouds.attach)                                     # cloud shade on the land, always there
        if "land" in parts:
            with thin(land=land_scene): shot.land(px); s.side(max(1, int(px)))
            say("land")
        if "walk" in parts:
            with thin(walk=load_api("walk")): W = s.attempt("walk", lambda: (lambda m: (m.load(("pool", "floor", "gap")), m)[1])(load_api("walk"))); say("walk")
        if "land" in parts and not clay: say("loose stones: %d, mark %08x (this line must be the same in every section)" % stones())
        s.W = W
        if "plane" in parts: look.ground(80, .09)                                                   # for quick tests of us alone on the ledge
        if "plants" in parts:
            from plants import api as P
            s.P = P; q = s.attempt("clenchers", lambda: Clenchers(s.copies)) if "clenchers" in parts and needed("clenchers", span) else None; s.shapes(P, eyes); P.scatter(night=NIGHT, eye=eyes, skip={"tall": [0], **({"clencher": q.who} if q else {})}, max_distance=140 if clay else 1e9); say("plants")
            if q: q.grow(); s.things.append(q)
        real = {"us": lambda c: Us(c, not clay, span, coat, clay), "giants": lambda c: Herd(c, giants, span, clay), "runner": lambda c: Racer(c, clay), "scar": Torn, "air": lambda c: load_api("air").Part(c)}; plain = {"us": lambda c: Us(c, False, span, coat), "giants": Giants, "runner": Runner, "scar": lambda c: Scar(), "air": lambda c: None}
        for n in ("us", "giants", "runner", "scar", "air"):                                       # air last: one small animal sits on the skin of our own arm
            if n not in parts or (n == "runner" and not needed(n, span)): continue
            q = None if n in s.grey or (n == "us" and "hands" in s.grey) else s.attempt(n, lambda: real[n](s.copies)); q or say(n, "is missing" if n == "air" else "is grey"); q = q or plain[n](s.copies); s.things += [q] if q else []; say(n)
        if L: L.after(); say("lighter:", L.report())
        if clay: s.clay()
        s.copies.link(); s.cam = shot.view(world.EYE, 0, 10); s.cam.rotation_mode = "XYZ"; s.cam.data.dof.use_dof = True; s.cam.data.dof.aperture_fstop = 4.5; s.water = [o for o in bpy.data.objects if o.name in ("pool", "walk water")]; s.water = [o for o in s.water if o.name == "walk water"] or s.water; s.slow = [n for m in [*bpy.data.materials] if m.node_tree for n in m.node_tree.nodes if n.type == "GROUP" and n.node_tree and n.node_tree.name == "SlowLight"]; say(f"{len(s.slow)} slow light shaders")
        if s.air:
            import airlight, mist; lo, hi = ((f - 1) / sections.K + 1 for f in sections.SECTIONS[section]) if section else (1, 751); gone = [n for n in range(1, 752, mist.EVERY) if lo - 2 * mist.EVERY <= n <= hi + 2 * mist.EVERY and not (s.air / f"{n:04d}.npy").exists()]
            if gone: raise FileNotFoundError(f"{len(gone)} mist tables are missing in {s.air}, the first is {gone[0]:04d}.npy: python take/mist.py")
            airlight.attach(s.mist(lo)); s.show = airlight.show; say("mist")
        vl = bpy.context.view_layer; vl.use_pass_position = True; im = sc.render.image_settings
        if hasattr(im, "media_type"): im.media_type = "MULTI_LAYER_IMAGE"
        im.file_format = "OPEN_EXR_MULTILAYER"; im.color_depth = "32"; im.exr_codec = "NONE"; say(f"{quiet.for_pictures_only()} things only exist for the pictures")
    def blur(s, shutter=.5):
        """Pictures as a camera takes them, open for half of the time between two frames: the head's own movement blurs the view, and things that carry a speed (attribute "velocity": the runner, small flyers) blur by themselves.
        The way of the eye is laid down as keys a quarter of a frame apart, because Cycles asks for it at the beginning and the end of each exposure."""
        sc = bpy.context.scene; sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = shutter; sc.render.motion_blur_position = "CENTER"; c = s.cam; c.rotation_mode = "QUATERNION"; F = np.arange(-8, 4 * (sections.FRAMES + 2) + 1) / 4; M = [Matrix(path.matrix(float(np.clip(q / FPS, 0, 25))).tolist()) for q in F]; Q = np.array([tuple(m.to_quaternion()) for m in M]); sg = np.cumprod(np.r_[1, np.where((Q[1:] * Q[:-1]).sum(1) < 0, -1, 1)]); Q = Q * sg[:, None]; L = np.array([tuple(m.translation) for m in M])
        c.keyframe_insert("location", frame=0); c.keyframe_insert("rotation_quaternion", frame=0); a = c.animation_data.action; fc = a.fcurves if hasattr(a, "fcurves") else a.layers[0].strips[0].channelbags[0].fcurves
        for q in fc:
            v = (L if q.data_path == "location" else Q)[:, q.array_index]; k = q.keyframe_points; k.add(len(F) - len(k)); k.foreach_set("co", np.stack([F, v], 1).astype("f4").ravel()); k.foreach_set("interpolation", np.ones(len(F), "i4")); q.update()
        n = 0; run = [q for q in s.things if isinstance(q, Racer)]; fast = {o for q in run for who in (q.seen, q.late) for r in who.values() for o in r.parts.values()}
        for q in run: q.way = dict(way=lambda x: path.eye(x)[0])                              # then every point of it also gets its speed
        for o in bpy.data.objects:
            on = o == c or o in fast or (o.name.startswith("air ") and "velocity" in getattr(o.data, "attributes", ()))
            if hasattr(o, "cycles") and hasattr(o.cycles, "use_motion_blur"): o.cycles.use_motion_blur = on; n += on
        s.blurs = True; say(f"motion blur, shutter {shutter}, {n} things with their own movement")
    def clay(s):
        """Swaps the inside of every material for one matt colour, except still water and our glowing ears."""
        left = set()
        for m in bpy.data.materials:
            n = m.name.lower()
            if not m.node_tree or n in ("pool", "river") or "water" in n or "muzzle" in n or n.startswith("air ") or n == "torn dust" or "ear" in n.split("_"): continue
            c = next((c for k, c in TONES if any(q in n for q in k)), None)
            if c is None: left.add(m.name); c = (.10, .070, .062) if m.get("plants") else (.38, .315, .25)
            nt = m.node_tree; nt.nodes.clear(); o, b = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfDiffuse"); b.inputs[0].default_value = (*c, 1); nt.links.new(b.outputs[0], o.inputs[0]); m.displacement_method = "BUMP"
            if n == "torn clay": k = SL.Nodes(nt); k.put(b.inputs[0], k.mix(k.step(k.attr("torn", "Fac"), .35, .6), (.40, .33, .26, 1), (*c, 1)))      # whole ground until the runner has torn it
        say("clay; tones guessed for", sorted(left)[:60])
    def mist(s, frame):
        """The mist table of any moment, blended from those of every tenth of a second (take/mist.py). frame: as the film at 30 a second counts, at 60 there are halves too."""
        import mist
        g = pathlib.Path("/dev/shm" if os.path.isdir("/dev/shm") else s.air) / f"mist_{os.getpid()}.npy"; np.save(g, mist.between(s.air, min(max(frame, 1), 751)).astype("f2")); return g
    def hold(s, coming=()):
        """From now on no material changes from one picture to the next (take/steady.py). coming: the film times that will be asked for, so that their mist can be loaded together."""
        import mist
        s.steady = steady.Steady((lambda t: mist.between(s.air, min(max(int(round(t * FPS)) / sections.K + 1, 1), 751))) if s.air else None); s.steady.coming = list(coming); say("steady: the clock travels with", len(s.steady.scan()), "things,", len(s.steady.mats), "materials hang on it")
    def attempt(s, name, f):
        """A real part from another builder. If it fails, the film goes on with the grey one."""
        try: return f()
        except (Exception, SystemExit) as e:
            import traceback; traceback.print_exc(); say(f"!!! {name} failed ({type(e).__name__}: {e}); going on without it"); s.failed = getattr(s, "failed", []) + [name]; return None
    def shapes(s, P, eyes):
        """The shapes of all plants we are going to need, in four readings of the library. scatter() would open it anew for each of the 34 kinds, half a second every time."""
        want = {}
        for kind, levels in P.LEVELS.items():
            if f"{kind}_at" not in P.places(): continue
            at = P.places()[f"{kind}_at"]; d = np.min([np.linalg.norm(at - e, axis=1) for e in eyes], 0); lo = 0.0
            for level, hi in levels:
                if ((d >= lo) & (d < hi)).any(): want.setdefault(level, []).append(kind)
                lo = hi
        for level, kinds in want.items(): P.load(kinds, level, NIGHT)
    def side(s, k=1):
        """The ledge to our right, further round than land/ made it."""
        f = ROOT / "tex" / "take_side.npz"
        if not f.exists(): return say("!!! ledge side failed: no tex/take_side.npz, make it with python take/ground.py side")
        z = np.load(f); W = load_api("walk"); W.clear(lambda x, y: (np.degrees(np.arctan2(x, y)) > 58) & (np.degrees(np.arctan2(x, y)) < 78) & (np.hypot(x, y) < 121), ("rest",)); q = {n: z[n][::k, ::k][::-1] for n in z.files}; land_scene.grid("ledge side", q["co"], bpy.data.objects["ledge"].data.materials[0], place=q["co"], **{n: q[n] for n in ("col", "frost", "wet", "rubble", "bare", "chip", "own")})
    def set_time(s, t):
        """Puts everything where the light shows it at film time t."""
        sc = bpy.context.scene; f = t * FPS; sc.frame_set(int(math.floor(f)), subframe=f - math.floor(f)); E, *_ = path.eye(t)
        q = t if not s.lazy else round(t); e = E if not s.lazy else path.eye(q)[0]                      # lazy: the far light moves once a second, only for quick looks (it takes 7 s to change)
        if s.steady: s.lit = (t, tuple(float(v) for v in E))
        elif (q, tuple(float(v) for v in e)) != s.lit:
            for n in s.slow: n.inputs["Time"].default_value = q; n.inputs["Eye"].default_value = tuple(e)
            s.lit = (q, tuple(float(v) for v in e))
        s.cost = {}
        for q in s.things: a = time.time(); q.set(t); s.cost[type(q).__name__] = time.time() - a
        if s.falls: a = time.time(); s.falls.set(t, E); s.cost["water"] = time.time() - a      # falls and river, each on its own late time
        if s.P and hasattr(s.P, "time"): a = time.time(); s.P.time(*s.lit); s.cost["wind"] = time.time() - a      # with the same clock as the far light
        if s.steady: s.steady.set(t)
        elif s.air: s.show(s.mist(int(round(f)) / sections.K + 1))
        if s.W and hasattr(s.W, "rings"): s.W.rings(t, tuple(E))
        if not getattr(s, "blurs", False): s.cam.matrix_world = Matrix(path.matrix(t).tolist())
        if s.quick and len(bpy.data.objects) != s.known: steady.keep(); s.known = len(bpy.data.objects)      # a shape that moves stays the same thing for the renderer; also those that came with the first picture
        s.cam.data.dof.focus_distance = path.focus(t); s.t, s.E = t, E
    def _render(s, f):
        sc = bpy.context.scene; sc.render.filepath = str(f); bpy.ops.render.render(write_still=True); r = shot.unpack(f); pathlib.Path(f).unlink(); return r
    def render(s, out, t):
        """One finished raw frame."""
        a = time.time(); s.set_time(t); b = time.time(); tmp = pathlib.Path("/dev/shm" if os.path.isdir("/dev/shm") else out.parent) / f"film_{os.getpid()}.exr"; rgb, pos = s._render(tmp); c = time.time(); d = shot.rays(s.cam, s.w, s.h); g = out.with_name(f".{out.stem}.{os.getpid()}.npz"); np.savez(g, rgb=rgb.astype("f2"), pos=pos.astype("f4"), dirs=d.astype("f2"), eye=np.array(s.E, "f4"), time=t, ev=path.ev(t)); os.replace(g, out); return b - a, c - b, time.time() - c
def load_api(folder):
    """Every builder calls the file api.py, so they are loaded by place."""
    import importlib.util as U
    n = f"{folder}_api"
    if n not in sys.modules: sys.path.append(str(ROOT / folder)); q = U.spec_from_file_location(n, ROOT / folder / "api.py"); m = U.module_from_spec(q); sys.modules[n] = m; q.loader.exec_module(m)
    return sys.modules[n]
def frames(spec, step=1, part=None, within=None):
    """'1-750', '5,9,30-40' -> numbers. part i/n: the i-th of n stretches in a row, so that a job needs only what its stretch shows."""
    o = []
    for q in spec.split(","): a, _, b = q.partition("-"); o += range(int(a), int(b or a) + 1)
    o = [f for f in sorted(set(o))[::step] if not within or within[0] <= f <= within[1]]
    if part: i, n = (int(v) for v in part.split("/")); o = o[len(o) * (i - 1) // n:len(o) * i // n]
    return o
if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("--frames", default=f"1-{sections.FRAMES}"); p.add_argument("--fps", type=int, default=FPS, help="60: twice as many pictures, numbers 1 to 1500 (take/sections.py)"); p.add_argument("--step", type=int, default=1); p.add_argument("--part"); p.add_argument("--w", type=int, default=960); p.add_argument("--samples", type=int, default=64); p.add_argument("--px", type=float, default=1.0); p.add_argument("--out", default="out/rough/raw"); p.add_argument("--only", nargs="*"); p.add_argument("--no", nargs="*", default=[]); p.add_argument("--air"); p.add_argument("--grey", nargs="*", default=[]); p.add_argument("--giants", nargs="*"); p.add_argument("--lazy", action="store_true", help="far light changes once a second only: quicker, for judging movement"); p.add_argument("--bald", action="store_true", help="no hair on our image"); p.add_argument("--clay", action="store_true", help="plain matt colours instead of photographs: small and quick"); p.add_argument("--blur", action="store_true", help="motion blur of the moving head"); p.add_argument("--again", action="store_true"); p.add_argument("--rebuild", action="store_true", help="the old way: every shape that moves is built and sent anew for every picture. The same pictures, much slower; only to compare (take/steady.py)"); p.add_argument("--hold", action="store_true", help="the clock and the mist held as well (steady.Steady)"); p.add_argument("--section", choices=list(sections.SECTIONS), help="one section of take/sections.py: only its frames, a light scene, pictures go to OUT/<letter>/raw; take/join.py puts the sections together"); a = p.parse_args(sys.argv[sys.argv.index("--") + 1:]); out = ROOT / a.out / a.section / "raw" if a.section else ROOT / a.out; out.mkdir(parents=True, exist_ok=True)
    todo = [f for f in frames(a.frames, a.step, a.part, sections.SECTIONS[a.section] if a.section else None) if a.again or not ((out / f"{f:04d}.npz").exists() or (out.parent / "png" / f"{f:04d}.png").exists())]; say(f"{len(todo)} frames to do")
    if todo:
        F = Film(a.w, a.samples, [q for q in (a.only or PARTS) if q not in a.no], a.px, a.air, a.grey, a.giants, ((todo[0] - 1) / FPS, (todo[-1] - 1) / FPS), not a.bald, a.clay, a.section); F.lazy = a.lazy; Herd.LEAST = .5 if a.lazy else Herd.LEAST; a.blur and F.blur(); F.quick = not a.rebuild; a.hold and F.hold([(f - 1) / FPS for f in todo]); say("built")
        for f in todo:
            if (out / f"{f:04d}.npz").exists() and not a.again: continue
            r = F.render(out / f"{f:04d}.npz", (f - 1) / FPS); say(f"frame {f:04d}: pose {r[0]:.1f} ({', '.join(f'{k} {v:.1f}' for k, v in F.cost.items() if v > .05)}), picture {r[1]:.1f}, saving {r[2]:.1f} s")
