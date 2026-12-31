"""final_here.py (render-box, plain python3, started by final_here.sh): draws a whole round of the common list on this machine, joins the film and checks it. Runs to its end without anybody.
    What it is doing: tail g4/<round>_log.txt.  All words of the jobs: cache/final_here/<round>/<set>.log.  Stop: kill <number in the first line of the log>; it ends its own jobs, nothing that is finished gets lost.
    It can be started again at any time and goes on where it was. A G4 (g4/farm.py) may join or vanish: every picture has one owner (g4/claims.py), what an owner that is gone held is drawn here.
Order: ORDER below, two jobs side by side, chosen so that both fit into the memory and only one of them needs the main place at the card. A picture whose inner screen is not there yet is never drawn.
MORE is no failure. A picture that ends two jobs is left out for this round. A set that ends three times without a new picture is left, written down and tried again when all the others are through (at most three rounds)."""
import ast
import fcntl
import glob
import hashlib
import json
import os
import re
import signal
import subprocess
import sys
import threading
import time

R = os.environ.get("WORLDS", "/root/worlds")                                   # another root only for the trial with a pretend gate
os.chdir(R)
sys.path.insert(0, R + "/g4")
import claims                                                                # noqa: E402

ROUND = sys.argv[1] if len(sys.argv) > 1 else "final"
O = dict(x.split("=", 1) for x in sys.argv[2:] if "=" in x)
PLACES, GB = int(O.get("places", 2)), float(O.get("gb", 28))                # jobs side by side, GB for both together (W has the same limit and the last word)
SIZE, FPS, SOUND, SMALLER = O.get("size", "2560x1440"), int(O.get("fps", 60)), O.get("sound", R + "/sound/mix_v6.flac"), O.get("copy", "1920x1080")
ORDER = "city_w city_v kitchen_w silicon_c silicon_b silicon_d moth_w kitchen city_a moth reef shrimp city_z wall_e wall_d wall_c reef_hole wall_b wall_a cosmos_b cosmos silicon_a pixel_b pixel_a pixel_c".split()
INNER = ("city", "kitchen", "moth")                                          # their wide pictures are the screens of the next place
WORRY = re.compile(r"LEFT OUT|\bBAD\b|stand-in|is missing|stands still|[Oo]ut of (GPU )?memory|Traceback|OTHER SETTINGS|over its time|used [\d.]+ GB but asked")          # large and small letters count: the kitchen says every time that some leaves of its plant are left out
D, LOG = f"{R}/cache/final_here/{ROUND}", f"{R}/g4/{ROUND}_log.txt"
os.makedirs(D, exist_ok=True)
PAUSE = float(os.environ.get("NAP", 20))                                       # seconds before a job that failed starts again
T0, lock, stop, procs, running, gave_up, checks = time.time(), threading.RLock(), threading.Event(), {}, {}, {}, []
begun = {}                                                                   # cost of what was missing when this program began, for the hours left


def sets():
    """the list, read anew every time: settings may be corrected while it runs"""
    L = {s["name"]: s for s in json.load(open(f"{R}/g4/list/{ROUND}.json")) if not s.get("off")}
    return [L[n] for n in ORDER if n in L] + [s for n, s in L.items() if n not in ORDER]


def main_only(s):
    """does this set need the main place at the card? Never two of them at once, the other place would stand empty. The same rules as in run.py"""
    return s["world"] == "city" or "main" in s["words"] or s["world"] == "wall" and s["b"] / 60 > 20.07


culprits = {}                                                                # set -> {picture: how often a job ended at it}. Twice = it is left for the next round, so that a bad picture never holds up its set


def bad_ones(s):
    return {n for n, k in culprits.get(s["name"], {}).items() if k >= 2}


def limits():
    """places and GB that count now. night=30.20:00,2,28 : from the 30th, 20:00 UTC on two places and 28 GB (the machine is shared with others then)"""
    if "night" in O:
        t, p, g = O["night"].split(",")
        if time.strftime("%d.%H:%M", time.gmtime()) >= t:
            return int(p), float(g)
    return PLACES, GB


def where(s):
    return s.get("to", ROUND)


def gaps(s):
    return claims.missing(s, where(s))


def free(s):
    """missing pictures nobody else is drawing and whose inner screen is there"""
    r = where(s)
    return [n for n in gaps(s) if claims.ready(s, r, n) and not claims.fresh(f"{claims.G}/claims/{r}/{s['world']}/{s['kind']}{n % 2430:05d}")]


def ranges(ns, step):
    """225,226,227,230 -> 225-227,230"""
    out, i = [], 0
    while i < len(ns):
        j = i
        while j + 1 < len(ns) and ns[j + 1] == ns[j] + step:
            j += 1
        out.append(str(ns[i]) if i == j else f"{ns[i]}-{ns[j]}" + (f":{step}" if step > 1 else ""))
        i = j + 1
    return ",".join(out)


