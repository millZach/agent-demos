"""front.py WORD ...      on the farm: of my own runs that wait in the machine's line, those with one of the WORDs in their command go first. My other waiting runs pause meanwhile (the line passes over a paused job and keeps its age).
Ends when none with a WORD waits any more, after 15 minutes at the latest, and lets the others go on. Never touches a run that draws, nor another project. A run is only paused while it does not hold the line's own lock."""
import os, signal, sys, time
D = "/root/share/gpu/want"; W = sys.argv[1:]; held = set()


def mine():
    a = []
    for x in os.listdir(D):
        try: t, who = open(f"{D}/{x}").read().split()[:2]; c = open(f"/proc/{x}/cmdline").read().replace("\0", " ")
        except (OSError, ValueError): continue
        if who == "wideopen" and "/gpu " in c: a.append((int(x), any(w in c for w in W)))
    return a


def busy(p):                       # it is just being served: it has the lock file of the line open
    try: return any("/share/gpu/" in os.readlink(f"/proc/{p}/fd/{f}") for f in os.listdir(f"/proc/{p}/fd"))
    except OSError: return True


def go(*_):
    for p in list(held):
        try: os.kill(p, signal.SIGCONT)
        except OSError: pass
        held.discard(p)


signal.signal(signal.SIGTERM, lambda *_: sys.exit(1)); signal.signal(signal.SIGHUP, signal.SIG_IGN); t0 = time.time(); n = 0
try:
    while time.time() - t0 < 900:
        m = mine()
        if not any(f for _, f in m): break
        for p, f in m:
            if f or p in held: continue
            os.kill(p, signal.SIGSTOP); time.sleep(.03)
            if busy(p): os.kill(p, signal.SIGCONT)
            else: held.add(p); n += 1
        time.sleep(1)
finally: go()
print(f"done after {time.time() - t0:.0f} s, {n} runs had paused", flush=True)
