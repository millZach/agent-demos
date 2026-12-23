"""Does the sun's glint in the eye stand still from picture to picture? The film's camera, blur and light, only one giant, only the surroundings of its nearer eye. Versions: old = as before 19:00 (a nearly perfect mirror: the mirrored sun is a tenth of a picture point wide and is hit by luck), none = no wet front at all (to measure how much light the glint brings), a number = width of the glint in picture points of 1920, whatever the distance, 1.0x.5 = the same with the mirrored sun half as strong, file = as hide_mats.py has it now.
  bash designc/glint.sh hero "242-248,285-314" "old,none,0.8,1.4,2.0"        (runs this in Blender, finishes the pictures, cuts out the eyes, measures)"""
import pathlib, sys, time
ROOT = pathlib.Path(__file__).resolve().parent.parent; sys.path[:0] = [str(ROOT), str(ROOT / "src"), str(ROOT / "take")]
import bpy, numpy as np
import film, path, world
from giant import api as G
a = dict(who="hero", frames="288-293", ways="old,1.4", n="40", out="out/glint", dry="0"); a.update(x.split("=", 1) for x in sys.argv[sys.argv.index("--") + 1:]); Q = sorted({f for p in a["frames"].split(",") for f in (range(int(p.split("-")[0]), int(p.split("-")[-1]) + 1))}); t0 = time.time()
F = film.Film(1920, int(a["n"]), ["giants"], 1.0, None, [], [a["who"]], ((Q[0] - 1) / 30, (Q[-1] - 1) / 30), True, False, None); F.blur(); g = next(q for q in F.things if isinstance(q, film.Herd)).seen[a["who"]]; print(f"built {time.time() - t0:.0f} s", flush=True); sc = bpy.context.scene
wet = []
for name, kind, sock in (("cornea", "BSDF_GLOSSY", "Roughness"), ("eye", "BSDF_PRINCIPLED", "Coat Roughness")):
    nt = bpy.data.materials["giant skin " + name].node_tree; s = next(q for q in nt.nodes if q.type == kind).inputs[sock]; d = nt.nodes.new("ShaderNodeCameraData"); m = [nt.nodes.new("ShaderNodeMath") for _ in range(3)]; m[0].operation, m[1].operation, m[2].operation = "MULTIPLY", "MINIMUM", "SQRT"; m[1].inputs[1].default_value = .25; nt.links.new(d.outputs["View Distance"], m[0].inputs[0]); nt.links.new(m[0].outputs[0], m[1].inputs[0]); nt.links.new(m[1].outputs[0], m[2].inputs[0]); wet.append((nt, s, m, .035 if name == "cornea" else .05))
gl = next(q for q in wet[0][0].nodes if q.type == "BSDF_GLOSSY"); coat = next(q for q in wet[1][0].nodes if q.type == "BSDF_PRINCIPLED")
nt = wet[0][0]; tc, dot, near, mix = (nt.nodes.new(q) for q in ("ShaderNodeTexCoord", "ShaderNodeVectorMath", "ShaderNodeMapRange", "ShaderNodeMapRange")); dot.operation = "DOT_PRODUCT"; dot.inputs[1].default_value = tuple(world.to_sun()); nt.links.new(tc.outputs["Reflection"], dot.inputs[0]); near.interpolation_type = "SMOOTHSTEP"; nt.links.new(dot.outputs["Value"], near.inputs[0]); near.inputs[1].default_value, near.inputs[2].default_value = .50, .82; nt.links.new(near.outputs[0], mix.inputs[0]); mix.inputs[3].default_value = 1.
def way(w):
    if w == "file": return                                    # exactly as hide_mats.py makes it
    w, _, dim = w.partition("x"); [nt.links.remove(l) for l in list(gl.inputs[0].links)]; gl.inputs[0].default_value = (0, 0, 0, 1) if w == "none" else (1, 1, 1, 1)
    if dim: mix.inputs[4].default_value = float(dim); nt.links.new(mix.outputs[0], gl.inputs[0])          # only what is mirrored from round the sun gets dimmer, the sky stays
    for tree, s, m, first in wet:
        [tree.links.remove(l) for l in list(s.links)]; s.default_value = first
        if w not in ("old", "none"): m[0].inputs[1].default_value = float(w) / (1.287 * .112 * 960); tree.links.new(m[2].outputs[0], s)
real = F.set_time; assert a["ways"] == "file" or "file" not in a["ways"].split(","), "file only alone: the other versions change the material"
for f in Q:
    t = time.time(); x = (f - 1) / 30; M = np.asarray(path.matrix(x), float); E = g.eyes(G.moments(g, x, M[:3, 3])).reshape(-1, 3); h = len(E) // 2; P = min((E[:h].mean(0), E[h:].mean(0)), key=lambda p: np.linalg.norm(p - M[:3, 3])); v = (P - M[:3, 3]) @ M[:3, :3]; u, w = v[0] / -v[2] / 2 + .5, v[1] / -v[2] / 2 * 16 / 9 + .5; r = sc.render; r.use_border, r.use_crop_to_border = True, False; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = (float(np.clip(q, 0, 1)) for q in (u - .10, u + .10, w - .14, w + .14))
    for k, q in enumerate(a["ways"].split(",")): way(q); F.set_time = real if k == 0 else (lambda t: None); o = ROOT / a["out"] / f"{a['who']}_{q}" / "raw"; dry = a["dry"] == "1"; (F.set_time(x), print("  ", q, [(round(s.default_value, 3), len(s.links), round(m[0].inputs[1].default_value, 5)) for _, s, m, _ in wet], tuple(gl.inputs[0].default_value)[:1], len(gl.inputs[0].links), round(mix.inputs[4].default_value, 2))) if dry else (o.mkdir(parents=True, exist_ok=True), F.render(o / f"{f:04d}.npz", x))
    print(f"{f}: eye at {u * 1920:.0f},{(1 - w) * 1080:.0f}, {np.linalg.norm(P - M[:3, 3]):.1f} m, {time.time() - t:.1f} s", flush=True)
