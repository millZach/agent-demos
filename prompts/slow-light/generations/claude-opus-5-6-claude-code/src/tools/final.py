"""Renders the whole film on the farm and puts it together. It goes on by itself when the line to the laptop breaks, starts a job again that died, and can be stopped and started at any time: pictures that are there are kept.
  python tools/final.py start            starts it in the background
  cat out/final/status.txt                                       how far it is
  ... python tools/final.py start --fps 60 --w 2560 --per 36                                            twice as many pictures a second, larger
  ... python tools/final.py stop                                                                        ends it and its jobs
What it does: every section of take/sections.py in stretches of --per frames, each one job in our own line (tools/blend_farm.py lets in as many as fit into our memory); finish/run.py next to it;
then take/join.py (fades the sections into each other), tools/join.py (film with sound, checked) and a copy in --copy.
A part of the scene that fails must never be missing in the film without a word: such a job is stopped at once and named in the status."""
import argparse, os, pathlib, shutil, signal, subprocess, sys, threading, time
try: import cv2          # finishing needs it; the plain Python of the farm does not have it, ours does
except ImportError:
    q = "/root/work/alien/py/bin/python"
    if os.path.exists(q) and os.path.realpath(sys.executable) != os.path.realpath(q) or os.path.exists(q) and sys.prefix != "/root/work/alien/py": os.execv(q, [q, *sys.argv])
    raise
R = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(R / "take")); os.chdir(R)
from sections import FRAMES, SECTIONS          # reads --fps itself
p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument("do", choices=["start", "run", "stop", "status"]); p.add_argument("--out", default="out/final"); p.add_argument("--w", type=int, default=1920); p.add_argument("--samples", type=int, default=64); p.add_argument("--per", type=int, default=40)
p.add_argument("--need-gb", type=float, default=10.0); p.add_argument("--sections", nargs="*", default=list(SECTIONS)); p.add_argument("--step", type=int, default=1); p.add_argument("--air", default="out/air/film"); p.add_argument("--sound", default="out/sound/slow_light.wav"); p.add_argument("--mp4", default="slow_light.mp4"); p.add_argument("--copy", default=""); p.add_argument("--fps", type=int, default=30, help="30 or 60 pictures a second"); p.add_argument("--extra", default="", help="more words for take/film.py, in one string"); p.add_argument("--tries", type=int, default=4); p.add_argument("--slots", type=int, default=99, help="at most so many Blenders at a time, the rest of our memory stays free for tests"); p.add_argument("--who", default="lead", help="name in our own line")
a = p.parse_args(); O = R / a.out; LOG = O / "log"; LOG.mkdir(parents=True, exist_ok=True); PID = O / "pid"
FPS = ["--fps", str(a.fps)] if a.fps != 30 else []
CPU = ["taskset", "-c", "234-281", "nice", "-n", "10"]
clock = lambda s=None: time.strftime("%H:%M:%S", time.gmtime((s or time.time()) - 8 * 3600))
def running():
    try: n = int(PID.read_text()); return n if "final.py" in open(f"/proc/{n}/cmdline").read() else 0
    except (OSError, ValueError): return 0
if a.do == "status": print((O / "status.txt").read_text() if (O / "status.txt").exists() else "not started"); sys.exit()
if a.do == "stop":
    n = running()
    if n: os.killpg(n, signal.SIGTERM); print("stopped", n); time.sleep(.5)
    for c in subprocess.run(["pgrep", "-f", "--", f"take/film.py -- .*--out {a.out}( |$)"], capture_output=True, text=True).stdout.split():          # Blender runs in a session of its own and would go on
        if int(c) != os.getpid(): os.kill(int(c), signal.SIGKILL); print("stopped job", c)
    sys.exit()
if a.do == "start":
    if running(): sys.exit(f"it is running already, as {running()}")
    q = subprocess.Popen([sys.executable, "-u", str(pathlib.Path(__file__)), "run", *sys.argv[2:]], stdin=subprocess.DEVNULL, stdout=open(LOG / "final.log", "a"), stderr=subprocess.STDOUT, start_new_session=True); PID.write_text(str(q.pid)); print("started", q.pid, "| status:", O / "status.txt"); sys.exit()

# ---------------------------------------------------------------- the work itself
PID.write_text(str(os.getpid())); T0 = time.time(); trouble, tell, live = [], threading.Lock(), {}
def note(*q, bad=False):
    with tell:
        s = f"{clock()} " + " ".join(map(str, q)); print(s, flush=True)
        if bad: trouble.append(s)
