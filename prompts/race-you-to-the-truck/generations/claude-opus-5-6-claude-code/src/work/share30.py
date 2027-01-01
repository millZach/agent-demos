"""share30.py met|dev|enc|all [RANGES]      the last steps on one machine, so that only numbers and finished video pieces travel between the two machines.
met: meters every filtered picture this machine has (raw/film6f) -> cache/met_<machine>.json and hands the list to the other machine
dev: develops this machine's share with the exposure curve of the whole film (both lists together) -> raw/film6e; a picture that both machines have belongs to collie
enc: every unbroken run of pictures becomes pieces of video without sound, at most 4 seconds each, cache/seg/<height>_AAAA-BBBB.mp4 (1440 lines and 1080 lines), settings equal everywhere, so that the pieces can be put together without encoding again
all: the three steps one after the other; before developing it waits until both lists together hold every wanted picture (the whole film if no RANGES are given), then it also runs chk30.py
RANGES: only these pictures, e.g. "630-764,1180-1327" """
import os, sys, re, json, subprocess, time
R = "/root/collie/"; ME = "final" if os.path.exists("/root/5090.lock") else "collie"; W = sys.argv[1]; NAME = os.environ.get("NAME30", "film6"); K = os.environ.get("SSH_READ", "ssh"); KW = os.environ.get("SSH_WRITE", "ssh"); C = R + "cache/"; IN = R + "raw/in/" + NAME + "/"; PY = R + "cache/venv/bin/python"
FILM = dict(OPENCV_LOG_LEVEL="ERROR", MID=".126", CON="1.23", SATU="1.2", WP="20", BL=".03", WB=".92,1,1", SHP=".55", GRAIN=".8", SM="40", ADAPT=".8", REF="5.7", SKIP="1034-1090,1440-1475")
def nums(q):
    o = []
    for x in q.split(","): a, _, b = x.partition("-"); o += list(range(int(a), int(b or a) + 1))
    return o
def have(d, e): return sorted(int(f[:4]) for f in os.listdir(R + "raw/" + d) if re.fullmatch(r"\d{4}\." + e, f)) if os.path.isdir(R + "raw/" + d) else []
def rs(*x):
    for k in range(5):
        q = subprocess.run(["rsync", "-t", "--timeout=40", *x], capture_output=True, text=True)
        if q.returncode == 0: return True
    print("rsync failed:", q.stderr[-200:]); return False
WANT = set(nums(sys.argv[2])) if len(sys.argv) > 2 else None; keep = lambda L: [n for n in L if WANT is None or n in WANT]; met = {m: C + "met_%s.json" % m for m in ("collie", "final")}
def swap():
    """the other machine's list comes here, mine goes there"""
    if ME == "final": return [rs("-e", KW, met["final"], "collie:" + NAME + "/"), rs("-e", K, "collie:cache/met_collie.json", C)]
    if os.path.exists(IN + "met_final.json"): os.replace(IN + "met_final.json", met["final"])
swap() if W == "dev" and ME == "collie" else None
if W == "all":
    need = WANT or set(range(2700)); me = [PY, "-u", "share30.py"]; rg = sys.argv[2:3]; os.makedirs(C + "seg", exist_ok=True)
    for f in os.listdir(C + "seg"): os.remove(C + "seg/" + f)          # pieces of an earlier run
    for k in range(2000):          # new pictures may still come; the lists are made again until nothing is missing
        subprocess.run([*me, "met", *rg], cwd=R + "work"); swap(); got = set()
        for m in met.values():
            if os.path.exists(m): got |= set(map(int, json.load(open(m))))
        miss = sorted(need - got); print(time.strftime("%H:%M:%S"), "missing in both lists:", len(miss), miss[:8], flush=True)
        if not miss: break
        time.sleep(60)
    for w in ("dev", "enc"): assert subprocess.run([*me, w, *rg], cwd=R + "work").returncode == 0, w
    L = json.load(open(C + "share_%s.json" % ME)); runs = []
    for n in L:
        if runs and n == runs[-1][1] + 1: runs[-1][1] = n
        else: runs.append([n, n])
    for a, b in runs:
        if b - a > 20: subprocess.run([PY, "chk30.py", NAME + "e", str(a), str(b)], cwd=R + "work", env=dict(os.environ, N="12" if ME == "collie" else "6"))
    if ME == "final" and not rg:          # the finished pieces go to collie, the film is put together there
        P = [f for f in sorted(os.listdir(C + "seg")) if f.endswith(".mp4")]
        for k in range(200):          # the way there is slow and breaks off now and then
            P = [f for f in P if not rs("-e", KW, C + "seg/" + f, "collie:" + NAME + "/")]
            if not P: break
            print("still to send", len(P), flush=True)
        open(C + "seg/seg_final.ok", "w").write("ok"); print("pieces sent:", rs("-e", KW, C + "seg/seg_final.ok", "collie:" + NAME + "/"))
    print("ready", flush=True)
