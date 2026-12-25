"""run.py --out <abs folder> --snap <abs folder> --w 1920 --samples 48 [--noise .02] [--plan preview|final] [--ref <folder of the preview pictures>] [--range 0:3600] [--places <file or number>] [--span <pictures per start>] [--more 2130:2390:256[,first:end:samples]] [--yes "<the owner's words>"]
Draws the film with film.py in many short starts and checks every picture after writing.
--dry 1: only print the pieces.
--more: these pictures get their own number of samples; pieces are cut there, so no program mixes two numbers.
preview: every 2nd picture, inside each piece coarse first. final: the even pictures of the whole film, then the odd ones; needs --yes and --ref.
Pieces: --span pictures a start (90); 60 where most memory is needed (second 14 to 18 and from 54 on); those are spread over the run, two at once at most and never on the same card.
A picture is thrown away and drawn again by a fresh program if: wrong size, unreadable, black, or not as bright as the preview picture (whole picture and 16 x 9 fields). If it comes out the same twice it is kept and listed in look.txt (black ones never).
A program that runs out of card memory, ends early or stands still for 12 minutes is stopped by its own number; its piece goes back into the line and a fresh program goes on where it stopped.
Same call again = goes on. touch <out>/STOP = stop my programs and end. State: <out>/state.txt, log: <out>/run.log, Blender: <out>/log/"""
import os, sys, time, re, json, fcntl, subprocess, signal, numpy as np; from PIL import Image; from concurrent.futures import ThreadPoolExecutor
A = dict(dry="", more="", plan="preview", noise=".02", range="0:3600", places="/root/work/christmas/film/places", span="90", ref="", yes="", fmt="png8", gap="5", free="30"); v = sys.argv[1:]
for k, x in zip(v[::2], v[1::2]): assert k[:2] == "--", k; A[k[2:]] = x
OUT = A["out"].rstrip("/"); SNAP = A["snap"].rstrip("/"); W = int(A["w"]); H = W * 9 // 16; FINAL = A["plan"] == "final"; REF = A["ref"].rstrip("/"); F0, F1 = (int(x) for x in A["range"].split(":")); SPAN = int(A["span"])
assert OUT.startswith("/root/work/christmas/film/") and os.path.exists(SNAP + "/film/film.py"), "out or snapshot"
if FINAL and (not A["yes"].strip() or not REF): sys.exit("NOT STARTED: the final needs --yes \"<the owner's words, passed on by the lead>\" and --ref <preview pictures>")
os.makedirs(OUT + "/log", exist_ok=True); os.makedirs(OUT + "/bad", exist_ok=True); lock = open(OUT + "/lock", "w"); fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
os.path.exists(OUT + "/STOP") and os.remove(OUT + "/STOP")
def say(*a):
    l = time.strftime("%H:%M:%S ") + " ".join(str(x) for x in a); print(l, flush=True); open(OUT + "/run.log", "a").write(l + "\n")
say("START", json.dumps(A))
pic = lambda f, d=OUT: f"{d}/film_{f:04d}.png"
hard = lambda a, b: a < 1080 and b > 840 or b > 3240
MORE = [tuple(int(x) for x in m.split(":")) for m in A["more"].split(",") if m]; assert all(len(m) == 3 and m[0] < m[1] and m[0] % 2 == m[1] % 2 == 0 for m in MORE), "--more first:end:samples, both numbers even"
def samples(a): return next((str(n) for x, y, n in MORE if x <= a < y), A["samples"])
def cut():
    P = []; a = F0
    while a < F1:
        n = 60 if hard(a, a + 2) else SPAN; b = min(a + 2 * n, F1)
        for e in sorted({840, 1080, 3240} | {x for m in MORE for x in m[:2]}):
            if a < e < b: b = e
        P.append((a, b)); assert samples(a) == samples(b - 1); a = b
    e = [p for p in P if not hard(*p)]; h = [p for p in P if hard(*p)]
    for i, p in enumerate(h): e.insert(round((i + .5) * (len(e) + 1) / max(1, len(h))), p)
    return e
PIECES = [dict(a=a, b=b, r=r, F=[f for f in range(a, b) if f % 2 == r], tries=0, hard=hard(a, b)) for r in ((0, 1) if FINAL else (0,)) for a, b in cut()]
if A["dry"]: [print(p["a"], p["b"], "odd" if p["r"] else "even", len(p["F"]), "pictures", samples(p["a"]), "samples", "heavy" * p["hard"]) for p in PIECES]; F_ = sorted(f for p in PIECES for f in p["F"]); print(len(PIECES), "pieces", len(F_), "pictures, each once:", len(set(F_)) == len(F_)); sys.exit(0)
TOTAL = sum(len(p["F"]) for p in PIECES); ok = set(); seen = {}; look = []
try: ok = set(json.load(open(OUT + "/checked.json")))
except (OSError, ValueError): pass
small = {}; LOOSE = float(os.environ.get("LOOSE", "1"))          # rebuilt scenes that differ a little from the preview: wider limits, black and pink stay as they are
def grid(im): g = np.asarray(im.convert("RGB").resize((320, 180), Image.BOX), np.float32); return g.reshape(9, 20, 16, 20, 3).mean((1, 3, 4)), g
def ref(f):
    if f not in small:
        p = pic(f, REF); small[f] = grid(Image.open(p))[0] if os.path.exists(p) else None
    return small[f]
