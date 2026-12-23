"""Tries one section of the film as it is now: some small frames, and one or more large ones at several sample counts, all from one building of the scene.
  python tools/blend.py --gpu --who take --need-gb 11 --sec 900 take/trial.py -- --section C --small 310,345,370 --big 370 --samples 64,32,24,16 --out out/t16
  ->  OUT/<S>/raw/NNNN.npz (960 wide, 32 samples)   and   OUT/<S>/s64/raw/NNNN.npz, s32/raw ... (1920 wide)      then finish/run.py on each raw folder"""
import argparse, os, pathlib, sys, time
R = pathlib.Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R), str(R / "src"), str(R / "take")]
import bpy, numpy as np, film, shot, path
p = argparse.ArgumentParser(); p.add_argument("--section", required=True); p.add_argument("--small", default=""); p.add_argument("--big", default=""); p.add_argument("--samples", default="64,32,24,16"); p.add_argument("--few", type=int, default=32); p.add_argument("--air", default="out/air/film"); p.add_argument("--out", required=True); p.add_argument("--still", action="store_true", help="no motion blur"); a = p.parse_args(sys.argv[sys.argv.index("--") + 1:])
num = lambda s: [int(v) for v in s.split(",") if v]; out = R / a.out / a.section; b = film.sections.SECTIONS[a.section]; sc = bpy.context.scene
F = film.Film(960, a.few, film.PARTS, 1.0, a.air, span=((b[0] - 1) / 30, (b[1] - 1) / 30), section=a.section); F.lazy = False; a.still or F.blur(); film.say("built"); sc = bpy.context.scene
def shoot(n, w, samples, folder):
    """The same file film.py writes, at any size and sample count; the scene is only posed once per frame."""
    folder.mkdir(parents=True, exist_ok=True); F.w, F.h = w, w * 9 // 16; sc.render.resolution_x, sc.render.resolution_y = F.w, F.h; sc.cycles.samples = samples; t = (n - 1) / 30; q = time.time(); F.set_time(t); u = time.time(); f = pathlib.Path("/dev/shm") / f"trial_{os.getpid()}.exr"; rgb, pos = F._render(f); e = time.time(); d = shot.rays(F.cam, F.w, F.h); np.savez(folder / f"{n:04d}.npz", rgb=rgb.astype("f2"), pos=pos.astype("f4"), dirs=d.astype("f2"), eye=np.array(F.E, "f4"), time=t, ev=path.ev(t)); film.say(f"TRIAL {a.section} {n:04d} {w} wide, {samples} samples: pose {u - q:.1f} ({', '.join(f'{k} {v:.1f}' for k, v in F.cost.items() if v > .05)}), picture {e - u:.1f} s")
for n in num(a.big):
    for s in num(a.samples): shoot(n, 1920, s, out / f"s{s}" / "raw")
for n in num(a.small): shoot(n, 960, a.few, out / "raw")
film.say("TRIAL done, failed parts:", getattr(F, "failed", []))
