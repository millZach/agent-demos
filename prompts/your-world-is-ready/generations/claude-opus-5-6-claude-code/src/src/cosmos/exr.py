"""Pictures without any library: write() half float EXR (ZIP), png() 8 bit."""
import os
import struct
import zlib
from concurrent.futures import ThreadPoolExecutor

import numpy as np

_pool = ThreadPoolExecutor(4)


def _block(a):
    v = np.frombuffer(a.tobytes(), np.uint8)
    u = np.empty_like(v)
    h = (len(v) + 1) // 2
    u[:h], u[h:] = v[0::2], v[1::2]
    d = u.astype(np.int16)
    d[1:] = d[1:] - d[:-1] + 128
    z = zlib.compress((d & 255).astype(np.uint8).tobytes(), 3)
    return z if len(z) < len(v) else a.tobytes()


def write(file, im):
    """height x width x 4, first line = top"""
    H, W = im.shape[:2]
    a = np.clip(np.nan_to_num(np.asarray(im, np.float32)), -6e4, 6e4).astype(np.float16)[:, :, [3, 2, 1, 0]].transpose(0, 2, 1)
    a = np.ascontiguousarray(a)

    def at(n, t, v):
        return n.encode() + b"\0" + t.encode() + b"\0" + struct.pack("<i", len(v)) + v
    box = struct.pack("<4i", 0, 0, W - 1, H - 1)
    ch = b"".join(c.encode() + b"\0" + struct.pack("<iB3xii", 1, 0, 1, 1) for c in "ABGR") + b"\0"
    h = (struct.pack("<ii", 20000630, 2) + at("channels", "chlist", ch) + at("compression", "compression", b"\3") + at("dataWindow", "box2i", box)
         + at("displayWindow", "box2i", box) + at("lineOrder", "lineOrder", b"\0") + at("pixelAspectRatio", "float", struct.pack("<f", 1))
         + at("screenWindowCenter", "v2f", struct.pack("<2f", 0, 0)) + at("screenWindowWidth", "float", struct.pack("<f", 1)) + b"\0")
    ys = range(0, H, 16)
    bl = list(_pool.map(lambda y: _block(a[y:y + 16]), ys))
    o, off = len(h) + 8 * len(bl), []
    for b in bl:
        off.append(o)
        o += 8 + len(b)
    p = f"{file}.{os.getpid()}.part"
    with open(p, "wb") as f:
        f.write(h)
        f.write(struct.pack(f"<{len(off)}Q", *off))
        for y, b in zip(ys, bl):
            f.write(struct.pack("<ii", y, len(b)))
            f.write(b)
    os.replace(p, file)


def png(file, im):
    a = (np.clip(im[..., :3], 0, 1) * 255 + .5).astype(np.uint8)
    H, W = a.shape[:2]
    raw = np.concatenate([np.zeros((H, 1), np.uint8), a.reshape(H, -1)], 1).tobytes()

    def c(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    with open(file, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + c(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)) + c(b"IDAT", zlib.compress(raw, 6)) + c(b"IEND", b""))
