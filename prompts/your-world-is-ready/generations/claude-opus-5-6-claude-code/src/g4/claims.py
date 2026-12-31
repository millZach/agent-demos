"""claims.py (runs on render-box, plain python3, no libraries): who draws which picture. The two machines never draw the same one.

    g4/list/<round>.json     the work: stretches of pictures (place, kind f or w, first, last, step, script, words, environment, needs, cost)
    g4/claims/<round>/<place>/<f|w>#####/    made with mkdir (atomic: only one can make it); the file "owner" in it says who
    g4/beats/<owner>         touched once a minute; a claim whose owner has not done so for STALE seconds is free again

    claims.py take <round|all> <owner> <how many> [not=<stretch,stretch>] [last=<stretch>] [ram=GB] [gpu=GB]   -> one line of JSON: a block, or {"wait": why} or {"done": true}
    claims.py beat <owner> [<owner> ...]      heartbeat; also throws away claims of pictures that have arrived
    claims.py free <owner>                    gives back everything this owner (and <owner>-0, -1 ...) has not finished
    claims.py refs [<stretch>]                pictures we have, for the comparison
    claims.py off|on <round> <stretch> [why]  takes a stretch out of the list, puts it in again
    claims.py table <round>                   the list for reading;  claims.py set <round> <stretch> cost=<seconds> samples=<n> thr=<x> add=<word> drop=<word>  changes a line
        in a list: "wait": "<file>" = begins only when that file is there; "home": true = only render-box draws it, never the G4
    claims.py state [<round>]                 what is there, what is claimed, what is missing
"""
import json
import os
import shutil
import sys
import time

ROOT = os.environ.get("G4_ROOT", "/root/worlds")
G = ROOT + "/g4"
STALE = float(os.environ.get("G4_STALE", 600))


def picture(r, w, x, n):
    return f"{ROOT}/raw/{r}/{w}/{x}{n:05d}.exr"


def owner_of(c):
    try:
        return open(c + "/owner").read().strip()
    except OSError:
        return ""


def fresh(c):
    """does somebody alive hold this claim?"""
    o = owner_of(c)
    if o.startswith("slow_"):                                     # a job of render-box itself: is it still running?
        return os.path.exists(f"/proc/{o[5:]}")
    try:
        return time.time() - os.path.getmtime(f"{G}/beats/{o}" if o else c) < STALE
    except OSError:
        try:                                                      # an owner without heartbeat yet: the claim itself counts
            return time.time() - os.path.getmtime(c) < STALE
        except OSError:
            return False


def claim(r, w, x, n, owner):
    """True if the picture is ours now"""
    if os.path.exists(picture(r, w, x, n)):
        return False
    c = f"{G}/claims/{r}/{w}/{x}{n:05d}"
    for _ in range(2):
        try:
            os.mkdir(c)
        except FileNotFoundError:
            os.makedirs(os.path.dirname(c), exist_ok=True)
            continue
        except FileExistsError:
            if owner_of(c) == owner:
                return True
            if fresh(c):
                return False
            old = f"{G}/claims/old_{w}_{x}{n}_{os.getpid()}_{time.time():.4f}"      # taking it away is atomic too: only one can rename it
            try:
                os.rename(c, old)
            except OSError:
                return False
            shutil.rmtree(old, ignore_errors=True)
            continue
        with open(c + "/owner", "w") as f:
            f.write(owner)
        if os.path.exists(picture(r, w, x, n)):                   # arrived in the meantime
            shutil.rmtree(c, ignore_errors=True)
            return False
        return True
    return False


def missing(s, r):
    return [n for n in range(s["a"], s["b"] + 1, s["step"]) if not os.path.exists(picture(r, s["world"], s["kind"], n % 2430))]


def ready(s, r, n):
    """is the clip of the inner place there for this second? needs: {"city": [195, 495]}. clip_from = this set shows no earlier picture of the clip than that one. wait = a file without which the whole set may not begin (g4/SQUARE_READY: the frozen copy of the square)"""
    if s.get("wait") and not os.path.exists(f"{ROOT}/{s['wait']}"):
        return False
    n = max(n, s.get("clip_from", 0))
    d = s.get("env", {}).get("WORLDS_CLIPS", f"{ROOT}/raw/{r}/clips").replace("/root/worlds", ROOT)
    return all(not a <= n <= b or os.path.exists(f"{d}/{w}/f{n:05d}.exr") for w, (a, b) in s.get("needs", {}).items())


def beat(owner):
    os.makedirs(G + "/beats", exist_ok=True)
    with open(f"{G}/beats/{owner}", "w") as f:
        f.write(time.strftime("%F %T"))


