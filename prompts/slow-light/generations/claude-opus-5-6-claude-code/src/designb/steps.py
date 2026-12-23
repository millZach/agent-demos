"""The list for the sound: when every foot of every giant leaves the clay and comes down, taken from the movement itself.   python designb/steps.py   -> designb/moves/giants.json
Same form as sound/giants.json; times are seconds of when it really happens (own time te; heard at once, seen distance / 4 later). What the movement does not know (loudness, chest tones) is kept from sound/giants.json."""
import json, math, pathlib, sys
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parent.parent; sys.path[:0] = [str(ROOT / "designb"), str(ROOT / "giant"), str(ROOT), str(ROOT / "take"), str(ROOT / "src")]
import moves, cast_new as C
old = json.loads((ROOT / "sound" / "giants.json").read_text(encoding="utf-8")); P = json.loads((ROOT / "designb" / "moves" / "prints.json").read_text()); A, B = -1.2, 25.0; r2 = lambda v: round(float(v), 2); b = moves.R.rig.b; near, far = [], []
def feet(name):
    """[(leaves, comes down, foot, place it comes down on)]: from the prints of one foot, one after the other."""
    o = []
    for q in moves.FEET:
        l = sorted([p for p in P[name] if p[0] == q], key=lambda p: -190.0 if p[4] < -900 else p[4]);        # -999: it stood there from the start, after the prints of its way there (about -200)
        o += [(u[5], v[4], q, (u[1], u[2]), (v[1], v[2])) for u, v in zip(l[:-1], l[1:]) if A < v[4] < B or A < u[5] < B]
    return sorted(o, key=lambda v: v[1])
for n, dB in (("hero", 0), ("under", 0), ("bank", -5), ("calf", -14)):
    for up, down, q, p0, p1 in feet(n):
        quick = down - up < .75; near.append({"who": n, "foot": "fore" if q[0] == "F" else "hind", "which": q, "at": [r2(p1[0]), r2(p1[1]), r2(C.ground(*p1))], "up": r2(up) if A < up < B else None, "down": r2(down) if A < down < B else None, "dB": dB + (2 if quick else 0)})
for w in old["walkers"]:
    n = w["who"]; f = feet(n); T = [r2(v[1]) for v in f if A < v[1] < B]; far.append(dict(w, first=T[0], at=[r2(v) for v in f[0][4]], pace=r2(moves.stands(n).v), every=r2(moves.stands(n).S / 4), until=T[-1], times=T, places=[[r2(v[4][0]), r2(v[4][1])] for v in f if A < v[1] < B]))
def places(n, te): Q = moves.pose(n, te); w = lambda bone, p: [r2(v) for v in Q.world(Q.at(bone, p)[None])[0]]; f = lambda a: [r2(v) for v in (Q.world([Q.at("foot" + a + s, b["foot" + a + s]["tail"]) for s in "LR"]).mean(0))]; return {"mouth": [r2(v) for v in Q.world(Q.at("head", moves.mover(n).lip)[None])[0]], "chest": w("chest", (0, 1.4, 2.7)), "shoulder": w("chest", (0, 1.6, 3.6)), "fore": f("F"), "hind": f("H")}
new = dict(old); new["read me"] = old["read me"] + ["Steps, walkers and places come from the movement: designb/steps.py. `times`: every footfall of a walker; `which`: the foot."]; new["steps"] = sorted(near, key=lambda q: q["up"] if q["down"] is None else q["down"]); new["walkers"] = far; new["places"] = {"hero": places("hero", 10.0), "under": places("under", 11.0)}
new["what the bodies do, own time"] = {"hero": ["eats low until -4.9", "lifts its head -4.9 to -1.3", "lips close on the stalk -0.5", "tears the first strip off 0.46", "chews 0.5 to 12.0", "lowers its head to us 4.4 to 7.0", "swallows 9.5", "head up, fans open 12.1 to 13.4", "starts 13.24, quick step of the left hind foot, comes down 13.98", "turns after the runner 14.3 to 16.4", "calms down, chews again from 17.8"], "under": ["walks with its head low, comes to a stop 11.2 to 12.6", "turns its head to us 8.7 to 10.4", "head up and round, fans open 11.5 to 14.4", "starts 14.08, quick step of the left front foot, comes down 14.96", "looks after the runner 14.9 to 17.1"], "bank": ["grazes", "looks up 13.3 to 15.6", "grazes again from 18.2"], "calf": ["listens", "starts 13.45"]}
import gait
T = np.arange(-1.2, 25, .02)
def out(n): v = np.array([gait.breath(t, moves.mover(n).seed) for t in T]); d = np.sign(np.diff(v)); i = np.flatnonzero((d[:-1] > 0) & (d[1:] <= 0)) + 1; j = np.flatnonzero((d[:-1] <= 0) & (d[1:] > 0)) + 1; return [[r2(T[a]), r2(T[j[j > a][0]] - T[a])] for a in i if (j > a).any()]
def bites():
    """The hero's jaws meet: at the stalk as the picture shows it, from 4.9 on once in 1.04 s while it chews (six or seven strokes, a short rest)."""
    k = lambda t: gait.Round((0, .06, .84, .92), (0, 1, 1, 0)).at((t / 7.4 + .31) % 1.0, .05); return [1.27, 2.33, 3.5] + [r2(n * 1.04) for n in range(5, 12) if k(n * 1.04) > .3]
new["what the bodies do, own time"].update({"hero breathes out: [begins, seconds]": out("hero"), "under breathes out: [begins, seconds]": out("under"), "hero closes its jaws, chewing": bites()})
f = ROOT / "designb" / "moves" / "giants.json"; f.write_text(json.dumps(new, indent=1), encoding="utf-8"); print(f.name, len(new["steps"]), "steps;", {w["who"]: len(w["times"]) for w in far}); print("\n".join(f"{q['who']:6} {q['which']} up {q['up']:7.2f} down {q['down']:7.2f} at {q['at']}" for q in new["steps"] if q["up"] is not None and q["down"] is not None)); print({k: v for k, v in new["what the bodies do, own time"].items() if ":" in k or "jaws" in k})
print(new["places"])
