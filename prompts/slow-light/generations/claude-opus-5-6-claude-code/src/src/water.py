"""Water and night sky for the land. Inside Blender."""
import bpy, math, numpy as np
import world, slowlight as SL
from land_scene import grid
def stars(strength=1.0):
    """Adds tex/stars.exr to the sky, only for eyes and mirrors, not as light."""
    w = bpy.context.scene.world; nt = w.node_tree; k = SL.Nodes(nt); bg = nt.nodes["Background"]; old = bg.inputs[0].links[0].from_socket; D = k.new("ShaderNodeTexCoord").outputs["Generated"]; s = k.sep(D); m = k.m; az = m("MULTIPLY", m("ARCTAN2", s[0], s[1]), 180 / math.pi); el = m("MULTIPLY", m("ARCSINE", s[2]), 180 / math.pi)
    im = k.image("tex/stars.exr", k.xyz(m("DIVIDE", m("ADD", az, 75.0), 150.0), m("DIVIDE", m("ADD", el, 2.0), 64.0)), ext="CLIP"); lp = k.new("ShaderNodeLightPath"); on = m("MINIMUM", m("ADD", lp.outputs["Is Camera Ray"], m("ADD", lp.outputs["Is Glossy Ray"], lp.outputs["Is Singular Ray"])), 1.0); k.put(bg.inputs[0], k.v("ADD", old, k.v("SCALE", im, scale=m("MULTIPLY", on, strength))))
def pool_material(mirror=.8):
    """Dead still water over black rock. Eyes tuned to the dark see more of the reflection than ours would, so it never drops below `mirror` at a low angle."""
    m, k, out = SL.material("pool"); lw = k.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = .5; f = k.step(lw.outputs["Facing"], .25, .85, .16, mirror); gl = k.new("ShaderNodeBsdfGlossy"); gl.inputs["Roughness"].default_value = 0; k.put(gl.inputs[0], (1, 1, 1, 1)); tr = k.new("ShaderNodeBsdfTransparent"); k.put(tr.inputs[0], (.10, .13, .14, 1)); mx = k.new("ShaderNodeMixShader"); k.put(mx.inputs[0], f); k.put(mx.inputs[1], tr.outputs[0]); k.put(mx.inputs[2], gl.outputs[0]); k.put(out.inputs[0], mx.outputs[0]); return m
