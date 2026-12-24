# free main memory in GB, counted like the shared tool `gpu` (group limit, clean file cache counts half)
a = next(int(l.split()[1]) for l in open("/proc/meminfo") if l.startswith("MemAvailable")) / 1048576
try:
    g = "/sys/fs/cgroup/memory."; s = dict(l.split() for l in open(g + "stat")); clean = int(s["file"]) - int(s["file_dirty"]) - int(s["shmem"])
    a = min(a, (int(open(g + "max").read()) - int(open(g + "current").read()) + max(0, clean) / 2) / 2**30)
except (OSError, ValueError, KeyError): pass
print(int(a))
