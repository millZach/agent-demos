"""Our calls in the machine's queue, oldest first, in one quick look:  python3 tools/line.py [text that must be in it]     seconds since the call, RUNS or waits, what"""
import os, sys, time
want = sys.argv[1] if len(sys.argv) > 1 else ""; boot = next(int(x.split()[1]) for x in open("/proc/stat") if x.startswith("btime")); up = time.time() - boot; tick = os.sysconf("SC_CLK_TCK"); calls, blender = {}, set()
for p in os.listdir("/proc"):
    if not p.isdigit(): continue
    try:
        st = open(f"/proc/{p}/stat").read(); name = st[st.index("(") + 1:st.rindex(")")]; f = st[st.rindex(")") + 2:].split()
        if name == "blender": blender.add(int(f[1])); continue
        if name != "gpu": continue
        env = open(f"/proc/{p}/environ", "rb").read()
        if b"WHO=wideopen" not in env: continue
        calls[int(p)] = (up - int(f[19]) / tick, open(f"/proc/{p}/cmdline", "rb").read().replace(b"\0", b" ").decode(errors="replace").split("exit-code 3 -P ")[-1], int(f[1]))
    except (OSError, ValueError): continue
rows = sorted(((a, p, c) for p, (a, c, pp) in calls.items() if pp not in calls), reverse=True); n = [0, 0]
for a, p, c in rows:
    r = p in blender; n[r] += 1
    if want in c: print(f"{a:6.0f} s  {'RUNS ' if r else 'waits'}  {c[:110]}")
print(f"{n[1]} run, {n[0]} wait")
