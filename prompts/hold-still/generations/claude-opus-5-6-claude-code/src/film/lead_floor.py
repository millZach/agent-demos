"""checks the camera path of film.py and measures the ground under it (for FLOOR in film.py)"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import film, ground, numpy as np
from scipy.ndimage import gaussian_filter1d
for t in (0,.5,1.65,3.5,4.5,5,6,7,8,9,9.9,10.5,11.35,11.6,13,14.686,15.1,15.5,18.45,20,22.9,24,25.2,26.6,27.9,31.1,32,34,34.4,35,37.2,38.5,39,40,41,42,43,43.9,45):
    p,y,e,f=film.camera(t); print(f"{t:6.2f} az {y-180:7.2f} r {np.hypot(p[0],p[1]):8.4f} z {p[2]:8.4f} pitch {e:6.2f} lens {f:5.2f} {film.label(t):>7} tip {film.height(film.age(film.year(t))):.2f} ground {ground.height(p[0],p[1]):.2f}")
Y=np.array([film.year(i/60) for i in range(2701)]); print("years only forward:", bool((np.diff(Y)>=0).all()))
P=np.array([film.camera(i/60)[0] for i in range(2701)]); v=np.linalg.norm(np.diff(P,axis=0),axis=1)*60; print("fastest", v.max(), "at", v.argmax()/60); a=np.abs(np.diff(v))*60; print("biggest change of speed", a.max(), a.argmax()/60)
t=np.arange(13.5,40.01,.05); q=[film.camera(x)[0] for x in t]; g=np.array([max(ground.height(p[0]+dx,p[1]+dy) for dx in (-.6,0,.6) for dy in (-.6,0,.6)) for p in q]); s=gaussian_filter1d(g,14,mode="nearest"); print("raw",[round(float(x),2) for x in g[::10]]); print("smooth",[(round(float(x),1),round(float(y),2)) for x,y in zip(t[::10],s[::10])]); print("clearance of a 1.6 m eye, least", (s+1.6-g).min(), "most", (s+1.6-g).max())
c=[(round(i/20,2), round(film.camera(i/20)[0][2]-ground.height(*film.camera(i/20)[0][:2]),2)) for i in range(int(15.3*20),int(38.6*20))]
print("eye above the ground:", min(c,key=lambda q:q[1]), max(c,key=lambda q:q[1])); print(c[::10])
