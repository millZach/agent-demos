"""third_watch.py  (on the machine)   says whether we may use the THIRD place at the card after 2026-12-30 20:00 UTC (GPU manager, 12-30 16:46 UTC: only when mech, rally and samurai have not used the card for ten minutes)

    setsid nohup python3 tools/third_watch.py >> cache/lead/third_watch.log 2>&1 < /dev/null &
    python3 tools/third_watch.py once        who else is at the card right now

Looks every 3 s for programs that do not live in /root/worlds and hold or wait at one of the three locks, or stand in the list of the card (computing or drawing windows). After ten minutes without one it keeps cache/tokens/THIRD_QUIET
fresh; the first one seen takes the file away at once. card.py believes the file only while it is younger than 15 s, so without this program there is no third place. Ends by itself on 2027-01-02 at 12:05 Pacific.
"""
import fcntl, os, subprocess, sys, time
ROOT, END, TEN = "/root/worlds", 1798920300, 600
FILE = ROOT + "/cache/tokens/THIRD_QUIET"
LOCKS = ("/root/5090.lock", "/root/5090.small.lock", "/root/5090.third.lock")


def home(q):
    try:
        return os.readlink(f"/proc/{q}/cwd") + " " + open(f"/proc/{q}/cmdline").read().replace("\0", " ")
    except OSError:
        return ""


def ours(q):
    w = home(q).replace(ROOT + "/blender/", "")                      # the samurai film and the rally game start our Blender: this path alone makes nobody one of ours
    return w.startswith(ROOT) or " " + ROOT + "/" in w


def seen():
    """everybody else at the card: number and words"""
    r = {}
    for q in os.listdir("/proc"):
        if q.isdigit():
            try:
                if any(os.readlink(f"/proc/{q}/fd/{n}") in LOCKS for n in os.listdir(f"/proc/{q}/fd")) and not ours(q):
                    r[q] = home(q)
            except OSError:
                pass
    try:
        t = subprocess.run(["nvidia-smi", "pmon", "-c", "1", "-s", "m"], capture_output=True, text=True, timeout=20).stdout
        for l in t.splitlines():
            w = l.split()
            if len(w) > 2 and w[0].isdigit() and w[1].isdigit() and os.path.exists(f"/proc/{w[1]}") and not ours(w[1]):
                r[w[1]] = home(w[1])
    except (OSError, subprocess.TimeoutExpired):
        r["?"] = "nvidia-smi does not answer"
    return r


if __name__ == "__main__":
    if sys.argv[1:] == ["once"]:
        for q, w in seen().items():
            print(q, w[:150])
        sys.exit()
    one = open(ROOT + "/cache/lead/third_watch.lock", "w")
    try:
        fcntl.flock(one, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        sys.exit("a watcher is running already")
    last, open_ = time.time(), False
    print(time.strftime("%F %T"), "watcher on duty", flush=True)
    while time.time() < END:
        s = seen()
        if s:
            last = time.time()
        quiet = time.time() - last > TEN
        if quiet:
            open(FILE, "w").close()
        elif os.path.exists(FILE):
            os.remove(FILE)
        if quiet != open_:
            open_ = quiet
            print(time.strftime("%F %T"), "third place open" if quiet else "third place closed: " + "; ".join(f"{q} {w[:90]}" for q, w in s.items()), flush=True)
        time.sleep(3)
    if os.path.exists(FILE):
        os.remove(FILE)
