"""Builds assets/plants.blend and plants/list.md.  python tools/blend.py --who plants --sec 600 plants/build.py -- [kinds ...]     (no kinds = all of them)

One collection per kind and level, called kind_level, for example knee_half. In it the shapes in order, so number n of a sorted collection is variant n:
  near    knee_near_03 with shape keys o100 (as built) o075 o050 o025 o000; clencher_near_03 with shape keys c02 .. c10 (0 open .. 1 shut); clencher_lite_03 the same with the points of the half level
  half    the same plants with about a tenth of the triangles, open; clenchers from here on in three resting poses: _c00 open, _c02, _c04 half shut
  mid,far sails once for every opening: knee_mid_03_o000 .. o100, so number = variant * 5 + step
Horns: 00..05 singles with their own foot, 06 the broken one, 07..12 the singles again without a foot and 13..15 the woody bases, for the ready clusters.
Scribes: the canes; what hangs from them is a kind of its own, bob, numbered as in scribe.BOBS, so that it can swing about its upper end.
Beards: a child collection for each curtain with its threads, drops, beads and wood.
Materials in the file are only named stand-ins. plants/api.py puts the finished ones on when it loads, so they always match src/slowlight.py."""
import sys, pathlib, time, json; ROOT = pathlib.Path(__file__).resolve().parent.parent; sys.path[:0] = [str(ROOT), str(ROOT / "src")]
import bpy, numpy as np
from plants import geo, sail, clencher, horn, extra, beard, litter, scribe
from plants.mats import SETS
FILE = ROOT / "assets" / "plants.blend"; STATS = ROOT / "plants" / "cache" / "list.json"; OPEN = (0, .25, .5, .75, 1); REST = (0, .2, .45); want = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
KINDS = ["knee", "tall", "clencher", "horn", "beard", "trembler", "tuner", "jack", "litter", "scribe"]; want = want or KINDS; T0 = time.time()
if FILE.exists() and set(want) != set(KINDS): bpy.ops.wm.open_mainfile(filepath=str(FILE))
else: bpy.ops.wm.read_factory_settings(use_empty=True)
stats = json.loads(STATS.read_text()) if STATS.exists() else {}
SHOW = {"front": (.03, .02, .03), "back": (.42, .46, .5), "rim": (.4, .36, .3), "stalk": (.11, .075, .055), "finger": (.2, .08, .04), "outside": (.5, .43, .34), "inside": (.12, .08, .06), "wood": (.09, .06, .045), "stone": (.36, .3, .24), "ice": (.8, .86, .9), "thread": (.7, .72, .74)}
def stub(name, far):
    key = f"plant {name}{' far' if far else ''}"
    if key in bpy.data.materials: return bpy.data.materials[key]
    m = bpy.data.materials.new(key); m.use_nodes = True; c = SHOW.get(name.split()[-1], (.2, .15, .11)); m.diffuse_color = (*c, 1); m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*c, 1); m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = .8; m.use_fake_user = True; return m
def coll(name, parent=None):
    c = bpy.data.collections.get(name)
    if c:
        for q in list(c.children): [bpy.data.objects.remove(o) for o in list(q.objects)]; bpy.data.collections.remove(q)
        for o in list(c.objects): bpy.data.objects.remove(o)
        bpy.data.collections.remove(c)
    c = bpy.data.collections.new(name); (parent.children if parent else bpy.context.scene.collection.children).link(c); return c
SETOF = dict(knee="sail")
def add(c, kind, level, name, m, keys=None):
    far = level in ("mid", "far"); mt = [stub(n, far) for n in SETS[SETOF.get(kind, kind)]]; mt = mt[:max(int(m.mat.max()) + 1, 1)]; r = geo.to_blender(m, name, mt, keys, uv=not far); o = r if isinstance(r, bpy.types.Object) else bpy.data.objects.new(name, r)
    if isinstance(r, bpy.types.Object): o.data.name = name
    c.objects.link(o); lo, hi = m.size; note(kind, level, name, len(m.t), float(hi[2]), float(np.percentile(np.hypot(m.v[:, 0], m.v[:, 1]), 99))); return o
