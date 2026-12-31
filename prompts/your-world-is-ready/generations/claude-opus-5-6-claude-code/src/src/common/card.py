"""The graphics card is shared by three projects. Take it only while Cycles (or torch) computes, never while a scene is being built:

    from common.card import card
    with card():                       # a long job: the main lock, 9.5 minutes at most per turn, then this process ends itself (exit code 3)
        bpy.ops.render.render(write_still=True)
    with card(small=True):             # a job under 2 minutes and under 8 GB of card memory: takes whichever of the two places is free first
        ...

look.shoot() chooses by itself. The second place is a trial (12-29, 12:40): one small job of ours may run beside somebody else's job.
It switches itself off when the card runs out of memory (then the file cache/tokens/ONE_LANE exists).

Memory of the card (12-29, 16:30, after five waiting silicon jobs had filled all 32 GB and seven other jobs failed): Blender's kept data stays on the card between two pictures,
3 to 6 GB for every job, also while it only waits. So
  - at the end of a turn a job gives it back when less than KEEP GB are free (the next turn loads the place again, 3 to 20 s),
  - nobody starts to draw before there is room for what its script took the last time, plus SPARE GB.
"""
import contextlib
import fcntl
import os
import subprocess
import sys
import threading
import time

LOCK, SMALL = "/root/5090.lock", "/root/5090.small.lock"
THIRD, THIRD_END, THIRD_FREE, THIRD_WAIT = "/root/5090.third.lock", 1798660800, 16.0, 60       # a third place for small jobs of EVERYBODY when both others are taken, until 2026-12-30 20:00 UTC (GPU manager, 12-29 21:13): 16 GB of card memory free right before the start, the job under 8 GB, our turns under 70 s; nothing new of ours while a job of the mech or the rally game has waited longer than 60 s for any place; off at the first "out of memory" of anybody. Off at once: touch cache/tokens/NO_THIRD
SQUARE_FREE = 17.0                                           # the square (name "city", 8.7 GB at 1280x720) may also use the small and the third place until THIRD_END (GPU manager, 12-29 21:41): turns under 70 s; 17 GB of card memory free, measured right before the start; while another project holds the main place only ONE square beside it, two only while the main place is ours; never while the mech, rally or samurai film has waited longer than 60 s for any place; after any "out of memory" only the main place for the rest of the night. Off at once: touch cache/tokens/NO_SQUARE
SQUARE = "/root/worlds/cache/square.lock"                     # held while one square decides, so that two never start on the same look
ONE = "/root/worlds/cache/tokens/ONE_LANE"
OWN = "/root/worlds/cache/own_turn.lock"                    # only one of our jobs at a time stands in the main line, so that the other two projects are never behind more than one of ours
TOK = "/root/worlds/cache/tokens"
FIRST = "/root/worlds/cache/first.lock"                       # held by an urgent job (W -f) while it waits for the main line: our other jobs let it go before them
INLINE = "/root/worlds/cache/in_line.lock"                    # held by the one of ours that stands in the main line right now
URGENT = bool(os.environ.get("W_FIRST"))
KEEP, SPARE, UNKNOWN = 17, 2.5, 8.0                          # GB, see above; UNKNOWN: what a script is taken to need the first time
_held = [0]
_has = [0.0]                                                  # what this process kept on the card after its last turn


def _key():
    """the same script with the same place (first word) needs about the same memory"""
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    script = next((x for x in sys.argv if x.endswith(".py")), "x")
    size = next((x for x in a if "x" in x and x[0].isdigit() and x.replace("x", "").isdigit()), "")
    name = "_".join([script.replace("/root/worlds/", "")] + a[:1] + [size] + [os.getenv("WALL_UNTIL")] * bool(os.getenv("WALL_UNTIL")))          # the wall: every stretch has its own number of rooms, 5 to 10 GB (lead, 12-30 16:33). Written getenv on purpose: run.py puts every variable it finds in our code behind the other word into the recipe of the folder
    return "/root/worlds/cache/tokens/gpu_" + "".join(c if c.isalnum() or c in "._-" else "-" for c in name)[-120:]


