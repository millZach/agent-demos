"""guard.py  (on the machine)   watches the memory while we may hold more than 28 GB (GPU manager, 2026-12-29 18:08 Pacific: up to 36 GB until 20:30; 20:43: until 06:00 on 12-30)

    setsid nohup python3 tools/guard.py >> cache/lead/guard.log 2>&1 < /dev/null &
    python3 tools/guard.py dry        what it would stop right now, stops nothing

Under 8 GB free on the whole machine it sets ONE of our running jobs aside (tools/aside.py, so it can go back in line later), waits until its memory is free and looks again.
Order: jobs that are not urgent (youngest first), then urgent tests, then the clips for Zach: moth, kitchen, crowd last. It ends by itself on 2027-01-02 at 12:05 Pacific.
"""
import fcntl, os, subprocess, sys, time
ROOT = "/root/worlds"
END, LEAST = 1798920300, 8.0
CLIPS = ("from=show_crowd", "from=show", "from=move3")


def mem_free():
    lim = int(open("/sys/fs/cgroup/memory.max").read())
    cur = int(open("/sys/fs/cgroup/memory.current").read())
    st = dict(l.split() for l in open("/sys/fs/cgroup/memory.stat"))
    return (lim - cur + int(st["inactive_file"]) + int(st["active_file"])) / 2**30


def jobs():
    """our running jobs: (rank, seconds running, number, words); the first one goes first"""
    r = []
    for q in os.listdir(ROOT + "/cache/tokens"):
        if not q.startswith("job_"):
            continue
        p = q[4:]
        try:
            c = [x for x in open(f"/proc/{p}/cmdline").read().split("\0") if x]
            age = int(subprocess.run(["ps", "-o", "etimes=", "-p", p], capture_output=True, text=True).stdout or 0)
        except OSError:
            continue
        if len(c) < 2 or not (c[1].endswith("/W") or c[1].endswith("W.py")):
            continue
        s = " ".join(c[2:])
        rank = 5 if "quick.py" in s else 4 if "from=rough" in s else 2 if "-f" in c or "/woman/" in s or "/people/" in s or "crowd2/" in s else 1
        r.append((rank, age, int(p), s))
    return sorted(r)


if sys.argv[1:] == ["dry"]:
    print(f"free {mem_free():.1f} GB")
    for j in jobs():
        print(*j[:3], j[3][:130])
    sys.exit()
one = open(ROOT + "/cache/lead/guard.lock", "w")
try:
    fcntl.flock(one, fcntl.LOCK_EX | fcntl.LOCK_NB)
except OSError:
    sys.exit("a guard is running already")
print(time.strftime("%T"), f"guard on duty, free {mem_free():.1f} GB", flush=True)
low = 99.
while time.time() < END:
    f = mem_free()
    if f < low - 2:
        low = f
        print(time.strftime("%T"), f"lowest so far: {f:.1f} GB free", flush=True)
    if f < LEAST:
        j = jobs()
        if j:
            print(time.strftime("%T"), f"only {f:.1f} GB free:", flush=True)
            subprocess.run(["python3", ROOT + "/tools/aside.py", "stop", str(j[0][2])])
            time.sleep(8)
            continue
    time.sleep(2)
print(time.strftime("%T"), "guard goes home", flush=True)
