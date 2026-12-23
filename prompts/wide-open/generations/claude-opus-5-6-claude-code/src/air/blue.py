"""The blue: a pattern layer that is worked into other people's materials. One shared node group, driven by where a point is in the room and a few keyed numbers.
Nothing glows: it changes colour, metalness, roughness and relief of the material that is there, scale by scale."""
import math
import bpy
from nodes import G, V, group

NAME = "air blue"
CUP = (0.0, .335, .518)
PALETTE = dict(blue=(.010, .21, 1.0), cyan=(.03, .60, 1.0), violet=(.20, .06, 1.0), rose=(.86, .07, .24), gold=(.95, .46, .05), green=(.07, .50, .09), opal=(.62, .78, .74), dark=(.012, .009, .016))


def arrival(g, P):
    """When the blue gets to a point of the room (film seconds)."""
    d = g.dist(P, CUP); near = 7.0 + 2.25 * g.math("POWER", d + .0004, .47)
    x, y, z = P.x * 1.6, P.y - .35, P.z; f = g.sqrt(x * x + y * y + .0001); floor = 8.8 + g.max(f - .3, 0.0) / 2.1 + g.max(z, 0.0) * .55
    return g.math("SMOOTH_MIN", near, floor, .15)


def build_group():
    t, g, i, o = group(NAME, [("Base Color", "Color", (.5, .5, .5)), ("Metallic", "Float", 0.0), ("Roughness", "Float", .5), ("Normal", "Vector", None), ("Subsurface", "Float", 0.0), ("Coat", "Float", 0.0), ("Sheen", "Float", 0.0), ("Tint", "Color", (1, 1, 1)),
                              ("Where", "Vector", None), ("Flow", "Vector", (0, 1, 0)), ("Size", "Float", .012), ("Motif", "Float", .42), ("Relief", "Float", 1.0), ("Hold", "Float", 0.0), ("Most", "Float", 1.0), ("Ground", "Float", 0.0), ("Metal", "Float", .5), ("Edge", "Float", 0.0), ("Until", "Float", 99.0), ("After", "Float", .5), ("Lines", "Float", 1.0), ("Gaps", "Float", .25), ("Scheme", "Float", 0.0)],
                       [("Base Color", "Color", None), ("Metallic", "Float", None), ("Roughness", "Float", None), ("Normal", "Vector", None), ("Subsurface", "Float", None), ("Coat", "Float", None), ("Sheen", "Float", None), ("Tint", "Color", None), ("Change", "Float", None)])
    T = g.val("time", 0.0); amount = g.val("amount", 1.0); rich = g.val("rich", 0.0); flow = g.val("flow", 0.0); beat = g.val("beat", 0.0); pulse = g.val("pulse", 0.0)
    P, N, I = g.geo("Position"), g.geo("Normal"), g.geo("Incoming"); Q, F, size, motif = i["Where"], i["Flow"], i["Size"], i["Motif"]
    a1 = g.unit(F - N * g.dot(F, N) + (1e-4, 2e-4, 1e-4)); a2 = g.cross(N, a1)                      # along the grain, across it, in the surface
    along = g.dot(Q, F)
    # scales, longer along the grain, each with its own small tilt
    big = g.noise(Q, 1.7, 1, .5, color=True) - (.5, .5, .5)
    q = Q - F * (flow * .6); warp = g.noise(q, 3.1, 1, .5, w=T * .22, color=True) - (.5, .5, .5)
    # rows of scales that overlap like tiles, tips along the grain. The row before lies over the start of this one
    e1 = g.unit(g.cross(F, (.11, .29, .95))); e2 = g.cross(F, e1); qs = q + warp * (.9 * size) + (0.0, 0.0, 0.0); A = g.dot(qs, F) / (size * 1.10); X, Z = g.dot(qs, e1) / size, g.dot(qs, e2) / size; row = g.floor(A); f_ = A - row
    def scale(i):
        n = g.new("ShaderNodeTexVoronoi", voronoi_dimensions="2D", feature="F1"); here = g.vec(X + i * .5, Z + i * .31, 0); g.put(n.inputs["Vector"], here); g.put(n.inputs["Scale"], 1.0); g.put(n.inputs["Randomness"], .38); return V(g, n.outputs["Distance"], "f"), V(g, n.outputs["Color"], "v"), here - V(g, n.outputs["Position"], "v")
    d1, c1, l1 = scale(row); d0, c0, l0 = scale(row - 1.0); tip0 = 1.46 - d0 * d0 * 1.25 + (c0.y - .5) * .16; over = tip0 - (f_ + 1.0) > 0.0
    d, rc, loc, a_ = g.mix(d1, d0, over), g.mix(c1, c0, over), g.mix(l1, l0, over), g.mix(f_, f_ + 1.0, over); rnd = rc.x; under = (1.0 - over) * g.step(.26, .0, f_ + 1.0 - tip0); gap = g.step(.44, .58, d)
    # the front: every scale turns over when its own moment comes
    streak = g.noise(Q - F * (along * .965), 26.0, 1) - .5
    w = T - arrival(g, P) - i["Hold"] - streak * .85 - big.x * .5
    k_in = g.step(0.0, .16, w - rnd * .42)
    back = 66.3 - g.min(g.max((arrival(g, P) - 7.0) / 7.0, 0.0), 1.0) * 3.3; k_out = g.step(0.0, .16, T - back - rnd * .42 + .2)
    k = k_in * (1.0 - k_out) * g.step(rnd * .8, rnd * .8 + .2, amount) * i["Most"] * (1.0 + (pulse * .22 - .10) * i["Ground"]) * g.step(1.6, 0.0, T - i["Until"]) * g.mix(1.0, g.math("POWER", 1.0 - g.clamp(g.abs(g.dot(N, I))), 2.2), i["Edge"]) * g.mix(1.0, i["After"], T > 45.0)
    turn = k * (1.0 - k) * 4.0
    # rosettes: petals inside petals that keep opening outwards, one step a beat
    m = (Q + warp * .05 + big * .22 - F * (flow * .25)) / motif; _, mc, mp = g.voro(m, 1.0, "F1", .85); medge = g.voro(m, 1.0, "DISTANCE_TO_EDGE", .85); ml = m - mp
    u, v = g.dot(ml, a1), g.dot(ml, a2); r = g.sqrt(u * u + v * v + 1e-6); th = g.atan2(v, u); n = g.floor(mc.x * 5.0) + 5.0
    tw = (mc.y - .5) * 2.4; ph = th + tw * r * 2.0 + T * (mc.z - .5) * .5
    pet = g.abs(g.cos(ph * n * .5)); rho = r * (1.55 - .62 * g.sqrt(pet)) * 6.5
    step = rho - beat * .5 + mc.x * 7.0; ring = g.floor(step); fr = step - ring
    line = g.step(.10, .02, g.min(fr, 1.0 - fr)); inner = g.step(.5, 1.0, pet) * g.step(.06, .4, fr) * g.step(.98, .6, fr)
    line = line * i["Lines"]; inner = inner * i["Lines"]
    ripple = g.sin(g.dot(Q, a2) * 95.0 + warp.y * 26.0 + g.sin(along * 7.0 - flow * 9.0) * 1.6)
    # colours
    lu, lv = a_ - .72, loc.x; lip = g.max(under, gap * .8); heel = g.step(.55, .05, a_)
    Nt = g.unit(N + a1 * ((rc.y - .5) * .75 + lu * .45) + a2 * ((rc.z - .5) * .75)); face = g.clamp(g.dot(Nt, I)); ridges = g.sin(lv * 31.0 + rnd * 9.0)
    far = g.new("ShaderNodeCameraData"); dist = V(g, far.outputs["View Distance"], "f"); lod = g.step(4.5, .8, dist); close = g.step(1.1, .3, dist); h1 = g.white(g.vec(ring, mc.x * 91.0, 3.0)); h2 = g.white(g.vec(ring, mc.x * 91.0, 8.0))
    P_ = PALETTE; blue = g.mix(g.mix(P_["violet"], P_["blue"], g.step(.10, .62, face)), P_["cyan"], g.step(.60, 1.0, face) * .42 + g.step(.8, 1.0, rnd) * .16 + ripple * .05)
    def pick(x):
        n_ = g.ramp(x, [(0, P_["rose"]), (.20, P_["gold"]), (.38, P_["blue"]), (.52, P_["green"]), (.66, P_["violet"]), (.82, P_["opal"]), (.93, P_["cyan"])], "CONSTANT"); return n_
    def pick2(x):
        return g.ramp(x, [(0, (.012, .05, .46)), (.30, (.01, .50, .52)), (.54, (.98, .56, .09)), (.74, (.02, .12, .66)), (.90, (.10, .66, .62))], "CONSTANT")      # Scheme 1: deep blue, turquoise, gold
    many = g.mix(g.mix(pick(h1), pick(h2), inner * .8), g.mix(pick2(h1), pick2(h2), inner * .8), i["Scheme"]); shift = g.mix((1, 1, 1), (.72, .80, 1.25), g.step(.55, .1, face)); late = g.step(.3, 1.6, w - 1.0) * rich
    col = g.mix(blue, many * shift, late * g.step(.30, .55, h2 * .55 + late * .5))
    vein = line; col = g.mix(col, P_["dark"], g.max(vein * .80, lip * .80))
    lum = g.dot(i["Base Color"], (.3, .59, .11)); grain = .62 + 1.25 * lum / (lum + .15)
    shine = (.62 + .62 * rnd + pulse * .25 * inner) * (1.0 - heel * .35) * (1.0 + ridges * .10 * close)
    # cloth, skin and wood stay what they are between the figures: the pattern is woven into them
    full = g.max(g.max(line, inner * g.step(.38, .46, h2)), g.step(.62, .70, h1) * g.step(.02, .10, fr)); kc = k * (1.0 - i["Ground"] * (1.0 - full)) * (1.0 - i["Gaps"] * g.max(gap, g.max(under * .7, g.step(.10, .07, rnd)))); dye = g.mix(col, col * .72 + (.20, .20, .24), g.step(.2, .8, i["Ground"]) * (1.0 - .75 * i["Scheme"]))
    g.put(o.inputs["Base Color"], g.mix(i["Base Color"], dye * (grain * shine * 1.25), kc))
    g.put(o.inputs["Metallic"], g.mix(i["Metallic"], i["Metal"] * (.8 + .6 * rc.y) * (1.0 - .6 * vein), kc)); g.put(o.inputs["Roughness"], g.mix(i["Roughness"], .24 + .20 * rc.z + .15 * vein + (.5 - i["Metal"]) * .5, kc))
    tile = a_ * .50 - d * d * .62 + ((rc.y - .5) * lu + (rc.z - .5) * lv) * .45 + ridges * .030 * close
    relief = i["Relief"] * k * size * (tile * (.12 + .10 * lod + .5 * turn) + (line * .35 + inner * .30 * (1 + pulse) + ripple * .035) * 1.0)
    g.put(o.inputs["Normal"], g.bump(relief, 1.0, 1.0, i["Normal"]))
    g.put(o.inputs["Subsurface"], i["Subsurface"] * (1.0 - kc * .7)); g.put(o.inputs["Coat"], g.mix(i["Coat"], .15 * i["Metal"] * 2.0, k)); g.put(o.inputs["Sheen"], i["Sheen"] * (1.0 - k)); g.put(o.inputs["Tint"], g.mix(i["Tint"], g.mix(col * 1.2, (.30, .22, 1.0), .5), kc)); g.put(o.inputs["Change"], k)
    return t


