"""Stills taken straight from the film: the same scene, poses and camera as take/film.py, at any moment.
  python tools/blend.py --gpu --who lead shots/still.py -- --t 2.5 --name open --w 3840 --samples 48 --air && python finish/finish.py out/still/open.npz look/still/open.png --w 1920 --no-air
--t takes several moments, --try several variants in one load: base, noclouds, fill1.6 ...    --crop x0 y0 x1 y1 renders only that part (at the full size --w)."""
import argparse, os, pathlib, subprocess, sys, time
R = pathlib.Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R), str(R / "src"), str(R / "take")]
import bpy
import film, path, shot
a = argparse.ArgumentParser(); a.add_argument("--t", type=float, nargs="+", default=[2.5]); a.add_argument("--name", default="open"); a.add_argument("--w", type=int, default=1920); a.add_argument("--samples", type=int, default=48); a.add_argument("--px", type=float, default=1.0); a.add_argument("--only", nargs="*"); a.add_argument("--no", nargs="*", default=[]); a.add_argument("--grey", nargs="*", default=[]); a.add_argument("--air", action="store_true"); a.add_argument("--air-from", default="film", help="folder in out/air with a table for every frame"); a.add_argument("--clouds", action="store_true"); a.add_argument("--try", dest="tries", nargs="*", default=["base"]); a.add_argument("--fstop", type=float); a.add_argument("--focus", type=float); a.add_argument("--crop", type=int, nargs=4); a.add_argument("--blend", help="also save the scene here"); a.add_argument("--giants", nargs="*", help="only these giants"); a.add_argument("--ev", type=float, default=0.0); a.add_argument("--at", nargs="*", default=[], help="places in the 1920 picture: say what is there (costs 3 GB)"); a = a.parse_args(sys.argv[sys.argv.index("--") + 1:])
if os.environ.get("SL_LOG"): import memwatch; memwatch.start()
t0 = time.time(); say = lambda *q: print(f"[still {time.time() - t0:5.1f} s {film.gb():4.1f} GB]", *q, flush=True)
F = film.Film(a.w, a.samples, [q for q in (a.only or film.PARTS) if q not in a.no], a.px, grey=a.grey, giants=a.giants, span=(min(a.t), max(a.t))); say("built", "FAILED: " + ", ".join(F.failed) if getattr(F, "failed", None) else "")
if a.clouds or any("cloud" in q for q in a.tries): import clouds; C = clouds.attach(); C.hide_render = not a.clouds
if a.air: import airlight
import moments
for q in F.things:
    if getattr(q, "mirror", None) and hasattr(q.mirror, "parts") and "soft(" not in pathlib.Path(film.__file__).read_text(encoding="utf-8"): print("seen:", *q.seen.parts, "| image:", *q.mirror.parts); moments.soft(q.seen.parts, q.mirror.parts)
on = False
for t in a.t:
    F.set_time(t); E = path.eye(t)[0]; d = F.cam.data.dof
    if a.fstop is not None: d.use_dof = a.fstop > 0; d.aperture_fstop = max(a.fstop, .1)
    if a.focus: d.focus_distance = a.focus
    if a.air:
        n = round(t * 30) + 1; f = R / "out" / "air" / a.air_from / f"{n:04d}.npy"; made = abs(t * 30 - round(t * 30)) < 1e-3 and f.exists()          # take/mist.py has it already
        if not made: f = R / "out" / "air" / f"still_{t:g}.npy"; f.parent.mkdir(parents=True, exist_ok=True)
        made or subprocess.run([*(["taskset", "-c", "234-281"] if sys.platform != "win32" else []), "python", str(R / "src" / "airlight.py"), "bake", str(f), "--t", str(t), "--eye", *(str(float(v)) for v in E)], check=True); airlight.show(str(f)) if on else airlight.attach(str(f)); on = True
    for p in a.at:
        x, y = (float(v) / 1920 for v in p.split(",")); from mathutils import Vector
        k = F.cam.data.sensor_width / F.cam.data.lens; d_ = (F.cam.matrix_world.to_3x3() @ Vector(((x - .5) * k, (9 / 32 - y) * k, -1))).normalized(); o_ = F.cam.matrix_world.translation; dg = bpy.context.evaluated_depsgraph_get(); far = 0.0; hits = []
        for _ in range(4):
            ok, loc, nor, i, ob, _m = bpy.context.scene.ray_cast(dg, o_ + d_ * (far + 1e-3), d_)
            if not ok: break
            far = (loc - o_).length; hits.append(f"{ob.name} at {far:.2f} m ({loc.x:.2f} {loc.y:.2f} {loc.z:.2f})")
        print("[at]", p, "|", " > ".join(hits) or "nothing", flush=True)
    for q in a.tries:
        if "cloud" in q or a.clouds: C.hide_render = q == "noclouds" or not (a.clouds or q == "clouds")
        bpy.context.scene.world.node_tree.nodes["fill"].outputs[0].default_value = float(q[4:]) if q.startswith("fill") else __import__("look").FILL
        n = a.name + (f"_{t:g}" if len(a.t) > 1 else "") + (f"_{q}" if len(a.tries) > 1 else ""); shot.render(str(R / "out" / "still" / f"{n}.npz"), a.w, a.w * 9 // 16, a.samples, E, t, a.crop, path.ev(t) + a.ev); say("picture", n)
if a.blend: bpy.ops.wm.save_as_mainfile(filepath=str(R / a.blend), compress=True)
