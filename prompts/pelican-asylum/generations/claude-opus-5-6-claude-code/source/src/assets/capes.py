"""The orderlies' cloth in motion: how it is kept, and how it is read back by time.

sew.py solves both sheets over the bird's whole walk and keeps, sixty times a second, where every point of them is, in the
space of the body they hang on. What is kept is a middle shape, a few hundred ways of differing from it, and how much of
each at each moment (a singular value decomposition), so nineteen seconds of twelve thousand points are a few megabytes.

    m = Moving('cape_porter')
    m.at(16.3)           # {'cape': (n, 3), 'apron': (n, 3)}, bind space; None if it has not been solved

It is looked for in cache/ beside this code, then in SHARED."""

import os
import subprocess
import sys

import numpy as np

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'cache')
SHARED = os.environ.get('PELICAN_CAPES', HERE)
# what is solved: out of the front door to the day room, and in the cell. Before and after, the cloth stays as it was.
SPANS = dict(walk=(3.35, 25.0), cell=(39.6, 55.15))


def files(key, span):
    name = '%s_%s.npz' % (key, span)
    return [os.path.abspath(os.path.join(HERE, name)), os.path.join(SHARED, name)]


PYTHON = os.environ.get('PELICAN_PYTHON', '/usr/bin/python3')        # its numpy multiplies matrices a hundred times faster than Blender's


def keep(path, t0, fps, sheets, rank=170):
    """sheets: {name: (frames, n, 3)}. Returns the largest and the usual error, metres."""
    if os.path.exists(PYTHON) and 'bpy' in sys.modules:
        raw = path + '.raw.npz'
        np.savez(raw, **sheets)
        code = ('import sys; sys.path.insert(0, %r); import capes, numpy as np; z = np.load(%r); '
                'print(*capes.keep(%r, %r, %r, {k: z[k] for k in z.files}, %d))' % (os.path.dirname(os.path.abspath(__file__)), raw, path, t0, fps, rank))
        got = subprocess.run([PYTHON, '-c', code], capture_output=True, text=True, env=dict(os.environ, OPENBLAS_NUM_THREADS='8'))
        os.remove(raw)
        if got.returncode:
            raise RuntimeError(got.stderr[-600:])
        return tuple(float(x) for x in got.stdout.split()[-2:])
    names = list(sheets)
    X = np.concatenate([np.asarray(sheets[k], np.float32) for k in names], axis=1)
    f, n, _ = X.shape
    X = X.reshape(f, -1)
    mean = X.mean(axis=0)
    X = X - mean
    w, U = np.linalg.eigh((X @ X.T).astype(np.float64))
    U = U[:, ::-1][:, :rank].astype(np.float32)
    basis = U.T @ X
    size = np.abs(basis).max(axis=1, keepdims=True) + 1e-12
    err = np.linalg.norm((U @ basis - X).reshape(f, n, 3), axis=2)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    np.savez_compressed(path, t0=t0, fps=fps, names=np.array(names), counts=np.array([sheets[k].shape[1] for k in names]),
                        mean=mean.astype(np.float32), basis=(basis / size).astype(np.float16), coef=(U * size[:, 0]).astype(np.float32))
    return float(err.max()), float(np.sqrt((err ** 2).mean()))


class Moving:
    def __init__(self, key):
        self.key, self.spans, self._last, self._held = key, {}, (None, None), (None, None)
        for span in SPANS:
            path = next((p for p in files(key, span) if os.path.exists(p)), None)
            if path:
                with np.load(path) as z:
                    a, fps = float(z['t0']), float(z['fps'])
                    self.spans[span] = (a, a + (len(z['coef']) - 1) / fps, path)

    def _span(self, name):
        """One span in memory at a time: 30 MB as kept, in small numbers."""
        if self._held[0] != name:
            self._held = (None, None)
            with np.load(self.spans[name][2]) as z:
                self._held = (name, {k: z[k] for k in z.files})
        return self._held[1]

    def at(self, t):
        if not self.spans:
            return None
        if self._last[0] == t:
            return self._last[1]
        # the span t is in, or the nearest
        q = self._span(min(self.spans, key=lambda s: max(self.spans[s][0] - t, t - self.spans[s][1], 0.0)))
        u = min(max((t - float(q['t0'])) * float(q['fps']), 0.0), len(q['coef']) - 1.0)
        i = min(int(u), len(q['coef']) - 2)
        c, f = q['coef'], u - i
        # through four neighbours, so that the speed does not jump at each sample
        a, b, d, e = c[max(i - 1, 0)], c[i], c[i + 1], c[min(i + 2, len(c) - 1)]
        k = b + 0.5 * f * (d - a + f * (2 * a - 5 * b + 4 * d - e + f * (3 * (b - d) + e - a)))
        k = np.asarray(k, np.float32)
        v = q['mean'].astype(np.float32)
        for a in range(0, len(k), 16):
            v += k[a:a + 16] @ q['basis'][a:a + 16].astype(np.float32)
        v = v.reshape(-1, 3)
        out, at = {}, 0
        for name, n in zip(q['names'], q['counts']):
            out[str(name)] = v[at:at + n]
            at += int(n)
        self._last = (t, out)
        return out