IRIS = [(0, (.95, .40, .06)), (.09, (1.0, .56, .10)), (.20, (.78, .66, .12)), (.32, (.16, .62, .20)), (.45, (.03, .56, .46)), (.60, (.02, .36, .86)), (.76, (.10, .14, .92)), (.90, (.34, .07, .80)), (1, (.46, .06, .62))]


def roof_group():
    """The roof as the iris of an eye: long fibres down the slope, amber round the opening, then green, teal, blue, violet. Rafters paler than the thatch."""
    t, g, i, o = group("air iris", [("Base Color", "Color", (.5, .5, .5)), ("Roughness", "Float", .6), ("Pale", "Float", 0.0)], [("Base Color", "Color", None), ("Roughness", "Float", None), ("Tint", "Color", None)])
    T, amount, beat, pulse = g.val("time"), g.val("amount", 1.0), g.val("beat"), g.val("pulse"); st, mk = g.attr("st"), g.attr("mk"); sl, al, idn = mk.x, st.y, g.fract(st.z * 1.0 + .0)
    a = 13.2 + (5.5 - g.min(sl, 5.5)) * 1.05; f1 = g.noise(g.vec(st.x * 2.2 + idn * 71.0, al * .55, idn * 37.0), 1.0, 2, .6); f2 = g.noise(g.vec(st.x * 9.0 + idn * 31.0, al * 1.6, idn * 91.0), 1.0, 2, .6)
    k = g.step(0.0, .5, T - a - (idn - .5) * 1.6 - (f1 - .5) * 1.2) * (1.0 - g.step(0.0, .5, T - 63.2 - sl * .20 - idn * .5)) * amount
    where = sl * .222 + (idn - .5) * .13 + (f1 - .5) * .34 + .016 * g.sin(sl * 2.4 - beat * 3.1416); late = T > 45.0; where = g.mix(where, .06 + where * .46, late); c = g.ramp(where, IRIS)
    streak = g.step(.30, .72, f2); lum = g.dot(i["Base Color"], (.3, .59, .11)); light = .34 + .80 * streak + .35 * g.step(.7, 1.0, idn) + .30 * lum / (lum + .1) + pulse * .10
    ring = g.step(.10, .42, sl) * .45 + .55                                             # the dark edge of the pupil
    c = c * (light * ring); c = g.mix(c, c * .45 + (.50, .40, .25), g.step(.86, .97, f2) * .5); c = g.mix(c, c * .50 + g.vec(.62, .52, .34) * (.55 + .6 * streak), i["Pale"])
    g.put(o.inputs["Base Color"], g.mix(i["Base Color"], c, k)); g.put(o.inputs["Roughness"], g.mix(i["Roughness"], .46, k)); g.put(o.inputs["Tint"], g.mix((1, 1, 1), g.mix(c, (1, 1, 1), .4), k)); return t


