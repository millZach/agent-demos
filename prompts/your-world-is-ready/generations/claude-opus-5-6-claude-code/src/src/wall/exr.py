"""EXR without any library: linear pictures as half float, ZIP. For far.py (torch, no Blender) and mix.py (Blender)."""
import struct
import zlib

import numpy as np


def exr(path, a):
    """linear picture [h, w, 3] or, with alpha, [h, w, 4] as half float, ZIP"""
    h, w, n = a.shape
    a = a.astype(np.float16)
    A = lambda n, t, d: n.encode() + b"\0" + t.encode() + b"\0" + struct.pack("<i", len(d)) + d
    ch = b"".join(c + b"\0" + struct.pack("<iiii", 1, 0, 1, 1) for c in ((b"A",) if n == 4 else ()) + (b"B", b"G", b"R")) + b"\0"
    box = struct.pack("<4i", 0, 0, w - 1, h - 1)
    head = struct.pack("<ii", 20000630, 2) + A("channels", "chlist", ch) + A("compression", "compression", b"\3") + A("dataWindow", "box2i", box) + A("displayWindow", "box2i", box) \
        + A("lineOrder", "lineOrder", b"\0") + A("pixelAspectRatio", "float", struct.pack("<f", 1)) + A("screenWindowCenter", "v2f", struct.pack("<ff", 0, 0)) + A("screenWindowWidth", "float", struct.pack("<f", 1)) + b"\0"
    blocks = []
    for y in range(0, h, 16):
        raw = np.frombuffer(a[y:y + 16, :, [3, 2, 1, 0][4 - n:]].transpose(0, 2, 1).tobytes(), np.uint8)
        r = np.concatenate([raw[0::2], raw[1::2]]).astype(np.int16)
        r[1:] = (r[1:] - r[:-1] + 384) & 255
        z = zlib.compress(r.astype(np.uint8).tobytes(), 4)
        blocks.append(struct.pack("<ii", y, len(z) if len(z) < len(raw) else len(raw)) + (z if len(z) < len(raw) else raw.tobytes()))
    pos, off = len(head) + 8 * len(blocks), []
    for b in blocks:
        off.append(pos)
        pos += len(b)
    with open(path, "wb") as f:
        f.write(head + struct.pack(f"<{len(off)}Q", *off) + b"".join(blocks))
