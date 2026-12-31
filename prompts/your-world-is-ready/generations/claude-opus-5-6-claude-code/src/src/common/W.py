#!/usr/bin/env python3
"""W [-m GB] [-t threads] script.py [args ...]

Starts Blender without a window for one script, inside our film's share of the machine.
  -m  memory the job needs at its peak, in GB (default 4, whole numbers). What all our jobs really hold stays under 28 (20 when the others need theirs).
  -t  processor threads (default 4). They count only until the job waits for the card the first time.
  -p  plain python3 instead of Blender.
  -f  first: goes to the front of our own line, at the gate and at the card. Scripts in crowd2/, people/ and woman/ and film/run.py for city, kitchen and moth do so by themselves (the three movement clips Zach sees next, 2026-12-29 15:20). Others only when told to.
Jobs wait in line. A small job may slip into a gap as long as nobody before it has waited longer than 2 minutes.
Ask for what the job really needs (the last line of every run tells its peak): small jobs start sooner.
To stop a job, stop this program (kill <number of the ./W process>): it ends its Blender too.
Jobs without the card (-p) run with nice 10, Blender with nice 5, so the other two projects always get the processor first.
The card is not taken here, see common/card.py. The whole log goes to /root/worlds/cache/logs. Only the lines of the script itself and errors are shown.
"""
import fcntl
import json
import os
import signal
import subprocess
import sys
import threading
import time

ROOT = "/root/worlds"
TOK = ROOT + "/cache/tokens"
LOGS = ROOT + "/cache/logs"
LOW, HIGH, KEEP, THR = 20, 28, 15, 80  # GB our jobs may hold together: always, and while KEEP GB stay free on the machine (GPU manager, 2026-12-29 13:10); threads promised to jobs that are computing (not waiting for the card): only an outer limit, what counts are the measured cores, next line
MORE, MORE_END = 36, 1798920000              # GB together until 2027-01-02 12:00 Pacific (GPU manager, 12-29 20:43, 12-30 07:07 and 08:46: also after noon, 15 GB free before every start, stoppable above 28; the 8 GB of the samurai film stay reserved, back to 28 at once when mech, rally or he asks): only for jobs that save picture by picture, and only while the others hold next to nothing. tools/guard.py stops one of ours when less than 8 GB are free
QUIET, BUSY, FULL = 22, 12, 27            # processor cores we may use: while the mech game and the rally game together use fewer than 4, otherwise; and nothing new starts while the whole machine uses more than FULL (GPU manager, 2026-12-29 15:21)
PATIENCE, PLAIN = 60, 90               # seconds the first in line waits before nobody may pass any more; small jobs (3 GB or less) may pass longer
os.makedirs(TOK, exist_ok=True)
os.makedirs(LOGS, exist_ok=True)

a = sys.argv[1:]
m, t, plain, first = 4, 4, False, False
while a and a[0].startswith("-"):
    k = a.pop(0)
    if k == "-m":
        m = max(1, round(float(a.pop(0)) + .49))
    elif k == "-t":
        t = int(a.pop(0))
    elif k == "-p":
        plain = True
    elif k == "-f":
        first = True
    else:
        sys.exit(__doc__)
if not a:
    sys.exit(__doc__)
script, args = a[0], a[1:]
first = first or "crowd2/" in script or "people/" in script or "woman/" in script or ("film/run.py" in script and args[:1] and args[0] in ("city", "kitchen", "moth")) or any(x.startswith("from=rough") or x in ("rough3", "rough4") or x.endswith((":rough3", ":rough4")) for x in args)          # since 2026-12-30 04:57 UTC every picture of the rough film goes before the tests
m, t = min(m, LOW - 1), min(t, 12)
size = next((x for x in args if "x" in x and x.replace("x", "").isdigit()), "")
PEAK = TOK + "/peak_" + "".join(c if c.isalnum() or c in "._-" else "-" for c in "_".join([script] + args[:1] + [size]))[-120:]
try:                                    # what this script with this place and size really needed the last time (written at the end of every run that went well)
    known = float(open(PEAK).read())
except (OSError, ValueError):
    known = None
