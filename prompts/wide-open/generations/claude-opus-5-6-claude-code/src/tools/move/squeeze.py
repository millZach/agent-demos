"""Lossless packing for assets that must go through a slow line: float and index arrays get much smaller when neighbours are subtracted and the four bytes of each number are sorted before zstd.
  Laptop (Python 3.14):   python tools/move/squeeze.py pack FOLDER_WITH_THE_11_PARTS OUT_FOLDER        writes A1.wo, A2.wo, B.wo, C.wo, D.wo and md5.txt (the newest code comes from the laptop, everything else from the parts)
  Farm:                   PYTHON tools/move/squeeze.py unpack A1.wo /root/work/wideopen [processes]     (PYTHON = Blender's own, it has numpy and zstandard); checks every file by md5, keeps its date, skips what is there already
A .wo file: 8 bytes WOPACK01, 8 bytes length of the list, the list (json, zstd), then the blocks. Filters of a block: 0 none, 1 bytes sorted, k > 0: difference to the number k places before, then sorted; r > 0: first the difference to the data r numbers before it in the same file (last pose, last frame). Second number of a block: 1 = numbers of four bytes, 2 = of two bytes (the man's performance, face/man.py), at any place in the file."""
import hashlib, io, json, os, re, struct, sys, time, zipfile
import numpy as np
try:
    from compression import zstd
    squeeze = lambda b, l: zstd.compress(b, l); loose = zstd.decompress
except ImportError:
    import zstandard
    squeeze = lambda b, l: zstandard.ZstdCompressor(level=l).compress(b); loose = lambda b: zstandard.ZstdDecompressor().decompress(b)
B = 1 << 20; ONE = np.uint32(1); SGN = np.uint32(31); ZERO = np.uint32(0)


def code(w, i, n, k, r):
    """words i to i + n of w, filtered"""
    q = w[i:i + n]
    if r: q = q - w[i - r:i - r + n]
    if k: d = q.copy(); d[k:] -= q[:-k]; q = (d << ONE) ^ (ZERO - (d >> SGN))
    return q.view(np.uint8).reshape(-1, 4).T.tobytes()


