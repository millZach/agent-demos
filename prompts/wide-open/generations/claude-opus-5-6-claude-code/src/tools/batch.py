"""Many render jobs on the farm at once. Runs there with the project's Python, no Blender in here:
  py/bin/python tools/batch.py rough  --res 960x540 --spp 24 --step 2 --run 60 --at 6           whole film, every 2nd frame, 6 jobs at a time
  py/bin/python tools/batch.py final  --step 2 --minutes 6.5 --at 14                             even frames first; then --step 2 --odd. Runs get as long as their frames allow
  py/bin/python tools/batch.py final  --step 2 --minutes 6.5 --plan                              only says what it would do and how long that takes
  py/bin/python tools/batch.py final  --part eye --from 3120 --to 3400 --at 8                    one stretch, in FILM frames
Splits the film at the joins (src/film.py) and into runs of --run frames, starts src/render.py for each through the queue, starts a run again (up to 3 times) when it stops early,
and writes logs/<name>/<part>-<first>.log. Frames that exist are skipped by src/render.py, so the same line can simply be given again."""
import argparse, os, re, subprocess, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import film
CUTS = (90, 336, 819, 994, 1276, 1320, 3816, 4010)                                                                       # a run ends where a heavy piece of the room comes or goes (room/scene.py, wanted): the stranger, the butterfly, the people
HERE = "/root/work/wideopen"
p = argparse.ArgumentParser(); p.add_argument("name"); p.add_argument("--res"); p.add_argument("--spp", type=int); p.add_argument("--step", type=int, default=1); p.add_argument("--odd", action="store_true"); p.add_argument("--run", type=int, default=96); p.add_argument("--at", type=int, default=6)
p.add_argument("--from", dest="a", type=int, default=0, help="film frames"); p.add_argument("--to", dest="b", type=int, default=99999); p.add_argument("--part"); p.add_argument("--light", default="", help="parts that stay under 2 GB, comma separated"); p.add_argument("--extra", default="", help="more words for src/render.py"); p.add_argument("--exr", action="store_true")
p.add_argument("--gb", type=float, default=26, help="memory all jobs together may take"); p.add_argument("--minutes", type=float, help="longest run, for the final size: run lengths follow PACE instead of --run"); p.add_argument("--plan", action="store_true"); p.add_argument("--measured", action="store_true", help="run lengths from the seconds the neighbouring pictures really took (logs/<name>), slowest runs first"); p.add_argument("--free", action="store_true", help="leave out pictures that another run of mine draws or waits to draw"); a = p.parse_args()
# for each part (own frames before this one, GB one Blender takes there) and (own frames before this one, seconds a frame at 2560x1440 with 64 samples); LOAD seconds before the first
NEED = dict(room=[(90, 4.6), (336, 8.5), (819, 7.0), (1276, 7.3), (1320, 7.3), (1800, 6.0), (3780, 7.7), (3816, 9.5), (4400, 9.0)], space=[(9999, 4.2)], time=[(9999, 4.6)], worlds=[(2628, 6.3), (9999, 5.0)], eye=[(9999, 3.8)])
PACE = dict(room=[(192, 11), (819, 15), (1276, 17), (1500, 18), (1800, 15), (3604, 90), (3930, 24), (4010, 90), (4400, float(os.environ.get('LAST', 24)))], space=[(9999, 12)], time=[(9999, 6)], worlds=[(2628, 30), (2740, 11), (9999, 19)], eye=[(9999, 17)])
LOAD = 30                                              # the room takes 60 to 100 s


def at(table, f):
    return next(v for e, v in table if f < e)


took = {}
if a.measured:                                         # the newest time of every picture that is there already
    import glob, re
    for q in sorted(glob.glob(f"{HERE}/logs/{a.name}/*.log"), key=os.path.getmtime):
        for m in re.finditer(r"^FRAME (\d+) (?:\(own [\d.]+\) )?([\d.]+) s", open(q, errors="replace").read(), re.M): took[os.path.basename(q).split("-")[0], int(m[1])] = float(m[2])


def cost(part, f):
    """Seconds this picture will take: as long as its neighbours took, else the table."""
    v = [took[part, f + d] for d in (-3, -2, -1, 0, 1, 2, 3) if (part, f + d) in took]; return sum(v) / len(v) if v else at(PACE[part], film.own(part, f))


def taken():
    """(part, frame) of every run of this film that draws or waits right now."""
    s = set()
    for x in os.listdir("/proc"):
        try: c = open(f"/proc/{x}/cmdline").read().split("\0") if x.isdigit() else []
        except OSError: continue
        if "src/render.py" in c and "--" in c:
            i = len(c) - 1 - c[::-1].index("--"); m = re.match(r"(\d+)-(\d+):(\d+)$", c[i + 2])
            if m and f"out/{a.name}/{c[i + 1]}" in c: s |= {(c[i + 1], f) for f in range(int(m[1]), int(m[2]) + 1, int(m[3]))}
    return s


