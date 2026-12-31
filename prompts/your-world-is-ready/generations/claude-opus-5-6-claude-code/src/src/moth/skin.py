"""Moves millions of hair points: P = M[tuft] @ local + r[tuft] + w[k] * d[tuft].  A small C routine, compiled once into the cache folder (15 million points in about .05 s), numpy if there is no compiler."""
import ctypes
import hashlib
import os
import subprocess

import numpy as np

SRC = r"""
#include <stdint.h>
void ride(const float *L, const int32_t *idx, const float *M, const float *r, const float *d, const float *w, float *out, int64_t n, int64_t k) {
#pragma omp parallel for schedule(static)
  for (int64_t i = 0; i < n; i++) {
    const float *m = M + 9 * (int64_t)idx[i], *q = r + 3 * (int64_t)idx[i], *e = d + 3 * (int64_t)idx[i];
    const float *l = L + 3 * k * i; float *o = out + 3 * k * i;
    for (int64_t j = 0; j < k; j++) {
      float x = l[3*j], y = l[3*j+1], z = l[3*j+2], g = w[j];
      o[3*j]   = m[0]*x + m[1]*y + m[2]*z + q[0] + g*e[0];
      o[3*j+1] = m[3]*x + m[4]*y + m[5]*z + q[1] + g*e[1];
      o[3*j+2] = m[6]*x + m[7]*y + m[8]*z + q[2] + g*e[2];
    }
  }
}
"""
_lib = [None]


def lib():
    if _lib[0] is None:
        d = os.environ.get("MOTH_CACHE", "/root/worlds/cache/moth")
        so = f"{d}/skin_{hashlib.md5(SRC.encode()).hexdigest()[:8]}.so"
        try:
            if not os.path.exists(so):
                c = f"{so}.{os.getpid()}"
                open(c + ".c", "w").write(SRC)
                subprocess.run(["gcc", "-O3", "-march=native", "-fopenmp", "-shared", "-fPIC", c + ".c", "-o", c], check=True)
                os.remove(c + ".c")
                os.replace(c, so)
            os.environ.setdefault("OMP_NUM_THREADS", "4")
            _lib[0] = ctypes.CDLL(so)
        except (OSError, subprocess.CalledProcessError) as e:
            print("SKIN without C:", e, flush=True)
            _lib[0] = False
    return _lib[0]


def ride(L, idx, M, r, w=None, d=None):
    """L (n,k,3) float32 in the frame of its tuft, idx (n,), M (m,3,3), r (m,3) -> (n*k, 3) float32"""
    n, k = L.shape[:2]
    M, r = np.ascontiguousarray(M, np.float32), np.ascontiguousarray(r, np.float32)
    w = np.zeros(k, np.float32) if w is None else np.ascontiguousarray(w, np.float32)
    d = np.zeros_like(r) if d is None else np.ascontiguousarray(d, np.float32)
    if lib():
        out = np.empty((n * k, 3), np.float32)
        p = lambda a: a.ctypes.data_as(ctypes.c_void_p)
        lib().ride(p(L), p(idx), p(M), p(r), p(d), p(w), p(out), ctypes.c_int64(n), ctypes.c_int64(k))
        return out
    return (np.einsum("nij,nkj->nki", M[idx], L) + r[idx][:, None] + w[None, :, None] * d[idx][:, None]).reshape(-1, 3).astype(np.float32)