def river_material(night):
    """Shallow, fast, dark water. It mirrors the night side of the sky and the sunlit cliffs; it wrinkles where the bed is shallow and is white only where it breaks. Waves and foam run downstream with time."""
    m, k, out = SL.material("river"); P = k.new("ShaderNodeNewGeometry").outputs["Position"]; M, S = k.m, k.step; f = k.attr("flow", "Vector"); s, w, white = k.sep(f); d = k.v("DISTANCE", P, tuple(world.EYE)); late = clock(k); run = lambda v: M("SUBTRACT", s, M("MULTIPLY", late, v)); st = k.xyz(M("MULTIPLY", run(1.15), .42), w, M("MULTIPLY", late, .10))
    riff = S(k.noise(k.xyz(M("MULTIPLY", s, .05), M("MULTIPLY", w, .11), 3), 1.0, 4, .6), .47, .66)                                       # shallows: these stay where they are, the wrinkles run through them
    waves = M("ADD", M("MULTIPLY", k.noise(k.xyz(run(.9), M("MULTIPLY", w, .7), M("MULTIPLY", late, .16)), .55, 3, .5), M("ADD", .05, M("MULTIPLY", riff, .11))), M("MULTIPLY", k.noise(k.xyz(run(1.3), M("MULTIPLY", w, .55), M("ADD", 7.0, M("MULTIPLY", late, .3))), 2.4, 4, .62), M("ADD", .010, M("MULTIPLY", riff, .055)))); bp = k.new("ShaderNodeBump"); k.put(bp.inputs["Height"], waves); bp.inputs["Distance"].default_value = 1; bp.inputs["Strength"].default_value = .55
    b = k.new("ShaderNodeBsdfPrincipled"); k.put(b.inputs["Base Color"], (.030, .034, .030, 1)); k.put(b.inputs["Roughness"], S(d, 60, 240, .06, .16)); b.inputs["IOR"].default_value = 1.33; k.put(b.inputs["Normal"], bp.outputs[0])
    white = M("MAXIMUM", white, M("MULTIPLY", riff, .42)); lace = M("ADD", M("MULTIPLY", k.noise(st, .9, 6, .66), .62), M("MULTIPLY", k.noise(st, 3.6, 4, .7), .38)); foam = M("MULTIPLY", S(lace, M("SUBTRACT", .74, M("MULTIPLY", white, .30)), M("SUBTRACT", .82, M("MULTIPLY", white, .28))), S(white, .02, .25)); fc = k.mix(lace, (.55, .58, .59, 1), (.86, .88, .88, 1)); fd = k.new("ShaderNodeBsdfDiffuse"); k.put(fd.inputs[0], fc)
    x = k.new("ShaderNodeMixShader"); k.put(x.inputs[0], S(d, 84, 116)); k.put(x.inputs[1], fd.outputs[0]); k.put(x.inputs[2], SL.use(k, fc, night=night)[0]); ice = k.new("ShaderNodeMixShader"); k.put(ice.inputs[0], M("MULTIPLY", foam, .92)); k.put(ice.inputs[1], b.outputs[0]); k.put(ice.inputs[2], x.outputs[0]); y = k.new("ShaderNodeMixShader"); k.put(y.inputs[0], S(d, 780, 1000)); k.put(y.inputs[1], ice.outputs[0]); k.put(y.inputs[2], SL.use(k, k.mix(lace, (.55, .64, .74, 1), (.82, .87, .93, 1)), night=night)[0]); k.put(out.inputs[0], y.outputs[0]); return m
def clock(k):
    """Seconds of film time minus the time the light needs to reach us: what every place in the water shows now. water.show() moves it."""
    t = k.new("ShaderNodeValue"); t.name = "Water Time"; e = k.new("ShaderNodeCombineXYZ"); e.name = "Water Eye"
    for i in range(3): e.inputs[i].default_value = world.EYE[i]
    return k.m("SUBTRACT", t.outputs[0], k.m("DIVIDE", k.v("DISTANCE", k.new("ShaderNodeNewGeometry").outputs["Position"], e.outputs[0]), world.C))
def fall_material(night):
    """Loose drops: white where the sun gets to them, blue-grey in the shade."""
    m, k, out = SL.material("falls"); n = k.new("ShaderNodeNewGeometry").outputs["Normal"]; k.put(out.inputs[0], SL.use(k, k.mix(k.attr("tone", "Fac"), (.62, .66, .70, 1), (.86, .88, .90, 1)), n, night=night, bounce=.6)[0]); return m
