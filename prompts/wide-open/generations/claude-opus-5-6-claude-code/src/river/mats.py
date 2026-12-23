"""Surfaces of everything outside. Every solid one ends in Principled and fades into the air with distance (river_air), so no volumes are needed."""
import math
import bpy
import env
from nodes import G, X, tree

EYE, WATER = (0, .05, .82), -1.75


def air():
    """World position in. T: how much of the thing itself still reaches us, Color: the light of the air in front of it."""
    t = bpy.data.node_groups.get("river_air")
    if t:
        return t
    t, g, i, put = tree("river_air", [("Pos", "Vector")], [("T", "Float"), ("Color", "Vector")]); e = g.group(env.env()); d = i["Pos"] - EYE; dist = d.len(); hz = g.group(env.horizon(), Dir=d); x, y, z = g.sep(d); _, _, pz = g.sep(i["Pos"]); T = e["t"]
    h = (pz - WATER).max(0.0); az = g.math("ARCTAN2", x, y)
    low = g.step(.34, .74, g.noise(g.xyz(az * 7.0 + T * .012, h * .42, T * .03 + dist * .006), 1, 4, .55)); high = g.step(.40, .78, g.noise(g.xyz(az * 3.2 - T * .007 + 5.0, h * .16, T * .02 + 3.0), 1, 4, .55))
    far = g.step(26.0, 95.0, dist); mist = (low * (h * -.62).exp() * 1.15 + high * (h * -.30).exp() * .22 + (h * -.9).exp() * .22) * far * e["mist"]
    tau = dist * .00062 * e["haze"] + mist * .42; tr = (tau * -1.0).exp(); put("T", tr); put("Color", hz["Color"] * .66); t.use_fake_user = True; return t


def new(name):
    m = bpy.data.materials.new("river_" + name); m.use_nodes = True; m.node_tree.nodes.clear(); m.cycles.emission_sampling = "NONE"; return m, G(m.node_tree)


def finish(m, g, base, rough=.6, normal=None, spec=.5, sss=0, thin=False, coat=0, haze=True, sheen=0):
    b = g.node("ShaderNodeBsdfPrincipled"); o = g.node("ShaderNodeOutputMaterial"); T = 1.0
    if haze:
        a = g.group(air(), Pos=g.geo("Position")); T = a["T"]; base = base * T if isinstance(base, X) else g.vmath("SCALE", base, scale=T); g.put(b.inputs["Emission Color"], a["Color"] * (1.0 - T)); b.inputs["Emission Strength"].default_value = 1; spec = T * spec
    g.put(b.inputs["Base Color"], base); g.put(b.inputs["Roughness"], rough); g.put(b.inputs["Specular IOR Level"], spec); b.inputs["Subsurface Weight"].default_value = sss; b.inputs["Coat Weight"].default_value = coat; b.inputs["Coat Roughness"].default_value = .15; b.inputs["Sheen Weight"].default_value = sheen
    b.inputs["Thin Wall"].default_value = thin
    if normal is not None:
        g.put(b.inputs["Normal"], normal)
    m.node_tree.links.new(b.outputs[0], o.inputs[0]); return m


