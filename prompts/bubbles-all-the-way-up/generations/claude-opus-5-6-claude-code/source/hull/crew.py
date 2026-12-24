"""One mechanic on the girder behind the shoulder, about 50 m from the camera of still 4, 80 to 90 pixels high. He faces away from the sun (-x) and lights the open box with a hand lamp.
Own axes while modelling: x = to the sun, y = away from the camera, z = up from the girder; PLACE sets him in the world."""
import bpy, math, numpy as np
from mathutils import Vector
from parts import *
from skin import material, painted, soft_step, bump
PLACE = np.array((-19.6, 16.75, 13.62)); FACE = math.radians(50); SPIN = np.array(((math.cos(FACE), -math.sin(FACE), 0), (math.sin(FACE), math.cos(FACE), 0), (0, 0, 1)))      # 50 degrees: three quarters to the camera

def limb(pts, r, fold=.055, deep=.09, n=20, seed=0):
    """a sleeve or trouser leg: fat tube with soft rings of folds, tighter at the bends"""
    P = soft(pts, .12, 6); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; s = np.linspace(0, L[-1], 60); Q = np.stack([np.interp(s, L, P[:, i]) for i in range(3)], 1); q = np.random.default_rng(seed); R = np.interp(s, np.linspace(0, L[-1], len(r)), r); w = np.interp(s, np.linspace(0, L[-1], 9), q.uniform(.3, 1.3, 9)); return tube(Q, R * (1 + deep * w * np.sin(s / fold * 2 * math.pi + 2 * np.sin(s * 9))), n)
def blob(c, r, n=24): v, f, e = lathe([(max(1e-4, math.cos(t)), math.sin(t)) for t in np.linspace(-math.pi / 2, math.pi / 2, 14)], n, rub=9.); return v * np.asarray(r, float) + np.asarray(c, float), f, e
def tip(p, c, deg):
    """lean forward (to -x) round the point c"""
    a = math.radians(-deg); v = np.asarray(p[0], float) - c; return np.stack([v[:, 0] * math.cos(a) + v[:, 2] * math.sin(a), v[:, 1], -v[:, 0] * math.sin(a) + v[:, 2] * math.cos(a)], 1) + c, p[1], p[2]

