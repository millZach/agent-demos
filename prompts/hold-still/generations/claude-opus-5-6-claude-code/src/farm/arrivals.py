"""arrivals.py: which trees come from one picture to the next inside the picture of the steady camera (not one of the softened ones)? id, second in the film, place on the screen, distance, height, and what the swap test measured there"""
import sys; sys.path.insert(0,"src_f"); import numpy as np, film, green, math
X=green._table(); at=X['at']; T=green.TREES if hasattr(green,'TREES') else None
z=np.load('out/chk/swap.npz'); R=np.minimum(z['r'],z['e'])
new=lambda t: t if t<=11.72 else t+3.2
ev=sorted(set(np.round(at[(at>.5)&(at<44.9)],4))); print(len(at),len(ev),'times'); out=[]
cand=[k for k in np.flatnonzero((at>4.)&(at<44.9))]
by={}
for k in cand: by.setdefault(int(math.ceil(new(float(at[k]))*60-1e-6)),[]).append(int(k))
for n in sorted(by):
    t=film.now(n/60); y=film.year(t); F=green.forest(y,t); v=film.view(t); e=np.array(v[0]); a,b=math.radians(v[1]),math.radians(v[2]); fw=np.array((math.sin(a)*math.cos(b),math.cos(a)*math.cos(b),math.sin(b))); ri=np.array((math.cos(a),-math.sin(a),0)); up=np.cross(ri,fw); fp=v[3]/36*2560
    ids={int(i):j for j,i in enumerate(F['id'])}
    for k in by[n]:
        j=ids.get(k)
        if j is None: continue
        h=float(F['h'][j]); p=np.array([F['x'][j],F['y'][j],0.])-e; q=p+[0,0,h]; d=p@fw
        if d<2: continue
        x=1280+fp*(p@ri)/d; yb=720-fp*(p@up)/d; dt=q@fw
        yt=720-fp*(q@up)/max(dt,.5) if dt>.5 else -9999
        w=.18*h*fp/d
        if x+w<0 or x-w>2560 or yb<0 or yt>1440: continue
        c0,c1=int(np.clip((x-w/2)/32-1.5,0,77)),int(np.clip((x+w/2)/32-1.5,0,77)); r0,r1=int(np.clip(yt/32-1.5,0,42)),int(np.clip(yb/32-1.5,0,42)); m=float(R[n-1][r0:r1+1,c0:c1+1].max()); m1=float(max(R[n-2][r0:r1+1,c0:c1+1].max(),R[n][r0:r1+1,c0:c1+1].max())); px=yb-max(yt,0)
        out.append((m-m1,n,k,round(float(at[k]),2),green.KINDS[F['kind'][j]],int(x),int(yt),int(yb),round(d),round(h,1),round(m,1),round(m1,1)))
out.sort(reverse=True); print(len(out),'come in the frame')
for o in out[:45]: print('gain %.1f n %d id %d at %.2f %s x %d y %d..%d far %d h %.1f  diff %.1f / %.1f'%o)
