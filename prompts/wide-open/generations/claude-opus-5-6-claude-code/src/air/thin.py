"""Everything thin in the air in ONE object: the pane in front of the eyes, dust specks, smoke threads, lace. One object, because the rays that measure
depth and sunlight can then tell our own things from the room (Self Hit of the Raycast node). Geometry nodes place every point for the film time that is keyed."""
import math
import bpy
import numpy as np
from nodes import G, V, material, finish
import dust, lace, visor
from dust import attr, named, store, tree

TINTS = [(0, (.55, .74, 1.0)), (.16, (.46, .92, .95)), (.30, (1.0, .82, .52)), (.46, (1.0, .56, .62)), (.60, (.80, .60, 1.0)), (.74, (.56, .95, .66)), (.88, (1.0, .70, .84)), (1, (.55, .74, 1.0))]


def lace_material():
    """Smoke: soft strands inside every thread, a thin film in the petals. No light of its own to speak of: the low sun shines through it from behind, the sky fills the shade with blue."""
    m, g = material("air lace"); T = g.val("time"); S = g.vec(g.val("sun x"), g.val("sun y", 1), g.val("sun z", .1)); sun = g.vec(g.val("lsun r"), g.val("lsun g"), g.val("lsun b")); sky = g.vec(g.val("lsky r"), g.val("lsky g"), g.val("lsky b")); low = g.vec(g.val("llow r"), g.val("llow g"), g.val("llow b")); gain = g.val("lace gain", 1.0)
    c, q, al = g.attr("corner"), g.attr("seed3"), g.attr("alpha", "Fac"); s, along, hue, rnd = c.x, c.y, q.y, q.z; veil = al < 0.0; a = g.abs(al); P, N = g.geo("Position"), g.geo("Normal"); D = g.geo("Incoming") * -1.0; size = g.attr("size", "Fac"); run = g.mix(along / (size * 5.0), (T - along) * 3.0, g.step(.4, .6, g.attr("run", "Fac")) * g.step(1.6, 1.4, g.attr("run", "Fac")))
    dens = None
    for i, (w, amp, reach) in enumerate(((.17, .34, .55), (.065, .46, 1.0), (.055, .38, 1.35))):
        mid = (g.noise(g.vec(run * (.30 + .1 * i), rnd * 71.0 + i * 9.0, T * .14), 1.6, 1) - .5) * reach; x = (s - mid) / w; e_ = g.exp(x * x * -1.0) * amp * g.step(.26, .68, g.noise(g.vec(run * (.55 + .2 * i), rnd * 33.0 + i * 5.0, T * .22), 1.3, 2)); dens = e_ if dens is None else dens + e_
    film = g.max(1.0 - s * s, 0.0); dens = dens * g.step(.22, .72, g.noise(g.vec(run * .16, rnd * 17.0, T * .10), 1.4, 2)) * 1.25 + film * film * film * .15
    sheet = g.math("POWER", g.max(1.0 - s, 0.0), 1.7) * (.10 + .42 * g.noise(g.vec(run * 1.1, s * 1.2, rnd * 50.0 + T * .1), 2.0, 2)) * .80
    puff = g.step(.36, .10, g.attr("way", "Fac")); body = g.max(1.0 - s * s, 0.0); dens = g.mix(dens, body * body * g.step(.30, .72, g.noise(P * (1.0, 1.0, .7) - g.vec(rnd * .05, T * -.10, T * -.16), 11.0, 2)) * .20, puff)          # near the lips a cloud, no threads
    k = g.mix(dens, sheet, veil) * a * gain * g.step(.18, .5, g.noise(P - g.vec(0, T * .05, T * -.06), 1.7, 2) + .16)
    crumb = g.attr("loose", "Fac"); k = k * g.mix(1.0, g.step(crumb * .80, crumb * .80 + .24, g.noise(g.vec(run * .75, s * .5, rnd * 90.0), 1.6, 2)) * 1.35, g.step(0.0, .25, crumb))      # the thread breaks into crumbs of light
    cos = g.max(g.dot(D, S), 0.0); lit = visor.lit(g, P + S * .004, S); wy = g.attr("way", "Fac"); lit = g.mix(lit, .50, g.step(.24, .50, wy) * g.step(1.25, .80, wy) * .9) * (.45 + .55 * visor.gobo(g, P, S, T))          # beside the head its hard shadow would cut the smoke like scissors
    through = .16 + .95 * g.math("POWER", cos, 6.0)
    tone = g.ramp(g.fract(hue), [(0, (1.0, .72, .34)), (.25, (1.0, .44, .50)), (.5, (.66, .52, 1.0)), (.72, (.42, .86, 1.0)), (1, (1.0, .72, .34))])
    pale = 1.0 - .85 * g.step(.50, .12, g.attr("way", "Fac"))             # breath near the lips has no colour of its own yet
    e = sun * (lit * through * .78) * g.mix((1, 1, 1), tone, .72 * pale) + (low * (.10 + .52 * g.math("POWER", cos, 2.0)) + sky * (.55 + .45 * (1.0 - pale))) * g.mix((1, 1, 1), tone, .85 * pale)
    rn = g.attr("run", "Fac"); pot = (rn > .5) * (rn < 1.5); knot = g.step(.30, .74, g.noise(g.vec((T - along) * 1.5, rnd * 23.0, T * .06), 1.0, 1)) * .95 + .34; fold = .20 + 1.6 * g.noise(P * (1.0, 1.0, .55) - g.vec(0, T * -.02, T * .22), 5.5, 3, .6); soft = g.max(1.0 - s * s, 0.0)
    k = g.mix(k, soft * soft * knot * fold * a, pot); e = g.mix(e, sky * (.44, .50, .58) + low * (.16 * cos * cos) + sun * (lit * .055 * g.math("POWER", cos, 8.0)), pot)
    column = g.attr("run", "Fac") > 1.5; wave = pulses(g, along); lamp = g.mix((1.0, .50, .14), (1.0, .30, .26), g.step(.3, .7, hue))
    kc = g.step(.24, .72, g.noise(g.vec(along * 11.0 - T * 1.1, rnd * 23.0, T * .15), 1.0, 1)) * .95 + .16; fc = .30 + 1.4 * g.noise(g.vec(along * 26.0 - T * 1.7, s * 1.3 + rnd * 40.0, T * .3), 1.6, 2)
    k = g.mix(k, soft * soft * kc * fc * a * .50 * (.40 + 1.0 * wave), column); e = g.mix(e, sky * .55 + low * .30 + lamp * (wave * 2.3), column)
    lp = g.new("ShaderNodeLightPath"); cam = V(g, lp.outputs["Is Camera Ray"], "f"); gone = g.exp(k * -.50 * (1.0 - .8 * column) * (1.0 - .55 * pot))
    finish(g, g.add(g.surface("ShaderNodeBsdfTransparent", Color=g.mix((1, 1, 1), g.vec(gone, gone, gone), cam)), g.surface("ShaderNodeEmission", Color=e, Strength=k * cam))); m.cycles.emission_sampling = "NONE"; return m