def leaf(name, dark, mid, light, through=.55, rough=.42, veins=0, vary=.16, spec=.5, flutter=True, spots=0.0):
    """Leaves: k = (along, across, random). Light shines through them (thin wall)."""
    m, g = new(name); al, ac, rn = g.sep(g.attr("k", True)); ob = g.rand(); P = g.geo("Position"); e = g.group(env.env())
    f = rn * .75 + ob * .25 + (g.noise(P, .9, 2) - .5) * .5; base = g.mix(g.step(.05, .55, f), dark, g.mix(g.step(.5, 1.0, f), mid, light)); tone = g.lerp(ob, 1 - vary, 1 + vary)
    base = base * tone; hue = g.node("ShaderNodeHueSaturation"); g.put(hue.inputs["Color"], base); g.put(hue.inputs["Hue"], .5 + (ob * 7.31).sin() * .018); base = X(g, hue.outputs[0], True); rg = rough; nrm = None
    if flutter:                                                           # air moving through the crown: leaves turn and flash
        w = g.noise(P * (.55, .55, .8) + g.xyz(e["t"] * .55, e["t"] * .22, e["t"] * .3), 1, 2); base = base * g.lerp(g.step(.35, .68, w), .86, 1.20)
    if veins:
        s = ac.abs(); rib = g.step(.045, .012, s); side = (al * veins - s * veins * .22) * 6.2832; line = g.step(.80, .99, side.sin()); fine = g.noise(g.xyz(al * veins * 3.2, ac * 26.0, rn), 1, 3)
        base = g.mix((rib * .75 + line * .42).min(1.0), base * g.lerp(fine, .78, 1.2), g.vmath("ADD", base * 1.5, (.045, .055, .01))); nrm = g.bump(side.sin() * .5 + rib * -1.0 + fine * .4, .6, .006); rg = g.lerp(fine, rough - .08, rough + .14)
        edge = g.step(.86, 1.0, s) * g.step(.45, .7, g.noise(P, 14, 3)); base = g.mix(edge * .7, base, (.16, .09, .025))
        if spots:
            sp = g.step(.66, .74, g.noise(P, 38, 3)) * spots; base = g.mix(sp, base, (.13, .075, .02))
    back = g.geo("Backfacing"); base = g.mix(back * .35, base, g.vmath("ADD", base * 1.12, (.012, .016, .010)))
    return finish(m, g, base, rg, nrm, spec, through, True)


def bark(name, a=(.10, .072, .048), b=(.24, .19, .14), moss=.3, scale=1.0):
    m, g = new(name); P = g.geo("Position"); q = g.coord("Object"); s = g.noise(q * (7 * scale, 7 * scale, 1.5 * scale), 1, 6, .62); r = g.noise(q, 1.8 * scale, 4); base = g.mix(g.step(.32, .7, s), a, b); base = g.mix(g.step(.52, .70, r) * .5, base, (.33, .33, .28)); base = g.mix(g.step(.50, .66, g.noise(q, 2.6 * scale, 5) + .0) * moss, base, (.055, .085, .022))
    return finish(m, g, base * g.lerp(g.rand(), .8, 1.2), .85, g.bump(s, .6, .03), .3)


def flower(name, c, d):
    m, g = new(name); _, _, rn = g.sep(g.attr("k", True)); return finish(m, g, g.mix(rn, c, d), .5, None, .3, .5, True)


def land():
    m, g = new("land"); P = g.geo("Position"); x, y, z = g.sep(P); n = g.noise(P, .8, 6, .6); f = g.noise(P, 9, 5, .65); mud = g.mix(f, (.115, .058, .024), (.25, .140, .062)); litter = g.mix(g.step(.4, .65, g.noise(P, 5, 4)), (.09, .055, .025), (.055, .065, .022))
    wet = g.step(WATER + .55, WATER + .05, z + (n - .5) * .35); base = g.mix(g.step(WATER + .35, WATER + .9, z + (n - .5) * .5), mud, litter) * g.lerp(wet, 1.0, .55); return finish(m, g, base, g.lerp(wet, .95, .55), g.bump(f * .6 + n, .7, .06), g.lerp(wet, .10, .14))


def wood(name="canoe"):
    m, g = new(name); al, ac, rn = g.sep(g.attr("k", True)); q = g.coord("Object"); grain = g.noise(q * (2.2, 30, 30), 1, 5, .6); patch = g.noise(q, 2.2, 4); base = g.mix(g.step(.3, .72, grain), (.105, .056, .026), (.33, .195, .100)); base = g.mix(g.step(.45, .62, patch) * .55, base, (.42, .32, .22)); _, _, z = g.sep(q)
    return finish(m, g, base * g.lerp(g.step(.17, .10, z), 1.0, .45), g.lerp(patch, .55, .88), g.bump(grain, .5, .006), .2)


def plain(name, c, rough=.6, through=0):
    m, g = new(name); return finish(m, g, X(g, _rgb(g, c), True), rough, None, .4, through, through > 0)


def _rgb(g, c):
    n = g.node("ShaderNodeRGB"); n.outputs[0].default_value = (*c, 1); return n.outputs[0]