def check(f):
    """'' = good, otherwise what is wrong"""
    try: im = Image.open(pic(f)); im.load()
    except Exception as e: return f"unreadable {type(e).__name__}"
    if im.size != (W, H): return f"size {im.size}"
    g, px = grid(im); m = float(g.mean()); dark = float((px.max(2) < 1.5).mean())
    if m < 10 or dark > .45: return f"BLACK mean {m:.1f}, black part {dark:.2f}"
    pink = float(((px[..., 0] > 150) & (px[..., 2] > 150) & (px[..., 1] < .35 * np.minimum(px[..., 0], px[..., 2]))).mean())
    if pink > .002: return f"PINK part {pink:.4f}, a picture file is missing"
    if REF:
        r = [x for x in ([ref(f)] if f % 2 == 0 else [ref(f - 1), ref(f + 1)]) if x is not None]
        if r:
            q = sum(r) / len(r); move = np.abs(r[0] - r[-1]); n = [x for x in (ref(f - 2 - f % 2), ref(f + 2 + f % 2)) if x is not None]; move = np.maximum(move, max((np.abs(x - q) for x in n), key=lambda x: x.max(), default=move * 0)); d = g - q; over = np.abs(d) - LOOSE * (7 + .06 * q + 1.2 * move)
            if (dark > .10 and over.max() > 0) and (q[over > 0] - g[over > 0]).max() > .6 * q[over > 0].max(): return f"BLACK field, black part {dark:.2f}"
            if abs(d.mean()) > LOOSE * (.8 + .03 * q.mean() + .6 * abs(float(r[0].mean() - r[-1].mean()))): return f"brightness {m:.1f} instead of {q.mean():.1f}"
            if over.max() > 0: j = np.unravel_index(over.argmax(), over.shape); return f"field column {j[1]} row {j[0]}: {g[j]:.1f} instead of {q[j]:.1f}"
    return ""
def judge(f):
    if f in ok or not os.path.exists(pic(f)): return True
    w = check(f)
    if not w: ok.add(f); return True
    k = re.sub(r"[-\d.]+", "", w)
    if k == seen.get(f) and not w.startswith(("BLACK", "PINK", "unread", "size")): look.append((f, w)); ok.add(f); say("KEPT, the same twice, please look:", f, w); open(OUT + "/look.txt", "a").write(f"{f} {f / 60:.2f} s: {w}\n"); return True
    seen[f] = k; os.replace(pic(f), f"{OUT}/bad/film_{f:04d}.{int(time.time())}.png"); say("THROWN AWAY", f, w); return False
def avail():
    a = next(int(l.split()[1]) for l in open("/proc/meminfo") if l.startswith("MemAvailable")) / 1048576
    try: g = "/sys/fs/cgroup/memory."; s = dict(l.split() for l in open(g + "stat")); c = int(s["file"]) - int(s["file_dirty"]) - int(s["shmem"]); return min(a, (int(open(g + "max").read()) - int(open(g + "current").read()) + max(0, c) / 2) / 2**30)
    except (OSError, ValueError, KeyError): return a
def places():
    try: return int(A["places"])
    except ValueError: return int(open(A["places"]).read())
FULL = re.compile(r"out of (gpu |device |cuda )?memory|OUT_OF_MEMORY|(cuda|optix) error|launch failed|illegal address|failed to (allocate|build)|NOTHING DRAWN|script failed", re.I)
def start(p):
    p["tries"] += 1; p["odd"] = 0; p["log"] = f"{OUT}/log/{p['a']}_{p['b']}_{'odd' if p['r'] else 'even'}.{p['tries']}.txt"; i = p["a"] + (p["a"] % 2 != p["r"])
    p["had"] = sum(os.path.exists(pic(f)) for f in p["F"])
    p["P"] = subprocess.Popen(["gpu", "blender", "-b", "--factory-startup", "-t", "12", "--python-exit-code", "3", "-P", SNAP + "/film/film.py", "--", "--frames", f"{i}:{p['b']}:2", "--out", OUT, "--root", SNAP + "/", "--w", str(W), "--samples", samples(p["a"]), "--noise", A["noise"], "--blur", "1", "--fmt", A["fmt"], "--order", "film" if FINAL else "coarse"], stdout=open(p["log"], "a"), stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, env={**os.environ, "WHO": "christmas"}); p["t"] = time.time(); say("start", p["a"], p["b"], "odd" if p["r"] else "even", "number", p["P"].pid, "try", p["tries"], samples(p["a"]), "samples")