def helix(g, h, turn, rnd, T):
    """The way up into the roof hole: wide and slow below, wound tight above."""
    tight = g.val("tight", 0.0); spin = g.val("column spin", 0.0); r = (2.15 * g.math("POWER", g.max(1.0 - h, 0.0), 1.3) + .30) * (1.0 - .42 * tight) * (.82 + .36 * rnd); a = turn * 6.2832 + (.42 + 1.55 * tight) * 6.2832 * g.math("POWER", g.max(h, 0.0), .85) + spin
    n = g.noise(g.vec(h * 5.0 - T * .55, turn * 7.0, T * .12), 1.0, 1, color=True) - (.5, .5, .5); n2 = g.noise(g.vec(h * 17.0 - T * .9, turn * 11.0 + 3.0, T * .2), 1.0, 1, color=True) - (.5, .5, .5); return g.vec(g.cos(a) * r, g.sin(a) * r, 1.2 + 7.35 * h) + n * (r * .62) + n2 * (r * .20)


def pulses(g, h):
    """One fresh pulse of light starts up the column on every beat and takes two and a half beats to the top."""
    b = g.fract(g.val("raw beat", 0.0)); s = None
    for n in range(3):
        x = (h - (b + n) / 2.5) / .085; e = g.exp(x * x * -1.0); s = e if s is None else s + e
    return s