if W == "met":
    L = keep(have(NAME + "f", "exr")); q = subprocess.run([PY, "dev.py", NAME + "f", NAME + "e", *["%04d.exr" % n for n in L]], cwd=R + "work", env=dict(os.environ, **FILM, N="10" if ME == "collie" else "6", MET_OUT=met[ME]), capture_output=True, text=True); print(q.stdout[-200:].strip(), q.stderr[-400:])
if W == "dev":
    M = [met[m] for m in met if os.path.exists(met[m])]; A = {m: set(map(int, json.load(open(met[m])))) for m in met if os.path.exists(met[m])}; L = keep(have(NAME + "f", "exr")); L = [n for n in L if ME == "collie" or n not in A.get("collie", ())]; print(ME, "develops", len(L), "pictures; lists:", {m: len(v) for m, v in A.items()})
    old = set(have(NAME + "e", "jpg")); q = subprocess.run([PY, "dev.py", NAME + "f", NAME + "e", *["%04d.exr" % n for n in L]], cwd=R + "work", env=dict(os.environ, **FILM, N="20" if ME == "collie" else "8", MET_IN=",".join(M)), capture_output=True, text=True); print(q.stdout[-160:], q.stderr[-400:]); json.dump(L, open(C + "share_%s.json" % ME, "w"))
if W == "enc":
    L = keep(json.load(open(C + "share_%s.json" % ME))); miss = [n for n in L if not os.path.exists(R + "raw/%se/%04d.jpg" % (NAME, n))]; assert not miss, miss[:9]; os.makedirs(C + "seg", exist_ok=True); runs = []
    for n in L:          # a new piece after every gap and every 240 pictures (4 seconds), always at a full picture of the film's own rhythm
        if runs and n == runs[-1][1] + 1 and n % 240: runs[-1][1] = n
        else: runs.append([n, n])
    V = "scale=%sin_range=pc:in_color_matrix=bt601:out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int+full_chroma_inp+bicubic,format=yuv420p"; CO = "-colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv".split(); P = []
    def piece(t):
        (a, b), (h, sc, q) = t; o = C + "seg/%d_%04d-%04d.mp4" % (h, a, b); p = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "60", "-start_number", str(a), "-i", R + "raw/%se/%%04d.jpg" % NAME, "-frames:v", str(b - a + 1), "-vf", V % sc, *CO, "-an", "-c:v", "libx264", "-preset", "slow", "-profile:v", "high", "-threads", "6" if ME == "collie" else "4", *q, "-g", "120", "-x264-params", "open-gop=0", "-video_track_timescale", "15360", o], capture_output=True, text=True); return "%s code %d %.1f MB %s" % (o.split("/")[-1], p.returncode, os.path.getsize(o) / 1e6, p.stderr[-200:])
    from concurrent.futures import ThreadPoolExecutor as TP
    for x in TP(4 if ME == "collie" else 2).map(piece, [(r_, k) for r_ in runs for k in ((1440, "", ["-crf", "23"]), (1080, "1920:1080:", ["-crf", "20", "-maxrate", "25M", "-bufsize", "50M"]))]): print(x, flush=True)
    json.dump(runs, open(C + "seg/runs_%s.json" % ME, "w")); print("runs", runs)