def sheet_material(night):
    """Curtains of falling water. Threads and gaps are laid out in seconds since the lip, so they stretch as the water speeds up; the pattern slides down with time."""
    m, k, out = SL.material("curtains"); M, S = k.m, k.step; a, tau, own = k.sep(k.attr("water", "Vector")); s, h, thick = k.sep(k.attr("part", "Vector")); born = M("SUBTRACT", tau, clock(k)); o = M("MULTIPLY", own, 57.0)
    pulse = k.noise(k.xyz(M("MULTIPLY", a, .55), M("MULTIPLY", born, 1.1), o), 1.0, 3, .6); rope = k.noise(k.xyz(M("MULTIPLY", a, 1.7), M("MULTIPLY", born, .9), o), 1.0, 3, .55); thread = k.noise(k.xyz(M("MULTIPLY", a, 6.5), M("MULTIPLY", born, 2.3), o), 1.0, 5, .68, .25); drops = k.noise(k.xyz(M("MULTIPLY", a, 9.0), M("MULTIPLY", born, 13.0), o), 1.0, 3, .7)
    body = M("ADD", M("ADD", M("MULTIPLY", rope, .34), M("MULTIPLY", pulse, .24)), M("ADD", M("MULTIPLY", thread, .30), M("MULTIPLY", drops, M("MULTIPLY", h, .34)))); body = M("SUBTRACT", body, M("MULTIPLY", h, .17)); side = M("SUBTRACT", 1.0, M("POWER", M("ABSOLUTE", s), 2.6)); have = M("MULTIPLY", thick, side)
    lo = M("SUBTRACT", .635, M("MULTIPLY", have, .33)); alpha = S(body, lo, M("ADD", lo, M("ADD", .045, M("MULTIPLY", h, .05)))); alpha = M("MULTIPLY", alpha, S(side, 0.0, .22, 0.0, 1.0)); alpha = M("MULTIPLY", alpha, S(h, .0, .10, M("MINIMUM", M("ADD", .30, thick), 1.0), M("MINIMUM", M("ADD", .42, thick), 1.0)))
    dens = S(body, lo, M("ADD", lo, .30)); white = S(h, .0, .16, .35, 1.0); c = k.mix(M("MULTIPLY", dens, white), (.24, .29, .31, 1), (.90, .92, .93, 1)); bp = k.new("ShaderNodeBump"); k.put(bp.inputs["Height"], M("ADD", M("MULTIPLY", thread, .30), M("MULTIPLY", rope, .55))); bp.inputs["Distance"].default_value = 1.0; bp.inputs["Strength"].default_value = .8
    tr = k.new("ShaderNodeBsdfTransparent"); mx = k.new("ShaderNodeMixShader"); k.put(mx.inputs[0], alpha); k.put(mx.inputs[1], tr.outputs[0]); k.put(mx.inputs[2], SL.use(k, c, bp.outputs[0], night=night, bounce=.7)[0]); k.put(out.inputs[0], mx.outputs[0]); return m
def ice_material(night):
    """Old ice hung on rock: milky at the edges, blue-green and dark in the depth, dirty in places, white with frost on top."""
    m, k, out = SL.material("ice"); M, S = k.m, k.step; tone, h, _ = k.sep(k.attr("ice", "Vector")); g = k.new("ShaderNodeNewGeometry"); P = g.outputs["Position"]; n = k.noise(k.v("MULTIPLY", P, (1, 1, .22)), .55, 5, .62); c = k.mix(S(M("ADD", M("MULTIPLY", tone, .7), M("MULTIPLY", n, .7)), .45, .95), (.20, .30, .36, 1), (.66, .72, .77, 1)); c = k.mix(M("MULTIPLY", S(k.noise(k.v("MULTIPLY", P, (1, 1, .12)), .9, 4, .6), .58, .74), .55), c, (.46, .39, .30, 1)); bp = k.new("ShaderNodeBump"); k.put(bp.inputs["Height"], k.noise(k.v("MULTIPLY", P, (1, 1, .35)), 1.1, 4, .6)); bp.inputs["Distance"].default_value = .8; bp.inputs["Strength"].default_value = .6; k.put(out.inputs[0], SL.use(k, c, bp.outputs[0], night=night, bounce=.9, shade=.6)[0]); return m
_falls = {}
def fall_at(F, i, t):
    """Where the drops of fall i are at its own time t, and which of them are there: some moments the lip sends more water, some less, and that gap falls with the rest."""
    life, way = F[f"life{i}"], F[f"way{i}"]; c = t / life + F[f"start{i}"]; age = (c - np.floor(c)) * life; born = t - age; j = np.clip((way[..., 0] <= age[:, None]).sum(1) - 1, 0, 4); w = way[np.arange(len(life)), j]; dt = age - w[:, 0]; u, a, z = w[:, 1] + w[:, 4] * dt, w[:, 2] + w[:, 5] * dt, w[:, 3] + w[:, 6] * dt - 4.905 * dt * dt
    rp = F[f"rope{i}"]; q = lambda f, k: .5 + .5 * np.sin(born * f + rp * 7.7 + k * way[:, 0, 2]); flow = np.clip(.62 * (.55 * q(5.1, 1.9) + .45 * q(11.3, -4.3) + .40 * q(2.3, .8) + .60 * q(19.0, 7.0)), 0, 1) ** 1.6 * 1.25 + .06; on = F[f"luck{i}"] < flow; A, al, ac = F[f"at{i}"], F[f"along{i}"], F[f"across{i}"]; return np.stack([A[0] + al[0] * u + ac[0] * a, A[1] + al[1] * u + ac[1] * a, z], -1)[on], (F[f"size{i}"] * np.where(j >= 4, .8, 1.0))[on], F[f"start{i}"][on]
