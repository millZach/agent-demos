"""Hold Still: ground cover by second (litter, trodden road, ash, red soil, wet, snow), snow on everything that faces up, lightning, light thrown by flames. Flames, flakes and drops themselves are drawn by air.py into the finished pictures. Changed only by the lead."""
import bpy, math, numpy as np
import land, light, fire, film as FILM
from land import node, _mix, _step, _surface
from mathutils import Vector


def dials():
    """one node group with the state of the weather; every material that uses it follows"""
    g = bpy.data.node_groups.get("hs_dials")
    if g: return g
    g = bpy.data.node_groups.new("hs_dials", "ShaderNodeTree"); o = g.nodes.new("NodeGroupOutput")
    for n in ("snow", "ash", "wet", "path", "red", "black"): g.interface.new_socket(n, in_out="OUTPUT", socket_type="NodeSocketFloat"); v = g.nodes.new("ShaderNodeValue"); v.name = n; v.outputs[0].default_value = 0.; g.links.new(v.outputs[0], o.inputs[n])
    return g


def _m(nt, op, a, b=0., clamp=False):
    n = nt.nodes.new("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp
    for i, v in enumerate((a, b)):
        if isinstance(v, bpy.types.NodeSocket): nt.links.new(v, n.inputs[i])
        else: n.inputs[i].default_value = v
    return n.outputs[0]


SNOWLIE = (-.135, .089)                                                         # mean and spread of "raw", measured by lead_snow.py
def floor():
    m = bpy.data.materials.new("hs_floor"); m.use_nodes = True; nt = m.node_tree; p = nt.nodes["Principled BSDF"]; g = node(nt, "ShaderNodeNewGeometry"); P = g.outputs["Position"]; D = nt.nodes.new("ShaderNodeGroup"); D.node_tree = dials(); d = D.outputs; N = lambda s, k=6., r=.6: node(nt, "ShaderNodeTexNoise", dict(Vector=P, Scale=s, Detail=k, Roughness=r)).outputs[0]
    c, h, r = _surface(nt, g, "duff", 2.4); at = node(nt, "ShaderNodeAttribute", attribute_name="path").outputs["Fac"]; e = N(2.6, 8., .65); mid = N(.55, 5.); fine = N(9., 6.)
    def lay(kind, f, scale):
        nonlocal c, h, r
        c2, h2, r2 = _surface(nt, g, kind, scale); c, h, r = _mix(nt, f, c, c2), _mix(nt, f, h, h2, False), _mix(nt, f, r, r2, False)
    f = _step(nt, _m(nt, "ADD", _m(nt, "MULTIPLY", at, d["path"]), _m(nt, "MULTIPLY", e, 1.)), .82, 1.12); lay("dust", f, 2.75)                 # trodden road, its edge ragged
    near = _step(nt, node(nt, "ShaderNodeVectorMath", {0: P}, operation="LENGTH").outputs["Value"], 19., 12.5); f = _step(nt, _m(nt, "ADD", _m(nt, "MULTIPLY", near, d["red"]), _m(nt, "MULTIPLY", e, .35)), .45, .80); lay("raked", f, 2.4)   # raked red soil inside today's fence
    f = _step(nt, _m(nt, "ADD", d["ash"], _m(nt, "MULTIPLY", _m(nt, "SUBTRACT", mid, .5), 1.6)), .28, .62); lay("ash", f, 2.1)                 # burnt in patches
    v = node(nt, "ShaderNodeVectorMath", {0: c}, operation="SCALE"); big = node(nt, "ShaderNodeMapRange", dict(Value=N(.13, 4.))); big.inputs[1].default_value = .3; big.inputs[2].default_value = .7; big.inputs[3].default_value = .74; big.inputs[4].default_value = 1.2; nt.links.new(_m(nt, "MULTIPLY", big.outputs[0], _m(nt, "MULTIPLY", _m(nt, "SUBTRACT", 1., _m(nt, "MULTIPLY", d["wet"], .52)), _m(nt, "SUBTRACT", 1., _m(nt, "MULTIPLY", d["black"], _m(nt, "ADD", .45, _m(nt, "MULTIPLY", _step(nt, mid, .35, .60), .43)))))), v.inputs["Scale"]); c = v.outputs[0]
    # snow lies in the hollows first; "lies" is made even (0..1, every value equally often), so the covered share of the ground follows the dial and no winter comes or goes in one picture
    raw = _m(nt, "ADD", _m(nt, "MULTIPLY", h, -.45), _m(nt, "ADD", _m(nt, "SUBTRACT", mid, .5), _m(nt, "MULTIPLY", _m(nt, "SUBTRACT", e, .5), .8))); raw.node.name = "HS_raw"
    lies = _m(nt, "DIVIDE", 1., _m(nt, "ADD", 1., _m(nt, "EXPONENT", _m(nt, "MULTIPLY", _m(nt, "SUBTRACT", raw, SNOWLIE[0]), -1.7 / SNOWLIE[1])))); sn = _step(nt, _m(nt, "ADD", _m(nt, "MULTIPLY", d["snow"], 1.14), lies), 1.0, 1.12); sn.node.name = "HS_cover"
    bits = _step(nt, N(34., 8., .72), .635, .675); drift = N(1.1, 4.); white = _mix(nt, bits, _mix(nt, _step(nt, drift, .35, .70), (.72, .74, .765, 1), (.84, .85, .86, 1)), (.10, .066, .04, 1))      # needles, bark and twigs lie on the snow of a forest
    c = _mix(nt, sn, c, white); nt.links.new(c, p.inputs["Base Color"]); nt.links.new(_mix(nt, sn, _mix(nt, _m(nt, "MULTIPLY", d["wet"], .75), r, .30, False), .55, False), p.inputs["Roughness"]); p.inputs["Specular IOR Level"].default_value = .25
    hh = _mix(nt, sn, h, _m(nt, "ADD", _m(nt, "ADD", _m(nt, "MULTIPLY", mid, 2.4), _m(nt, "MULTIPLY", N(2.6, 5.), 1.5)), _m(nt, "ADD", _m(nt, "MULTIPLY", fine, .30), _m(nt, "MULTIPLY", bits, .22))), False); bu = node(nt, "ShaderNodeBump", dict(Strength=.8, Distance=.030, Height=hh)); nt.links.new(bu.outputs[0], p.inputs["Normal"]); return m


_done = set()


def snowable(skip=("hs_", "lead_far", "trunk", "folk", "lead_ground", "green_torn")):
    """lets snow lie on what faces up, in every material loaded so far (told apart by library too: the giants share three names with the forest and never got any snow)"""
    for m in bpy.data.materials:
        if m.name_full in _done or (m.name.startswith(skip) and not m.name.startswith(("trunk_thing", "hs_hearth", "hs_log"))) or not m.node_tree: continue
        nt = m.node_tree; o = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output), None); _done.add(m.name_full)
        if o is None or not o.inputs[0].links: continue
        old = o.inputs[0].links[0].from_socket; D = nt.nodes.new("ShaderNodeGroup"); D.node_tree = dials(); g = nt.nodes.new("ShaderNodeNewGeometry"); s = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(g.outputs["Normal"], s.inputs[0]); n = node(nt, "ShaderNodeTexNoise", dict(Vector=g.outputs["Position"], Scale=2.2, Detail=3.)).outputs[0]
        f = _m(nt, "MULTIPLY", _step(nt, _m(nt, "ADD", s.outputs[2], _m(nt, "MULTIPLY", _m(nt, "SUBTRACT", n, .5), 1.3)), *((.46, .86) if "_bark_" in m.name else (.12, .50))), _step(nt, D.outputs["snow"], .15, .85)); b = node(nt, "ShaderNodeBsdfDiffuse", dict(Color=(.80, .83, .87, 1))); x = nt.nodes.new("ShaderNodeMixShader"); nt.links.new(f, x.inputs[0]); nt.links.new(old, x.inputs[1]); nt.links.new(b.outputs[0], x.inputs[2]); nt.links.new(x.outputs[0], o.inputs[0])


