"""The second still: we lean over the water and our own face looks back, about 23 s into the film.
  python tools/blend.py --gpu --who lead shots/pool.py -- --out out/pool.npz --w 3840 --samples 96 && python finish/finish.py out/pool.npz look/still/pool.png --w 1920 --ev 1.6 --no-air
Three copies of us, each at the moment its light shows: our arms and hands (now), the mirror image (down to the water and back, late by twice the height / 4 m/s), the shadow."""
import argparse, math, pathlib, sys, time
R = pathlib.Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R), str(R / "src")]
import bpy, numpy as np
import look, moments, shot, world
NIGHT = shot.NIGHT; RIM = np.array([3.10, 30.30, -6.0]); WATER = -6.5
def clock(what, t0): print(f"[pool] {what}: {time.time() - t0:.1f} s", flush=True)
def leaning(h):
    """Pose values with our eyes h metres above the water. Rim at y = 0, ground at z = 0, centimetres."""
    from alien import api as A
    k = float(np.clip((.45 - h) / .316, -1.2, 1)); v = A.mix("lean_pool", "drink", max(k, 0)); v["eye_at"] = (0., 36. + 1. * max(k, 0), 100 * (h - .5)); return v
def body(name, h, detail="fine"):
    from alien import api as A
    s = A.load(name, detail=detail); s.pose(leaning(h)); s.rig.location = tuple(RIM); bpy.context.view_layer.update(); return s
if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--out", default="out/pool.npz"); a.add_argument("--w", type=int, default=1920); a.add_argument("--samples", type=int, default=96); a.add_argument("--h", type=float, default=.55, help="eyes above the water, metres"); a.add_argument("--speed", type=float, default=.35, help="how fast we sink, metres per second"); a.add_argument("--yaw", type=float, default=2); a.add_argument("--tilt", type=float, default=84); a.add_argument("--mirror", type=float, default=.75); a.add_argument("--fstop", type=float, default=4.5); a.add_argument("--px", type=float, default=1); a.add_argument("--crop", type=int, nargs=4); a.add_argument("--no-walk", action="store_true"); a = a.parse_args(sys.argv[sys.argv.index("--") + 1:])
    t0 = time.time(); look.start(); look.sun(); look.sky(); shot.land(a.px, ["near", "rest", "water", "ledge"]); clock("land", t0)
    if not a.no_walk and (R / "walk" / "api.py").exists():
        sys.path.insert(0, str(R / "walk")); import api as W; W.load(["pool"]); clock("pool", t0); sys.modules.pop("api")
    from plants import api as P; P.scatter(night=NIGHT, eye=(3.1, 30.7, -6), max_distance=60); clock("plants", t0)
    from alien import api as A
    us, back, late = body("us", a.h), body("mirror", a.h + a.speed * 2 * a.h / world.C), body("shadow", a.h + a.speed * .4, detail="low"); limbs = [n for n in us.parts if any(k in n for k in ("arm", "hand", "leg", "foot", "nail", "cord", "bead", "ring", "sleeve"))]; clock("us", t0); print("parts", list(us.parts), "limbs", limbs)
    moments.link(seen=us, late=late, mirror=back, glow=[o for n, o in back.parts.items() if n not in limbs], mirrors_seen=False); us.first_person()
    for n, o in us.parts.items():
        if n not in limbs and n != "muzzle_view": o.visible_diffuse = o.visible_transmission = o.visible_shadow = False
    for m in bpy.data.materials:                                                       # over black rock and seen from straight above, the water still gives most of the sky back
        if m.name.startswith("pool") and m.node_tree:
            for n in m.node_tree.nodes:
                if n.type == "BSDF_TRANSPARENT": n.inputs[0].default_value = (.012, .017, .020, 1)
                if n.type == "MAP_RANGE" and abs(n.inputs[3].default_value - .16) < 1e-3: n.inputs[3].default_value = a.mirror
    e = us.eye.matrix_world.translation; eye = np.array([e.x, e.y, e.z]); print("eye", eye.round(3), "above water", round(float(eye[2] - WATER), 3)); c = shot.view(eye, a.yaw, a.tilt)
    if a.fstop: c.data.dof.use_dof = True; c.data.dof.focus_distance = 2 * a.h * .95; c.data.dof.aperture_fstop = a.fstop
    shot.render(a.out, a.w, a.w * 9 // 16, a.samples, eye, 23.0, a.crop); clock("all", t0)