def left():
    """seconds of the card that are still to be drawn, pictures there, pictures in all"""
    c = h = a = 0
    for s in sets():
        m, k = len(gaps(s)), len(range(s["a"], s["b"] + 1, s["step"]))
        c, h, a = c + m * s["cost"], h + k - m, a + k
    return c, h, a


def say(text):
    c, h, a = left()
    e = time.time() - T0
    speed = (begun["c"] - c) / e if begun and e > 900 and begun["c"] - c > 300 else 1.2                                      # seconds of a picture alone that get done in one second, all machines together
    with lock, open(LOG, "a") as f:
        l = f"{time.strftime('%d. %H:%M:%S', time.gmtime())}  {e / 3600:5.2f} h done, {c / 3600 / max(speed, .05):5.2f} h left, {h} of {a} pictures | {text}"
        f.write(l + "\n")
        print(l, flush=True)


def links():
    """the wide pictures as they arrive (from here or from the G4) become the next place's screen"""
    for w in INNER:
        d = f"raw/{ROUND}/clips/{w}"
        os.makedirs(d, exist_ok=True)
        for p in glob.glob(f"raw/{ROUND}/{w}/w?????.exr"):
            q = f"{d}/f{os.path.basename(p)[1:]}"
            try:
                if os.path.exists(q) and os.path.samefile(p, q):
                    continue
                os.link(p, q + ".new")
                os.replace(q + ".new", q)
                if os.path.exists(q + ".new"):                                # both names were the same file already
                    os.remove(q + ".new")
            except OSError as e:
                print("links", e, flush=True)


def wall_final():
    """the wall's own list for the end (rooms that may still be missing, reef on its card, cards, light, mix). What it would write into TALK.md goes into a file of this round"""
    p = next((x for x in ("src/wall/final.sh", "cache/joins/even/final.sh") if os.path.exists(x)), None)
    q = f"{D}/wall_final.sh"
    if p:
        with open(q, "w") as f:
            f.write(re.sub(r"^read -r O0 O1 < <\(.*?\);", lambda _: "O0={} O1={};".format(*over()), open(p).read().replace(">> src/crowd2/TALK.md", f">> {D}/wall_talk.txt"), flags=re.M))      # its own look at OVER always takes the first pair, also without WALL_HOLD (12-30)
    return q if p else None


def over():
    """the seconds in which the wall goes over from rooms to cards (scene.OVER), for the camera this list has"""
    e = next((s["env"] for s in sets() if s["world"] == "wall"), {})
    v = re.findall(r"\d+\.\d+", re.search(r"^OVER = (.*?)\s*#", open("src/wall/scene.py").read(), re.M)[1])
    return v[:2] if len(v) == 2 or {**os.environ, **e}.get("WALL_HOLD", "0") == "1" else v[2:4]


def wall_fits():
    """does the list cover the wall's real rooms in the stretches of film.sh's TABLE, until the second where the cards take over? -> what is wrong, or nothing"""
    W = sorted((s for s in sets() if s["world"] == "wall"), key=lambda s: s["a"])
    env = {**os.environ, **(W[0]["env"] if W else {})}
    last = float(over()[1])
    T = [l.split() for l in subprocess.run(["bash", "src/wall/film.sh", "parts", "18.75", f"{last}"], capture_output=True, text=True, env=env).stdout.splitlines() if l.strip()]
    want = [(round(float(x[0]) * 60), round(float(x[1]) * 60), x[3]) for x in T]
    k = W[0]["step"] if W else 1
    even = lambda n: n + -n % k                                                # 30 a second: only even numbers
    have = [(s["a"], s["b"], s["env"].get("WALL_UNTIL")) for s in W]
    if not want or want[0][0] > 1125 + k or want[-1][1] < round(last * 60) or any(b[0] != a[1] + 1 for a, b in zip(want, want[1:])):
        return f"film.sh's TABLE has a gap or ends before {last} s: {want}"
    if len(want) != len(have) or any(a[1] != b[1] or a[2] != b[2] for a, b in zip(want, have)) or any(even(a[0]) != b[0] for a, b in zip(want[1:], have[1:])) or have[0][0] > even(1125):
        return f"the list has {have}, film.sh's TABLE says {want}. Mend it: python3 g4/wall_sets.py"
    return ""


