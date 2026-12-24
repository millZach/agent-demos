"""The round window: assets/window.blend, collection `window`. b cpu hull/window.py    (hull/tex.py first, for the glass)
Seen from both sides. From inside to outside: bolted inner ring, seal, inner sheet, spacer, outer sheet, seal, retaining ring, outer flange."""
import bpy, sys; bpy.ops.wm.read_factory_settings(use_empty=True)
from world import *
sys.path.insert(0, ROOT + "/hull")
import numpy as np
from parts import *
from skin import *
rng = np.random.default_rng(3); C = bpy.data.collections.new("window"); bpy.context.scene.collection.children.link(C)
H = lambda y: WALL_OUT - y                                   # depth y in the cabin frame -> height above the hull
steel, dark, coat = turned("win_steel"), turned("win_spacer", (.10, .098, .095), .42, .45), painted("win_coat", (.235, .232, .215), wear=.62, dust=.45, vary=.45); gum = rubber("win_rubber"); boltm = painted("win_bolts", (.27, .26, .24), metal=1., wear=.75, rough=.42, dust=.35)

# rings, as (radius, depth y)
R = lambda prof, n=256, rub=.0035: lathe([(r, H(y)) for r, y in prof], n, rub=rub, wob=.0004)
b = Bag(); b.add(R([(.640, -.500), (.640, -.601), (.6345, -.6065), (.563, -.6085), (.5605, -.6060), (.5585, -.6085), (.5560, -.600)])); b.mesh("win_flange_out", coat, C, straight)
b = Bag(); b.add(R([(.5565, -.590), (.5565, -.6225), (.5520, -.6270), (.4700, -.6285), (.4640, -.6245), (.4440, -.5800), (.4405, -.5745), (.4330, -.5715), (.4290, -.5660), (.4280, -.5550)])); b.mesh("win_retainer", steel, C, straight)
b = Bag(); b.add(R([(.4240, -.532)] + [(.4240 + .0015 * (k % 2), -.532 + .0095 * k) for k in range(1, 11)] + [(.4240, -.424)], rub=.001)); b.mesh("win_spacer", dark, C, straight)
b = Bag(); b.add(R([(.4275, -.4000), (.4275, -.3890), (.4310, -.3835), (.4400, -.3790), (.4560, -.3530), (.4615, -.3485), (.5050, -.3475), (.5105, -.3510), (.5130, -.3585), (.5200, -.3595), (.5200, -.4200)])); b.mesh("win_flange_in", steel, C, straight)
bead = lambda r, y, w, k=10: [(r + w * math.cos(a), y - w * math.sin(a)) for a in np.linspace(math.pi, 0, k)]
b = Bag(); b.add(R(bead(.4295, -.5520, .0085))); b.add(R(bead(.4295, -.4010, -.0080)[::-1])); b.mesh("win_seals", gum, C, straight)

# bolts: outside 28 on the flange and 36 small ones on the retaining ring, inside 20. Not all from the same box
def circle(bag, r, y, n, size, height, kinds, inward=False, gone=(), start=0.):
    for i in range(n):
        a = start + 2 * math.pi * i / n + rng.normal(0, .002); k = 3 if i in gone else rng.choice(len(kinds), p=kinds); s = 1. + (rng.random() < .10) * .16 + rng.normal(0, .01); p = bolt(size * s, height * (1 + .5 * (rng.random() < .15)), k); p = move(p, (0, 0, rng.uniform(0, .0006)), rng.uniform(0, 360), tilt=rot("x", rng.normal(0, 1.2)))
        if inward: p = (p[0] * (1, 1, -1), [q[:, ::-1] for q in p[1]], p[2])
        bag.add(move(p, (r * math.cos(a), r * math.sin(a), H(y))), tone=rng.normal(-.1, .5) - .7 * (rng.random() < .12))
b = Bag(); circle(b, .5995, -.6075, 28, .0125, .0100, (.80, .08, .12), gone=(17,)); circle(b, .5130, -.6278, 36, .0070, .0060, (.0, .85, .15), gone=(9, 24), start=.05); circle(b, .4835, -.3478, 20, .0080, .0055, (.0, .25, .75), True, gone=(13,), start=.11); b.mesh("win_bolts", boltm, C, straight)
# lock wire through six of the outer bolts, a grounding strap, dabs of sealing paint
b = Bag()
for i in (3, 4, 5, 20, 21): a, c = [2 * math.pi * (i + j) / 28 for j in (0, 1)]; b.add(tube(soft([(.5995 * math.cos(a) , .5995 * math.sin(a), .0355), (.6035 * math.cos((a + c) / 2), .6035 * math.sin((a + c) / 2), .0325 + .003 * rng.random()), (.5995 * math.cos(c), .5995 * math.sin(c), .0360)], .02), .0011, 6))
b.mesh("win_wire", steel, C, straight)

# the two sheets: single thin discs, no shadow, no refraction
import os
def picture(n): f = f"{ROOT}/hull/tex/{n}.png"; i = bpy.data.images.load(f) if os.path.exists(f) else None; (i.colorspace_settings.__setattr__("name", "Non-Color"), i.pack()) if i else None; return i
HAIRS = picture("glass_hair")                                              # hairlines that light up round the lamp (in the asset since 16:45 on 23 December)
for n, y, r, side in (("win_glass_out", -.5470, .4330, -1), ("win_glass_in", -.4060, .4330, 1)):
    k = 128; v = [(0, y, 0)] + [(r * math.cos(2 * math.pi * i / k), y, r * math.sin(2 * math.pi * i / k)) for i in range(k)]; me = bpy.data.meshes.new(n); me.from_pydata(v, [], [(0, 1 + i, 1 + (i + 1) % k) for i in range(k)]); me.materials.append(pane(n, side, picture("glass_out" if side < 0 else "glass_in"), HAIRS)); o = bpy.data.objects.new(n, me); C.objects.link(o); o.visible_shadow = False
print("faces:", sum(len(o.data.polygons) for o in C.objects))
f = f"{ROOT}/out/window.blend"; bpy.data.libraries.write(f, {C}, compress=True); F = f"{ROOT}/{os.environ.get('NAME', 'assets/window.blend')}"; os.replace(f, F); print("SAVED", F, os.path.getsize(F) // 1024, "KB")
