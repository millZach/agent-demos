"""One shot from one side: everything that happens is turned round the tree until it happens in front of the camera, and it melts in and out instead of standing there from one picture to the next.
    import stage; stage.film(t)            # instead of folk.film, things.film, beasts.film
Every scene was made for the camera that went round the tree. A scene that builds itself on the ground (cabin, wagon, cattle) is worked out on the ground of its new place and then turned as a whole;
people who were built for their old place (camps, riders, sawyers) are worked out there, turned, and moved up or down with the slope of the ground at the new place."""
import bpy, math, os, sys, numpy as np
from mathutils import Matrix, Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import film as FM, ground, folk, things, beasts, folk_camp, folk_work, folk_climb, relics
G0 = ground.height; SAY = os.environ.get("HS_STAGE_SAY"); LAB, MOV, WIN, SEEN = {}, {}, {}, set()      # label -> its objects without a parent; empty of a person -> Mover; label or person -> when seen
AX = None; sm = lambda a, b, x: (lambda q: q * q * (3 - 2 * q))(min(max((x - a) / (b - a), 0.), 1.))


def rot(x, y, d): c, s = math.cos(math.radians(d)), math.sin(math.radians(d)); return x * c + y * s, y * c - x * s              # d degrees on by the compass
def go(x, y, g): x, y = rot(x, y, DEG[g]); o = OFF.get(g, 0.); return x + o * CAMWARD[0], y + o * CAMWARD[1]                # where a point of scene g is now
def new_ground(g): return lambda x, y: G0(*go(np.asarray(x, float), np.asarray(y, float), g))
def D(x, y, g): return float(G0(*go(x, y, g))) - float(G0(x, y))
CAMWARD = FM.polar(FM.VIEW_AZ, 1.); OFF = dict(car=4.6, riders=4.4, bear2=3.6)                            # metres nearer to the camera: out of the shade of the roots, onto the road
BAS = things.WHERE["basin"]; TOP0 = float(G0(*BAS)) + .50


# --- who: remember every body that carries a person ------------------------------------------------------------------------------------------
_init, _put, _putm = folk.Mover.__init__, folk.Mover.put, folk.Mover.put_m
def init(s, col, at): _init(s, col, at); MOV[s.e.name] = s; s.stands = None
def put(s, qs): s.stands = None if qs[1] is None else tuple(qs[1][:2]); _put(s, qs)
folk.Mover.__init__, folk.Mover.put = init, put


def plane(name, o, d, lean=True):
    """height and slope that a body built for its old place needs at the new one"""
    s = MOV.get(name)
    if s is not None: x, y = s.stands or s.at
    else:
        if "hs_at" not in o: b = np.array([list(o.matrix_basis @ Vector(q)) for q in o.bound_box]).mean(0); o["hs_at"] = [float(b[0]), float(b[1])]
        x, y = o["hs_at"]
    z = D(x, y, d); gx, gy = ((D(x + .8, y, d) - D(x - .8, y, d)) / 1.6, (D(x, y + .8, d) - D(x, y - .8, d)) / 1.6) if lean else (0., 0.); return z, gx, gy, x, y


def turn(label, d, how):                                                          # d = name of the scene in DEG
    """sets the turned place of all objects of a scene"""
    R = Matrix.Translation((*(CAMWARD * OFF.get(d, 0.)), 0.)) @ Matrix.Rotation(math.radians(-DEG[d]), 4, "Z") if d else Matrix()
    for n in LAB.get(label, ()):
        o = bpy.data.objects.get(n)
        if o is None: continue
        if how is None: o.matrix_parent_inverse = Matrix(); continue
        z, gx, gy, x, y = how(n, o, d); S = Matrix(((1, 0, 0, 0), (0, 1, 0, 0), (gx, gy, 1, z - gx * x - gy * y), (0, 0, 0, 1))); o.matrix_parent_inverse = R @ S


FLAT = lambda n, o, d: (0., 0., 0., 0., 0.)
def OWN(n, o, d): return plane(n, o, d)
def CAMP(n, o, d):
    """two women work on the stone and are as high as the stone is there; everybody else follows the ground"""
    z, gx, gy, x, y = plane(n, o, d); w = 1 - sm(1.5, 2.5, math.hypot(x - BAS[0], y - BAS[1]))
    if not n.startswith(("folk_camp_1", "folk_camp_2", "folkp_b")): w = 0.
    return z * (1 - w) + D(*BAS, d) * w, gx * (1 - w), gy * (1 - w), x, y