def run(name, cmd, env=None, log=None):
    """one job, all its words into a log; -> code, its lines"""
    L = []
    with open(log or f"{D}/{name}.log", "a", buffering=1) as f:
        f.write(f"\n##### {time.strftime('%d. %H:%M:%S', time.gmtime())} {' '.join(cmd)}\n")
        p = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace", env=env)
        procs[name] = p
        for l in p.stdout:
            f.write(l)
            L.append(l.rstrip())
            del L[:-3000]
        c = p.wait()
        procs.pop(name, None)
        f.write(f"##### code {c}\n")
    return c, L


def draw(s, ns):
    env = {**os.environ, **s["env"]}
    if s["world"] == "city":
        env["LONG"] = "480" if int(s["words"][1]) <= 200 else "420"            # turns of 8 and 7 minutes at the main place. The card ends a job after 570 s, and with three places one picture takes 40 to 49 s, with 512 samples up to 85 s: 540 s was too long (20:32:56, city_w)
    m = min(19, int(s["ram"] * 1.1 + 1.5))
    cmd = ["./W", *(["-f"] if ROUND == "final" or O.get("first") == "1" else []), "-m", str(m), "-t", "6" if s["world"] == "city" else "4", s["script"], s["world"], f"{s['a'] / 60:.4f}", f"{s['b'] / 60:.4f}", *s["words"], f"at={ranges(ns, s['step'])}", f"from={where(s)}"] + (["wide"] if s["kind"] == "w" else [])
    return run(s["name"], cmd, env)


def worries(L):
    W = {}
    for l in L:
        if WORRY.search(l) and not l.startswith("#"):
            k = re.sub(r"[\d.]+", "#", l)[:80]
            W.setdefault(k, [0, l[:170]])[0] += 1
    return "; ".join(f"{t} ({n}x)" if n > 1 else t for n, t in list(W.values())[:3])


def cap():
    """GB a job may need right now: file cache/final_here/<round>/cap. As long as it is there only one job runs at a time and larger sets wait; take the file away and all goes on as usual"""
    try:
        return float(open(f"{D}/cap").read().split()[0])
    except (OSError, ValueError, IndexError):
        return None


def pick(tries):
    """the next set for a free place, or None. Under the lock"""
    top = cap()
    if top and running:
        return None
    places, gb = limits()
    if len(running) >= places:
        return None
    held = sum(x["ram"] * 1.1 for x in running.values())
    busy = any(main_only(x) for x in running.values())
    fits = []
    for s in sets():
        if s["name"] in running or tries.get(s["name"], 0) >= 3 or running and held + s["ram"] * 1.1 + .5 > gb:
            continue
        if main_only(s) and busy or top and s["ram"] > top or shut_out(s) and time.time() - shut["t"] < float(O.get("again", 60)):
            continue
        ns = [n for n in free(s) if n not in bad_ones(s)]
        if ns:
            fits.append((s, ns))
            break
    return fits[0] if fits else None


told, idle = set(), {}


def stuck():
    """nothing runs, nothing can begin, nobody else holds a picture, no file is awaited: the rest waits for clips that do not come in this round. Under the lock"""
    M = [(s, gaps(s)) for s in sets()]
    for s, m in M:
        w = s.get("wait")
        if m and w and not os.path.exists(f"{R}/{w}"):
            if w not in told:
                told.add(w)
                say(f"WAITING for {w}: {' '.join(x['name'] for x, _ in M if x.get('wait') == w)} (and what needs their pictures). All other sets go on")
            return False
    if any(m and shut_out(s) for s, m in M):                                     # said already by square(); it is looked at again every minute
        return False
    if running or any(claims.fresh(f"{claims.G}/claims/{where(s)}/{s['world']}/{s['kind']}{n % 2430:05d}") for s, m in M for n in m):
        idle.pop("t", None)
        return False
    return time.time() - idle.setdefault("t", time.time()) > max(40, 2 * PAUSE)


shut = {}                                                                    # the square is held: t = when it was looked at last, why = what is wrong