def halt(p):
    P = p["P"]
    if P.poll() is None:
        P.terminate()
        try: P.wait(20)
        except subprocess.TimeoutExpired: P.kill(); P.wait()
def card(p):
    try: return next(x[21:] for x in open(f"/proc/{p['P'].pid}/environ").read().split("\0") if x.startswith("CUDA_VISIBLE_DEVICES="))
    except (OSError, StopIteration): return None
def text(p): return open(p["log"], errors="replace").read()
line = [p for p in PIECES]; run = []; failed = []; last = 0; T0 = time.time(); n0 = sum(os.path.exists(pic(f)) for p in PIECES for f in p["F"]); quit_ = [0]; signal.signal(signal.SIGTERM, lambda *_: quit_.__setitem__(0, 1))
with ThreadPoolExecutor(6) as ex:
    while line or run:
        if os.path.exists(OUT + "/STOP") or quit_[0]: say("STOP: ending my", len(run), "programs"); [halt(p) for p in run]; break
        while line and all(os.path.exists(pic(f)) and f in ok for f in line[0]["F"]): line.pop(0)
        for p in list(run):
            tx = text(p); m = FULL.search(tx); end = p["P"].poll() is not None; new = [f for f in p["F"] if f not in ok and os.path.exists(pic(f))]
            why = f"message '{m.group(0)}'" if m else "stands still" if not end and "Blender 5" in tx and time.time() - max(os.path.getmtime(p["log"]), p["t"]) > 720 else ""
            if m:          # after a full card the same program goes on with black pictures: everything it drew after the message is worthless
                halt(p); after = {int(x) for x in re.findall(r"^DREW (\d+)", text(p)[m.start():], re.M)}; [os.remove(pic(f)) for f in after if f not in ok and os.path.exists(pic(f))]; new = [f for f in new if f not in after and os.path.exists(pic(f))]
            res = list(ex.map(judge, new)); bad = [f for f, x in zip(new, res) if not x]; p["odd"] = p.get("odd", 0) + len(bad); worst = any(seen.get(f, "").startswith(("BLACK", "PINK", "unread", "size")) for f in bad)          # a single field that differs: the program goes on, a fresh one draws that picture at the end of the piece
            if (worst or p["odd"] >= 3) and not why: why = f"bad pictures {bad}"
            if why and p["P"].poll() is None: halt(p)
            if end or why:
                run.remove(p); have = sum(os.path.exists(pic(f)) for f in p["F"]); miss = len(p["F"]) - have
                if p["P"].returncode and not why: why = f"ended with {p['P'].returncode}"
                if miss:
                    p["dry"] = 0 if have > p["had"] else p.get("dry", 0) + 1; say("BACK INTO THE LINE", p["a"], p["b"], "missing", miss, why)
                    if p["dry"] >= 4: failed.append(p); say("GIVEN UP after 4 starts without a new picture:", p["a"], p["b"], "see", p["log"])
                    else: line.insert(0, p)
                else: say("done", p["a"], p["b"], "odd" if p["r"] else "even", f"{(time.time() - p['t']) / 60:.1f} min")
        hot = [p for p in run if p["hard"]]; c = [card(p) for p in hot]
        if len(hot) == 2 and c[0] and c[0] == c[1] and "Blender 5" not in text(hot[1])[:4000] + ("Blender 5" if time.time() - hot[1]["t"] > 90 else ""): say("two heavy pieces on card", c[0], "- the second goes back"); halt(hot[1]); run.remove(hot[1]); line.insert(min(3, len(line)), hot[1])
        if line and len(run) < places() and time.time() - last > float(A["gap"]) and avail() > float(A["free"]):
            p = next((p for p in line if not p["hard"] or len(hot) < 2), None)
            if p: line.remove(p); start(p); run.append(p); last = time.time()
        have = sum(os.path.exists(pic(f)) for p in PIECES for f in p["F"]); n = have - n0; el = time.time() - T0
        json.dump(sorted(ok), open(OUT + "/checked.tmp", "w")); os.replace(OUT + "/checked.tmp", OUT + "/checked.json")
        open(OUT + "/state.tmp", "w").write(f"{time.strftime('%H:%M:%S')} pictures {have} of {TOTAL}, checked {len(ok)}, thrown away {len(os.listdir(OUT + '/bad'))}, programs {len(run)}, waiting pieces {len(line)}, free memory {avail():.0f} GB, " + (f"{n / el * 60:.1f} pictures a minute, about {(TOTAL - have) / max(n / el, 1e-6) / 60:.0f} min left" if n > 20 else "") + "\n"); os.replace(OUT + "/state.tmp", OUT + "/state.txt"); time.sleep(2)
have = sum(os.path.exists(pic(f)) for p in PIECES for f in p["F"]); say("END", have, "of", TOTAL, "pictures; checked", len(ok), "| kept but different from the preview:", len(look), "| pieces given up:", [(p["a"], p["b"]) for p in failed]); sys.exit(0 if have == TOTAL else 1)