def SAW(n, o, d):
    """both men, the saw and the log lie on one slope: hands stay at the saw, feet on the ground"""
    x, y = things.WHERE["saw"]; return D(x, y, d), (D(x + 1.5, y, d) - D(x - 1.5, y, d)) / 3., (D(x, y + 1.5, d) - D(x, y - 1.5, d)) / 3., x, y


# --- 1905: eight people stand on the road before the fence, round which they come -------------------------------------------------------------------------------
STAND = 9.35
def roots(t):
    on = 26.95 <= t <= 28.75; c = folk.show("folk_y1905", on)
    if c is None or not on: return
    if "y05" not in folk._c:
        P = np.load(folk.SHARE + "folk_y1905_path.npz"); folk._c["y05"] = {}
        for k in folk.Y05:
            q = bpy.data.collections.get(f"folk_y1905_{k}")
            if q:
                h = ground.height; ground.height = G0; w = folk._c["y05"][k] = folk.Walker(q, q["at"], q["az"]); ground.height = h; w.g0 = float(q["z"]); Z = P[str(k)]; r = np.hypot(Z[:, 1], Z[:, 2]); off = STAND + (.25, -.35, .1, .3, -.2, .15, -.1, .0)[k - 1] - float(np.hypot(*w.at)); w.path = np.c_[Z[:, 1:3] * ((r + off) / r)[:, None], Z[:, 4]]
    for k, w in folk._c["y05"].items():
        a, b, c_, e, off = folk.Y05[k]; Z = w.path; L = float(np.linalg.norm(np.diff(Z[:, :2], axis=0), axis=1).sum())
        def far(s): u = (s - a) / (b - a) if s < 27.95 else (e - s) / (e - c_); return float(1 - np.clip(u, 0, 1)) ** 1.7
        at = lambda u: np.array([float(np.interp(u, Z[:, 2], Z[:, i])) for i in (0, 1)]); us = [far(s) for s in (t - folk.H, t, t + folk.H)]; w.col.hide_render = us[1] >= 1
        if us[1] >= 1: continue
        P = [at(u) for u in us]; d = at(min(1, us[1] + .02)) - at(max(0, us[1] - .02)); d = d / (np.linalg.norm(d) + 1e-9); d = d if t > 27.95 else -d; q_ = -((math.atan2(*d) - math.atan2(*w.f) + math.pi) % (2 * math.pi) - math.pi)
        w.put([(*p, q_ * float(folk.ss(.02, .22, u)), 0.) for p, u in zip(P, us)]); q = q_ * float(folk.ss(.02, .22, us[1]))
        if max(us) < 1e-4: w.step(None, None, None); continue
        w.step(us[1] * L, np.array([[math.cos(-q), -math.sin(-q)], [math.sin(-q), math.cos(-q)]]) @ d, abs(us[2] - us[0]) / 2 * L)


# --- the camps: the pestle belongs to the stone at its new place, the people are still worked out at the old one ------------------------------------
_push = beasts.push; beasts.push = lambda t: (lambda c, m: (c + FM.SHIFT, m))(*_push(t))                     # the young tree gives way to where the bear now goes
_pestle = folk_camp.pestle
def pestle(t, H):
    h, s = ground.height, things.SLAB_TOP; ground.height = new_ground("camp"); things.SLAB_TOP = TOP0 + D(*BAS, "camp")
    try: _pestle(t, H)
    finally: ground.height, things.SLAB_TOP = h, s
folk_camp.pestle = pestle


def saw_things(t):
    things.saw(t)
def hearth(t):
    if not 17.9 < t < 20.2: h = bpy.data.objects.get("hs_hearth"); h and setattr(h, "hide_render", True); return
    if "hs_hearth" not in bpy.data.objects: relics.hearth()
    bpy.data.objects["hs_hearth"].hide_render = False
def shelter(t): things.shelter(t) if t > 18.02 else things.show("shelter", None, None)          # not while the last fires pass
def slab(t):
    things.slab(t) if t > 8.4 else things.show("slab", None, None); o = bpy.data.objects.get("trunk_thing_pestle")
    if o: o.hide_render = t < 18.15                                           # the pestle comes with the people of 1400
def water(t): things.basin_water(things.water_level(t) if 22. < t < 26. else 0.)
def sawyers(t):
    TH = folk_work.TH
    if TH is None: return
    there = os.path.exists(folk_work.SHARE + "folk_saw.blend"); first = there and not TH.HELD; TH.HELD = there
    if first and TH.T_SAW[0] <= t <= TH.T_SAW[3]: TH.saw(t)
    folk_work.saw(t)


