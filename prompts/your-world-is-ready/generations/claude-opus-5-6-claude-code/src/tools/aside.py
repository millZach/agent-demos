"""aside.py  (on the machine)   sets jobs of the gate aside and puts them back in line later, exactly as they were started

    python3 tools/aside.py stop <number of ./W> [...]     writes cache/lead/aside/<number>.sh (command, folder, settings, log file) and stops the job
    python3 tools/aside.py list                           what is set aside
    python3 tools/aside.py back [<number> ...]            starts them again (all, in the old order) at the end of the line
"""
import glob, os, re, shlex, signal, subprocess, sys, time
D = "/root/worlds/cache/lead/aside"
os.makedirs(D, exist_ok=True)
names = {"PEOPLE_VIEW", "A", "WORLDS_CLIPS", "PLANCK"}
for f in glob.glob("/root/worlds/src/*/*.py") + glob.glob("/root/worlds/cache/*/dev/src/*/*.py"):
    names |= set(re.findall(r"environ(?:\.get\(|\[)[\"']([A-Z_0-9]+)", open(f, errors="replace").read()))
names -= {"PATH", "HOME", "W_FIRST"}


def age(p):
    return int(subprocess.run(["ps", "-o", "etimes=", "-p", str(p)], capture_output=True, text=True).stdout or 0)


what = sys.argv[1] if len(sys.argv) > 1 else "list"
if what == "stop":
    for p in sorted(sys.argv[2:], key=lambda q: -age(q)):
        try:
            c = [x for x in open(f"/proc/{p}/cmdline").read().split("\0") if x]
        except OSError:
            print(p, "is gone"); continue
        if len(c) < 2 or not (c[1].endswith("/W") or c[1].endswith("W.py")):
            print(p, "is not a ./W job, left alone:", " ".join(c)[:90]); continue
        env = dict(x.split("=", 1) for x in open(f"/proc/{p}/environ").read().split("\0") if "=" in x)
        out = os.readlink(f"/proc/{p}/fd/1"); cwd = os.readlink(f"/proc/{p}/cwd")
        out = out if out.startswith("/") and not out.startswith("/dev") and "(deleted)" not in out else f"{D}/{p}.log"
        s = " ".join([f"{k}={shlex.quote(env[k])}" for k in sorted(names) if k in env] + ["setsid nohup"] + [shlex.quote(x) for x in c[1:]])
        n = f"{D}/{int(time.time()) - age(p):011d}_{p}.sh"
        open(n, "w").write(f"cd {shlex.quote(cwd)}\n{s} >> {shlex.quote(out)} 2>&1 < /dev/null &\n")
        os.kill(int(p), signal.SIGTERM)
        print("set aside", p, s[:150])
elif what == "back":
    for n in sorted(glob.glob(D + "/*.sh")):
        if len(sys.argv) > 2 and not any(n.endswith(f"_{q}.sh") for q in sys.argv[2:]):
            continue
        subprocess.run(["bash", n]); os.rename(n, n[:-3] + ".done"); print("back in line:", open(n[:-3] + ".done").read().splitlines()[1][:150]); time.sleep(.3)
else:
    for n in sorted(glob.glob(D + "/*.sh")):
        print(n.split("_")[-1][:-3], open(n).read().splitlines()[1][:170])
