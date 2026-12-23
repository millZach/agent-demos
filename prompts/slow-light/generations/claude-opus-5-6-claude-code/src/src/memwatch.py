"""Says when the memory of this program grows, and by how much, next to the renderer's own messages (SL_LOG=1 in front of tools/blend.py turns those on)."""
import os, threading, time
def gb():
    try: return int(open("/proc/self/statm").read().split()[1]) * 4096 / 1e9
    except OSError: return 0.0
def start(step=.35, every=.05):
    t0 = time.time(); last = [gb()]
    def run():
        while True:
            g = gb()
            if abs(g - last[0]) >= step: print(f"[mem] {time.time() - t0:7.2f} s  {last[0]:5.2f} -> {g:5.2f} GB", flush=True); last[0] = g
            time.sleep(every)
    threading.Thread(target=run, daemon=True).start()
