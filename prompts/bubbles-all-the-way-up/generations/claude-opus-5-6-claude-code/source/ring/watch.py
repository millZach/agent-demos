"""how much card memory this very run takes at most; place.py starts it with mem=1"""
import atexit, os, subprocess, threading, time
TOP = [0]
def _w():
    while True:
        try: TOP[0] = max(TOP + [int(l.split(",")[1]) for l in subprocess.run(["nvidia-smi", "--query-compute-apps=pid,used_memory", "--format=csv,noheader,nounits"], capture_output=True, text=True).stdout.splitlines() if l.split(",")[0].strip() == str(os.getpid())])
        except Exception: pass
        time.sleep(1.)
def start(): threading.Thread(target=_w, daemon=True).start(); atexit.register(lambda: print(f"CARD MEMORY {TOP[0]} MB", flush=True))