def square(first=False):
    """is the frozen copy of the square (wallc's, 1174 files: code, bodies, signs, cars) still what was approved? -> True or False, and one line that says which file changed. Only for sets with QTREE in their env.
    freeze.py looks at quick/ and all the data; the copy itself (quick_final/, what is really drawn from) is looked at here"""
    T = {s["env"]["QTREE"] for s in sets() if s["env"].get("QTREE")}
    if not T:
        return True
    F, t = "cache/wallc/light/", time.time()
    try:
        r = subprocess.run(["python3", F + "freeze.py", "check"], capture_output=True, text=True, timeout=180)
        a = next((l for l in r.stdout.splitlines() if l.startswith("FREEZE CHECK")), (r.stdout + r.stderr).strip()[-200:] or f"no answer, code {r.returncode}")
        why = "" if r.returncode == 0 and a.startswith("FREEZE CHECK YES") else a
        want = {p[len(F + "quick/"):]: m for m, p in (l.rstrip("\n").split("  ", 1) for l in open(F + "quick_final.md5")) if p.startswith(F + "quick/")}
        for tree in sorted(T):
            bad = [p for p, m in want.items() if not os.path.exists(f"{F}{tree}/{p}") or hashlib.md5(open(f"{F}{tree}/{p}", "rb").read()).hexdigest() != m]
            if bad or not want:
                why += f" {F}{tree}: changed or gone {bad[:8]}"
    except Exception as e:
        why = f"the check could not be made: {e!r}"[:300]
    with lock:
        was = shut.get("why")
        shut.clear()
        if why:
            shut.update(t=time.time(), why=why)
    if why and why != was:
        say(f"SQUARE HELD, no picture of the city is drawn (nor what needs its pictures), all other sets go on: {why[:600]}. Looked at again every minute, it goes on by itself when the answer is YES")
    elif not why and (first or was):
        say(f"SQUARE as approved: {a[:60]}, {time.time() - t:.0f} s" + (". It goes on" if was else ""))
    return not why


def shut_out(s):
    """a set of the square while its frozen copy is not what was approved"""
    return bool(shut) and bool(s["env"].get("QTREE"))


def place(k, tries):
    """one of the places. A fault of this program itself never empties it: it is written down and the place goes on"""
    while not stop.is_set():
        try:
            return places_work(k, tries)
        except Exception as e:
            t = e.__traceback__
            while t.tb_next:
                t = t.tb_next
            say(f"FAILED place {k + 1}, a fault in final_here.py line {t.tb_lineno}: {e!r}. It goes on in {PAUSE:g} s")
            with lock:
                mine = here.pop(k, None)
                if mine:
                    running.pop(mine, None)
            stop.wait(PAUSE)


here = {}                                                                    # place -> the set it has right now


def places_work(k, tries):
    while not stop.is_set():
        with lock:
            x = pick(tries)
            here.pop(k, None)
            if x:
                running[x[0]["name"]] = x[0]
                here[k] = x[0]["name"]
                idle.pop("t", None)
        if not x:
            with lock:
                rest = [s for s in sets() if set(gaps(s)) - bad_ones(s) and tries.get(s["name"], 0) < 3]
                over_ = bool(rest) and not running and stuck()
            if not rest:
                return
            if over_:
                say(f"NOTHING CAN BEGIN: {' '.join(s['name'] for s in rest)} wait for clips that are missing. Next round")
                return
            stop.wait(5)
            continue
        s, ns = x
        if s["env"].get("QTREE") and not square():
            with lock:
                running.pop(s["name"], None)
            continue
        n, t1, before = s["name"], time.time(), len(gaps(s))
        say(f"START {n}, place {k + 1}: {len(ns)} pictures" + (f", start {tries[n] + 1} after a failure" if tries.get(n) else ""))
        code(n)
        try:
            c, L = draw(s, ns)
        except Exception as e:
            c, L = 99, [repr(e)]
        links()
        after = len(gaps(s))
        drew = sum(int(m[1]) for l in L for m in [re.match(r"DREW (\d+)", l)] if m)
        more = any(l.startswith("MORE") for l in L)
        with lock:
            running.pop(n, None)
            bad = c != 0 or (before == after and not drew)
            if bad and before == after or c == 7:
                tries[n] = 3 if c == 7 else tries.get(n, 0) + 1              # 7 = other settings than the folder has: to start it again cannot help
            elif bad:
                tries[n] = tries.get(n, 0) + (1 if before - after < 5 else 0)
            else:
                tries[n] = 0
            left_ = [x for x in ns if x in set(gaps(s))]
            if c not in (0, 7) and left_ and not stop.is_set():
                q = culprits.setdefault(n, {})
                q[left_[0]] = q.get(left_[0], 0) + 1
                if q[left_[0]] == 2 and len(bad_ones(s)) <= 3:              # the next start begins behind it. More than three such pictures: then it is not the pictures
                    tries[n] = 0
                    out_ = left_[0]
                else:
                    out_ = None
            else:
                out_ = None
        if stop.is_set():
            return
        w = worries(L)
        say(f"{'END' if not bad else 'FAILED'} {n}: code {c}, {before - after} pictures in {(time.time() - t1) / 60:.1f} min, {after} missing" + (", MORE" if more else "") + (f". LOOK AT: {w}" if w else ""))
        if out_ is not None:
            say(f"PICTURE {out_} of {n} ended two jobs: left for the next round")
        if tries.get(n, 0) >= 3:
            say(f"LEFT FOR LATER {n}: three starts without success. {next((l for l in reversed(L) if l.strip() and not l.startswith('W done')), '')[:160]}")
        elif bad:
            stop.wait(PAUSE)