claim = m if known is None else min(m, known * 1.1 + .5)          # this much is kept free for the job


def grab(path):
    f = open(path, "a+")
    try:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return f
    except OSError:
        f.close()
        return None


def table():
    """for every process: its parent and what it holds (GB)"""
    T = {}
    for q in os.listdir("/proc"):
        if q.isdigit():
            try:
                s = open(f"/proc/{q}/status").read()
                d = dict(l.split(":", 1) for l in s.splitlines() if ":" in l)
                T[int(q)] = (int(d["PPid"]), sum(int(d.get(k, "0 kB").split()[0]) for k in ("RssAnon", "HugetlbPages")) / 2**20)      # since 2026-12-30 03:00 UTC 8 GB of this machine are huge pages; Blender takes them first and RssAnon does not show them
            except (OSError, KeyError, ValueError):
                pass
    return T


def holds(pid, T):
    """a process with all its children"""
    kids = {}
    for q, (pp, _) in T.items():
        kids.setdefault(pp, []).append(q)
    s, todo = 0.0, [pid]
    while todo:
        q = todo.pop()
        s += T.get(q, (0, 0))[1]
        todo += kids.get(q, [])
    return s


OTHERS = ("/root/mech", "/root/rally", "/root/longshadow")          # the two other projects (since 2026-12-29 16:20 the rally car game stands in for Longshadow, which is paused)
PROGRAM = ROOT + "/blender/"                                        # the rally game may start our Blender: this path alone makes nobody one of ours


def whose(q):
    """which project a process belongs to: one of OTHERS, ROOT, or nobody"""
    try:
        w = os.readlink(f"/proc/{q}/cwd") + "\0" + open(f"/proc/{q}/cmdline").read()
    except OSError:
        return ""
    for k in OTHERS:
        if k in w:
            return k
    return ROOT if ROOT in w.replace(PROGRAM, "") else ""


def ours():
    """what our running jobs hold; a young job counts with all it asked for (its file holds twice the number and a later start, see below)"""
    T, s = table(), 0.0
    for q in os.listdir(TOK):
        if q.startswith("job_"):
            p = f"{TOK}/{q}"
            f = grab(p)
            if f:                       # its owner is gone
                f.close()
                try:
                    os.remove(p)
                except OSError:
                    pass
                continue
            try:
                ask, child, since = open(p).read().split()
                h = holds(int(child), T)
                s += max(h, float(ask) * .5) if time.time() - float(since) < 45 else h * 1.1
            except (OSError, ValueError):
                s += 1
    all_ = 0.0                          # whatever else of ours is running without a job file
    for q, (_, gb) in T.items():
        if gb > .05 and whose(q) == ROOT:
            all_ += gb
    return max(s, all_)


def mem_free():
    """free for the whole machine: limit of the container minus what programs hold"""
    lim = int(open("/sys/fs/cgroup/memory.max").read())
    cur = int(open("/sys/fs/cgroup/memory.current").read())
    st = dict(l.split() for l in open("/sys/fs/cgroup/memory.stat"))
    return (lim - cur + int(st["inactive_file"]) + int(st["active_file"])) / 2**30


def others():
    """what the two other projects hold (GB)"""
    g = dict.fromkeys(OTHERS, 0.0)
    for q, (_, gb) in table().items():
        if gb > .02:
            k = whose(q)
            if k in g:
                g[k] += gb
    return g


def samurai():
    """what the samurai film in /root/onecut holds (GB); it counts only for the time above HIGH"""
    s = 0.0
    for q, (_, gb) in table().items():
        if gb > .02:
            try:
                if "/root/onecut" in os.readlink(f"/proc/{q}/cwd") + open(f"/proc/{q}/cmdline").read():
                    s += gb
            except OSError:
                pass
    return s


