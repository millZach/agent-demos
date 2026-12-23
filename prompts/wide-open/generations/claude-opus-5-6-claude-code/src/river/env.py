"""The sky, the sun and the lamps in Blender. One node group, "river_env", holds every number that changes with time; the sky, the haze on the
trees, the water and the mist all read it. api.light() writes its keyframes."""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, mathutils
import nodes, sky
from nodes import G, X, tree

FLOATS = ("t", "power", "clouds", "stars", "mist", "haze", "band", "milk", "high", "narrow", "warm")
COLORS = ("sun", "scol", "zen", "mid", "hsun", "hanti", "glow", "cloud")


def env():
    """The group with all the changing numbers. Made once, found by name afterwards. An asset saved earlier may lack a newer number: it is added here."""
    t = bpy.data.node_groups.get("river_env")
    if not t:
        t, _, _, _ = tree("river_env"); t.use_fake_user = True
    out = next(n for n in t.nodes if n.type == "GROUP_OUTPUT"); g = G(t); s = sky.state(0)
    for n in FLOATS + COLORS:
        if t.nodes.get(n):
            continue
        flt = n in FLOATS; t.interface.new_socket(n, in_out="OUTPUT", socket_type="NodeSocketFloat" if flt else "NodeSocketVector"); v = g.node("ShaderNodeValue" if flt else "ShaderNodeCombineXYZ"); v.name = n; t.links.new(v.outputs[0], out.inputs[n])
        if flt:
            v.outputs[0].default_value = s[n]
        else:
            for i in range(3):
                v.inputs[i].default_value = s[n][i]
    return t


def horizon():
    """Direction in, colour of the bright air low in that direction out (no clouds). For haze and mist."""
    t = bpy.data.node_groups.get("river_horizon")
    if t:
        return t
    t, g, i, put = tree("river_horizon", [("Dir", "Vector")], [("Color", "Vector"), ("Near", "Float")])
    e = g.group(env()); d = i["Dir"].norm(); near, col = _base(g, e, d, haze=True); put("Color", col); put("Near", near); t.use_fake_user = True
    return t


def _base(g, e, d, haze=False):
    x, y, z = g.sep(d); sx, sy, sz = g.sep(e["sun"]); up = z.max(0.0)
    flat = g.vmath("NORMALIZE", g.xyz(x, y, 0)); sflat = g.vmath("NORMALIZE", g.xyz(sx, sy, 0)); side = (flat.dot(sflat) * .5 + .5) ** e["narrow"]      # 1 towards the sun, 0 away
    low = g.mix(side, e["hanti"], e["hsun"])
    ang = g.math("ARCCOSINE", d.dot(e["sun"]).min(.99999).max(-.99999)); glow = (ang * -70.0).exp() * 3.2 + (ang * -14.0).exp() * .62 + (ang * -3.2).exp() * .22
    if haze:
        return side, low * .92 + e["glow"] * (ang * -5.5).exp() * .40
    wl, wm = (up * e["band"] * -1.0).exp(), (up * e["high"] * -1.0).exp()
    col = g.mix(wl, g.mix(wm, e["zen"], g.mix(side * e["warm"], e["mid"], low * .8)), low)
    return ang, col + e["glow"] * glow