def take(r, owner, many, o):
    beat(owner)
    if os.path.exists(f"{G}/STOP") or os.path.exists(f"{G}/list/{r}.stop"):
        return {"wait": "stopped by g4/STOP or list/*.stop"}
    if not os.path.exists(f"{G}/list/{r}.json"):
        return {"done": True}
    L = json.load(open(f"{G}/list/{r}.json"))
    no, last, left, held, unready = set(filter(None, o.get("not", "").split(","))), o.get("last"), 0, 0, 0
    L = [s for s in L if not s.get("off")]
    top = max([s.get("first", 0) for s in L if missing(s, s.get("to", r))], default=0)
    L.sort(key=lambda s: (not (s["name"] == last and s.get("first", 0) >= top), -s.get("first", 0), -s["cost"]))      # stay with the place that is known already unless something urgent waits; then what others need, then the most expensive one
    round_ = r
    for s in L:
        r = s.get("to", round_)
        m = missing(s, r)
        left += len(m)
        if s["name"] in no or s.get("home") or not m or s.get("ram", 0) > float(o.get("ram", 999)) or s.get("gpu", 0) > float(o.get("gpu", 999)):
            continue
        got = []
        for n in reversed(m):                                      # from the end: the jobs of render-box come from the front
            if not ready(s, r, n):
                unready += 1
                continue
            if claim(r, s["world"], s["kind"], n % 2430, owner):
                got.append(n)
                if len(got) >= min(many, s.get("block", many)):
                    break
            else:
                held += 1
        if got:
            return {"stretch": s, "pics": sorted(got), "round": r}
    if not left:
        return {"done": True}
    return {"wait": f"{left} pictures missing, {held} held by others, {unready} wait for a clip"}


def write_list(r, S):
    p = f"{G}/list/{r}.json"
    with open(p + ".new", "w") as f:
        f.write("[\n" + ",\n".join(json.dumps(s) for s in S) + "\n]\n")
    os.replace(p + ".new", p)


def table(r):
    """the list for reading"""
    T, h, S = [f"{r}: what is drawn, in this order. Change a line: python3 g4/claims.py set {r} <name> cost=<seconds> samples=<n> thr=<x>",
               f"{'name':10s} {'kind':4s} {'seconds of film':>16s} {'pictures':>8s} {'size and samples':24s} {'s each':>7s} {'hours':>6s}  {'needs':14s} where the seconds come from"], 0, json.load(open(f"{G}/list/{r}.json"))
    for s in sorted(S, key=lambda s: (-s.get("first", 0), -s["cost"])):
        n = len(range(s["a"], s["b"] + 1, s["step"]))
        h += n * s["cost"] / 3600
        w = s["words"]
        T.append(f"{s['name']:10s} {s['kind']:4s} {s['a'] / 60:7.2f} -{s['b'] / 60:7.2f} {n:8d} {w[0] + ' ' + w[1] + ' ' + ' '.join(x for x in w if x.startswith('thr=')):24s} {s['cost']:7.1f} {n * s['cost'] / 3600:6.1f}  {' '.join(s['needs']):14s} {s.get('guess', '')}{'  OFF: ' + str(s['off']) if s.get('off') else ''}")
    n = sum(len(range(s["a"], s["b"] + 1, s["step"])) for s in S)
    return "\n".join(T + [f"{'all':10s} {'':4s} {'':16s} {n:8d} {'':24s} {h * 3600 / max(1, n):7.1f} {h:6.1f}  if one picture after the other were drawn on one card"])


def rounds():
    """g4/list/order: names of the rounds, the first one first"""
    try:
        return [x for x in open(f"{G}/list/order").read().split() if os.path.exists(f"{G}/list/{x}.json")]
    except OSError:
        return []


def take_all(owner, many, o):
    """the first round that has something to do. A later one may begin while the first only waits (for a clip, for pictures others hold)"""
    W = []
    for r in rounds():
        x = take(r, owner, many, o)
        if "pics" in x:
            return x
        if "wait" in x:
            W.append(f"{r}: {x['wait']}")
    return {"wait": "; ".join(W)} if W else {"done": True}