def room():
    """is there memory for this job? Up to 20 GB is ours anyway. Up to 28 only while 15 GB stay free and neither the mech game (14) nor the rally game (12) comes near its share"""
    free, o = mem_free(), ours()
    if free < claim + 3:
        return False
    if o + claim <= LOW:
        return True
    more = time.time() < MORE_END          # every job of ours saves picture by picture or ends within 15 minutes; one that may not would stand in the way of those behind it (05:01 UTC)
    if o + claim > (MORE if more else HIGH) or free - claim < KEEP + 1:
        return False
    g = others()
    if o + claim > HIGH and (sum(g.values()) > 4 or free - claim < KEEP + 1 + max(0, 8 - samurai())):
        return False
    return g["/root/mech"] < 9 and g["/root/rally"] < 8 and g["/root/longshadow"] < 12


def cores(add=0):
    """processor cores in use: the whole machine, and the two other projects together. Measured between two looks at least 3 s apart and kept in one file for all our jobs
    (only called by the one who holds the master lock). Jobs that started in the last 15 s count with half their threads until they show in the measurement."""
    p, now = TOK + "/cores.json", time.time()
    try:
        c = json.load(open(p))
    except (OSError, ValueError):
        c = dict(t=0, used=0, theirs={}, total=None, others=None, young=[])
    c["young"] = [y for y in c["young"] if now - y[0] < 15]
    new = bool(add)
    if add:
        c["young"].append([now, add])
    elif now - c["t"] >= 3:
        used = int(dict(l.split() for l in open("/sys/fs/cgroup/cpu.stat"))["usage_usec"])
        theirs = {}
        for q in os.listdir("/proc"):
            if q.isdigit():
                try:
                    if whose(q) in OTHERS:
                        r = open(f"/proc/{q}/stat").read().rsplit(")", 1)[1].split()
                        theirs[q] = (int(r[11]) + int(r[12])) / os.sysconf("SC_CLK_TCK")
                except (OSError, IndexError, ValueError):
                    pass
        dt = now - c["t"]
        if dt < 60:
            c["total"] = (used - c["used"]) / 1e6 / dt
            c["others"] = sum(min(max(0, v - c["theirs"].get(q, 0)), 32 * dt) for q, v in theirs.items()) / dt
        else:
            c["total"] = c["others"] = None                                      # the last look is too old: measure first
        c.update(t=now, used=used, theirs=theirs)
        new = True
    if new:
        with open(p + ".new", "w") as f:
            json.dump(c, f)
        os.replace(p + ".new", p)
    return c["total"], c["others"], sum(y[1] for y in c["young"]) * .5


def quick():
    """are there cores for this job?"""
    total, oth, young = cores()
    if total is None:
        return False
    need = young + t * .5
    return total + need <= FULL and total - oth + need <= (QUIET if oth < 4 else BUSY)


master = open(TOK + "/master", "a+")
fcntl.flock(master, fcntl.LOCK_EX)
master.seek(0)
n = int(master.read().strip() or 0) + 1
master.seek(0)
master.truncate()
master.write(str(n))
master.flush()
ticket = f"{TOK}/line_{'-' if first else ''}{n:08d}"                             # "-" sorts before every digit
mine = grab(ticket)
fcntl.flock(master, fcntl.LOCK_UN)

threads, t0, said = [], time.time(), False
while True:
    fcntl.flock(master, fcntl.LOCK_EX)
    ahead, before = 0.0, 0              # how long the one who has waited longest before us has waited
    for q in sorted(x for x in os.listdir(TOK) if x.startswith("line_")):
        if q == os.path.basename(ticket):
            break
        f = grab(f"{TOK}/{q}")
        if f:                           # its owner is gone
            f.close()
            os.remove(f"{TOK}/{q}")
        else:
            before += 1
            ahead = max(ahead, time.time() - os.path.getmtime(f"{TOK}/{q}"))
    if ahead < (PLAIN if m <= 3 else PATIENCE):
        k = []
        for i in range(THR):
            f = grab(f"{TOK}/t{i:02d}")
            if f:
                k.append(f)
            if len(k) == t:
                break
        if len(k) == t and quick() and room():
            threads = k
            cores(add=t)
            job = grab(f"{TOK}/job_{os.getpid()}")
            job.write(f"{2 * claim if m > 4 else min(m, 2 * claim):.1f} {os.getpid()} {time.time() + 200}")              # read in ours(): for its first 245 s a heavy job counts with all it asked for and a light one (4 GB or less) with half, later with what they really hold. (Two wall jobs that loaded slowly had slipped through together and held 25 GB, 2026-12-29 16:05)
            job.flush()
            os.remove(ticket)
            mine.close()
            fcntl.flock(master, fcntl.LOCK_UN)
            break
        for f in k:
            f.close()
    fcntl.flock(master, fcntl.LOCK_UN)
    if not said and time.time() - t0 > 5:
        print(f"W waits for a free place, {before} before us ...", flush=True)
        said = True
    time.sleep(0.8)

