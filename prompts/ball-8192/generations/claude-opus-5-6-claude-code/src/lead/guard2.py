"""guard2.py : while fin2.sh runs: a drawing program that reported a memory error draws only black pictures from then on. It is ended by its own number (pic.sh starts a fresh one) and its black pictures are thrown away."""
import os, re, glob, time, signal, subprocess, cv2
D = '/root/work/ball/shots/final2/'; seen = {}; say = lambda *a: print(time.strftime('%T'), *a, flush=True); say('guard on')
def procs(key): return [int(l.split()[0]) for l in subprocess.run(['pgrep', '-af', key], capture_output=True, text=True).stdout.splitlines()]
while procs('^bash fin2.sh'):
    for l in glob.glob(D + 'log_*_*.txt'):
        t = open(l, errors='replace').read(); n = len(re.findall(r'[Oo]ut of memory|[Ii]llegal (memory )?address|CUDA error', t))
        if n <= seen.get(l, 0): continue
        seen[l] = n; m = re.fullmatch(r'log_(\d+)_(\d+)\.txt', os.path.basename(l)); a, b = int(m[1]), int(m[2]); say('memory error in', os.path.basename(l))
        for p in procs(f'^/[^ ]*blender .*run=t8 frames={a}:{b} out=/root/work/ball/shots/final2 '): os.kill(p, signal.SIGTERM); say('ended', p)
        time.sleep(3)
        for f in range(a, b):
            i = cv2.imread(f'{D}{f:05d}.png', cv2.IMREAD_REDUCED_COLOR_8) if os.path.exists(f'{D}{f:05d}.png') else None
            if i is not None and i.mean() < 15: os.remove(f'{D}{f:05d}.png'); say('black picture thrown away', f)
    time.sleep(15)
say('guard off, drawing has ended')
