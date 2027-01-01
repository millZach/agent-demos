"""final30.py NAME "RANGES" "LOOKS" up|down [PER_PROGRAM] [SIZE]      draws every missing picture of the film, one program after the other, on two machines at once.
collie works from the front (up), the second machine from the back (down).  the second machine sends its finished pictures to collie:raw/in/NAME, collie moves them into raw/NAME, so collie's folder always holds the whole film.
SHIP=0: the pictures stay where they were drawn (the way between the two machines is slow); only lists go back and forth, and every machine filters, develops and encodes its own share.  FILT=1: after every program the new pictures go through gf30.py (raw/NAME -> raw/NAMEf).
Each side writes down what it is drawing (CLAIM_<side>), the other one leaves that out.  Stop: raw/NAME/STOP.  Every new picture is read once: broken, black or empty ones are put aside in raw/NAME/bad and drawn again.  Log: raw/NAME.txt"""
import os, sys, time, json, subprocess, shutil, re
import numpy as np
R = "/root/collie/"; NAME, RG, LK, WAY = sys.argv[1:5]; PER = int(sys.argv[5]) if len(sys.argv) > 5 else 100; SIZE = sys.argv[6] if len(sys.argv) > 6 else "2560x1440"; ME = "final" if os.path.exists("/root/5090.lock") else "collie"; OTHER = {"final": "collie", "collie": "final"}[ME]
OUT, IN = R + "raw/" + NAME, R + "raw/in/" + NAME; os.makedirs(OUT + "/bad", exist_ok=True); os.makedirs(IN, exist_ok=True); K = os.environ.get("SSH_READ", "ssh"); KW = os.environ.get("SSH_WRITE", "ssh")
SHIP, FILT, REM = os.environ.get("SHIP", "1") != "0", os.environ.get("FILT", "0") == "1", set()
def say(*x):
    s = time.strftime("%H:%M:%S ") + ME + ": " + " ".join(map(str, x)); print(s, flush=True); open(R + "raw/" + NAME + ".txt", "a").write(s + "\n")
def nums(q):
    o = []
    for x in q.split(","): a, _, b = x.partition("-"); o += list(range(int(a), int(b or a) + 1))
    return o
def short(L):
    o, i = [], 0
    while i < len(L):
        j = i
        while j + 1 < len(L) and L[j + 1] == L[j] + 1: j += 1
        o.append("%d-%d" % (L[i], L[j]) if j > i else str(L[i])); i = j + 1
    return ",".join(o)
def exr(d): return {int(f[:4]) for f in os.listdir(d) if re.fullmatch(r"\d{4}\.exr", f) and os.path.getsize(d + "/" + f) > 20000}
def take():
    """collie: pictures that arrived from the other machine go into the film's folder"""
    if ME != "collie": return
    for f in os.listdir(IN):
        if re.fullmatch(r"\d{4}\.exr", f) and not os.path.exists(OUT + "/" + f): os.replace(IN + "/" + f, OUT + "/" + f)
def rs(*x): return subprocess.run(["nice", "-n", "10", "rsync", "--timeout=60", *x], capture_output=True, text=True)
def remote():
    """which pictures does the other machine have already?  A connection that fails never looks like an empty folder: then the last answer stays"""
    global REM
    if ME == "final":
        o, ok = set(), True
        for d in ((NAME, "in/" + NAME) if SHIP else (NAME,)): q = rs("--list-only", "-e", K, "collie:raw/%s/" % d); ok &= q.returncode == 0; o |= {int(m) for m in re.findall(r" (\d{4})\.exr$", q.stdout, re.M)}
        REM = o if ok else REM | o
    elif not SHIP:
        try: REM = set(json.load(open(IN + "/HAVE_final")))
        except Exception: pass
    return set(REM)
def send():
    if ME != "final": return
    if SHIP:
        L = sorted(exr(OUT) - remote())          # what collie has moved into the film's folder already is not sent a second time
        if L: rs("-t", "--ignore-existing", "-e", KW, *[OUT + "/%04d.exr" % n for n in L], "collie:" + NAME + "/")
    else: f = OUT + "/HAVE_final"; json.dump(sorted(exr(OUT)), open(f + ".new", "w")); os.replace(f + ".new", f); rs("-t", "-e", KW, f, "collie:" + NAME + "/")
