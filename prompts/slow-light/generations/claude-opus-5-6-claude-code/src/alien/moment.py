"""Any moment of the film with our own body, in clay or in colour, from the film's own scene, pose and camera. For judging us, not for the film.
    ALIEN_LIB=assets/alien_new.blend python tools/blend.py --gpu --who alien alien/moment.py -- --t 22.5 23.5 24 --name m [--clay] [--face] [--w 1920] [--samples 32] [--only land walk us]
    then  python finish/finish.py out/still/m_24.npz look/alien/m_24.jpg --w 1920 --no-air
--clay = every shape matt and grey, no hair.   --face = with alien/acting.py (wide lids and brows, eyes that look at us).
--compare 23.6 24 = the face alone, larger, without and with the acting: <name>_plain_24.npz and <name>_faced_24.npz.
--eyes 24 = also both eyes at that moment, cut out of a picture twice as wide: <name>_eyes_24.npz (finish with --w 0)."""
import argparse, pathlib, sys, time
R = pathlib.Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R), str(R / "src"), str(R / "take"), str(R / "alien")]
import film, path, shot
p = argparse.ArgumentParser(); p.add_argument("--t", type=float, nargs="*", default=[24.0]); p.add_argument("--name", default="m"); p.add_argument("--w", type=int, default=1920); p.add_argument("--samples", type=int, default=32); p.add_argument("--clay", action="store_true"); p.add_argument("--face", action="store_true"); p.add_argument("--only", nargs="*", default=["land", "walk", "us"]); p.add_argument("--crop", type=int, nargs=4); p.add_argument("--eyes", type=float, nargs="*", default=[]); p.add_argument("--wet", nargs="*", default=[]); p.add_argument("--compare", type=float, nargs="*", default=[]); a = p.parse_args(sys.argv[sys.argv.index("--") + 1:])
import acting, bones, numpy as np; plain = path.body
def with_face(t): b = plain(t); b["values"].update(acting.face(t)); return b
def own_table():
    import subprocess, tempfile, os; g = tempfile.mktemp(suffix=".npz"); subprocess.run(["python", str(R / "alien" / "_table16.py"), g], check=True); z = np.load(g); os.unlink(g); return z["T"], z["M"].astype(float)
if a.face or a.compare: bones.table = own_table          # never the table of bones all builders share: it knows nothing of our acting, and must not learn it from here
if a.face: path.body = with_face
t0 = time.time(); F = film.Film(a.w, a.samples, a.only, span=(min(a.t + a.eyes + a.compare), max(a.t + a.eyes + a.compare)), clay=a.clay); print("FAILED:", getattr(F, "failed", None), flush=True)
for t in a.t: F.set_time(t); shot.render(str(R / "out" / "still" / f"{a.name}_{t:g}.npz"), a.w, a.w * 9 // 16, a.samples, path.eye(t)[0], t, a.crop, path.ev(t)); print(f"picture {a.name}_{t:g}, {time.time() - t0:.0f} s", flush=True)
def eye_box(t, W):
    """Where both eyes of the image stand in a picture W wide. From the bones, because the film keeps its shapes out of the window's copy of the scene (take/quiet.py)."""
    from mathutils import Vector; import bpy, plan; from bpy_extras.object_utils import world_to_camera_view as wc; H = W * 9 // 16; q = []; u = next(k for k in F.things if getattr(k, "mirror", None)); M = u.b.at(u.b.moments(t, "mirror"))
    for n in "RL":
        me = u.mirror.parts["eye_" + n].data; v = np.empty(len(me.vertices) * 3, "f4"); me.vertices.foreach_get("co", v); c = M[u.idx["eye_" + n]] @ np.r_[v.reshape(-1, 3).mean(0), 1]; c[2] = 2 * plan.WATER - c[2]; k = wc(bpy.context.scene, F.cam, Vector(c[:3])); q.append((k.x * W, (1 - k.y) * H))
    x0, x1 = sorted(k[0] for k in q); y = sum(k[1] for k in q) / 2; r = (x1 - x0) * .42; return [int(max(x0 - r, 0)) // 2 * 2, int(max(y - r * .72, 0)) // 2 * 2, int(min(x1 + r, W)) // 2 * 2, int(min(y + r * .72, H)) // 2 * 2]
for t in a.eyes:
    F.set_time(t); W = 3840; box = eye_box(t, W); print("eyes at", box, flush=True); shot.render(str(R / "out" / "still" / f"{a.name}_eyes_{t:g}.npz"), W, W * 9 // 16, a.samples * 3, path.eye(t)[0], t, box, path.ev(t)); print(f"picture {a.name}_eyes_{t:g}, {time.time() - t0:.0f} s", flush=True)
for w in a.wet:          # the eyes with other settings of the wet film: name:gain=4,bulge=1.3,power=2.6,base=.02,mirror=1,tear=3
    import skin; n, _, q = w.partition(":"); q = {k: float(v) for k, v in (x.split("=") for x in q.split(",") if x)}; tear = q.pop("tear", None); t = a.eyes[0]; e, l = skin.globe_material(**q), skin.tear_material(tear) if tear else None
    for side in "RL":
        for part, m in (("eye_", e), ("tear_", l)):
            if m: import bpy; bpy.data.objects[f"our image.{part}{side}"].data.materials[0] = m
    shot.render(str(R / "out" / "still" / f"{a.name}_wet_{n}.npz"), 3840, 2160, a.samples * 2, path.eye(t)[0], t, eye_box(t, 3840), path.ev(t)); print(f"picture {a.name}_wet_{n}, {time.time() - t0:.0f} s", flush=True)
us = next((q for q in F.things if getattr(q, "mirror", None)), None)
for on in (False, True) if a.compare else ():
    path.body = with_face if on else plain; us.b = bones.Bones()
    for t in a.compare:
        F.set_time(t); W = 2880; x0, y0, x1, y1 = eye_box(t, W); d = (x1 - x0) / 1.84; y = (y0 + y1) / 2; box = [int(q) // 2 * 2 for q in (max(x0 - .35 * d, 0), max(y - 1.15 * d, 0), min(x1 + .35 * d, W), min(y + 1.75 * d, W * 9 // 16))]; n = f"{a.name}_{'faced' if on else 'plain'}_{t:g}"; print("eyes", (x0, y0, x1, y1), "crop", box, "camera", [round(q, 2) for q in F.cam.matrix_world.translation], flush=True); shot.render(str(R / "out" / "still" / f"{n}.npz"), W, W * 9 // 16, a.samples, path.eye(t)[0], t, box, path.ev(t)); print(f"picture {n}, {time.time() - t0:.0f} s", flush=True)
