"""Takes every footfall of the giants out of their walk (designb/moves/prints.json) into sound/giants.json, so that the blows fall when a foot really comes down:  python sound/from_prints.py [prints.json]
hero and under are near us and get single steps with a place; left, over1, over2 and west walk far off (walkers, with their own times). bank and calf hardly move and stay silent. Everything else in giants.json stays as it is. Then: bash sound/update.sh"""
import json, math, pathlib, sys
H = pathlib.Path(__file__).resolve().parent; P = json.loads(pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else H.parent / "designb" / "moves" / "prints.json").read_text()); f = H / "giants.json"; G = json.loads(f.read_text(encoding="utf-8")); T0, T1 = -1.3, 25.4; steps = []
LOUD = dict(under=(-3.0, -10.0), hero=(-6.0, -8.0))                                              # dB of a foot coming down, of a foot leaving the clay
for who, (down, up) in LOUD.items():
    for foot, x, y, turn, a, b in sorted(P[who], key=lambda r: r[4]):
        at = [round(x, 2), round(y, 2), -5.9]; hidden = who == "under" and a < 8.3; k = -4.0 if hidden else 0.0      # before we look over the edge the rock stands between us and it
        if T0 < a < T1: steps.append(dict(who=who, foot=foot, at=at, up=None, down=round(a, 2), dB=down + k - (1.0 if foot[0] == "H" else 0)))
        if T0 < b < T1: steps.append(dict(who=who, foot=foot, at=at, up=round(b, 2), down=None, dB=up + (k if b < 8.3 else 0)))
walk = []
for q in G["walkers"]:
    r = sorted((r for r in P.get(q["who"], []) if -3 < r[4] < T1), key=lambda r: r[4])
    if len(r) < 4: walk.append(q); continue
    a, z = r[0], r[-1]; dt = z[4] - a[4]; dx, dy = z[1] - a[1], z[2] - a[2]; walk.append({**{k: v for k, v in q.items() if k not in ("every", "until")}, "first": a[4], "at": [round(a[1], 1), round(a[2], 1)], "heading": round(math.degrees(math.atan2(dx, dy)), 1), "pace": round(math.hypot(dx, dy) / dt, 3), "times": [round(q_[4], 2) for q_ in r]})
G["steps"], G["walkers"] = sorted(steps, key=lambda q: q["down"] if q["down"] is not None else q["up"]), walk
one = lambda v: json.dumps(v, ensure_ascii=False)
out = "{\n" + ",\n".join(f' {one(k)}: ' + ("[\n  " + ",\n  ".join(map(one, v)) + "\n ]" if isinstance(v, list) else "{\n  " + ",\n  ".join(f"{one(a)}: {one(b)}" for a, b in v.items()) + "\n }") for k, v in G.items()) + "\n}\n"
f.write_text(out, encoding="utf-8", newline="\n"); json.loads(out); print(len(steps), "steps of", *LOUD, "|", *(f"{q['who']} {len(q.get('times', []))} at {q['pace']} m/s towards {q['heading']}" for q in walk)); print("comes down:", *(f"{q['who'][0]}{q['foot']} {q['down']}" for q in G["steps"] if q["down"] is not None))