def refs(name=None):
    """for every set one picture we have, for the comparison: rather one whose code has not been changed since (code = []), then the newest"""
    out = {}
    for q in dict.fromkeys(["g4_ref", "dress", "rough", *rounds()]):          # g4_ref: three pictures drawn anew by render-box after BLUR LIVE (12-30 15:16)
        for s in json.load(open(f"{G}/list/{q}.json")) if os.path.exists(f"{G}/list/{q}.json") else []:
            r = s.get("to", q)
            if name and s["name"] != name:
                continue
            H = [(os.path.getmtime(p), n) for n in range(s["a"], s["b"] + 1, s["step"]) for p in [picture(r, s["world"], s["kind"], n % 2430)] if os.path.exists(p) and ready(s, r, n)]
            if H:
                t, n = max(H)
                code = [f"{d}/{f}" for d in ("common", "film", s["world"]) if os.path.isdir(f"{ROOT}/src/{d}") for f in sorted(os.listdir(f"{ROOT}/src/{d}")) if f.endswith(".py") and f not in ("card.py", "W.py", "join.py", "finish.py", "run.py") and os.path.getmtime(f"{ROOT}/src/{d}/{f}") > t - 60]
                x = dict(stretch=s, n=n % 2430, round=r, code=code[:6], t=t)
                if s["name"] not in out or (not code, t) > (not out[s["name"]]["code"], out[s["name"]]["t"]):
                    out[s["name"]] = x
    return {"refs": sorted(out.values(), key=lambda x: (bool(x["code"]), x["stretch"]["cost"]))}


def every(r=None):
    d = G + "/claims"
    for a in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        if a.startswith("old_") or r and a != r:
            continue
        for w in sorted(os.listdir(f"{d}/{a}")):
            for p in sorted(os.listdir(f"{d}/{a}/{w}")):
                yield a, w, p, f"{d}/{a}/{w}/{p}"


def main(a):
    o = dict(v.split("=", 1) for v in a if "=" in v)
    a = [v for v in a if "=" not in v]
    if a[0] == "take":
        print(json.dumps(take_all(a[2], int(a[3]), o) if a[1] == "all" else take(a[1], a[2], int(a[3]), o)))
    elif a[0] == "refs":
        print(json.dumps(refs(*a[1:2])))
    elif a[0] == "beat":
        for w in a[1:]:
            beat(w)
        n, H = 0, {w: [] for w in a[1:]}
        for r, w, p, c in every():
            if os.path.exists(f"{ROOT}/raw/{r}/{w}/{p}.exr"):
                shutil.rmtree(c, ignore_errors=True)
                n += 1
            else:
                o = owner_of(c)
                if o in H:
                    H[o].append(int(p[1:]))
        print(json.dumps({"held": H, "arrived": n}))
    elif a[0] == "free":
        n = 0
        for r, w, p, c in every():
            if owner_of(c) == a[1] or owner_of(c).startswith(a[1] + "-"):
                shutil.rmtree(c, ignore_errors=True)
                n += 1
        print(json.dumps({"freed": n}))
    elif a[0] in ("on", "off"):                                   # claims.py off rough wall "why"  /  claims.py on rough wall
        p = f"{G}/list/{a[1]}.json"
        S = json.load(open(p))
        for s in S:
            if s["name"] == a[2]:
                s.pop("off", None)
                if a[0] == "off":
                    s["off"] = a[3] if len(a) > 3 else "off"
        write_list(a[1], S)
        print("ok")
    elif a[0] == "set":                                           # claims.py set final silicon_c cost=60 samples=96 thr=.02
        S = json.load(open(f"{G}/list/{a[1]}.json"))
        for s in S:
            if s["name"] == a[2]:
                if "cost" in o:
                    s["cost"], s["guess"] = float(o["cost"]), "measured"
                if "samples" in o:
                    s["words"][1] = o["samples"]
                if "add" in o:                                    # add=shrink  one more word for run.py;  drop=shrink  takes it away
                    s["words"] = [w for w in s["words"] if w != o["add"]] + [o["add"]]
                if "drop" in o:
                    s["words"] = [w for w in s["words"] if w != o["drop"]]
                if "thr" in o:
                    s["words"] = [w for w in s["words"] if not w.startswith("thr=")] + ["thr=" + o["thr"]]
        write_list(a[1], S)
        print(table(a[1]))
    elif a[0] == "table":
        print(table(a[1]))
    elif a[0] == "state":
        for f in sorted(os.listdir(G + "/list")):
            r = f[:-5]
            if not f.endswith(".json") or len(a) > 1 and a[1] != r:
                continue
            for s in json.load(open(f"{G}/list/{f}")):
                r = s.get("to", f[:-5])
                C = {(w, p): owner_of(c) + ("" if fresh(c) else " (dead)") for _, w, p, c in every(r)}
                m = missing(s, r)
                W = {}
                for n in m:
                    k = C.get((s["world"], f"{s['kind']}{n % 2430:05d}"), "nobody" if ready(s, r, n) else "waits for a clip")
                    W[k] = W.get(k, 0) + 1
                print(f"{r:8s} {s['name']:12s} {len(range(s['a'], s['b'] + 1, s['step'])) - len(m):4d} there, {len(m):4d} missing {W if m else ''}{' OFF: ' + str(s['off']) if s.get('off') else ''}")


if __name__ == "__main__":
    main(sys.argv[1:])
