"""soft/post_par.py <zone> [processes] [threads each]: the same result as post.py for one zone, but the times are shared between many processes. For machines where torch has no card.
SOFT=/dev/shm/crash_soft/f py/bin/python soft/post_par.py rubber 32 4"""
import os, sys, time, mmap
os.environ['DEV'] = 'cpu'; os.environ['OMP_NUM_THREADS'] = '1'
import torch; torch.set_num_threads(1)                  # one thread until the processes have split, otherwise they hang
ZONE = sys.argv[1]; NP = int(sys.argv[2]) if len(sys.argv) > 2 else 32; TH = int(sys.argv[3]) if len(sys.argv) > 3 else 4
sys.argv = sys.argv[:1]; src = open('/work/crash/soft/post.py').read(); exec(compile(src[:src.index("if '--rubber' not in sys.argv")], 'post.py', 'exec'))
def share(shape, dt): return np.frombuffer(mmap.mmap(-1, int(np.prod(shape)) * np.dtype(dt).itemsize), dt).reshape(shape)
def par(z, T, fn):
    global tt
    m = M(z); n = m.n; P = share((len(T), n, 3), np.float32); E = share((len(T), n), np.uint8); t0 = time.time(); kids = []
    for k in range(NP):
        if (p := os.fork()) == 0:
            try:
                torch.set_num_threads(TH)
                for i in range(k, len(T), NP): a = fn(m, float(T[i])); P[i] = a.cpu().numpy(); E[i] = (m.strain(a) * 255).clamp(0, 255).byte().cpu().numpy(); print(f'{z} {i} {time.time() - t0:.0f}s', flush=True)
                os._exit(0)
            except BaseException as e: print('FAILED', k, repr(e), flush=True); os._exit(1)
        kids.append(p)
    bad = [p for p in kids if os.waitpid(p, 0)[1]]; print(z, 'all times done', round(time.time() - t0), 's, failed', len(bad), flush=True)
    if bad: sys.exit(1)
    torch.set_num_threads(16); at = {round(float(t), 6): i for i, t in enumerate(T)}; keep = m.strain
    class Got:                                          # stands in for the finished times inside post.write
        def __getattr__(s, k): return getattr(m, k)
    def done(_, t): i = at[round(t, 6)]; m.strain = lambda p: torch.tensor(E[i].astype(np.float32) / 255. + 1e-4); return torch.tensor(P[i])
    old = globals()['M']; globals()['M'] = lambda zz: m
    try: write(z, T, done)
    finally: globals()['M'] = old; m.strain = keep
par(ZONE, TB if ZONE == 'butter' else TR, butter if ZONE == 'butter' else rubber)