def world():
    """The one world of the film."""
    w = bpy.data.worlds.get("river_sky")
    if w:
        return w
    w = bpy.data.worlds.new("river_sky"); w.use_nodes = True; w.node_tree.nodes.clear(); g = G(w.node_tree); e = g.group(env()); d = g.coord("Generated").norm(); x, y, z = g.sep(d); t = e["t"]
    ang, col = _base(g, e, d); up = z.max(0.0)
    # clouds: a high thin sheet seen in perspective, combed by the wind, and a few low banks near the horizon
    k = 1.0 / (up + .11); p = g.xyz(x * k + t * .0035, y * k + t * .0012, 0)
    warp = g.noise(p * .55, 1, 2, .5, color=True); q = p + (warp - (.5, .5, .5)) * 1.1; comb = q * (1.0, .42, 1.0)
    cirrus = g.step(.47, .80, g.noise(comb * 1.15, 1, 7, .62)) * g.step(.36, .62, g.noise(p * .33 + (4.2, 1.7, 0), 1, 2))
    fine = g.step(.40, .85, g.noise(q * (2.2, 5.0, 1) + (9, 3, 0), 1, 5, .6)) * g.step(.45, .66, g.noise(p * .7 + (1.3, 7.7, 0), 1, 2))
    az = g.math("ARCTAN2", x, y); bv = g.xyz(az * 3.1 + t * .004, z * 30.0, 0); bn = g.noise(bv + g.xyz(0, g.noise(g.xyz(az * 9.0 + t * .006, z * 34.0, 2), 1, 5, .6) * .9, 0), 1, 6, .56)
    bank = g.step(.50, .60, bn) * g.step(.025, .05, z) * g.step(.42, .22, z); belly = g.step(.52, .72, bn)
    amount = ((cirrus * .80 + fine * .35).min(1.0) * g.step(.10, .26, z)).min(1.0) * e["clouds"]
    lit = e["cloud"] * (.42 + (ang * -1.5).exp() * .95) + e["zen"] * .30; col = g.mix(amount * .85, col, lit)
    edge = e["cloud"] * (.62 + (ang * -2.6).exp() * 1.15); shade = e["mid"] * .42 + e["zen"] * .42 + e["cloud"] * .16
    col = g.mix(bank * e["clouds"] * .78, col, g.mix(belly * (1.0 - (ang * -7.0).exp() * .7), edge, shade)); amount = (amount + bank * .8).min(1.0)
    # below the horizon, for pictures without the river
    col = g.mix(g.step(.0, -.02, z), col, g.mix(.5, e["hanti"], e["hsun"]) * (.20, .22, .13))
    # the sun itself and the stars: only for eyes, the lamp does the lighting
    eye = g.light("Is Camera Ray")
    limb = g.step(.0066, .0030, ang) * g.step(-.012, .004, z); disc = e["scol"] * limb * (4.0 + e["power"] * 9.0) * g.step(.0, .25, e["power"])
    # stars: the same three layers as in space/spsky.py, so every star is where it will be after 28.3 s. The brightest come out first
    stars = None; S = e["stars"]; pole = (.986, .131, .105); lat = d.dot(pole); wob = lat + (g.noise(d, 2.6, 3) - .5) * .10; belt = ((wob * wob) * -34.0).exp()      # the belt runs over us from ahead to behind, a little to the left, like the river in space
    for sc, rad, pw, br in ((26.0, 1.70, .62, 15.0), (62.0, 1.10, .55, 3.6), (150.0, .90, .45, 1.15), (290.0, .80, .30, .34)):
        dist, rnd = g.voronoi(d, sc, out=("Distance", "Color")); r1, r2, _ = g.sep(rnd); u = dist / (.00080 * sc * rad); core = (u * u * -1.0).exp(); q = ((r1 - pw) / (1 - pw)).max(0.0)
        tint = g.ramp(r2, [(0, (1, .52, .28)), (.25, (1, .78, .55)), (.55, (1, .95, .90)), (1, (.62, .76, 1))], "LINEAR"); one = tint * tint * ((core + (u * -1.1).exp() * .035) * (q ** 5.0) * br * g.step(1.0 - S, 1.18 - S, q) * (.50 + belt * 1.3)); stars = one if stars is None else stars + one
    # the milky way: the light of stars too small to see, warm in the middle, blue and rose at the edges, cut by dark lanes
    cl = g.noise(d + (g.noise(d, 3.0, 3, color=True) - (.5, .5, .5)) * .22, 4.2, 8, .60); lane = g.noise(d * (1.0, .55, 1.0) + (g.noise(d, 5.0, 4, color=True) - (.5, .5, .5)) * .16 + (3, 1, 2), 5.0, 8, .62); core = (wob * wob * -210.0).exp()
    dust = g.step(.475, .60, lane) * g.step(.05, .55, core) * .86; cloud_ = belt * g.step(.22, .80, cl) * .60 + core * (g.step(.26, .74, cl) * .95 + .30); grain = g.lerp(g.noise(d, 150.0, 5, .80), .05, 1.95)
    glowc = g.mix(core, (.24, .28, 1.0), (1.0, .56, .27)); glowc = g.mix(g.step(.52, .72, g.noise(d + (7, 7, 7), 3.4, 5, .6)) * .55, glowc, (1.0, .16, .52)); stars = stars + glowc * (cloud_ * grain * (1.0 - dust) * e["milk"] * .175)
    clear = (1.0 - amount * .8) * g.step(.02, .25, z)
    col = col + (disc * (1.0 - amount * .5) + stars * clear) * eye
    b = g.node("ShaderNodeBackground"); g.put(b.inputs[0], col); g.put(b.inputs[1], 1.0); o = g.node("ShaderNodeOutputWorld"); w.node_tree.links.new(b.outputs[0], o.inputs[0])
    w.cycles.sampling_method = "MANUAL"; w.cycles.sample_map_resolution = 512
    return w


LAMPS = dict(river_sun=("SUN",), river_water=("AREA", "RECTANGLE", 30, 9, (-3.5, 17, -1.1), (0, -1.5, 5.2), 1700),
             river_up=("AREA", "DISK", 3.0, 0, (0, .8, 1.95), (0, .8, 9), 230), river_heart=("POINT", 46, (0, 1.85, .95), .42), river_ripple=("POINT", 420, (-.4, 1.7, 1.92), .035), river_top=("AREA", "DISK", 2.4, 0, (0, 0, 10.4), (0, 0, 0), 260), river_down=("AREA", "DISK", 5.0, 0, (0, 1.2, 3.7), (0, 1.2, -9), 62), river_back=("AREA", "RECTANGLE", 15, 3.0, (0, -7.6, 1.25), (0, 3, .9), 230), river_sky_far=("SOFT", 1.15, (0, -.62, .78)))