def reads(root, script, name):
    """all files of our own code that a place loads: from its scene.py and the program that draws it, along the imports"""
    pre, seen, todo = root + "/", set(), [f"{root}/{name}/scene.py", f"{root}/film/run.py", script]
    while todo:
        p = todo.pop()
        if p in seen or not os.path.exists(p):
            continue
        seen.add(p)
        try:
            tree = ast.parse(open(p).read())
        except (SyntaxError, OSError, ValueError):
            continue
        words = {n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str) and n.value.isidentifier()}
        here = os.path.dirname(p)[len(pre):].replace("/", ".") if p.startswith(pre) else ""
        for n in ast.walk(tree):
            M = []
            if isinstance(n, ast.Import):
                M = [a.name for a in n.names]
            elif isinstance(n, ast.ImportFrom):
                b = ".".join(x for x in (here if n.level else "", n.module or "") if x)
                M = [b] + [f"{b}.{a.name}" for a in n.names]
            elif isinstance(n, ast.Call) and getattr(n.func, "attr", getattr(n.func, "id", "")) in ("import_module", "__import__") and n.args:
                a = n.args[0]                                                    # "kitchen." + name, f"{who}.room_{room}": a star where a word is put in
                part = lambda x: str(x.value) if isinstance(x, ast.Constant) else "".join(part(y) for y in x.values) if isinstance(x, ast.JoinedStr) else part(x.left) + part(x.right) if isinstance(x, ast.BinOp) else "*"
                m = part(a)
                if "*" not in m:
                    M = [m]
                elif not m.endswith("*.scene"):                                  # run.py itself: every place, the right one is in the list already
                    todo += [q for q in glob.glob(pre + m.replace(".", "/") + ".py") if not m.endswith(".*") or os.path.basename(q)[:-3] in words]
            for m in M:
                for q in (pre, os.path.dirname(p) + "/"):                        # from the root, or a neighbour in the same folder
                    q += m.replace(".", "/")
                    todo += [q + ".py", q + "/__init__.py"]
    return seen


def whose(files):
    """which sets read a changed file, and how much of them is drawn already: that is what may have to be drawn again. Code along the imports, computed files by the folder of cache/ the code names"""
    A, S, seen = {}, sets(), {}
    for s in S:
        root = "cache/wallc/light/" + s["env"].get("QTREE", "quick") if s["world"] == "city" else "src"
        k = root, s["script"], s["world"]
        if k not in seen:
            P = reads(*k)
            seen[k] = P, "\n".join(open(p, errors="replace").read() for p in P)
        P, text = seen[k]
        A[s["name"]] = {f for f in files if f in P or f.startswith("cache/") and not f.startswith("cache/wallc/light/") and re.search(re.escape("/".join(f.split("/")[:2])) + r"\b", text)}
    J = reads("src", "src/film/join.py", "film") | {"src/film/finish.py"}
    for q in ("src/wall/final.sh", "cache/joins/even/final.sh", "src/wall/film.sh"):                       # the cards of the wall and what they load
        for x in set(re.findall(r"[\w./]+\.py", open(q).read())) if os.path.exists(q) else []:
            for y in (x, "src/wall/" + x, "cache/joins/even/" + x):
                J |= reads("src", y, "-") if os.path.exists(y) else set()
    groups = {}
    for f in files:
        g = tuple(n for n in A if f in A[n])
        groups.setdefault((g, f in J or f.startswith(("src/wall/", "cache/joins/")) and f.endswith(".sh")), []).append(f)
    out = []
    for (g, j), F in sorted(groups.items(), key=lambda x: -len(x[0][0])):
        names = []
        for s in S:
            if s["name"] in g:
                a = len(range(s["a"], s["b"] + 1, s["step"]))
                names.append((a - len(gaps(s)), a, s["name"]))
        drawn = [f"{n} ({h} of {a})" for h, a, n in names if h]
        t = "ALL SETS" if len(g) == len(S) else " ".join(g)
        t = (f"{t}. DRAWN ALREADY, perhaps once more: {', '.join(drawn)}" if drawn else f"{t}, nothing of it is drawn yet") if g else ""
        t += (" and " if t and j else "") + ("the end (cards of the wall, join)" if j else "")
        out.append(f"{' '.join(F[:6])}{f' and {len(F) - 6} more' if len(F) > 6 else ''} -> {t or 'read by no set'}")
    return out