def water():
    """A wide slow brown-green river. The slope of the ripples is worked out straight from noise, so it stays right at any distance."""
    m, g = new("water"); P = g.geo("Position"); x, y, z = g.sep(P); e = g.group(env.env()); t = e["t"]; d = P - EYE; dist = d.len(); flat = g.xyz(x, y, 0)
    q = flat + g.xyz(t * .22, t * -.05, 0)                                # the river runs from right to left
    swirl = (g.noise(q * .055 + (3, 8, 0), 1, 2, w=t * .035, color=True) - (.5, .5, .5)); w = q + swirl * 9.0
    gust = g.noise(flat * (.020, .045, 1) + g.xyz(t * .028, t * -.012, 0) + swirl * .5, 1, 4, .58, w=t * .02); calm = g.step(.38, .60, gust)          # 0 glassy, 1 ruffled
    eddy = g.step(.50, .72, g.noise(w * (.11, .17, 1), 1, 3, .55))

    def slope(v, wt, amp, det=2, rough=.5):
        return (g.noise(v, 1, det, rough, w=wt, color=True) - (.5, .5, .5)) * amp
    s = slope(flat * (.42, .95, 1) + g.xyz(t * .30, t * .52, 0), t * .22, .34, 1) + slope(w * (1.5, 2.7, 1) + g.xyz(t * -.35, t * .9, 0), t * .55, .46, 2) * g.lerp(calm, .30, 1.0) + slope(w * (6.0, 8.5, 1) + g.xyz(t * .8, t * 1.5, 0), t * 1.3, .52, 2, .6) * g.lerp(calm, .07, 1.0)
    s = s * g.lerp(eddy, 1.0, .55) + slope(w * (.5, .5, 1), t * .10, .10, 3) * eddy; sx, sy, _ = g.sep(s)
    for k in (1, 2):                                                       # rings where a fish came up
        cx, cy, age = (X(g, g.node("ShaderNodeValue").outputs[0]) for _ in range(3))
        for v, n in ((cx, "x"), (cy, "y"), (age, "age")):
            v.s.node.name = v.s.node.label = f"ring{k}_{n}"
        dx, dy = x - cx, y - cy; r = (dx * dx + dy * dy + .0004).sqrt(); front = age * .72; u = r - front; on = g.step(0, .12, age); still = g.step(.55, -.15, u) * (age * -.38).exp() * on * .82      # inside the ring the small ripples die down, that is what makes it show
        wave = (u * 11.0).sin() * (u * u * -3.2).exp() * (age * -.42).exp() * on * .72 / (1.0 + r * .35); sx = sx * (1.0 - still) + wave * dx / r; sy = sy * (1.0 - still) + wave * dy / r
    n = g.xyz(sx * -1.0, sy * -1.0, 1.0).norm()
    body = g.mix(g.noise(w * .05, 1, 3), (.040, .046, .022), (.024, .044, .027)); fleck = g.step(.735, .775, g.noise(w * (1.1, 2.6, 1), 1, 6, .72)) * g.step(.52, .68, g.noise(w * (.05, .16, 1) + (7, 2, 0), 1, 2)); body = g.mix(fleck * .5, body, (.30, .27, .20))
    rough = g.lerp(g.step(20.0, 260.0, dist), .018, .13) + fleck * .4
    a = g.group(air(), Pos=P); T = a["T"]; b = g.node("ShaderNodeBsdfPrincipled"); o = g.node("ShaderNodeOutputMaterial")
    g.put(b.inputs["Base Color"], body * T); g.put(b.inputs["Roughness"], rough); b.inputs["IOR"].default_value = 1.333; g.put(b.inputs["Specular IOR Level"], .5); g.put(b.inputs["Normal"], n); em = g.node("ShaderNodeEmission"); g.put(em.inputs[0], a["Color"]); mx = g.node("ShaderNodeMixShader")
    g.put(mx.inputs[0], 1.0 - T); m.node_tree.links.new(b.outputs[0], mx.inputs[1]); m.node_tree.links.new(em.outputs[0], mx.inputs[2]); m.node_tree.links.new(mx.outputs[0], o.inputs[0]); return m
