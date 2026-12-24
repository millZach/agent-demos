"""canvas.py - line art drawn by numbers into a picture (channels: R ink, G second colour, B tone), sharp at any size"""
import numpy as np, bpy


def spline(pts, n=40):
    p = np.asarray(pts, float)
    if len(p) == 2:
        return p[0] + (p[1] - p[0]) * np.linspace(0, 1, n)[:, None]
    q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    m = max(4, n // (len(p) - 1))
    for i in range(1, len(q) - 2):
        a, b, c, d = q[i - 1:i + 3]
        for t in np.linspace(0, 1, m, endpoint=False):
            out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    out.append(p[-1])
    return np.array(out)


class Canvas:
    """box = (u0, v0, u1, v1) in your own units (metres), h pixels high; both axes keep the same scale"""
    def __init__(self, box, h=4096, w=None):
        self.box = box
        self.s = h / (box[3] - box[1])
        self.h = h
        self.w = w or int(round((box[2] - box[0]) * self.s))
        self.a = np.zeros((self.h, self.w, 4), np.float32)

    def px(self, p):
        p = np.asarray(p, float)
        return np.stack([(p[..., 0] - self.box[0]) * self.s, (p[..., 1] - self.box[1]) * self.s], -1)

    def uv(self, p):
        q = self.px(p)
        return np.stack([q[..., 0] / self.w, q[..., 1] / self.h], -1)

    def stroke(self, pts, w=.002, ch=0, taper=(0., 0.), peak=.5, smooth=True, val=1., soft=1.2, n=40):
        """a pen stroke: w = greatest width in units, taper = share of it at both ends, peak = where it is thickest"""
        c = spline(pts, n) if smooth else np.asarray(pts, float)
        d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]
        t = d / max(d[-1], 1e-9)
        k = np.where(t < peak, taper[0] + (1 - taper[0]) * np.sin(np.pi / 2 * t / max(peak, 1e-6)),
                     taper[1] + (1 - taper[1]) * np.cos(np.pi / 2 * (t - peak) / max(1 - peak, 1e-6)))
        r = k * w * .5 * self.s
        q = self.px(c)
        for i in range(len(q) - 1):
            a, b = q[i], q[i + 1]
            m = max(r[i], r[i + 1]) + soft + 1
            x0, x1 = int(max(0, min(a[0], b[0]) - m)), int(min(self.w, max(a[0], b[0]) + m + 1))
            y0, y1 = int(max(0, min(a[1], b[1]) - m)), int(min(self.h, max(a[1], b[1]) + m + 1))
            if x1 <= x0 or y1 <= y0:
                continue
            Y, X = np.mgrid[y0:y1, x0:x1].astype(np.float32) + .5
            ab = b - a
            L = ab @ ab + 1e-9
            s = np.clip(((X - a[0]) * ab[0] + (Y - a[1]) * ab[1]) / L, 0, 1)
            D = np.hypot(X - a[0] - s * ab[0], Y - a[1] - s * ab[1])
            R = r[i] + (r[i + 1] - r[i]) * s
            v = np.clip((R - D) / soft + .5, 0, 1) * np.clip(R * 2, 0, 1) * val
            z = self.a[y0:y1, x0:x1, ch]
            np.maximum(z, v, out=z)

    def fill(self, pts, ch=1, val=1., soft=1.2, smooth=True, n=80):
        """filled closed shape with soft edge (soft in pixels)"""
        c = np.asarray(pts, float)
        if smooth:
            c = spline(np.vstack([c, c[:1]]), n)
        q = self.px(c)
        m = soft + 2
        x0, y0 = np.maximum(0, q.min(0) - m).astype(int)
        x1, y1 = np.minimum((self.w, self.h), q.max(0) + m + 1).astype(int)
        if x1 <= x0 or y1 <= y0:
            return
        Y, X = np.mgrid[y0:y1, x0:x1].astype(np.float32) + .5
        ins = np.zeros(X.shape, bool)
        D = np.full(X.shape, 1e9, np.float32)
        for a, b in zip(q, np.roll(q, -1, 0)):
            ab = b - a
            L = ab @ ab
            if L < 1e-9:
                continue
            s = np.clip(((X - a[0]) * ab[0] + (Y - a[1]) * ab[1]) / L, 0, 1)
            D = np.minimum(D, np.hypot(X - a[0] - s * ab[0], Y - a[1] - s * ab[1]))
            c1 = (a[1] <= Y) != (b[1] <= Y)
            if ab[1] != 0:
                ins ^= c1 & (X < a[0] + (Y - a[1]) / ab[1] * ab[0])
        v = np.clip(np.where(ins, D, -D) / soft + .5, 0, 1) * val
        z = self.a[y0:y1, x0:x1, ch]
        np.maximum(z, v, out=z)

    def image(self, name):
        im = bpy.data.images.new(name, self.w, self.h, alpha=False, float_buffer=False, is_data=True)
        a = self.a.copy()
        a[..., 3] = 1
        im.pixels.foreach_set(np.clip(a, 0, 1).ravel())
        im.update()
        im.pack()
        return im


def set_uv(ob, uv, name='art'):
    """per-point uv (n,2) or per-corner uv"""
    me = ob.data
    l = me.uv_layers.get(name) or me.uv_layers.new(name=name)
    uv = np.asarray(uv, float)
    if len(uv) != len(me.loops):
        ix = np.empty(len(me.loops), int)
        me.loops.foreach_get('vertex_index', ix)
        uv = uv[ix]
    l.data.foreach_set('uv', uv.ravel())


def art(im, line, second=None, tone=None, uv='art', tone_mode='MIX', line_a=1., second_a=1., tone_a=1.):
    """tex callback for look.toon: colours are hex (or pairs (lit, shade))"""
    import look

    def pick(t, c, f):
        return t.mix(f, look.lin(c[1]), look.lin(c[0])) if isinstance(c, (tuple, list)) else look.lin(c)

    def tex(t, c, f):
        u = t.n('ShaderNodeUVMap', uv_map=uv)
        x = t.n('ShaderNodeTexImage', image=im, interpolation='Cubic', extension='EXTEND')
        t.l(u.outputs[0], x.inputs[0])
        s = t.n('ShaderNodeSeparateColor')
        t.l(x.outputs[0], s.inputs[0])
        if tone:
            c = t.mix(t.m('MULTIPLY', s.outputs[2], tone_a), c, pick(t, tone, f), tone_mode)
        if second:
            c = t.mix(t.m('MULTIPLY', s.outputs[1], second_a), c, pick(t, second, f))
        return t.mix(t.m('MULTIPLY', s.outputs[0], line_a), c, pick(t, line, f))
    return tex
