"""Test pictures. One wait in the queue does everything: reads maloca/todo.txt at the start, builds if asked, then takes all pictures.
  tools/b light maloca/shots.py              todo.txt: a line 'build' if the asset must be made again, then one line per picture:
  name t width samples exposure [extra]      up | room | cup [zoom] | face | at x,y,z x,y,z hfov      (t = film seconds)
  seq t0 t1 step width samples exposure      a row of pictures straight up, to judge the movement"""
import sys, math, os, runpy, traceback
sys.path[:0] = ["/root/work/wideopen/maloca", "/root/work/wideopen/src"]
import bpy, mathutils, numpy as np
import look

L = [l.split("#")[0].split() for l in open(f"{look.HERE}/maloca/{'todo.txt'}")]; L = [l for l in L if l]
for b in [l for l in L if l[0] == "build"]:              # build, or build rough
    keep = sys.argv; sys.argv = ["x", "--"] + (b[1:] or ["final"]); runpy.run_path(f"{look.HERE}/maloca/build.py"); sys.argv = keep; L.remove(b)
for q in [l for l in L if l[0] == "seq"]:                # seq t0 t1 step width samples exposure [blur]: looking up, one picture per step, into look/maloca/seq
    k = L.index(q); L[k:k + 1] = [["up", f"{t:.3f}"] + q[4:] + ["seq"] for t in np.arange(float(q[1]), float(q[2]) + 1e-6, float(q[3]))]
if not L:
    sys.exit(0)
import eyes, parts, api
look.empty(); s = look.setup((960, 540), 24); names = {l[0] for l in L}; full = names & {"room", "cup", "at"}
h = api.load("final", ("roof", "frame", "mats", "things", "growth") if full else ("roof", "frame")); river = parts.get("river"); extra = []; cam = look.camera()


def plain(name, col, rough=.5, **k):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough
    for n, v in k.items(): b.inputs[n.replace("_", " ")].default_value = v
    return m


def ball(loc, sc, mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, location=loc); o = bpy.context.object; o.scale = sc; o.data.materials.append(mat); bpy.ops.object.shade_smooth(); extra.append(o); return o


for i, l in enumerate(L):
    name, t, W, spp, ev = l[0], float(l[1]), int(l[2]), int(l[3]), float(l[4]); x = l[5:]; f = round(t * 60); s.render.resolution_x, s.render.resolution_y = W, W * 9 // 16; s.cycles.samples = spp; s.cycles.adaptive_min_samples = min(spp, 24); s.render.use_motion_blur = "blur" in x
    river.light(None, f, f); api.animate(h, f, f); e = eyes.eye(t); s.frame_set(f); s.view_settings.exposure = ev; cam.data.dof.use_dof = True
    if name == "cup":                                   # stand-in cup and head: the roof in the brew
        c = eyes.cup(t)["pos"]; bpy.ops.mesh.primitive_circle_add(vertices=96, radius=.052, fill_type="NGON", location=c); extra.append(bpy.context.object); bpy.context.object.data.materials.append(plain("t_brew", (.012, .004, .002), .02, IOR=1.9)); bpy.ops.mesh.primitive_torus_add(major_radius=.0552, minor_radius=.0042, major_segments=96, location=c + np.array([0, 0, .004])); extra.append(bpy.context.object); bpy.context.object.data.materials.append(plain("t_rim", (.12, .05, .02), .5))
        p = e["pos"]; o = ball((p[0], p[1] + .0, p[2] + .02), (.040, .052, .05), plain("t_head", (.02, .012, .008), .8)); o.visible_camera = False; look.aim(cam, e)
        if x and x[0] != "blur": cam.data.lens *= float(x[0])
    elif name == "face":                                # from inside the cup: looking up past a stand-in head
        p = np.array([0, .245, .565]); cam.data.dof.use_dof = False; look.aim(cam, dict(m=eyes.matrix(p, 0, 89.9), hfov=74, focus=None)); ball((0, .20, .90), (.080, .105, .12), plain("t_face", (.36, .19, .12), .5))
    elif name == "at":
        p, g = [np.array([float(v) for v in y.split(",")]) for y in x[:2]]; d = g - p; look.aim(cam, dict(m=eyes.matrix(p, math.degrees(math.atan2(d[0], d[1])), math.degrees(math.atan2(d[2], math.hypot(d[0], d[1])))), hfov=float(x[2]), focus=None)); cam.data.dof.use_dof = False
    else:
        look.aim(cam, e)
        if name == "up": cam.data.dof.use_dof = False
    keep = [float(v[4:]) for v in x if v.startswith('keep')]               # keep0.45: the pattern on the opened roof, tried by hand
    if keep: g = bpy.data.node_groups['maloca_rings']; g.animation_data_clear(); g.nodes['ring'].outputs[0].default_value = keep[0]
    look.shoot(f"look/maloca/seq/{l[1]}.jpg" if "seq" in x else f"look/maloca/{i:02d}_{name}_{l[1]}{'_' + x[-1] if keep else ''}.jpg")
    for o in extra: bpy.data.objects.remove(o)
    extra.clear()
