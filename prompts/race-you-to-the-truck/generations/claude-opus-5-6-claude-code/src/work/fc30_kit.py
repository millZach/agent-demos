"""fc30_kit.py: the ICT face kit (MIT licence) from its OBJ files -> lib/fc30_kit.npz  (centimetres as delivered)"""
import numpy as np, glob, os
from multiprocessing import Pool
D="/root/collie/dl/ict/ICT-FaceKit-master/FaceXModel/"
def V(f):
    L=[l[2:] for l in open(f) if l.startswith("v ")]
    return np.array([l.split()[:3] for l in L],np.float32)
def whole(f):
    vt=[];F=[];U=[];mt=[];mats=[];cur=0
    for l in open(f):
        if l.startswith("vt "): vt.append([float(x) for x in l.split()[1:3]])
        elif l.startswith("usemtl"): 
            m=l.split()[1]
            if m not in mats: mats.append(m)
            cur=mats.index(m)
        elif l.startswith("f "):
            c=[x.split("/") for x in l.split()[1:]]; F.append([int(x[0])-1 for x in c]); U.append([int(x[1])-1 for x in c]); mt.append(cur)
    return np.array(vt,np.float32),F,U,np.array(mt),mats
if __name__=="__main__":
    b=D+"generic_neutral_mesh.obj"; v0=V(b); vt,F,U,mt,mats=whole(b); print(v0.shape,len(F),vt.shape,mats,v0.min(0),v0.max(0))
    ex=sorted(q for q in glob.glob(D+"*.obj") if "identity" not in q and "generic" not in q); ids=[D+"identity%03d.obj"%i for i in range(100)]
    with Pool(8) as p: E=p.map(V,ex); I=p.map(V,ids)
    print([os.path.basename(q) for q,e in zip(ex,E) if e.shape!=v0.shape])
    E=np.stack([e-v0 for e in E]); I=np.stack([e-v0 for e in I])
    lt=np.array([len(f) for f in F]); lv=np.concatenate(F); lu=np.concatenate(U)
    np.savez("/root/collie/lib/fc30_kit.npz",v=v0,vt=vt,lt=lt,lv=lv,lu=lu,mt=mt,mats=np.array(mats),e=E,en=np.array([os.path.basename(q)[:-4] for q in ex]),i=I)
    print("ids std",np.abs(I).max((1,2))[:20].round(2)); print({os.path.basename(q)[:-4]:round(float(np.abs(e).max()),2) for q,e in zip(ex,E)})