# the crew of 2019 comes a quarter of a second later than it was built (35.28, not 35.00): their torches flared up in the needles of the limb of 2006, and it looked as if that limb burned
_late, _burn, _wicks = lambda t: 35. + (t - 35.28) * 1.95 / 1.67 if t >= 35.28 else 0., folk_work.burn, folk_work.wicks
folk_work.burn = lambda t: _burn(_late(t)); folk_work.wicks = lambda t: _wicks(_late(t))
DEG = dict(camp=-55., cattle=-89., colony=155., wagon=115., y1905=100., car=98., riders=103., bear1=FM.SHIFT, bear2=80., here=0.)
#        what, scene (degrees), True = works itself out on the new ground, how the rest is moved, label for the melting, windows: starts to come, is there, starts to go, is gone
PLAY = [(slab, "camp", 1, FLAT, "slab", [(8.4, 9.9, 99., 99.)]), (water, "camp", 1, FLAT, "slab", None), (shelter, "camp", 1, FLAT, "shelter", [(18.02, 18.45, 20.75, 21.56)]), (hearth, "camp", 1, FLAT, "hearth", [(17.9, 18.25, 19.85, 20.2)]),
        (things.pile, "colony", 1, FLAT, "pile", None), (things.cabin, "colony", 1, FLAT, "cabin", None), (saw_things, "colony", 0, SAW, "saw", [(24.56, 24.74, 25.66, 25.90)]), (sawyers, "colony", 0, SAW, "saw", None),
        (things.wagon, "wagon", 1, FLAT, "wagon", [(25.50, 25.86, 26.62, 27.00)]), (folk.wagon, "wagon", 1, FLAT, "wagon", None), (things.fence, "here", 0, None, "fence", None), (roots, "y1905", 1, FLAT, "y1905", None),
        (things.car, "car", 1, FLAT, "car", [(28.36, 28.62, 29.98, 30.28)]), (folk.car, "car", 1, FLAT, "car", None), (folk.riders, "riders", 0, OWN, "riders", [(29.70, 29.95, 31.85, 32.25)]), (things.rail, "here", 0, None, "rail", None),
        (folk_camp.film, "camp", 0, CAMP, "camp", None), (folk.crew, "here", 0, None, "crew", None), (folk_work.burn, "here", 0, None, "burn", [(35.28, 35.46, 36.74, 36.95)]), (folk_climb.film, "here", 0, None, "climb", None),
        (beasts.bear, "bear", 1, FLAT, "bear", [(31.76, 31.98, 32.60, 32.88)]), (beasts.herd, "cattle", 1, FLAT, "herd", [(21.72, 21.90, 22.40, 22.59)]), (beasts.dust, "cattle", 1, FLAT, "dust", None)]
for *_, l, w in PLAY:
    if w: WIN[l] = w
for g, T in folk_camp.SHOWS.items():
    for k, v in T.items(): WIN[f"folk_{g}_{k}"] = [(x["a"], x["a"] + .16, x["e"] - .16, x["e"]) for x in v]
for k, v in folk.CREW.items(): WIN[f"folk_2021_{k}"] = [(v[0], v[0] + .15, v[3] - .15, v[3])]
for k, v in folk.Y05.items(): WIN[f"folk_y1905_{k}"] = [(v[0], v[0] + .14, v[3] - .14, v[3])]


def there(l, t):
    """0 = gone, 1 = quite there; None = this one does not melt"""
    if l not in WIN: return None
    if not any(a <= t <= d for a, b, c, d in WIN[l]) and any(a - .12 < t < a or d < t < d + .12 for a, b, c, d in WIN[l]): return 0.          # right outside its time it is gone, even if its own module still shows it (the cattle flashed up for one picture at 22.60 s)
    return max((sm(a, b, t) * (1 - sm(c, d, t) if d < 99 else 1.) for a, b, c, d in WIN[l]), default=1.) if any(a <= t <= d for a, b, c, d in WIN[l]) else 1.


