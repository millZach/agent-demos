"""Writes RGBA pictures as half-float EXR (ZIP), no library needed. write(file, array of height x width x 4)"""
import numpy as np, struct, zlib, os
from concurrent.futures import ThreadPoolExecutor
_pool = ThreadPoolExecutor(8)
def _block(a):
    b = a.tobytes(); v = np.frombuffer(b, np.uint8); u = np.empty_like(v); h = (len(v) + 1) // 2; u[:h], u[h:] = v[0::2], v[1::2]; d = u.astype(np.int16); d[1:] = d[1:] - d[:-1] + 128; z = zlib.compress((d & 255).astype(np.uint8).tobytes(), 3); return z if len(z) < len(b) else b
try:                                                             # the EXR library packs ten times smaller (DWAA, as Blender does); without it we pack ourselves (ZIP)
    import sys; sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "out", "web", "lib")); import OpenEXR
except Exception: OpenEXR = None
def write(file, im):
    if OpenEXR is None or os.environ.get("EXR") == "zip": return write_zip(file, im)
    a = np.ascontiguousarray(np.clip(np.nan_to_num(np.asarray(im, np.float32)), -6e4, 6e4).astype(np.float16)); p = f"{file[:-4]}_{os.getpid()}_part.exr"
    with OpenEXR.File({"compression": OpenEXR.DWAA_COMPRESSION, "type": OpenEXR.scanlineimage}, {"RGBA": a}) as x: x.write(p)
    os.replace(p, file)
def read(file):
    with OpenEXR.File(file) as x: c = x.channels(); return (c["RGBA"].pixels if "RGBA" in c else np.stack([c[k].pixels for k in "RGBA"], 2)).astype(np.float32)
def write_zip(file, im):
    H, W = im.shape[:2]; a = np.clip(np.nan_to_num(np.asarray(im, np.float32)), -6e4, 6e4).astype(np.float16)[:, :, [3, 2, 1, 0]].transpose(0, 2, 1)                       # lines x channels (A B G R) x pixels
    at = lambda n, t, v: n.encode() + b"\0" + t.encode() + b"\0" + struct.pack("<i", len(v)) + v; box = struct.pack("<4i", 0, 0, W - 1, H - 1)
    ch = b"".join(c.encode() + b"\0" + struct.pack("<iB3xii", 1, 0, 1, 1) for c in "ABGR") + b"\0"
    h = struct.pack("<ii", 20000630, 2) + at("channels", "chlist", ch) + at("compression", "compression", b"\3") + at("dataWindow", "box2i", box) + at("displayWindow", "box2i", box) + at("lineOrder", "lineOrder", b"\0") + at("pixelAspectRatio", "float", struct.pack("<f", 1)) + at("screenWindowCenter", "v2f", struct.pack("<2f", 0, 0)) + at("screenWindowWidth", "float", struct.pack("<f", 1)) + b"\0"
    ys = range(0, H, 16); bl = list(_pool.map(lambda y: _block(a[y:y + 16]), ys)); o = len(h) + 8 * len(bl); off = []
    for b in bl: off.append(o); o += 8 + len(b)
    p = f"{file}.{os.getpid()}.part"
    with open(p, "wb") as f:
        f.write(h); f.write(struct.pack(f"<{len(off)}Q", *off))
        for y, b in zip(ys, bl): f.write(struct.pack("<ii", y, len(b))); f.write(b)
    os.replace(p, file)