def code(when):
    """has anybody changed a line of the code, or a computed file, since this round began? Says which files, once for every change (all: cache/final_here/<round>/code.txt)"""
    f, H = f"{D}/code.json", {}
    for top in ("src", *sorted({"cache/wallc/light/" + s["env"].get("QTREE", "quick") for s in sets() if s["world"] == "city"})):
        for d, ds, fs in os.walk(top):
            ds[:] = [x for x in ds if not re.match(r"(dev|old|before|next|try|test|__pycache__|\.)", x)]
            for x in fs:
                if x.endswith((".py", ".sh")):
                    try:
                        H[f"{d}/{x}"] = hashlib.md5(open(f"{d}/{x}", "rb").read()).hexdigest()
                    except OSError:
                        pass
    for x in glob.glob("cache/joins/even/*.py") + glob.glob("cache/joins/even/*.sh"):                                  # the wall's cards and their mix
        try:
            H[x] = hashlib.md5(open(x, "rb").read()).hexdigest()
        except OSError:
            pass
    for d in glob.glob("cache/*/"):                                           # what the makers computed (clouds, maps, bodies): size and time of the files lying directly there. New ones are normal, changed ones are not
        for x in os.listdir(d) if d.split("/")[1] not in ("lead", "tokens", "final_here", "try") else []:
            if x.endswith((".vdb", ".npz", ".npy", ".exr", ".png")):
                try:
                    a = os.stat(d + x)
                    H[d + x] = f"{a.st_size} {a.st_mtime:.0f}"
                except OSError:
                    pass
    with lock:
        old = json.load(open(f)) if os.path.exists(f) else H
        new = sorted(k for k in set(H) | set(old) if H.get(k) != old.get(k) and not (k.startswith("cache/") and k.endswith((".vdb", ".npz", ".npy", ".exr", ".png")) and k not in old))
        if new or not os.path.exists(f):
            with open(f + ".new", "w") as g:
                json.dump(H, g)
            os.replace(f + ".new", f)
        if new:
            with open(f"{D}/code.txt", "a") as g:
                g.write(f"{time.strftime('%d. %H:%M:%S', time.gmtime())} before {when}: {' '.join(new)}\n")
            try:
                W = whose(new)
            except Exception as e:                                               # never a reason to stand still
                W = [f"{' '.join(new)[:260]} (whose they are could not be found: {e!r})"]
            for w in W[:8]:
                say(f"CODE CHANGED since the last look: {w[:700]}")


def film_same():
    """is src/common/film.py (camera, clips, hand-overs) the one that was agreed for this round? g4/FILM_MD5 has its number"""
    a = hashlib.md5(open("src/common/film.py", "rb").read()).hexdigest()
    b = open("g4/FILM_MD5").read().split()[0] if os.path.exists("g4/FILM_MD5") else a
    return "" if a == b else f"src/common/film.py is {a[:8]}, agreed was {b[:8]}. If the new one is right: md5sum src/common/film.py > g4/FILM_MD5"


def checker():
    """after every set: bad.py on what is new, light_check.py when it exists. One after the other, beside the drawing"""
    seen, since = {s["name"]: bool(not gaps(s)) for s in sets()}, time.time()
    while not stop.is_set():
        end = checks and checks[-1] == "end"
        new = [s["name"] for s in sets() if not seen.get(s["name"]) and not gaps(s)]
        for n in new:
            seen[n] = True
        if new:
            t, since = since, time.time()
            say(f"COMPLETE {' '.join(new)}")
            look(new, t - 60)
        elif end:
            return
        stop.wait(5)


def look(new, t=0):
    """t = only pictures newer than this moment (bad_new.py counts the minutes after the waiting at W)"""
    c, L = run("bad", ["./W", "-m", "3", "-t", "4", "g4/bad_new.py", f"{t:.0f}", ROUND, f"{ROUND}_real"])
    L = [l for l in L if l.strip() and not l.startswith(("W ", "Blender"))]
    say(f"CHECK bad.py after {' '.join(new)}: code {c}. {' / '.join(x.strip()[:110] for x in L[-4:])}")
    LC = next((x for x in ("tools/light_check.py", "cache/city/light/light_check.py") if os.path.exists(x)), None)
    for s in sets() if LC else []:                                           # it wants finished pictures (jpg): only for what the film's camera sees; the hand-overs come at the end, on the joined film
        if s["name"] not in new or s["kind"] != "f" or s["name"] == "reef_hole" or stop.is_set():
            continue
        r, d = where(s), f"raw/{ROUND}_look/{s['name']}"
        os.makedirs(d + "/exr", exist_ok=True)
        N = [n % 2430 for n in range(s["a"], s["b"] + 1, s["step"])]
        for n in N:
            if not os.path.exists(f"{d}/exr/f{n:05d}.exr"):
                os.symlink(f"{R}/raw/{r}/{s['world']}/f{n:05d}.exr", f"{d}/exr/f{n:05d}.exr")
        c, _ = run("light", ["./W", "-m", "3", "-t", "4", "src/film/finish.py", f"{R}/{d}/exr", f"{R}/{d}", f"until={len(N)}", "wait=20"])
        light(f"after {s['name']}", LC, d, f"{s['a'] / 60:.3f}", f"{s['b'] / 60:.3f}")
        for p in glob.glob(f"{d}/*.jpg"):
            os.remove(p)


