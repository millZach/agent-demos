"""Packing rectangles into a texture, and writing small game models. No Blender needed."""
import json
import struct

import numpy as np


def pack(sizes, width, height, gutter=6, turn=True):
    """Skyline packing. sizes: [(w, h)] in pixels. Returns [(x, y, turned)] or None when they do not fit."""
    order = sorted(range(len(sizes)), key=lambda i: -max(sizes[i]) * 4 - min(sizes[i]))
    sky = np.zeros(width, np.int32)
    out = [None] * len(sizes)
    for i in order:
        best = None
        w0, h0 = sizes[i]
        for turned in ((False, True) if turn and w0 != h0 else (False,)):
            w, h = (h0, w0) if turned else (w0, h0)
            w, h = w + gutter, h + gutter
            if w > width:
                continue
            # highest point of the skyline under every possible left edge
            step = 1 if w < 64 else 4
            xs = np.arange(0, width - w + 1, step)
            win = np.lib.stride_tricks.sliding_window_view(sky, w)[::step].max(1)
            k = int(np.argmin(win + xs * 1e-4))
            y = int(win[k])
            if y + h > height:
                continue
            score = (y + h, y)
            if best is None or score < best[0]:
                best = (score, int(xs[k]), y, turned, w, h)
        if best is None:
            return None
        _, x, y, turned, w, h = best
        sky[x:x + w] = y + h
        out[i] = (x + gutter // 2, y + gutter // 2, turned)
    return out


def pack_tight(sizes, width, height, gutter=6, orders=4):
    """Fewer gaps than pack(), for up to a few hundred rectangles: keeps every free rectangle and puts each piece where it fits closest."""
    keys = [lambda w, h: -max(w, h) * 4 - min(w, h), lambda w, h: -w * h, lambda w, h: -min(w, h) * 2 - max(w, h), lambda w, h: -(w + h)]
    for key in keys[:orders]:
        free = np.array([[0, 0, width, height]], np.int64)  # x0 y0 x1 y1
        out = [None] * len(sizes)
        for i in sorted(range(len(sizes)), key=lambda i: key(*sizes[i])):
            best = None
            for turned in (False, True):
                w, h = (sizes[i][1], sizes[i][0]) if turned else sizes[i]
                w, h = w + gutter, h + gutter
                rw, rh = free[:, 2] - free[:, 0] - w, free[:, 3] - free[:, 1] - h
                score = np.where((rw >= 0) & (rh >= 0), np.minimum(rw, rh) * 4096 + np.maximum(rw, rh), 1 << 40)
                k = int(np.argmin(score))
                if score[k] < 1 << 40 and (best is None or score[k] < best[0]):
                    best = (score[k], int(free[k, 0]), int(free[k, 1]), turned, w, h)
            if best is None:
                break
            _, x, y, turned, w, h = best
            out[i] = (x + gutter // 2, y + gutter // 2, turned)
            hit = (free[:, 0] < x + w) & (free[:, 2] > x) & (free[:, 1] < y + h) & (free[:, 3] > y)
            cut = free[hit]
            parts = [free[~hit]]
            for a, b, lo in ((2, x, True), (0, x + w, False), (3, y, True), (1, y + h, False)):
                q = cut.copy()
                q[:, a] = np.minimum(q[:, a], b) if lo else np.maximum(q[:, a], b)
                parts.append(q[(q[:, 2] - q[:, 0] > gutter) & (q[:, 3] - q[:, 1] > gutter)])
            free = np.unique(np.concatenate(parts), axis=0)
            inside = (free[:, None, 0] >= free[None, :, 0]) & (free[:, None, 1] >= free[None, :, 1]) & (free[:, None, 2] <= free[None, :, 2]) & (free[:, None, 3] <= free[None, :, 3])
            np.fill_diagonal(inside, False)
            free = free[~inside.any(1)]
        else:
            return out
    return None


def used_height(sizes, spots, gutter=6):
    return max(y + (w if t else h) + gutter for (w, h), (x, y, t) in zip(sizes, spots))


def weld(arrays):
    """Corners with the same values become one vertex. arrays: list of (n, k) integer arrays."""
    rows = np.concatenate([a.astype(np.int32) for a in arrays], 1)
    _, first, inverse = np.unique(rows, axis=0, return_index=True, return_inverse=True)
    return first, inverse.reshape(-1)


def write_glb(path, meshes):
    """meshes: {name: {"pos", "nor", "uv0", "uv1"}}, one row per triangle corner, uv in 0..1 with v down (glTF).
    Positions are stored as 16-bit numbers (KHR_mesh_quantization) with the scale on the node."""
    blob, views, accs, gl_meshes, nodes = bytearray(), [], [], [], []

    def add(data, count, comp, kind, target, normalized=False, stride=None, lo=None, hi=None):
        while len(blob) % 4:
            blob.append(0)
        views.append({"buffer": 0, "byteOffset": len(blob), "byteLength": data.nbytes, "target": target, **({"byteStride": stride} if stride else {})})
        blob.extend(data.tobytes())
        accs.append({"bufferView": len(views) - 1, "componentType": comp, "count": count, "type": kind,
                     **({"normalized": True} if normalized else {}), **({"min": lo, "max": hi} if lo else {})})
        return len(accs) - 1

    tris = 0
    for name, m in meshes.items():
        lo, hi = m["pos"].min(0), m["pos"].max(0)
        mid, half = (lo + hi) / 2, float(max(hi - lo) / 2) or 1.0
        q = np.round((m["pos"] - mid) / half * 32767).astype(np.int16)
        n = np.round(np.clip(m["nor"], -1, 1) * 127).astype(np.int8)
        uv = [np.round(np.clip(m[k], 0, 1) * 65535).astype(np.uint16) for k in ("uv0", "uv1")]
        # triangles that collapsed to nothing are dropped
        t = q.reshape(-1, 3, 3).astype(np.int64)
        area = np.abs(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])).sum(1)
        keep = np.repeat(area > 0, 3)
        q, n, uv = q[keep], n[keep], [u[keep] for u in uv]
        first, index = weld([q, n, *uv])
        q, n, uv = q[first], n[first], [u[first] for u in uv]
        count = len(q)
        pad = lambda a, dt: np.concatenate([a, np.zeros((count, 1), dt)], 1)  # noqa: E731
        attrs = {
            "POSITION": add(pad(q, np.int16), count, 5122, "VEC3", 34962, stride=8, lo=q.min(0).tolist(), hi=q.max(0).tolist()),
            "NORMAL": add(pad(n, np.int8), count, 5120, "VEC3", 34962, True, stride=4),
            "TEXCOORD_0": add(uv[0], count, 5123, "VEC2", 34962, True, stride=4),
            "TEXCOORD_1": add(uv[1], count, 5123, "VEC2", 34962, True, stride=4),
        }
        small = count < 65535
        idx = add(index.astype(np.uint16 if small else np.uint32), len(index), 5123 if small else 5125, "SCALAR", 34963)
        gl_meshes.append({"name": name, "primitives": [{"attributes": attrs, "indices": idx}]})
        s = half / 32767
        nodes.append({"name": name, "mesh": len(gl_meshes) - 1, "translation": [float(v) for v in mid], "scale": [s, s, s]})
        tris += len(index) // 3
        print(f"  mesh {name}: {len(index) // 3} triangles, {count} vertices")
    while len(blob) % 4:
        blob.append(0)
    head = {
        "asset": {"version": "2.0", "generator": "fingerboard park_build.py"}, "scene": 0,
        "scenes": [{"nodes": list(range(len(nodes)))}], "nodes": nodes, "meshes": gl_meshes, "accessors": accs, "bufferViews": views,
        "buffers": [{"byteLength": len(blob)}], "extensionsUsed": ["KHR_mesh_quantization"], "extensionsRequired": ["KHR_mesh_quantization"],
    }
    js = json.dumps(head, separators=(",", ":")).encode()
    js += b" " * (-len(js) % 4)
    with open(path, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, 28 + len(js) + len(blob)))
        f.write(struct.pack("<II", len(js), 0x4E4F534A) + js)
        f.write(struct.pack("<II", len(blob), 0x004E4942) + bytes(blob))
    return tris