busy = taken() if a.free else set()
final = a.name.startswith("final"); os.makedirs(f"{HERE}/logs/{a.name}", exist_ok=True); jobs = []
for part, f, last in film.PARTS:                       # film frames; the tables above are in the part's own frames
    if a.part and part not in a.part.split(","):
        continue
    e = last + 1; own = lambda x: film.own(part, x); cuts = [c for c in CUTS if own(f) < c < own(last)] if part == "room" else []; cuts = [next(x for x in range(f, e) if own(x) >= c) for c in cuts]
    while f < e:
        n = max(8, int((a.minutes * 60 - LOAD * (2 if part == 'room' else 1)) / at(PACE[part], own(f))) * a.step) if a.minutes else a.run
        if a.measured:
            n, s_ = 0, LOAD * (2 if part == "room" else 1)
            while f + n < e and (s_ < (a.minutes or 6) * 60 or n < 2 * a.step): s_ += cost(part, f + n) / a.step; n += 1
        g = min([f + n, e] + [c for c in cuts if f < c < f + n]); lo, hi = max(f, a.a), min(g - 1, a.b)
        fr = [x for x in range(lo, hi + 1) if x % a.step == (1 if a.odd else 0) % a.step and (part, x) not in busy]
        if fr:
            jobs.append([part, fr, 0, max(g for n, (e2, g) in enumerate(NEED[part]) if e2 > own(fr[0]) and (NEED[part][n - 1][0] if n else 0) <= own(fr[-1]))])
        f = g
if a.measured: jobs = [j for j in jobs if any(not os.path.exists(f"{HERE}/out/{a.name}/{j[0]}/{f:04d}.exr") for f in j[1])]; jobs.sort(key=lambda j: -sum(cost(j[0], f) for f in j[1]) / len(j[1])); at_ = at; at = lambda t, o: at_(t, o)
if a.plan:
    work = sum(LOAD + sum(at(PACE[j[0]], film.own(j[0], f)) for f in j[1]) for j in jobs)
    for j in jobs:
        print(f"{j[0]:7s} {j[1][0]:4d} to {j[1][-1]:4d}: {len(j[1]):3d} frames, {(LOAD + sum(at(PACE[j[0]], film.own(j[0], f)) for f in j[1])) / 60:.1f} min, {j[3]:.1f} GB")
    print(f"{len(jobs)} runs, {sum(len(j[1]) for j in jobs)} frames, {work / 3600:.1f} slot-hours, {work / 3600 / a.at:.1f} h with {a.at} at a time, largest {max(j[3] for j in jobs)} GB, average {work / max(1, sum(len(j[1]) for j in jobs)):.1f} s a frame"); sys.exit(0)
env = dict(os.environ, WHO=os.environ.get("WHO", "wideopen"), PYTHONUNBUFFERED="1"); live = []; ext = "exr" if final or a.exr else "jpg"; total = sum(len(j[1]) for j in jobs); t0 = time.time(); said = 0


def left(j):
    return [f for f in j[1] if not os.path.exists(f"{HERE}/out/{a.name}/{j[0]}/{f:04d}.{ext}")]


bad = []
while jobs or live:
    jobs = [j for j in jobs if left(j)]
    while jobs and len(live) < a.at:
        room_left = a.gb - sum(x[0][3] for x in live); fits = [j for j in jobs if j[3] <= room_left or not live]
        if not fits:
            break
        j = fits[0]; jobs.remove(j); part, fr, n, _ = j; words = ["tools/b", *(["light"] if part in a.light.split(",") else []), "src/render.py", "--", part, f"{fr[0]}-{fr[-1]}:{a.step}", "--film", "--out", f"out/{a.name}/{part}", *(["--final"] if final else []), *(["--exr"] if a.exr else []), *(["--res", a.res] if a.res else []), *(["--spp", str(a.spp)] if a.spp else []), *a.extra.split()]
        log = open(f"{HERE}/logs/{a.name}/{part}-{fr[0]:04d}.log", "a"); live.append((j, subprocess.Popen(words, cwd=HERE, env=env, stdout=log, stderr=subprocess.STDOUT))); time.sleep(.4)
    time.sleep(1)
    for x in list(live):
        j, q = x
        if q.poll() is None:
            continue
        live.remove(x)
        if left(j):
            said_last = [z for z in open(f"{HERE}/logs/{a.name}/{j[0]}-{j[1][0]:04d}.log", errors="replace").read().splitlines() if z.strip()][-1:]
            j[2] += not (said_last and ("waiting" in said_last[0] or "gpu: line" in said_last[0]))          # put back while it still stood in the line: that was no try
            if j[2] < 3:
                jobs.append(j)
            else:
                bad.append(f"{j[0]} {j[1][0]}"); print(f"GAVE UP {j[0]} from {j[1][0]}: see logs/{a.name}/{j[0]}-{j[1][0]:04d}.log", flush=True)
    if time.time() - said > 60:
        said = time.time(); print(f"{time.strftime('%H:%M')} runs going {len(live)} ({sum(x[0][3] for x in live):.0f} GB), waiting {len(jobs)}, {int(time.time() - t0)} s", flush=True)
for log in sorted(os.listdir(f"{HERE}/logs/{a.name}")):                                              # stand-ins and errors that the parts reported in their newest run
    last = open(f"{HERE}/logs/{a.name}/{log}", errors="replace").read().rsplit("LOADED", 1)[0].rsplit("Blender quit", 1)[-1]
    for x in dict.fromkeys(x for x in last.splitlines() if x.startswith("NOT REAL:")):
        print(f"{log}: {x[:230]}", flush=True)
print(f"BATCH DONE {a.name}: {total} frames asked, {len(bad)} runs given up, {int(time.time() - t0)} s", flush=True)
