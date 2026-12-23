"""Pictures from the film's own eye positions. Inside Blender, on the farm:
  python tools/blend.py --gpu --who walk walk/view.py -- --name base --t 18.2 20 21.6 [--w 1920] [--samples 96] [--walk pool floor gap | none] [--what near rest water ...] [--alien] [--eye x y z --yaw --tilt] [--crop x0 y0 x1 y1 (fractions)]
writes out/walk/<name>_<t>.npz; then  python walk/develop.py out/walk/<name>_*.npz  makes the finished pictures in look/walk/ ."""
import argparse, math, pathlib, sys, time
ROOT = pathlib.Path(__file__).resolve().parent.parent; sys.path[:0] = [str(ROOT / "src"), str(ROOT / "walk")]
import bpy, numpy as np
import look, world, plan, shot, land_scene, water, scatter
sys.path.append(str(ROOT / "take")); import path
a = argparse.ArgumentParser(); a.add_argument("--name", default="v"); a.add_argument("--t", type=float, nargs="*", default=[]); a.add_argument("--w", type=int, default=1920); a.add_argument("--samples", type=int, default=96); a.add_argument("--px", type=float, default=1.0); a.add_argument("--what", nargs="*"); a.add_argument("--walk", nargs="*", default=["pool", "floor", "gap"]); a.add_argument("--alien", action="store_true"); a.add_argument("--plants", action="store_true")
a.add_argument("--eye", type=float, nargs="*", default=[]); a.add_argument("--yaw", type=float, default=0); a.add_argument("--tilt", type=float, default=10); a.add_argument("--crop", type=float, nargs=4); a.add_argument("--lens", type=float, default=18.0); a.add_argument("--grey", action="store_true"); a.add_argument("--drop", type=float, default=0.0); a.add_argument("--still", action="store_true", help="the lead's second still"); a.add_argument("--scar", action="store_true", help="with the clay the runner tears open"); a.add_argument("--draft", nargs="*", default=[], help="parts of which to take my draft"); a.add_argument("--dry", action="store_true", help="only build the scene, no picture"); a = a.parse_args(sys.argv[sys.argv.index("--") + 1:])
t0 = time.time(); sc = look.start(); look.sun(); look.sky(); shot.land(a.px, a.what); print(f"land {time.time() - t0:.0f} s", flush=True)
W = None
if a.walk and a.walk != ["none"]:
    import importlib.util as U
    q = U.spec_from_file_location("walk_api", ROOT / "walk" / "api.py"); W = U.module_from_spec(q); q.loader.exec_module(W)
    W.DRAFT = tuple(a.draft); W.load(a.walk); print(f"walk {time.time() - t0:.0f} s", flush=True)
if a.plants:
    sys.path.insert(0, str(ROOT)); from plants import api as P
    if P.PLACES.exists(): P.scatter(night=shot.NIGHT, eye=[plan.eye(t)[0] for t in (a.t or [0])]); print(f"plants {time.time() - t0:.0f} s", flush=True)
torn = None
if a.scar:
    import importlib.util as U
    sys.path.append(str(ROOT / "runner")); q = U.spec_from_file_location("runner_scar", ROOT / "runner" / "scar.py"); X = U.module_from_spec(q); sys.modules["runner_scar"] = X; q.loader.exec_module(X); torn = X.load(night=shot.NIGHT); print(f"torn clay {time.time() - t0:.0f} s", flush=True)
us = None
if a.alien:
    import importlib.util as U
    s = U.spec_from_file_location("alien_api", ROOT / "alien" / "api.py"); A = U.module_from_spec(s); sys.path.insert(0, str(ROOT / "alien")); s.loader.exec_module(A); us = A.load(); print(f"alien {time.time() - t0:.0f} s", flush=True)
if a.grey:
    m = bpy.data.materials.new("grey"); m.use_nodes = True; m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.4, .4, .4, 1); m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = .9
    bpy.context.view_layer.material_override = m
if a.dry: print(f"scene built, {sum(len(o.data.polygons) for o in bpy.data.objects if o.type == 'MESH') / 1e6:.1f} M faces, {time.time() - t0:.0f} s"); sys.exit(0)
views = [("still", np.array([3.10, 30.66, -5.95]), 2.0, 84.0, 23.0)] * a.still + [(f"{t:g}", *plan.eye(t), t) for t in a.t] + ([("eye", np.array(a.eye[:3]), a.yaw, a.tilt, 0.0)] if a.eye else [])
for n, eye, yaw, tilt, t in views:
    if a.drop: eye = eye - np.array([0, 0, a.drop])
    if us:
        g = 100 * (eye - np.array([3.1, 30.3, -6.0])); hgt = eye[2] + 6.5; k = float(np.clip((.45 - hgt) / .316, 0, 1)); v = A.mix("lean_pool", "drink", k); v.update(eye_at=tuple(g)); us.pose(v); us.rig.location = (3.1, 30.3, -6.0); us.first_person()
    if W and hasattr(W, "rings"): W.rings(t, tuple(eye))
    if torn: torn.show(t, tuple(eye))
    c = shot.view(eye, yaw, tilt, path.eye(t)[3] if n not in ("still", "eye") else 0.0, lens=a.lens); h = a.w * 9 // 16; crop = tuple(int(round(v * s)) for v, s in zip(a.crop, (a.w, h, a.w, h))) if a.crop else None
    shot.render(str(ROOT / "out" / "walk" / f"{a.name}_{n}.npz"), a.w, h, a.samples, eye, t, crop, path.ev(t)); print(f"{n}: {time.time() - t0:.0f} s", flush=True)
