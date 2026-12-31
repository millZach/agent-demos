"""farm.py: the second machine (a big card for a few hours) helps to draw the film. Started by start.sh, plain python3, no libraries.

What it does: fetches code, caches and our Blender from render-box; draws three pictures we have already and compares them; then several workers take blocks of missing pictures (g4/claims.py on
render-box keeps the list, so nothing is drawn twice), and every 20 seconds what is finished goes back. render-box away? Everything waits and tries again. The machine may vanish at any moment: at most the
pictures of the last 20 seconds are lost. Can be started again at any time, here or on a new machine.
From outside (files on render-box): g4/STOP ends the drawing after the blocks that run, g4/GO goes on although the comparison said "different", g4/WORKERS (a number) fixes how many jobs run side by side.
"""
import collections
import json
import os
import random
import re
import shlex
import shutil
import signal
import subprocess
import sys
import threading
import time

W = "/root/worlds"
G = W + "/g4"
L = G + "/local"
HOST = "render-box"
SSH = os.environ.get("G4_SSH", "ssh -o BatchMode=yes -o ConnectTimeout=15 -o ServerAliveInterval=10 -o ServerAliveCountMax=3")
TEST = json.loads(os.environ.get("G4_TEST", "{}"))                       # only for the trial on render-box
CARD = 45.0                                                              # GB of card memory we may use, others may work here too
CPUS = sorted(os.sched_getaffinity(0))
CPUS = CPUS[:max(4, len(CPUS) // 2)]                                     # and half of the processors
THREADS = 4
BEAT = TEST.get("beat", 20)
os.makedirs(L + "/logs", exist_ok=True)
os.chdir(W)

said = {}
lines, lock, sync_lock = collections.deque(), threading.Lock(), threading.Lock()
jobs, sent, bad, checked, lost = {}, set(), {}, {}, set()               # jobs: worker -> what it draws
rate = collections.deque()                                               # (when, world, kind, size) of every picture that has arrived
want = [TEST.get("workers", 4)]
away = [0.0]
base = [0.0]                                                             # GB on the card before we began
halt = threading.Event()


def say(s):
    """into our own log and to render-box; the same sentence at most every ten minutes"""
    if said.get(s, 0) > time.time() - 600:
        return
    said[s] = time.time()
    s = f"{time.strftime('%m-%d %H:%M:%S', time.gmtime())} G4 {s}"
    print(s, flush=True)
    with lock:
        lines.append(s)


def far(cmd, data=None, wait=True, limit=240):
    """one command on render-box; waits until it answers"""
    while True:
        try:
            p = subprocess.run([*shlex.split(SSH), HOST, f"cd {W} && {cmd}"], input=data, capture_output=True, text=True, timeout=limit)
            if p.returncode != 255:
                if away[0] and time.time() - away[0] > 40:
                    say(f"render-box answers again after {time.time() - away[0]:.0f} s")
                away[0] = 0.0
                return p
        except subprocess.TimeoutExpired:
            pass
        if not away[0]:
            away[0] = time.time()
            print(time.strftime("%H:%M:%S"), "render-box does not answer, waiting", flush=True)
        if not wait:
            return None
        time.sleep(TEST.get("again", 15))


def rsync(*a, data=None, wait=True, soft=False):
    """soft: files that vanished or cannot be read are no reason to stop"""
    while True:
        try:
            p = subprocess.run(["rsync", "-e", SSH, "--timeout=60", *a], input=data, capture_output=True, text=True, timeout=5400)
            if p.returncode == 0 or p.returncode in (23, 24) and soft:
                if p.returncode:
                    say("rsync: " + p.stderr.strip()[:300])
                return True
            print("rsync", p.returncode, p.stderr[-300:], flush=True)
            if p.returncode in (1, 2, 3, 4, 23):                         # not the line: another try after a pause, but tell
                say(f"rsync {p.returncode}: {p.stderr.strip()[-300:]}")
        except subprocess.TimeoutExpired:
            pass
        if not wait:
            return False
        time.sleep(TEST.get("again", 15))


def answer(p):
    try:
        return json.loads(p.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        say(f"no answer I can read: {p.stdout[-200:]} {p.stderr.strip()[-200:]}")
        return None


# ---------------------------------------------------------------- fetching
last_full = [0.0]


def fetch_code():
    far("python3 g4/stage.py only=code")
    no = ["--exclude=common/card.py"] if TEST else []                     # in the trial the turns at the card are kept
    rsync("-a", "--delete", "--exclude=__pycache__", *no, f"{HOST}:{G}/pay/code/src/", W + "/src/")
    os.makedirs(W + "/cache/wallc/light", exist_ok=True)
    rsync("-a", "--exclude=__pycache__", *no, f"{HOST}:{G}/pay/code/cache/wallc/light/", W + "/cache/wallc/light/")
    if TEST:
        for d in ("/src", "/cache/wallc/light/quick", "/cache/wallc/light/quick_final"):
            if os.path.isdir(f"{W}{d}/common"):
                shutil.copy(G + "/card_real.py", f"{W}{d}/common/card.py")


def fetch_files(names):
    T = [threading.Thread(target=rsync, args=("-a", f"--files-from=:{G}/pay/{f}", f"{HOST}:{W}/", W + "/"), kwargs=dict(soft=True)) for f in names]
    for t in T:
        t.start()
    for t in T:
        t.join()


def used(d):
    p = subprocess.run(["du", "-sm", d], capture_output=True, text=True)
    return int((p.stdout.split() or [0])[0]) / 1000


def fetch_all():
    """everything a second time: takes only what is new"""
    t = time.time()
    j = answer(far("python3 g4/stage.py"))
    first = j and last_full[0] == 0
    if first:
        say(f"fetching: Blender 1.2 GB, code {j['code_MB']} MB, caches {j['cache_GB']} GB in {j['cache_files']} files")
    fetch_files([f"files_{k}" for k in range(8)])
    if first:
        n = used(W + "/cache")
        say(f"everything fetched: {n:.1f} GB of caches, {time.time() - t:.0f} s")
    last_full[0] = time.time()


def clips(env, needs):
    """the moving pictures on the screens inside the places"""
    d = env.get("WORLDS_CLIPS")
    if d:
        os.makedirs(d, exist_ok=True)
        rsync("-a", "--include=*.exr", *[f"--include=/{w}/" for w in needs], "--exclude=*", f"{HOST}:{d}/", d + "/", soft=True)


# ---------------------------------------------------------------- this machine
def env_of(s):
    """exactly the variables render-box has (run.py compares them), nothing of this machine"""
    E = {k: os.environ[k] for k in ("PATH", "HOME", "LANG", "TMPDIR", "NVIDIA_VISIBLE_DEVICES") if k in os.environ}
    E["LD_LIBRARY_PATH"] = ":".join(x for x in (L + "/nvidia", "/usr/lib64-nvidia", os.environ.get("LD_LIBRARY_PATH", "")) if x and (":" in x or os.path.isdir(x)))
    if not E["LD_LIBRARY_PATH"]:
        del E["LD_LIBRARY_PATH"]
    E.update(PYTHONPATH=W + "/src:", OMP_NUM_THREADS=str(THREADS), OPENBLAS_NUM_THREADS=str(THREADS), PYTHONUNBUFFERED="1", W_FIRST="", G4_HERE="1")
    E.update(s.get("env", {}))
    return E


def blender(script, args, env, log):
    """the same call as our gate W makes on render-box; ends when farm.py ends"""
    cmd = ["setpriv", "--pdeathsig", "KILL", "taskset", "-c", ",".join(map(str, CPUS)), "nice", "-n", "5", W + "/blender/blender", "-b", "--factory-startup", "-noaudio", "-t", str(THREADS),
           "--python-use-system-env", "--python-exit-code", "7", "--python", script, "--", *args]
    if TEST.get("fake"):                                                  # trial of the list alone, without Blender
        cmd = cmd[:cmd.index(W + "/blender/blender")] + ["python3", G + "/fake.py", str(TEST["fake"]), *args]
    f = open(log, "w")
    return subprocess.Popen(cmd, cwd=W, env=env, stdout=f, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)


def tail(log, n=12):
    return "\n".join(open(log, errors="replace").read().splitlines()[-n:])


def machine():
    """does our Blender start here, and does it see the card through OptiX?"""
    s = subprocess.run("nvidia-smi --query-gpu=name,driver_version,memory.total,memory.used --format=csv,noheader; nproc; free -g | sed -n 2p; df -h /root | tail -1", shell=True, capture_output=True, text=True).stdout
    try:
        base[0] = float(subprocess.run("nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits", shell=True, capture_output=True, text=True).stdout.split()[0]) / 1024
    except (ValueError, IndexError):
        pass
    say("machine: " + " | ".join(s.split("\n")).strip(" |"))
    miss = [l.split()[0] for l in subprocess.run(["ldd", W + "/blender/blender"], capture_output=True, text=True).stdout.splitlines() if "not found" in l]
    if miss or not shutil.which("setpriv"):
        say(f"libraries missing: {miss}, installing")
        subprocess.run("apt-get update -qq; DEBIAN_FRONTEND=noninteractive apt-get install -y -qq util-linux libx11-6 libxi6 libxxf86vm1 libxfixes3 libxrender1 libxkbcommon0 libsm6 libice6 libgl1 libegl1 libgomp1 libxrandr2 libxinerama1 libxcursor1",
                       shell=True, capture_output=True)
    open(L + "/card.py", "w").write("import bpy\np = bpy.context.preferences.addons['cycles'].preferences\np.compute_device_type = 'OPTIX'\np.get_devices()\nprint('OPTIX:', [d.name for d in p.devices if d.type == 'OPTIX'])\n")
    for go in (1, 2, 3):
        p = blender(L + "/card.py", [], env_of({}), L + "/logs/card.log")
        p.wait()
        t = open(L + "/logs/card.log", errors="replace").read()
        m = re.search(r"OPTIX: (\[.*\])", t)
        if m and m[1] != "[]":
            return say(f"Blender starts and sees {m[1]} through OptiX")
        say(f"no OptiX (try {go}): {t.strip()[-300:]}")
        if go == 1:
            driver_files()
        time.sleep(5)
    say("STOPPED: this machine cannot draw with OptiX")
    flush_and_leave(3)


def driver_files():
    """some rented machines come without the driver's OptiX part: take it out of the same driver's own package"""
    v = subprocess.run("nvidia-smi --query-gpu=driver_version --format=csv,noheader", shell=True, capture_output=True, text=True).stdout.split()
    if not v:
        return
    v = v[0]
    for u in (f"https://us.download.nvidia.com/tesla/{v}/NVIDIA-Linux-x86_64-{v}.run", f"https://us.download.nvidia.com/XFree86/Linux-x86_64/{v}/NVIDIA-Linux-x86_64-{v}.run"):
        if subprocess.run(["curl", "-fsSL", "-o", "/tmp/nv.run", u]).returncode == 0:
            subprocess.run("rm -rf /tmp/nv; sh /tmp/nv.run -x --target /tmp/nv >/dev/null 2>&1", shell=True)
            os.makedirs(L + "/nvidia", exist_ok=True)
            for f in (f"libnvoptix.so.{v}", f"libnvidia-rtcore.so.{v}", f"libnvidia-ptxjitcompiler.so.{v}", f"libnvidia-gpucomp.so.{v}", "nvoptix.bin"):
                if os.path.exists("/tmp/nv/" + f):
                    shutil.copy("/tmp/nv/" + f, L + "/nvidia/" + f)
            if os.path.exists(f"{L}/nvidia/libnvoptix.so.{v}"):
                os.symlink(f"libnvoptix.so.{v}", L + "/nvidia/libnvoptix.so.1") if not os.path.exists(L + "/nvidia/libnvoptix.so.1") else None
                os.makedirs("/usr/share/nvidia", exist_ok=True)
                shutil.copy(L + "/nvidia/nvoptix.bin", "/usr/share/nvidia/nvoptix.bin") if os.path.exists(L + "/nvidia/nvoptix.bin") else None
                return say(f"OptiX files of driver {v} fetched")
    say(f"found no driver package for {v}")


# ---------------------------------------------------------------- drawing
def args_of(s, pics, frm):
    return [s["world"], f"{pics[0] / 60:.4f}", f"{pics[-1] / 60:.4f}", *s["words"], *(["wide"] if s["kind"] == "w" else []), f"from={frm}", "at=" + ",".join(map(str, pics))]


def compare(refs):
    """draws pictures that render-box has drawn already. refs: [{stretch, n, round, code}]"""
    P = []
    for k, r in enumerate(refs):
        s, n = r["stretch"], r["n"]
        p = f"{s['world']}/{s['kind']}{n:05d}.exr"
        clips(s.get("env", {}), s.get("needs", {}))
        os.makedirs(f"{W}/raw/g4_ref/{s['world']}", exist_ok=True)
        rsync("-t", f"{HOST}:{W}/raw/{r['round']}/{p}", f"{W}/raw/g4_ref/{p}")
        if os.path.exists(f"{W}/raw/g4_check/{p}"):
            os.remove(f"{W}/raw/g4_check/{p}")
        log = f"{L}/logs/check_{s['name']}.log"
        P.append((r, p, log, blender(s["script"], args_of(s, [n], "g4_check"), env_of(s), log)))
    A = []
    for r, p, log, q in P:
        q.wait()
        if os.path.exists(f"{W}/raw/g4_check/{p}"):
            A += [f"{W}/raw/g4_check/{p}", f"{W}/raw/g4_ref/{p}"]
        else:
            say(f"comparison {p}: NOT DRAWN (code {q.returncode})\n{tail(log)}")
            checked[r["stretch"]["name"]] = None
    if A:
        o = f"{L}/compare_{threading.get_ident()}.json"
        q = blender(G + "/compare.py", [o, *A], env_of({}), o + ".log")
        q.wait()
        try:
            R = json.load(open(o))
        except (OSError, ValueError):
            say("comparison broke: " + tail(o + ".log"))
            R = []
        for x in R:
            p = x["a"].split("g4_check/")[1]
            r = next(r for r, q, *_ in P if q == p)
            checked[r["stretch"]["name"]] = x["same"]
            say(f"comparison {p}: {'SAME' if x['same'] else 'DIFFERENT'}, middle {x.get('middle')} of 255 steps, worst patch {x.get('patch')}, light {x.get('light')}{'' if x['same'] or not r.get('code') else '; code is newer than the picture: ' + ', '.join(r['code'])}")
        rsync("-tO", "--files-from=-", W + "/", f"{HOST}:{W}/", data="\n".join(a[len(W) + 1:] for a in A[::2]), soft=True)
    for r in refs:
        r["same"] = checked.get(r["stretch"]["name"])
    return all(r["same"] for r in refs)


def compare_three(refs):
    """three pictures must be the same before anything is drawn. One that differs although its code was changed since does not count: the next one is taken instead"""
    cheap = lambda r: r["stretch"]["name"] in ("pixel", "silicon", "cosmos")
    done, left = [], sorted(refs, key=lambda r: (not cheap(r), bool(r["code"]), r["stretch"]["cost"]))
    while left:
        need = TEST.get("refs", 3) - sum(bool(r["same"]) for r in done)
        if need <= 0:
            break
        now, left = left[:need], left[need:]
        if not all(cheap(r) for r in now):
            rest.join()                                                   # the other places need the big caches
        compare(now)
        done += now
        if any(r["same"] is False and not r["code"] for r in now):
            break
    why = [f"{r['stretch']['name']} differs, and its code has not been changed since" for r in done if r["same"] is False and not r["code"]]
    if not why and sum(bool(r["same"]) for r in done) < min(2, TEST.get("refs", 3)):
        why = [f"only {sum(bool(r['same']) for r in done)} of {len(done)} pictures are the same"]
    if not why:
        return say(f"comparison passed: {sum(bool(r['same']) for r in done)} of {len(done)} the same" + "".join(f"; {r['stretch']['name']} {'differs, its code is newer than the picture' if r['same'] is False else 'could not be drawn'}" for r in done if not r["same"]))
    say(f"STOPPED: {'; '.join(why)} (pictures on render-box: raw/g4_check, ours in raw/rough or raw/rough2). To go on all the same: touch /root/worlds/g4/GO on render-box")
    while far("test -e g4/GO").returncode != 0:
        push_lines()
        time.sleep(TEST.get("again", 60))
    say("going on, g4/GO is there")


def worker(k):
    me, last = f"{ID}-{k}", ""
    while not halt.is_set():
        if k >= want[0]:
            time.sleep(5)
            continue
        with lock:
            gpu = CARD - sum(j["s"].get("gpu", 6) for j in jobs.values())
        no = [n for n, t in bad.items() if t > time.time()]
        p = answer(far(f"python3 g4/claims.py take {TEST.get('round', 'all')} {me} {TEST.get('block', 40)} ram={ram_free() - 8:.0f} gpu={gpu:.1f} last={last} not={','.join(no)}"))
        if not p or "pics" not in p:
            idle[k] = (p or {}).get("wait", "nothing left" if p else "?")
            time.sleep(TEST.get("again", 45))
            continue
        idle.pop(k, None)
        s, r, pics = p["stretch"], p["round"], p["pics"]
        last = s["name"]
        with lock:
            jobs[me] = dict(s=s, r=r, pics=pics, t=time.time(), q=None)
        try:
            with sync_lock:
                if time.time() - last_full[0] > 900:
                    fetch_all()
                fetch_code()
                d = f"{W}/raw/{r}/{s['world']}"
                os.makedirs(d, exist_ok=True)
                rsync("-a", "--include=recipe_*.json", "--exclude=*", f"{HOST}:{d}/", d + "/", soft=True) if far(f"test -d {d}").returncode == 0 else None
                if not TEST.get("noclips"):
                    clips(s.get("env", {}), s.get("needs", {}))
            still = [f"{w}/f{n:05d}" for w, (a, b) in s.get("needs", {}).items() for n in pics if a <= n <= b and not os.path.exists(f"{s['env']['WORLDS_CLIPS']}/{w}/f{n:05d}.exr")]
            if still:                                                     # without its clip a screen stands still and nobody notices: seen in the trial
                say(f"{s['name']}: {len(still)} clips have not come ({still[0]} ...), given back")
                bad[s["name"]] = time.time() + 120
                continue
            if s["name"] not in checked and not TEST.get("nocheck"):
                j = answer(far(f"python3 g4/claims.py refs {s['name']}"))
                if j and j["refs"] and not compare(j["refs"][:1]) and j["refs"][0]["code"]:
                    say(f"{s['name']}: no wonder, its code was changed after that picture ({', '.join(j['refs'][0]['code'][:4])}); it is drawn here all the same. Please look at the first ones")
                elif j and j["refs"] and checked.get(s["name"]) is False:
                    say(f"{s['name']} is left out here because its picture differs")
                    bad[s["name"]] = 1e12
                    continue
                checked.setdefault(s["name"], None)
            log = f"{L}/logs/{s['name']}_{k}.log"
            q = blender(s["script"], args_of(s, pics, r), env_of(s), log)
            jobs[me]["q"] = q
            code = q.wait()
            while not halt.is_set() and any(f not in sent for f in mine(jobs[me])):               # everything of this block must be on render-box before the rest is given back
                time.sleep(1)
            n = len([1 for f in mine(jobs[me])])
            t = open(log, errors="replace").read()
            D = [float(x) for x in re.findall(r"drawn in ([\d.]+) s", t)]
            b = re.search(r"BUILT \w+ in (\d+) s", t)
            say(f"{r} {s['name']} {pics[0]}-{pics[-1]}: {n} of {len(pics)} pictures in {time.time() - jobs[me]['t']:.0f} s (built in {b[1] if b else '?'} s, {sum(D[1:] or D) / max(1, len(D[1:] or D)):.1f} s a picture)")
            if code or n < len(pics) and not n:
                key = "ERR_" + s["name"]
                bad[key] = bad.get(key, 0) + 1
                say(f"{s['name']} ended with code {code}, time {bad[key]}:\n{tail(log)}")
                if "OTHER SETTINGS" in t or bad[key] >= 3:
                    bad[s["name"]] = time.time() + 1800
                    bad[key] = 0
                    say(f"{s['name']} is left alone for half an hour")
            else:
                bad.pop("ERR_" + s["name"], None)
        except Exception as e:
            say(f"worker {k}: {type(e).__name__} {e}")
            time.sleep(10)
        finally:
            with lock:
                jobs.pop(me, None)
            far(f"python3 g4/claims.py free {me}")


def mine(j):
    d = f"raw/{j['r']}/{j['s']['world']}/{j['s']['kind']}"
    return [f for f in (f"{d}{n % 2430:05d}.exr" for n in j["pics"]) if f not in lost and os.path.exists(f"{W}/{f}")]


# ---------------------------------------------------------------- bringing back
def push_lines():
    with lock:
        t = "\n".join(lines) + "\n" if lines else ""
        n = len(lines)
    if t and far("cat >> g4/log.txt", data=t, wait=False):
        with lock:
            for _ in range(n):
                lines.popleft()


def bring():
    """everything that is finished here and not known to be there. Only whole pictures: run.py gives a picture its name when it is complete"""
    F = []
    for r in sorted(os.listdir(W + "/raw")):
        if r in ("g4_ref", "g4_check") or not os.path.isdir(f"{W}/raw/{r}"):
            continue
        for w in os.listdir(f"{W}/raw/{r}"):
            if w == "clips":
                continue
            for f in os.listdir(f"{W}/raw/{r}/{w}"):
                p = f"raw/{r}/{w}/{f}"
                if p not in sent and p not in lost and re.fullmatch(r"[fw]\d{5}\.exr|recipe_\w+\.json", f) and os.path.getsize(f"{W}/{p}") > 0:
                    F.append(p)
    if F:
        if not rsync("-tO", "--ignore-existing", "--files-from=-", W + "/", f"{HOST}:{W}/", data="\n".join(F), wait=False):
            return False
        for r, w in {tuple(f.split("/")[1:3]) for f in F if "/w" in f}:
            far(f"bash tools/clips.sh {r} {w}", wait=False)
        sent.update(F)
        now = time.time()
        rate.extend((now, f.split("/")[2], f.split("/")[3][0], f.split("/")[1]) for f in F if f.endswith(".exr"))
    return True


def carrier():
    while True:
        t = time.time()
        try:
            if bring():
                with lock:
                    J = dict(jobs)
                if J:
                    p = far("python3 g4/claims.py beat " + " ".join(J), wait=False)
                    j = p and answer(p)
                    for o, held in (j or {}).get("held", {}).items():     # after a long silence render-box may have given pictures to somebody else: leave them out
                        for n in J[o]["pics"]:
                            f = f"raw/{J[o]['r']}/{J[o]['s']['world']}/{J[o]['s']['kind']}{n % 2430:05d}.exr"
                            if n % 2430 not in held and f not in sent and f not in lost and not os.path.exists(f"{W}/{f}"):
                                lost.add(f)
                                open(f"{W}/{f}", "x").close()
                                say(f"{f} was given to somebody else meanwhile, left out here")
            push_lines()
        except Exception as e:
            print("carrier", type(e).__name__, e, flush=True)
        if halt.is_set() and not jobs:
            return
        time.sleep(max(1, BEAT - (time.time() - t)))


def flush_and_leave(code):
    for _ in range(5):
        push_lines()
        if not lines:
            break
        time.sleep(10)
    os._exit(code)


# ---------------------------------------------------------------- how many side by side
idle = {}


def ram_free():
    m = dict(l.split(":", 1) for l in open("/proc/meminfo"))
    g = int(m["MemAvailable"].split()[0]) / 2 ** 20
    try:                                                                  # inside a container its own limit counts
        lim, cur = (open("/sys/fs/cgroup/memory." + k).read().strip() for k in ("max", "current"))
        if lim != "max":
            st = dict(l.split() for l in open("/sys/fs/cgroup/memory.stat"))
            g = min(g, (int(lim) - int(cur) + int(st["inactive_file"]) + int(st["active_file"])) / 2 ** 30)
    except (OSError, KeyError, ValueError):
        pass
    return min(g, TEST.get("ram", 1e9))


def ticks():
    s = 0
    for j in list(jobs.values()):
        try:
            v = open(f"/proc/{j['q'].pid}/stat").read().rsplit(")", 1)[1].split()
            s += int(v[11]) + int(v[12])
        except (OSError, AttributeError, IndexError):
            pass
    return s / os.sysconf("SC_CLK_TCK")


def steer():
    """begins with 4 jobs and adds one every five minutes while processors, card and memory have room"""
    U, C, last, told, t5 = [], [], (time.time(), ticks()), time.time(), time.time()
    while not halt.is_set():
        time.sleep(TEST.get("steer", 15))
        now = (time.time(), ticks())
        if now[1] > last[1]:
            C.append((now[1] - last[1]) / (now[0] - last[0]) / len(CPUS))
        last = now
        g = subprocess.run("nvidia-smi --query-gpu=utilization.gpu,memory.used --format=csv,noheader,nounits", shell=True, capture_output=True, text=True).stdout.split(",")
        try:
            U.append((float(g[0]), float(g[1]) / 1024))
        except (ValueError, IndexError):
            pass
        if time.time() - t5 < TEST.get("grow", 300) or not U or not C:
            continue
        t5 = time.time()
        cpu, gpu, mem = sum(C) / len(C), sum(u[0] for u in U) / len(U), max(u[1] for u in U)
        fix = far("cat g4/WORKERS 2>/dev/null", wait=False)
        stop = far("test -e g4/STOP", wait=False)
        with lock:
            plan = sum(j["s"].get("gpu", 6) for j in jobs.values())
            pids = {j["q"].pid for j in jobs.values() if j["q"]}
        a = subprocess.run("nvidia-smi --query-compute-apps=pid,used_memory --format=csv,noheader,nounits", shell=True, capture_output=True, text=True).stdout
        own = sum(float(x.split(",")[1]) for x in a.splitlines() if x.split(",")[0].strip().isdigit() and int(x.split(",")[0]) in pids and x.split(",")[1].strip().replace(".", "").isdigit()) / 1024
        own = own or max(0, mem - base[0])                                # in a container the numbers of the processes may not fit: then everything that came since our start counts as ours
        old = want[0]
        if fix and fix.stdout.strip().isdigit():
            want[0] = min(int(fix.stdout), MOST)
        elif own > CARD:
            want[0] = max(1, want[0] - 1)
        elif not idle and own + 6 < CARD and len(jobs) >= want[0] and cpu < .8 and gpu < 93 and plan + 5 < CARD and ram_free() > 25 and not TEST:
            want[0] = min(MOST, want[0] + 1)
        while rate and rate[0][0] < time.time() - 3600:
            rate.popleft()
        H = collections.Counter(f"{x[3]} {x[1]} {x[2]}" for x in rate if x[0] > time.time() - 600)
        say(f"{len(jobs)} jobs ({', '.join(sorted(j['s']['name'] for j in jobs.values()))}); in the last 10 minutes {sum(H.values())} pictures {dict(H)}, {len(rate)} in the last hour; processors {cpu * 100:.0f} % of our {len(CPUS)}, card {gpu:.0f} % busy, {mem:.0f} GB on it, about {own:.0f} ours"
            + (f"; now {want[0]} jobs" if want[0] != old else "") + (f"; waiting: {next(iter(idle.values()))}" if idle else ""))
        U, C = [], []
        if stop and stop.returncode == 0:
            say("g4/STOP is there: ending after the blocks that run")


MOST = TEST.get("workers") or max(4, len(CPUS) // 3)

# ---------------------------------------------------------------- the whole way
if __name__ == "__main__":
    p = L + "/id"
    if not os.path.exists(p):
        open(p, "w").write("g4-" + "".join(random.choice("abcdefghkmnprstuvwxyz23456789") for _ in range(6)))
    ID = open(p).read().strip()
    t0 = time.time()
    say(f"{ID} begins, {len(CPUS)} processors are ours")
    os.makedirs(W + "/raw", exist_ok=True)
    if any(os.scandir(W + "/raw")):
        bring() or time.sleep(1)
        say("second start on this machine: what was finished here is on render-box" if bring() else "second start; render-box does not answer yet")
    far(f"python3 g4/claims.py free {ID}")
    threading.Thread(target=carrier, daemon=True).start()
    j = answer(far("python3 g4/stage.py"))
    os.makedirs(W + "/blender", exist_ok=True)
    if TEST.get("fake") and not TEST.get("fetch"):
        big = threading.Thread(target=fetch_code)
    else:
      big = threading.Thread(target=lambda: (rsync("-a", f"{HOST}:{W}/blender/", W + "/blender/"), fetch_code(), fetch_files([f"first_{k}" for k in range(8)])))
    big.start()
    big.join()
    say(f"Blender, code and the caches of the first three places are here after {time.time() - t0:.0f} s")
    rest = threading.Thread(target=fetch_all if not (TEST.get("fake") and not TEST.get("fetch") or TEST.get("onlyfirst")) else lambda: last_full.__setitem__(0, 1e12))                              # the big caches come while the first pictures are compared
    rest.start()
    if not TEST.get("fake"):
        machine()
    j = answer(far("python3 g4/claims.py refs"))
    if TEST.get("nocheck"):
        say("comparison left out (trial)")
    else:
        compare_three(j["refs"] if j else [])
    rest.join()
    say(f"ready to draw after {time.time() - t0:.0f} s, {want[0]} workers")
    T = [threading.Thread(target=worker, args=(k,), daemon=True) for k in range(MOST)]
    for t in T:
        t.start()
    steer()