def build(n_dust=6500, near=260, lace_share=1.0, with_lace=True, with_column=True, still=False):
    cols = dict(home=[], tan=[], corner=[], seed3=[], size=[], kind=[], mid=[], nor=[], spin=[], way=[]); faces, mats, n = [], [], 0
    def block(kind, home, corner, f, tan=None, seed3=None, size=None, mid=None, nor=None, spin=None, way=None):
        nonlocal n
        m = len(home); z = np.zeros((m, 3)); cols["home"].append(home); cols["corner"].append(corner); cols["tan"].append(z if tan is None else tan); cols["seed3"].append(z if seed3 is None else seed3); cols["size"].append(np.zeros(m) if size is None else size); cols["mid"].append(z if mid is None else mid); cols["nor"].append(z if nor is None else nor); cols["spin"].append(np.zeros(m) if spin is None else spin); cols["way"].append(np.full(m, 9.0) if way is None else way); cols["kind"].append(np.full(m, float(kind))); faces.append(np.asarray(f) + n); mats.append(np.full(len(f), kind)); n += m
    a = .06; pane = np.array([(-a, -a, .0052), (a, -a, .0052), (a, a, .0052), (-a, a, .0052)]); block(0, pane, pane * 0, [[0, 1, 2, 3]])
    c, r = dust.homes(n_dust, near, 11); s = r.random((n_dust, 3)); size = .00011 + .00022 * r.random(n_dust) ** 3
    block(1, np.repeat(c, 4, 0), np.tile([(-1., -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], (n_dust, 1)), np.arange(4 * n_dust).reshape(-1, 4), seed3=np.repeat(s, 4, 0), size=np.repeat(size, 4))
    if with_lace:
        L = lace.ribbons(still=still); k = r.choice(len(L["was"]), 1500, replace=False); c = L["was"][k] + r.normal(0, .02, (1500, 3)); s = r.random((1500, 3)); on = 14.02 + .75 * r.random(1500)          # dust of light, where the threads were
        block(1, np.repeat(c, 4, 0), np.tile([(-1., -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)], (1500, 1)), np.arange(6000).reshape(-1, 4), seed3=np.repeat(s, 4, 0), size=np.repeat(.00022 + .00040 * r.random(1500) ** 2, 4), tan=np.repeat(np.stack([on, on * 0, on * 0], 1), 4, 0))
        block(2, L["p"], np.stack([L["side"], L["along"], L["w"]], 1), L["faces"], tan=L["tan"], seed3=np.stack([L["birth"], L["hue"], L["rnd"]], 1), size=L["size"], mid=L["mid"], nor=L["nor"], spin=L["spin"], way=L["way"])
    # threads of smoke from the pot beside the healer: along = seconds since that bit of smoke left the pot
    r = np.random.default_rng(23); K, M = 5, 190; age = np.linspace(0, 1, M) ** 1.15 * 8.0; q = [np.zeros((0, 3))] * 0; cor, sd, fc = [], [], []
    for j in range(K):
        cor.append(np.stack([np.tile([-1.0, 1.0], M), np.repeat(age, 2), np.full(2 * M, r.uniform(.45, 1.0))], 1)); sd.append(np.tile((j / K, .72 + .1 * r.random(), r.random()), (2 * M, 1))); i = 2 * M * j + 2 * np.arange(M - 1); fc.append(np.stack([i, i + 1, i + 3, i + 2], 1))
    cor, sd = np.concatenate(cor), np.concatenate(sd); block(3, np.tile(np.array(visor.HEAL, float), (len(cor), 1)), cor, np.concatenate(fc), seed3=sd, size=np.full(len(cor), .010))
    if with_column:                                  # threads of the column that is drawn up into the roof: corner y = height, 0 to 1
        K, M = 11, 260; hh = np.linspace(0, 1, M); cor, sd, fc = [], [], []
        for j in range(K):
            cor.append(np.stack([np.tile([-1.0, 1.0], M), np.repeat(hh, 2), np.full(2 * M, r.uniform(.5, 1.0))], 1)); sd.append(np.tile((j / K + r.normal(0, .02), r.random(), r.random()), (2 * M, 1))); i = 2 * M * j + 2 * np.arange(M - 1); fc.append(np.stack([i, i + 1, i + 3, i + 2], 1))
        cor, sd = np.concatenate(cor), np.concatenate(sd); block(4, np.zeros((len(cor), 3)), cor, np.concatenate(fc), seed3=sd, size=np.full(len(cor), .022))
    f = np.concatenate(faces); m = bpy.data.meshes.new("air thin"); m.vertices.add(n); m.loops.add(f.size); m.polygons.add(len(f)); m.loops.foreach_set("vertex_index", f.ravel().astype(np.int32)); m.polygons.foreach_set("loop_start", np.arange(0, f.size, 4, dtype=np.int32)); home = np.concatenate(cols["home"]); m.vertices.foreach_set("co", home.astype(np.float32).ravel())
    for k, v in cols.items():
        v = np.concatenate(v); attr(m, k, "FLOAT_VECTOR" if v.ndim == 2 else "FLOAT", v)
    for x in (visor.build(), dust.dust_material(), lace_material()):
        m.materials.append(x)
    m.polygons.foreach_set("material_index", np.minimum(np.concatenate(mats), 2).astype(np.int32)); m.update(calc_edges=True); o = bpy.data.objects.new("air thin", m); t = place(still); md = o.modifiers.new("air thin", "NODES"); md.node_group = t
    for q in ("diffuse", "glossy", "transmission", "volume_scatter", "shadow"):
        setattr(o, "visible_" + q, False)
    return o


def rotate(g, v, axis, angle):
    n = g.new("ShaderNodeVectorRotate", rotation_type="AXIS_ANGLE"); g.put(n.inputs["Vector"], v); g.put(n.inputs["Axis"], axis); g.put(n.inputs["Angle"], angle); return V(g, n.outputs[0], "v")


def place(still_=False):
    t, g, geo, out = tree("air thin"); T = g.val("time"); kind = named(g, "kind", "FLOAT"); home, seed, corner, size, tan = named(g, "home"), named(g, "seed3"), named(g, "corner"), named(g, "size", "FLOAT"), named(g, "tan")
    # the camera itself, whatever moves it
    info = g.new("GeometryNodeObjectInfo", name="camera", transform_space="ORIGINAL"); cam = V(g, info.outputs["Location"], "v")
    def axis(v):
        n = g.new("FunctionNodeRotateVector"); n.inputs[0].default_value = v; g.l.new(info.outputs["Rotation"], n.inputs[1]); return V(g, n.outputs[0], "v")
    R, U, F = axis((1, 0, 0)), axis((0, 1, 0)), axis((0, 0, -1))
    def setpos(geo, k, p):
        n = g.new("GeometryNodeSetPosition"); g.l.new(geo, n.inputs["Geometry"]); c = g.new("FunctionNodeCompare", data_type="FLOAT", operation="EQUAL"); g.put(c.inputs[0], kind); c.inputs[1].default_value = float(k); c.inputs["Epsilon"].default_value = .1; g.l.new(c.outputs[0], n.inputs["Selection"]); g.put(n.inputs["Position"], p); return n.outputs[0]
    x = setpos(geo, 0, cam + R * home.x + U * home.y + F * home.z)
    # dust: discs already as large as their blur, so that the lens finds them and they do not flicker
    focus, lens, px, show = g.val("focus", 3.0), g.val("lens", .004), g.val("pixel", .00045), g.val("dust", 1.0)
    own = g.min(corner.z, 1.0); since = T - tan.x; there = g.mix(1.0, g.step(0.0, .35, since) * g.step(4.6, 1.8, since), own); since = g.max(since, 0.0)
    p = dust.path(g, home, seed, T) + g.vec((home.x * .10 + (seed.x - .5) * .16) * since, (seed.y - .5) * .16 * since, (.13 - .032 * since) * since) * own; dz = g.dot(p - cam, F); r0 = size * g.mix(g.min(show, 1.0), 1.0, own) * there; coc = lens * g.abs(focus - dz) / focus * .5; dp = g.max(dz, .01) * px * .85; r2 = r0 * r0 + coc * coc + dp * dp
    rad = g.sqrt(r2) * g.step(.05, .10, dz) * g.step(0.0, .02, show) * (there > .001); x = store(g, x, "centre", p); bright = r0 * r0 / r2 * g.step(.026, .012, g.sqrt(r2) / g.max(dz, .05))
    x = setpos(x, 1, p + (R * corner.x + U * corner.y) * rad)
    # smoke from the pot. A bit of smoke keeps the bend it got when it left, the bend only grows: so the curls travel with it
    def trail(a):
        e = T - a; up = .30 * a - .010 * a * a; A1 = g.step(.9, 5.5, a) * .62; A2 = g.step(1.2, 4.0, a) * .13; fan = seed.x - .5
        n1 = g.noise(g.vec(e * .42, fan * .9, a * .05), 1.0, 1, color=True) - (.5, .5, .5); n2 = g.noise(g.vec(e * 1.05, fan * 1.6 + 7.0, a * .10), 1.0, 1, color=True) - (.5, .5, .5)
        return home + g.vec(a * -.075, a * a * -.021, up) + (n1 * A1 + n2 * A2) * (1.0, 1.0, .75) + g.vec(g.cos(seed.x * 40.0 + e * .8), g.sin(seed.x * 40.0 + e * .8), 0) * (.0028 + .009 * a)
    a_ = corner.y; ps = trail(a_); ts = trail(a_ + .06) - ps; vs = ps - cam; ws = .0065 + .0030 * a_ + .060 * g.step(1.3, 6.5, a_); alpha_s = corner.z * g.step(0.0, .25, a_) * g.step(8.0, 3.6, a_) * g.min(g.val("threads", 1.0), 1.0) * g.step(.3, .9, g.length(vs)) * g.mix(.175, .33, g.step(.3, 2.2, a_)) / (1.0 + .10 * a_)
    x = store(g, x, "run", g.min(kind - 2.0, 2.0), "FLOAT"); x = setpos(x, 3, ps + g.unit(g.cross(ts, vs)) * (corner.x * ws * g.step(.0015, .006, alpha_s)))
    # the column
    hh = corner.y; pc = helix(g, hh, seed.x, seed.z, T); tc = helix(g, hh + .006, seed.x, seed.z, T) - pc; vc = pc - cam; wc = size * (6.0 - 2.4 * hh) * (.6 + .8 * seed.z); up_ = g.val("column up", 1.0)
    alpha_c = corner.z * g.val("column", 0.0) * g.step(0.0, .12, hh) * g.step(up_, up_ - .10, hh) * g.step(1.0, .90, hh) * (.16 + .54 * g.step(.25, .80, hh)) * g.step(.8, 2.4, g.length(vc)); x = setpos(x, 4, pc + g.unit(g.cross(tc, vc)) * (corner.x * wc * g.step(.0004, .004, alpha_c)))
    # lace: rings turn against each other, every flower opens outwards ring by ring, grows a step on every bar; from 14.015 s it comes apart thread by thread
    life, breath, steps = g.val("lace", 1.0), g.val("pulse wave", 0.0), g.val("lace step", 1.0); mid, nor, spin = named(g, "mid"), named(g, "nor"), named(g, "spin", "FLOAT")
    age = T - seed.x; form = g.step(-.05, .75, age, "SMOOTHERSTEP"); ang = spin * (T - 12.0); d0 = home - mid; far = g.length(d0); rel = far / (size * 51.0 + .001)
    late = T > 45.0; onset = g.mix(14.015 + seed.z * .50 + g.step(1.2, 0.0, rel) * .22, 62.8 + seed.z * 1.3, late); loose = g.step(0.0, 1.35, T - onset)
    d1 = rotate(g, d0, nor, ang) * ((.42 + .58 * form) * steps + .022 * g.sin(rel * 7.0 - breath * 6.2832) * form); tq = rotate(g, tan, nor, ang); dip = nor * (g.sin(rel * 4.0 - breath * 3.1416 + spin * 90.0) * .05 * far)
    q = mid + d1 + dip; n1 = g.noise(q * 1.0 + g.vec(0, T * .11, T * -.08), .9, 1, color=True) - (.5, .5, .5); n2 = g.noise(q * 1.0 + g.vec(seed.z * .5, T * .25, T * -.19), 5.0, 1, color=True) - (.5, .5, .5); n3 = g.noise(q * 1.0 + g.vec(0, T * .2, T * -.35), 2.3, 2, color=True) - (.5, .5, .5)
    n4 = g.noise(q * 1.0 + g.vec(seed.z * .9, T * .4, T * -.3), 17.0, 1, color=True) - (.5, .5, .5)
    s_ = g.min(size / .0125, 1.0); free = (1.0 - form) * .16 * s_ + loose * .07; p = q + n1 * (.075 * s_ + loose * .80) + n2 * (.017 * s_ + free * .28) + n4 * (.0045 * s_) + n3 * (loose * loose * .30 + (1.0 - form) * .10 * s_) + (g.vec(0, 0, .42) + g.unit(d0 + (0.0, 0.0, 1e-4)) * .30) * (loose * loose)
    # the stems begin at the healer's lips wherever the head is: the first metre goes along with it, and close to the lips the breath is still smooth
    way = named(g, "way", "FLOAT"); still = g.step(.20, .02, way) * (1.0 - loose); p = g.mix(p, q, still) + g.vec(g.val("lip x"), g.val("lip y"), g.val("lip z")) * g.step(.95, .0, way)
    # and the eyes and brows stay free: seen from our eyes every thread flows round them, as round a stone in a stream
    e = g.vec(g.val("face x"), g.val("face y", 3.6), g.val("face z", .72)) - cam; de = g.length(e); fw = g.unit(e); rt = g.unit(g.cross(fw, (0.0, 0.0, 1.0))); up = g.cross(rt, fw); v = p - cam; hd = g.max(g.dot(v, fw), .02); lx, ly = g.dot(v, rt) * de / hd, g.dot(v, up) * de / hd
    rho = g.sqrt((lx / .085) * (lx / .085) + (ly / .056) * (ly / .056)) + .001; r4 = rho * rho * rho * rho; more = g.math("POWER", r4 * r4 + 1.0, .125) / rho; ahead = g.step(.15, .05, hd - de) * g.step(8.0, 5.0, rho) * g.val("face free", 0.0)
    p = p + (rt * lx + up * ly) * ((more - 1.0) * ahead * hd / de)
    view = p - cam; vd = g.length(view); sidev = g.unit(g.cross(tq, view)); thread = g.max(corner.z, 0.0) * g.mix(.30, 1.0, g.step(.05, .55, g.length(home - g.vec(*(lace.HUB if still_ else lace.MOUTH))))); puff = g.step(.35, .05, way) * (1.0 - loose); thread = thread + puff * 1.15; w = size * 2.15 * (.42 + .58 * thread) * (1.0 + loose * 1.2 + (1.0 - form) * .5)
    # breath can be seen only a little way from the lips: a faint wide puff first, the drawn stem comes out of it beside the head
    alpha = corner.z * (1.0 - .86 * puff) * g.step(0.0, .16, age) * life * g.step(.12, .30, vd) * g.math("POWER", 1.0 - loose, 1.15) / (1.0 + loose * 1.0) * g.step(1.05, .62, loose + seed.z * .80) * g.mix(1.0, g.step(1.75, 2.35, p.z), g.val("lace high", 0.0))
    # the lace waits under the ground when it is not needed. It comes and goes BETWEEN two frames (600, 996, 3468 and 3912), never while the shutter is open: else the blur drags all of it 30 m through the picture
    here = g.math("MAXIMUM", (T > 599.5 / 60) * (T < 996.5 / 60), (T > 3467.5 / 60) * (T < 3912.5 / 60))
    x = store(g, x, "loose", loose * (kind < 2.5), "FLOAT"); x = store(g, x, "alpha", g.mix(g.mix(alpha, alpha_s, kind > 2.5), alpha_c, kind > 3.5), "FLOAT"); x = store(g, x, "bright", bright, "FLOAT"); p = g.mix(g.vec(0.0, 0.0, -30.0), p, here); x = setpos(x, 2, p + sidev * (corner.x * w * g.step(.006, .03, g.abs(alpha)) * (corner.z > 0.0)))
    g.l.new(x, out); return t


def rnd_(seed):
    return seed.z
