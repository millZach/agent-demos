"""split.py <round> <set> <first of the second part> [<first of the third part> ...] main=<part number> name=<name of the second part> samples=<of the second part> cost=<of the second part>  : makes several sets out of one (silicon_b -> silicon_b, silicon_c, silicon_d;  cosmos -> cosmos, cosmos_b). Only before the round begins"""
import json, os, sys
R = os.environ.get("G4_ROOT", "/root/worlds"); sys.path.insert(0, R + "/g4")
import claims
r, n = sys.argv[1:3]
cuts = [int(x) for x in sys.argv[3:] if x.isdigit()]
main = {int(x[5:]) for x in sys.argv[3:] if x.startswith("main=")}
assert not os.path.exists(f"{R}/g4/FINAL_YES") or r != "final", "the final has begun"
K = dict(x.split("=", 1) for x in sys.argv[3:] if x.startswith(("name=", "samples=", "cost=")))
L, out = json.load(open(f"{R}/g4/list/{r}.json")), []
names = [n[:-1] + chr(ord(n[-1]) + i) if n[-2:-1] == "_" else n + ("_" + "abcdefgh"[i] if i else "") for i in range(len(cuts) + 1)]
if K.get("name"):
    names[1] = K["name"]
assert not {s["name"] for s in L} & set(names[1:]), "is split already"
for s in L:
    if s["name"] != n:
        out.append(s); continue
    ends = [s["a"]] + cuts + [s["b"] + 1]
    assert ends == sorted(set(ends)), ends
    for i, (a, b) in enumerate(zip(ends, ends[1:])):
        out.append(dict(s, name=names[i], a=a, b=b - 1, words=[w for w in s["words"] if w != "main"] + (["main"] if i + 1 in main else [])))
for s in out:                                                                # other samples in the same folder: run.py ends with code 7 at the second set (and at every restart of the first) unless both have the word mix
    if K.get("samples") and s["name"] in names[:2]:
        s["words"] = [K["samples"] if i == 1 and s["name"] == names[1] else w for i, w in enumerate(s["words"])] + (["mix"] if "mix" not in s["words"] else [])
        if s["name"] == names[1] and K.get("cost"):
            s.update(cost=float(K["cost"]), guess=f"guess: {K['samples']} samples")
assert sum(s["b"] - s["a"] for s in L) + len(L) == sum(s["b"] - s["a"] for s in out) + len(out)
claims.write_list(r, out)
open(f"{R}/g4/{r}.txt", "w").write(claims.table(r) + "\n") if r == "final" else None
print([(s["name"], s["a"], s["b"], s["words"]) for s in out if s["name"] in names])