def note(kind, level, name, tris, height, radius): stats.setdefault(kind, {}).setdefault(level, {})[name] = [tris, round(height, 3), round(radius, 3)]
def say(what): print(f"{what}  {time.time() - T0:.0f} s", flush=True)

for kind in want: stats.pop(kind, None)
for kind, plants in (("knee", sail.KNEE), ("tall", sail.TALL)):
    if kind not in want: continue
    c = coll(f"{kind}_near")
    for i, p in enumerate(plants):
        m = sail.sail(p, 1.0, sail.NEAR); keys = {f"o{round(o * 100):03d}": sail.sail(p, o, sail.NEAR).v for o in OPEN[3::-1]}; add(c, kind, "near", f"{kind}_near_{i:02d}", m, keys)
    c = coll(f"{kind}_half"); [add(c, kind, "half", f"{kind}_half_{i:02d}", sail.sail(p, 1.0, sail.HALF)) for i, p in enumerate(plants)]
    for level, q in (("mid", sail.MID), ("far", sail.FAR)): c = coll(f"{kind}_{level}"); [add(c, kind, level, f"{kind}_{level}_{i:02d}_o{round(o * 100):03d}", sail.sail(p, o, q)) for i, p in enumerate(plants) for o in OPEN]
    say(kind)
if "clencher" in want:
    c = coll("clencher_near")
    for i in range(clencher.COUNT): add(c, "clencher", "near", f"clencher_near_{i:02d}", clencher.clencher(i, 0), {f"c{round(s * 10):02d}": clencher.clencher(i, s).v for s in (.2, .4, .6, .8, 1.0)})
    c = coll("clencher_lite"); [add(c, "clencher", "lite", f"clencher_lite_{i:02d}", clencher.clencher(i, 0, clencher.HALF), {f"c{round(s * 10):02d}": clencher.clencher(i, s, clencher.HALF).v for s in (.2, .4, .6, .8, 1.0)}) for i in range(clencher.COUNT)]          # the half level, able to move
    for level in ("half", "mid", "far"): c = coll(f"clencher_{level}"); [add(c, "clencher", level, f"clencher_{level}_{i:02d}_c{round(s * 10):02d}", clencher.clencher(i, s, getattr(clencher, level.upper()))) for i in range(clencher.COUNT) for s in REST]
    say("clencher")
if "horn" in want:
    for level in ("near", "half", "mid"):
        c = coll(f"horn_{level}"); q = getattr(horn, level.upper())
        for i in range(6): add(c, "horn", level, f"horn_{level}_{i:02d}", horn.horn(i, q))
        add(c, "horn", level, f"horn_{level}_06", horn.broken(q))
        for i in range(6): add(c, "horn", level, f"horn_{level}_{7 + i:02d}", horn.horn(i, q, foot=False))
        for j in range(3): add(c, "horn", level, f"horn_{level}_{13 + j:02d}", horn.cluster(j, q)[1])
    say("horn")
for kind in ("trembler", "tuner", "jack"):
    if kind not in want: continue
    n = len(dict(trembler=extra.TREMBLERS, tuner=extra.TUNERS, jack=extra.JACKS)[kind])
    for level in ("near", "mid", "far"): c = coll(f"{kind}_{level}"); [add(c, kind, level, f"{kind}_{level}_{i:02d}", getattr(extra, kind)(i, getattr(extra, level.upper()))) for i in range(n)]
    say(kind)
if "scribe" in want:
    for level in ("near", "half", "mid", "far"):
        q = getattr(scribe, level.upper()); c = coll(f"scribe_{level}"); [add(c, "scribe", level, f"scribe_{level}_{i:02d}", scribe.scribe(i, q)) for i in range(len(scribe.SCRIBES))]
        c = coll(f"bob_{level}"); [add(c, "bob", level, f"bob_{level}_{k:02d}", scribe.bob(k, q)) for k in range(len(scribe.BOBS))]
    say("scribe")
if "litter" in want:
    for level in ("near", "mid"): c = coll(f"litter_{level}"); [add(c, "litter", level, f"litter_{level}_{i:02d}", litter.litter(i, getattr(litter, level.upper()))) for i in range(len(litter.PIECES))]
    say("litter")
