"""prints how much card memory this very run takes at most (import it before drawing)"""
import os, sys, threading, subprocess, time, atexit
TOP = [0]
def _w():
    while True:
        try: q = subprocess.run(["nvidia-smi", "--query-compute-apps=pid,used_memory", "--format=csv,noheader,nounits"], capture_output=True, text=True).stdout; TOP[0] = max(TOP + [int(l.split(",")[1]) for l in q.splitlines() if l.split(",")[0].strip() == str(os.getpid())])
        except Exception: pass
        time.sleep(1.5)
if not os.environ.get("CPU"): threading.Thread(target=_w, daemon=True).start(); atexit.register(lambda: print(f"CARD MEMORY {TOP[0]} MB", flush=True))