MATS = {}
def melting(m, on):
    """between output and surface of a material: a share that lets the light through, as much as the object is `hs_gone`. Only linked while something melts, it costs time"""
    if m is None or not m.node_tree: return
    if m.name not in MATS:
        nt = m.node_tree; out = next((x for x in nt.nodes if x.type == "OUTPUT_MATERIAL" and x.is_active_output), None)
        if out is None or not out.inputs[0].links: MATS[m.name] = None; return
        s = out.inputs[0].links[0].from_socket; x = nt.nodes.new("ShaderNodeMixShader"); a = nt.nodes.new("ShaderNodeAttribute"); a.attribute_type = "OBJECT"; a.attribute_name = "hs_gone"; tr = nt.nodes.new("ShaderNodeBsdfTransparent"); nt.links.new(a.outputs["Fac"], x.inputs[0]); nt.links.new(s, x.inputs[1]); nt.links.new(tr.outputs[0], x.inputs[2]); MATS[m.name] = [out, s, x, False]
    q = MATS[m.name]
    if not q or q[3] == on: return
    out, _, x, _ = q; nt = m.node_tree; q[3] = on                            # snow may have been laid over the surface since the last time (weather.snowable). To put back the surface of the first time took it off again: a bark house without snow, in every program that began while the house was coming
    if on:
        now = out.inputs[0].links[0].from_socket
        if now != x.outputs[0]: nt.links.new(now, x.inputs[1]); nt.links.new(x.outputs[0], out.inputs[0])
    else:
        s = x.inputs[1].links[0].from_socket
        for k in [l.to_socket for l in x.outputs[0].links]: nt.links.new(s, k)


def family(o): return [o, *o.children_recursive]
def melt(t):
    want = {}
    for l, names in LAB.items():
        for n in names:
            o = bpy.data.objects.get(n)
            if o is None: continue
            k = there(n[:-5] if n.endswith("_move") else n, t); k = there(l, t) if k is None else k
            if k is None: continue
            for q in family(o):
                if q.type == "EMPTY": continue
                g = round(1 - k, 3)
                if abs(q.get("hs_gone", 0.) - g) > 1e-6: q["hs_gone"] = g; q.update_tag()
                if 0 < g < 1 or g == 1: want.update({s.material.name: s.material for s in q.material_slots if s.material})
    for n in set(want) | {n for n, q in MATS.items() if q and q[3]}: melting(want.get(n) or bpy.data.materials.get(n), n in want)
    C = bpy.context.scene.cycles; C.transparent_max_bounces = 48 if want else 16; return len(want)


def film(t):
    global AX
    if AX is None: AX = bpy.data.objects.new("hs_stage", None); bpy.context.scene.collection.objects.link(AX); AX.hide_render = True
    old = set(bpy.data.objects.keys()); beasts._c["eye"] = lambda q: (lambda p, d: (*rot(p[0], p[1], -d), p[2] - 0.))(FM.view(q)[0], DEG["cattle"])
    for l in LAB: turn(l, None, None)
    for f, g, own, how, l, _ in PLAY:
        d = ("bear1" if t < 20 else "bear2") if g == "bear" else g
        if own: ground.height = new_ground(d); things.SLAB_TOP = TOP0 + D(*BAS, d)
        else: ground.height = G0; things.SLAB_TOP = TOP0
        try: f(t)
        except Exception as e: import traceback; print("trouble in", l, "at", t, repr(e)[:300]); traceback.print_exc()
        finally: ground.height = G0
        now = set(bpy.data.objects.keys())
        if now != old:
            for n in sorted(now - old):
                o = bpy.data.objects[n]
                if o.parent is None and o.name != "hs_stage": LAB.setdefault("car" if n.startswith("car_") else l, []).append(n); o.parent = AX if how else None      # the wagon's file brings the car along
            old = now
    done = set()
    for f, g, own, how, l, _ in PLAY:
        if how and l not in done: turn(l, ("bear1" if t < 20 else "bear2") if g == "bear" else g, how); done.add(l)
    n = melt(t)
    if SAY: bpy.context.view_layer.update(); say(t, n)


def say(t, n):
    for l, names in LAB.items():
        for m in names:
            V = []
            for o in family(bpy.data.objects[m]):
                if o.type in ("EMPTY",) or o.hide_render or any(c.hide_render for c in o.users_collection): continue
                V += [list(o.matrix_world @ Vector(q)) for q in o.bound_box]
            if V: V = np.array(V); c = V.mean(0); print(f"STAGE {t:g} {l} {m} az{math.degrees(math.atan2(c[0], c[1])) % 360:.0f} r{math.hypot(c[0], c[1]):.1f} foot{V[:, 2].min() - float(G0(c[0], c[1])):+.2f} high{V[:, 2].max() - V[:, 2].min():.1f} gone{bpy.data.objects[m].get('hs_gone', 0) if bpy.data.objects[m].type != 'EMPTY' else next((q.get('hs_gone', 0) for q in family(bpy.data.objects[m]) if q.type != 'EMPTY'), 0)}")
