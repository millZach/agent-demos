"""how bright are the planet and my balls?   tools/b cpu field/try/match.py -- <planet folder> <bare colours (only=sheet raw=1 through=0)> <balls over black (raw=0 through=0)> <my finished picture (through=0)> [write]
All folders under out/field/t. planet = A * colour + B is fitted pixel by pixel; then what the balls need so that the finished picture is as bright as the planet. With write: field/planet.json"""
import json, os, sys, numpy as np, OpenImageIO as I
R = os.environ["PLANCK"]; a = sys.argv[sys.argv.index("--") + 1:]; write = "write" in a; a = [x for x in a if x != "write"]; P, C, T = [f"{R}/out/field/t/{x}" for x in a[:3]]
def load(d, f): return np.nan_to_num(I.ImageBuf(f"{d}/{f}").get_pixels(I.FLOAT))
def small(x, k=4): h, w = x.shape[0] // k * k, x.shape[1] // k * k; return x[:h, :w].reshape(h // k, k, w // k, k, -1).mean((1, 3))
fr = lambda d: sorted(x for x in os.listdir(d) if x.endswith(".exr") and "_part" not in x) if os.path.isdir(d) else []
X, Y = [], []
for f in fr(P):
    if f not in fr(C): continue
    p, c = small(load(P, f)[..., :3]), small(load(C, f)[..., :3]); r = [np.corrcoef(p[..., i].ravel(), c[..., i].ravel())[0, 1] for i in range(3)]; print("PLANET", f, "alike", np.round(r, 3), "mean", p.mean((0, 1)).round(4), "bare", c.mean((0, 1)).round(4)); X.append(c.reshape(-1, 3)); Y.append(p.reshape(-1, 3))
X, Y = np.concatenate(X), np.concatenate(Y); out = dict(A=[], B=[])
for i in range(3): k = np.polyfit(X[:, i], Y[:, i], 1); out["A"].append(float(k[0])); out["B"].append(float(k[1]))
print("A", np.round(out["A"], 4), "B", np.round(out["B"], 4)); A, B = np.array(out["A"]), np.array(out["B"])
old = np.array(json.load(open(f"{R}/field/planet.json"))["beads"]); F = f"{R}/out/field/t/{a[3]}"; got = []          # the light of my finished picture grows evenly with the gain of the balls, so one step from it leads to the planet's. (An estimate of what the sheet gives was 8 % too bright, 23 December)
for f in fr(F):
    if f in fr(P) and f in fr(T) and int(f[:5]) / 30 < 15.05: m, p, b = [load(d, f)[..., :3].mean((0, 1)) for d in (F, P, T)]; got.append(old + (p - m) / b); print("beads", f, "mine", m.round(4), "planet", p.round(4), "balls alone", b.round(4), "gain", old.round(3), "->", got[-1].round(3))
if got: out["beads"] = [float(x) for x in np.mean(got, 0)]
print(json.dumps(out)); write and json.dump(out, open(f"{R}/field/planet.json", "w"))