def ripple(l):
    """Sunlight thrown up by the moving water: a net of bright lines that wanders over the underside of the roof. Nothing goes down on the people."""
    l.use_nodes = True; l.node_tree.nodes.clear(); g = G(l.node_tree); t = g.group(env())["t"]; x, y, z = g.sep(g.geo("Incoming")); k = 5.0 / z.abs().max(.12); p = g.xyz(x * k, y * k * .62, 0) + g.xyz(t * .10, t * -.22, 0)
    w = (g.noise(p, .55, 2, .5, w=t * .22, color=True) - (.5, .5, .5)) * 2.3; net = None
    for s, off, spd in ((.95, 0.0, .34), (1.7, 5.0, .46)):
        r = (1.0 - (g.noise(p + w + (off, off, 0), s, 1, .4, w=t * spd + off) - .5).abs() * 5.2).max(0.0) ** 3.6; net = r if net is None else net * .8 + r * .55
    soft = g.step(.30, .70, g.noise(p + (2, 9, 0), .28, 1, w=t * .12)); up = g.step(.02, .30, g.geo("Normal").dot((0, 0, 1)))
    em = g.node("ShaderNodeEmission"); g.put(em.inputs[1], (net * g.lerp(soft, .25, 1.0) * 1.5) * up); o = g.node("ShaderNodeOutputLight"); l.node_tree.links.new(em.outputs[0], o.inputs[0])


def ring(l):
    """A soft warm lamp in the middle of the circle, as if the flowers and the hearts were giving light: strong sideways on the faces, weak straight down so that the cloth does not burn out."""
    l.use_nodes = True; l.node_tree.nodes.clear(); g = G(l.node_tree); _, _, z = g.sep(g.geo("Incoming")); em = g.node("ShaderNodeEmission"); g.put(em.inputs[1], g.step(.92, .30, z.abs(), .10, 1.0)); o = g.node("ShaderNodeOutputLight"); l.node_tree.links.new(em.outputs[0], o.inputs[0])


def place(n, t):
    """Where a lamp stands: the glow of the water comes from below the sun, the cool light from behind us, so both move for the morning. (Nothing of the room is seen between 28.5 and 56 s.)"""
    a = LAMPS[n]; at, to = (a[4], a[5]) if t < 45 else {"river_water": ((14.2, 10.0, -1.1), (-1.2, -1.0, 4.6)), "river_back": ((-6.0, -5.0, 1.35), (1.5, 2.0, .9))}[n]
    return at, tuple((mathutils.Vector(to) - mathutils.Vector(at)).to_track_quat("-Z", "Y"))


def lamps(col):
    out = {}
    for n, a in LAMPS.items():
        o = bpy.data.objects.get(n)
        if not o:
            l = bpy.data.lights.new(n, "SUN" if a[0] == "SOFT" else a[0]); o = bpy.data.objects.new(n, l); col.objects.link(o)
            if a[0] == "POINT":
                l.shadow_soft_size = a[3]; o.location = a[2]; o.visible_camera = o.visible_glossy = o.visible_transmission = False; (ripple if n == "river_ripple" else ring)(l)
            elif a[0] == "SOFT":                                          # the whole bright sky behind us, for the far bank: that is the side of the trees we see. The roof keeps it out of the room
                l.type = "SUN"; l.angle = math.radians(95); o.visible_glossy = False; o.rotation_mode = "QUATERNION"; o.rotation_quaternion = mathutils.Vector(a[2]).to_track_quat("Z", "Y")
            elif a[0] == "SUN":
                l.angle = math.radians(.75); o.rotation_mode = "QUATERNION"
            else:
                l.shape = a[1]; l.size = a[2]; l.size_y = a[3] or 1; o.location = a[4]; o.rotation_mode = "QUATERNION"
                o.rotation_quaternion = (mathutils.Vector(a[5]) - mathutils.Vector(a[4])).to_track_quat("-Z", "Y")
                o.visible_camera = o.visible_glossy = o.visible_transmission = False
        out[n] = o
    return out


def merge():
    """After loading an asset that brought its own copy of river_env or river_horizon: keep one of each."""
    for base in ("river_env", "river_horizon"):
        all_ = sorted((t for t in bpy.data.node_groups if t.name == base or t.name.startswith(base + ".")), key=lambda t: (t.animation_data is None, len(t.name)))
        for t in all_[1:]:
            t.user_remap(all_[0]); bpy.data.node_groups.remove(t)
        if all_:
            all_[0].name = base
