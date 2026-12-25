"""python3 -B v4/final.py N : the final film, 2560x1440, 60 a second, exposure 1/60 s as in the preview. N jobs side by side.
forest 0..2365 -> v4/fv (%04d), new world: film camera 96..995 -> utopia/fv, round 0..192 -> utopia/fvr (%05d, film picture = 2424 + number). A job that dies or leaves gaps is started again (at most 5 times). Can be started again at any time when it does not run any more."""
import os, subprocess, sys, threading, time, queue
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); N = int(sys.argv[1]); G = "v4/fvlog/"; [os.makedirs(d, exist_ok=True) for d in (G, "v4/fv", "utopia/fv", "utopia/fvr")]; LOG = open(G + "final.log", "a", buffering=1); lock = threading.Lock()
def say(*x):
    with lock: print(time.strftime("%T"), *x, file=LOG)
ENV = dict(os.environ, STATE="film", MOOD="gold", FPS="60", BLUR="1", SHUT="1.0", QUAL="97", KEEP="0", STEP="2")
name = lambda k, i: f"v4/fv/{i:04d}.jpg" if k == "f" else f"utopia/{'fv' if k == 'v' else 'fvr'}/{i:05d}.jpg"
there = lambda p: os.path.exists(p) and os.path.getsize(p) > 0
J = []
for o in (0, 1):          # first every even picture of the whole film (a complete film at 30 a second), then the odd ones
    J += [("r", 134 + o - 2 * o, 192, 4800), ("r", o, 132, 3200)]; F = [("f", a + o, min(a + 51, 2365), 0) for a in range(0, 2366, 52)]; V = [("v", a + o, min(a + 59, 995), 0) for a in range(96, 996, 60)]
    F = F[len(F) // 2:] + F[:len(F) // 2]          # black hole first, then the beginning
    while F or V: J += F[:3]; F = F[3:]; J += V[:1]; V = V[1:]
Q = queue.Queue(); [Q.put((j, 1)) for j in J]; left = [len(J)]
def work():
    while left[0] > 0:
        try: (k, a, b, R), n = Q.get(timeout=5)
        except queue.Empty: continue
        m = [i for i in range(a, b + 1, 2) if not there(name(k, i))]
        if m:
            for i in m:
                try: os.remove(name(k, i) + ".mine")
                except FileNotFoundError: pass
            if k == "f": c = f"blender -b --factory-startup -t 8 --python-exit-code 3 -P v4/forest.py -- --shot hole --res 2560x1440 --spp 64 --out v4/fv/ --frames {','.join(map(str, m))}"; d = "."; e = ENV
            else: c = f"blender -b --factory-startup -t 12 --python-exit-code 3 -P utopia.py -- --frames {m[0]}-{m[-1]} --fps 60 --blur 1.0 " + (f"--fisheye 230 --res {R}x{R} --out fvr/" if k == "r" else "--res 2560x1440 --out fv/") + " --spp 64"; d = "utopia"; e = dict(ENV, KEEP="1" if k == "v" else "0")
            f = f"{G}{k}_{a}_{n}.txt"; t0 = time.time(); p = subprocess.Popen(c.split(), cwd=d, env=e, stdout=open(f, "w"), stderr=subprocess.STDOUT, start_new_session=True)
            while p.poll() is None:
                time.sleep(2)
                if time.time() - os.path.getmtime(f) > 900 and os.path.getsize(f) > 200: say("HANGS", f, "stopped"); os.killpg(p.pid, 15); time.sleep(5)
            m2 = [i for i in m if not there(name(k, i))]; s = open(f, errors="replace").read()
            if m2:
                w = [l[-110:] for l in s.splitlines() if "ERROR" in l or "Error" in l][:1]; say("DIED" if n < 5 else "GIVEN UP", k, a, "try", n, "missing", len(m2), w)
                if n < 5: Q.put(((k, a, b, R), n + 1)); continue
            else: say("done", k, a, b, round(time.time() - t0), "s")
        with lock: left[0] -= 1
say("start", len(J), "jobs,", N, "side by side"); T = [threading.Thread(target=work) for _ in range(N)]; [t.start() for t in T]; [t.join() for t in T]; say("ALL JOBS ENDED")