def decode(b, w, i, n, k, r):
    q = np.frombuffer(b, np.uint8).reshape(4, n).T.copy().view(np.uint32).ravel()
    if k:
        q = (q >> ONE) ^ (ZERO - (q & ONE)); m = -(-n // k) * k; d = np.zeros(m, np.uint32); d[:n] = q; q = np.cumsum(d.reshape(-1, k), axis=0, dtype=np.uint32).ravel()[:n]
    if not r: w[i:i + n] = q; return
    for s in range(0, n, r): m = min(r, n - s); w[i + s:i + s + m] = q[s:s + m] + w[i + s - r:i + s - r + m]                             # the reference may lie in this very block


def two(raw):
    """a .npz as np.savez writes it: where its arrays of two-byte whole numbers (frames, points, 3) lie: list of (first byte, bytes, numbers in one frame)"""
    out = []
    for i in zipfile.ZipFile(io.BytesIO(raw)).infolist():
        n, e = struct.unpack("<HH", raw[i.header_offset + 26:i.header_offset + 30]); o = i.header_offset + 30 + n + e
        if i.compress_type or raw[o:o + 6] != b"\x93NUMPY": continue
        f = io.BytesIO(raw[o:o + 4096]); v = np.lib.format.read_magic(f); q, _, t = (np.lib.format.read_array_header_1_0 if v == (1, 0) else np.lib.format.read_array_header_2_0)(f)
        if t == np.int16 and len(q) == 3 and np.prod(q) > 100000: out.append((o + f.tell(), int(np.prod(q)) * 2, int(q[1] * q[2])))
    return sorted(out)


def code2(raw, i, n, k, r):
    q = np.frombuffer(raw, np.uint16, n // 2, i).copy()
    if r: q -= np.frombuffer(raw, np.uint16, n // 2, i - 2 * r)
    d = q.copy(); d[k:] -= q[:-k]; x = d.view(np.int16); return ((x << 1) ^ (x >> 15)).view(np.uint8).reshape(-1, 2).T.tobytes()


def decode2(b, a, i, n, k, r):
    q = np.frombuffer(b, np.uint8).reshape(2, n // 2).T.copy().view(np.uint16).ravel(); q = (q >> np.uint16(1)) ^ (np.uint16(0) - (q & np.uint16(1))); q = np.cumsum(q.reshape(-1, k), axis=0, dtype=np.uint16).ravel()
    if r: q = q.reshape(-1, r); q[0] += np.frombuffer(a[i - 2 * r:i].tobytes(), np.uint16); q = np.cumsum(q, axis=0, dtype=np.uint16).ravel()
    a[i:i + n] = q.view(np.uint8)


def far(name, a):
    """how many numbers lie between a moment and the one before it: rows of a .npy, equal arrays one after the other in a .blend. List of (first number, last number, distance)"""
    out = []
    if name.endswith(".npy") and a[:6].tobytes() == b"\x93NUMPY":
        f = io.BytesIO(a[:4096].tobytes()); v = np.lib.format.read_magic(f); s, _, t = (np.lib.format.read_array_header_1_0 if v == (1, 0) else np.lib.format.read_array_header_2_0)(f); h = f.tell()
        if t == np.float32 and len(s) > 1 and np.prod(s[1:]) > 2000: out.append((h // 4, len(a) // 4, int(np.prod(s[1:]))))
    elif name.endswith(".blend") and a[:7].tobytes() == b"BLENDER":
        b = a.tobytes(); new = b[7:9].isdigit() and b[9:10] == b"-"; p = int(b[7:9]) if new else 12; last = {}
        while p + 32 <= len(b):
            if new: old, n = struct.unpack_from("<QQ", b, p + 8); e = p + 32
            else: n = struct.unpack_from("<I", b, p + 4)[0]; e = p + 24
            if b[p:p + 4] == b"ENDB" or e + n > len(b): break
            if n >= 200000:
                if n in last and (e - last[n]) % 4 == 0 and e % 4 == 0: out.append((e // 4, (e + n) // 4, (e - last[n]) // 4))
                last[n] = e
            p = e + n
    return out


def shrink(x):
    """one file -> (entry, blocks)"""
    name, raw, mt, level = x
    if isinstance(raw, tuple):
        parts, off, size = raw; b = b""
        while len(b) < size:
            k, o = divmod(off + len(b), 1048576000)
            with open(parts[k], "rb") as f: f.seek(o); b += f.read(min(size - len(b), 1048576000 - o))
        raw = b
    if name.endswith(".blend") and raw[:4] == b"\x28\xb5\x2f\xfd": raw = loose(raw)                                              # Blender packed this one itself: opened it gets smaller with our filters, and for Blender it is the same file
    a = np.frombuffer(raw, np.uint8); e = dict(n=name, s=len(a), t=mt, h=hashlib.md5(raw).hexdigest(), b=[]); out = []; w = np.frombuffer(raw[:len(a) // 4 * 4], np.uint32); R = far(name, a) if len(a) > 400000 else []
    small = len(raw) < 200000 or name.endswith((".png", ".exr", ".jpg"))
    if name.startswith("out/face/man_"):                                                                                           # his performance: difference to the picture before and to the point before
        at = 0
        def put(z, *q): out.append(squeeze(z, 12)); e["b"].append([len(out[-1]), *q])
        for o, n, r in two(raw) + [(len(raw), 0, 0)]:
            for i in range(at, o, B): c = raw[i:min(i + B, o)]; put(c, len(c), 0, 0, 0)
            if n: put(code2(raw, o, 2 * r, 3, 0), 2 * r, 2, 3, 0); step = max(1, 2 * B // (2 * r)) * 2 * r; [put(code2(raw, i, min(step, o + n - i), 3, r), min(step, o + n - i), 2, 3, r) for i in range(o + 2 * r, o + n, step)]
            at = o + n
        return e, out
    for i in range(0, len(a), B):
        c = raw[i:i + B]
        if small or len(c) < B: out.append(squeeze(c, level)); e["b"].append([len(out[-1]), len(c), 0, 0, 0]); continue
        j, n = i // 4, B // 4; t = n // 2 - 8192; T = 24576; tries = [(0, 0, 0), (1, 0, 0), (1, 1, 0), (1, 3, 0), (1, 2, 0)]                     # tried on a piece from the middle
        r = next((r for a0, a1, r in R if a0 <= j and j + n <= a1 or a0 <= j + n // 2 < a1 and j - r >= 0), 0)
        if r and j - r >= 0: tries += [(1, 0, r), (1, 3, r), (1, 1, r)]
        best = min(tries, key=lambda q: len(squeeze(code(w, j + t, T, q[1], q[2]) if q[0] else c[t * 4:(t + T) * 4], 1))); z = squeeze(code(w, j, n, best[1], best[2]) if best[0] else c, level); out.append(z); e["b"].append([len(z), len(c), *best])
    return e, out


def restore(x):
    pack, off, e, to = x; p = f"{to}/{e['n']}"
    if os.path.exists(p) and os.path.getsize(p) == e["s"] and hashlib.md5(open(p, "rb").read()).hexdigest() == e["h"]: return e["n"], "there", 0
    a = np.empty(e["s"] + 3 & ~3, np.uint8); w = a.view(np.uint32); i = 0
    with open(pack, "rb") as f:
        f.seek(off)
        for z, n, s, k, r in e["b"]:
            b = loose(f.read(z))
            if s == 1: decode(b, w, i // 4, n // 4, k, r)
            elif s == 2: decode2(b, a, i, n, k, r)
            else: a[i:i + n] = np.frombuffer(b, np.uint8)
            i += n
    b = a[:e["s"]].tobytes()
    if hashlib.md5(b).hexdigest() != e["h"]: return e["n"], "WRONG", 0
    os.makedirs(os.path.dirname(p), exist_ok=True); t = f"{p}.{os.getpid()}.new"
    with open(t, "wb") as f: f.write(b)
    os.chmod(t, 0o755 if p.endswith((".sh", ".py")) or "." not in os.path.basename(p) else 0o644); os.utime(t, (e["t"], e["t"])); os.replace(t, p); return e["n"], "new", e["s"]


CODE = {".py", ".json", ".md", ".txt", ".csv", ".osl", ".glsl", ".sh", ""}
NEVER = re.compile(r"^(folk/cache/|people/cache/|music/|old/|review/|out/|look/|logs/|assets/bloom_1730|assets/face_stranger(_far)?_ready|assets/\.|assets/people\.blend|assets/folk_(us14_wave|us30_open)|space/tex/new/|tex/worlds/pano|tex/worlds/soft|README)")
GROUP = [("A1", r"butterfly/tex/(atlas_1k|deep_)|assets/(maloca|maloca_rough|river|hands|butterfly|bloom|face_stranger|people_\d_sit)\.blend|assets/people_ready|space/tex/|bloom/tex/|tex/worlds/petal|assets/time/(lotus|sky)"), ("A2", r"assets/people_"), ("B", r"assets/(face_|eye_window)"), ("C", r"assets/|tex/|worlds/|worlds2/|time/|people/tex/"), ("D", r"")]


def pack(parts, to):
    import tarfile
    from multiprocessing import Pool
    here = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); os.makedirs(to, exist_ok=True); P = sorted(f"{parts}/{f}" for f in os.listdir(parts) if re.search(r"part-\d\d$", f)); assert len(P) == 11, f"{len(P)} parts"; t0 = time.time(); jobs = {g: [] for g, _ in GROUP}; mine = set()
    for root, ds, fs in os.walk(here):
        r = os.path.relpath(root, here).replace("\\", "/"); r = "" if r == "." else r + "/"; ds[:] = [d for d in ds if d not in ("__pycache__", ".git") and not (r == "" and d in ("out", "look", "logs", "old", "review")) and not (r == "music/" and d != "mix")]
        for f in fs:
            e = os.path.splitext(f)[1]; n = r + f; p = f"{root}/{f}"
            if n not in ("people/ref_sit.npz", "music/mix/wide-open_D46.wav", "tex/worlds/cover_join.npy") and (e not in CODE or os.path.getsize(p) > 3e6 or r == "music/mix/") or n.startswith("tex/worlds/pano"): continue
            b = open(p, "rb").read(); b = b.replace(b"\r\n", b"\n") if e in ("", ".sh") else b; mine.add(n); jobs["C" if n.endswith(".wav") else "A1"].append((n, b, int(os.path.getmtime(p)), 12))
    for f, g in (("man_sit", "A1"), ("palm", "A1"), ("man_late", "A2")): p = f"{here}/out/face/{f}.npz"; jobs[g].append((f"out/face/{f}.npz", open(p, "rb").read(), int(os.path.getmtime(p)), 12))       # baked by face/man.py, sleeve.py, palm.py; the picture needs them

    class J(io.RawIOBase):
        p = 0; f = [open(x, "rb") for x in P]
        def readable(s): return True
        def seekable(s): return True
        def seek(s, o, how=0): s.p = o if how == 0 else s.p + o; return s.p
        def tell(s): return s.p
        def readinto(s, b):
            k, o = divmod(s.p, 1048576000)
            if k >= len(s.f): return 0
            s.f[k].seek(o); n = s.f[k].readinto(memoryview(b)[:min(len(b), 1048576000 - o)]); s.p += n; return n
    left = 0
    for m in tarfile.open(fileobj=io.BufferedReader(J(), 1 << 16), mode="r:"):
        n = m.name[9:]
        if not m.isfile() or n in mine or "__pycache__" in n: continue
        if NEVER.match(n): left += m.size; continue
        g = next(g for g, q in GROUP if re.match(q, n)); jobs[g].append((n, (P, m.offset_data, m.size), int(m.mtime), 9))
    print(len(mine), "files from the laptop;", f"left out {left / 1e9:.2f} GB;", "; ".join(f"{g} {len(j)} files {sum(len(x[1]) if isinstance(x[1], bytes) else x[1][2] for x in j) / 1e9:.2f} GB" for g, j in jobs.items()), flush=True); sums = []
    with Pool(4) as pool:
        for g, _ in GROUP:
            L, tmp = [], f"{to}/.{g}.body"; raw = 0
            with open(tmp, "wb") as f:
                for e, out in pool.imap(shrink, jobs[g], chunksize=1):
                    L.append(e); [f.write(z) for z in out]; raw += e["s"]
            q = squeeze(json.dumps(L).encode(), 19); h = hashlib.md5()
            with open(f"{to}/.{g}.new", "wb") as f, open(tmp, "rb") as s:
                for b in (b"WOPACK01" + struct.pack("<Q", len(q)) + q, *iter(lambda: s.read(8 << 20), b"")): f.write(b); h.update(b)
            os.remove(tmp); os.replace(f"{to}/.{g}.new", f"{to}/{g}.wo"); sums.append(f"{h.hexdigest()}  {g}.wo\n"); z = os.path.getsize(f"{to}/{g}.wo"); print(f"{g}.wo {len(L)} files, {raw / 1e9:.2f} GB packed into {z / 1e9:.3f} GB ({z / raw:.2f}), {time.time() - t0:.0f} s", flush=True)
    open(f"{to}/md5.txt", "w", newline="\n").writelines(sums); print("PACKED", round(time.time() - t0), "s")


def unpack(f, to, n):
    from multiprocessing import get_context
    t0 = time.time(); s = open(f, "rb"); assert s.read(8) == b"WOPACK01", "not such a file"; z = struct.unpack("<Q", s.read(8))[0]; L = json.loads(loose(s.read(z))); off = 16 + z; J = []
    for e in L: J.append((f, off, e, to)); off += sum(b[0] for b in e["b"])
    J.sort(key=lambda x: -x[2]["s"])
    with get_context("fork" if sys.platform != "win32" else "spawn").Pool(n) as pool: R = list(pool.imap_unordered(restore, J, chunksize=1))
    bad = [r[0] for r in R if r[1] == "WRONG"]; print(f"{os.path.basename(f)}: {sum(r[1] == 'new' for r in R)} files written ({sum(r[2] for r in R) / 1e9:.2f} GB), {sum(r[1] == 'there' for r in R)} were there, {len(bad)} WRONG {bad[:5]}, {time.time() - t0:.0f} s", flush=True); return bool(bad)


if __name__ == "__main__":
    a = sys.argv[1:]; sys.exit(pack(a[1], a[2]) if a[0] == "pack" else unpack(a[1], a[2], int(a[3]) if len(a) > 3 else 12))