def bank(x, y, year):
    """how much higher than a flat sheet the snow lies, in metres: soft drifts, and a bank against the roots of the tree"""
    import numpy as np, land, trunk_field
    r = np.hypot(x, y); z = np.zeros(len(r), np.float32); q = r < 60; x, y, r = x[q], y[q], r[q]; f = np.asarray(trunk_field.foot(year)); g = np.exp(-(np.arange(-12, 13) / 3.6) ** 2); f = sum(np.roll(f, k) * v for k, v in zip(range(-12, 13), g / g.sum())); az = np.degrees(np.arctan2(x, y)) % 360; o = np.interp(az, np.arange(361), np.r_[f, f[:1]]); d = np.clip(r - o, 0, None)
    n = land.fbm(x / 1.3 + 40, y / 1.3 + 40, 91, 3); w = land.fbm(x / 3.4 + 9, y / 3.4 + 9, 77, 3) - .5; z[q] = (.02 + .42 * np.clip(n - .22, 0, 1)) * np.exp(-(d / .60) ** 1.25) + .16 * w * (1 - np.exp(-d / 1.6)) * np.clip((60 - r) / 20, 0, 1); return z


def ground(t):
    v = dials().nodes; y = lambda k, c: setattr(v[k].outputs[0], "default_value", light.val(c, t)); y("snow", light.SNOW); y("ash", light.ASH); y("wet", light.WET); y("path", light.PATH); y("red", light.REDSOIL); y("black", light.BLACK); snowable(); o = bpy.data.objects.get("lead_ground")
    if o: o.location.z = .22 * light.val(light.SNOW, t) if t > 5 else .035 * light.val(light.SNOW, t) * min(1., max(0., (t - 3.32) * 1.45))