def infect_roof(m, pale):
    if not m or not m.node_tree or m.get("air_infected"):
        return False
    nt = m.node_tree; ps = [n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"]; t = bpy.data.node_groups.get("air iris") or roof_group(); m["air_infected"] = 1
    for p in ps:
        x = nt.nodes.new("ShaderNodeGroup"); x.node_tree = t; x.inputs["Pale"].default_value = pale
        for a, b in (("Base Color", "Base Color"), ("Roughness", "Roughness"), ("Tint", "Specular Tint")):
            s = p.inputs[b]
            if a in x.inputs:
                if s.is_linked:
                    nt.links.new(s.links[0].from_socket, x.inputs[a])
                else:
                    x.inputs[a].default_value = s.default_value
            nt.links.new(x.outputs[a], s)
    return bool(ps)


def flow_group():
    """Moves the place where a texture is looked up, so the grain or weave that is really there starts to run."""
    t = bpy.data.node_groups.get("air flow")
    if t:
        return t
    t, g, i, o = group("air flow", [("Vector", "Vector", None), ("Flow", "Vector", (0, 1, 0)), ("Reach", "Float", 1.0)], [("Vector", "Vector", None)])
    T, flow, amount = g.val("time"), g.val("flow"), g.val("amount", 1.0); P = g.geo("Position"); a = arrival(g, P); w = g.step(.1, 1.6, T - a); out = 66.1 - g.min((a - 7.0) / 7.0, 1.0) * 3.3; k = w * (1.0 - g.step(-.6, .5, T - out)) * amount
    F = i["Flow"]; al = g.dot(P, F); n = g.noise(P - F * (flow * .8), 2.2, 1, .5, w=T * .18, color=True) - (.5, .5, .5)
    side = g.vec(1, 1, 1) - F * 1.0; wave = g.sin(al * 5.2 - flow * 7.5 + n.x * 5.0) * .016
    g.put(o.inputs[0], i["Vector"] + (side * wave + n * .10 + F * (n.y * .25)) * (k * i["Reach"])); return t


def flow_st():
    """The same for textures that are looked up by the maloca's own numbers st = (across, metres along, id): real grain that starts to run like water."""
    t = bpy.data.node_groups.get("air flow st")
    if t:
        return t
    t, g, i, o = group("air flow st", [("Vector", "Vector", None), ("Reach", "Float", 1.0)], [("Vector", "Vector", None)]); T, flow, amount = g.val("time"), g.val("flow"), g.val("amount", 1.0); P = g.geo("Position"); a = arrival(g, P)
    out = 66.1 - g.min((a - 7.0) / 7.0, 1.0) * 3.3; k = g.step(.1, 1.8, T - a) * (1.0 - g.step(-.6, .5, T - out)) * amount * i["Reach"]; v = i["Vector"]; al, d = v.y, v.z * 40.0
    n = g.noise(g.vec(al * .9 - flow * .7, d, T * .12), 1.6, 1, .5, color=True) - (.5, .5, .5)
    g.put(o.inputs[0], v + g.vec((g.sin(al * 6.5 - flow * 8.0 + n.x * 5.0 + d) * .010 + n.y * .030) * k, (n.z * .5) * k, 0)); return t


def keyed():
    return [t for t in [bpy.data.node_groups.get(n) for n in (NAME, "air flow", "air flow st", "air iris")] if t]


SKIP = ("air ", "air_")


def infect_material(m, flow, size, motif, relief, hold, most, where, reach, ground, metal, edge, until, after, lines, gaps, scheme=0.0):
    if not m or not m.node_tree or m.get("air_infected") or m.name.startswith("air "):
        return False
    nt = m.node_tree; ps = [n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"]
    if not ps:
        return False
    tree = bpy.data.node_groups.get(NAME) or build_group(); fg = flow_group(); m["air_infected"] = 1
    if reach:
        for n in list(nt.nodes):
            outs = [n.outputs["Object"], n.outputs["Generated"]] if n.type == "TEX_COORD" else [n.outputs["Position"]] if n.type == "NEW_GEOMETRY" else []
            for o in outs:
                links = [l for l in o.links if l.to_node.type != "GROUP" or l.to_node.node_tree not in (tree, fg)]
                if links:
                    x = nt.nodes.new("ShaderNodeGroup"); x.node_tree = fg; x.inputs["Flow"].default_value = flow; x.inputs["Reach"].default_value = reach; to = [l.to_socket for l in links]
                    for s in to:
                        nt.links.new(x.outputs[0], s)
                    nt.links.new(o, x.inputs[0])
        for n in [n for n in list(nt.nodes) if n.type == "ATTRIBUTE" and n.attribute_name == "st"]:
            to = [l.to_socket for l in n.outputs["Vector"].links]
            if to:
                x = nt.nodes.new("ShaderNodeGroup"); x.node_tree = flow_st(); x.inputs["Reach"].default_value = reach
                for q in to:
                    nt.links.new(x.outputs[0], q)
                nt.links.new(n.outputs["Vector"], x.inputs[0])
    for p in ps:
        x = nt.nodes.new("ShaderNodeGroup"); x.node_tree = tree; x.name = "air blue"; x.location = (p.location.x - 200, p.location.y - 300)
        for a, b in (("Base Color", "Base Color"), ("Metallic", "Metallic"), ("Roughness", "Roughness"), ("Normal", "Normal"), ("Subsurface", "Subsurface Weight"), ("Coat", "Coat Weight"), ("Sheen", "Sheen Weight"), ("Tint", "Specular Tint")):
            s = p.inputs[b]
            if s.is_linked:
                nt.links.new(s.links[0].from_socket, x.inputs[a])
            elif a != "Normal":
                x.inputs[a].default_value = s.default_value
            else:
                g_ = nt.nodes.new("ShaderNodeNewGeometry"); nt.links.new(g_.outputs["Normal"], x.inputs["Normal"])
            nt.links.new(x.outputs[a], s)
        if where == "rest":
            c = nt.nodes.new("ShaderNodeAttribute"); c.attribute_name = "rest"; nt.links.new(c.outputs["Vector"], x.inputs["Where"])
        else:
            c = nt.nodes.new("ShaderNodeNewGeometry"); nt.links.new(c.outputs["Position"], x.inputs["Where"])
        for a, b in (("Flow", flow), ("Size", size), ("Motif", motif), ("Relief", relief), ("Hold", hold), ("Most", most), ("Ground", ground), ("Metal", metal), ("Edge", edge), ("Until", until), ("After", after), ("Lines", lines), ("Gaps", gaps), ("Scheme", scheme)):
            x.inputs[a].default_value = b
    return True