def filt():
    if FILT: subprocess.run([R + "cache/venv/bin/python", "-u", "gf30.py", NAME, NAME + "f", RG], cwd=R + "work", stdout=open(R + "cache/gf30_%s.log" % NAME, "a"), stderr=subprocess.STDOUT)
def claim(L):
    f = OUT + "/CLAIM_" + ME; json.dump([time.time(), L], open(f + ".new", "w")); os.replace(f + ".new", f)
    if ME == "final": rs("-t", "-e", KW, f, "collie:" + NAME + "/")
def claimed():
    o = set()
    if ME == "final":
        for w in ("collie", "g4"): rs("-t", "-e", K, "collie:raw/%s/CLAIM_%s" % (NAME, w), OUT + "/")
    for f in ((OUT if ME == "final" else IN) + "/CLAIM_" + OTHER, OUT + "/CLAIM_g4"):          # g4: a third machine, its list and its pictures lie in collie's folder
        try: t, L = json.load(open(f)); o |= set(L) if time.time() - t < 45 * 60 else set()
        except Exception: pass
    return o
import OpenEXR
def look(n):
    """brightness of a picture, None if it cannot be read or holds broken numbers"""
    try:
        with OpenEXR.File(OUT + "/%04d.exr" % n) as e: c = {q: v for t in reversed(e.parts) for q, v in t.channels.items()}; k = next((q for q in ("rgb", "RGB", "RGBA") if q in c), None); x = c[k].pixels[::16, ::16, :3] if k else np.stack([c[q].pixels[::16, ::16] for q in "RGB"], -1)
        return float(np.mean(np.minimum(x, 8.))) if np.isfinite(x).all() else None
    except Exception: return None
WANT = nums(RG); SEEN, OUTED = {}, {}; dry = 0; say("starts,", len(WANT), "pictures,", RG, LK, WAY, PER, "each")
while True:
    take(); have = exr(OUT)
    for n in sorted(have - set(SEEN)):
        b = look(n); SEEN[n] = b; near = [SEEN[m] for m in range(n - 8, n + 9) if m != n and SEEN.get(m)]
        if b and n in OUTED and abs(b / OUTED[n] - 1) < .05: continue          # came out just as dark or bright a second time: it belongs to the film (a log or a leaf right in front of the eyes), keep it
        if b is None or b < 1e-4 or (len(near) > 3 and not .4 < b / np.median(near) < 2.5):
            say("BAD picture", n, b, "neighbours", round(float(np.median(near)), 4) if near else "-"); os.replace(OUT + "/%04d.exr" % n, OUT + "/bad/%04d_%d.exr" % (n, int(time.time()))); SEEN.pop(n); OUTED[n] = b or 1e-9
    have = exr(OUT); send()
    if os.path.exists(OUT + "/STOP"): say("stopped by hand"); break
    cl = claimed(); got = have | remote(); left = [n for n in WANT if n not in got]; todo = [n for n in left if n not in cl]
    if not left: filt(); say("everything drawn"); claim([]); open(R + "cache/" + NAME + ".all", "w").write("ok"); break
    if not todo: claim([]); time.sleep(20); continue
    pick = todo[:PER] if WAY == "up" else todo[-PER:]; claim(pick); t = time.time(); env = dict(os.environ, NMAX=str(PER), NEED="1", WT=os.environ.get("WT", "1")); env.pop("BLOCK", None)
    p = subprocess.Popen(["bash", os.environ.get("D30", "d30.sh"), NAME, short(pick), SIZE, LK, "1", "1000000"], cwd=R + "work", stdout=open(R + "cache/%s_turn.log" % NAME, "w"), stderr=subprocess.STDOUT, env=env); tick = 0
    while p.poll() is None:
        time.sleep(5); tick += 1
        if tick % 12 == 0: send(); take()
    new = len(exr(OUT) - have); say("%d of %d new in %.0f s (%.1f s each), %d in the folder" % (new, len(pick), time.time() - t, (time.time() - t) / max(new, 1), len(exr(OUT)))); dry = 0 if new else dry + 1; filt()
    if dry >= 3: say("three programs without a new picture, giving up"); break
send(); filt()