def build(C, M):
    suit, hard, dark, steel = Bag(), Bag(), Bag(), Bag(); hip = np.array((.12, 0, .80)); up = lambda p: tip(p, hip, 17)
    # body
    suit.add(up(blob((.12, 0, .86), (.205, .235, .19)))); suit.add(up(blob((.11, 0, 1.12), (.215, .265, .29)))); suit.add(up(blob((.10, 0, 1.36), (.17, .25, .12))))
    j = lambda x, y, z: up((np.array([[x, y, z]]), [], 0.))[0][0]; sh = [j(.10, s * .27, 1.33) for s in (-1, 1)]
    hands = [np.array((-.86, -.14, .97)), np.array((-.74, .24, 1.20))]; elbow = [np.array((-.36, -.42, 1.00)), np.array((-.36, .46, 1.10))]
    for k in (0, 1): suit.add(limb([sh[k], elbow[k], hands[k]], (.118, .112, .100, .096, .086, .070), seed=k)); hard.add(blob(hands[k] + (-.045, 0, 0), (.075, .052, .055))); hard.add(blob(hands[k] + (.03, 0, .0), (.045, .066, .066)))
    for k, (kn, an) in enumerate((((-.17, -.20, .50), (.16, -.17, .13)), ((-.06, .20, .46), (.30, .17, .15)))): suit.add(limb([hip + (0, (-.12, .12)[k], -.02), kn, an], (.150, .142, .125, .118, .105, .098), fold=.065, seed=5 + k)); a = np.array(an); hard.add(blob(a + (-.05, 0, -.055), (.155, .066, .075))); hard.add(blob(a + (0, 0, .03), (.088, .080, .06)))
    # helmet, pack, hoses, belt
    H = j(.05, 0, 1.58); hard.add(up(blob((.06, 0, 1.585), (.165, .165, .175)))); hard.add(up(lathe([(.150, 0), (.172, .01), (.172, .04), (.150, .05)], 32, rub=.004)[0:3] and move(lathe([(.150, 0), (.172, .01), (.172, .04), (.150, .05)], 32, rub=.004), (.08, 0, 1.42)))); vis = up(blob((-.012, 0, 1.59), (.128, .138, .118)))
    pack = box(.27, .56, .80, .05); hard.add(up(move(pack, (.39, 0, .90))), tone=-.3); hard.add(up(move(box(.16, .44, .20, .03), (.37, 0, 1.70))), tone=.2); hard.add(up(move(box(.10, .30, .24, .03), (.55, 0, 1.0))), tone=-.6); suit.add(up(lathe([(.232, .80), (.250, .82), (.250, .87), (.232, .89)], 32, rub=.004)))
    for s in (-1, 1): dark.add(tube(soft([j(.36, s * .2, 1.60), j(.20, s * .30, 1.66), j(-.04, s * .20, 1.44), j(-.10, s * .10, 1.22)], .12, 6), .018, 10))
    hard.add(up(move(box(.09, .26, .20, .02), (-.14, 0, 1.12))), tone=-.5)
    for z, x, y in ((.70, .30, -.28), (.66, .14, -.31), (.70, .02, .28)): dark.add(tube([(x, y, z + .14), (x + .02, y * 1.05, z - .16)], .022, 8)); steel.add(blob((x + .02, y * 1.05, z - .19), (.035, .02, .06)))
    steel.add(move(box(1.05, 1.15, .035, .01), (-1.12, .02, -.015))); [steel.add(tube([(-1.55, y, -.01), (-.35, y + .5, -.5)], .03, 8)) for y in (-.45, .45)]
    # foot plate, open box with lid, hand lamp on a bent arm, what is inside
    steel.add(move(box(.62, .62, .03, .006), (.16, 0, .0))); hard.add(move(box(.62, .92, .74, .03), (-1.26, .02, .02)), tone=-.55); dark.add(move(box(.50, .80, .01, .002), (-1.26, .02, .757))); lid = move(box(.60, .90, .035, .012), (0, .45, 0)); lid = move(lid, (-1.60, .02 - .45, .78), 0, tilt=rot("z", -100)); hard.add(lid, tone=.2)
    q = np.random.default_rng(2)
    for k in range(14): p = q.uniform((-1.46, -.32, .77), (-1.06, .36, .80)); steel.add(move(box(q.uniform(.05, .14), q.uniform(.05, .16), q.uniform(.03, .10), .006), p), tone=q.normal(0, .7))
    for k in range(7): p = q.uniform((-1.46, -.3, .80), (-1.1, .34, .84)); e = q.uniform((-1.46, -.3, .80), (-1.1, .34, .84)); dark.add(tube(soft([p, (p + e) / 2 + (0, 0, .13 + .1 * q.random()), e], .1, 6), .009, 6))
    L = np.array((-1.10, .36, 1.24)); steel.add(tube(soft([(-1.00, .49, .70), (-.98, .52, 1.12), (-1.02, .47, 1.33), L], .12, 7), .011, 8)); d = np.array((-1.30, -.06, .80)) - L; d /= np.linalg.norm(d); hard.add(tube([L - d * .07, L + d * .02, L + d * .06, L + d * .065], (.030, .034, .055, .052), 16), tone=-.8)
    # one loose hand tool on its string, a tool bag, his short safety line
    dark.add(tube(soft([j(.10, -.24, .84), (.15, -.62, .62), (-.20, -.75, .35), (-.25, -.66, .02)], .25, 8), .010, 8)); steel.add(tube([(.66, -.52, .62), (.80, -.60, .74)], .016, 8)); dark.add(tube(soft([(.66, -.52, .62), (.45, -.50, .52), j(.12, -.24, .86)], .1, 6), .004, 6)); suit.add(blob((.52, -.30, .22), (.16, .11, .17)))
    lay = lambda v: v @ SPIN.T + PLACE
    m, g = material("suit"); p = g.coord(); a, _ = g.noise(p, 2.6, 6, .62); b, _ = g.noise(p, 26., 5, .6); lo = g.m("SUBTRACT", g.sep(p)[2], float(PLACE[2])); dirt = g.m("MULTIPLY", soft_step(g, g.m("ADD", g.m("ADD", a, g.m("MULTIPLY", b, .3)), g.m("MULTIPLY", lo, -.10)), .45, .82), .75); c = g.mix(dirt, (.200, .196, .180), (.060, .054, .045)); g.out(g.shader("ShaderNodeBsdfPrincipled", Base_Color=c, Roughness=.85, Sheen_Weight=.15, Normal=bump(g, b, .006, .6)))
    o = suit.mesh("mechanic_suit", m, C, lay); r = o.modifiers.new("r", "REMESH"); r.mode = "VOXEL"; r.voxel_size = .013; r.use_smooth_shade = True; bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = me; me.materials.clear(); me.materials.append(m)
    hard.mesh("mechanic_hard", M["fwhite"], C, lay); dark.mesh("mechanic_dark", M["dark"], C, lay); steel.mesh("mechanic_tools", M["steel"], C, lay)
    v = Bag(); v.add(vis); m, g = material("visor"); g.out(g.shader("ShaderNodeBsdfPrincipled", Base_Color=(.30, .20, .09), Metallic=.9, Roughness=.09)); v.mesh("mechanic_visor", m, C, lay)
    # the lamp in his hand: real light, belongs to the asset
    l = bpy.data.lights.new("hand_lamp", "SPOT"); l.energy = 34.; l.color = (1., .90, .74); l.spot_size = math.radians(96); l.spot_blend = .6; l.shadow_soft_size = .035; o = bpy.data.objects.new("hand_lamp", l); C.objects.link(o); o.location = Vector(lay(L + d * .075)); o.rotation_euler = Vector(SPIN @ d).to_track_quat("-Z", "Y").to_euler()
    m, g = material("lamp_face"); e = g.add("ShaderNodeEmission"); e.inputs[0].default_value = (1., .90, .74, 1); e.inputs[1].default_value = 25.; g.out(e.outputs[0]); m.cycles.emission_sampling = "NONE"; f = Bag(); f.add(blob(L + d * .066, (.040, .040, .030), 16)); f.mesh("mechanic_lamp", m, C, lay)
    # the long line from the airlock: floats in slow curves over the hull, there is nothing to pull it straight
    P = [bend(np.array([[x, z, h]]))[0] for x, z, h in ((4.55, 1.62, 1.40), (4.0, 1.95, 1.15), (2.6, 2.3, .70), (.6, 3.0, .85), (-1.6, 3.5, .60), (-4., 5., .80), (-6.6, 7., 1.3))] + [np.array(q) for q in ((-9.8, 8.8, 7.6), (-13.2, 12.0, 11.2), (-16.3, 14.6, 13.7), (-18.2, 15.6, 14.0))] + [lay(j(.20, -.24, .84))]
    P = np.array(P); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; s = np.linspace(0, L[-1], 700); Q = np.stack([np.interp(s, L, P[:, i]) for i in range(3)], 1); k = np.exp(-np.linspace(-2.2, 2.2, 61) ** 2); k /= k.sum(); w_ = np.minimum(1, np.minimum(s, L[-1] - s) / 1.6)[:, None]; Q = Q * (1 - w_) + w_ * np.stack([np.convolve(np.pad(Q[:, i], 30, "edge"), k, "valid") for i in range(3)], 1); w = Bag(); w.add(tube(Q, .0085, 8)); m = painted("tether", (.30, .275, .225), wear=.0, dust=.4, rough=.8); w.mesh("tether", m, C, as_is)