if "beard" in want:
    for level in ("near", "mid"):
        c = coll(f"beard_{level}"); far = level == "mid"; mt = dict(thread=stub("beard thread", far), drop=stub("beard drop", False), wood=stub("beard wood", far))
        for i in range(4):
            q = coll(f"beard_{level}_{i:02d}", c); b = beard.beard(i, getattr(beard, level.upper())); [q.objects.link(o) for o in beard.to_blender(b, f"beard_{level}_{i:02d}", mt)]; p = b["strands"][0]; note("beard", level, f"beard_{level}_{i:02d}", int(len(b["strands"][1])), float(-p[:, 2].min()), 1.0)
        c = coll(f"tuft_{level}")
        for i in range(len(beard.TUFTS)):
            q = coll(f"tuft_{level}_{i:02d}", c); b = beard.tuft(i, getattr(beard, level.upper())); [q.objects.link(o) for o in beard.to_blender(b, f"tuft_{level}_{i:02d}", mt)]; p = b["strands"][0]; note("tuft", level, f"tuft_{level}_{i:02d}", int(len(b["strands"][1])), float(-p[:, 2].min()), .15)
    say("beard")
for g in (bpy.data.meshes, bpy.data.hair_curves, bpy.data.pointclouds): [g.remove(d) for d in list(g) if not d.users]
FILE.parent.mkdir(exist_ok=True); bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=str(FILE), compress=True); STATS.write_text(json.dumps(stats, indent=0)); say(f"{FILE.name} {FILE.stat().st_size / 2**20:.0f} MB")
GROWS = dict(knee=("Knee-high sails", "on the stone borders of the rings, all facing the sun; thick and tall in the groves, thin and young between them"), tall=("Tall sails", "single or in twos and threes on the floor and the lower steps; 4 is the hero's, half eaten, 5 broken, 6 stripped"), clencher=("Clenchers", "a carpet on the stones of the rings and round the feet of the sails, some at the pool rim"),
    horn=("Horns", "on edges, mouths to the mountains. 00-05 single, 06 broken, 07-12 the singles without a foot, 13-15 the bases of the ready clusters"), trembler=("Tremblers", "on bare clay inside the rings, near our way"), tuner=("Tuners", "beside the tracks"), jack=("Jacks", "among stones they can lift"), scribe=("Scribes", "rooted in the stones at the edge of a ring, bent over the bare clay inside"), bob=("Balls of the scribes", "hung from the ends of the canes, origin at the top"),
    tuft=("Beard tufts", "under the lip of the ledge and the spur, thickest at the gap (threads instead of triangles)"), beard=("Beard curtains", "2 m wide, not used in the placement any more (threads instead of triangles)"), litter=("Litter", "under everything, and what the giants trod on"))
L_ = ["# Plants: every shape in assets/plants.blend", "", "Written by plants/build.py. Heights and radii in metres at size 1. Collections are called kind_level, shapes kind_level_number.", ""]
for k, q in stats.items():
    lv = [x for x in ("near", "half", "mid", "far") if x in q]; n, where = GROWS.get(k, (k, "")); L_ += [f"## {n} (`{k}`)", "", f"Grow {where}.", "", "| shape | height | radius | " + " | ".join(lv) + " |", "|" + "---|" * (3 + len(lv))]
    num = lambda x: x.split("_")[2]; first = {num(x): v for x, v in q[lv[0]].items()}
    for i, v in first.items(): L_.append(f"| {i} | {v[1]:.2f} | {v[2]:.2f} | " + " | ".join(str(next((w[0] for x, w in q[l].items() if num(x) == i), "-")) for l in lv) + " |")
    L_.append("")
(ROOT / "plants" / "list.md").write_text("\n".join(L_), encoding="utf-8")
near = sum(v[0] for k, q in stats.items() if k not in ("beard", "tuft") for v in q.get("near", {}).values()); print("near triangles in all", near, {k: sum(v[0] for v in q.get("near", {}).values()) for k, q in stats.items()})
