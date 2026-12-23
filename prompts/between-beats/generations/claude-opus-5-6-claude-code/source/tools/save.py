"""On the machine, beside a long batch: packs finished raw pictures into tars as they come, so that nothing is lost when the machine vanishes (/root/done goes to Drive every minute).
  py/bin/python tools/save.py final /root/done/beats/raw [--gb 1.5] [--wait 60] [--once]      ends by itself when logs/final.log says ALL DONE or GAVE UP
Back again: for t in raw/*.tar; do tar xf $t -C out/final; done"""
import argparse, glob, os, re, tarfile, time
HERE = "/root/work/beats"
p = argparse.ArgumentParser(); p.add_argument("name"); p.add_argument("to"); p.add_argument("--gb", type=float, default=1.5); p.add_argument("--wait", type=float, default=60); p.add_argument("--once", action="store_true"); a = p.parse_args()
src = f"{HERE}/out/{a.name}"; os.makedirs(a.to, exist_ok=True); saved = set()
for t in sorted(glob.glob(f"{a.to}/{a.name}_*.tar")):
    with tarfile.open(t) as f:
        saved |= set(f.getnames())


def fresh():
    r = []
    for d in sorted(os.listdir(src)):
        if d in ("person", "skin", "blood", "cell", "dna", "atom", "core"):
            r += [f"{d}/{n}" for n in sorted(os.listdir(f"{src}/{d}")) if re.fullmatch(r"\d{4}\.exr", n) and f"{d}/{n}" not in saved]
    return r


def pack(names):
    k = 1 + max([int(re.search(r"_(\d+)\.tar$", t).group(1)) for t in glob.glob(f"{a.to}/{a.name}_*.tar")] or [0]); tmp = f"{src}/.pack.tar"; dst = f"{a.to}/{a.name}_{k:02d}.tar"
    with tarfile.open(tmp, "w") as f:
        for n in names:
            f.add(f"{src}/{n}", arcname=n)
    hid = f"{a.to}/.{a.name}_{k:02d}"; os.system(f"cp {tmp} {hid} && mv {hid} {dst} && rm -f {tmp}"); saved.update(names); print(time.strftime("%H:%M"), os.path.basename(dst), len(names), "pictures", f"{os.path.getsize(dst) / 1e9:.2f} GB", flush=True)


while True:
    log = f"{HERE}/logs/{a.name}.log"; end = a.once or (os.path.exists(log) and re.search("ALL DONE|GAVE UP", open(log).read()) is not None); new = fresh(); part = []; size = 0
    for n in new:
        part.append(n); size += os.path.getsize(f"{src}/{n}")
        if size > a.gb * 1e9:
            pack(part); part = []; size = 0
    if end and part:
        pack(part)
    if end:
        print("SAVED", len(saved), "pictures", flush=True); break
    time.sleep(a.wait)
