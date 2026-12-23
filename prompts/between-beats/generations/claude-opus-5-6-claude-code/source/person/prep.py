"""Reads the ICT face kit (MIT) into one compact file person/out/ict.npz: base mesh, 100 shape vectors of identity, all expression shapes. Runs once on the farm (py/bin/python)."""
import glob, os
from multiprocessing import Pool
import numpy as np
SRC = "/root/work/beats/ref/ICT-FaceKit/FaceXModel"; OUT = "/root/work/beats/person/out"


def verts(p):
    return np.array([l.split()[1:4] for l in open(p) if l.startswith("v ")], np.float32)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True); b = verts(f"{SRC}/generic_neutral_mesh.obj"); uv, faces, fuv, mat, mats = [], [], [], [], []
    for l in open(f"{SRC}/generic_neutral_mesh.obj"):
        if l.startswith("vt "):
            uv.append(l.split()[1:3])
        elif l.startswith("usemtl"):
            mats.append(l.split()[1])
        elif l.startswith("f "):
            c = [x.split("/") for x in l.split()[1:]]; faces.append([int(x[0]) - 1 for x in c]); fuv.append([int(x[1]) - 1 for x in c]); mat.append(len(mats) - 1)
    ids = sorted(glob.glob(f"{SRC}/identity*.obj")); ex = sorted(p for p in glob.glob(f"{SRC}/*.obj") if "identity" not in p and "generic" not in p)
    with Pool(4) as p:
        I = np.stack(p.map(verts, ids)) - b; E = np.stack(p.map(verts, ex)) - b
    n = np.array([len(f) for f in faces])
    np.savez(f"{OUT}/ict.npz", base=b, id=I.astype(np.float32), ex=E.astype(np.float32), names=[os.path.basename(p)[:-4] for p in ex], uv=np.array(uv, np.float32), loops=np.concatenate(faces).astype(np.int32), uvloops=np.concatenate(fuv).astype(np.int32), count=n.astype(np.int32), mat=np.array(mat, np.int32), mats=mats)
    print(b.shape, I.shape, E.shape, len(uv), np.unique(n, return_counts=True), mats, b.min(0), b.max(0), "rms", np.sqrt((I ** 2).sum(2).mean(1))[:12])
