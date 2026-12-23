"""Many small pictures of the hand in one Blender run, joined to sheets. On the farm, outside Blender. Each quoted part is one sheet:
  python hand/strip.py "gestures now,i,j,e --w 340 --row 4" "film 2.0,2.1,2.2 --w 960 --row 3" "poolfilm 22,22.6,23.1 --w 960" "poolclose poolside --side L --w 560"
gestures: poses of hand/_variants.json in the opening still.  film: the raised hand as the film sees it at these seconds.  poolfilm: the same for both hands on the slabs.  Anything else goes to hand/shots.py as it is. --gpu first: on the card."""
import argparse, pathlib, shlex, subprocess, sys, time
import cv2, numpy as np
R = pathlib.Path(__file__).resolve().parent.parent; OUT = R / "look/hand"; t = time.time(); KEY = dict(gestures=("--pose", "g"), film=("--at", "f"), poolfilm=("--at", "p"), coats=("--names", "c")); gpu = "--gpu" in sys.argv; cmd, join = [], []
for g in [x for x in sys.argv[1:] if x != "--gpu"]:
    q = shlex.split(g); cmd += ["+"] if cmd else []
    if q[0] not in KEY: cmd += q; continue
    p = argparse.ArgumentParser(); p.add_argument("--row", type=int, default=4); p.add_argument("--name", default=q[0]); a, more = p.parse_known_args(q[2:]); k, pre = KEY[q[0]]; more += [] if "--samples" in more else ["--samples", "14"]; more += [] if "--detail" in more or q[0] == "coats" else ["--detail", "mid"]; cmd += [q[0], k, q[1], *more]; join.append((pre, q[1].split(","), a)); [f.unlink() for f in OUT.glob(f"_{pre}_*.jpg")]
j = subprocess.run([sys.executable, "tools/blend.py", *(["--gpu"] if gpu else []), "--who", "hand", "hand/shots.py", "--", *cmd], cwd=R, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True); print("\n".join(x[:500] for x in j.stdout.splitlines() if "Saved" not in x and "picture" not in x)[-3000:])
for pre, L, a in join:
    P = []
    for n in L:
        f = OUT / f"_{pre}_{n}.jpg"; im = cv2.imread(str(f)) if f.exists() else None
        if im is None: print("missing", n); continue
        cv2.putText(im, n, (8, 24), 0, .75, (0, 0, 0), 4); cv2.putText(im, n, (8, 24), 0, .75, (255, 255, 255), 2); P.append(im); f.unlink()
    if P: h, w = min(i.shape[0] for i in P), min(i.shape[1] for i in P); P = [i[:h, :w] for i in P]; P += [np.zeros_like(P[0])] * (-len(P) % a.row); cv2.imwrite(str(OUT / f"{a.name}.jpg"), np.vstack([np.hstack(P[i:i + a.row]) for i in range(0, len(P), a.row)]), [1, 90])
print(f"strip {time.time() - t:.0f} s")