png = lambda s, f: O / s / "png" / f"{f:04d}.png"
raw = lambda s, f: O / s / "raw" / f"{f:04d}.npz"
made = lambda s, f: png(s, f).exists() or raw(s, f).exists()
ALL = {s: list(range(SECTIONS[s][0], SECTIONS[s][1] + 1))[:: a.step] for s in a.sections}; jobs = []
for s, F in ALL.items():
    n = max(1, round(len(F) * a.step / a.per)); jobs += [(s, F[len(F) * i // n:len(F) * (i + 1) // n]) for i in range(n)]
jobs = [j for j in jobs if j[1]]
def job(s, F):
    """One stretch of a section, again and again until its pictures are there."""
    for k in range(1, a.tries + 1):
        gone = [f for f in F if not made(s, f)]
        if not gone: return
        name = f"{s} {F[0]}-{F[-1]}"; f = LOG / f"{s}_{F[0]:04d}_{k}.log"; cmd = [sys.executable, "tools/blend.py", "--gpu", "--who", a.who, "--need-gb", str(a.need_gb), "--sec", "1200", "take/film.py", "--", "--section", s, "--frames", ",".join(map(str, gone)), "--w", str(a.w), "--samples", str(a.samples), "--blur", "--out", a.out, *(["--air", a.air] if a.air != "none" else []), *FPS, *a.extra.split()]
        t = time.time(); live[name] = "in line"; missing = ""
        with open(f, "w") as g:
            q = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")
            for line in q.stdout:
                g.write(line); g.flush()
                if "frames to do" in line: live[name] = "building"; t = time.time()
                if "] frame " in line: live[name] = f"at {line.split('] frame ')[1][:4]}"
                if "!!!" in line and "failed" in line and not missing:
                    missing = line.strip()[:240]
                    for c in subprocess.run(["pgrep", "-f", "--", f"--section {s} --frames {','.join(map(str, gone))[:60]}"], capture_output=True, text=True).stdout.split():
                        if int(c) not in (os.getpid(), q.pid): os.kill(int(c), signal.SIGKILL)
        rc = q.wait(); live.pop(name, None); left = sum(not made(s, x) for x in F)
        if missing: note(f"{name}: a part of the scene failed, job stopped: {missing}", bad=True)
        if left: note(f"{name}: try {k} ended with exit {rc}, {left} of {len(F)} pictures missing, see {f}", bad=True); time.sleep(3)
        else: note(f"{name}: done, {len(gone)} pictures in {(time.time() - t) / 60:.1f} min")
        if missing and k >= 2: return                          # the same part failing twice will not heal by itself
def turn(s, F):
    with slots: job(s, F)
def finish(s): return subprocess.Popen([*CPU, sys.executable, "finish/run.py", f"{a.out}/{s}/raw", f"{a.out}/{s}/png", "--w", str(a.w), "--jobs", "1", "--follow", str(len(ALL[s])), "--air", "none"], stdout=open(LOG / f"finish_{s}.log", "a"), stderr=subprocess.STDOUT)
def status(word=""):
    n = {s: sum(png(s, f).exists() for f in F) for s, F in ALL.items()}; new = sorted((png(s, f).stat().st_mtime for s, F in ALL.items() for f in F if png(s, f).exists()), reverse=True); have, want = sum(n.values()), sum(map(len, ALL.values())); now = time.time(); last = [x for x in new if x > max(now - 900, T0)]
    rate = len(last) / max(60.0, now - max(T0, now - 900)) * 3600 if len(last) > 3 else 0; eta = f", at {rate:.0f} an hour the last one comes at {clock(now + (want - have) / rate * 3600)}" if rate and have < want else ""
    t = [f"{clock()}  {have} of {want} pictures{eta}   {word}", "   ".join(f"{s} {n[s]}/{len(F)}" for s, F in ALL.items()), "", *(f"  {k}: {v}" for k, v in sorted(live.items()) if v != "in line"), f"  in line: {sum(v == 'in line' for v in live.values())}", "", *(["trouble:"] + [f"  {q}" for q in trouble[-12:]] if trouble else ["no trouble"])]
    (O / "status.part").write_text("\n".join(t) + "\n"); os.replace(O / "status.part", O / "status.txt")
for s in ALL: (O / s / "raw").mkdir(parents=True, exist_ok=True); (O / s / "png").mkdir(parents=True, exist_ok=True)
note(f"{sum(map(len, ALL.values()))} pictures in {len(jobs)} jobs, {a.w} wide, {a.samples} samples, step {a.step}"); done = {s: finish(s) for s in ALL}; slots = threading.Semaphore(a.slots); T = [threading.Thread(target=turn, args=j, daemon=True) for j in jobs]
for t in T: t.start(); time.sleep(.05)
while any(t.is_alive() for t in T): status(); time.sleep(10)
left = [(s, f) for s, F in ALL.items() for f in F if not made(s, f)]
if left:
    for q in done.values(): q.terminate()
    note(f"stopped: {len(left)} pictures could not be made, first {left[:6]}", bad=True); status("STOPPED"); sys.exit(1)
while any(q.poll() is None for q in done.values()): status("finishing"); time.sleep(3)
lone = [(s, f) for s, F in ALL.items() for f in F if not png(s, f).exists()]
if lone: note(f"stopped: {len(lone)} pictures could not be finished, first {lone[:6]}", bad=True); status("STOPPED"); sys.exit(1)
if a.step > 1 or set(ALL) != set(SECTIONS): note("a part of the film only, nothing to join"); status("DONE, a part only"); sys.exit()
status("joining"); q = subprocess.run([*CPU, sys.executable, "take/join.py", a.out, "--again", *FPS], capture_output=True, text=True); note(q.stdout.strip(), q.stderr.strip()[-600:], bad=q.returncode != 0)
if q.returncode: status("STOPPED"); sys.exit(1)
if not pathlib.Path(a.sound).exists(): note(f"no sound at {a.sound}: the film stays silent", bad=True)
q = subprocess.run([*CPU, sys.executable, "tools/join.py", f"{a.out}/png", a.sound if pathlib.Path(a.sound).exists() else "none", f"{a.out}/{a.mp4}", "--fps", str(a.fps), "--frames", str(FRAMES)], capture_output=True, text=True); note(q.stdout.strip(), q.stderr.strip()[-600:], bad=q.returncode != 0)
if q.returncode: status("STOPPED"); sys.exit(1)
if a.copy: d = pathlib.Path(a.copy); d.mkdir(parents=True, exist_ok=True); shutil.copyfile(O / a.mp4, d / f".{a.mp4}"); os.replace(d / f".{a.mp4}", d / a.mp4); note("copied to", d / a.mp4)
note(f"DONE after {(time.time() - T0) / 60:.0f} min"); status("DONE")