def light(what, LC, d, *sec):
    """light_check.py: how many places each of its lists has, and the worst one"""
    m = "8" if len(glob.glob(f"{d}/*.jpg")) > 1000 else "3"      # measured: 1215 pictures 1.7 GB, 2430 pictures 5.6 GB. With 3 the gate would have ended it in the final
    c, L = run("light", ["./W", "-p", "-m", m, "-t", "8", LC, d, *sec, f"fps={60}", f"out={D}/light_{what.split()[-1]}"])
    L = [l.strip() for l in L if l.strip() and not l.startswith("W ")]
    A = [re.sub(r"\s+", " ", f"{l[:60]} -> {L[i + 1][:90]}") for i, l in enumerate(L[:-1]) if re.match(r"[A-E]\s", l)]
    say(f"CHECK light {what}: code {c}. " + (" / ".join(A) if A else " / ".join(L[-3:])[:300]) + f"  (all: cache/final_here/{ROUND}/light_{what.split()[-1]})")


def step(name, cmd, out=None, tries=3, **k):
    """one step after the drawing; out = file that has to be new afterwards"""
    for i in range(tries):
        if stop.is_set():
            return False
        t = time.time()
        c, L = run(name, cmd, **k)
        good = c == 0 and (not out or os.path.exists(out) and os.path.getmtime(out) >= t - 2)
        w = worries(L)
        say(f"{'STEP' if good else 'FAILED'} {name}: code {c}, {(time.time() - t) / 60:.1f} min" + (f", {os.path.getsize(out) / 1e6:.0f} MB" if good and out else "") + (f". LOOK AT: {w}" if w else "") + ("" if good else f". {L[-1][:160] if L else ''}"))
        if good:
            return True
        stop.wait(10)
    return False


def finish():
    """cards of the wall from 21.2 s on, film, small copy, checks"""
    every = 60 // FPS
    w = min((s for s in sets() if s["world"] == "wall"), key=lambda s: s["a"], default=None)      # the first stretch: its rays are the usual ones, the last stretch before the cards has more (final.sh knows that itself)
    os.environ.update({k: v for k, v in w["env"].items() if k == "WALL_HOLD"} if w else {})                                   # the same camera for the cards and the join
    q = wall_final()
    late = sorted({n for x in sets() if x["world"] == "reef" for n in gaps(x) if n >= 1265})                                     # final.sh waits for these without end (seen in the trial, 12-30 18:14)
    if late and w:
        say(f"FAILED wall_final, not started: the reef's pictures {ranges(late, every)[:120]} are missing and it would wait for them for ever. The film is joined without the wall's cards")
    elif q and w:
        for f in (f"{D}/wall_talk.txt", f"cache/wall/logs/{ROUND}/all.log"):
            if os.path.exists(f):
                os.remove(f)
        step("wall_final", ["bash", q, ROUND, "GO", SIZE, w["words"][1], next(x[4:] for x in w["words"] if x.startswith("thr=")), str(FPS)], tries=2)
        for f in (f"{D}/wall_talk.txt",):
            for l in open(f).read().splitlines() if os.path.exists(f) else []:
                if l.strip():
                    say(f"WALL {l[:300]}")
    elif w:
        say("FAILED wall_final: no final.sh of the wall found")
    wall = [n for n in range(1125 + -1125 % every, 1407, every) if not os.path.exists(f"raw/{ROUND}/wall/f{n:05d}.exr")]
    if wall:
        say(f"WALL: {len(wall)} pictures missing in raw/{ROUND}/wall: {ranges(wall, every)[:150]}")
    gap = sum(len(gaps(s)) for s in sets())
    big = f"{R}/out/lead/{ROUND}_{SIZE.split('x')[1]}{'_WITH_GAPS' if gap or wall else ''}.mp4"
    small = big.replace(SIZE.split("x")[1], SMALLER.split("x")[1], 1)
    ok = step("join", ["./W", "-m", "6", "-t", "10", "src/film/join.py", "film", "0", "40.5", f"size={SIZE}", f"fps={FPS}", f"from={ROUND}", f"sound={SOUND}", f"out={big}"], big)
    if not ok:
        return False
    j = [l for l in open(f"{D}/join.log", errors="replace") if l.startswith("JOINED")]
    say(j[-1].strip()[:200])
    x, y = SMALLER.split("x")
    step("copy", ["nice", "-n", "5", "ffmpeg", "-y", "-loglevel", "error", "-i", big, "-vf", f"scale={x}:{y}:flags=lanczos:in_color_matrix=bt709:out_color_matrix=bt709:in_range=tv:out_range=tv", "-c:v", "libx264", "-crf", "16", "-preset", "medium", "-pix_fmt", "yuv420p",
                  "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-c:a", "copy", "-movflags", "+faststart", small], small)
    P, S = f"raw/{ROUND}_film", f"out/lead/{ROUND}_checks"
    for p in glob.glob(f"{P}/[fn]*.jpg"):                                    # pictures of an older film of this round
        os.remove(p)
    step("rough_checks", ["nice", "-n", "5", "python3", "tools/rough_checks.py", small, P, S, f"fps={FPS}"])
    step("cue_sheet", ["nice", "-n", "5", "python3", "tools/cue_sheet.py", small, P, S])
    LC = next((x for x in ("tools/light_check.py", "cache/city/light/light_check.py") if os.path.exists(x)), None)
    if LC and not stop.is_set():
        light("whole film", LC, P)
    look(["everything"])
    return not gap and not wall