def show(t=0.0, eye=None):
    """Moves all water to film time t, seen from eye: falls and river run on their own late time."""
    eye = np.array(world.EYE if eye is None else eye, float); F = _falls["data"]
    for i in range(int(F["falls"])):
        A = F[f"at{i}"]; P, r, tone = fall_at(F, i, t - math.hypot(A[0] - eye[0], A[1] - eye[1]) / world.C + 400.0); name = f"fall{i}"; pc = bpy.data.pointclouds.new(name); pc.resize(len(P)); pc.attributes["position"].data.foreach_set("vector", P.astype("f4").ravel()); (pc.attributes.get("radius") or pc.attributes.new("radius", "FLOAT", "POINT")).data.foreach_set("value", r.astype("f4")); pc.attributes.new("tone", "FLOAT", "POINT").data.foreach_set("value", tone.astype("f4")); pc.materials.append(_falls["mat"]); o = bpy.data.objects.get(name)
        if o is None: o = bpy.data.objects.new(name, pc); bpy.context.collection.objects.link(o); o.visible_diffuse = False
        else: old = o.data; o.data = pc; bpy.data.pointclouds.remove(old)
    for m in bpy.data.materials:
        if m.node_tree and "Water Time" in m.node_tree.nodes:
            N = m.node_tree.nodes; N["Water Time"].outputs[0].default_value = t
            for i in range(3): N["Water Eye"].inputs[i].default_value = eye[i]
def solid(name, v, f, mat, **at):
    me = bpy.data.meshes.new(name); me.vertices.add(len(v)); me.vertices.foreach_set("co", v.astype("f4").ravel()); me.loops.add(f.size); me.loops.foreach_set("vertex_index", f.astype("i4").ravel()); me.polygons.add(len(f)); me.polygons.foreach_set("loop_start", np.arange(0, f.size, 4, dtype="i4")); me.polygons.foreach_set("use_smooth", np.ones(len(f), bool))
    for k, q in at.items(): me.attributes.new(k, "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.concatenate([q, np.zeros((len(q), 3 - q.shape[1]), "f4")], 1).astype("f4").ravel())
    me.update(); me.materials.append(mat); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); return o
def load(px=2.5, night=.05, t=0.0):
    z = np.load(SL.DATA / f"mesh_water_{px:g}.npz"); o = {"pool": grid("pool", z["pool"], pool_material(), wrap=True)}; rm, im = river_material(night), ice_material(night)
    for j in range(int(z["rivers"])): o[f"river{j}"] = grid(f"river{j}", z[f"river{j}"], rm, flow=z[f"rs{j}"])
    for j in range(int(z["ices"])): x = o[f"ice{j}"] = solid(f"ice{j}", z[f"ice{j}"], z[f"ifa{j}"], im, ice=z[f"icl{j}"]); x.visible_diffuse = False
    sm = sheet_material(night); cy = bpy.context.scene.cycles; cy.transparent_max_bounces = max(cy.transparent_max_bounces, 40)
    for j in range(int(z["sheets"])): x = o[f"sheet{j}"] = solid(f"sheet{j}", z[f"sheet{j}"], z[f"shf{j}"], sm, water=z[f"sha{j}"], part=z[f"shb{j}"]); x.visible_diffuse = False
    F = np.load(SL.DATA / "falls.npz"); _falls.update(data={k: F[k] for k in F.files}, mat=fall_material(night)); show(t); return o
