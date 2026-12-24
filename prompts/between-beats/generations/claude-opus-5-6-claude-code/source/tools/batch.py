"""Many render jobs on the farm at once (runs there with the project Python, only the lead starts it):
  py/bin/python tools/batch.py r1 --step 2 --res 1280x720 --spp 24 --at 4                      the whole film for the rough version, every 2nd frame
  py/bin/python tools/batch.py r1 --part blood,cell --from 700 --to 1100 --step 2 ...           one stretch
  py/bin/python tools/batch.py final --final --minutes 6 --at 6 [--plan]                        2560x1440 with 64 samples
Writes out/<name>/<place>/<frame>.exr. Frames that exist are skipped, a job that stops early is started again up to 3 times. Logs in logs/<name>/. The same line can simply be given again."""
import argparse, json, os, subprocess, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import types
sys.modules.setdefault("cv2", types.ModuleType("cv2"))
import film
HERE = "/root/work/beats"
p = argparse.ArgumentParser(); p.add_argument("name"); p.add_argument("--part"); p.add_argument("--only", help="several stretches: 262-284,432-576"); p.add_argument("--from", dest="a", type=int, default=0); p.add_argument("--to", dest="b", type=int, default=2999); p.add_argument("--step", type=int, default=1); p.add_argument("--odd", action="store_true")
p.add_argument("--res", default="1280x720"); p.add_argument("--spp", type=int, default=24); p.add_argument("--final", action="store_true"); p.add_argument("--at", default="2", help="runs at once, or a file with that number in it, read again all the time"); p.add_argument("--run", type=int, default=60); p.add_argument("--minutes", type=float); p.add_argument("--gb", type=float, default=22); p.add_argument("--plan", action="store_true"); p.add_argument("--noblur", action="store_true")
a = p.parse_args(); pace = json.load(open(f"{HERE}/tools/pace.json")) if os.path.exists(f"{HERE}/tools/pace.json") else {}          # place: [GB of one Blender, seconds a picture at 2560x1440 with 64 samples, seconds to load]
spans = [tuple(map(int, r.split("-"))) for r in a.only.split(",")] if a.only else [(a.a, a.b)]; stretches = [(n, max(x, lo), min(y, hi)) for lo, hi in spans for n, x, y in film.PLACES + [("person", film.RETURN, 2999)]]; jobs = []; os.makedirs(f"{HERE}/logs/{a.name}", exist_ok=True); factor = 1 if a.final else (int(a.res.split("x")[0]) / 2560) ** 2 * (a.spp / 64) ** .7
for n, x, y in stretches:
    if a.part and n not in a.part.split(","):
        continue
    gb, sec, load = pace.get(n, [5, 15, 40]); fr = [f for f in range(max(x, a.a), min(y, a.b) + 1) if f % a.step == (a.step // 2 if a.odd else 0)]; k = max(6, int((a.minutes * 60 - load) / (sec * factor + .5))) if a.minutes else a.run
    for i in range(0, len(fr), k):
        jobs.append(dict(part=n, fr=fr[i:i + k], tries=0, gb=gb, sec=load + len(fr[i:i + k]) * sec * factor))
left = lambda j: [f for f in j["fr"] if not os.path.exists(f"{HERE}/out/{a.name}/{j['part']}/{f:04d}.exr")]
total = sum(len(left(j)) for j in jobs)
print(f"{len(jobs)} runs, {total} pictures to do, about {sum(j['sec'] for j in jobs if left(j)) / 3600:.1f} slot-hours", flush=True)
if a.plan:
    [print(j["part"], j["fr"][0], j["fr"][-1], len(j["fr"]), f"{j['sec'] / 60:.1f} min") for j in jobs]; sys.exit()
if a.final:
    jobs.sort(key=lambda j: ("blood", "person", "dna", "cell", "skin", "core", "atom").index(j["part"]))          # the costly places first: if the machine goes early, what is left is light
BUNDLED = os.environ.get("BUNDLED", "").split(",")            # places drawn with the manager's bundle.so (tools/b, BUNDLE=1), for example BUNDLED=dna,cell
at = lambda: int(open(a.at).read()) if os.path.exists(a.at) else int(a.at)
live = []; bad = []; t0 = said = time.time(); jobs = [j for j in jobs if left(j)]
while jobs or live:
    while jobs and len(live) < at():
        fits = [j for j in jobs if j["gb"] + sum(x["gb"] for x, _ in live) <= a.gb or not live]
        if not fits:
            break
        j = fits[0]; jobs.remove(j); todo = left(j)
        if not todo:
            continue
        words = ["tools/b", "src/render.py", "--", j["part"], f"{todo[0]}-{todo[-1]}:{a.step}", "--exr", "--out", f"out/{a.name}/{j['part']}", *(["--final"] if a.final else ["--res", a.res, "--spp", str(a.spp)]), *([] if a.noblur else ["--blur"])]
        log = open(f"{HERE}/logs/{a.name}/{j['part']}-{j['fr'][0]:04d}.log", "a"); live.append((j, subprocess.Popen(words, cwd=HERE, env=dict(os.environ, WHO=f"beats-{j['part']}", BUNDLE="1" if j["part"] in BUNDLED else "0", PYTHONUNBUFFERED="1", PATH=f"{HERE}/tools:" + os.environ["PATH"]), stdout=log, stderr=subprocess.STDOUT))); time.sleep(.3)
    time.sleep(1)
    for x in list(live):
        j, q = x
        if q.poll() is not None:
            live.remove(x)
            if left(j):
                j["tries"] += 1; (jobs.insert(0, j) if j["tries"] < 3 else bad.append(f"{j['part']} {j['fr'][0]}"))
    if time.time() - said > 60:
        said = time.time(); todo = sum(len(left(j)) for j in jobs + [x for x, _ in live]); done = total - todo; print(f"{time.strftime('%H:%M')} {done} of {total} pictures, {len(live)} jobs running, {todo * (said - t0) / max(done, 1) / 60:.0f} min left" if done else f"{time.strftime('%H:%M')} waiting", flush=True)
print("ALL DONE" if not bad else f"GAVE UP: {bad}", f"{(time.time() - t0) / 60:.1f} min", flush=True)