if time.time() - t0 > 3:
    print(f"W waited {time.time() - t0:.0f} s", flush=True)
name = os.path.splitext(os.path.basename(script))[0]
log = open(f"{LOGS}/{time.strftime('%m%d-%H%M%S')}-{name}-{os.getpid()}.log", "w", buffering=1)
env = dict(os.environ, PYTHONPATH=ROOT + "/src" + ":" + os.environ.get("PYTHONPATH", ""), OMP_NUM_THREADS=str(t), W_FIRST="1" if first else "",
           OPENBLAS_NUM_THREADS=str(t), PYTHONUNBUFFERED="1")
if plain:
    cmd = ["python3", script] + args
else:
    cmd = [ROOT + "/blender/blender", "-b", "--factory-startup", "-noaudio", "-t", str(t), "--python-use-system-env",
           "--python-exit-code", "7", "--python", script, "--"] + args
p = subprocess.Popen(["nice", "-n", "10" if plain else "0" if first and time.time() < 1798596000 else "5"] + cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env, text=True, errors="replace")
peak = [0.0]


def end(sig, frame):
    p.terminate()
    try:
        p.wait(8)
    except subprocess.TimeoutExpired:
        p.kill()
    print("W: stopped from outside, its program too", flush=True)
    os._exit(128 + sig)


for s in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
    if signal.getsignal(s) != signal.SIG_IGN:                                    # nohup stays nohup
        signal.signal(s, end)


def watch():
    mark = f"{TOK}/card_{p.pid}"
    while p.poll() is None:
        try:
            h = holds(p.pid, table())
            peak[0] = max(peak[0], h)
            if h > m * 1.15 + 0.5:
                print(f"W: used {h:.1f} GB but asked for {m}. Stopped. Start it again with a larger -m.", flush=True)
                p.kill()
            if threads and os.path.exists(mark):                                 # waits for the card: others may compute
                while threads:
                    threads.pop().close()
        except (OSError, IndexError):
            pass
        time.sleep(0.6)
    if os.path.exists(mark):
        os.remove(mark)


w = threading.Thread(target=watch, daemon=True)
w.start()
DROP = ("Fra:", "Saved:", "Time:", "Blender 5", "Read prefs", "Info:", "Warning: Region", "Blender quit", "Device with", "00:", "01:")


def say(x):
    try:
        print(x, flush=True)
    except OSError:                                                              # nobody listens any more: the job goes on, the log has it all
        sys.stdout = open(os.devnull, "w")


last = ""
for line in p.stdout:
    log.write(line)
    s = line.rstrip()
    if "ut of GPU" in s or "ut of memory" in s:                                    # the card is full: everybody back to one place, see common/card.py
        with open(TOK + "/ONE_LANE", "a") as q:
            q.write(f"{time.strftime('%T')} {script} {' '.join(args)[:80]}: {s[:120]}\n")
    if s and not s.startswith(DROP) and s != last:
        say(s)
    last = s
p.wait()
w.join(2)
if p.returncode == 0:
    try:
        with open(f"{PEAK}.{os.getpid()}", "w") as f:
            f.write(f"{peak[0] if known is None or peak[0] > known else (peak[0] + known) / 2:.2f}")
        os.replace(f"{PEAK}.{os.getpid()}", PEAK)
    except OSError:
        pass
last = f"W done in {time.time() - t0:.0f} s, peak {peak[0]:.1f} GB (asked {m}, counted {claim:.1f}), exit {p.returncode}"
log.write(last + "\n")
say(last)
sys.exit(p.returncode if p.returncode >= 0 else 9)