from weather_flash import flash
def flash_sun(t): return 1.
def flash_sky(t): return 1. + 1.6 * flash(t)


def lamp(i, kind="POINT"):
    n = f"hs_fire_{i}"; o = bpy.data.objects.get(n)
    if o is None: l = bpy.data.lights.new(n, kind); o = bpy.data.objects.new(n, l); bpy.context.scene.collection.objects.link(o)
    return o


def wicks(t):
    """burning spouts of the two drip torches of 2019 (folk_work), empty when nobody is there"""
    if not 34.9 < t < 36.95: return []
    try: import folk_work; return [tuple(float(c) for c in q) for q in folk_work.wicks(t)]
    except Exception as e: print("no torches", t, repr(e)[:100]); return []


def _ramp(t, a, b): q = min(1., max(0., (t - a) / (b - a))); return q * q * (3 - 2 * q)          # it was a switch: at 15.05 the ground got a tenth brighter from one picture to the next
FLAME = (1., .40, .105)                                                       # colour of flames of burning litter, linear light
def film(t, p, L):
    A = fire.lamps(t); k = 0
    for x, y, z, w, r in A: o = lamp(k); o.location = (x, y, z); o.data.energy = (14. + 10. * _ramp(t, 15.05, 15.55) if t > 5. else 30.) * w; o.data.color = FLAME; o.data.shadow_soft_size = r; o.hide_render = False; k += 1
    for x, y, z in wicks(t): o = lamp(k); o.location = (x, y, z + .10); o.data.energy = 5. * (1 + .2 * math.sin(t * 47 + x)); o.data.color = FLAME; o.data.shadow_soft_size = .05; o.hide_render = False; k += 1
    for i in range(k, 48):
        o = bpy.data.objects.get(f"hs_fire_{i}")
        if o: o.hide_render = True
    f = flash(t); o = bpy.data.objects.get("hs_bolt")
    if o is None: l = bpy.data.lights.new("hs_bolt", "POINT"); o = bpy.data.objects.new("hs_bolt", l); bpy.context.scene.collection.objects.link(o); l.color = (.78, .86, 1.); l.shadow_soft_size = .8
    o.hide_render = f < .01; o.location = (-9.6, 13.6, 74.) if not FILM.HOLD else (-1.2, -4.4, 73.); o.data.energy = 60000. * f