def clock():
    """every 30 minutes one line, also when nothing starts or ends"""
    while not stop.wait(float(O.get("every", 30)) * 60):
        with lock:
            r = " and ".join(f"{n} ({len(gaps(s))} missing)" for n, s in running.items())
        say(("SQUARE STILL HELD, see above. " if shut else "") + f"STILL AT IT: {r or 'no drawing'}" + (f", also {', '.join(k for k in procs if k not in running)}" if set(procs) - set(running) else ""))


def end(*_):
    stop.set()
    with open(LOG, "a") as f:
        f.write(f"{time.strftime('%d. %H:%M:%S', time.gmtime())}  STOPPED BY HAND. Start it again: g4/final_here.sh {' '.join(sys.argv[1:])}\n")
    for p in list(procs.values()):
        p.terminate()


def main():
    one = open(f"{D}/lock", "a")
    try:
        fcntl.flock(one, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        sys.exit("it is running already")
    if ROUND == "final" and not os.path.exists(R + "/g4/FINAL_YES"):
        sys.exit("g4/FINAL_YES is not there. Nothing is drawn before Zach's yes")
    x = wall_fits() if O.get("wall", "check") == "check" else ""
    if x:
        sys.exit(f"NOT STARTED, the wall's stretches do not fit: {x}")
    x = film_same()
    if x:
        sys.exit(f"NOT STARTED: {x}")
    signal.signal(signal.SIGTERM, end)
    signal.signal(signal.SIGINT, end)
    os.makedirs(f"raw/{ROUND}/clips", exist_ok=True)
    for p in glob.glob("raw/rough2/clips/*.exr"):                            # the pictures a screen shows before and after its clip
        q = f"raw/{ROUND}/clips/{os.path.basename(p)}"
        if not os.path.exists(q):
            os.link(p, q)
    links()
    c, h, a = left()
    begun.update(c=c)
    say(f"BEGIN {ROUND}, number {os.getpid()}, {limits()[0]} places, {limits()[1]:g} GB{', from ' + O['night'].split(',')[0] + ' UTC on ' + O['night'].split(',')[1] + ' and ' + O['night'].split(',')[2] if 'night' in O else ''}. Stop: kill {os.getpid()}")
    code("the beginning")
    square(first=True)
    threading.Thread(target=clock, daemon=True).start()
    look_ = threading.Thread(target=checker)
    look_.start()
    threading.Thread(target=lambda: [links() for _ in iter(lambda: stop.wait(10), True)], daemon=True).start()
    for go in range(1, 4):
        tries, was = {}, sum(len(gaps(s)) for s in sets())
        culprits.clear()
        if not was:
            break
        if go > 1:
            say(f"ROUND {go}: {was} pictures missing in {' '.join(s['name'] for s in sets() if gaps(s))}")
        P = [threading.Thread(target=place, args=(k, tries)) for k in range(PLACES)]
        for p in P:
            p.start()
            stop.wait(2)
        for p in P:
            while p.is_alive():
                p.join(1)
        if stop.is_set():
            return
    checks.append("end")
    while look_.is_alive():
        look_.join(1)
    m = {s["name"]: ranges(gaps(s), s["step"]) for s in sets() if gaps(s)}
    say("ALL PICTURES THERE" if not m else f"GAPS that stay: {json.dumps(m)[:400]}")
    good = finish()
    if not stop.is_set():
        say("ALL OVER, film ready to look at" if good else "ALL OVER, BUT NOT GOOD: see FAILED, GAPS and WALL above")


main()
