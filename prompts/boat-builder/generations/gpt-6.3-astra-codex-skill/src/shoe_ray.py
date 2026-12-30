import numpy as np,pickle
from PIL import Image
im=np.array(Image.open('checks/boots.png'))
B,O=pickle.load(open('tmp/pattern.pkl','rb'))
points=[]
for h in range(758,770):
 y=int(round(273+(h-722)*3.5))
 j=np.arange(455+208,455+270);x=(j[im[y,j,:3].mean(-1).argmin()]+.5-455)/3.5
 points.append([x,(y+.5-273)/3.5+722])
for x,h in points:
 H=[]
 for n,(V,F,W,T,uv,ss) in O.items():
    if not n.startswith('Boots'):continue
    for j,f in enumerate(F):
        p=V[list(f)][:,[0,2]]
        if np.any([x,h]<p.min(0)) or np.any([x,h]>p.max(0)): continue
        for q in ([[0,1,2],[0,2,3]] if len(f)==4 else [[0,1,2]]):
            M=np.vstack((p[q].T,np.ones(3)))
            if abs(np.linalg.det(M))>1.e-7:
                c=np.linalg.solve(M,[x,h,1])
                if c.min()>=0:H.append((round(c@V[np.array(f)[q],1],2),T[j],j))
 print(round(x,2),round(h,1),sorted(H)[:4])
