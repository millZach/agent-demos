"""wall_sets.py (render-box): THE SWITCH FOR ZACH'S CHOICE:   python3 g4/wall_sets.py hold     the second wall, WALL_HOLD=1        python3 g4/wall_sets.py nohold     the first one
Writes the wall's stretches of the final list anew from src/wall/film.sh's TABLE and scene.OVER, the only places for them.   More words: samples=192 thr=.015, last=128 (rays of the last stretch, 256 if not said), dry (only shows, writes nothing), list=<other list>
hold puts WALL_HOLD=1 into the sets whose camera it changes (reef, wall; the cards, the mix and the join get it from there in final_here.py), nohold takes it out. Nothing else in the list is changed.
Without hold or nohold it stays what it is."""
import json
import os
import re
import subprocess
import sys

R = os.environ.get("WORLDS", "/root/worlds")
sys.path.insert(0, R + "/g4")
import claims

o, w = dict(x.split("=", 1) for x in sys.argv[1:] if "=" in x), [x for x in sys.argv[1:] if "=" not in x]
if set(w) - {"hold", "nohold", "dry"} or {"hold", "nohold"} <= set(w):
    sys.exit(__doc__)
NAME = o.get("list", "final")
L = json.load(open(f"{R}/g4/list/{NAME}.json"))
W = [s for s in L if s["world"] == "wall"]
hold = "1" if "hold" in w else "0" if "nohold" in w else W[0]["env"].get("WALL_HOLD", "0")
t = re.search(r"^OVER = (.*?)\s*#", open(R + "/src/wall/scene.py").read(), re.M)[1]
v = re.findall(r"\d+\.\d+", t)
over = v[1] if len(v) == 2 or hold == "1" else v[3]
P = [l.split() for l in subprocess.run(["bash", R + "/src/wall/film.sh", "parts", "18.75", over], capture_output=True, text=True, env={**os.environ, "WALL_HOLD": hold}).stdout.splitlines() if l.strip()]
if not P or float(P[0][0]) > 18.751 or float(P[-1][1]) < float(over) - .001 or any(round(float(b[0]) * 60) != round(float(a[1]) * 60) + 1 for a, b in zip(P, P[1:])):
    sys.exit(f"NOTHING WRITTEN: film.sh's TABLE does not reach from 18.75 to {over} s without a gap ({'hold' if hold == '1' else 'nohold'}): {P}")
LAST = o.get("last", "256")
# seconds a picture, pictures a job, who says so. By the number of rooms: the four stretches of the second wall are as heavy as a, b, c and e of the first
COST = dict(a=(17.0, 25, "M 14 s, x1.2 wide lamps"), b=(20.4, 18, "M 17 s, x1.2 wide lamps"), c=(37.8, 13, "M 31 s, x1.2 wide lamps"), d=(46.6, 10, "M 39 s, x1.2 wide lamps"), e=(55.0, 9, "M wallb 19:47: 256 rays, 46 to 54 s"))
new = []
for k, (a, b, gb, last) in enumerate(P):
    s = json.loads(json.dumps(W[min(k, len(W) - 1)]))
    s.update(name="wall_" + "abcdefghij"[k], a=min(1125, round(float(a) * 60)) if k == 0 else round(float(a) * 60), b=round(float(b) * 60), ram=float(gb))
    s["a"] += -s["a"] % s["step"]                                            # 30 a second: only even numbers
    s["env"] = {"WALL_UNTIL": last}
    if "samples" in o:
        s["words"][1] = o["samples"]
    if int(s["words"][0].split("x")[0]) > 1300:                              # the large size: the last stretch before the cards has 256 rays (wallb, lead 12-30 19:45: mole and hare jumped), the others 128. Two settings in one folder: mix in all of them
        s["words"][1] = LAST if k == len(P) - 1 else o.get("samples", "128")
        s["words"] = [w for w in s["words"] if w != "mix"] + ["mix"]
        s["cost"], s["block"], s["guess"] = COST["abce"[k] if len(P) == 4 else "abcde"[k]]
    if "thr" in o:
        s["words"] = [w for w in s["words"] if not w.startswith("thr=")] + ["thr=" + o["thr"]]
    new.append(s)
i = L.index(W[0])
L = [s for s in L if s["world"] != "wall"]
L[i:i] = new
for s in L:
    if s["world"] in ("wall", "reef"):
        s["env"].pop("WALL_HOLD", None)
        if hold == "1":
            s["env"]["WALL_HOLD"] = "1"
there = sorted(f for f in os.listdir(f"{R}/raw/{W[0].get('to', NAME)}/wall") if re.fullmatch(r"f\d{5}\.exr", f)) if os.path.isdir(f"{R}/raw/{W[0].get('to', NAME)}/wall") else []
if there and hold != W[0]["env"].get("WALL_HOLD", "0"):                      # with the word mix run.py no longer notices another camera in the same folder (wallb, 12-30 19:50)
    msg = f"{len(there)} pictures of the other camera are in raw/{W[0].get('to', NAME)}/wall ({there[0]} to {there[-1]}): put them aside first, then switch. (The reef's from 18.75 s on too: raw/{NAME}/reef.)"
    if "dry" not in w:
        sys.exit("NOTHING WRITTEN, " + msg)
    print("WOULD NOT BE WRITTEN,", msg)
if "dry" not in w:
    claims.write_list(NAME, L)
    open(f"{R}/g4/{NAME}.txt", "w").write(claims.table(NAME) + "\n")
print("HOLD" if hold == "1" else "NO HOLD", f"real rooms until {over} s", "(only shown, nothing written)" if "dry" in w else f"written: g4/list/{NAME}.json")
print("with WALL_HOLD=1:", " ".join(s["name"] for s in L if s["env"].get("WALL_HOLD") == "1") or "nothing")
for s in new:
    print(s["name"], s["a"], s["b"], s["env"], s["words"], s["ram"])