def mine_gb():
    """what this process holds on the card"""
    try:
        r = subprocess.run(["nvidia-smi", "--query-compute-apps=pid,used_memory", "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=10)
        return sum(float(l.split(",")[1]) for l in r.stdout.splitlines() if l.split(",")[0].strip() == str(os.getpid())) / 1024
    except (OSError, ValueError, IndexError, subprocess.TimeoutExpired):
        return 0.0


def give_back():
    """takes the place off the card; the picture that was just drawn stays"""
    bpy = sys.modules.get("bpy")
    if bpy is None:
        return
    for s in bpy.data.scenes:
        if s.render.use_persistent_data:
            s.render.use_persistent_data = False              # switching it off frees everything Cycles kept
            s.render.use_persistent_data = True


def _need():
    try:
        return float(open(_key()).read()) + SPARE
    except (OSError, ValueError):
        return UNKNOWN + SPARE


def _note(gb):
    """remembers the largest memory of this kind of job"""
    try:
        old = float(open(_key()).read())
    except (OSError, ValueError):
        old = 0.0
    if gb > old + .1:
        try:
            with open(f"{_key()}.{os.getpid()}", "w") as f:
                f.write(f"{gb:.2f}")
            os.replace(f"{_key()}.{os.getpid()}", _key())
        except OSError:
            pass


def _too_full():
    print("CARD stayed too full for 20 minutes, this process ends. Start it again later.", flush=True)
    os._exit(4)


def free_gb():
    try:
        r = subprocess.run(["nvidia-smi", "--query-gpu=memory.free", "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=10)
        return float(r.stdout.split()[0]) / 1024
    except (OSError, ValueError, IndexError, subprocess.TimeoutExpired):
        return 0.0


def _try(path):
    f = open(path, "a")
    try:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return f
    except OSError:
        f.close()
        return None


_look = [0.0]


def _quiet():
    """after THIRD_END the third place is ours only when mech, rally and samurai have not used the card for ten minutes (GPU manager, 12-30 16:46 UTC): tools/third_watch.py looks every 3 s and keeps this file fresh only then"""
    try:
        return time.time() - os.path.getmtime(TOK + "/THIRD_QUIET") < 15
    except OSError:
        return False


def _third():
    """may one more small job of ours draw now?  At most one look in 1.5 s"""
    if time.time() - _look[0] < 1.5 or time.time() > THIRD_END and not _quiet() or os.path.exists(TOK + "/NO_THIRD") or os.path.exists(ONE) or not _calm():
        return False
    _look[0] = time.time()
    return _need() - SPARE < 8 and not _others_wait(THIRD_WAIT)


def _others_wait(longer=0, samurai=False):
    """does somebody else wait for a place at the card, and longer than this many seconds?  Whoever has a lock file open and holds nothing on it waits (since its process began).  samurai: count the samurai film too"""
    for q in os.listdir("/proc"):
        if q.isdigit():
            try:
                if os.readlink(f"/proc/{q}/cwd").startswith("/root/worlds" if samurai else ("/root/worlds", "/root/onecut")):          # the samurai film's long jobs only want the main place and stand there for minutes; the rule speaks of the two games
                    continue
                k = ["lock:" in open(f"/proc/{q}/fdinfo/{n}").read() for n in os.listdir(f"/proc/{q}/fd") if os.readlink(f"/proc/{q}/fd/{n}") in (LOCK, SMALL, THIRD)]
                if k and not any(k):                          # who holds one of the two is working, even if it has the other file open as well
                    since = int(open(f"/proc/{q}/stat").read().rsplit(")", 1)[1].split()[19]) / os.sysconf("SC_CLK_TCK")
                    if float(open("/proc/uptime").read().split()[0]) - since > longer:
                        return True
            except (OSError, IndexError, ValueError):
                pass
    return False


def _is_square():
    return "_city_" in _key() and time.time() < THIRD_END and 8 <= _need() - SPARE < 10 and not os.path.exists(TOK + "/NO_SQUARE") and not os.path.exists(TOK + "/NO_THIRD") and not os.path.exists(ONE)


def _holders():
    """who draws now: for every place None (free), "other" (another project), "square" or "ours" """
    who = {LOCK: None, SMALL: None, THIRD: None}
    for q in os.listdir("/proc"):
        if q.isdigit():
            try:
                for n in os.listdir(f"/proc/{q}/fd"):
                    p = os.readlink(f"/proc/{q}/fd/{n}")
                    if p in who and "lock:" in open(f"/proc/{q}/fdinfo/{n}").read():
                        ours = os.readlink(f"/proc/{q}/cwd").startswith("/root/worlds")
                        who[p] = "other" if not ours else "square" if " city " in open(f"/proc/{q}/cmdline").read().replace("\0", " ") else "ours"
            except (OSError, ValueError):
                pass
    return who


def _square_place():
    """the small or the third place for a square, or None.  At most one look in 1.5 s, one square at a time"""
    if time.time() - _look[0] < 1.5 or not _calm():
        return None, ""
    _look[0] = time.time()
    g = _try(SQUARE)
    if g is None:
        return None, ""
    try:
        if not _calm() or _others_wait(THIRD_WAIT, True):
            return None, ""
        who = _holders()
        beside = (who[SMALL] == "square") + (who[THIRD] == "square")
        if who[LOCK] is None or who[LOCK] == "other" and beside:          # free: the first in our line takes the main place at once
            return None, ""
        for path, lane in ((SMALL, "small"), (THIRD, "third")):
            f = _try(path)
            if f is not None:
                if free_gb() >= SQUARE_FREE:
                    open(TOK + "/took", "w").close()
                    return f, lane
                fcntl.flock(f, fcntl.LOCK_UN)
                f.close()
                return None, ""
        return None, ""
    finally:
        g.close()


def _calm():
    """nobody of ours has begun to draw in the last 8 s, so what the others need shows in free_gb()"""
    try:
        return time.time() - os.path.getmtime(TOK + "/took") > 8
    except OSError:
        return True


def _waits(path):
    """does an urgent job wait?"""
    f = _try(path)
    if f is None:
        return True
    f.close()
    return False


def _first(ticket, third=False):
    """is this ticket the first of our small ones?  Tickets of jobs that are gone are thrown away.  third: ... of those that may use the third place (the others end with _big)"""
    for q in sorted(x for x in os.listdir(TOK) if x.startswith("small_")):
        p = f"{TOK}/{q}"
        if p == ticket:
            return True
        if third and q.endswith("_big"):
            continue
        f = _try(p)
        if f is None:                                         # somebody alive stands before us
            return False
        try:
            os.remove(p)
        except OSError:
            pass
        f.close()
    return True


@contextlib.contextmanager
def card(minutes=9.5, small=False):
    if _held[0]:                                              # already ours
        yield
        return
    try:                                                      # tells the gate that this job only waits and draws from now on
        open(f"/root/worlds/cache/tokens/card_{os.getpid()}", "w").close()
    except OSError:
        pass
    t0 = time.time()
    f, lane = None, "main"
    if small and _need() - SPARE >= 8 and os.path.exists(_key()) and not _is_square():          # known to fit only into the main place: it stands in the main line. In our line for the small places it kept everybody behind it from a small place that was free (lead, 12-30 16:50 UTC)
        small = False
    if not small or os.path.exists(ONE):
        with open(FIRST if URGENT else OWN, "a") as own:
            fcntl.flock(own, fcntl.LOCK_EX)
            while not URGENT and _waits(FIRST):
                time.sleep(.3)
            with open(INLINE, "a") as line:
                fcntl.flock(line, fcntl.LOCK_EX)
                tries, need = 0, _need()
                while True:
                    f = open(LOCK, "a")
                    fcntl.flock(f, fcntl.LOCK_EX)
                    free = free_gb()
                    if _has[0] or free >= need:               # what we kept is there already
                        break
                    fcntl.flock(f, fcntl.LOCK_UN)             # too full: let the others work until they are done
                    f.close()
                    tries += 1
                    if tries == 1:
                        print(f"CARD too full: {free:.1f} GB free, this job needs {need:.1f}. Waiting ...", flush=True)
                    if tries > 400:                           # at least 20 minutes
                        _too_full()
                    time.sleep(3)
    ticket = mine = None
    if f is None:                                             # small jobs stand in a line of our own, first come, first served (urgent ones before all others); only the first looks for a free place
        big, known, square = _need() - SPARE >= 8, os.path.exists(_key()), _is_square()          # big: too much for the third place, and when that is known, for the small place too
        ticket = f"{TOK}/small_{'-' if URGENT else ''}{t0:.2f}_{os.getpid()}{'_big' if big else ''}"
        mine = _try(f"{TOK}/new_{os.getpid()}")               # locked first, then put in the line, so that nobody takes it for a ticket without an owner
        os.rename(f"{TOK}/new_{os.getpid()}", ticket)
    full = 0.0
    while f is None:
        lead = _first(ticket)
        if not lead and (big and not square or not _first(ticket, True)):
            time.sleep(.3)
            continue
        if lead:
            f, lane = _try(LOCK), "main"
        if f is None and square:
            f, lane = _square_place()
            if f is not None:
                break
        elif f is None:
            if (lead or URGENT) and not (big and known):
                f, lane = _try(SMALL), "small"
            if f is None and not big and _third():            # who stands behind a job that is too big for the third place may pass it there (12-30 05:30 UTC)
                f, lane = _try(THIRD), "third"
        if f is not None:
            free, need = free_gb(), (12 if lane == "small" else max(THIRD_FREE, _need()) if lane == "third" else _need()) - _has[0]              # 12: rule of the second place
            if free >= need:
                break
            fcntl.flock(f, fcntl.LOCK_UN)
            f.close()
            f = None
            if lane == "main":
                full = full or time.time()
                if time.time() - full > 1200:
                    _too_full()
            time.sleep(1)
        time.sleep(.2)
    if ticket:
        try:
            os.remove(ticket)
        except OSError:
            pass
        mine.close()
    waited = time.time() - t0
    try:
        open(TOK + "/took", "w").close()
    except OSError:
        pass
    limit = minutes * 60 if lane == "main" else 118

    def over():
        print("CARD over its time, this process ends. " + ("Split the work." if lane == "main" else "This was no small job: use card(small=False) or shoot(small=False)."), flush=True)
        os._exit(3)

    timer = threading.Timer(limit, over)
    timer.daemon = True
    timer.start()
    t1 = time.time()
    _held[0] = 1
    try:
        yield
    finally:
        _held[0] = 0
        timer.cancel()
        if "bpy" in sys.modules:
            _has[0] = mine_gb()
            _note(_has[0])
            if _has[0] > 1.2 and free_gb() < KEEP:
                give_back()
                was, _has[0] = _has[0], mine_gb()
                print(f"CARD gave {was - _has[0]:.1f} of {was:.1f} GB back", flush=True)
                if _has[0] < 1.5:                             # only the driver's own part is left: the next turn needs room for all of it again
                    _has[0] = 0.0
        fcntl.flock(f, fcntl.LOCK_UN)
        f.close()
        print(f"CARD waited {waited:.0f} s, used {time.time() - t1:.1f} s" + (" (second place)" if lane == "small" else " (third place)" if lane == "third" else ""), flush=True)
